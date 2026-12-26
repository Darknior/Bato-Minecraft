import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;
import java.util.zip.ZipFile;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassVisitor;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.FieldVisitor;
import org.objectweb.asm.Opcodes;

/** Mirror the three Iris access rules needed by javac. These classes never enter the mod JAR. */
class Widen {
    private static final Set<String> TYPES = Set.of("GlSampler", "GlBuffer", "GlTexture");

    public static void main(String[] args) throws Exception {
        try (var mc = new ZipFile("shared/client.jar"); var iris = new ZipFile("original/iris.jar")) {
            var rules = new String(iris.getInputStream(iris.getEntry("iris.accesswidener")).readAllBytes(),
                java.nio.charset.StandardCharsets.UTF_8);
            for (String type : TYPES) {
                var name = "com/mojang/renderpearl/backend/opengl/" + type;
                if (!rules.contains("accessible class " + name)) throw new IllegalStateException(name);
                var reader = new ClassReader(mc.getInputStream(mc.getEntry(name + ".class")));
                var writer = new ClassWriter(0);
                reader.accept(new ClassVisitor(Opcodes.ASM9, writer) {
                    @Override public void visit(int version, int access, String owner, String signature,
                                                String parent, String[] interfaces) {
                        super.visit(version, access | Opcodes.ACC_PUBLIC, owner, signature, parent, interfaces);
                    }

                    @Override public FieldVisitor visitField(int access, String field, String descriptor,
                                                            String signature, Object value) {
                        if (rules.contains("accessible field " + name + " " + field + " " + descriptor)) {
                            access &= ~(Opcodes.ACC_PRIVATE | Opcodes.ACC_PROTECTED);
                            access |= Opcodes.ACC_PUBLIC;
                        }
                        return super.visitField(access, field, descriptor, signature, value);
                    }
                }, 0);
                var path = Path.of("widened", name + ".class");
                Files.createDirectories(path.getParent());
                Files.write(path, writer.toByteArray());
            }
        }
    }
}
