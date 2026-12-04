# Four-view contour pass v22

This pass starts from published v18, SHA `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`. It uses the same approved Front and Three-quarter references and the same inferred Back and compact T-pose derivatives as `public/compare/live-v20`. No reference, camera or independent width scaling is changed to improve the result.

Accepted corrections are deliberately local:

- Pants C changes the lower ankle drape and inner opening. Shoes and upper cargo pockets stay fixed. All four ankle/hem edge measurements improve. See `pants/README.md` and its scope checks.
- Hood D lowers the high side tips slightly and expands the lower side profile. A nearest-protected-surface contact guard preserves the original head/neck junction coverage. Front and three-quarter hood outer-edge residuals improve; the lower pleats, narrow back fold and angular collar remain imperfect.

In a scratch copy, recover `review/before.glb` from commit `98e0993`, path `frontend/avatar/public/models/kevin.glb`, then run:

```sh
python3 pants/apply.py --input review/before.glb --output review/pants.glb --variant c
python3 hood/build.py --input review/pants.glb --output review/candidate.glb --profile lower-tips --dx .028 --dz 0 --tip-drop .018 --contact-guard .06
```

Apply each incremental correction once. Python requires numpy and scipy. The exact final hash is in `review/verification.json` and the comparison `data.json`.

## Verification

The maintained render recipes require the existing local Blender fixture. Set `AVATAR_FIXTURE_ROOT` to the `mini-kevin-avatar-studio/reconstruction` directory. Front is yaw0/pitch0, Three-quarter yaw-30/pitch6, Back yaw180/pitch0. T-pose uses the same temporary horizontal arm/hand pose as v18. All comparisons freeze the previously published per-view transform.

`review/audit.py` computes whole and regional projected outer-edge errors. `review/track-inner.py` raycasts the existing approximate blue guide seeds onto baseline triangles and tracks those same barycentric points on the candidate. These lines follow surface locations, not an automatic detection of a new shading boundary. Their reference uncertainty remains about10pixels. The T-pose has no invented inner guide.

`review/enrich.py` adds ten fixed-height width samples per view, before/after outer and inner overlays, and an all-four-view contact sheet. Pixel width comparisons are within a view, not a physical width comparison between portrait and landscape render scales.

Structure checks verify unchanged nodes, rig, bind matrices, exact animation keys, UVs, weights, colors, protected head and shoe geometry. Motion and runtime T-pose checks are run on the final combined GLB, followed by sampled Wave/Walk/Dance render review. These checks establish integrity, not complete likeness.

The stronger hood E was rejected because its front/back contours got worse. Uniform hood expansion and early sleeve-compression tests also had view-dependent regressions. The new model remains an incremental fit, not an exact reconstruction. Historical snapshots remain unchanged.
