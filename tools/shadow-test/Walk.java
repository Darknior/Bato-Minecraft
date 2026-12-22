package lab.walk;
import dev.couchcraft.context.Couch;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.*;
import net.minecraft.world.entity.player.Input;
import net.minecraft.world.phys.Vec2;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.levelgen.Heightmap;
import java.util.*;
import java.nio.file.*;
public class Walk extends ClientInput {
 public static long mark;
 public static long[] cost=new long[4];
 static Walk[] far=new Walk[4]; static int step;
 static Walk[] runners=new Walk[4];
 static boolean requested,finished;
 static volatile long ready;
 static long start,prev,gate;
 static StringBuilder rows=new StringBuilder(3000000);
 static final Input FORWARD=new Input(true,false,false,false,false,false,false);
 int x,z,y,len,dir=1,turns; boolean axis;
 LocalPlayer p;
 double previousX,previousZ,meters;
 public void tick(){
  double at=axis?p.getZ()-z:p.getX()-x;
  if(p.horizontalCollision || (dir>0 && at>len-1.6)||(dir<0 && at<1.6)){dir=-dir;turns++;}
  double offset=axis?p.getX()-x-.5:p.getZ()-z-.5; double fix=Math.max(-.25,Math.min(.25,offset)); p.setYRot((float)Math.toDegrees(Math.atan2(axis?fix:-dir,axis?dir:-fix)));p.setXRot(6);
  keyPresses=FORWARD;moveVector=Vec2.UNIT_Y;
 }
 static int ground(ServerLevel l,int x,int z){
  if(!l.hasChunkAt(x,z))return -999;
  int y=l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,x,z);
  BlockPos pos=new BlockPos(x,y,z);
  if(!l.getBlockState(pos.below()).isCollisionShapeFullBlock(l,pos.below()))return -999;
  for(int j=0;j<3;j++){var q=pos.above(j);var state=l.getBlockState(q);
   if(!state.getFluidState().isEmpty()||!state.getCollisionShape(l,q).isEmpty())return -999;}
  return y;
 }
 static void setup(net.minecraft.client.server.IntegratedServer srv,UUID[] ids){
  try{
   var l=srv.overworld();var host=srv.getPlayerList().getPlayer(ids[0]);
   int cx=host.getBlockX(),cz=host.getBlockZ();
   for(int k=0;k<4;k++){
    Walk w=runners[k]=new Walk(); w.axis=k%2!=0;
    for(int a=-110;a<=110;a++){
     int last=-999,n=0;
     for(int b=-110;b<=110;b++){
      int x=cx+(w.axis?a:b),z=cz+(w.axis?b:a);
      int y=ground(l,x,z);
      for(int j=0;j<k;j++){
       Walk r=runners[j];
       if(x>=r.x-9&&x<=r.x+9+(r.axis?0:r.len)&&z>=r.z-9&&z<=r.z+9+(r.axis?r.len:0))y=-999;
      }
      n=y==-999?0:y==last?n+1:1;last=y;
      if(n>w.len){w.x=x-(w.axis?0:n-1);w.z=z-(w.axis?n-1:0);w.len=n;w.y=y;}
     }
    }
    System.out.println("ROUTE "+k+" "+w.x+" "+w.y+" "+w.z+" length "+w.len+" axis "+w.axis);
    if(w.len<9)throw new IllegalStateException("short track");
    far[k]=w;
   }
   int best=0;
   for(int a=-85;a<85;a++){
    int last=-999,n=0;
    for(int b=-85;b<85;b++){
     int x=cx+b,z=cz+a,y=ground(l,x,z);
     for(int k=1;k<4 && y!=-999;k++)if(ground(l,x,z+2*k)!=y)y=-999;
     n=y==-999?0:y==last?n+1:1;last=y;
     if(n>best){
      best=n;
      for(int k=0;k<4;k++){
       Walk w=runners[k]=new Walk();w.x=x-n+1;w.z=z+2*k;w.len=Math.min(11,n);w.y=y;
      }
     }
    }
   }
   System.out.println("GROUP_LANES "+best);
   if(best<7)throw new IllegalStateException("no nearby lanes");
   for(int k=0;k<4;k++){
    var player=srv.getPlayerList().getPlayer(ids[k]);player.getAbilities().invulnerable=true;
    Walk w=runners[k];player.teleportTo(w.x+2.5,w.y+.05,w.z+.5);
   }
   ready=System.nanoTime();
  }catch(Throwable e){e.printStackTrace();System.out.println("WALK_FAILED");}
 }
 public static void frame(Minecraft mc){
  if(finished)return;
  long now=System.nanoTime();
  if(!requested){
   UUID[] ids=new UUID[4];for(var c:Couch.contexts()){if(c.player()==null)return;ids[c.slot]=c.player().getUUID();}
   requested=true;var srv=mc.getSingleplayerServer();srv.execute(()->setup(srv,ids));return;
  }
  if(ready==0||now-ready<9000000000L)return;
  if(gate==0){gate=now;System.out.println("WALK_READY");return;}
  if(start==0){
   if(!Files.exists(Path.of("../tvgo")))return;
   for(var c:Couch.contexts()){
    Walk w=runners[c.slot]; w.p=c.player(); w.p.input=w;w.previousX=w.p.getX();w.previousZ=w.p.getZ();
   }
   start=prev=now;System.out.println("WALK_BEGIN "+System.currentTimeMillis());Arrays.fill(cost,0);return;
  }
  long ms=(now-start)/1000000;
  if(step<3 && ms>30000*(step+1)){
   int k=3-step++; Walk w=runners[k],dest=far[k];var p=w.p;
   w.x=dest.x;w.y=dest.y;w.z=dest.z;w.len=dest.len;w.axis=dest.axis;w.dir=1;
   var srv=mc.getSingleplayerServer();var id=p.getUUID();
   srv.execute(()->srv.getPlayerList().getPlayer(id).teleportTo(w.x+(w.axis?.5:2.5),w.y+.05,w.z+(w.axis?2.5:.5)));
   System.out.println("SPLIT "+step);
  }
  if(ms/10000>(prev-start)/10000000000L)System.out.println("WALK_T "+ms+" "+Arrays.toString(Arrays.stream(runners).mapToInt(w->(int)w.meters).toArray()));
  rows.append(ms).append(' ').append((now-prev)/1000);
  for(int k=0;k<4;k++){
   Walk w=runners[k];var p=w.p;
   w.meters+=Math.hypot(p.getX()-w.previousX,p.getZ()-w.previousZ);w.previousX=p.getX();w.previousZ=p.getZ();
   rows.append(' ').append(cost[k]/1000).append(' ').append((int)(w.meters*100)).append(' ').append(w.turns).append(' ').append(p.isInWater()?2:p.onGround()?1:0).append(' ').append((int)(p.getX()*100)).append(' ').append((int)(p.getZ()*100));
  }
  rows.append('\n');Arrays.fill(cost,0);prev=now;
  if(ms>=121000){
   finished=true;
   try{Files.writeString(Path.of("../tvrun.tsv"),rows);}catch(Exception e){e.printStackTrace();}
   System.out.println("WALK_FINISH");
  }
 }
}
