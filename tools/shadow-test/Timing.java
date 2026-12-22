package lab.probe;
import lab.walk.Walk;
import dev.couchcraft.context.Couch;
import net.minecraft.client.renderer.GameRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(GameRenderer.class)
public abstract class Timing {
 @Inject(method={"render","extract"},at=@At("HEAD"))
 private void begin(CallbackInfo ci){Walk.mark=System.nanoTime();}
 @Inject(method={"render","extract"},at=@At("RETURN"))
 private void done(CallbackInfo ci){if(Couch.current()!=null)Walk.cost[Couch.current().slot]+=System.nanoTime()-Walk.mark;}
}
