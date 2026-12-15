#!/usr/bin/env python3
"""Immutable GLB progress uploads. Public unlisted viewing, expiring upload tokens."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import struct
import tempfile
import threading
import time
import uuid

MAX_UPLOAD_BYTES = 32 * 1024 * 1024
MAX_PROJECT_BYTES = 256 * 1024 * 1024
MAX_REVISIONS = 40
ID = re.compile(r'[0-9a-f]{32}\Z')
CLIENT = re.compile(r'[A-Za-z0-9._:-]{1,128}\Z')

class ProgressExpired(RuntimeError): pass
class ProgressInvalid(ValueError): pass
class ProgressQuota(OverflowError): pass

def _hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()

def _stamp():
    return datetime.now(timezone.utc).isoformat()

def inspect_glb(raw):
    """Bounded structural check, not a replacement for the Khronos validator."""
    if not isinstance(raw, bytes) or len(raw) < 20:
        raise ProgressInvalid('Upload must be a GLB file')
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ProgressQuota('GLB exceeds the 32 MiB upload limit')
    magic, version, total = struct.unpack_from('<4sII', raw)
    if magic != b'glTF' or version != 2 or total != len(raw):
        raise ProgressInvalid('Invalid GLB version or file length')
    chunks = []
    offset = 12
    while offset < len(raw):
        if offset + 8 > len(raw):
            raise ProgressInvalid('Incomplete GLB chunk header')
        size, kind = struct.unpack_from('<II', raw, offset)
        offset += 8
        if size % 4 or offset + size > len(raw):
            raise ProgressInvalid('Invalid GLB chunk length')
        chunks.append((kind, memoryview(raw)[offset:offset + size]))
        offset += size
    if not chunks or chunks[0][0] != 0x4E4F534A:
        raise ProgressInvalid('GLB JSON must be the first chunk')
    if sum(kind == 0x4E4F534A for kind, _ in chunks) != 1 or sum(kind == 0x004E4942 for kind, _ in chunks) > 1:
        raise ProgressInvalid('Duplicate GLB data chunks')
    if len(chunks[0][1]) > 4 * 1024 * 1024:
        raise ProgressInvalid('GLB JSON exceeds the 4 MiB metadata limit')
    try:
        def invalid_constant(value):
            raise ValueError(value)
        doc = json.loads(chunks[0][1].tobytes().decode('utf-8'), parse_constant=invalid_constant)
        if not isinstance(doc, dict) or not isinstance(doc.get('asset'), dict) or doc['asset'].get('version') != '2.0':
            raise ValueError()
        # Covers core buffer/image URIs and any URI-bearing extension metadata.
        # Relative, absolute, protocol-relative and file URLs are all disallowed.
        def visit(value, depth=0):
            if depth > 100:
                raise ValueError('GLB JSON nesting is too deep')
            if isinstance(value, dict):
                for key, child in value.items():
                    if key.lower() == 'uri':
                        if not isinstance(child, str) or not child.startswith('data:'):
                            raise ValueError('GLB must embed all buffers and images')
                    visit(child, depth + 1)
            elif isinstance(value, list):
                for child in value:
                    visit(child, depth + 1)
        visit(doc)
        for key in ('buffers', 'images', 'meshes', 'animations'):
            if key in doc and not isinstance(doc[key], list):
                raise ValueError('Invalid glTF array')
        bin_data = next((body for kind, body in chunks if kind == 0x004E4942), b'')
        for index, buffer in enumerate(doc.get('buffers', [])):
            if not isinstance(buffer, dict):
                raise ValueError('Invalid buffer')
            size = buffer.get('byteLength')
            if not isinstance(size, int) or isinstance(size, bool) or size < 0:
                raise ValueError('Invalid buffer size')
            if 'uri' not in buffer and (index != 0 or size > len(bin_data)):
                raise ValueError('Embedded buffer is missing or truncated')
        animations = []
        for index, animation in enumerate(doc.get('animations', [])):
            if not isinstance(animation, dict):
                raise ValueError('Invalid animation')
            name = animation.get('name')
            animations.append(name[:200] if isinstance(name, str) and name else 'Animation %d' % (index + 1))
        return {'animations': animations, 'mesh_count': len(doc.get('meshes', []))}
    except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
        raise ProgressInvalid('Invalid or externally referenced glTF JSON') from exc

class ProgressStore:
    def __init__(self, root, public_url='https://kevinatruong.com/agent-board/progress'):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.root.chmod(0o700)
        self.files = self.root / 'files'
        self.files.mkdir(exist_ok=True, mode=0o700)
        self.path = self.root / 'progress.sqlite'
        self.public_url = public_url.rstrip('/')
        self.lock = threading.RLock()
        with self.db() as db:
            db.executescript('''PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS projects(
              id TEXT PRIMARY KEY,token_hash TEXT UNIQUE NOT NULL,
              expires_at REAL NOT NULL,created_at TEXT NOT NULL,current_revision TEXT);
            CREATE TABLE IF NOT EXISTS revisions(
              id TEXT PRIMARY KEY,project_id TEXT NOT NULL,client_id TEXT NOT NULL,
              created_at TEXT NOT NULL,note TEXT NOT NULL,bytes INTEGER NOT NULL,
              sha256 TEXT NOT NULL,animations TEXT NOT NULL,mesh_count INTEGER NOT NULL,
              UNIQUE(project_id,client_id));
            ''')
        self.path.chmod(0o600)

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def create(self, days=7):
        if isinstance(days, bool) or not isinstance(days, (int, float)) or not 0 < days <= 30:
            raise ProgressInvalid('Upload access must last between 0 and 30 days')
        ident, token = uuid.uuid4().hex, 'ap_' + secrets.token_urlsafe(32)
        expiry = time.time() + days * 86400
        with self.lock, self.db() as db:
            db.execute('INSERT INTO projects VALUES(?,?,?,?,NULL)', (ident, _hash(token), expiry, _stamp()))
        return {'id': ident, 'url': self.public_url + '/' + ident + '/',
                'upload_token': token, 'expires_at': expiry}

    def authenticate(self, token):
        if not isinstance(token, str) or not token.startswith('ap_') or len(token) > 160:
            return None
        with self.db() as db:
            row = db.execute('SELECT id,expires_at FROM projects WHERE token_hash=?', (_hash(token),)).fetchone()
        if not row:
            return None
        return {'id': row['id'], 'expires_at': row['expires_at'],
                'status': 'active' if row['expires_at'] > time.time() else 'expired',
                '_token_hash': _hash(token)}

    @staticmethod
    def _revision(row):
        return {'id': row['id'], 'url': 'assets/' + row['id'] + '.glb',
                'created_at': row['created_at'], 'note': row['note'],
                'bytes': row['bytes'], 'sha256': row['sha256'],
                'animations': json.loads(row['animations']), 'mesh_count': row['mesh_count']}

    def publish(self, project, rawbytes, note='', client_id=''):
        info = inspect_glb(rawbytes)
        if not isinstance(note, str) or len(note) > 4000:
            raise ProgressInvalid('Revision note must be at most 4000 characters')
        sha = hashlib.sha256(rawbytes).hexdigest()
        if not client_id:
            client_id = sha
        if not isinstance(client_id, str) or not CLIENT.fullmatch(client_id):
            raise ProgressInvalid('Invalid upload client ID')
        if not isinstance(project, dict) or not ID.fullmatch(str(project.get('id', ''))):
            raise ProgressInvalid('Invalid project')
        temporary = None
        final = None
        committed = False
        linked = False
        try:
            with self.lock, self.db() as db:
                db.execute('BEGIN IMMEDIATE')
                # Revalidate both project identity and exact credential in the write transaction.
                current = db.execute('SELECT * FROM projects WHERE id=? AND token_hash=?',
                                     (project['id'], project.get('_token_hash', ''))).fetchone()
                if not current:
                    raise ProgressInvalid('Invalid project credentials')
                if current['expires_at'] <= time.time():
                    raise ProgressExpired('Upload access expired')
                existing = db.execute('SELECT * FROM revisions WHERE project_id=? AND client_id=?',
                                      (project['id'], client_id)).fetchone()
                if existing:
                    if existing['sha256'] != sha:
                        raise ProgressInvalid('Upload client ID was already used for different content')
                    return {**self._revision(existing), 'duplicate': True}
                count, size = db.execute('SELECT COUNT(*),COALESCE(SUM(bytes),0) FROM revisions WHERE project_id=?',
                                         (project['id'],)).fetchone()
                if count >= MAX_REVISIONS or size + len(rawbytes) > MAX_PROJECT_BYTES:
                    raise ProgressQuota('Progress history quota reached')
                ident = uuid.uuid4().hex
                directory = self.files / project['id']
                directory.mkdir(exist_ok=True, mode=0o700)
                fd, temporary = tempfile.mkstemp(prefix='.upload-', dir=directory)
                with os.fdopen(fd, 'wb') as file:
                    file.write(rawbytes)
                    file.flush()
                    os.fsync(file.fileno())
                final = directory / (ident + '.glb')
                # Hard link is atomic and refuses to overwrite any existing revision file.
                os.link(temporary, final)
                linked = True
                os.unlink(temporary)
                temporary = None
                db.execute('INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)',
                           (ident, project['id'], client_id, _stamp(), note, len(rawbytes), sha,
                            json.dumps(info['animations']), info['mesh_count']))
                db.execute('UPDATE projects SET current_revision=? WHERE id=?', (ident, project['id']))
                result = self._revision(db.execute('SELECT * FROM revisions WHERE id=?', (ident,)).fetchone())
            committed = True
            return {**result, 'duplicate': False}
        finally:
            if temporary is not None:
                Path(temporary).unlink(missing_ok=True)
            if final is not None and linked and not committed:
                final.unlink(missing_ok=True)

    def manifest(self, project_id):
        if not isinstance(project_id, str) or not ID.fullmatch(project_id):
            return None
        with self.db() as db:
            project = db.execute('SELECT id,current_revision FROM projects WHERE id=?', (project_id,)).fetchone()
            if not project:
                return None
            revisions = [self._revision(row) for row in db.execute('SELECT * FROM revisions WHERE project_id=? ORDER BY rowid DESC', (project_id,))]
        return {'projectid': project['id'], 'current_revision': project['current_revision'], 'revisions': revisions}

    def asset(self, project_id, revision_id):
        if not isinstance(project_id, str) or not ID.fullmatch(project_id) or not isinstance(revision_id, str) or not ID.fullmatch(revision_id):
            return None
        with self.db() as db:
            row = db.execute('SELECT id FROM revisions WHERE project_id=? AND id=?', (project_id, revision_id)).fetchone()
        if not row:
            return None
        path = self.files / project_id / (revision_id + '.glb')
        if path.is_symlink() or not path.is_file():
            return None
        return path

def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--public-url', default='https://kevinatruong.com/agent-board/progress')
    sub = parser.add_subparsers(dest='command', required=True)
    create = sub.add_parser('create')
    create.add_argument('--days', type=float, default=7)
    args = parser.parse_args()
    store = ProgressStore(args.root, args.public_url)
    if args.command == 'create':
        print(json.dumps(store.create(args.days)))
if __name__ == '__main__':
    main()
