#!/usr/bin/env python3
"""Outbound HTTPS polling worker for a temporary Claude message board.

No third-party Python packages. Prompts and Claude authentication stay local;
only board messages and completed text replies cross the board API.
"""
import argparse
import getpass
import json
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request


class StopWorker(Exception):
    """Normal terminal condition such as room expiry or authentication failure."""


class BoardError(Exception):
    pass


class Board:
    def __init__(self, url, token):
        parsed = urllib.parse.urlsplit(url)
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError('Use an API URL without credentials, query, or fragment.')
        if parsed.scheme != 'https' and not (parsed.scheme == 'http' and parsed.hostname in ('localhost', '127.0.0.1', '::1')):
            raise ValueError('The board requires HTTPS (HTTP is allowed only for local tests).')
        self.url, self.token = url.rstrip('/'), token

    def request(self, method, path, data=None):
        body = None if data is None else json.dumps(data).encode('utf-8')
        req = urllib.request.Request(self.url + path, data=body, method=method,
                                     headers={'Authorization': 'Bearer ' + self.token,
                                              'Content-Type': 'application/json',
                                              'Accept': 'application/json'})
        # Do not forward bearer credentials across any redirect.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None
        try:
            with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as response:
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise BoardError('Board response exceeded the size limit.')
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403, 410):
                raise StopWorker('Board access ended or the token was rejected (HTTP %s).' % exc.code) from None
            raise BoardError('Board returned HTTP %s.' % exc.code) from None
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise BoardError('Could not exchange messages with the board (%s).' % type(exc).__name__) from None

    def messages(self, after=0):
        data = self.request('GET', '/messages?after=%d' % after)
        room = data.get('room', {})
        if room.get('status') in ('stopped', 'expired'):
            raise StopWorker('Room is %s.' % room['status'])
        return data

    def heartbeat(self, status):
        return self.request('POST', '/heartbeat', {'status': status})

    def post_reply(self, source, reply):
        return self.request('POST', '/messages', {'text': reply, 'reply_to': source,
                                                'client_id': 'reply-%s' % source})


def private_state_path(room_id, root=None):
    if not isinstance(room_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', room_id):
        raise BoardError('The server returned an invalid room ID.')
    directory = (Path(root) if root else Path.home() / '.local/share/agent-board') / room_id
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    directory.chmod(0o700)
    return directory / 'worker-state.json'


def save_state(path, state):
    fd, temp = tempfile.mkstemp(prefix='.worker-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            json.dump(state, handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        path.chmod(0o600)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def load_state(path):
    if not path.exists():
        return {'cursor': 0, 'session_id': None, 'pending': None}
    try:
        state = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(state, dict) or not isinstance(state.get('cursor'), int):
            raise ValueError()
        return state
    except (OSError, ValueError):
        raise BoardError('Local worker state is invalid. Inspect it locally before starting a new conversation.') from None


def claude_reply(text, session_id, cwd, executable='claude', timeout=240):
    command = [executable, '-p', '--output-format', 'json', '--tools', '',
               '--disallowedTools', 'mcp__*', '--strict-mcp-config',
               '--mcp-config', '{"mcpServers":{}}', '--max-turns', '1']
    if session_id:
        command.extend(['--resume', session_id])
    # Never use a shell. User-authored text is stdin, not flags or shell syntax.
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, cwd=str(cwd),
                               start_new_session=(os.name == 'posix'))
    try:
        stdout, stderr = process.communicate(text, timeout=timeout)
    except BaseException:
        if os.name == 'posix':
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        else:
            process.terminate()
        try:
            process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            if os.name == 'posix':
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                process.kill()
            process.communicate()
        raise
    if process.returncode:
        raise BoardError('Claude CLI failed locally. Check its authentication, managed policy, and CLI version. No automatic model retry was made.')
    try:
        result = json.loads(stdout)
        reply = result['result']
        if result.get('is_error') or not isinstance(reply, str) or not reply.strip():
            raise ValueError()
        if len(reply.encode('utf-8')) > 24_000:
            reply = reply.encode('utf-8')[:23_800].decode('utf-8', 'ignore') + '\n[Reply truncated by the worker.]'
        returned_session = result.get('session_id')
        if returned_session is not None and not isinstance(returned_session, str):
            raise ValueError()
    except (ValueError, TypeError, KeyError):
        raise BoardError('Claude returned no usable text result. Inspect the CLI locally; no automatic model retry was made.') from None
    return reply, returned_session or session_id


def run_worker(board, poll=5, max_replies=20, mock=False, state_root=None, executable='claude', sleep=time.sleep):
    initial = board.messages(0)
    path = private_state_path(initial.get('room', {}).get('id'), state_root)
    state = load_state(path)
    # A fresh process reconciles against the full bounded room history.
    state['cursor'] = 0
    delivered = 0
    first = initial
    while delivered < max_replies:
        if state.get('pending'):
            pending = state['pending']
            board.post_reply(pending['source'], pending['reply'])
            state['cursor'] = max(state['cursor'], pending['source'])
            state['pending'] = None
            save_state(path, state)
            delivered += 1
            if delivered >= max_replies:
                break
        try:
            board.heartbeat('waiting')
            data = first if first is not None else board.messages(state['cursor'])
            first = None
            messages = sorted(data.get('messages', []), key=lambda item: item['id'])
            replied = {item.get('reply_to') for item in messages if item.get('sender') == 'claude'}
            for message in messages:
                ident = message['id']
                if not isinstance(ident, int) or ident <= state['cursor']:
                    continue
                if message.get('sender') not in ('codex', 'kevin') or ident in replied:
                    state['cursor'] = ident
                    save_state(path, state)
                    continue
                board.heartbeat('running')
                if mock:
                    reply, session = '[MOCK CLAUDE WORKER, no model call] Received: ' + message['text'], state.get('session_id')
                else:
                    reply, session = claude_reply(message['text'], state.get('session_id'), path.parent, executable)
                # Persist completed output before attempting any network delivery.
                state['session_id'] = session
                state['pending'] = {'source': ident, 'reply': reply}
                save_state(path, state)
                board.post_reply(ident, reply)
                state['pending'] = None
                state['cursor'] = ident
                save_state(path, state)
                delivered += 1
                print('Posted reply %s of %s.' % (delivered, max_replies), flush=True)
                if delivered >= max_replies:
                    break
            if delivered < max_replies:
                sleep(poll)
        except StopWorker:
            raise
        except BoardError:
            # A pending output can safely retry its idempotent post on restart.
            # Other errors do not automatically trigger another paid invocation.
            try:
                board.heartbeat('error')
            except (BoardError, StopWorker):
                pass
            raise
    try:
        board.heartbeat('waiting')
    except (BoardError, StopWorker):
        pass
    print('Reply limit reached. Worker stopped.', flush=True)
    return delivered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='https://kevinatruong.com/agent-board/api')
    parser.add_argument('--poll', type=float, default=5)
    parser.add_argument('--max-replies', type=int, default=20)
    parser.add_argument('--mock', action='store_true', help='Clearly labeled mock replies, no Claude call')
    args = parser.parse_args()
    if not 2 <= args.poll <= 60:
        parser.error('--poll must be between 2 and 60 seconds')
    if not 1 <= args.max_replies <= 30:
        parser.error('--max-replies must be between 1 and 30')
    executable = shutil.which('claude')
    if not args.mock and not executable:
        parser.error('claude is not available in this WSL terminal PATH')
    token = os.environ.get('AGENT_BOARD_TOKEN') or getpass.getpass('Board worker token (not your Anthropic API key): ').strip()
    if not token:
        parser.error('A board worker token is required')
    try:
        board = Board(args.url, token)
        print('Outbound polling only. Dedicated %s session. Ctrl+C stops this worker.' % ('MOCK' if args.mock else 'text-only Claude'), flush=True)
        run_worker(board, args.poll, args.max_replies, args.mock, executable=executable or 'claude')
    except StopWorker as exc:
        print(str(exc), file=sys.stderr)
        return 0
    except (BoardError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('\nWorker stopped.', file=sys.stderr)
        return 0
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
