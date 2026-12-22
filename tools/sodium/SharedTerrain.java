package net.caffeinemc.mods.sodium.client.render.chunk.compile.tasks;

import io.netty.buffer.Unpooled;
import java.util.*;
import java.util.concurrent.atomic.LongAdder;
import net.caffeinemc.mods.sodium.client.render.chunk.compile.ChunkBuildOutput;
import net.caffeinemc.mods.sodium.client.render.chunk.data.*;
import net.caffeinemc.mods.sodium.client.render.chunk.terrain.TerrainRenderPass;
import net.caffeinemc.mods.sodium.client.render.chunk.translucent_sorting.data.NoData;
import net.caffeinemc.mods.sodium.client.util.NativeBuffer;
import net.caffeinemc.mods.sodium.client.world.cloned.*;
import net.minecraft.client.Minecraft;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.level.LightLayer;

final class SharedTerrain {
    private static final boolean VERIFY = Boolean.getBoolean("omega.verifyMeshes");
    private static final boolean TRACE = VERIFY || Boolean.getBoolean("omega.traceMeshes");
    private static final int LIMIT = 128 << 20;
    private static final Map<ClonedChunkSection, byte[]> snapshots = Collections.synchronizedMap(new WeakHashMap<>());
    private static final LinkedHashMap<Long, Entry> cache = new LinkedHashMap<>(512, .75f, true);
    private static volatile int used;
    private static final LongAdder hits = new LongAdder(), mismatches = new LongAdder(), queries = new LongAdder();
    private static final LightLayer[] layers = LightLayer.values();

    record Scope(int server, Object dimension, int atlas, int options, int view) {}
    record Part(byte[] bytes, int[] segments) {}
    record Entry(Scope scope, int faces, Object sorting, byte[][] inputs, BuiltSectionInfo info,
                 Map<TerrainRenderPass, Part> parts, int size) {}

    static Scope scope() {
        var mc = Minecraft.getInstance();
        var level = mc.level;
        var o = mc.options;
        if (level == null || mc.getSingleplayerServer() == null) return null;
        return new Scope(System.identityHashCode(mc.getSingleplayerServer()), level.dimension(),
                System.identityHashCode(mc.getModelManager().getBlockStateModelSet()),
                o.biomeBlendRadius().get() * 4 + (o.ambientOcclusion().get() ? 2 : 0) + (o.cutoutLeaves().get() ? 1 : 0),
                System.identityHashCode(level));
    }

    private static byte[] encode(ClonedChunkSection s) {
        byte[] bytes = snapshots.get(s);
        if (bytes != null) return bytes;
        var b = new FriendlyByteBuf(Unpooled.buffer(256));
        try {
            var blocks = s.getBlockData();
            var biome = s.getBiomeData();
            b.writeBoolean(blocks != null);
            if (blocks != null) blocks.write(b);
            b.writeBoolean(biome != null);
            if (biome != null) biome.write(b);
            for (var layer : layers) {
                var l = s.getLightArray(layer);
                if (l == null) b.writeByte(-1);
                else if (l.isDefinitelyHomogenous()) b.writeByte(l.get(0,0,0));
                else b.writeByte(16).writeBytes(l.getData());
            }
            bytes = new byte[b.readableBytes()];
            b.readBytes(bytes);
            snapshots.put(s, bytes);
            return bytes;
        } finally {
            b.release();
        }
    }

    static Probe lookup(Scope scope, ChunkRenderContext context, int faces, Object sorting, org.joml.Vector3dc camera) {
        if (scope == null || !context.getRenderers().isEmpty()) return null;
        var origin = context.getOrigin();
        double dx = origin.minBlockX() + 8 - camera.x(), dz = origin.minBlockZ() + 8 - camera.z();
        if (dx * dx + dz * dz > 128 * 128 || Math.abs(origin.minBlockY() + 8 - camera.y()) > 40) return null;
        var sections = context.getSections();
        for (var s : sections) {
            if (s != null && (s.getBlockEntityMap() != null || s.getAuxLightManager() != null)) return null;
        }
        long key = context.getOrigin().asLong();
        Entry e;
        synchronized (cache) { e = cache.get(key); }
        if (e != null && (e.scope.view == scope.view || e.scope.server != scope.server ||
                e.scope.dimension != scope.dimension || e.scope.atlas != scope.atlas || e.scope.options != scope.options ||
                e.faces != faces || e.sorting != sorting || !matches(sections, e.inputs))) e = null;
        if (TRACE) {
            queries.increment();
            if (e != null) hits.increment();
            long count = queries.sum();
            if ((count & 127) == 0) System.out.println("MESH queries="+count+" hits="+hits.sum()+" mismatches="+mismatches.sum()+" bytes="+used);
        }
        return new Probe(key, scope, faces, sorting, sections, e);
    }

    private static byte[] snapshot(ClonedChunkSection s) {
        if (s == null) return null;
        synchronized (s) { return encode(s); }
    }

    private static boolean matches(ClonedChunkSection[] sections, byte[][] cached) {
        if (sections.length != cached.length) return false;
        for (int i = 0; i < sections.length; i++) {
            if (!Arrays.equals(snapshot(sections[i]), cached[i])) return false;
        }
        return true;
    }

    record Probe(long key, Scope scope, int faces, Object sorting, ClonedChunkSection[] sections, Entry match) {
        boolean hit() { return !VERIFY && match != null; }
        BuiltSectionInfo info() { return match.info; }

        Map<TerrainRenderPass, BuiltSectionMeshParts> restore() {
            Map<TerrainRenderPass, BuiltSectionMeshParts> meshes = new IdentityHashMap<>();
            match.parts.forEach((pass, part) -> {
                var data = new NativeBuffer(part.bytes.length);
                data.getDirectBuffer().put(part.bytes);
                meshes.put(pass, new BuiltSectionMeshParts(data, part.segments.clone()));
            });
            return meshes;
        }

        void finish(ChunkBuildOutput out) {
            var info = out.info;
            if (out.translucentData != null && !(out.translucentData instanceof NoData) ||
                    info.globalBlockEntities != null || info.culledBlockEntities != null ||
                    out.meshes.isEmpty()) {
                if (match != null) mismatches.increment();
                return;
            }
            for (var pass : out.meshes.keySet()) {
                if (pass.isTranslucent()) {
                    if (match != null) mismatches.increment();
                    return;
                }
            }
            // Only retain inputs for reusable opaque output.
            var inputs = new byte[sections.length][];
            int total = 768;
            for (int i = 0; i < sections.length; i++) {
                inputs[i] = snapshot(sections[i]);
                if (inputs[i] != null) total += inputs[i].length;
            }
            Map<TerrainRenderPass, Part> parts = new IdentityHashMap<>();
            boolean same = match != null && info.flags == match.info.flags && Arrays.equals(info.visibilityData, match.info.visibilityData)
                    && Arrays.equals(info.animatedSprites, match.info.animatedSprites) && out.meshes.size() == match.parts.size();
            for (var pair : out.meshes.entrySet()) {
                var mesh = pair.getValue();
                var buf = mesh.getVertexData().getDirectBuffer();
                var part = new Part(new byte[buf.remaining()], mesh.getVertexSegments().clone());
                buf.get(part.bytes);
                total += part.bytes.length;
                parts.put(pair.getKey(), part);
                if (same) {
                    var prev = match.parts.get(pair.getKey());
                    same = prev != null && Arrays.equals(part.bytes, prev.bytes) && Arrays.equals(part.segments, prev.segments);
                }
            }
            if (match != null && !same) mismatches.increment();
            if (total > LIMIT) return;
            var entry = new Entry(scope, faces, sorting, inputs, info, parts, total);
            synchronized (cache) {
                Entry prev = cache.put(key, entry);
                used += total - (prev == null ? 0 : prev.size);
                while (used > LIMIT) used -= cache.pollFirstEntry().getValue().size;
            }
        }
    }
}
