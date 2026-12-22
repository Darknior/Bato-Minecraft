package lab.probe;
import lab.walk.Walk;
import dev.couchcraft.context.Couch;
import dev.couchcraft.profile.Profiles;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(Minecraft.class)
public abstract class Probe {
 private dev.couchcraft.context.PlayerContext pending;
 private long lastCheck;
 private boolean hud;
 private int phase, n;
 private long start, prev;
 private final long[] times=new long[50000];
 @Inject(method="renderFrame",at=@At("HEAD"))
 private void measure(boolean tick, CallbackInfo ci) {
  Minecraft mc=Minecraft.getInstance();
  if(!Couch.ready())return;
  mc.getFramerateLimitTracker().onInputReceived();
  if(mc.player!=null && mc.level!=null && !hud){
   hud=dev.couchcraft.render.CompactDebug.toggle(mc.debugEntries,true);
   System.out.println("HUD_ACTIVE "+hud+" "+System.currentTimeMillis());
  }
  if(hud && System.nanoTime()-lastCheck>=1000000000L){
   lastCheck=System.nanoTime();
   System.out.println("ACTIVE_FPS "+System.currentTimeMillis()+" "+mc.getFps()+" "+mc.getFramerateLimitTracker().getThrottleReason()+" "+mc.getFramerateLimitTracker().getFramerateLimit());
  }
  if(phase==4){Walk.frame(mc);return;} if(mc.player==null)return;
  long now=System.nanoTime();
  if(mc.getSingleplayerServer()!=null && n%20==0){var srv=mc.getSingleplayerServer();srv.execute(()->srv.getPlayerList().getPlayers().forEach(p->p.getAbilities().invulnerable=true));}
  if(start==0){if(mc.gui.screen()!=null)return; start=prev=now;return;}
  if(n<times.length)times[n++]=now-prev;
  prev=now;
  if(pending!=null && now-start>=2200000000L){
   System.out.println("SELECTED "+phase);
   Couch.requestConnect(pending,Profiles.all().stream().filter(p->!Profiles.inUse(p)).min(java.util.Comparator.comparing(p->p.name().equals(System.getProperty("lab.lastGuest", "")))).orElseThrow());
   pending=null;
  }
  if(now-start<(phase==0?13000000000L:18000000000L))return;
  StringBuilder s=new StringBuilder("TIMER "+(phase+1));
  for(int j=0;j<n;j++)s.append(" ").append(times[j]/1000);
  System.out.println(s);
  System.out.println("DONE_PHASE "+(phase+1)+" players="+Couch.contexts().size());
  phase++;n=0;
  if (phase==1) net.irisshaders.iris.Iris.lastDimension=net.irisshaders.iris.Iris.getCurrentDimension();
  if(phase<4)try{
   var method=Couch.class.getDeclaredMethod("createGuest",Minecraft.class);
   method.setAccessible(true);
   pending=(dev.couchcraft.context.PlayerContext)method.invoke(null,mc);
   try(var scope=Couch.enter(pending)){
    pending.gui.setScreen(new dev.couchcraft.gui.ProfileSelectScreen(null,pending,null,p->{},()->{}));
   }
  }catch(Exception e){throw new RuntimeException(e);}
  start=prev=System.nanoTime();
 }
}
