import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'website'))
import video

class VideoTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.db.row_factory=sqlite3.Row
        video.init_db(self.db)
        self.temp=tempfile.TemporaryDirectory()
        self.media=patch.object(video,'MEDIA',Path(self.temp.name));self.media.start()
    def tearDown(self):
        self.media.stop();self.temp.cleanup();self.db.close()
    def start(self):
        with patch.object(video,'_request',return_value={'id':'task-12345678'}) as request:
            result=video.start(self.db,'s','c','g',dict(prompt='Two children share a toy',transcript='Dos niños comparten.',request_id='video-12345678',preferred_spoken_language='es'))
            self.assertIn('es',request.call_args.args[1]['promptText'])
            self.assertEqual(request.call_args.args[0],'image_to_video')
        return result
    def test_start_idempotence_and_ownership(self):
        self.start()
        with patch.object(video,'_request') as request:
            same=video.start(self.db,'s','c','g',dict(prompt='Scene',transcript='Description',request_id='video-12345678'))
            request.assert_not_called();self.assertEqual(same['status'],'PENDING')
        with self.assertRaises(ValueError):video.poll(self.db,'other','c','g','video-12345678')
        with self.assertRaises(ValueError):video.attachment(self.db,'s','c','g','video-12345678')
    def test_poll_download_and_canonical_attachment(self):
        self.start();self.db.execute('UPDATE video_assets SET updated=?',(time.time()-10,))
        def download(url,ident): (video.MEDIA/(ident+'.mp4')).write_bytes(b'video')
        with patch.object(video,'_request',return_value={'status':'SUCCEEDED','output':['https://example.cloudfront.net/a.mp4?token=secret']}),patch.object(video,'_download',side_effect=download):
            result=video.poll(self.db,'s','c','g','video-12345678')
        self.assertEqual(result['status'],'SUCCEEDED'); self.assertNotIn('secret',str(result))
        self.assertEqual(video.attachment(self.db,'s','c','g','video-12345678')['video_transcript'],'Dos niños comparten.')
        self.assertTrue(video.asset(self.db,'video-12345678')['path'].is_file())
    def test_blank_language_defaults_to_english(self):
        with patch.object(video,'_request',return_value={'id':'task-12345678'}) as request:
            video.start(self.db,'s','c','g',dict(prompt='Scene',transcript='Description',request_id='video-12345678',preferred_spoken_language=''))
            self.assertIn('words: en.',request.call_args.args[1]['promptText'])
    def test_no_unsafe_download(self):
        for url in ['http://a.cloudfront.net/a','https://localhost/a','https://cloudfront.net.evil.test/a','https://u:p@a.cloudfront.net/a','https://a.cloudfront.net:8443/a']:
            with self.subTest(url=url),self.assertRaises(video.VideoError):video._download(url,'video-12345678')
    def test_poll_throttle_and_failure(self):
        self.start()
        with patch.object(video,'_request') as request:
            video.poll(self.db,'s','c','g','video-12345678'); request.assert_not_called()
        self.db.execute('UPDATE video_assets SET updated=0')
        with patch.object(video,'_request',return_value={'status':'FAILED','failure':'sensitive provider error'}):
            result=video.poll(self.db,'s','c','g','video-12345678')
        self.assertEqual(result['status'],'FAILED');self.assertNotIn('sensitive',str(result))

if __name__=='__main__':unittest.main()

import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import test_bridge

class VideoRouteTests(unittest.TestCase):
    setUp=test_bridge.BridgeTests.setUp
    tearDown=test_bridge.BridgeTests.tearDown
    call=test_bridge.BridgeTests.call
    client=test_bridge.BridgeTests.client
    pair=test_bridge.BridgeTests.pair
    draft=test_bridge.BridgeTests.draft
    def test_media_assignment_auth_range_and_canonical_description(self):
        cid=self.client();token=self.pair(cid)
        other=self.client('Other');other_token=self.pair(other)
        gid=self.call('goals',dict(client_id=cid,title='Sharing'),supervisor=True)[1]['id']
        vid='video-12345678'
        with tempfile.TemporaryDirectory() as directory,patch.object(video,'MEDIA',Path(directory)):
            (video.MEDIA/(vid+'.mp4')).write_bytes(b'0123456789abcdef')
            with test_bridge.bridge.connect() as db:
                sid=db.execute('SELECT id FROM supervisors').fetchone()[0]
                db.execute('INSERT INTO video_assets VALUES (?,?,?,?,?,?,?,?,?)',(vid,sid,cid,gid,'task-12345678','SUCCEEDED','Descripcion revisada',0,0));db.commit()
            def media(auth=None,range_value=None):
                headers={}
                if auth:headers['Authorization']='Bearer '+auth
                if range_value:headers['Range']=range_value
                req=Request(self.url+'/api/video/content/'+vid,headers=headers)
                try:
                    with urlopen(req) as r:return r.status,r.headers,r.read()
                except HTTPError as e:return e.code,e.headers,e.read()
            self.assertIn(media()[0],(401,404))
            self.assertIn(media(token)[0],(403,404))
            problem=dict(id='question',mode='open_ended',scenario='Sharing',question='What happens?',expected_response='Share',acceptance_criteria='Mentions sharing',video_id=vid,video_transcript='forged')
            payload=dict(client_id=cid,goal_id=gid,title='Video',problems=[problem],publish=True)
            code,saved=self.call('sets',payload,supervisor=True);self.assertEqual(code,200,saved)
            public=self.call('client',token=token)[1]['sets'][0]['problems'][0]
            self.assertEqual(public['video_transcript'],'forged');self.assertNotIn('expected_response',public)
            self.assertEqual(media(other_token)[0],404)
            status,headers,data=media(token,'bytes=2-5');self.assertEqual(status,206);self.assertEqual(data,b'2345');self.assertEqual(headers['Content-Range'],'bytes 2-5/16')
            self.assertEqual(media(token,'bytes=999-')[0],416)

class VideoTransportTests(unittest.TestCase):
    def test_transport_headers_payload_and_no_timeout_retry(self):
        with patch.object(video,'settings',return_value='secret'),patch.object(video,'urlopen',side_effect=URLError('private')) as transport:
            with self.assertRaises(video.VideoError):video._request('image_to_video',dict(model='gen4.5',duration=5))
            self.assertEqual(transport.call_count,1)
            request=transport.call_args.args[0]
            self.assertEqual(request.full_url,'https://api.dev.runwayml.com/v1/image_to_video')
            self.assertEqual(request.get_header('X-runway-version'),'2024-11-06')
            self.assertEqual(json.loads(request.data)['duration'],5)
