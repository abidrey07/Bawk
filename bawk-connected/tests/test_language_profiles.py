"""Profile persistence and trusted language propagation across authenticated AI routes."""
import copy
import unittest
from unittest.mock import patch
import test_ai
import test_bridge

class LanguageProfileTests(unittest.TestCase):
    setUp = test_bridge.BridgeTests.setUp
    tearDown = test_bridge.BridgeTests.tearDown
    call = test_bridge.BridgeTests.call
    client = test_bridge.BridgeTests.client

    def test_preferences_persist_and_partial_updates_preserve_them(self):
        cid = self.client()
        code, result = self.call('clients', dict(id=cid, ethnicity='  Self-described identity  ', preferred_spoken_language=' Español '), supervisor=True)
        self.assertEqual(code, 200, result)
        self.assertEqual(result['ethnicity'], 'Self-described identity')
        self.assertEqual(result['preferred_spoken_language'], 'Español')
        self.call('clients', dict(id=cid, first_name='Updated'), supervisor=True)
        test_bridge.bridge.initialize()
        saved = self.call('workspace', supervisor=True)[1]['clients'][0]
        self.assertEqual(saved['preferred_spoken_language'], 'Español')
        self.assertEqual(saved['ethnicity'], 'Self-described identity')
        for field in ('ethnicity', 'preferred_spoken_language'):
            for invalid in ([], 'x' * 101):
                self.assertEqual(self.call('clients', dict(id=cid, **{field: invalid}), supervisor=True)[0], 400)
        cleared = self.call('clients', dict(id=cid, preferred_spoken_language=''), supervisor=True)[1]
        self.assertEqual(cleared['preferred_spoken_language'], '')

    def test_generation_uses_stored_language_and_ethnicity_but_grading_only_language(self):
        cid = self.client('Private client')
        self.call('clients', dict(id=cid, ethnicity='Self-described identity', preferred_spoken_language='Spanish', date_of_birth='2016-05-04', address='Private address', caregiver_1='Private caregiver'), supervisor=True)
        gid = self.call('goals', dict(client_id=cid, title='Ask for help', description='Request assistance at school', mastery_criteria='80% independent'), supervisor=True)[1]['id']
        body = dict(client_id=cid, goal_id=gid, title='Library practice', count=1, mode='multiple_choice', preferred_spoken_language='French', ethnicity='Untrusted identity', context='Ignored manual context')
        with patch.object(test_ai.ai, 'request', return_value=copy.deepcopy(test_ai.GENERATED)) as provider:
            code, draft = self.call('ai/generate', body, supervisor=True)
            self.assertEqual(code, 200, draft)
            self.assertIn('Spanish', str(provider.call_args))
            self.assertNotIn('French', str(provider.call_args))
            self.assertEqual(provider.call_args.args[1]['client_context']['self_described_ethnicity'], 'Self-described identity')
            self.assertIn('age_years', provider.call_args.args[1]['client_context'])
            self.assertNotIn('2016-05-04', str(provider.call_args))
            self.assertNotIn('Private address', str(provider.call_args))
            self.assertNotIn('Private caregiver', str(provider.call_args))
            self.assertNotIn('Untrusted identity', str(provider.call_args))
            self.assertNotIn('Ignored manual context', str(provider.call_args))
            self.assertEqual(provider.call_args.args[1]['problem_set_title'], 'Library practice')
            self.assertEqual(provider.call_args.args[1]['goal']['mastery_criteria'], '80% independent')
            self.assertNotIn('Private client', str(provider.call_args))
        p = dict(id='open', mode='open_ended', scenario='School', question='Help?', expected_response='Ayuda', acceptance_criteria='Ask for help', explanation='Ask')
        with patch.object(test_ai.ai, 'request', return_value=test_ai.REVIEW) as provider:
            code, result = self.call('ai/preview', dict(client_id=cid, goal_id=gid, problem=p, answer='Ayuda'), supervisor=True)
            self.assertEqual(code, 200, result)
            self.assertIn('Spanish', str(provider.call_args))
            self.assertNotIn('Self-described identity', str(provider.call_args))

if __name__ == '__main__':
    unittest.main()
