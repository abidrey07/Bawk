"""Cloud origin and cookie boundaries, independent of external services."""
import importlib.util
import io
import os
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('cloud_server', Path(__file__).parents[1] / 'website/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class CloudSecurityTests(unittest.TestCase):
    def handler(self, host='bawk.example', origin=None):
        handler = server.Handler.__new__(server.Handler)
        handler.headers = {'Host': host}
        if origin:
            handler.headers['Origin'] = origin
        handler.client_address = ('203.0.113.10', 12345)
        return handler

    @patch.dict(os.environ, {'BAWK_CLOUD': '1', 'BAWK_ALLOWED_ORIGINS': 'https://bawk.example'}, clear=True)
    def test_only_configured_https_origin_can_use_supervisor(self):
        self.assertTrue(self.handler(origin='https://bawk.example').local_supervisor_request())
        self.assertTrue(self.handler().local_supervisor_request())
        self.assertFalse(self.handler(origin='https://evil.example').local_supervisor_request())
        self.assertFalse(self.handler(host='bawk.example.evil.example').local_supervisor_request())
        self.assertFalse(self.handler(origin='http://bawk.example').local_supervisor_request())

    @patch.dict(os.environ, {'BAWK_CLOUD': '1'}, clear=True)
    def test_cloud_never_falls_back_to_ephemeral_sqlite(self):
        with self.assertRaises(RuntimeError):
            server.connect()

    @patch.dict(os.environ, {'BAWK_CLOUD': '1'}, clear=True)
    def test_cloud_session_cookies_are_secure(self):
        handler = self.handler()
        headers = {}
        handler.wfile = io.BytesIO()
        handler.send_response = lambda status: None
        handler.send_header = lambda key, value: headers.update({key: value})
        handler.end_headers = lambda: None
        handler.reply(200, {}, cookie='test-token')
        cookie = headers['Set-Cookie']
        for flag in ('Secure', 'HttpOnly', 'SameSite=Strict'):
            self.assertIn(flag, cookie)


if __name__ == '__main__':
    unittest.main()
