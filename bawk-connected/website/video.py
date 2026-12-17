"""Optional, server-only Runway video drafts; never expose provider URLs or keys."""
import json
import os
import re
import socket
import time
import threading
from pathlib import Path
from uuid import uuid4
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / 'data' / 'videos'
MAX_BYTES = 40 * 1024 * 1024
_gate = threading.BoundedSemaphore(1)

class VideoError(Exception):
    pass


def settings():
    if os.environ.get('VERCEL') == '1' or os.environ.get('BAWK_CLOUD') == '1':
        return ''  # Cloud video needs durable media storage before it can be enabled.
    config = {}
    path = ROOT / '.env'
    if path.exists():
        for line in path.read_text().splitlines():
            key, sep, value = line.partition('=')
            if sep and key.strip() == 'RUNWAYML_API_SECRET':
                config[key.strip()] = value.strip().strip('"').strip("'")
    return os.environ.get('RUNWAYML_API_SECRET', config.get('RUNWAYML_API_SECRET', ''))


def status():
    return dict(configured=bool(settings()), provider='Runway', model='gen4.5', duration=5,
                note='Video generation is available in the local app; cloud video storage is not configured.' if os.environ.get('VERCEL') == '1' else 'Optional paid Runway video generation. Review each clip before assigning it.')


def init_db(db):
    db.execute('''CREATE TABLE IF NOT EXISTS video_assets (
        id TEXT PRIMARY KEY, supervisor_id TEXT NOT NULL, client_id TEXT NOT NULL,
        goal_id TEXT NOT NULL, task_id TEXT, status TEXT NOT NULL,
        transcript TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL)''')


def _text(value, name, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f'{name} is required (maximum {limit} characters).')
    return value.strip()


def _request(path, payload=None):
    secret = settings()
    if not secret:
        raise VideoError('Add RUNWAYML_API_SECRET to website/.env to enable video generation.')
    req = Request('https://api.dev.runwayml.com/v1/' + path,
                  data=json.dumps(payload).encode() if payload is not None else None,
                  headers={'Authorization': 'Bearer '+secret, 'Content-Type':'application/json',
                           'X-Runway-Version':'2024-11-06'})
    try:
        with urlopen(req, timeout=30) as response:
            result = json.loads(response.read(1000000))
        if not isinstance(result, dict):
            raise ValueError()
        return result
    except HTTPError as exc:
        raise VideoError({401:'Runway rejected the API key.', 403:'Runway access is not available for this account.',
                          429:'Runway credits or request limit reached.', 400:'Runway rejected the video prompt.'}.get(exc.code,
                         'Runway is unavailable. Try again later.')) from None
    except (URLError, socket.timeout, TimeoutError, ValueError):
        raise VideoError('Could not complete the Runway request. Try again later.') from None


def _row(db, sid, cid, gid, video_id):
    row = db.execute('SELECT * FROM video_assets WHERE id=? AND supervisor_id=? AND client_id=? AND goal_id=?',
                     (video_id,sid,cid,gid)).fetchone()
    if not row:
        raise ValueError('Video draft not found for this client and goal.')
    return row


def _public(row):
    return dict(video_id=row['id'], status=row['status'], video_transcript=row['transcript'])


def start(db, sid, cid, gid, body):
    if not _gate.acquire(blocking=False):
        raise VideoError("A video request is already in progress. Wait and try again.")
    try:
        return _start(db,sid,cid,gid,body)
    finally:
        _gate.release()


def _start(db, sid, cid, gid, body):
    prompt = _text(body.get('prompt'), 'Video scene description', 2500)
    transcript = _text(body.get('transcript'), 'Accessible video description', 4000)
    language = _text(body.get('preferred_spoken_language') or 'en', 'Preferred language', 100)
    prompt = 'Educational fictional scene; no identifiable real people. Language for any visible words: '+language+'. '+prompt
    # A caller-supplied stable request id prevents accidental repeated paid renders.
    video_id = _text(body.get('request_id'), 'Video request ID', 100)
    if not re.fullmatch(r'[A-Za-z0-9_-]{8,100}', video_id):
        raise ValueError('Use a unique video request ID of 8–100 letters, numbers or hyphens.')
    existing = db.execute('SELECT * FROM video_assets WHERE id=?', (video_id,)).fetchone()
    if existing:
        return _public(_row(db,sid,cid,gid,video_id))
    now = time.time()
    db.execute('INSERT INTO video_assets VALUES (?,?,?,?,?,?,?,?,?)',
               (video_id,sid,cid,gid,None,'STARTING',transcript,now,now))
    db.commit()
    try:
        result = _request('image_to_video', dict(model='gen4.5', promptText=prompt,
                                               ratio='1280:720', duration=5))
        task_id = result.get('id')
        if not isinstance(task_id,str) or not re.fullmatch(r'[A-Za-z0-9-]{8,100}',task_id):
            raise VideoError('Runway returned an invalid task. Do not retry with a new ID until you check your Runway account.')
        db.execute('UPDATE video_assets SET task_id=?,status=?,updated=? WHERE id=?',
                   (task_id,'PENDING',time.time(),video_id))
        db.commit()
    except VideoError:
        db.execute('UPDATE video_assets SET status=? WHERE id=?', ('START_FAILED',video_id)); db.commit()
        raise
    return _public(_row(db,sid,cid,gid,video_id))


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _download(url, video_id):
    parsed = urlsplit(url)
    host = (parsed.hostname or '').lower()
    # Accept only provider's documented output CDN; no arbitrary URLs or redirects.
    if parsed.scheme != 'https' or not host.endswith('.cloudfront.net') or parsed.username or parsed.password or parsed.port not in (None,443):
        raise VideoError('Runway returned an unsupported media location.')
    MEDIA.mkdir(parents=True, exist_ok=True)
    target = MEDIA / (video_id + '.mp4')
    temporary = MEDIA / (video_id + '.' + str(uuid4()) + '.part')
    try:
        with build_opener(_NoRedirect()).open(Request(url), timeout=60) as response:
            if response.headers.get_content_type() not in ('video/mp4','application/octet-stream'):
                raise VideoError('Runway did not return a video file.')
            size = 0
            with temporary.open('wb') as output:
                while True:
                    chunk = response.read(65536)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > MAX_BYTES:
                        raise VideoError('Generated video exceeded the storage limit.')
                    output.write(chunk)
        with temporary.open('rb') as data:
            header = data.read(32)
        if size < 12 or header[4:8] != b'ftyp':
            raise VideoError('Runway returned an invalid MP4.')
        temporary.replace(target)
    except (URLError, socket.timeout, TimeoutError, OSError):
        raise VideoError('Could not save the generated video. Check status to retry the download.') from None
    finally:
        temporary.unlink(missing_ok=True)


def poll(db,sid,cid,gid,video_id):
    if not _gate.acquire(blocking=False):
        raise VideoError("A video request is already in progress. Wait and try again.")
    try:
        return _poll(db,sid,cid,gid,video_id)
    finally:
        _gate.release()


def _poll(db,sid,cid,gid,video_id):
    row = _row(db,sid,cid,gid,video_id)
    if row['status'] in ('SUCCEEDED','FAILED','CANCELED','START_FAILED','STARTING'):
        return _public(row)
    # Provider asks not to poll more frequently than every five seconds.
    if time.time() - row['updated'] < 5:
        return _public(row)
    result = _request('tasks/' + row['task_id'])
    state = result.get('status')
    if state not in ('PENDING','THROTTLED','RUNNING','SUCCEEDED','FAILED','CANCELED'):
        raise VideoError('Runway returned an unknown task status.')
    if state == 'SUCCEEDED':
        urls = result.get('output')
        if not isinstance(urls,list) or not urls or not isinstance(urls[0],str):
            raise VideoError('Runway did not return a video.')
        _download(urls[0],video_id)
    db.execute('UPDATE video_assets SET status=?,updated=? WHERE id=?', (state,time.time(),video_id)); db.commit()
    return _public(_row(db,sid,cid,gid,video_id))


def attachment(db,sid,cid,gid,video_id):
    row = _row(db,sid,cid,gid,video_id)
    if row['status'] != 'SUCCEEDED' or not (MEDIA / (row['id']+'.mp4')).is_file():
        raise ValueError('Wait for the video to finish before attaching it.')
    return dict(video_id=row['id'],video_transcript=row['transcript'])


def asset(db,video_id):
    row = db.execute('SELECT * FROM video_assets WHERE id=? AND status=?',(video_id,'SUCCEEDED')).fetchone()
    if not row:
        return None
    path = MEDIA / (row['id']+'.mp4')
    if not path.is_file():
        return None
    return dict(row, path=path)
