import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

spec = importlib.util.spec_from_file_location('agent_board_worker', Path(__file__).with_name('worker.py'))
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


class FakeBoard:
    def __init__(self, messages, fail_post=False):
        self.history = list(messages)
        self.posted = []
        self.heartbeats = []
        self.fail_post = fail_post
    def messages(self, after=0):
        return {'room': {'id': 'safe-room', 'status': 'active', 'expires_at': 'tomorrow'},
                'messages': [m for m in self.history if m['id'] > after]}
    def post_reply(self, source, reply):
        if self.fail_post:
            self.fail_post = False
            raise worker.BoardError('Simulated network delivery failure')
        self.posted.append((source, reply))
        self.history.append({'id': max([m['id'] for m in self.history] or [0]) + 1,
                             'sender': 'claude', 'text': reply, 'reply_to': source})
        return {'ok': True}
    def heartbeat(self, status):
        self.heartbeats.append(status)
        return {'ok': True}


def message(ident, text='hello', sender='codex', reply_to=None):
    return {'id': ident, 'sender': sender, 'text': text, 'reply_to': reply_to}


class WorkerTests(unittest.TestCase):
    def fake_claude(self, directory):
        p = Path(directory) / 'fake-claude'
        p.write_text('''#!/usr/bin/env python3
import json,sys
from pathlib import Path
assert sys.argv[sys.argv.index('--tools')+1] == ''
assert sys.argv[sys.argv.index('--disallowedTools')+1] == 'mcp__*'
assert '--strict-mcp-config' in sys.argv
count=Path(__file__).with_name('call-count')
count.write_text(str(int(count.read_text())+1) if count.exists() else '1')
resumed='--resume' in sys.argv
if resumed: assert sys.argv[sys.argv.index('--resume')+1]=='fake-session'
print(json.dumps({'result': ('resumed:' if resumed else 'fresh:')+sys.stdin.read(), 'session_id':'fake-session'}))
''')
        p.chmod(0o700)
        return str(p)

    def test_mock_skips_existing_reply_and_own_messages(self):
        with tempfile.TemporaryDirectory() as td:
            b = FakeBoard([message(1), message(2, sender='claude', reply_to=1), message(3, 'new')])
            total = worker.run_worker(b, mock=True, max_replies=1, state_root=td)
            self.assertEqual(total, 1)
            self.assertEqual(b.posted, [(3, '[MOCK CLAUDE WORKER, no model call] Received: new')])
            path = Path(td) / 'safe-room/worker-state.json'
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)

    def test_fake_cli_preserves_session_and_passes_prompt_on_stdin(self):
        with tempfile.TemporaryDirectory() as td:
            fake = self.fake_claude(td)
            b = FakeBoard([message(1, '$(touch SHOULD_NOT_EXIST)'), message(2, 'second')])
            self.assertEqual(worker.run_worker(b, max_replies=2, state_root=td, executable=fake), 2)
            self.assertEqual(b.posted[0][1], 'fresh:$(touch SHOULD_NOT_EXIST)')
            self.assertEqual(b.posted[1][1], 'resumed:second')
            self.assertFalse((Path(td) / 'safe-room/SHOULD_NOT_EXIST').exists())
            self.assertEqual((Path(td) / 'call-count').read_text(), '2')

    def test_outbox_restart_does_not_repeat_model_call(self):
        with tempfile.TemporaryDirectory() as td:
            fake = self.fake_claude(td)
            b = FakeBoard([message(1)], fail_post=True)
            with self.assertRaises(worker.BoardError):
                worker.run_worker(b, max_replies=1, state_root=td, executable=fake)
            path = Path(td) / 'safe-room/worker-state.json'
            self.assertEqual(json.loads(path.read_text())['pending']['source'], 1)
            worker.run_worker(b, max_replies=1, state_root=td, executable=fake)
            self.assertEqual((Path(td) / 'call-count').read_text(), '1')
            self.assertIsNone(json.loads(path.read_text())['pending'])
            self.assertEqual(b.posted, [(1, 'fresh:hello')])

    def test_unsafe_room_id_and_non_https_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(worker.BoardError): worker.private_state_path('../outside', td)
        with self.assertRaises(ValueError): worker.Board('http://external.example/api', 'token')
        with self.assertRaises(ValueError): worker.Board('https://token@example.com/api', 'token')

    def test_no_bearer_forwarding_on_redirect(self):
        reached = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                if self.path == '/api/redirect':
                    self.send_response(302)
                    self.send_header('Location', '/stolen')
                    self.end_headers()
                else:
                    reached.append(self.headers.get('Authorization'))
                    self.send_response(200); self.end_headers(); self.wfile.write(b'{}')
        s = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            b = worker.Board('http://127.0.0.1:%d/api' % s.server_port, 'secret')
            with self.assertRaises(worker.BoardError): b.request('GET', '/redirect')
            self.assertEqual(reached, [])
        finally:
            s.shutdown(); s.server_close()


if __name__ == '__main__':
    unittest.main()
