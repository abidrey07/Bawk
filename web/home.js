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

function hatch(){
 const cover=document.querySelector('#hatch'),video=cover.querySelector('video')
 const reduced=matchMedia('(prefers-reduced-motion: reduce)')
 const timeout=setTimeout(()=>finish(false),5000)
 let request
 function finish(peek){
  if(!cover.isConnected)return
  clearTimeout(timeout)
  cancelAnimationFrame(request)
  video.pause()
  cover.remove()
  document.body.classList.remove('incubating')
  if(peek&&!reduced.matches){
   hen.peek=performance.now()+380
   hen.animate([100,18,18,15,15,0,0].map((y,i)=>({transform:'translateY('+y+'%)',offset:[0,.15,.43,.48,.74,.85,1][i],easing:'ease-in-out'})),2580)
  }
 }
 if(reduced.matches)return finish(false)
 cover.querySelector('button').onclick=()=>finish(false)
 video.onended=()=>finish(true)
 video.onerror=()=>finish(false)
 video.muted=true
 video.src=innerWidth<innerHeight?'/portrait.mp4':'/flight.mp4'
 // Tie the reveal to playback so buffering cannot cut the close-up short.
 function reveal(){
  if(!cover.isConnected)return
  const progress=Math.max(0,Math.min(1,(video.currentTime-1.66)/.31))
  if(progress)cover.style.clipPath='inset(0 0 '+(100*progress*progress)+'% 0)'
  if(progress===1)return finish(true)
  request=requestAnimationFrame(reveal)
 }
 video.play().then(reveal).catch(()=>finish(false))
}
hatch()
