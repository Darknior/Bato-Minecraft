package dev.couchcraft.mixin;

import dev.couchcraft.render.CompactDebug;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Gui;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.mojang.blaze3d.platform.Window;

@Mixin(Gui.class)
public abstract class SoloHudMixin {
    @WrapOperation(method = "extractRenderState", at = @At(value = "INVOKE",
        target = "Lnet/minecraft/client/gui/GuiGraphicsExtractor;applyCursor(Lcom/mojang/blaze3d/platform/Window;)V"))
    private void lab$draw(GuiGraphicsExtractor graphics, Window window, Operation<Void> original) {
        graphics.nextStratum();
        CompactDebug.draw(graphics, Minecraft.getInstance(), true);
        original.call(graphics, window);
    }
}
