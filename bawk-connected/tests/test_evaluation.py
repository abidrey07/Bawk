import sys
from pathlib import Path
import unittest
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parents[1]/'website'))
import ai
import test_bridge

REVIEW = dict(assessment='meets_criteria',feedback='You requested help.',rationale='Meets the rubric.',next_practice='Another setting.')

class EvaluationTests(unittest.TestCase):
    setUp = test_bridge.BridgeTests.setUp
    tearDown = test_bridge.BridgeTests.tearDown
    call = test_bridge.BridgeTests.call
    client = test_bridge.BridgeTests.client
    pair = test_bridge.BridgeTests.pair

    def prepare(self):
        cid=self.client(); token=self.pair(cid)
        p=dict(id='written',mode='open_ended',scenario='You cannot find a book.',question='What can you say?',expected_response='Can you help?',acceptance_criteria='Request assistance.',explanation='Request help.')
        sid=self.call('sets',dict(client_id=cid,goal='Help',title='Help at school',problems=[p],publish=True),supervisor=True)[1]['id']
        rid=self.call('practice',dict(set_id=sid),token=token)[1]['run_id']
        return cid,token,sid,rid

    def attempt(self, token,sid,rid,number,assessment='not_yet', answer=None):
        with patch.object(ai,'request',return_value={**REVIEW,'assessment':assessment}) as provider:
            status,result=self.call('evaluate',dict(set_id=sid,run_id=rid,problem_id='written',text=answer or f'Answer {number}',request_id=f'{rid}-{number}'),token=token)
            return status,result,provider.call_count

    def submit(self,token,sid,rid,answer):
        return self.call('submit',dict(set_id=sid,run_id=rid,answers=[dict(problem_id='written',text=answer)]),token=token)

    def test_first_success_retry_success_and_no_response(self):
        for success_at in (1,2,3,None):
            cid,token,sid,rid=self.prepare()
            self.assertEqual(self.submit(token,sid,rid,'Unchecked')[0],400)
            for n in range(1,(success_at or 3)+1):
                status,result,calls=self.attempt(token,sid,rid,n,'meets_criteria' if n==success_at else 'not_yet')
                self.assertEqual((status,calls),(200,1)); self.assertEqual(result['attempts'],n)
                self.assertEqual(result['complete'],n==(success_at or 3))
            expected = ('independent' if success_at==1 else 'prompted') if success_at else 'no_response'
            self.assertEqual(result['trial_result'],expected)
            # A replay neither spends another API call nor consumes another attempt.
            replay=self.attempt(token,sid,rid,n)
            self.assertEqual(replay[2],0);self.assertEqual(replay[1],result)
            extra=self.attempt(token,sid,rid,4)
            self.assertEqual(extra[2],0);self.assertEqual(extra[1],result)
            restored=self.call('practice',dict(set_id=sid),token=token)[1]['results'][0]
            self.assertEqual(restored,result)
            self.assertEqual(self.submit(token,sid,rid,'Altered')[0],400)
            code,saved=self.submit(token,sid,rid,f'Answer {n}')
            self.assertEqual(code,200);self.assertEqual(saved['results'][0]['trial_result'],expected)
            self.assertEqual(saved['summary']['prompted'],int(expected=='prompted'))
            self.assertEqual(saved['summary']['no_response'],int(expected=='no_response'))
            completed=self.call('workspace',supervisor=True)[1]['responses'][0]
            self.assertEqual(len(completed['attempt_history']['written']),n)
            self.assertEqual(completed['attempt_history']['written'][0]['review']['feedback'],REVIEW['feedback'])

    def test_failed_provider_uncertain_and_request_ownership(self):
        cid,token,sid,rid=self.prepare()
        body=dict(set_id=sid,run_id=rid,problem_id='written',text='Help',request_id='network-retry')
        with patch.object(ai,'request',side_effect=ai.AIError('Unavailable')):
            self.assertEqual(self.call('evaluate',body,token=token)[0],503)
        with patch.object(ai,'request',return_value={**REVIEW,'assessment':'uncertain'}):
            code,result=self.call('evaluate',body,token=token)
        self.assertEqual((code,result['attempts']),(200,1));self.assertTrue(result['needs_supervisor_review'])
        self.assertFalse(result['complete'])
        pending=self.call('workspace',supervisor=True)[1]['pending_evaluations']
        self.assertEqual(len(pending),1);self.assertEqual(pending[0]['attempt_history']['written'][0]['answer'],'Help')
        self.assertEqual(self.call('practice',dict(set_id=sid),token=token)[1]['results'][0],result)
        self.assertEqual(self.call('evaluate',{**body,'text':'Changed'},token=token)[0],400)
        other=self.client('Other');other_token=self.pair(other)
        self.assertEqual(self.call('evaluate',body,token=other_token)[0],404)
        self.assertEqual(self.call('evaluate',body)[0],401)

    def test_supervisor_override_audit_and_isolation(self):
        cid,token,sid,rid=self.prepare()
        self.attempt(token,sid,rid,1,'meets_criteria')
        self.submit(token,sid,rid,'Answer 1')
        before=self.call('workspace',supervisor=True)[1]['responses'][0]
        body=dict(response_id=before['id'],problem_id='written',trial_result='no_response')
        self.assertEqual(self.call('responses/override',body,token=token)[0],401)
        self.assertEqual(self.call('responses/override',{**body,'trial_result':'invalid'},supervisor=True)[0],400)
        for mark in ('no_response','prompted','independent'):
            code,result=self.call('responses/override',{**body,'trial_result':mark},supervisor=True)
            self.assertEqual(code,200);self.assertEqual(result['results'][0]['trial_result'],mark)
        test_bridge.bridge.initialize()
        after=self.call('workspace',supervisor=True)[1]['responses'][0]
        self.assertEqual(before['answers'],after['answers'])
        self.assertEqual(before['attempt_history'],after['attempt_history'])
        self.assertEqual(len(after['override_history']),3)
        self.call('account/register',dict(name='Other',email='other@evaluation.test',password='another-password'));self.cookie=self.last_cookie
        self.assertEqual(self.call('responses/override',body,supervisor=True)[0],404)

    def test_provider_wait_allows_other_writes_and_serializes_retries(self):
        cid,token,sid,rid=self.prepare()
        entered=threading.Event();release=threading.Event()
        body=dict(set_id=sid,run_id=rid,problem_id='written',text='Help',request_id='concurrent')
        def provider(*args,**kwargs):
            entered.set();self.assertTrue(release.wait(8));return REVIEW
        with patch.object(ai,'request',side_effect=provider) as mocked, ThreadPoolExecutor(max_workers=2) as pool:
            first=pool.submit(self.call,'evaluate',body,token)
            try:
                self.assertTrue(entered.wait(3))
                second=pool.submit(self.call,'evaluate',body,token)
                self.assertEqual(self.call('goals',dict(client_id=cid,title='Concurrent update'),supervisor=True)[0],200)
            finally:
                release.set()
            self.assertEqual(first.result()[0],200)
            self.assertEqual(second.result()[1],first.result()[1])
            self.assertEqual(mocked.call_count,1)

    def test_assignment_removed_during_assessment_does_not_save_attempt(self):
        cid,token,sid,rid=self.prepare()
        entered=threading.Event();release=threading.Event()
        def provider(*args,**kwargs):
            entered.set();self.assertTrue(release.wait(8));return REVIEW
        with patch.object(ai,'request',side_effect=provider), ThreadPoolExecutor(max_workers=1) as pool:
            request=pool.submit(self.call,'evaluate',dict(set_id=sid,run_id=rid,problem_id='written',text='Help',request_id='stale'),token)
            try:
                self.assertTrue(entered.wait(3))
                self.assertEqual(self.call('sets/delete',dict(id=sid,client_id=cid),supervisor=True)[0],200)
            finally:
                release.set()
            self.assertEqual(request.result()[0],409)
        with test_bridge.bridge.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM open_attempts').fetchone()[0],0)
