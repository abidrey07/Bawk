const Demo=(()=>{
 const key='bawk-tour-4',now=()=>Date.now()/1000,id=()=>crypto.randomUUID()
 const questions=[
 ['Your coat zipper is stuck.','What can you say?','Can you help with my zipper?','I’ll hide my coat.','Ask someone to help with the zipper.'],
 ['A puzzle piece is missing.','How could you ask for help?','Could you help me find it?','The puzzle is finished.','Say what you need help finding.'],
 ['A friend is using the swing.','What could you say?','Can I go next?','Get off now!','Ask for the next turn.'],
 ['You missed a step at school.','What can you ask your teacher?','Could you show me again?','I know every step.','Ask to see the step again.']]
 function problem(n,open=false){
 const [scenario,question,good,bad,hint]=questions[n%questions.length]
 return {id:id(),scenario,question,hint,explanation:hint,mode:open?'open_ended':'multiple_choice',choices:[{id:'a',text:good},{id:'b',text:bad}].sort(()=>n%2?-1:0),correct_choice_id:'a',expected_response:good,acceptance_criteria:'Ask clearly for support or a turn.'}}
 function seed(){
 let clients=['Learner 1','Learner 2','Learner 3'].map((name,i)=>({id:'c'+i,name,first_name:name.split(' ')[0],last_name:name.split(' ')[1],preferred_spoken_language:'English'}))
 let goals=clients.flatMap(c=>['Asking for help','Taking turns'].map((title,i)=>({id:c.id+i,client_id:c.id,title,description:i?'Ask for a turn during a game.':'Ask for help when a task is difficult.',mastery_criteria:'80% independent over three sessions'})))
 let sets=goals.map((g,i)=>({id:'s'+i,client_id:g.client_id,goal_id:g.id,published:true,title:i%2?'At the playground':'At school',problems:i%2?[problem(2)]:[problem(0),problem(1),problem(3,true)]}))
 let responses=sets.flatMap((s,i)=>[2,3,2,4,3,4,5].map((v,j)=>({id:id(),set_id:s.id,client_id:s.client_id,created:now()-(6-j)*86400,results:Array.from({length:5},(_,k)=>({independent:k<(i%2?6-v:v),problem_id:s.problems[k% s.problems.length].id})),answers:j===6&&!(i%2)?[{problem_id:s.problems[2].id,text:'Can you show me again?'}]:[]})))
 let session_notes=['RBT','BCBA','Student analyst'].map((author_role,i)=>({author_role,provider_name:['Demo RBT','Demo supervisor','Demo analyst'][i],client_id:'c0',client_name:'Learner 1',started_at:now()-86400*i-3600,ended_at:now()-86400*i,note_text:['The learner asked for help with the zipper on four of five tries. We will try a different jacket next time.','Reviewed the school set and added a question about asking for a demonstration.','Practiced asking for a turn with a classroom swing.'][i],counts:[{goal_title:goals[i%2].title,independent:4-i,prompted:i+1,no_response:0}]}))
 return {clients,goals,sets,responses,session_notes,ai_reviews:[],supervisor:{first_name:'Demo',last_name:'Supervisor'},seeds:60,owned:['None'],hat:'None',selected:'c0'}}
 const d=JSON.parse(sessionStorage.getItem(key)||'null')||seed()
 const save=()=>sessionStorage.setItem(key,JSON.stringify(d)),current=()=>d.clients.find(c=>c.id===d.selected)||d.clients[0]||{id:'',name:'No clients'}
 save()
 const nav=document.createElement('div');nav.className='tourbar'
 nav.innerHTML='<a href="/"><img src="/favicon.svg" alt=""> Bawk</a>'+[['app','Supervisor'],['practice','Practice'],['shop','Shop'],['sessions','RBT sessions'],['notes.html','Notes'],['parent.html','Family']].map(([path,name])=>'<a href="/'+path+'" '+(location.pathname.replace('.html','')==='/'+path.replace('.html','')?'aria-current="page"':'')+'>'+name+'</a>').join('')+'<button>Reset demo ↻</button>'
 if(window===top)document.body.append(nav);else document.body.classList.add('embedded')
 nav.querySelector('button').onclick=()=>{if(confirm('Reset this tab to the original sample data?')){sessionStorage.removeItem(key);location.reload()}}
 const info=document.createElement('div');info.className='tourinfo';info.textContent='Interactive demo · Use fictional details only. Changes stay in this tab.';if(window===top)document.body.append(info)
 function call(path,b){
 if(!b)return structuredClone(d)
 let result={},[table,op]=path.split('/')
 if(['clients','goals','sets'].includes(table)){
 const item=d[table].find(x=>x.id===(path==='clients/delete'?b.client_id:b.id))
 if(op==='delete'){if(table==='clients'){if(d.active?.client_id===item.id)throw Error('Finish the active session first.');d.clients=d.clients.filter(c=>c!==item);}else item.deleted_at=now()}
 else if(op)item.archived_at=op==='archive'?now():null
 else{
 if(table==='clients'){b.first_name??=b.name.split(' ')[0];b.name=[b.first_name,b.last_name].filter(Boolean).join(' ')}
 if(table==='sets'){
 if(!b.title.trim()||!b.problems.length||b.problems.some(p=>!p.question.trim()||p.mode==='multiple_choice'&&(!p.correct_choice_id||p.choices.length<2||p.choices.some(c=>!c.text.trim()))))throw Error('Add a title, a question and complete choices with a correct answer.')
 b.published=b.publish}
 result=Object.assign(item||{},structuredClone(b),{id:b.id||id()})
 if(!item)d[table].push(result)
 if(table==='clients')d.selected=result.id
 if(table==='sets'&&b.publish)d.next=result.id
 }}
 if(path==='session-notes')d.session_notes.unshift({...b,client_name:d.clients.find(x=>x.id===b.client_id).name})
 if(path==='ai/generate')result={title:b.title||'Practice together',problems:Array.from({length:b.count},(_,i)=>problem(i,b.mode==='open_ended'||b.mode==='mixed'&&i%2))}
 if(path==='ai/feedback')result={hint:'Name what you need.',explanation:'A clear request helps someone understand.'}
 if(['ai/preview','ai/review'].includes(path))result={assessment:'uncertain',feedback:'Try naming the task.',rationale:'Sample review for the supervisor to check.',next_practice:'Ask for help in a different setting.'}
 if(path==='ai/review/save'){d.ai_reviews=d.ai_reviews.filter(x=>x.response_id!==b.response_id||x.problem_id!==b.problem_id);d.ai_reviews.push(b)}
 if(path==='responses/override'){const r=d.responses.find(x=>x.id===b.response_id).results.find(x=>x.problem_id===b.problem_id);r.trial_result=b.trial_result;r.independent=b.trial_result==='independent'}
 save();return structuredClone(result)}
 return {d,current,save,call,now,id,choose(value){d.selected=value;save()}}
})()
