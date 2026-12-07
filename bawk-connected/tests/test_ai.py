import copy
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
sys.path.insert(0,str(Path(__file__).parents[1]/'website'))
import ai
import test_bridge
REVIEW=dict(assessment='meets_criteria',feedback='You asked a clear question.',rationale='Requests the missing location.',next_practice='Practice another setting.')
GENERATED=dict(title='Help',problems=[dict(scenario='Your book is missing.',question='What can you say?',choices=['Help please.','No.'],correct_index=0,expected_response='',acceptance_criteria='',explanation='Ask for help.',hint='Who could help?')])
class AIFlowTests(unittest.TestCase):
    setUp=test_bridge.BridgeTests.setUp
    tearDown=test_bridge.BridgeTests.tearDown
    call=test_bridge.BridgeTests.call
    client=test_bridge.BridgeTests.client
    pair=test_bridge.BridgeTests.pair
    def test_drafts_review_persistence_and_isolation(self):
        cid=self.client('Private name');token=self.pair(cid)
        gid=self.call('goals',dict(client_id=cid,title='Help'),supervisor=True)[1]['id']
        payload=dict(client_id=cid,goal_id=gid,context='Short classroom sentences.',count=1,mode='multiple_choice')
        with patch.object(ai,'request',return_value=copy.deepcopy(GENERATED)) as request:
            self.assertEqual(self.call('ai/generate',payload)[0],401)
            self.assertEqual(self.call('ai/generate',payload,token=token)[0],401)
            self.assertEqual(self.call('ai/generate',{**payload,'count':11},supervisor=True)[0],400)
            self.assertEqual(request.call_count,0)
            code,draft=self.call('ai/generate',payload,supervisor=True)
            self.assertEqual(code,200);self.assertNotIn('Private name',str(request.call_args))
        self.assertEqual(self.call('workspace',supervisor=True)[1]['sets'],[])
        p=draft['problems'][0];self.assertEqual(p['correct_choice_id'],p['choices'][0]['id'])
        saved=self.call('sets',dict(client_id=cid,goal_id=gid,**draft,publish=True),supervisor=True)[1]
        public=self.call('client',token=token)[1]['sets'][0]['problems'][0]
        for key in ('hint','explanation','correct_choice_id'):self.assertNotIn(key,public)
        result=self.call('attempt',dict(set_id=saved['id'],problem_id=p['id'],choice_id=p['choices'][1]['id'],request_id='wrong'),token=token)[1]
        self.assertEqual(result['feedback'],p['hint'])
        with patch.object(ai,'request',return_value=dict(explanation='Clear praise.',hint='Think about help.')):
            self.assertEqual(self.call('ai/feedback',dict(client_id=cid,goal_id=gid,problem=p),supervisor=True)[0],200)
        p=dict(id='open',mode='open_ended',scenario='Put it there.',question='What could you ask?',expected_response='Where?',acceptance_criteria='Ask for the missing location.',explanation='Clarify.')
        draft['problems']=[p]
        saved=self.call('sets',dict(client_id=cid,goal_id=gid,**draft,publish=True),supervisor=True)[1]
        with patch.object(ai,'request',return_value=REVIEW):
            self.assertEqual(self.call('ai/preview',dict(client_id=cid,goal_id=gid,problem=p,answer='Which shelf?'),supervisor=True)[1],REVIEW)
        with patch.object(ai, 'request', return_value=REVIEW):
            self.assertEqual(self.call('evaluate', dict(set_id=saved['id'], problem_id='open', text='Which shelf?', request_id='open-attempt'), token=token)[0], 200)
        self.assertEqual(self.call('submit',dict(set_id=saved['id'],answers=[dict(problem_id='open',text='Which shelf?')]),token=token)[0],200)
        before=self.call('workspace',supervisor=True)[1]
        ids=dict(client_id=cid,goal_id=gid,response_id=before['responses'][0]['id'],problem_id='open')
        with patch.object(ai,'request',return_value=REVIEW):self.assertEqual(self.call('ai/review',ids,supervisor=True)[1],REVIEW)
        edited={**REVIEW,'feedback':'Supervisor edited.'}
        with patch.object(ai,'request',side_effect=AssertionError('Save must not spend credits')):
            for _ in range(2):self.assertEqual(self.call('ai/review/save',{**ids,'review':edited},supervisor=True)[0],200)
        test_bridge.bridge.initialize()
        after=self.call('workspace',supervisor=True)[1]
        self.assertEqual(before['responses'],after['responses']);self.assertEqual(len(after['ai_reviews']),1)
        self.assertEqual(after['ai_reviews'][0]['review'],edited)
        self.call('account/register',dict(name='Other',email='other@ai.test',password='other-pass-123'));self.cookie=self.last_cookie
        self.assertEqual(self.call('ai/review',ids,supervisor=True)[0],404)
        self.assertEqual(self.call('ai/review/save',{**ids,'review':edited},supervisor=True)[0],404)
        self.assertEqual(self.call('workspace',supervisor=True)[1]['ai_reviews'],[])
    def test_failure_preserves_work_and_open_generation(self):
        cid=self.client();gid=self.call('goals',dict(client_id=cid,title='Help'),supervisor=True)[1]['id']
        payload=dict(client_id=cid,goal_id=gid,context='Short sentences',count=1,mode='multiple_choice')
        with patch.object(ai,'settings',return_value=dict(OPENAI_API_KEY='',BAWK_AI_MODEL='gpt-4.1-mini')):
            self.assertEqual(self.call('ai/generate',payload,supervisor=True)[0],503)
            self.assertEqual(self.call('ai/status',{},supervisor=True)[1],dict(configured=False,model='gpt-4.1-mini'))
        bad=copy.deepcopy(GENERATED);bad['problems'][0]['correct_index']=7
        with patch.object(ai,'request',return_value=bad):self.assertEqual(self.call('ai/generate',payload,supervisor=True)[0],503)
        self.assertEqual(self.call('workspace',supervisor=True)[1]['sets'],[])
        good=copy.deepcopy(GENERATED);good['problems'][0].update(choices=[],correct_index=-1,expected_response='Help please.',acceptance_criteria='Request help.')
        with patch.object(ai,'request',return_value=good):
            code,result=self.call('ai/generate',{**payload,'mode':'open_ended'},supervisor=True)
            self.assertEqual(code,200);self.assertEqual(result['problems'][0]['acceptance_criteria'],'Request help.')
    def test_mixed_generation_requires_both_formats_and_rubrics(self):
        cid=self.client();gid=self.call('goals',dict(client_id=cid,title='Help'),supervisor=True)[1]['id']
        payload=dict(client_id=cid,goal_id=gid,context='Classroom practice',count=3,mode='mixed')
        choice={**copy.deepcopy(GENERATED['problems'][0]),'mode':'multiple_choice'}
        opened={**choice,'mode':'open_ended','choices':[],'correct_index':-1,
                'expected_response':'Please help me.','acceptance_criteria':'Politely request help; equivalent wording is accepted.'}
        result=dict(title='Mixed practice',problems=[choice,opened,choice])
        with patch.object(ai,'request',return_value=result) as request:
            code,draft=self.call('ai/generate',payload,supervisor=True)
            self.assertEqual(code,200)
            self.assertEqual([p['mode'] for p in draft['problems']],['multiple_choice','open_ended','multiple_choice'])
            self.assertEqual(request.call_args.args[1]['question_formats'],['multiple_choice','open_ended','multiple_choice'])
            self.assertEqual(self.call('ai/generate',{**payload,'count':1},supervisor=True)[0],400)
            self.assertEqual(request.call_count,1)
        for bad in [dict(title='Wrong mix',problems=[choice,choice,choice]),
                    dict(title='No rubric',problems=[choice,{**opened,'acceptance_criteria':''},choice]),
                    dict(title='Bad key',problems=[choice,{**opened,'correct_index':0},choice])]:
            with patch.object(ai,'request',return_value=bad):
                self.assertEqual(self.call('ai/generate',payload,supervisor=True)[0],503)
        self.assertEqual(self.call('workspace',supervisor=True)[1]['sets'],[])

class AIReviewTests(unittest.TestCase):
    def test_rubric_review_uncertainty_and_validation(self):
        problem=dict(mode='open_ended',question='Ask for help',expected_response='Help, please.',
                     acceptance_criteria='Request assistance; equivalent wording is accepted.')
        for assessment in ('meets_criteria','not_yet','uncertain'):
            with patch.object(ai,'request',return_value={**REVIEW,'assessment':assessment}) as request:
                self.assertEqual(ai.review(problem,'Could you assist me?')['assessment'],assessment)
                self.assertEqual(request.call_args.args[1]['learner_answer'],'Could you assist me?')
                self.assertIn('rubric',request.call_args.args[0])
        with patch.object(ai,'request') as request:
            for answer in ('',None,'x'*5001):
                with self.assertRaises(ValueError):ai.review(problem,answer)
            with self.assertRaises(ValueError):ai.review({**problem,'acceptance_criteria':''},'Help')
            request.assert_not_called()
        with patch.object(ai,'request',return_value={**REVIEW,'assessment':'correct'}):
            with self.assertRaises(ai.AIError):ai.review(problem,'Help')

class AITransportTests(unittest.TestCase):
    def test_payload_and_provider_failures(self):
        config=dict(OPENAI_API_KEY='secret-test-only',BAWK_AI_MODEL='gpt-4.1-mini')
        result=dict(status='completed',output=[dict(content=[dict(type='output_text',text=json.dumps(REVIEW))])])
        with patch.object(ai,'settings',return_value=config),patch.object(ai,'urlopen',return_value=io.BytesIO(json.dumps(result).encode())) as call:
            self.assertEqual(ai.request('Review',{},ai.REVIEW_SCHEMA),REVIEW)
            req=call.call_args.args[0];body=json.loads(req.data)
            self.assertEqual(req.full_url,'https://api.openai.com/v1/responses')
            self.assertFalse(body['store']);self.assertTrue(body['text']['format']['strict']);self.assertNotIn(config['OPENAI_API_KEY'],str(body))
        for error in [HTTPError('x',401,'secret-test-only',{},None),HTTPError('x',429,'secret-test-only',{},None),URLError('secret-test-only')]:
            with patch.object(ai,'settings',return_value=config),patch.object(ai,'urlopen',side_effect=error):
                with self.assertRaises(ai.AIError) as raised:ai.request('Review',{},ai.REVIEW_SCHEMA)
                self.assertNotIn('secret-test-only',str(raised.exception))
        for result in [dict(status='incomplete'),dict(status='completed',output=[dict(content=[dict(type='refusal')])]),dict(status='completed',output=[])]:
            with patch.object(ai,'settings',return_value=config),patch.object(ai,'urlopen',return_value=io.BytesIO(json.dumps(result).encode())):
                with self.assertRaises(ai.AIError):ai.request('Review',{},ai.REVIEW_SCHEMA)
