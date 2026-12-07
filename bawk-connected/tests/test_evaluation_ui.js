// Supervisor history and correction behavior, without a browser or API credits.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const source = fs.readFileSync('website/dist/app.js', 'utf8');
const element = (tag, text = '', className = '') => ({
  tag, textContent:text, className, children:[], value:'',
  append(...children) {this.children.push(...children);},
  replaceChildren(...children) {this.children = children;}, setAttribute() {}
});
const container = element('div');
const attempts = [
  {answer:'I do not know.', created:100, review:{assessment:'not_yet', feedback:'Think about who can help.', rationale:'No request for help.'}},
  {answer:'Could you help me?', created:110, review:{assessment:'meets_criteria', feedback:'You asked for help clearly.', rationale:'Asks for assistance.'}}
];
const response = {id:'response-1', client_id:'client-1', set_id:'set-1', created:120,
  answers:[{problem_id:'problem-1', text:'Could you help me?'}],
  results:[{problem_id:'problem-1', trial_result:'prompted', independent:false}],
  attempt_history:{'problem-1':attempts}, override_history:[]};
const requests = [], messages = [];
let refreshes = 0;
const context = {
  $: id => {assert.equal(id, 'ai-responses'); return container;}, element,
  button:(title, onclick) => ({tag:'button', textContent:title, onclick, children:[]}), action:fn => fn(),
  clientId:'client-1', workspace:{responses:[response], sets:[{id:'set-1', title:'School help', goal_id:'goal-1', problems:[{id:'problem-1', mode:'open_ended', question:'What could you say?', acceptance_criteria:'Request assistance.'}]}], goals:[{id:'goal-1'}], ai_reviews:[]},
  reviewDrafts:new Map(), unsavedReviews:new Set(), status:message => messages.push(message),
  api:async (path, body) => {
    requests.push({path, body});
    assert.equal(path, 'responses/override');
    response.results[0].trial_result = body.trial_result;
    response.override_history.push({problem_id:'problem-1', created:130 + requests.length, result:JSON.stringify({trial_result:body.trial_result})});
    return {ok:true};
  },
  refresh:async () => {refreshes++; context.renderAIResponses();}
};
vm.createContext(context);
vm.runInContext(source.slice(source.indexOf('const assessmentLabels =')), context);
const flatten = node => [node, ...node.children.flatMap(flatten)];
const text = () => flatten(container).map(node => node.textContent).join('\n');
const checkHistory = () => {
  for (const attempt of attempts) {
    assert.ok(text().includes(attempt.answer), 'Each submitted answer remains visible');
    assert.ok(text().includes(`AI feedback: ${attempt.review.feedback}`), 'Each AI feedback remains visible');
    assert.ok(text().includes(`Reason: ${attempt.review.rationale}`), 'Evaluation rationale remains visible');
  }
  assert.ok(text().includes('Attempt 1')); assert.ok(text().includes('Attempt 2'));
};
(async () => {
  context.renderAIResponses(); checkHistory();
  assert.ok(text().includes('Trial result: prompted'));
  for (const trial_result of ['independent', 'prompted', 'no_response']) {
    const select = flatten(container).find(node => node.tag === 'select');
    assert.deepEqual(select.children.map(option => option.value), ['independent', 'prompted', 'no_response']);
    select.value = trial_result;
    await flatten(container).find(node => node.tag === 'button' && node.textContent === 'Save trial result').onclick();
    assert.deepEqual(JSON.parse(JSON.stringify(requests.at(-1))), {path:'responses/override', body:{client_id:'client-1', goal_id:'goal-1', response_id:'response-1', problem_id:'problem-1', trial_result}});
    checkHistory();
    assert.ok(text().includes(`Trial result: ${trial_result.replaceAll('_',' ')}`));
    assert.ok(text().includes(`Supervisor correction: ${trial_result.replaceAll('_',' ')}`));
  }
  assert.equal(refreshes, 3, 'Every correction reloads supervisor results');
  assert.equal(response.attempt_history['problem-1'], attempts, 'Manual corrections retain original history');
  assert.equal(messages.length, 3);
  context.workspace.pending_evaluations = [{...response, id:'unfinished-run', in_progress:true, created:140,
    answers:[{problem_id:'problem-1', text:'A pending answer.'}],
    results:[{problem_id:'problem-1', trial_result:'incorrect', independent:null}],
    attempt_history:{'problem-1':[{answer:'A pending answer.', created:140, review:{assessment:'not_yet', feedback:'Try asking someone.', rationale:'Another try is available.'}}]}, override_history:[]}];
  context.renderAIResponses();
  const pending = container.children.find(card => flatten(card).some(node => node.tag === 'summary' && node.textContent.includes('In progress')));
  assert.ok(pending, 'Unfinished practice appears before full submission');
  const pendingText = flatten(pending).map(node => node.textContent).join('\n');
  assert.ok(pendingText.includes('A pending answer.'));
  assert.ok(pendingText.includes('AI feedback: Try asking someone.'));
  assert.equal(flatten(pending).filter(node => node.tag === 'button' && node.textContent === 'Save trial result').length, 0, 'Incomplete practice cannot be manually finalized by completed-result controls');
  checkHistory();
  console.log('Supervisor shows every answer/AI feedback and saves all three corrections with refreshed, retained history.');
})().catch(error => {console.error(error); process.exitCode = 1;});
