"""Serve the Avatar studio, revision manifests and GLB releases."""
import json
import os
import re
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, unquote

from progress import ProgressStore, ProgressExpired, ProgressInvalid, ProgressQuota

ROOT = Path(__file__).resolve().parent
PUBLIC_ORIGIN = 'https://kevinatruong.com'

def handler(progress):
    upload_lock = threading.BoundedSemaphore(1)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def respond(self,code,data,ctype='application/json'):
            body=json.dumps(data).encode() if ctype=='application/json' else data
            self.send_response(code);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer')
            self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; img-src 'self' data: blob:; connect-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers();self.wfile.write(body)
        def do_GET(self):
            parts=urlsplit(self.path);path=parts.path.rstrip('/') or '/'
            match=re.fullmatch(r'/(progress|studio)/([a-f0-9]{32})(?:/(manifest\.json|assets/([a-f0-9]{32})\.glb))?',path)
            if match:
                surface,project,tail,revision=match.groups()
                consolidated=surface=='studio'
                if consolidated and project!=os.environ.get('AVATAR_CLAUDE_CODEX_PROJECT'):
                    self.respond(404,{'error':'Avatar studio not found'});return
                manifest=progress.manifest(project)
                if not manifest:self.respond(404,{'error':'Progress project not found'});return
                if tail=='manifest.json':self.respond(200,manifest);return
                if revision:
                    asset=progress.asset(project,revision)
                    if not asset:self.respond(404,{'error':'Revision not found'});return
                    with asset.open('rb') as stream:
                        self.send_response(200)
                        self.send_header('Content-Type', 'model/gltf-binary')
                        self.send_header('Content-Length', str(asset.stat().st_size))
                        self.end_headers()
                        shutil.copyfileobj(stream, self.wfile)
                    return
                if not parts.path.endswith('/'):
                    self.send_response(308);self.send_header('Location',parts.path+'/');self.end_headers();return
                html=(ROOT/'progress-viewer.html').read_text()
                if project==os.environ.get('AVATAR_CLAUDE_CODEX_PROJECT'):
                    html=html.replace('Claude avatar progress','Codex Claude-model revision').replace('data-provider="Claude"','data-provider="Codex" data-customizer="true" data-three-yaw="-25" data-three-pitch="0" data-default-animation="Idle"').replace('For Claude Code uploads','For Codex revision uploads').replace('/avatar/claude/upload','/avatar/claude/codex/upload')
                    html=html.replace('<!-- progress-source-link -->','<a class="source-link" href="/avatar/claude/codex/compare/">Contours</a>')
                elif project==os.environ.get('AVATAR_CODEX_PROJECT'):
                    html=html.replace('Claude avatar progress','Codex avatar progress').replace('data-provider="Claude"','data-provider="Codex"').replace('For Claude Code uploads','For Codex uploads').replace('/avatar/claude/upload','/avatar/codex/upload')
                    html=html.replace('<!-- progress-source-link -->','<a class="source-link" href="/avatar/rebuild-v24/">Blender checkpoint</a>')
                if consolidated:
                    html=re.sub(r'<title>[^<]*</title>','<title>Kevin avatar</title>',html,count=1)
                    html=html.replace('data-provider="Codex"','data-provider="Codex" data-consolidated="true" data-default-hair="lab_volume"',1)
                    html=html.replace('/avatar/claude/codex/upload','/avatar/upload')
                    html=html.replace('/avatar/claude/codex/compare/hair-lab/','/avatar/compare/hair-lab/')
                    html=html.replace('/avatar/claude/codex/compare/','/avatar/compare/body/')
                self.respond(200,html.encode(),'text/html; charset=utf-8');return
            if path.startswith('/viewer/'):
                allowed={'progress.js':'application/javascript; charset=utf-8','draco/draco_decoder.js':'application/javascript; charset=utf-8','draco/draco_decoder.wasm':'application/wasm','draco/draco_wasm_wrapper.js':'application/javascript; charset=utf-8','basis/basis_transcoder.js':'application/javascript; charset=utf-8','basis/basis_transcoder.wasm':'application/wasm'}
                name=path.removeprefix('/viewer/')
                if name not in allowed or not (ROOT/'viewer'/name).is_file():self.respond(404,{'error':'Not found'});return
                self.respond(200,(ROOT/'viewer'/name).read_bytes(),allowed[name]);return
            if path == '/health':
                return self.respond(200, {'ok': True})
            return self.respond(404, {'error': 'Not found'})

        def do_POST(self):
            if urlsplit(self.path).path == '/api/progress/upload':
                return self.upload_progress()
            return self.respond(404, {'error': 'Not found'})

        def upload_progress(self):
            header=self.headers.get('Authorization','')
            if not header.startswith('Bearer ') or len(header)>200:self.respond(401,{'error':'Upload token required'});return
            project=progress.authenticate(header[7:])
            if not project:self.respond(401,{'error':'Invalid upload token'});return
            if project['status']!='active':self.respond(410,{'error':'Upload access expired'});return
            origin=self.headers.get('Origin')
            public_origin=PUBLIC_ORIGIN
            if origin and origin!=public_origin:self.respond(403,{'error':'Origin not allowed'});return
            if self.headers.get('Content-Type','').split(';')[0]!='application/octet-stream':self.respond(415,{'error':'Upload a self-contained GLB as application/octet-stream'});return
            try:length=int(self.headers.get('Content-Length','0'))
            except ValueError:self.respond(400,{'error':'Invalid size'});return
            if length<20 or length>32*1024*1024:self.respond(413,{'error':'GLB must be at most 32 MiB'});return
            if not upload_lock.acquire(blocking=False):self.respond(429,{'error':'Another upload is publishing; retry shortly'});return
            try:
                self.connection.settimeout(90)
                raw=self.rfile.read(length)
                if len(raw)!=length:self.respond(400,{'error':'Incomplete upload'});return
                note=unquote(self.headers.get('X-Progress-Note',''),errors='strict')
                revision=progress.publish(project,raw,note,self.headers.get('X-Upload-ID',''))
                provider='claude/codex' if project['id']==os.environ.get('AVATAR_CLAUDE_CODEX_PROJECT') else 'claude' if project['id']==os.environ.get('AVATAR_CLAUDE_PROJECT') else 'codex' if project['id']==os.environ.get('AVATAR_CODEX_PROJECT') else None
                viewer_url=(PUBLIC_ORIGIN+'/avatar/'+provider+'/') if provider else PUBLIC_ORIGIN+'/avatar/'
                self.respond(200,{'revision':revision,'viewer_url':viewer_url})
            except ProgressExpired:self.respond(410,{'error':'Upload access expired'});
            except ProgressQuota as e:self.respond(429,{'error':str(e)});
            except (ProgressInvalid,ValueError) as e:self.respond(400,{'error':str(e)});
            except (TimeoutError,OSError):self.respond(503,{'error':'Upload could not be completed; retry with the same upload ID'});
            finally:upload_lock.release()
    return Handler

if __name__ == '__main__':
    os.umask(0o077)
    store = ProgressStore(Path(os.environ.get('AVATAR_DATA_DIR', '/srv/kevin/data/avatar')))
    ThreadingHTTPServer(('127.0.0.1', 9560), handler(store)).serve_forever()
