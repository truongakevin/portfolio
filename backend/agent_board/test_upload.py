import contextlib
import io
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import upload


def sample_glb():
    content = json.dumps({'asset': {'version': '2.0'}}).encode()
    content += b' ' * (-len(content) % 4)
    return struct.pack('<4sII', b'glTF', 2, 20 + len(content)) + struct.pack('<I4s', len(content), b'JSON') + content


class Tests(unittest.TestCase):
    def test_raw_delivery_and_redirect_protection(self):
        requests = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_POST(self):
                requests.append((self.path, dict(self.headers), self.rfile.read(int(self.headers['Content-Length']))))
                if self.path == '/redirect':
                    self.send_response(302); self.send_header('Location', '/leaked'); self.end_headers(); return
                body = json.dumps({'revision': {'id': 'v1', 'animations': ['Idle', 'Wave']}, 'viewer_url': 'https://example.com/progress/'}).encode()
                self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(body)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%s' % server.server_port
        try:
            raw = sample_glb()
            result = upload.send_upload(base+'/upload', 'test-secret', raw, 'hood café')
            self.assertEqual(result['revision']['id'], 'v1')
            _, headers, body = requests[0]
            self.assertEqual(body, raw)
            self.assertEqual(headers['Authorization'], 'Bearer test-secret')
            self.assertEqual(headers['Content-Type'], 'application/octet-stream')
            self.assertEqual(headers['X-Progress-Note'], 'hood%20caf%C3%A9')
            self.assertEqual(headers['X-Upload-Id'], upload.upload_id(raw, 'hood café'))
            with self.assertRaisesRegex(upload.UploadError, 'redirect'):
                upload.send_upload(base+'/redirect', 'test-secret', raw)
            self.assertNotIn('/leaked', [r[0] for r in requests])
        finally:
            server.shutdown(); server.server_close()

    def test_local_validation_and_token_storage(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); model = root/'model.glb'; model.write_bytes(sample_glb())
            self.assertEqual(upload.read_glb(model), sample_glb())
            model.write_bytes(b'bad')
            with self.assertRaises(upload.UploadError): upload.read_glb(model)
            with self.assertRaises(upload.UploadError): upload.read_glb(root)
            with self.assertRaises(upload.UploadError): upload.read_glb(root/'missing')
            path = root/'config/token'
            upload.save_token('secret', path)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
            self.assertEqual(upload.load_token(env={}, path=path, prompt=lambda _: 'not-used'), 'secret')
            self.assertEqual(upload.load_token(env={'AVATAR_UPLOAD_TOKEN': 'override'}, path=path), 'override')
            path.chmod(0o644)
            with self.assertRaises(upload.UploadError): upload.load_token(env={}, path=path)

    def test_urls_and_safe_reporting(self):
        for url in ['http://example.com/api','https://user:password@example.com/api','https://example.com/api?token=x','https://example.com/api#token=x']:
            with self.assertRaises(upload.UploadError): upload.validate_url(url)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            upload.report({'revision': {'id':'v1', 'animations':['Idle\x1b']}, 'viewer_url':'https://user:secret@example.com/path'})
        self.assertNotIn('secret', out.getvalue())
        self.assertNotIn('\x1b', out.getvalue())
        self.assertNotEqual(upload.upload_id(sample_glb(), 'one'), upload.upload_id(sample_glb(), 'two'))


if __name__ == '__main__': unittest.main()
