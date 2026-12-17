"""DB-API bridge to libSQL's stateful HTTPS API (Hrana v2).

Each context owns one stream. Writes share a real remote transaction;
commits close the stream so slow external API calls do not keep it alive.
"""
import base64
import json
import sqlite3
from urllib.parse import urlsplit, urljoin
from urllib.request import Request, urlopen
from urllib.error import URLError


class Row(tuple):
    def __new__(cls, columns, values):
        row = super().__new__(cls, values)
        row.columns = columns
        return row

    def keys(self):
        return self.columns

    def __getitem__(self, key):
        return super().__getitem__(self.columns.index(key) if isinstance(key, str) else key)


def encode(value):
    if value is None:
        return {'type': 'null'}
    if isinstance(value, (bool, int)):
        return {'type': 'integer', 'value': str(int(value))}
    if isinstance(value, float):
        return {'type': 'float', 'value': value}
    if isinstance(value, bytes):
        return {'type': 'blob', 'base64': base64.b64encode(value).decode()}
    if isinstance(value, str):
        return {'type': 'text', 'value': value}
    raise TypeError('Unsupported database parameter')


def decode(value):
    kind = value['type']
    if kind == 'null':
        return None
    if kind == 'integer':
        return int(value['value'])
    if kind == 'float':
        return float(value['value'])
    if kind == 'blob':
        return base64.b64decode(value['base64'])
    return value['value']


class Cursor:
    def __init__(self, result=None):
        result = result or {}
        columns = tuple(c['name'] for c in result.get('cols', []))
        self.rows = iter(Row(columns, tuple(decode(v) for v in row)) for row in result.get('rows', []))
        self.rowcount = result.get('affected_row_count', 0)
        self.lastrowid = result.get('last_insert_rowid')

    def fetchone(self):
        return next(self.rows, None)

    def fetchall(self):
        return list(self.rows)

    def __iter__(self):
        return self.rows


def statement(sql, parameters=()):
    return {'type': 'execute', 'stmt': {'sql': sql, 'args': [encode(v) for v in parameters], 'want_rows': True}}


class Connection:
    def __init__(self, url, token):
        parsed = urlsplit(url.replace('libsql://', 'https://', 1))
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Cloud database requires an HTTPS URL')
        self.base_url = 'https://' + parsed.netloc + '/'
        self.token = token
        self.baton = None
        self.in_transaction = False

    def _pipeline(self, requests):
        if self.baton is None:
            requests = [statement('PRAGMA foreign_keys=ON')] + requests
            skip = 1
        else:
            skip = 0
        request = Request(urljoin(self.base_url, 'v2/pipeline'),
                          data=json.dumps({'baton': self.baton, 'requests': requests}).encode(),
                          headers={'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=20) as response:
                payload = json.load(response)
        except (URLError, TimeoutError, ValueError) as exc:
            # A failed write is never retried: the commit outcome may be unknown.
            self.baton = None
            self.in_transaction = False
            raise sqlite3.OperationalError('Cloud database is unavailable') from exc
        self.baton = payload.get('baton')
        if payload.get('base_url'):
            target = urlsplit(payload['base_url'])
            if target.scheme != 'https' or not (target.hostname or '').endswith('.turso.io'):
                raise sqlite3.OperationalError('Invalid database routing response')
            self.base_url = payload['base_url']
        results = payload['results']
        for result in results:
            if result['type'] == 'error':
                code = result['error'].get('code', '')
                error_type = sqlite3.IntegrityError if code.startswith('SQLITE_CONSTRAINT') else sqlite3.OperationalError
                raise error_type('Cloud database request failed: ' + code)
        return [result['response'] for result in results[skip:]]

    def execute(self, sql, parameters=()):
        verb = sql.lstrip().split(None, 1)[0].upper()
        requests = []
        start = not self.in_transaction and verb in ('INSERT', 'UPDATE', 'DELETE', 'REPLACE')
        if start:
            requests.append(statement('BEGIN IMMEDIATE'))
        requests.append(statement(sql, parameters))
        result = self._pipeline(requests)[-1]
        if start or verb == 'BEGIN':
            self.in_transaction = True
        elif verb in ('COMMIT', 'ROLLBACK', 'END'):
            self.in_transaction = False
        return Cursor(result.get('result'))

    def executescript(self, script):
        self.commit()
        statements, pending = [], ''
        for char in script:
            pending += char
            if char == ';' and sqlite3.complete_statement(pending):
                statements.append(pending)
                pending = ''
        if pending.strip():
            statements.append(pending)
        steps = []
        for index, sql in enumerate(statements):
            step = {'stmt': statement(sql)['stmt']}
            if index:
                step['condition'] = {'type': 'ok', 'step': index - 1}
            steps.append(step)
        result = self._pipeline([{'type': 'batch', 'batch': {'steps': steps}}])[0]['result']
        if any(result.get('step_errors', [])):
            self.close()
            raise sqlite3.OperationalError('Cloud schema initialization failed')
        return Cursor()

    def _finish(self, command):
        if self.baton is not None:
            requests = [statement(command)] if self.in_transaction else []
            requests.append({'type': 'close'})
            try:
                self._pipeline(requests)
            finally:
                self.baton = None
                self.in_transaction = False

    def commit(self):
        self._finish('COMMIT')

    def rollback(self):
        self._finish('ROLLBACK')

    def close(self):
        self.rollback()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            self.rollback() if exc_type else self.commit()
        finally:
            self.close()
