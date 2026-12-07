import test_bridge
bridge = test_bridge.bridge
import uuid

class FeatureTests(test_bridge.BridgeTests):
    # Only new cases; reuse fixture helpers without repeating inherited cases.
    def test_rewrite_goal_keeps_identity_assignments_and_archive(self):
        cid=self.client(); token=self.pair(cid)
        goal=self.call('goals',{'client_id':cid,'title':'Original goal','description':'Original description','mastery_criteria':'80%'},supervisor=True)[1]
        draft=self.draft(cid);draft.update(goal_id=goal['id'],publish=True)
        sid=self.call('sets',draft,supervisor=True)[1]['id']
        update={**goal,'title':'Next-level goal','description':'Revised description','mastery_criteria':'90% across 3 sessions'}
        status,result=self.call('goals',update,supervisor=True);self.assertEqual(status,200,result);self.assertEqual(result['id'],goal['id'])
        active=self.call('client',token=token)[1]['sets'][0];self.assertEqual(active['id'],sid);self.assertEqual(active['goal'],'Next-level goal')
        stored=self.call('workspace',supervisor=True)[1]['goals'][0];self.assertEqual(stored['description'],'Revised description');self.assertEqual(stored['mastery_criteria'],'90% across 3 sessions')
        self.assertEqual(self.call('goals',{**update,'title':' '},supervisor=True)[0],400)
        self.call('goals/archive',{'client_id':cid,'id':goal['id']},supervisor=True)
        archived=self.call('workspace',supervisor=True)[1]['goals'][0]['archived_at']
        self.call('goals',{**update,'title':'Reworded archived goal'},supervisor=True)
        self.assertEqual(self.call('workspace',supervisor=True)[1]['goals'][0]['archived_at'],archived)
        self.assertEqual(self.call('client',token=token)[1]['sets'],[])

    def test_individual_sets_take_priority_across_goals_with_unequal_history(self):
        cid=self.client();token=self.pair(cid)
        def make(title,goal):
            draft=self.draft(cid);draft.update(title=title,goal=goal,publish=True)
            return self.call('sets',draft,supervisor=True)[1]['id']
        def complete(sid):
            rid=self.call('practice',{'set_id':sid},token=token)[1]['run_id']
            self.call('attempt',{'set_id':sid,'run_id':rid,'problem_id':'p1','choice_id':'a','request_id':str(uuid.uuid4())},token=token)
            code,result=self.call('submit',{'set_id':sid,'run_id':rid,'answers':[{'problem_id':'p1','choice_id':'a'}]},token=token)
            self.assertEqual(code,200,result)
        appropriate=make('Appropriate vs Inappropriate','Appropriate responses')
        for _ in range(7):complete(appropriate)
        help1=make('Asking for help','Asking for help');help2=make('School setting','Asking for help')
        # New individual sets lead by attempt count, but the heavily practiced
        # set must also get a turn before either new set repeats.
        for expected in [help1,help2,appropriate,help1,help2,appropriate]:
            rows=self.call('client',token=token)[1]['sets']
            self.assertEqual({s['id'] for s in rows},{appropriate,help1,help2})
            self.assertEqual(rows[0]['id'],expected)
            complete(expected)

    def test_queue_preserves_each_sets_attempts_across_multiple_published_edits(self):
        cid = self.client(); token = self.pair(cid)
        def make(title, goal):
            draft = self.draft(cid)
            draft.update(title=title, goal=goal, publish=True)
            code, saved = self.call('sets', draft, supervisor=True)
            self.assertEqual(code, 200, saved)
            return saved['id']
        def complete(sid, count):
            for _ in range(count):
                code, started = self.call('practice', {'set_id': sid}, token=token)
                self.assertEqual(code, 200, started)
                run = started['run_id']
                code, attempt = self.call('attempt', {'set_id': sid, 'run_id': run,
                    'problem_id': 'p1', 'choice_id': 'a', 'request_id': str(uuid.uuid4())}, token=token)
                self.assertEqual(code, 200, attempt)
                code, submitted = self.call('submit', {'set_id': sid, 'run_id': run,
                    'answers': [{'problem_id': 'p1', 'choice_id': 'a'}]}, token=token)
                self.assertEqual(code, 200, submitted)
        def edit(sid):
            old = next(s for s in self.call('workspace', supervisor=True)[1]['sets'] if s['id'] == sid)
            code, saved = self.call('sets', {**old, 'publish': True}, supervisor=True)
            self.assertEqual(code, 200, saved)
            self.assertNotEqual(saved['id'], sid)
            return saved['id']

        asking_v1 = make('Ask for help', 'Asking for help')
        complete(asking_v1, 4)
        asking_v2 = edit(asking_v1)
        complete(asking_v2, 3)
        asking_v3 = edit(asking_v2)  # Latest version has zero rounds, logical set has seven.
        school_v1 = make('School setting', 'Asking for help')
        complete(school_v1, 5)
        school_v2 = edit(school_v1)  # Same goal, separate logical set with five rounds.
        hygiene = make('Hygiene', 'Daily living')
        complete(hygiene, 3)

        queued = self.call('client', token=token)[1]['sets']
        self.assertEqual([s['id'] for s in queued], [school_v2, asking_v3, hygiene])
        # Editing preserves historical responses but only exposes current assignments.
        workspace = self.call('workspace', supervisor=True)[1]
        self.assertEqual(len(workspace['responses']), 15)
        self.assertEqual({r['set_id'] for r in workspace['responses']},
                         {asking_v1, asking_v2, school_v1, hygiene})
        # A genuinely new set under that same goal starts at zero, independently.
        home = make('Home setting', 'Asking for help')
        queued = self.call('client', token=token)[1]['sets']
        self.assertEqual([s['id'] for s in queued], [home, hygiene, school_v2, asking_v3])

    def test_every_set_gets_a_turn_despite_unequal_lifetime_counts(self):
        cid = self.client(); token = self.pair(cid)
        def make(title, goal):
            draft = self.draft(cid)
            draft.update(title=title, goal=goal, publish=True)
            return self.call('sets', draft, supervisor=True)[1]['id']
        def complete(sid):
            run = self.call('practice', {'set_id':sid}, token=token)[1]['run_id']
            self.call('attempt', {'set_id':sid, 'run_id':run, 'problem_id':'p1',
                'choice_id':'a', 'request_id':str(uuid.uuid4())}, token=token)
            code, saved = self.call('submit', {'set_id':sid, 'run_id':run,
                'answers':[{'problem_id':'p1','choice_id':'a'}]}, token=token)
            self.assertEqual(code, 200, saved)
        appropriate = make('Appropriate vs Inappropriate', 'Responses')
        school = make('School-setting', 'Help')
        asking = make('Asking for help', 'Help')
        hygiene = make('Bathroom', 'Hygiene')
        # Reproduce the reported live history, including repeated Hygiene rounds.
        for sid, count in [(appropriate,10),(school,10),(asking,15),(hygiene,5)]:
            for _ in range(count): complete(sid)
        for rotation in range(3):
            seen = []
            for expected in (appropriate,school,asking,hygiene):
                queue = self.call('client', token=token)[1]['sets']
                self.assertEqual(queue[0]['id'], expected)
                self.assertEqual({s['id'] for s in queue}, {appropriate,school,asking,hygiene})
                # Refreshes and unfinished practice do not consume a turn.
                self.call('practice', {'set_id':expected}, token=token)
                self.assertEqual(self.call('client', token=token)[1]['sets'][0]['id'], expected)
                complete(expected); seen.append(expected)
            self.assertEqual(len(set(seen)), 4)
            bridge.initialize()  # Rotation survives restarts without a device cache.

    def test_new_lifecycle(self):
        cid=self.client(); other=self.client('Other'); token=self.pair(cid)
        goal=self.call('goals',{'client_id':cid,'title':'Tracing','mastery_criteria':'80% over 3 sessions'},supervisor=True)[1]
        draft={'client_id':cid,'goal_id':goal['id'],'goal':'Tracing','title':'Path','publish':True,'problems':[{'id':'t','mode':'tracing','scenario':'School','question':'Trace','trace_template':'school'}]}
        status,created=self.call('sets',draft,supervisor=True); self.assertEqual(status,200)
        sid=created['id']; self.assertEqual(self.call('client',token=token)[1]['sets'][0]['problems'][0]['trace_template'],'school')
        total=0
        for attempt,award in enumerate([30,15,10,7,6,5],1):
            run=self.call('practice',{'set_id':sid},token=token)[1]['run_id']
            body={'set_id':sid,'run_id':run,'answers':[{'problem_id':'t','trace':{'strokes':[[{'x':.1,'y':.1},{'x':.2,'y':.2}]],'coverage':1}}]}
            status,result=self.call('submit',body,token=token); self.assertEqual(status,200,result)
            total+=award; self.assertEqual(result['awarded_seeds'],award); self.assertEqual(result['earned_seeds'],total)
            self.assertEqual(result['results'][0]['independent'],None)
            self.assertEqual(self.call('submit',body,token=token)[1]['earned_seeds'],total)
        bridge.initialize(); self.assertEqual(self.call('client',token=token)[1]['earned_seeds'],total)
        self.assertEqual(self.call('goals/archive',{'client_id':cid,'id':goal['id']},supervisor=True)[0],200)
        self.assertEqual(self.call('client',token=token)[1]['sets'],[])
        self.assertEqual(self.call('practice',{'set_id':sid},token=token)[0],404)
        self.assertEqual(self.call('goals/restore',{'client_id':cid,'id':goal['id']},supervisor=True)[0],200)
        self.assertEqual(len(self.call('client',token=token)[1]['sets']),1)
        pairing=self.call('rbt/pair-code',{'client_ids':[cid,other],'provider_name':'Test RBT','credentials':'RBT','title':'Technician'},supervisor=True)[1]
        status,paired=self.call('rbt/pair',{'code':pairing['code']});self.assertEqual(status,200,paired);rbt=paired['token']
        self.assertEqual(self.call('rbt/pair',{'code':pairing['code']})[0],401)
        self.assertEqual(self.call('rbt/workspace',token=token)[0],401)
        self.assertEqual(self.call('client',token=rbt)[0],401)
        work=self.call('rbt/workspace',token=rbt)[1];self.assertEqual(len(work['clients']),2)
        body={'client_id':cid,'request_id':str(uuid.uuid4())}
        status,session=self.call('rbt/start',body,token=rbt);self.assertEqual(status,200,session)
        self.assertEqual(self.call('rbt/start',body,token=rbt)[1]['id'],session['id'])
        saved={'session_id':session['id'],'counts':[{'goal_id':goal['id'],'independent':3,'prompted':1,'no_response':0}],'fields':{'preparedness':'Calm'},'note_text':'Observed session. 75% independent.'}
        self.assertEqual(self.call('rbt/save',saved,token=rbt)[0],200)
        self.assertEqual(self.call('rbt/workspace',token=rbt)[1]['sessions'][0]['counts'][0]['independent'],3)
        submitted=self.call('rbt/submit',saved,token=rbt)[1];self.assertIsNotNone(submitted['ended_at'])
        self.assertEqual(self.call('rbt/submit',saved,token=rbt)[1]['ended_at'],submitted['ended_at'])
        self.assertEqual(self.call('rbt/save',saved,token=rbt)[0],409)
        notes=self.call('workspace',supervisor=True)[1]['session_notes'];self.assertEqual(len(notes),1);self.assertEqual(notes[0]['note_text'],saved['note_text'])
        unified=self.call('session-notes',supervisor=True)[1]['session_notes'];self.assertEqual(unified[0]['author_role'],'RBT');self.assertEqual(unified[0]['id'],submitted['id'])
        active=self.call('rbt/start',{'client_id':cid,'request_id':str(uuid.uuid4())},token=rbt);self.assertEqual(active[0],200)
        self.assertEqual(self.call('clients/delete',{'client_id':cid},supervisor=True)[0],200)
        self.assertEqual(self.call('client',token=token)[0],401)
        self.assertEqual(self.call('rbt/start',{'client_id':other,'request_id':str(uuid.uuid4())},token=rbt)[0],200)
        self.assertEqual(len(self.call('workspace',supervisor=True)[1]['clients']),1)

# unittest would otherwise execute inherited cases for this subclass as well.
for name in list(test_bridge.BridgeTests.__dict__):
    if name.startswith('test_'):
        setattr(FeatureTests,name,None)
