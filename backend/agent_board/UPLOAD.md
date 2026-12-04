# Upload avatar progress from WSL

This uploads an exported self-contained GLB to the progress viewer. It does not start Claude, spend model credits, open a laptop port, or create a tunnel. Only use avatar files approved for this personal website. The viewer is publicly accessible to people with its unlisted link.

Download the generic uploader once:

```bash
mkdir -p ~/avatar-progress
cd ~/avatar-progress
curl -fL https://kevinatruong.com/agent-board/upload.py -o upload.py
```

After each export, run:

```bash
python3 ~/avatar-progress/upload.py /path/to/mini_kevin_web.glb --note 'Hood and shoulder revision'
```

Paste the avatar upload token at the hidden prompt. Do not enter your Anthropic API key. No token is accepted as a command-line argument. `AVATAR_UPLOAD_TOKEN` is an alternative for processes whose environment is already set privately.

To explicitly save the upload token on this WSL installation, add `--save-token` once. It creates `~/.config/kevin-avatar-upload/token` with mode0600 under a mode0700 directory. Later uploads reuse it. Stop or remove this saved credential locally when it is no longer needed. Tokens expire server-side, and an expired token must be replaced rather than bypassed.

Optional: watch one repeatedly exported file:

```bash
python3 ~/avatar-progress/upload.py /path/to/mini_kevin_web.glb --watch
```

The watcher checks every two seconds and waits for a size/mtime unchanged for at least three seconds. It uploads only when contents or note change. Ctrl+C stops it. After an export finishes, each successful upload prints the stable viewer link and embedded animation names. On network or validation failure the watcher exits, so fix the issue and restart it. Repeating an identical upload is idempotent and does not add another revision.

Limits: GLB2 only, at most32MiB per model. Revision notes are limited to1000 UTF-8 bytes. The server also checks structure, external asset references and project quotas. Prefer the self-contained web GLB. Do not upload `.blend`, editor HTML, scripts, work folders or API keys. The viewer plays the animations embedded in the uploaded GLB.

No third-party Python packages are required. `python3 -m unittest discover -s backend/agent_board -p 'test_upload.py'` tests raw HTTP delivery, Unicode revision notes, idempotency IDs, redirect credential protection, malformed input, token storage permissions and safe output. Actual WSL upload is a separate integration check.
