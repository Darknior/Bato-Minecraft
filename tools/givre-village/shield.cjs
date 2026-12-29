// 1024 px villager jacket. This module draws the five interchangeable rank layers.
const fs=require('node:fs'),path=require('node:path'),{execFileSync:run}=require('node:child_process')
const {centerX:cx,centerY:cy,stones}=require('./shield.json')
if(!Number.isInteger(cx)||!Number.isInteger(cy)||cx<111||cx>209||cy<723||cy>1005)throw Error('Outside the front of the jacket')
const byte=x=>Math.max(0,Math.min(255,Math.round(x)))
const {abs,min,max,sqrt,hypot,sin,cos}=Math
function pixel(x,y,color){
 const r=hypot(x,y)
 // A folded linen edge, curved sides and a point below the stone.
 const width=13.7-.022*max(0,y+3)**2-.22*max(0,y-7)**2
 const edge=min(width-abs(x),y+13.6-.013*x*x,17.1-y-.53*abs(x))
 if(edge<0)return null
 const grain=8*sin(x*3.1+y*.22)+6*cos(y*3.1-x*.24)+4*sin(2*x+5*y)
 const linen=grain+9*cos(.38*x)-.7*y-23*max(0,1-abs(r-7)/3)
 const seam=edge>2.2&&edge<3.35&&cos((y>10||y< -9?x:y)*1.62)>-.5
 if(r>7.5){
  const tone=edge<1.15?[77,41,24]:edge<2.1?[150,94,46]:seam?[253,225,164]:[202,168,117]
  return tone.map(t=>t+linen)
 }
 const light=-(x+y)*.707
 if(r>5.85){
  const v=light*(r>6.7?10:-7)
  return (r>7.05?[91,48,20]:[205,148,63]).map(t=>t+v)
 }
 const z=sqrt(max(0,1-r*r/35)),spark=175*Math.exp(-((x+2.2)**2+(y+2.6)**2)/1.8)
 return color.map(t=>t*(.55+.48*z+.045*light)+spark+max(0,y-3)*10)
}
function generate(dir){
 fs.mkdirSync(dir,{recursive:true})
 for(const [name,color] of Object.entries(stones)){
  const out=Buffer.alloc(1024*1024*4)
  for(let y=-15;y<19;y++)for(let x=-15;x<15;x++){
   let c=[0,0,0],n=0
   for(let j=0;j<4;j++)for(let i=0;i<4;i++){
    const p=pixel(x+(i+.5)/4,y+(j+.5)/4,color)
    if(p){n++;for(let k=0;k<3;k++)c[k]+=p[k]}
   }
   if(n)out.set([...c.map(t=>byte(t/n)),byte(n*255/16)],4*((cy+y)*1024+cx+x))
  }
  run('magick',['-size','1024x1024','-depth','8','rgba:-','-strip','PNG32:'+path.join(dir,name+'.png')],{input:out})
 }
}
module.exports=generate
if(require.main===module)generate(process.argv[2]||'generated')
