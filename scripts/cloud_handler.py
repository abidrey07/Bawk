"""Vercel entry point for Bawk's existing API."""
from pathlib import Path
import sys
import threading

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bawk-connected' / 'website'))
import server

_ready = False
_lock = threading.Lock()


class handler(server.Handler):
    def ensure_database(self):
        global _ready
        if not _ready:
            with _lock:
                if not _ready:
                    try:
                        server.initialize()
                    except Exception:
                        self.reply(503, {'error': 'The workspace is temporarily unavailable. Please try again shortly.'})
                        return False
                    _ready = True
        return True

    def do_GET(self):
        if self.ensure_database():
            if self.path.split('?')[0] == '/api/health':
                with server.connect() as db:
                    db.execute('SELECT 1').fetchone()
                return self.reply(200, {'status': 'ok'})
            try:
                super().do_GET()
            except Exception:
                self.reply(503, {'error': 'The workspace is temporarily unavailable. Please try again shortly.'})

    def do_POST(self):
        if self.ensure_database():
            return super().do_POST()
