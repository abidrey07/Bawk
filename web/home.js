const frame=document.querySelector('iframe'), tabs=[...document.querySelectorAll('nav button')]
const hen=document.querySelector('#hen')
function sync(){
 const child=frame.contentWindow
 const path=child.location.pathname
 tabs.forEach(t=>t.setAttribute('aria-pressed',String(t.dataset.path===path)))
 const state=JSON.parse(sessionStorage.getItem('bawk-tour-4')||'{}')
 hen.dress(state)
}
let observer,watchedDocument
const watchDemo=e=>hen.watch(e,frame)
frame.onload=()=>{
 sync()
 const doc=frame.contentDocument
 watchedDocument?.removeEventListener('pointermove',watchDemo,true)
 watchedDocument=doc
 doc.addEventListener('pointermove',watchDemo,{passive:true,capture:true})
 observer?.disconnect()
 observer=new ResizeObserver(()=>{
 const height=Math.ceil(doc.body.getBoundingClientRect().height)
 frame.style.height=Math.max(330,Math.min(height,Math.max(530,window.innerHeight*.78)))+'px'
 })
 observer.observe(doc.body)
}
if(frame.contentDocument?.readyState==='complete'&&frame.contentWindow.location.pathname!=='blank')frame.onload()
window.addEventListener('storage',sync)
tabs.forEach(t=>t.onclick=()=>{
 if(t.getAttribute('aria-pressed')!=='true')frame.contentWindow.location.replace(t.dataset.path)
 else frame.contentWindow.scrollTo(0,0)
})
document.querySelector('#reset').onclick=()=>{
 if(confirm('Reset all six views and clear your sample changes?')){
 sessionStorage.removeItem('bawk-tour-4')
 frame.contentWindow.dispatchEvent(new Event('demo-reset'))
 frame.contentWindow.location.replace('/practice?start=1')
 }
}

async function hatch(){
 const cover=document.querySelector('#hatch'),shell=cover.querySelector('.shell')
 const delay=ms=>new Promise(done=>setTimeout(done,ms))
 const stop=new AbortController()
 const skip=new Promise(done=>stop.signal.onabort=done)
 cover.querySelector('button').onclick=()=>stop.abort()
 const play=(obj,keys,duration,easing='ease-in-out')=>{
  const anim=obj.animate(keys,{duration,easing,fill:'forwards'})
  stop.signal.addEventListener('abort',()=>anim.cancel(),{once:true})
  return anim.finished.catch(()=>{})
 }
 try{
  if(matchMedia('(prefers-reduced-motion: reduce)').matches)return
  const ready=document.readyState==='complete'?Promise.resolve():new Promise(done=>window.addEventListener('load',done,{once:true}))
  await Promise.race([skip,Promise.all([delay(980),Promise.race([ready,delay(5500)])])])
  if(stop.signal.aborted)return
  const angle=getComputedStyle(shell).transform
  shell.style.animation='none'
  await play(shell,[{transform:angle},{transform:'rotate(7deg)'},{transform:'rotate(-4deg)'},{transform:'none'}],210)
  if(stop.signal.aborted)return
  play(shell.firstChild,[{transform:'none'},{transform:'translate(-95px,-122px) rotate(-57deg)'},{transform:'translate(-165px,160px) rotate(-130deg)',opacity:0}],730)
  play(shell.lastChild,[{transform:'none'},{transform:'translate(50px,190px) rotate(46deg)',opacity:0}],590)
  hen.flying=true
  const flight=play(hen,[
   {transform:'translate(-50%,-50%) scale(.08)'},
   {transform:'translate(-50%,-52%) scale(.82)',offset:.33},
   {transform:'translate(-50%,-55%) scale(.96)',offset:.48},
   {transform:'translate(-50%,-65%) scale(1.85)',offset:.72},
   {transform:'translate(-50%,calc(-55vh - 145%)) scale(2.6)'}],1320,'linear')
  await Promise.race([delay(710),skip])
  if(stop.signal.aborted)return
  await Promise.all([flight,play(cover,[{clipPath:'ellipse(160% 130% at 50% 0)'},{clipPath:'ellipse(85% 0% at 50% 0)'}],620)])
 }finally{
  const skipped=stop.signal.aborted
  stop.abort();hen.flying=false;cover.remove();document.body.classList.remove('incubating')
  if(!skipped&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
   hen.peek=performance.now()+380
   hen.animate([100,18,18,15,15,0,0].map((y,i)=>({transform:'translateY('+y+'%)',offset:[0,.15,.43,.48,.74,.85,1][i],easing:'ease-in-out'})),2580)
  }
 }
}
hatch()
