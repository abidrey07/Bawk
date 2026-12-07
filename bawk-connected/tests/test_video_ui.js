// Exercise the video editor without a browser or provider credits.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const source = fs.readFileSync('website/dist/app.js', 'utf8');
const nodes = [];
const element = (tag, text = '') => {
  const node = {tag, textContent: text, children: [], style: {}, append(...children) {this.children.push(...children);}, replaceChildren(...children) {this.children = children;}, setAttribute() {}};
  nodes.push(node); return node;
};
let starts = 0, polls = 0, failed = false;
const requests = [];
const context = {
  element, videoDrafts: new Map(), clientId: 'client', dirty: false, problems: [], $: () => ({value:'goal'}),
  field: (title, value, change) => ({title, value, change}),
  button: (title, onclick) => ({title, onclick}), action: fn => fn(),
  aiGoal: () => 'goal', uid: () => `request-${starts + 1}`, status() {}, Date,
  api: async (path, body) => {
    requests.push({path, body});
    if (path === 'video/start') {starts++; if (failed) throw Error('Temporary network error'); return {video_id:'video-1',status:'PENDING',video_transcript:body.transcript};}
    if (path === 'video/poll') {polls++; return {video_id:'video-1',status:'SUCCEEDED',video_transcript:'A child requests help.'};}
  }
};
vm.createContext(context);
vm.runInContext(source.slice(source.indexOf('function attachVideoTools(')), context);
const find = title => nodes.flatMap(n => n.children).find(n => n.title === title);
(async () => {
  const problem = {id:'question',scenario:'Show a request for help.'};
  context.problems.push(problem);
  context.attachVideoTools(element('article'), problem);
  find('Accessible text description / transcript (learner language)').change('A child requests help.');
  failed = true;
  await assert.rejects(find('Generate video (uses paid Runway credits)').onclick(), /network/);
  failed = false;
  await find('Generate video (uses paid Runway credits)').onclick();
  assert.equal(requests[0].body.request_id, requests[1].body.request_id, 'Retry reuses billing idempotency key');
  await find('Refresh video status').onclick();
  assert.equal(starts, 2); assert.equal(polls, 1);
  assert.equal(problem.video_id, undefined, 'Successful clip requires explicit approval');
  find('Accessible text description / transcript (learner language)').change('A learner asks a teacher for help.');
  find('Approve video and description & attach').onclick();
  assert.equal(problem.video_id, 'video-1');
  assert.equal(problem.video_transcript, 'A learner asks a teacher for help.');
  assert.equal(context.dirty, true);
  find('Remove attached video').onclick();
  assert.equal(problem.video_id, undefined); assert.equal(problem.video_transcript, undefined);
  await assert.rejects(find('Refresh video status').onclick(), /five seconds/);
  console.log('Video editor action, retry, polling, approval, and removal checks passed.');
})().catch(error => {console.error(error);process.exitCode = 1;});
