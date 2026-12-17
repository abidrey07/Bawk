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
const colors={bill:[255,149,29],orange:[237,91,17],blush:[255,137,86],eye:[48,27,21],light:[255,255,255],freckle:[160,70,13]}
class Chick extends HTMLElement{
 connectedCallback(){
  if(this.canvas)return
  this.innerHTML='<canvas aria-hidden="true"></canvas><span aria-hidden="true"></span>'
  this.tabIndex=0;this.setAttribute('role','button');this.setAttribute('aria-label','Play with the chicken')
  const canvas=this.canvas=this.firstChild
  const n=this.n=canvas.width=canvas.height=this.id==='hen'?416:288
  this.ctx=canvas.getContext('2d');this.img=this.ctx.createImageData(n,n);this.depth=new Float32Array(n*n)
  this.level=Number(this.getAttribute('growth')||0);this.target=this.level
  if(this.closest('.nest'))this.dress(JSON.parse(sessionStorage.getItem('bawk-tour-4')||'{}'))
  this.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();this.click()}}
  let count=0
  this.onclick=()=>this.react(['hop','tilt','spin'][count++%3])
  this.when=-10000
  this.visible=true
  this.observer=new IntersectionObserver(([entry])=>this.visible=entry.isIntersecting)
  this.observer.observe(this)
  let last=-100
  const update=now=>{
   if(!this.isConnected)return
   requestAnimationFrame(update)
   if(!this.visible||now-last<(this.flying||now-this.when<950?24:39))return
   if(motion.matches&&!this.dirty&&now-this.when>800&&this.rested)return
   last=now;this.rested=motion.matches&&now-this.when>600;this.dirty=false
   this.level+=(this.target-this.level)*(motion.matches?1:.13)
   this.draw(now)
  }
  update(performance.now())
 }
 disconnectedCallback(){this.observer?.disconnect()}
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
  depth.fill(-1e4);pixels.fill(0)
  const t=motion.matches?0:now/1000,u=min(1,(now-this.when)/850),wave=motion.matches?0:sin(PI*u)**2
  const gentle=this.kind==='hint'||this.kind==='tilt',hop=gentle?0:wave
  const spin=this.kind==='spin'&&!motion.matches?2*PI*ease(u):0
  const peek=motion.matches?0:(now-(this.peek||-10000))/1000
  const scan=peek>0?-.68*(ease(peek/.5)-ease((peek-.68)/.55))+.63*(ease((peek-.68)/.55)-ease((peek-1.38)/.48)):0
  const flap=this.flying?1:hop
  const blink=max(.045,1-1.1*max(0,1-Math.abs(t%3.65-2.6)/.115,1-Math.abs(t%7.3-2.93)/.09))
  const yaw=.32+.12*sin(t*.83)+spin
  const body=joint(null,[0,.32*hop+.025*sin(t*3),0],.045*sin(t*1.8),yaw,.09)
  const head=joint(body,[0,.46+.016*cos(3*t),.25],.065*sin(t*1.25)+scan*.24+(gentle?.42:0)*wave,
   -.14+.22*sin(.87*t)+scan+(gentle?-.42:.22)*wave,.055*sin(t*1.9)-hop*.28+wave*.18*sin(14*u))
  const joints={body,head,jaw:joint(head,[0,-.191-.09*wave,.84],0,0,wave*.34)}
  for(const s of [-1,1]){
   joints['wing'+s]=joint(body,[.716*s,-.19,0],s*(.11+.055*sin(3*t)+flap*(1.22+.64*sin(t*29))))
   joints['foot'+s]=joint(body,[.31*s,0,0],0,s*.09)
   joints['eye'+s]=joint(head,[.392*s,.048,.797])
  }
  const down=mix([255,204,48],[255,250,235],g)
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
   const ext=m.slice(0,2).map(row=>scale*sqrt(row.reduce((sum,v,i)=>sum+(v*r[i])**2,0)))
   const q=mul(m.map(row=>row.map((v,i)=>v/r[i]**2)),transpose(m))
   const [[A,B,C],[,D,E],[,,F]]=q
   const rgb=palette[part.paint],eye=part.paint==='eye',gloss=part.paint==='bill'||part.paint==='orange'
   const x0=max(0,Math.floor(cx-ext[0])),x1=min(n,Math.ceil(cx+ext[0])),y1=min(n,Math.ceil(yy+ext[1]))
   for(let j=max(0,Math.floor(yy-ext[1]));j<y1;j++){
    const y=(yy-j)/scale
    for(let i=x0;i<x1;i++){
     const x=(i-cx)/scale,b=C*x+E*y,disc=b*b-F*(A*x*x+2*B*x*y+D*y*y-1)
     if(disc<0)continue
     const nz=sqrt(disc),z=(nz-b)/F,k=j*n+i
     if(z+Z<=depth[k])continue
     depth[k]=z+Z
     const nx=A*x+B*y+C*z,ny=B*x+D*y+E*z,l=1/sqrt(nx*nx+ny*ny+nz*nz)
     const light=(-.48*nx+.71*ny+.51*nz)*l
     const shade=.65+.40*max(0,light+.1)+.093*ny*l
     const highlight=max(0,(-.293*nx+.42*ny+.858*nz)*l)
     const spec=(eye?90:gloss?80:33)*highlight**(eye?46:gloss?30:10)+max(0,(nx*.75+ny*.55-nz*.28)*l)**3*113
     const v=k*4
     pixels[v]=rgb[0]*(shade*.76+.24)+spec
     pixels[v+1]=rgb[1]*shade+spec
     pixels[v+2]=rgb[2]*(shade*1.24-.24)+spec
     pixels[v+3]=255
    }
   }
  }
  // Screen-space contact shadows under the chin, wings and feet.
  const offsets=[-n*3,3,-3,3*n,-n*9+4,-n*10-5,-n*18-8,-n*20+6]
  for(let k=0;k<depth.length;k++){
   const z=depth[k];if(z<-5)continue
   let ao=0
   for(let h=0;h<8;h++){
    const dz=depth[k+offsets[h]]-z
    if(dz>.061+h*.015&&dz<1.1)ao+=.042*(1-dz*.8)
   }
   pixels[4*k]*=1-ao*.73;pixels[4*k+1]*=1-ao;pixels[4*k+2]*=1-ao
  }
  this.ctx.putImageData(this.img,0,0)
 }
}
customElements.define('bawk-chick',Chick)
})()
