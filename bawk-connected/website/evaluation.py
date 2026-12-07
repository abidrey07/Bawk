"""Persisted rubric assessment, client retries, and supervisor corrections."""
import json
import time
import threading
import ai


# Bound memory while serializing only overlapping rounds; no database lock during AI.
_run_locks = [threading.Lock() for _ in range(64)]

def initialize(db):
    db.executescript('''
    CREATE TABLE IF NOT EXISTS open_attempts(request_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES practice_runs(id), problem_id TEXT NOT NULL, answer TEXT NOT NULL, review TEXT NOT NULL, created REAL NOT NULL);
    CREATE INDEX IF NOT EXISTS open_attempts_by_run ON open_attempts(run_id,problem_id);
    CREATE TABLE IF NOT EXISTS result_overrides(id INTEGER PRIMARY KEY, response_id TEXT NOT NULL, problem_id TEXT NOT NULL, supervisor_id TEXT NOT NULL, previous_result TEXT NOT NULL, result TEXT NOT NULL, created REAL NOT NULL);
    ''')


def history(db, run_id, problem_id):
    return [dict(request_id=r['request_id'], answer=r['answer'], review=json.loads(r['review']), created=r['created'])
            for r in db.execute('SELECT * FROM open_attempts WHERE run_id=? AND problem_id=? ORDER BY rowid', (run_id,problem_id))]


def progress(db, problem, run_id):
    rows = history(db,run_id,problem['id'])
    correct = bool(rows and rows[-1]['review']['assessment']=='meets_criteria')
    complete = correct or len(rows)>=3
    result = ('independent' if len(rows)==1 else 'prompted') if correct else ('no_response' if complete else None)
    return dict(problem_id=problem['id'], correct=correct, independent=result=='independent' if complete else None,
                prompted=result=='prompted', trial_result=result, complete=complete, attempts=len(rows),
                selected_text=rows[-1]['answer'] if rows else None,
                feedback=rows[-1]['review']['feedback'] if rows else '',
                needs_supervisor_review=bool(rows and rows[-1]['review']['assessment']=='uncertain'))


def evaluate(handler, db, body, get_run, text):
    # Allocate or resume the round in a short transaction.
    db.execute('BEGIN IMMEDIATE')
    cid = handler.device(db)
    if not cid:
        return handler.reply(401, {'error':'Please pair this device again.'})
    row = db.execute('SELECT * FROM sets WHERE id=? AND client_id=? AND published=1 AND deleted_at IS NULL AND goal_id IN (SELECT id FROM goals WHERE archived_at IS NULL AND deleted_at IS NULL)', (body.get('set_id'),cid)).fetchone()
    if not row:
        return handler.reply(404, {'error':'This set has changed. Close practice and refresh.'})
    problem = next((p for p in json.loads(row['problems']) if p['id']==body.get('problem_id') and p['mode']=='open_ended'),None)
    if not problem:
        raise ValueError('Choose an open-ended problem.')
    run = get_run(db,cid,row['id'],body.get('run_id'))
    if run['completed'] is not None:
        return handler.reply(409, {'error':'This round is complete. Open practice again.'})
    db.commit()
    with _run_locks[hash(run['id']) % len(_run_locks)]:
        return evaluate_round(handler,db,body,text,cid,row,problem,run)


def evaluate_round(handler, db, body, text, cid, row, problem, run):
    answer = text(body.get('text'),'Your answer',5000)
    request_id = text(body.get('request_id'),'Attempt ID',100)
    existing = db.execute('SELECT * FROM open_attempts WHERE request_id=?',(request_id,)).fetchone()
    if existing and (existing['run_id'],existing['problem_id'],existing['answer']) != (run['id'],problem['id'],answer):
        raise ValueError('Attempt ID was already used.')
    if db.execute('SELECT completed FROM practice_runs WHERE id=?',(run['id'],)).fetchone()[0] is not None:
        return handler.reply(409, {'error':'This round is complete. Open practice again.'})
    current = progress(db,problem,run['id'])
    if not existing and not current['complete']:
        language = db.execute('SELECT preferred_spoken_language FROM clients WHERE id=?',(cid,)).fetchone()[0]
        try:
            review = ai.review(problem,answer,language=language)
        except ai.AIError as exc:
            return handler.reply(503, {'error':str(exc)})
        db.execute('BEGIN IMMEDIATE')
        # Assignment edits or removal during a provider request must not save stale feedback.
        live = db.execute('SELECT s.problems,r.completed FROM sets s JOIN practice_runs r ON r.set_id=s.id JOIN clients c ON c.id=s.client_id JOIN goals g ON g.id=s.goal_id WHERE s.id=? AND r.id=? AND s.published=1 AND s.deleted_at IS NULL AND c.deleted_at IS NULL AND g.deleted_at IS NULL AND g.archived_at IS NULL',(row['id'],run['id'])).fetchone()
        if not live or live['completed'] is not None or live['problems'] != row['problems']:
            return handler.reply(409, {'error':'This practice changed during evaluation. Close practice and refresh.'})
        db.execute('INSERT INTO open_attempts VALUES (?,?,?,?,?,?)',(request_id,run['id'],problem['id'],answer,json.dumps(review),time.time()))
    result = progress(db,problem,run['id'])
    db.commit()
    return handler.reply(200,result)


def pending(db, supervisor_id):
    items = []
    runs = db.execute('SELECT r.*,s.problems FROM practice_runs r JOIN clients c ON c.id=r.client_id JOIN sets s ON s.id=r.set_id WHERE r.completed IS NULL AND c.supervisor_id=? AND EXISTS(SELECT 1 FROM open_attempts a WHERE a.run_id=r.id) ORDER BY r.created DESC',(supervisor_id,)).fetchall()
    for run in runs:
        problems = [p for p in json.loads(run['problems']) if p['mode']=='open_ended']
        attempts = {p['id']:history(db,run['id'],p['id']) for p in problems}
        results = [progress(db,p,run['id']) for p in problems if attempts[p['id']]]
        items.append(dict(id=None, run_id=run['id'], client_id=run['client_id'], set_id=run['set_id'], created=run['created'],
                          results=results, answers=[dict(problem_id=r['problem_id'],text=r['selected_text']) for r in results],
                          attempt_history=attempts, override_history=[], in_progress=True))
    return items


def override(handler, db, body, supervisor, summarize):
    row = db.execute('SELECT r.* FROM responses r JOIN clients c ON c.id=r.client_id WHERE r.id=? AND c.supervisor_id=?', (body.get('response_id'),supervisor['id'])).fetchone()
    if not row:
        return handler.reply(404, {'error':'Response not found.'})
    mark = body.get('trial_result')
    if mark not in ('independent','prompted','no_response'):
        raise ValueError('Choose independent, prompted, or no response.')
    results = json.loads(row['results'])
    result = next((r for r in results if r['problem_id']==body.get('problem_id')),None)
    if result is None:
        raise ValueError('Response problem not found.')
    previous = json.dumps(result)
    result.update(trial_result=mark, independent=mark=='independent', prompted=mark=='prompted', correct=mark!='no_response', supervisor_override=True)
    db.execute('INSERT INTO result_overrides(response_id,problem_id,supervisor_id,previous_result,result,created) VALUES (?,?,?,?,?,?)', (row['id'],result['problem_id'],supervisor['id'],previous,json.dumps(result),time.time()))
    db.execute('UPDATE responses SET results=? WHERE id=?',(json.dumps(results),row['id']))
    db.commit()
    return handler.reply(200,dict(results=results,summary=summarize(results)))
