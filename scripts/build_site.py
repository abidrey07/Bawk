"""Build only the public, browser-local demo."""
from pathlib import Path
import shutil, re
root = Path(__file__).resolve().parents[1]
out = root / 'public'
out.mkdir(exist_ok=True)
(out/'supervisor.js').unlink(missing_ok=True)
src = root / 'bawk-connected/website/dist'
for file in (root / 'web').iterdir():
    if file.is_file():
        shutil.copyfile(file, out / file.name)

for name in ('style.css','parent.css','parent.js'):
    shutil.copyfile(src/name,out/name)
for name in ('index','notes','parent'):
    page=(src/(name+'.html')).read_text()
    if name=='index':
        page=page.replace('./','/').replace('<script src="/supervisor.js" defer></script>','')
        page=page[:page.index('<section id="account-access"')]+page[page.index('<div id="supervisor-workspace"'):]
        page=page.replace('class="workspace" hidden','class="workspace"').replace('Welcome to Bawk','Practice plan').replace('Set a goal. Write questions. Send practice to your client.','Choose a goal, then edit the sample assignment or create your own.')
        page=page.replace('Check AI setup','About sample drafts').replace('AI uses the client’s age, preferred spoken language and self-described ethnicity, plus this set’s title and selected goal. Review generated questions before assigning.', 'This demo uses prewritten examples. Review them before assigning.')
        name='app'
    if name=='notes':
        page=re.sub('<p id="archive-login".*?</p>','<p id="archive-login" hidden></p>',page).replace('href="/"','href="/app"')
    if name=='parent':
        page=page.replace('<span class="chicken">🐥</span>', '<bawk-chick class="chicken"></bawk-chick>')
        page=page.replace('</head>', '<link rel="stylesheet" href="/chick.css"><script src="/flock.js"></script><script src="/chick.js"></script></head>')
        page=re.sub('<div class="prototype">.*?</div>','',page).replace('This prototype explores a family view. Parent sign-in and access controls are not connected yet.', 'Explore the sample week and try an activity together.')
        page=page.replace('Avery’s space','Learner 1').replace('Avery’s','the learner’s').replace('Avery','The learner').replace('Jordan Morgan','Demo family').replace('Hello, Jordan.','Family overview').replace('>JM<','>DF<').replace('>A<','>1<').replace('the learner’s little practice buddy','Practice buddy')
    page=re.sub('<header class="site-header">.*?</header>', '',page, flags=re.S)
    page=page.replace('<body>', '<body><script src="/demo.js"></script>').replace('</head>', '<link rel="stylesheet" href="/demo.css"></head>')
    (out/(name+'.html')).write_text(page)
for name in ('app','notes'):
    code=(src/(name+'.js')).read_text()
    start=code.index('async function api(')
    end=code.index('\n}',start)+2
    func='async function api(path,body){return Demo.call(path,body)}' if name=='app' else "async function api(body){return Demo.call('session-notes',body)}"
    code=code[:start]+func+code[end:]
    if name=='app':
        code=code.replace("const client = workspace.clients.find(c => c.id === clientId);","const client = workspace.clients.find(c => c.id === clientId); $('greeting').textContent=client ? client.name+'’s practice plan' : 'Choose a client';")
        code=re.sub(r"^.*\$\('pair'\).onclick.*$", """$('pair').onclick=()=>{$('pair-info').textContent='Demo device paired. Open Practice above to try this assignment.'};""",code,flags=re.M)
        code=re.sub(r"^  \$\('rbt-pair-info'\).textContent.*$", """  $('rbt-pair-info').textContent='Demo pairing complete. Open RBT sessions above.';""",code,flags=re.M)
        code=re.sub(r"^  \$\('ai-status'\).textContent = setup.*$", """  $('ai-status').textContent='Sample drafts and reviews are prewritten for this tour.';""",code,flags=re.M)
        code+="""\nclientId=Demo.current().id; refresh().then(()=>{const s=workspace.sets.find(x=>x.client_id===clientId && !x.deleted_at && x.published && workspace.goals.some(g=>g.id===x.goal_id&&!g.deleted_at&&!g.archived_at)); if(s){setId=s.id;editingAssigned=true;$('save').hidden=true;$('publish').textContent='Save & update assignment';$('set-title').value=s.title;$('goal-input').value=s.goal_id;problems=structuredClone(s.problems);renderProblems()} });
"""
        code=code.replace('clientId = id; resetEditor()', 'clientId = id; Demo.choose(id); resetEditor()')
    code+="\nwindow.addEventListener('demo-reset',()=>{"+("dirty=profileDirty=false;unsavedReviews.clear()" if name=='app' else "changed=false")+"});"
    (out/(name+'.js')).write_text(code)
