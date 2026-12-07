// Exercise generation through the existing editor, without provider calls.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const source = fs.readFileSync('website/dist/app.js', 'utf8');
const nodes = Object.fromEntries(['ai-check', 'ai-status', 'ai-generate', 'ai-count', 'ai-mode', 'set-title'].map(id => [id, {value:'', textContent:''}]));
nodes['ai-count'].value = '2'; nodes['ai-mode'].value = 'mixed'; nodes['set-title'].value = 'Library practice';
let failure = false, rendered = 0;
const requests = [];
const original = {id:'original', question:'Existing question'};
const context = {$: id => {assert.ok(nodes[id], `Unknown input ${id}`); return nodes[id];}, aiGoal: () => 'goal-1',
  action: fn => fn(), clientId:'client-1', problems:[original], dirty:false,
  status() {}, renderProblems() {rendered++;},
  api: async (path, body) => {requests.push({path, body}); if (failure) throw Error('API unavailable'); return {title:'AI title', problems:[{id:'new-1'}, {id:'new-2'}]};}};
vm.createContext(context);
const profileContext = {};
vm.createContext(profileContext);
vm.runInContext(source.match(/const profileFields = .*?;/)[0] + '\nglobalThis.fields = profileFields;', profileContext);
assert.equal(profileContext.fields.ethnicity, 'client-ethnicity');
assert.equal(profileContext.fields.preferred_spoken_language, 'preferred-spoken-language');
// Starting a fresh set must not reference the removed manual context input.
assert.doesNotMatch(source.slice(source.indexOf('function resetEditor()'), source.indexOf('function selectClient(')), /ai-context/);
vm.runInContext(source.slice(source.indexOf("$('ai-check').onclick"), source.indexOf('function attachAIFeedback(')), context);
(async () => {
  await nodes['ai-generate'].onclick();
  assert.equal(nodes['set-title'].value, 'Library practice');
  assert.equal(context.problems[0], original, 'Generation preserves existing editor questions');
  assert.equal(context.problems.length, 3); assert.equal(rendered, 1); assert.equal(context.dirty, true);
  assert.deepEqual(JSON.parse(JSON.stringify(requests[0].body)), {client_id:'client-1', goal_id:'goal-1', title:'Library practice', count:2, mode:'mixed'});
  failure = true;
  await assert.rejects(nodes['ai-generate'].onclick(), /API unavailable/);
  assert.equal(context.problems.length, 3, 'Failure preserves the full draft');
  assert.equal(nodes['ai-status'].textContent, 'API unavailable');
  context.problems = Array.from({length:29}, () => ({}));
  const calls = requests.length;
  await assert.rejects(nodes['ai-generate'].onclick(), /30 questions/);
  assert.equal(requests.length, calls, 'Question limit is checked before spending credits');
  console.log('Generation preserves editor questions/title, sends automatic context inputs, and safely handles failure/limits.');
})().catch(error => {console.error(error); process.exitCode = 1;});
