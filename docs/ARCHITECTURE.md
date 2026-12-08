# Portfolio architecture

## Ownership

- The Mac checkout is the development workspace.
- GitHub is the canonical source and deployment trigger.
- The Linux checkout at `/srv/kevin/projects/portfolio` runs the backends.
- The static frontend is deployed to `/srv/kevin/web/kevinatruong.com`.

## Repository layout

- `frontend/` contains the Astro website.
- `backend/` contains the Contact, Spotify, and TikTok services.
- `deployment/systemd/` contains the versioned service definitions.
- `deployment/nginx/public-portfolio-api.conf` contains the two public API locations included by the Linux Nginx site.
- `.github/workflows/` contains direct-to-main production deployments.
- `drafts/` is ignored and contains unpublished local work.

## Runtime configuration and data

- Production Spotify configuration lives in `/srv/kevin/config/env/portfolio.env`.
- `backend/.env` is an ignored symlink to that production file on Linux.
- TikTok archive data lives in `/srv/kevin/data/portfolio/tiktok`.
- `backend/tiktoks` is an ignored symlink to that data on Linux.
- The matching Mac TikTok archive is retained as an off-host backup.

No real environment file or TikTok archive data is committed.

## Public routes

- Frontend: `https://kevinatruong.com/`
- Mini Kevin canonical studio: `https://kevinatruong.com/avatar/`. Shared viewer
  source is `frontend/avatar/src/progress-viewer.js` and `backend/agent_board`.
  The existing progress service serves the main app; frontend static output owns
  reference/comparison studies. See `frontend/avatar/README.md` for deployment.
- Contact backend: `https://kevinatruong.com/api/contact`
- Spotify data: `https://kevinatruong.com/api/spotify/data`
- TikTok backend: `https://kevinatruong.com/api/tiktok`

The contact POST and Spotify data GET are public so the public pages work. Spotify authorization routes, TikTok, TTS, and the other private APIs stay LAN-only. Contact delivery requires same-site form metadata, rejects a hidden honeypot field and implausible form ages, blocks the Tor-hosting subnet responsible for the September 2026 spam campaign, and is limited to five requests per client IP per ten minutes plus ten total deliveries per hour. The contact service does not log submitted messages.

Use Node 22.22.1 for development and the Linux services. Run `npm ci && npm run build && npm run check` in `frontend/`, and `npm ci && npm test` in `backend/` before deployment. The deploy workflows run these checks, then verify the three backend `/health` endpoints. Frontend deployment does not delete files already on the server.

The internal service ports remain 33322, 59011, and 8855 respectively.

## Agent message board

`/agent-board/` is an authenticated temporary HTTP text relay. Source and operations: [backend/agent_board/README.md](../backend/agent_board/README.md). Independent `agent-board.service` binds loopback9553; Nginx includes its scoped snippet. WSL only polls outbound HTTPS. Model credentials stay on the work laptop.

The separate Claude avatar progress viewer at `/avatar/claude/` supports token-authenticated GLB uploads, embedded animation playback and immutable revision history. See the agent board README and `UPLOAD.md` for upload credentials, quotas and deployment. It does not replace the main avatar.

`/avatar/codex/` provides a separate version history of the saved Codex GLB exports, using the shared progress service. The Codex and Claude projects have independent revisions and upload tokens.

The Claude-style Codex working viewer is at `/avatar/claude/codex/`. It has its own
progress project (`AVATAR_CLAUDE_CODEX_PROJECT`), immutable revision history and upload
credentials. It shares the same viewer and customizer as Claude, with a reviewed
three-quarter camera preset. The first working baseline preserves Claude Pass 4
geometry and animation data; the alignment pass changed its review camera only.

Claude contour comparison remains at `/avatar/claude/codex/compare/`, linked from the
working viewer. Its static files live in `frontend/avatar/public/claude-compare`.
The nested working-viewer proxy is declared in
`deployment/nginx/avatar-claude.conf.template`.

The Codex Claude-model viewer now includes an actual triangular garment mesh
revision. Rebuild and verification source is `frontend/avatar/blender/claude-triangle`;
its original Claude baseline remains in the independent progress history.

The neckline/hood revision preserves that garment fit while revealing the neck and
flattening the collar onto the shoulders. Source and protection checks are in
`frontend/avatar/blender/claude-neck`; the comparison retains version 2 as its
before image, with front and three-quarter close-up links.

`/avatar/claude/codex/compare/` is an Nginx static alias to the frontend
`avatar/claude-compare` asset directory. The older `/avatar/claude-compare/` URL
also remains usable.

The head/ears/neck pass is owned by `frontend/avatar/blender/claude-head`. It
preserves version 3 clothing and facial/animation data, with fixed-camera
version 3 versus version 4 comparison images.

The hair/cheek pass is owned by `frontend/avatar/blender/claude-hair`. Version6
refines the hair side flares and temple locks and broadens the lower cheek normal
transition. Main crown geometry remains version4. The comparison shows version4
versus version6 with frozen normalization and front/three-quarter close-ups.

The material-only palette revision is maintained in
`frontend/avatar/blender/claude-color`. Version7 preserves all version6 geometry
and animation data, with fixed-view color sheets and material verification at
`/avatar/claude/codex/compare/`. The live viewer and comparison renderers use
different tone mapping; the palette was visually checked in both.

The progress viewer rebases color overrides on each model's exported palette.
This prevents an earlier default palette from masking material-only revisions.
Customize > Model colors restores exported colors while retaining the selected
outfit and expression, including saved non-color default preferences.

The local cheek-width revision is maintained in `frontend/avatar/blender/claude-cheeks`.
Version8 preserves head height, ears, facial features, the version7 palette and
animation data. Fixed front/three-quarter close-ups and cheek-width samples are
available at `/avatar/claude/codex/compare/`.

Bald diagnostic references and a four-view hair-hidden model comparison live at
`/avatar/claude/codex/compare/bald/` and its `compare/` subpage. Source scripts
are in `frontend/avatar/blender/claude-bald`. The comparison retains the original
model scale and registers generated references using body features only.
No live avatar geometry, hair selection or active comparison reference is replaced.

The version9 skull revision is maintained in `frontend/avatar/blender/claude-skull`.
It lowers/widens the upper skull, fits all three hairstyles and softens temple
shading. The lower face, ears, outfit, palette and animation data are preserved.
Both haired and bald comparisons now show version8 versus version9 with frozen
cameras and reference registration. Published revision25121050ea6647c6a597512eb1965974.
The upper scalp contour remains more angular than the generated reference.

Version10 default-hair revision is maintained in `frontend/avatar/blender/claude-hair-v10`.
It replaces the flat main sweep with a diagonal loft and refines supporting tips.
Hat morph corrections retain the version9 fitted hat surfaces. Skull, clothing,
colors and animations are unchanged. Main comparison now shows9 versus10;
bald comparison retains8 versus9 because the scalp did not change.
Permanent render registration is stored independently of changing provenance in
`assets/frozen-render-registration.json`. Existing camera transforms are retained.

Kevin rejected version10 hair. The hair approach lab restores version9 as default
and preserves V10 as a selectable style, alongside three independent experiments.
Version12 (4cbd285bf293469d9cc7bfb39d874afa) bundles these on the same skin, with
instant Hairstyle buttons and Customize options. Source/provenance is maintained
in frontend/avatar/blender/hair-lab. V9 binary geometry and five clips are retained.

The hair overlay viewer at /avatar/claude/codex/compare/hair-lab/ compares all
approaches using fixed head crops. Version14 adds Improvedreshape and two fully
fresh hair prototypes. Neither fresh prototype won the independent visible-form
review; V9 remains default. Source and review/projection/trace provenance are
under frontend/avatar/blender/hair-lab/{refine,scratch,hull} and approach-review.json.

The hair lab also offers original Codex v22 hair extracted from the merged old
head and fitted to the current skull. Source/provenance and independent review
are under frontend/avatar/blender/hair-lab/codex-v22. The ninth hair overlay
option uses identical front/three camera registration. Large model downloads
on /avatar/claude/codex/ disable nginx proxy temp-file spill, avoiding the
observed temp directory permission failure without changing other routes.

Additional hair method sources live in hair-lab/{connected,layered,codex-clean}:
actual voxelunion, broad polygonleaves and source boundarycleanup, respectively.
They are selectable in the shared workingcopy viewer and fixedoverlaypage.
No alternative changes the default V9, body or animation arrays.

Layered-volume retains the preferred layered outlines but gives each lock a
closed convex cross-section. Layered-seams removes detached sourceclipping
fragments without deleting coveragebands. Both feed the optional Volume locks
variant; exact face/body/rigdata and earlier styles remain protected.

## Canonical consolidated avatar studio

/avatar/ now serves the existing working-project model through /studio/{project}/
on agent-board, with Avatar/Compare/References/History views. Nginx template
`avatar-main.conf.template` owns exactroot, manifest, asset, upload, history and
staticstudy aliases. It streams large GLBs without proxytempfiles. Existing
independent projects/tokens/revisions remain unchanged; older URLs still work.
Canonical comparisons are /avatar/compare/{hair-lab,body,bald,original}/.
The gallery is /avatar/references/. Current Volume locks is selected only when
no savedworkinglook is present. ManualSave has a legacy-key Load fallback.
The earlier route-separation notes above describe the preserved history.
