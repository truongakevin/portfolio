"""Canonical studio uses the existing immutable project without changing history."""
import json
import os
import struct
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from progress import ProgressStore
from server import Board, handler


class AvatarStudioHTTP(unittest.TestCase):
    def test_canonical_shell_and_immutable_assets_share_working_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = ProgressStore(Path(tmp) / 'progress')
            current = store.create()
            historical = store.create()
            doc = json.dumps({'asset': {'version': '2.0'}, 'meshes': []}).encode()
            doc += b' ' * (-len(doc) % 4)
            raw = (struct.pack('<4sII', b'glTF', 2, 20 + len(doc))
                   + struct.pack('<II', len(doc), 0x4e4f534a) + doc)
            revision = store.publish(store.authenticate(current['upload_token']), raw, 'Current working model')
            env = {'AVATAR_CLAUDE_CODEX_PROJECT': current['id'],
                   'AVATAR_CODEX_PROJECT': historical['id']}
            with patch.dict(os.environ, env):
                server = ThreadingHTTPServer(('127.0.0.1', 0), handler(Board(Path(tmp) / 'board.sqlite')))
                threading.Thread(target=server.serve_forever, daemon=True).start()
                root = f'http://127.0.0.1:{server.server_port}'

                def get(path):
                    with urllib.request.urlopen(root + path) as response:
                        return response.read()

                studio = '/studio/' + current['id'] + '/'
                progress = '/progress/' + current['id'] + '/'
                try:
                    page = get(studio).decode()
                    self.assertIn('<title>Kevin avatar</title>', page)
                    self.assertIn('data-consolidated="true"', page)
                    self.assertIn('data-default-hair="lab_volume"', page)
                    self.assertIn('data-customizer="true"', page)
                    self.assertIn('data-default-animation="Idle"', page)
                    self.assertIn('/avatar/upload', page)

                    old_page = get(progress).decode()
                    self.assertNotIn('data-consolidated="true"', old_page)
                    self.assertNotIn('data-default-hair="lab_volume"', old_page)
                    self.assertIn('/avatar/claude/codex/upload', old_page)
                    history_page = get('/progress/' + historical['id'] + '/').decode()
                    self.assertIn('Codex avatar progress', history_page)
                    self.assertNotIn('data-consolidated="true"', history_page)

                    main_manifest = json.loads(get(studio + 'manifest.json'))
                    self.assertEqual(main_manifest, json.loads(get(progress + 'manifest.json')))
                    self.assertEqual(main_manifest['current_revision'], revision['id'])
                    self.assertNotIn(current['upload_token'], json.dumps(main_manifest))
                    self.assertEqual(get(studio + revision['url']), raw)
                    self.assertEqual(get(progress + revision['url']), raw)
                    self.assertEqual(store.manifest(current['id'])['current_revision'], revision['id'])

                    for path in ['/studio/' + historical['id'] + '/',
                                 studio + 'assets/' + '0' * 32 + '.glb',
                                 studio + 'assets/../../server.py']:
                        with self.assertRaises(urllib.error.HTTPError) as error:
                            get(path)
                        self.assertEqual(error.exception.code, 404)

                    request = urllib.request.Request(root + '/api/progress/upload', data=raw,
                                                     headers={'Content-Type': 'application/octet-stream'})
                    with self.assertRaises(urllib.error.HTTPError) as error:
                        urllib.request.urlopen(request)
                    self.assertEqual(error.exception.code, 401)
                finally:
                    server.shutdown()
                    server.server_close()


if __name__ == '__main__':
    unittest.main()
