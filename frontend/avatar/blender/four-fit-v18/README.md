# Four-view contour fit v18

Before is published v15, SHA `0c0ffcee33900c7d89d72b275a7507406d337ed1a28ec8b72a1c46872138f413`.
After is the combined accepted model, SHA `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`.

Three accepted edits are composed once in this order:

1. `python3 pants/apply.py --input before.glb --output pants.glb`
2. `python3 sleeves/build.py --input pants.glb --output hands.glb`
3. `python3 head/apply.py --input hands.glb --output candidate.glb`

Run in a scratch copy because each step writes its own provenance JSON. Python requires numpy/scipy. Keep `pants/width-profile.json` beside its transform. The exact baseline is recoverable from portfolio commit `d4e9f2060b8fd642146e367bcb864880aaa4488e`, path `frontend/avatar/public/models/kevin.glb`. Do not apply these incremental fields twice.

Pants: bounded lower-leg width and front-depth adjustment. Hands: 18 degree inward wrist orientation in all four clips, retaining arms-down idle. Head: rigid forward placement by0.25 units with its rest pivot, bind correction and four translation tracks. Exposed neck bridges into the fixed garment. Face shape is retained; small mixed-weight lower-jaw motion coupling is documented in `head/verification.json`. The existing jaw material edge is still visible from the side.

Hood variants were rejected: added resolution and a new local surface patch both introduced pleats or exposed/intersecting surfaces. `hood/REPORT.md` documents the ten interleaving union boundaries that prevented a safely bounded replacement. No rejected hood mesh was included. The original upper hood and inner sleeve geometry remains imperfect.

## Measurements and cameras

All four Compare views use actual final GLB renders, the same frozen camera before/after, and a fixed uniform baseline alignment. No horizontal stretching or per-version camera tuning. Front0/0, three-quarter-30/6, Back180/0. Orthographic4.48415 at768x1152. T-pose uses1152x768 and scale6.726225. The corrected temporary pose aligns upper/forearms plus actual distal hand geometry horizontally; both Before and After use it. This does not change the viewer default.

`audit.py --baseline before.glb --candidate candidate.glb --snapshot /path/to/live-v17 --output compare` uses sibling raw `before-{view}.png` and `after-{view}.png`, fixed reference contours and no new reference generation. Whole mean outer row-edge error in pixels: Front8.216 to7.350, Three24.491 to15.439, Back9.413 to8.740, T-pose15.268 to15.068. The gains differ substantially across views. These are projected silhouette measurements, not complete likeness scores. `metrics.json` includes region bands and IoU. Front/three-quarter are the approved design references; Back/T-pose are inferred and inconsistent in some proportions, especially arm length. Arms were not lengthened to force a conflicting inferred target.

The underlying garment internal boundaries are unchanged in idle, so v15 model guide points are retained for both versions. The head placement alters shading and occlusion but not those garment coordinates. Inner lines are approximate shaded boundaries with about10px uncertainty, not exact topology measurements.

## Rendering and verification

Render scripts need the local large Blender fixture assets under `mini-kevin-avatar-studio/reconstruction`: `surface-v4/exported-review.blend` and `hoodie-v5/prototype.py`. Set `AVATAR_FIXTURE_ROOT` to that directory when running this maintained copy. Use Blender `--background --python render-front-three.py -- --input candidate.glb --prefix after --pitch 6 --side` and the equivalent `render-extra.py` call. `motion.py` reads sibling `candidate.glb` and renders wave25/walk18/dance30. Preserve raw PNG alpha for silhouette extraction.

`verify-combined.py --before before.glb --after candidate.glb --output verification.json` confirms exact topology/materials/UV/weights/colors/shoes and all animation times. Only hand rotation and head translation tracks may change; only the head bind/pivot changes. Repository structure and sampled motion/transition checks passed. Parent reviewed textured front/three/back/T-pose overlays, side comparison and wave/walk/dance frames. Full model contours and numeric results are published at `/avatar/compare/live-v18/`.
