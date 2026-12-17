const frame=document.querySelector('iframe'), tabs=[...document.querySelectorAll('nav button')]
const hen=document.querySelector('#hen')
function sync(){
 const child=frame.contentWindow
 const path=child.location.pathname
 tabs.forEach(t=>t.setAttribute('aria-pressed',String(t.dataset.path===path)))
 const state=JSON.parse(sessionStorage.getItem('bawk-tour-4')||'{}')
 const src=state.fed?'/fed.svg':'/hen.svg'
 if(hen.getAttribute('src')!==src){
  hen.src=src
  hen.alt=state.fed?'Fully fed chicken':'Golden Bawk chick'
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches)hen.animate([{transform:'rotate(-8deg)'},{transform:'rotate(5deg)'},{transform:'none'}],{duration:500})
 }
 document.querySelector('#hat').textContent=state.hat&&state.hat!=='None'?state.hat.split(' ')[0]:''
}
let observer
frame.onload=()=>{
 sync()
 const doc=frame.contentDocument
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
