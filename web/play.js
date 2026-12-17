const {d,current,save,call,now,id}=Demo, screenEl=document.querySelector('#screen')
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const goals=c=>d.goals.filter(g=>g.client_id===c&&!g.deleted_at&&!g.archived_at)
const btn=(label,fn,cls='')=>{const b=document.createElement('button');b.textContent=label;b.className=cls;b.onclick=fn;screenEl.append(b);return b}
function page(title,sub=''){screenEl.className='';screenEl.innerHTML='<h1>'+esc(title)+'</h1><p>'+esc(sub)+'</p>'}
function bird(){
 const box=document.createElement('div'),chick=document.createElement('bawk-chick')
 box.className='bird';box.append(chick);screenEl.append(box);chick.dress(d)
}
function respond(kind){
 const chick=parent.document.querySelector('#hen')||document.querySelector('bawk-chick')
 chick?.react(kind)
}
function home(){
 const c=current(),sets=d.sets.filter(s=>s.published&&!s.deleted_at&&goals(c.id).some(g=>g.id===s.goal_id))
 page(c.name+' · Practice',d.seeds+' seeds earned')
 if(window===top||!location.search.includes("start"))bird()
 if(!sets.length){screenEl.insertAdjacentHTML('beforeend','<a href="/app">Assign practice in Supervisor →</a>');return}
 const s=sets.find(x=>x.id===d.next)||sets[0]
 if(window!==top&&new URLSearchParams(location.search).has('start')){
 history.replaceState(null,'','/practice')
 return round(s)
 }
 let pick=document.createElement('select');pick.setAttribute('aria-label','Assignment');sets.forEach(x=>pick.add(new Option(x.title,x.id)));pick.value=s.id;screenEl.append(pick)
 btn('Feed me · Start practice',()=>round(sets.find(x=>x.id===pick.value)),'primary')
 btn('Visit the shop',()=>location.href='/shop')
}
function round(s){
 let i=0,answers=[],results=[]
 function question(){
 const p=s.problems[i];page(p.question,s.title+' · '+(i+1)+' of '+s.problems.length)
 screenEl.className='question'
 screenEl.prepend(screenEl.querySelector('p'))
 if(window===top){bird();screenEl.prepend(screenEl.lastChild)}
 const scenario=document.createElement('h3');scenario.textContent=p.scenario;screenEl.insertBefore(scenario,screenEl.querySelector('h1'))
 let prompted=false
 const hint=document.createElement('p');hint.role='status';screenEl.append(hint)
 function next(text){
 answers.push({problem_id:p.id,text});results.push({problem_id:p.id,independent:p.mode==='multiple_choice'?!prompted:null})
 respond('feed')
 d.growth=Math.max(d.growth||0,(i+1)/s.problems.length)
 if(++i<s.problems.length){save();return question()}
 d.responses.unshift({id:id(),set_id:s.id,client_id:s.client_id,created:now(),answers,results});d.fed=true;d.seeds+=30;save()
 page('Your chicken is fed!','You earned 30 seeds. Your balance is '+d.seeds+'.');bird()
 btn('Choose a reward',()=>location.href='/shop','primary');btn('See progress',()=>location.href='/app');btn('Play again',home)
 }
 if(p.mode==='multiple_choice')p.choices.forEach(c=>btn(c.text,()=>{if(c.id===p.correct_choice_id)next(c.text);else{respond('hint');prompted=true;hint.textContent=p.hint||'Try another choice.'}}))
 else if(p.mode==='open_ended'){const t=document.createElement('textarea');t.placeholder='Type a sample answer';screenEl.append(t);btn('Send for review',()=>t.value.trim()?next(t.value):t.focus(),'primary')}
 else{
 let canvas=document.createElement('canvas');canvas.width=300;canvas.height=180;screenEl.append(canvas);let ctx=canvas.getContext('2d');ctx.font='130px Arial';ctx.textAlign='center';ctx.fillStyle='#ccc';ctx.fillText(({star:'☆',letter_a:'A',number_2:'2',school:'⌂'})[p.trace_template],150,138)
 let drawn=false;canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);ctx.beginPath()};canvas.onpointermove=e=>{if(!canvas.hasPointerCapture(e.pointerId))return;drawn=true;ctx.lineWidth=6;ctx.strokeStyle='#6376ee';ctx.lineTo(e.offsetX*300/canvas.clientWidth,e.offsetY*180/canvas.clientHeight);ctx.stroke()}
 btn('Finish tracing',()=>drawn?next('Tracing completed'):hint.textContent='Trace the shape first.');btn('Clear',question)}
 btn('Leave round',home,'leave')
 }question()
}
function shop(){
 page('Chicken shop',d.seeds+' seeds available');bird()
 for(const [item,cost] of [['None',0],['👑 Crown',40],['🎩 Top hat',30],['🌼 Flower',20],['🎓 Graduation cap',50]]){
 const owned=d.owned.includes(item)
 btn(item+' · '+(d.hat===item?'Equipped':owned?'Equip':cost+' seeds'),()=>{if(!owned){d.seeds-=cost;d.owned.push(item)}d.hat=item;save();shop()}).disabled=!owned&&cost>d.seeds}
 btn('Back to practice',()=>location.href='/practice','primary')
}
function sessions(){
 if(d.active)return running()
 page('RBT sessions','Choose a client to start a timed session.')
 d.clients.forEach(c=>btn(c.name+' · Start session',()=>{d.active={client_id:c.id,started_at:now(),author_role:'RBT',provider_name:'Demo RBT',counts:goals(c.id).map(g=>({goal_title:g.title,independent:0,prompted:0,no_response:0}))};save();running()}))
 btn('View history',()=>location.href='/notes.html')
}
function running(){
 const a=d.active;page(d.clients.find(c=>c.id===a.client_id)?.name||'Session','Session in progress')
 const timer=document.createElement('strong');screenEl.append(timer)
 function tick(){if(!timer.isConnected)return;timer.textContent=new Date((now()-a.started_at)*1000).toISOString().slice(11,19);setTimeout(tick,1000)}tick()
 for(const row of a.counts){
 const h=document.createElement('h3');h.textContent=row.goal_title;screenEl.append(h)
 for(const k of ['independent','prompted','no_response']){
 const line=document.createElement('div');line.className='counter';screenEl.append(line)
 const label=document.createElement('span');line.append(label)
 const update=()=>{label.textContent=k.replace('_',' ')+' · '+row[k];save()};update()
 for(const n of [-1,1]){const b=btn(n===1?'+':'−',()=>{row[k]=Math.max(0,row[k]+n);update()});b.ariaLabel=(n===1?'Add ':'Remove ')+k.replace('_',' ')+' for '+row.goal_title;line.append(b)}
 }}
 btn('Save draft',e=>{save();e.target.textContent='Draft saved in this tab'})
 btn('Review session note',()=>{page('Review session note','Submitting ends the session.')
 const t=document.createElement('textarea');t.value=a.note_text||a.counts.map(r=>r.goal_title+' — '+r.independent+' independent, '+r.prompted+' prompted, '+r.no_response+' no response.').join('\n');t.placeholder='Write a sample observation';t.oninput=()=>{a.note_text=t.value;save()};screenEl.append(t)
 btn('Submit & view archive',()=>{if(!t.value.trim())return t.focus();call('session-notes',{...a,note_text:t.value,ended_at:now()});delete d.active;save();location.href='/notes.html'},'primary');btn('Back to session',running)},'primary')
}
if(location.pathname==='/sessions')sessions();else if(location.pathname==='/shop')shop();else home()
