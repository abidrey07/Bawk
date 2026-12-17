const feed=document.querySelector('#feed'), hen=document.querySelector('#hen')
let timer, count=0
feed.onclick=()=>{
 clearTimeout(timer)
 const label=feed.querySelector('b')
 label.textContent=['Peck!','Bawk!','One more?'][count++%3]
 if(!matchMedia('(prefers-reduced-motion: reduce)').matches){
  hen.animate([{transform:'rotate(0)'},{transform:'rotate(19deg) translateY(4%)',offset:.36},{transform:'rotate(-4deg)'},{transform:'rotate(0)'}],{duration:620,easing:'ease-in-out'})
  for(let x of [-30,0,30]){
   const seed=document.createElement('i')
   feed.parentNode.append(seed)
   seed.animate([{transform:'translate(0,0)'},{transform:'translate('+x+'px,-85px)'},{transform:'translate(0,-35px)',opacity:0}],{duration:470}).onfinish=()=>seed.remove()
  }
 }
 timer=setTimeout(()=>label.textContent='Feed me!',1350)
}
