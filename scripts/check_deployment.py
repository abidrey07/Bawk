"""End-to-end smoke check; uses and removes only its own generated test accounts.

Run from the repo root with .env.cloud from `vercel env pull`.
Never prints credentials, cookies, client records, or pairing codes.
"""
import json
import os
from pathlib import Path
import secrets
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
for line in (ROOT / '.env.cloud').read_text().splitlines():
    key, sep, value = line.partition('=')
    if sep and key.startswith('TURSO_'):
        os.environ[key] = json.loads(value) if value.startswith('"') else value
sys.path.insert(0, str(ROOT / 'bawk-connected' / 'website'))
import server

base = sys.argv[1] if len(sys.argv) > 1 else 'https://bawk-tau.vercel.app'
emails = []


def call(path, data=None, cookie='', token='', origin=None):
    headers = {'Content-Type': 'application/json', 'Origin': origin or base}
    if cookie:
        headers['Cookie'] = cookie
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = Request(base + '/api/' + path, headers=headers,
                      data=json.dumps(data).encode() if data is not None else None)
    try:
        with urlopen(request, timeout=60) as response:
            return response.status, json.load(response), response.headers.get('Set-Cookie', '')
    except HTTPError as exc:
        return exc.code, json.load(exc), ''


def register():
    email = 'deploy-' + uuid4().hex + '@example.invalid'
    emails.append(email)
    password = secrets.token_urlsafe(24)
    status, result, cookie = call('account/register', {'first_name': 'Deployment', 'last_name': 'Check', 'email': email, 'password': password})
    assert status == 200, ('Registration failed', status, result)
    assert all(flag in cookie for flag in ('Secure', 'HttpOnly', 'SameSite=Strict'))
    return cookie.split(';')[0], email, password


try:
    assert call('health')[:2] == (200, {'status': 'ok'})
    assert call('session')[1] == {'supervisor': None}
    cookie, email, password = register()
    assert call('session', cookie=cookie)[1]['supervisor']['email'] == email
    status, client, _ = call('clients', {'name': 'Temporary deployment check'}, cookie=cookie)
    assert status == 200, ('Client creation failed', status, client)
    cid = client['id']
    draft = {'client_id': cid, 'goal': 'Deployment check', 'title': 'Temporary practice', 'publish': True, 'problems': [
        {'id': 'p1', 'scenario': 'A check is running.', 'question': 'Is it working?', 'mode': 'multiple_choice',
         'choices': [{'id': 'a', 'text': 'Yes'}, {'id': 'b', 'text': 'No'}], 'correct_choice_id': 'a', 'explanation': 'The check passed.'}]}
    status, saved, _ = call('sets', draft, cookie=cookie)
    assert status == 200, ('Practice save failed', status, saved)
    assert len(call('workspace', cookie=cookie)[1]['sets']) == 1
    pairing = call('pair-code', {'client_id': cid}, cookie=cookie)[1]
    status, device, _ = call('pair', {'code': pairing['code']})
    assert status == 200
    snapshot = call('client', token=device['token'])[1]
    assert len(snapshot['sets']) == 1
    assert 'correct_choice_id' not in snapshot['sets'][0]['problems'][0]
    assert call('pair', {'code': pairing['code']})[0] == 401
    second, _, _ = register()
    assert call('workspace', cookie=second)[1]['clients'] == []
    assert call('clients', {'id': cid, 'name': 'Denied'}, cookie=second)[0] == 404
    assert call('account/profile', {}, cookie=cookie, origin='https://untrusted.example')[0] == 403
    assert call('account/logout', {}, cookie=cookie)[0] == 200
    assert call('session', cookie=cookie)[1]['supervisor'] is None
    status, _, signed_in = call('account/login', {'email': email, 'password': password})
    assert status == 200 and 'Secure' in signed_in
    print('Live checks passed: registration, login/logout, saved practice, device pairing, answer-key privacy, account isolation, and origin protection.')
finally:
    with server.connect() as db:
        for email in emails:
            account = db.execute('SELECT id FROM supervisors WHERE email=?', (email,)).fetchone()
            if not account:
                continue
            sid = account['id']
            for client in db.execute('SELECT id FROM clients WHERE supervisor_id=?', (sid,)).fetchall():
                cid = client['id']
                for table in ('devices', 'pairing', 'chicken_state', 'sets', 'goals'):
                    db.execute('DELETE FROM ' + table + ' WHERE client_id=?', (cid,))
                db.execute('DELETE FROM clients WHERE id=?', (cid,))
            db.execute('DELETE FROM supervisor_sessions WHERE supervisor_id=?', (sid,))
            db.execute('DELETE FROM supervisors WHERE id=?', (sid,))
            db.execute('DELETE FROM login_limits WHERE email=?', (email,))
    print('Temporary deployment accounts and records removed.')
