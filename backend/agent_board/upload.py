#!/usr/bin/env python3
"""Upload a self-contained GLB preview over outbound HTTPS. Python 3.10+."""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_URL = 'https://kevinatruong.com/agent-board/api/progress/upload'
MAX_BYTES = 32 * 1024 * 1024
TOKEN_PATH = Path.home() / '.config/kevin-avatar-upload/token'


class UploadError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def validate_url(url):
    p = urllib.parse.urlsplit(url)
    if not p.hostname or p.username or p.password or p.query or p.fragment:
        raise UploadError('Use an upload URL without credentials, query, or fragment.')
    if p.scheme != 'https' and not (p.scheme == 'http' and p.hostname in ('localhost', '127.0.0.1', '::1')):
        raise UploadError('Uploads require HTTPS. HTTP is allowed only for local tests.')
    return url.rstrip('/')


def load_token(env=None, path=None, prompt=getpass.getpass):
    env = os.environ if env is None else env
    path = TOKEN_PATH if path is None else Path(path)
    token = env.get('AVATAR_UPLOAD_TOKEN', '').strip()
    if not token and path.is_file():
        if path.stat().st_mode & 0o077:
            raise UploadError('Saved token permissions are too broad. Set the token file to mode 600.')
        token = path.read_text(encoding='utf-8').strip()
    if not token:
        token = prompt('Avatar upload token (not your Anthropic API key): ').strip()
    if not token or len(token) > 256 or any(c.isspace() for c in token) or not token.isascii():
        raise UploadError('The upload token is invalid.')
    return token


def save_token(token, path=None):
    path = TOKEN_PATH if path is None else Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.parent.chmod(0o700)
    fd, temp = tempfile.mkstemp(prefix='.token-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            out.write(token + '\n')
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
        path.chmod(0o600)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def read_glb(path):
    path = Path(path)
    try:
        before = path.stat()
        if not stat.S_ISREG(before.st_mode):
            raise UploadError('Choose a regular GLB file.')
        if before.st_size > MAX_BYTES:
            raise UploadError('The GLB exceeds the 32 MiB upload limit.')
        with path.open('rb') as handle:
            raw = handle.read(MAX_BYTES + 1)
        after = path.stat()
    except OSError:
        raise UploadError('Could not read the GLB file. Check the path and local permissions.') from None
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise UploadError('The file changed while being read. Wait for the export to finish.')
    if len(raw) > MAX_BYTES:
        raise UploadError('The GLB exceeds the 32 MiB upload limit.')
    if len(raw) < 20:
        raise UploadError('The file is too small to be a GLB.')
    magic, version, length = struct.unpack_from('<4sII', raw)
    if magic != b'glTF' or version != 2 or length != len(raw):
        raise UploadError('Expected a complete GLB version 2 file.')
    return raw


def upload_id(raw, note):
    # Length prefix removes ambiguity between model bytes and the note.
    note_bytes = note.encode('utf-8')
    return hashlib.sha256(raw + struct.pack('<I', len(note_bytes)) + note_bytes).hexdigest()


def send_upload(url, token, raw, note='', timeout=120):
    url = validate_url(url)
    if not isinstance(note, str) or len(note.encode('utf-8')) > 1000:
        raise UploadError('Notes must contain at most 1000 UTF-8 bytes.')
    request = urllib.request.Request(
        url, data=raw, method='POST',
        headers={'Authorization': 'Bearer ' + token,
                 'Content-Type': 'application/octet-stream',
                 'Accept': 'application/json',
                 'X-Progress-Note': urllib.parse.quote(note, safe=''),
                 'X-Upload-ID': upload_id(raw, note)})
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=timeout) as response:
            body = response.read(1_000_001)
            if len(body) > 1_000_000:
                raise UploadError('The server response exceeded the size limit.')
            result = json.loads(body)
    except urllib.error.HTTPError as error:
        # No raw server body, request URL, local path, or credentials in errors.
        messages = {400: 'The server rejected the model or note. Export a self-contained GLB and retry.',
                    401: 'The upload token was rejected.',
                    403: 'This token does not permit avatar uploads.',
                    404: 'The upload endpoint was not found.',
                    409: 'The upload conflicts with an existing revision.',
                    410: 'The upload session expired or was stopped. Request a new token.',
                    413: 'The model exceeds the server upload size limit.',
                    415: 'The server requires a binary GLB upload.',
                    422: 'The GLB failed validation. Export a self-contained GLB and retry.',
                    429: 'The upload rate or storage quota was reached. Wait or request a new project.'}
        if 300 <= error.code < 400:
            raise UploadError('The server attempted a redirect. Upload stopped to protect the token.') from None
        raise UploadError(messages.get(error.code, 'Upload failed (HTTP %s).' % error.code)) from None
    except (urllib.error.URLError, OSError, TimeoutError):
        raise UploadError('Could not reach the upload server. Check the network and workplace policy.') from None
    except (ValueError, TypeError):
        raise UploadError('The server returned an invalid upload result.') from None
    if not isinstance(result, dict) or not isinstance(result.get('revision'), dict):
        raise UploadError('The server returned no revision information.')
    return result


def clean_label(value, limit=100):
    return ''.join(c for c in str(value) if c.isprintable())[:limit]


def report(result):
    revision = result['revision']
    print('Uploaded revision: ' + clean_label(revision.get('id', 'saved')))
    names = revision.get('animations', [])
    if isinstance(names, list):
        print('Animations: ' + (', '.join(clean_label(n) for n in names[:30]) or 'none embedded'))
    link = result.get('viewer_url', '')
    parsed = urllib.parse.urlsplit(link) if isinstance(link, str) else None
    if parsed and parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password and not parsed.query and not parsed.fragment:
        print('View progress: ' + link)


def watch(path, url, token, note='', poll=2, stable_seconds=3):
    path = Path(path)
    signature, stable_since, published = None, None, None
    print('Watching for completed GLB exports. Ctrl+C stops watching.', flush=True)
    while True:
        try:
            current_stat = path.stat()
            current = (current_stat.st_size, current_stat.st_mtime_ns)
        except FileNotFoundError:
            current = None
        if current is None:
            signature, stable_since = None, None
        elif current != signature:
            signature, stable_since = current, time.monotonic()
        elif stable_since is not None and time.monotonic() - stable_since >= stable_seconds:
            raw = read_glb(path)
            ident = upload_id(raw, note)
            if ident != published:
                result = send_upload(url, token, raw, note)
                report(result)
                published = ident
        time.sleep(poll)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path, help='Path to the exported GLB')
    parser.add_argument('--note', default='', help='Short revision note, maximum 1000 UTF-8 bytes')
    parser.add_argument('--url', default=DEFAULT_URL)
    parser.add_argument('--save-token', action='store_true', help='Explicitly save the upload token locally with mode 600')
    parser.add_argument('--watch', action='store_true', help='Upload new file contents after export has been stable for at least three seconds')
    args = parser.parse_args()
    try:
        url = validate_url(args.url)
        if len(args.note.encode('utf-8')) > 1000:
            raise UploadError('Notes must contain at most 1000 UTF-8 bytes.')
        if not args.watch:
            raw = read_glb(args.model)
        token = load_token()
        if args.save_token:
            save_token(token)
            print('Saved the upload token privately on this computer.')
        if args.watch:
            watch(args.model, url, token, args.note)
        else:
            report(send_upload(url, token, raw, args.note))
        return 0
    except KeyboardInterrupt:
        print('\nUpload watcher stopped.', file=sys.stderr)
        return 0
    except (UploadError, OSError, EOFError) as error:
        print(str(error) if isinstance(error, UploadError) else 'Could not complete local upload setup.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
