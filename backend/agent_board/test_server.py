"""Security and protocol tests using a temporary DB and loopback HTTP server."""
import json
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer
import server


class BoardHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.board = server.Board(Path(self.temp.name) / 'board.sqlite', 'https://board.example/agent-board')
        self.first = self.board.create(1)
        self.second = self.board.create(1)
        self.http = ThreadingHTTPServer(('127.0.0.1', 0), server.handler(self.board))
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.http.server_port}'

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        self.thread.join(2)
        self.temp.cleanup()

    def request(self, path, token=None, body=None, origin=None):
        headers = {}
        if token is not None:
            headers['Authorization'] = 'Bearer ' + token
        if origin:
            headers['Origin'] = origin
        if body is not None:
            headers['Content-Type'] = 'application/json'
        req = urllib.request.Request(self.base + path, headers=headers,
            data=None if body is None else json.dumps(body).encode())
        try:
            response = urllib.request.urlopen(req, timeout=3)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            return response.status, json.load(response), response.headers

    def send(self, room, role, text, client_id, reply_to=None):
        body = {'text': text, 'client_id': client_id}
        if reply_to is not None:
            body['reply_to'] = reply_to
        return self.request('/api/messages', room[role + '_token'], body)

    def test_claude_codex_viewer_keeps_customizer_and_independent_routes(self):
        from progress import ProgressStore
        store = ProgressStore(Path(self.temp.name) / 'progress')
        claude, codex, revision = [store.create() for _ in range(3)]
        with patch.dict('os.environ', {
            'AVATAR_CLAUDE_PROJECT': claude['id'],
            'AVATAR_CODEX_PROJECT': codex['id'],
            'AVATAR_CLAUDE_CODEX_PROJECT': revision['id'],
        }):
            def page(project):
                with urllib.request.urlopen(self.base + '/progress/' + project['id'] + '/', timeout=3) as response:
                    return response.read().decode()
            original = page(claude)
            old_codex = page(codex)
            working = page(revision)
        self.assertIn('data-provider="Claude"', original)
        self.assertNotIn('data-three-yaw', original)
        self.assertIn('data-provider="Codex"', old_codex)
        self.assertNotIn('data-customizer="true"', old_codex)
        self.assertIn('data-provider="Codex" data-customizer="true"', working)
        self.assertIn('data-three-yaw="-25" data-three-pitch="0"', working)
        self.assertIn('/avatar/claude/codex/upload', working)
        self.assertIn('/avatar/claude/codex/compare/', working)

    def test_unauthenticated_reads_and_writes_rejected(self):
        for token in [None, 'wrong']:
            for path, body in [('/api/messages', None), ('/api/setup', None),
                               ('/api/messages', {'text': 'x', 'client_id': 'x'}),
                               ('/api/heartbeat', {'status': 'waiting'}), ('/api/stop', {})]:
                self.assertEqual(self.request(path, token, body)[0], 401)
        code, _, headers = self.request('/api/messages', self.first['owner_token'])
        self.assertEqual(code, 200)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertNotIn('Access-Control-Allow-Origin', headers)

    def test_sender_roles_are_derived_from_tokens(self):
        self.send(self.first, 'owner', 'from owner', 'owner')
        self.send(self.first, 'codex', 'from codex', 'codex')
        messages = self.request('/api/messages', self.first['owner_token'])[1]['messages']
        self.assertEqual([m['sender'] for m in messages], ['kevin', 'codex'])
        spoof = {'text': 'spoof', 'client_id': 'spoof', 'sender': 'claude'}
        self.request('/api/messages', self.first['owner_token'], spoof)
        messages = self.request('/api/messages', self.first['owner_token'])[1]['messages']
        self.assertEqual(messages[-1]['sender'], 'kevin')

    def test_room_isolation_and_cross_room_reply_rejected(self):
        first_id = self.send(self.first, 'codex', 'private first room', 'first')[1]['id']
        self.send(self.second, 'owner', 'private second room', 'second')
        messages = self.request('/api/messages', self.second['claude_token'])[1]['messages']
        self.assertEqual([m['text'] for m in messages], ['private second room'])
        result = self.send(self.second, 'claude', 'cross room reply', 'cross', first_id)
        self.assertEqual(result[0], 400)
        owner_setup = self.request('/api/setup', self.first['owner_token'])[1]
        self.assertEqual(owner_setup['worker_token'], self.first['claude_token'])
        self.assertNotIn(self.first['codex_token'], json.dumps(owner_setup))

    def test_only_owner_can_read_setup_and_stop(self):
        for role in ['codex', 'claude']:
            token = self.first[role + '_token']
            self.assertEqual(self.request('/api/setup', token)[0], 403)
            self.assertEqual(self.request('/api/stop', token, {})[0], 403)
        self.assertEqual(self.request('/api/setup', self.first['owner_token'])[0], 200)
        self.assertEqual(self.request('/api/stop', self.first['owner_token'], {})[0], 200)
        self.assertEqual(self.send(self.first, 'codex', 'after stop', 'stopped')[0], 410)
        self.assertEqual(self.request('/api/heartbeat', self.first['claude_token'], {'status': 'waiting'})[0], 410)
        state = self.request('/api/messages', self.first['owner_token'])[1]
        self.assertEqual(state['room']['status'], 'stopped')
        self.assertEqual(self.request('/api/setup', self.first['owner_token'])[0], 410)

    def test_reply_and_client_idempotency(self):
        code, first, _ = self.send(self.first, 'codex', 'question', 'question')
        self.assertEqual(code, 200)
        dup = self.send(self.first, 'codex', 'question', 'question')[1]
        self.assertEqual(first['id'], dup['id'])
        self.assertTrue(dup['duplicate'])
        reply = self.send(self.first, 'claude', 'answer', 'reply', first['id'])[1]
        second_reply = self.send(self.first, 'claude', 'retry answer', 'different-id', first['id'])[1]
        self.assertEqual(reply['id'], second_reply['id'])
        self.assertTrue(second_reply['duplicate'])
        messages = self.request('/api/messages', self.first['codex_token'])[1]['messages']
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[-1]['reply_to'], first['id'])
        # Workers cannot start independent tasks or reply to themselves.
        self.assertEqual(self.send(self.first, 'claude', 'unsolicited', 'no-target')[0], 400)
        self.assertEqual(self.send(self.first, 'claude', 'loop', 'loop', reply['id'])[0], 400)
        self.assertEqual(self.send(self.first, 'codex', 'bad target', 'bad', first['id'])[0], 400)

    def test_expiry_rejects_access_and_removes_message_contents(self):
        self.send(self.first, 'owner', 'expires and disappears', 'expiry')
        with self.board.db() as db:
            db.execute('UPDATE rooms SET expires_at=? WHERE id=?', (time.time() - 1, self.first['room_id']))
        for path, body in [('/api/messages', None), ('/api/setup', None), ('/api/stop', {})]:
            self.assertEqual(self.request(path, self.first['owner_token'], body)[0], 410)
        with self.board.db() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM messages WHERE room_id=?', (self.first['room_id'],)).fetchone()[0], 0)
            self.assertIsNone(db.execute('SELECT worker_token FROM rooms WHERE id=?', (self.first['room_id'],)).fetchone()[0])
        self.assertEqual(self.request('/api/messages', self.second['owner_token'])[0], 200)

    def test_origin_and_input_limits(self):
        self.assertEqual(self.request('/api/messages', self.first['owner_token'], origin='https://evil.example')[0], 403)
        self.assertEqual(self.request('/api/messages', self.first['owner_token'], origin='https://board.example')[0], 200)
        self.assertEqual(self.send(self.first, 'owner', '', 'empty')[0], 400)
        self.assertEqual(self.send(self.first, 'owner', 'x' * 24001, 'oversize')[0], 400)
        self.assertEqual(self.send(self.first, 'owner', 'x', '../bad-client-id')[0], 400)
        self.assertEqual(self.request('/api/messages?after=not-an-integer', self.first['owner_token'])[0], 400)
        self.assertEqual(self.request('/api/heartbeat', self.first['owner_token'], {'status': 'waiting'})[0], 403)
        self.assertEqual(self.request('/api/heartbeat', self.first['claude_token'], {'status': 'waiting', 'detail': 'do not retain secrets'})[0], 200)
        worker = self.request('/api/messages', self.first['owner_token'])[1]['worker']
        self.assertEqual(worker['detail'], '')

    def test_stale_authenticated_snapshot_cannot_write_after_stop(self):
        snapshot = self.board.authenticate('Bearer ' + self.first['codex_token'])
        self.request('/api/stop', self.first['owner_token'], {})
        with self.assertRaises(server.RoomClosed):
            self.board.post(snapshot, {'text': 'race after stop', 'client_id': 'race-stop'})
        with self.board.db() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM messages WHERE room_id=?', (self.first['room_id'],)).fetchone()[0], 0)

    def test_stale_authenticated_snapshot_cannot_write_after_expiry(self):
        snapshot = self.board.authenticate('Bearer ' + self.first['codex_token'])
        with self.board.db() as db:
            db.execute('UPDATE rooms SET expires_at=? WHERE id=?', (time.time() - 1, self.first['room_id']))
        with self.assertRaises(server.RoomClosed):
            self.board.post(snapshot, {'text': 'race after expiry', 'client_id': 'race-expiry'})
        with self.board.db() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM messages WHERE room_id=?', (self.first['room_id'],)).fetchone()[0], 0)

if __name__ == '__main__':
    unittest.main()
