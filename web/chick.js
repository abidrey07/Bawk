// Orthographic ray caster. Intersect animated ellipsoids analytically, keeping
// the nearest surface in a depth buffer for contact shadows and occlusion.
(()=>{
const {sin,cos,max,min,sqrt,PI}=Math, parts=flock()
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
const apply=(m,p)=>m.map(row=>dot(row,p))
const transpose=m=>m.map((_,i)=>m.map(r=>r[i]))
const mul=(a,b)=>transpose(transpose(b).map(v=>apply(a,v)))
function rot(r=0,y=0,p=0){
 return mul([[cos(r),-sin(r),0],[sin(r),cos(r),0],[0,0,1]],
 [[cos(y),sin(y)*sin(p),sin(y)*cos(p)],[0,cos(p),-sin(p)],[-sin(y),cos(y)*sin(p),cos(y)*cos(p)]])
}
function joint(parent,p,...angles){
 const m=rot(...angles)
 if(!parent)return {p,m}
 return {m:mul(parent.m,m),p:apply(parent.m,p).map((x,i)=>x+parent.p[i])}
}
const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t)
const ease=x=>x<0?0:x>1?1:x*x*(3-2*x)
const motion=matchMedia('(prefers-reduced-motion: reduce)')
const colors={bill:[255,149,29],orange:[237,91,17],blush:[255,145,59],eye:[75,42,22],light:[255,255,255],freckle:[160,70,13]}
class Chick extends HTMLElement{
 connectedCallback(){
  if(this.canvas)return
  this.innerHTML='<canvas aria-hidden="true"></canvas><span aria-hidden="true"></span>'
  this.tabIndex=0;this.setAttribute('role','button');this.setAttribute('aria-label','Play with the chicken')
  const canvas=this.canvas=this.firstChild
  const n=this.n=canvas.width=canvas.height=this.id==='hen'?560:368
  this.ctx=canvas.getContext('2d');this.img=this.ctx.createImageData(n,n);this.depth=new Float32Array(n*n)
  this.groups=new Uint8Array(n*n)
  this.level=Number(this.getAttribute('growth')||0);this.target=this.level
  if(this.closest('.nest'))this.dress(JSON.parse(sessionStorage.getItem('bawk-tour-4')||'{}'))
  this.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();this.click()}}
  this.nextLook=performance.now()+2800
  this.nextBlink=performance.now()+1900
  this.from=this.to=[0,0,0]
  this.changed=-10000
  this.lockUntil=0
  this.events=new AbortController()
  document.addEventListener('pointermove',e=>this.watch(e),{passive:true,signal:this.events.signal})
  window.addEventListener('blur',()=>{this.pointer=null},{signal:this.events.signal})
  this.onclick=e=>{
   const rect=this.getBoundingClientRect()
   const side=e.detail?(e.clientX-rect.left)/rect.width-.5:Math.random()-.5
   this.side=side<0?-1:1
   this.react(Math.random()<.4?'peck':'inspect')
  }
  this.when=-10000
  this.visible=true;this.dirty=true
  this.observer=new IntersectionObserver(([entry])=>this.visible=entry.isIntersecting)
  this.observer.observe(this)
  let last=-100
  const update=now=>{
   if(!this.isConnected)return
   requestAnimationFrame(update)
   if(!this.visible||now-last<16)return
   if(!motion.matches&&this.pointer&&now>=this.lockUntil&&now-this.when>850&&
      !this.flying&&!document.body.classList.contains('incubating')&&now-(this.peek||-10000)>1870){
    this.track(now)
   }
   if(motion.matches&&!this.dirty&&now-this.when>800&&this.rested)return
   if(!motion.matches&&!this.dirty&&!this.flying&&last-this.when>980&&
      last-(this.peek||-10000)>2200&&last-this.changed>170&&now<this.nextLook&&
      now<this.nextBlink&&last-(this.blinked||-10000)>180&&Math.abs(this.target-this.level)<.001)return
   last=now;this.rested=motion.matches&&now-this.when>600;this.dirty=false
   this.level+=(this.target-this.level)*(motion.matches?1:.13)
   this.draw(now)
  }
  update(performance.now())
 }
 disconnectedCallback(){this.observer?.disconnect();this.events?.abort()}
 watch(e,frame){
  if(e.pointerType!=='mouse'||motion.matches)return
  this.pointer={x:e.clientX,y:e.clientY,frame,time:performance.now()}
 }
 track(now){
  // Sample one target per fixation, ignoring tiny mouse movements.
  const p=this.pointer
  if(now-p.time>2350){
   this.pointer=null
   this.nextLook=now
   return
  }
  const rect=this.getBoundingClientRect()
  const offset=p.frame?.getBoundingClientRect()
  const dx=(p.x+(offset?.left||0)-rect.left-rect.width*.55)/rect.width
  const dy=(p.y+(offset?.top||0)-rect.top-rect.height*.41)/rect.height
  const yaw=.97*Math.tanh(dx*1.85),pitch=.39*Math.tanh(dy*2.15)
  this.nextLook=now+2400
  this.lockUntil=now+64
  if(Math.abs(yaw-.68-this.to[0])<.105&&Math.abs(pitch-this.to[1])<.07)return
  this.from=this.to
  this.to=[yaw-.68,pitch,-yaw*.06+(Math.random()-.5)*.115]
  this.changed=now
  this.lockUntil=now+245+Math.random()*235
 }
 dress(state){
  this.target=state.fed?1:state.growth||0
  this.lastChild.textContent=state.hat&&state.hat!=='None'?state.hat.split(' ')[0]:''
  this.dirty=true
 }
 react(kind){
  this.kind=kind;this.when=performance.now();this.rested=false
  if(motion.matches)this.animate([{filter:'brightness(1.16)'},{filter:'none'}],300)
 }
 draw(now){
  const n=this.n,depth=this.depth,pixels=this.img.data,g=this.level
  const groups=this.groups
  groups.fill(0);depth.fill(-1e4);pixels.fill(0)
  // Fixate between short neck movements. Blinks have an independent clock.
  const t=now/1000,age=motion.matches?10:(now-this.when)/1000
  const peek=(now-(this.peek||-10000))/1000
  if(now>=this.nextLook&&!motion.matches&&!this.flying&&peek>2&&age>1){
   this.from=this.to
   this.to=[Math.random()*.59-.43,Math.random()*.23-.10,Math.random()*.30-.15]
   this.changed=now
   this.lockUntil=now+170
   this.nextLook=now+(Math.random()<.25?440:2100)+Math.random()*2550
  }
  if(now>=this.nextBlink){
   this.blinked=now;this.nextBlink=now+2600+Math.random()*4600
  }
  const blink=motion.matches?1:max(.05,min(1,Math.abs(now-(this.blinked||-10000)-61)/59))
  const [look,pitch,roll]=motion.matches?[0,0,0]:mix(this.from,this.to,ease((now-this.changed)/106))
  const hold=(x,start,end,attack=.09,release=.125)=>ease((x-start)/attack)-ease((x-end)/release)
  const scan=-.98*hold(peek,0,.63,.12,.115)+.24*hold(peek,.63,1.34,.115,.12)
  const inspect=hold(age,0,.55),tilt=this.kind==='hint'||this.kind==='inspect'
  const side=this.kind==='inspect'?this.side:-1
  const peck=tilt?0:hold(age,.03,.135,.079,.095)+(this.kind==='feed'?.72*hold(age,.31,.412,.07,.095):0)
  const alert=tilt?0:hold(age,.24,.66)
  const focus=tilt?inspect:alert
  const yaw=this.flying?.25:.83
  const body=joint(null,[-.105,0,0],0,yaw,0)
  const shift=.14*min(0,look)*(1-focus)
  const head=joint(body,[shift,.44+.088*focus-.29*peck,.43+shift+.19*peck+.07*focus],
   roll*(1-focus)+scan*.105+(tilt?side*.29*inspect:0),
   -.15+look*(1-focus)+scan+(tilt?(side*.41-.29)*inspect:-.32*alert),
   pitch*(1-focus)+.57*peck-.10*alert)
  const joints={body,head,jaw:joint(head,[0,-.191-.048*peck,.84],0,0,peck*.18)}
  const flap=this.flying?1:0
  for(const s of [-1,1]){
   joints['wing'+s]=joint(body,[.716*s,-.19,0],s*(.11+flap*(1.22+.64*sin(t*29))))
   joints['foot'+s]=joint(body,[.31*s,0,0],0,s*.09)
   joints['eye'+s]=joint(head,[.392*s,.048,.797])
  }
  const down=mix([255,218,82],[255,246,218],g)
  const palette={...colors,down,bib:mix(down,[255,250,212],.52),crest:mix([255,187,25],[239,57,33],g)}
  const scale=n/4.15,cy=n*.533
  const hat=joint(head,[0,1.06,0])
  this.lastChild.style.cssText='left:'+(50+hat.p[0]*100/4.15)+'%;top:'+(53.3-hat.p[1]*100/4.15)+'%;transform:translate(-50%,-55%) rotate('+(-Math.atan2(head.m[1][0],head.m[0][0]))+'rad)'
  for(const part of parts){
   let base=joints[part.joint],r=part.r,p=part.p
   if(part.joint.startsWith('eye')){
    if(part.paint==='light'&&blink<.65)continue
    r=[r[0],r[1]*blink,r[2]];p=[p[0],p[1]*blink,p[2]]
   }
   const {m,p:[X,Y,Z]}=joint(base,p,...part.rot)
   const cx=n*.5+X*scale,yy=cy-Y*scale
   const ext=m.slice(0,2).map(row=>scale*(part.cone?1.5:1)*sqrt(row.reduce((sum,v,i)=>sum+(v*r[i])**2,0)))
   const q=mul(m.map(row=>row.map((v,i)=>v*(part.cone&&i===2?-1:1)/r[i]**2)),transpose(m))
   const [[A,B,C],[,D,E],[,,F]]=q
   const rgb=palette[part.paint],flat=['eye','light','blush'].includes(part.paint)
   const feather=part.paint==='down'||part.paint==='bib'
   const group=flat?9:part.joint.startsWith('foot')?1:
    part.joint==='body'?2:part.joint.startsWith('wing')?3:part.paint==='crest'?4:
    part.paint==='down'?5:6
   const x0=max(0,Math.floor(cx-ext[0])),x1=min(n,Math.ceil(cx+ext[0])),y1=min(n,Math.ceil(yy+ext[1]))
   for(let j=max(0,Math.floor(yy-ext[1]));j<y1;j++){
    const y=(yy-j)/scale
    for(let i=x0;i<x1;i++){
     const x=(i-cx)/scale
     // A tapered bill uses an elliptical cone with its base inside the head.
     const offset=part.cone?(m[0][2]*x+m[1][2]*y)/r[2]:0
     const b=C*x+E*y+(part.cone?m[2][2]/r[2]:0)
     const disc=b*b-F*(A*x*x+2*B*x*y+D*y*y-1+2*offset)
     if(disc<0)continue
     const nz=sqrt(disc),k=j*n+i
     let z=(nz-b)/F
     if(part.cone){
      const axis=m[2][2]/r[2]
      if(offset+axis*z<0||offset+axis*z>1)z=(-nz-b)/F
      if(offset+axis*z<0||offset+axis*z>1||!Number.isFinite(z))continue
     }
     if(z+Z<=depth[k])continue
     depth[k]=z+Z;groups[k]=group
     const nx=A*x+B*y+C*z,ny=B*x+D*y+E*z,l=1/sqrt(nx*nx+ny*ny+nz*nz)
     const light=part.cone?max(-.4,min(1,.38+4*y)):(-.4*nx+.64*ny+.64*nz)*l
     const high=max(0,light-.52)*2
     // Warm contact shade beneath the chin and where the wing folds.
     const shade=group===2?max(0,1-Math.abs(y+Y+.29)*2.6)*.18:0
     const low=max(0,.52-light)*.78+shade
     const v=k*4
     if(feather){
      pixels[v]=rgb[0]-low*(7+15*g)
      pixels[v+1]=rgb[1]+high*(25-17*g)-low*(53-16*g)
      pixels[v+2]=rgb[2]+high*(63-31*g)-low*(47+21*g)
     }else{
      pixels[v]=rgb[0];pixels[v+1]=rgb[1]+(flat?0:22*light-12)
      pixels[v+2]=rgb[2]+(flat?0:12*light)
     }
     pixels[v+3]=255
    }
   }
  }
  // Outline visible contours only. Keep the eyes and blush free of ink.
  const width=Math.round(.048*scale)
  for(let k=n*width;k<groups.length-n*width;k++){
   const id=groups[k]
   if(!id||id===9)continue
   if(groups[k-1]===id&&groups[k+1]===id&&groups[k-n]===id&&groups[k+n]===id)continue
   const radius=id===6||id===1?Math.round(width*.62):width
   for(let j=-radius;j<=radius;j++){
    const half=Math.floor(sqrt(radius*radius-j*j))
    for(let i=-half;i<=half;i++){
     const target=k+j*n+i
     if(groups[target]===id||groups[target]===9||depth[target]>=depth[k])continue
     const v=target*4
     pixels[v]=103;pixels[v+1]=54;pixels[v+2]=17;pixels[v+3]=255
    }
   }
  }
  this.ctx.putImageData(this.img,0,0)
 }
}
customElements.define('bawk-chick',Chick)
})()
