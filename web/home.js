const pages=[
['Supervisor','Set a goal','/app','🎯','Asking for help','Avery Morgan','Assign a question set or edit a goal.'],
['Client practice','Try the assignment','/practice','🐣','My zipper is stuck. What can I say?','At school','Answer a question and earn seeds to feed the chicken.'],
['Chicken shop','Spend the seeds','/shop','👑','A crown for Pip','60 seeds','Choose a new look for Avery’s chicken.'],
['RBT sessions','Record a trial','/sessions','⏱️','Asking for help','Avery Morgan','Count independent and prompted responses, then submit a note.'],
['Session notes','Review the session','/notes.html','📝','Avery asked for help with a zipper.','Session archive','Read the session history or write a new note.'],
['Family','Practice at home','/parent.html','🧩','Build something together','Home activity','Explore the family’s sample week and try a home activity.']]
const orbit=document.querySelector('#orbit')
;[[0,12,31,74,'Goal assigned'],[1,86,34,78,'Ready to play'],[4,21,56,62],[3,77,59,66],[5,8,74,59],[2,91,78,67],[1,37,78,71,'+30 seeds','🌻'],[0,62,82,78,'80% independent','📈'],[2,49,92,51,'','🕶️'],[5,27,90,46,'','🎲'],[4,74,94,44,'','📚'],[1,4,49,40,'','✏️'],[5,96,51,43,'','🏠']].forEach(([i,x,y,s,label,icon],j)=>{
 const a=document.createElement('a');a.href=pages[i][2];a.title=pages[i][0];a.setAttribute('aria-label',a.title)
 a.style.cssText='left:'+x+'%;top:'+y+'%;--s:'+s+'px;animation-delay:-'+j*.7+'s'
 a.innerHTML=(icon||pages[i][3])+(label?'<small>'+label+'</small>':'');orbit.append(a)
})
const views=document.querySelector('#views'),sample=document.querySelector('#sample')
function show(i){
 const [name,action,path,icon,title,sub,desc]=pages[i]
 Array.from(views.children).forEach((b,n)=>b.setAttribute('aria-pressed',i===n))
 sample.innerHTML='<section><b>'+icon+' &nbsp; '+name+'</b><p>'+sub+'</p><h3>'+title+'</h3>'+[
 '<div class="bars">'+[35,55,46,60,77,69,80].map(v=>'<i style="height:'+v+'%"></i>').join('')+'</div>',
 '<blockquote>“Can you help me, please?”</blockquote>','<center>👑<br>🐥</center>','<blockquote>Independent &nbsp; 4 &nbsp; · &nbsp; Prompted &nbsp; 1</blockquote>','<blockquote>Next time, try a different jacket.</blockquote>','<center>🧩</center>'][i]+'<p>'+desc+'</p><a class="dark" href="'+path+'">'+action+' →</a></section>'
}
pages.forEach(([name,,,icon],i)=>{const b=document.createElement('button');b.textContent=icon+'　'+name;b.onclick=()=>show(i);views.append(b)})
show(0)
