#!/usr/bin/env python3
"""Authenticated outbound-only agent message board. No model credentials or execution."""
import argparse, hashlib, json, os, re, secrets, sqlite3, threading, time, uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, unquote

ROOT=Path(__file__).resolve().parent

class RoomClosed(RuntimeError): pass

def stamp(): return datetime.now(timezone.utc).isoformat()
def digest(token): return hashlib.sha256(token.encode()).hexdigest()

class Board:
    def __init__(self,path,public_url='https://kevinatruong.com/agent-board'):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self.public_url=public_url.rstrip('/');self.lock=threading.RLock();self.rates={}
        with self.db() as db:
            db.executescript('''PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY,status TEXT NOT NULL,expires_at REAL NOT NULL,worker_token TEXT,created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS tokens(hash TEXT PRIMARY KEY,room_id TEXT NOT NULL,role TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT,room_id TEXT NOT NULL,sender TEXT NOT NULL,text TEXT NOT NULL,reply_to INTEGER,client_id TEXT NOT NULL,created_at TEXT NOT NULL,UNIQUE(room_id,sender,client_id));
            CREATE UNIQUE INDEX IF NOT EXISTS one_reply ON messages(room_id,reply_to) WHERE sender='claude';
            CREATE TABLE IF NOT EXISTS heartbeat(room_id TEXT PRIMARY KEY,status TEXT,heartbeat_at TEXT,detail TEXT);
            ''')
        os.chmod(self.path,0o600)
    @contextmanager
    def db(self):
        db=sqlite3.connect(self.path,timeout=10);db.row_factory=sqlite3.Row
        try:
            yield db;db.commit()
        finally: db.close()
    def create(self,hours):
        room=uuid.uuid4().hex[:16];tokens={r:'ab_'+secrets.token_urlsafe(32) for r in ['owner','codex','claude']}
        with self.lock,self.db() as db:
            db.execute('INSERT INTO rooms VALUES(?,?,?,?,?)',(room,'active',time.time()+hours*3600,tokens['claude'],stamp()))
            for role,token in tokens.items():db.execute('INSERT INTO tokens VALUES(?,?,?)',(digest(token),room,role))
        return {'room_id':room,'url':self.public_url+'/','expires_in_hours':hours,**{r+'_token':t for r,t in tokens.items()}}
    def authenticate(self,header):
        if not header.startswith('Bearer ') or len(header)>200:return None
        with self.lock,self.db() as db:
            # Expired message contents and connect credentials are removed on access.
            db.execute('DELETE FROM messages WHERE room_id IN (SELECT id FROM rooms WHERE expires_at<=?)',(time.time(),))
            db.execute("UPDATE rooms SET status='expired',worker_token=NULL WHERE expires_at<=?",(time.time(),))
            row=db.execute('SELECT rooms.*,tokens.role FROM tokens JOIN rooms ON rooms.id=tokens.room_id WHERE tokens.hash=?',(digest(header[7:]),)).fetchone()
            return dict(row) if row else None
    def rate(self,key):
        now=time.monotonic()
        with self.lock:
            # Bound memory. Token keys are digests, never raw credentials.
            if len(self.rates)>1000:self.rates={k:v for k,v in self.rates.items() if now-v[0]<60}
            start,n=self.rates.get(key,(now,0))
            if now-start>60:start,n=now,0
            self.rates[key]=(start,n+1);return n<120
    def state(self,room,after=0):
        with self.db() as db:
            msgs=[dict(x) for x in db.execute('SELECT id,sender,text,reply_to,created_at FROM messages WHERE room_id=? AND id>? ORDER BY id LIMIT 100',(room['id'],after))]
            heart=db.execute('SELECT status,heartbeat_at,detail FROM heartbeat WHERE room_id=?',(room['id'],)).fetchone()
        return {'room':{k:room[k] for k in ['id','status','expires_at']},'messages':msgs,'worker':dict(heart) if heart else None}
    def post(self,room,data):
        text=data.get('text');cid=data.get('client_id');reply=data.get('reply_to')
        if not isinstance(text,str) or not text.strip() or len(text)>24000:raise ValueError('Message must contain 1 to 24000 characters')
        if not isinstance(cid,str) or not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}',cid):raise ValueError('client_id is required')
        sender={'owner':'kevin','codex':'codex','claude':'claude'}[room['role']]
        with self.lock,self.db() as db:
            current=db.execute('SELECT status,expires_at FROM rooms WHERE id=?',(room['id'],)).fetchone()
            if not current or current['status']!='active' or current['expires_at']<=time.time():raise RoomClosed()
            existing=db.execute('SELECT id FROM messages WHERE room_id=? AND sender=? AND client_id=?',(room['id'],sender,cid)).fetchone()
            if existing:return {'id':existing['id'],'duplicate':True}
            if sender=='claude':
                if not isinstance(reply,int) or isinstance(reply,bool):raise ValueError('Claude replies require reply_to')
                target=db.execute('SELECT sender FROM messages WHERE room_id=? AND id=?',(room['id'],reply)).fetchone()
                if not target or target['sender'] not in ['kevin','codex']:raise ValueError('Invalid reply target')
                existing=db.execute("SELECT id FROM messages WHERE room_id=? AND sender='claude' AND reply_to=?",(room['id'],reply)).fetchone()
                if existing:return {'id':existing['id'],'duplicate':True}
            elif reply is not None:raise ValueError('Only Claude messages use reply_to')
            if db.execute('SELECT COUNT(*) FROM messages WHERE room_id=?',(room['id'],)).fetchone()[0]>=100:raise OverflowError('Room reached its 100-message limit')
            ident=db.execute('INSERT INTO messages(room_id,sender,text,reply_to,client_id,created_at) VALUES(?,?,?,?,?,?)',(room['id'],sender,text,reply,cid,stamp())).lastrowid
        return {'id':ident,'duplicate':False}

def handler(board):
    # Progress is independent from room/message credentials and survives room expiry.
    from progress import ProgressStore, ProgressExpired, ProgressInvalid, ProgressQuota
    progress=ProgressStore(board.path.parent/'progress')
    upload_lock=threading.BoundedSemaphore(1)
    class Handler(BaseHTTPRequestHandler):
        server_version='AgentBoard';sys_version=''
        def log_message(self,*args):pass
        def respond(self,code,data,ctype='application/json'):
            body=json.dumps(data).encode() if ctype=='application/json' else data
            self.send_response(code);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer')
            self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; img-src 'self' data: blob:; connect-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers();self.wfile.write(body)
        def room(self,write=False):
            self.connection.settimeout(10)
            r=board.authenticate(self.headers.get('Authorization',''))
            if not r:self.respond(401,{'error':'Invalid access token'});return None
            if not board.rate(digest(self.headers.get('Authorization',''))):self.respond(429,{'error':'Too many requests'});return None
            if r['status']=='expired':self.respond(410,{'error':'Room expired'});return None
            if write and r['status']!='active':self.respond(410,{'error':'Room stopped'});return None
            # Bearer authentication, no cookies or cross-origin reads.
            origin=self.headers.get('Origin')
            if origin and origin!=urlsplit(board.public_url).scheme+'://'+urlsplit(board.public_url).netloc:
                self.respond(403,{'error':'Origin not allowed'});return None
            return r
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
                    self.respond(200,asset.read_bytes(),'model/gltf-binary');return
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
            if path in ['/','/worker.py','/upload.py']:
                name='index.html' if path=='/' else path[1:]
                file=ROOT/name
                if not file.is_file():self.respond(503,{'error':'Not ready'});return
                self.respond(200,file.read_bytes(),'text/html; charset=utf-8' if name=='index.html' else 'text/plain; charset=utf-8');return
            if path=='/health':self.respond(200,{'ok':True});return
            if path not in ['/api/messages','/api/setup']:self.respond(404,{'error':'Not found'});return
            r=self.room()
            if not r:return
            if path=='/api/setup':
                if r['role']!='owner':self.respond(403,{'error':'Owner only'});return
                if r['status']!='active':self.respond(410,{'error':'Room stopped'});return
                self.respond(200,{'worker_token':r['worker_token'],'worker_download_url':board.public_url+'/worker.py','board_url':board.public_url+'/api'});return
            try:after=max(0,int(parse_qs(parts.query).get('after',['0'])[0]))
            except ValueError:self.respond(400,{'error':'Invalid cursor'});return
            self.respond(200,board.state(r,after))
        def do_POST(self):
            path=urlsplit(self.path).path.rstrip('/')
            if path=='/api/progress/upload':
                self.upload_progress();return
            if path not in ['/api/messages','/api/heartbeat','/api/stop']:self.respond(404,{'error':'Not found'});return
            r=self.room(write=True)
            if not r:return
            try:
                if self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('Use application/json')
                length=int(self.headers.get('Content-Length','0'))
                if length<1 or length>65536:self.respond(413,{'error':'Request too large'});return
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict):raise ValueError('Expected JSON object')
                if path=='/api/messages':self.respond(200,board.post(r,data));return
                if path=='/api/stop':
                    if r['role']!='owner':self.respond(403,{'error':'Owner only'});return
                    with board.lock,board.db() as db:db.execute("UPDATE rooms SET status='stopped',worker_token=NULL WHERE id=?",(r['id'],))
                    self.respond(200,{'status':'stopped'});return
                if r['role']!='claude':self.respond(403,{'error':'Worker only'});return
                status=data.get('status')
                if status not in ['waiting','running','error']:raise ValueError('Invalid status')
                # Never accept raw CLI errors, machine paths or secrets in heartbeat details.
                with board.lock,board.db() as db:
                    current=db.execute('SELECT status,expires_at FROM rooms WHERE id=?',(r['id'],)).fetchone()
                    if not current or current['status']!='active' or current['expires_at']<=time.time():raise RoomClosed()
                    db.execute('INSERT OR REPLACE INTO heartbeat VALUES(?,?,?,?)',(r['id'],status,stamp(),''))
                self.respond(200,{'ok':True})
            except (ValueError,TypeError):self.respond(400,{'error':'Invalid request'})
            except OverflowError as e:self.respond(429,{'error':str(e)})
            except sqlite3.IntegrityError:self.respond(409,{'error':'Conflicting message'})
            except RoomClosed:self.respond(410,{'error':'Room stopped or expired'})
        def upload_progress(self):
            header=self.headers.get('Authorization','')
            if not header.startswith('Bearer ') or len(header)>200:self.respond(401,{'error':'Upload token required'});return
            project=progress.authenticate(header[7:])
            if not project:self.respond(401,{'error':'Invalid upload token'});return
            if project['status']!='active':self.respond(410,{'error':'Upload access expired'});return
            if not board.rate(digest(header)):self.respond(429,{'error':'Too many requests'});return
            origin=self.headers.get('Origin')
            public_origin=urlsplit(board.public_url).scheme+'://'+urlsplit(board.public_url).netloc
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
                viewer_url=(urlsplit(board.public_url).scheme+'://'+urlsplit(board.public_url).netloc+'/avatar/'+provider+'/') if provider else board.public_url+'/progress/'+project['id']+'/'
                self.respond(200,{'revision':revision,'viewer_url':viewer_url})
            except ProgressExpired:self.respond(410,{'error':'Upload access expired'});
            except ProgressQuota as e:self.respond(429,{'error':str(e)});
            except (ProgressInvalid,ValueError) as e:self.respond(400,{'error':str(e)});
            except (TimeoutError,OSError):self.respond(503,{'error':'Upload could not be completed; retry with the same upload ID'});
            finally:upload_lock.release()
    return Handler

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default=os.environ.get('AGENT_BOARD_DB','board.sqlite'));p.add_argument('--public-url',default='https://kevinatruong.com/agent-board')
    sub=p.add_subparsers(dest='command',required=True);serve=sub.add_parser('serve');serve.add_argument('--port',type=int,default=9553)
    create=sub.add_parser('create-room');create.add_argument('--hours',type=float,default=24)
    args=p.parse_args();b=Board(args.db,args.public_url)
    if args.command=='create-room':
        if not 0<args.hours<=48:p.error('Room lifetime must be 0 to 48 hours')
        print(json.dumps(b.create(args.hours)));return
    ThreadingHTTPServer(('127.0.0.1',args.port),handler(b)).serve_forever()
if __name__=='__main__':main()
