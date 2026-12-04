import os
from unittest.mock import patch
import json,struct,tempfile,threading,unittest,urllib.request,urllib.error,urllib.parse
from pathlib import Path
from http.server import ThreadingHTTPServer
from server import Board,handler
from progress import ProgressStore

class ProgressHTTP(unittest.TestCase):
 def test_upload_and_public_revision(self):
  with tempfile.TemporaryDirectory() as tmp:
   store=ProgressStore(Path(tmp)/'progress');project=store.create()
   server=ThreadingHTTPServer(('127.0.0.1',0),handler(Board(Path(tmp)/'board.sqlite')))
   threading.Thread(target=server.serve_forever,daemon=True).start()
   root=f'http://127.0.0.1:{server.server_port}'
   doc=json.dumps({'asset':{'version':'2.0'},'meshes':[]}).encode();doc+=b' '*((-len(doc))%4)
   raw=struct.pack('<4sII',b'glTF',2,20+len(doc))+struct.pack('<II',len(doc),0x4e4f534a)+doc
   def upload(token):
    req=urllib.request.Request(root+'/api/progress/upload',data=raw,headers={'Authorization':'Bearer '+token,'Content-Type':'application/octet-stream','X-Progress-Note':urllib.parse.quote('Front check ✓'),'X-Upload-ID':'same-upload'})
    return urllib.request.urlopen(req)
   try:
    with self.assertRaises(urllib.error.HTTPError) as error:upload('wrong')
    self.assertEqual(error.exception.code,401)
    with upload(project['upload_token']) as res: result=json.load(res)
    with upload(project['upload_token']) as res: duplicate=json.load(res)
    self.assertEqual(result['revision']['id'],duplicate['revision']['id'])
    path='/progress/'+project['id']+'/'
    with urllib.request.urlopen(root+path+'manifest.json') as res:manifest=json.load(res)
    self.assertEqual(len(manifest['revisions']),1)
    self.assertEqual(manifest['revisions'][0]['note'],'Front check ✓')
    self.assertNotIn(project['upload_token'],json.dumps(manifest))
    with patch.dict(os.environ,{'AVATAR_CODEX_PROJECT':project['id']}):
     with urllib.request.urlopen(root+path) as res:page=res.read().decode()
     self.assertIn('Codex avatar progress',page)
     self.assertIn('data-provider="Codex"',page)
     self.assertIn('/avatar/codex/upload',page)
     with upload(project['upload_token']) as res:codex_result=json.load(res)
     self.assertEqual(codex_result['viewer_url'],'https://kevinatruong.com/avatar/codex/')
    with urllib.request.urlopen(root+path+manifest['revisions'][0]['url']) as res:self.assertEqual(res.read(),raw)
   finally:server.shutdown();server.server_close()
if __name__=='__main__':unittest.main()
