# Mini Kevin avatar studio

Maintained source for the standalone public `https://kevinatruong.com/avatar/` viewer.
The source was promoted from the local `mini-kevin-avatar-studio` experiment.

## Build

Use the repository's Node 22.22.1 runtime. From `frontend`:

```sh
npm ci
npm run build:avatar
npm run test:avatar
npm run build
npm run check
```

The regular frontend build invokes `build:avatar` automatically before Astro.
Source `avatar/public/` is copied to ignored `public/avatar/`; `avatar/src/main.js`
is bundled with the frontend's pinned Three.js and esbuild dependencies.
Astro then copies the generated output into `dist/avatar/`.
Do not edit generated `public/avatar/` or `dist/avatar/` files.

Before publishing the completed model, require it and all four animation clips:

```sh
node avatar/scripts/check-build.mjs --require-model
```

## Model assets

Place the final self-contained GLB at `avatar/public/models/kevin.glb`.
It must contain named `idle`, `wave`, `walk`, and `dance` clips.
`src/model-loader.js` centers and scales it for the viewer and uses its actual
embedded clips. Missing clips disable their buttons rather than faking motion.
The older procedural source is retained for history but is not imported by the
viewer. Loading and errors never substitute the rejected model. The default
pose and idle use relaxed arms alongside the body, not hands in pockets.

`public/concept.png` is the newly approved front arms-down reference, generated directly
from Kevin’s original three-quarter concept and adopted on December 3, 2026.
The prior front derivative is retained in the comparison history.
The viewer provides orbit/zoom, camera presets, auto rotation, a concept panel,
four animation controls, a static T-pose, pause, and speed. Assets use relative links for `/avatar/`.

## Blender source

The original procedural builders in `blender/` are retained for history. Their
published result was rejected for likeness and is not the replacement pipeline.

The latest four-view contour fit is maintained in `blender/contour-fit-v22/`. It makes a bounded hood profile adjustment and improves lower-pants drape against fixed front, three-quarter, back and T-pose references. The default stays arms down. Before/After at `/avatar/compare/` uses v18 and v22, with tracked inner guides and width samples. Angular hood folds and some sleeve boundaries remain imperfect.

The preceding fit is maintained in `blender/four-fit-v18/`. It adjusts lower-leg drape, hand orientation and head placement, with frozen camera and Before/After overlays for all four views. The hood repair was rejected and is not included.

The preceding torso-to-inner-sleeve surface smoothing is maintained in
`blender/torso-smoothing-v15/`. It rounds the concave contact channel, with
textured and uniform-clay before/after close-ups at the comparison root.

The preceding lower inner-sleeve correction is maintained in `blender/hood-sleeve-v14/`.
The comparison root shows fresh front and three-quarter before/after overlays,
with guides tracked on the actual mesh. Hood repair remains unresolved; failed
hood variants were excluded from the published asset.

The preceding depth-only fit against the generated three-quarter arms-down reference is maintained in `blender/three-fit-v13/`. Before/After controls at the comparison root show the new reference and exact model renders. Hood and lower inner-sleeve residuals remain visible.

The contour-guided hood, lower-pants, and inner-sleeve correction is
maintained in `blender/contour-fit-v12/`, using v11 as its source. The simplified
comparison root provides Before/After versions and fresh contour snapshots.

The shoulder and hood adjustment is maintained in `blender/shoulder-hood-v11/`.
It rebuilds from the same neck intermediate as shape-v10, with farther inward
shoulder roots and a more prominent folded hood rim.

The neck, shoulder placement and sleeve profile correction is maintained
in `blender/shape-v10/`, applied after outfit-v6. See `/avatar/compare/shape-v10/`
for matched before/after overlays and measurements.

The bounded hoodie and pants volume pass is maintained in
`blender/outfit-v6/`, applied to the face-cleanup release. It preserves the
arms-down default and four animation clips. Hood reconstruction remains pending.

The face color and normal cleanup is maintained in `blender/surface-v4/`
and is applied after the geometry and animation rebuild maintained in
`blender/proportions-v3/`, reusing the corrected rest source in
`blender/refinement-v2/`. The original reconstruction recipe remains in
`blender/reconstruction/` for provenance. FLUX.3 Klein produced a
technical T-pose from the approved arms-down reference using a free generation.
The official Tencent Hunyuan3D-2.1 Space reconstructed the mesh. Blender cleanup,
materials, skinning and four original animations follow. The final rig returns
the character to relaxed arms down. The technical T-pose does not replace the
approved appearance reference. Reconstruction and hidden surfaces remain
interpretations, not an exact scan. See its README for offline rebuild commands, provenance and remaining limits.

Run `python3 avatar/scripts/verify-glb.py avatar/public/models/kevin.glb` and
`node avatar/scripts/verify-motion.mjs avatar/public/models/kevin.glb` from frontend
after replacing the export. These check structure and sampled deformation, not
visual likeness, clothing intersections or animation quality.

## Publish and rollback

The portfolio's existing frontend workflow publishes pushes to `main` touching
`frontend/**`. No Nginx edit, new port, or service is required. The route is served
from `/srv/kevin/web/kevinatruong.com/avatar/` by the existing static root.

Verify live HTML, JS, CSS, and GLB responses and the full mobile browser flow.
The existing deployment uses rsync without deletion. To withdraw the new route,
archive its server directory explicitly; reverting source alone will not remove
already served files. To roll back an update, redeploy its prior known-good commit.

## Reference comparison

`public/compare/` serves `/avatar/compare/` with front, three-quarter, back and
front T-pose views. The `live-v22` snapshot uses exact v18 and v22 model renders,
uniform crown-to-sole alignment and a frozen camera per view. The generated
back and T-pose references are design interpretations derived from the approved
front and three-quarter images, not calibrated evidence of hidden geometry.
See `blender/contour-fit-v22/` for this contour pass and measurements. `blender/four-fit-v18/` documents the corrected static hand pose and earlier fit. The initial reference generation remains in `blender/multiview-v17/`.

T-pose uses a landscape canvas so full hands and feet fit. It is a temporary
render pose and does not alter the viewer's arms-down default or four clips.
Outer contours use model alpha and seeded reference segmentation. Inner guides
are approximate shaded boundaries; the back hood lower fold is manually picked.
Historical comparison directories remain fixed audit snapshots.


## Historical T-pose reference revision v19

`public/compare/live-v19/` is a reference-only revision derived from the approved
arms-down concept and the previous generated T-pose. The regenerated pose has a
more compact arm span. It is an inferred technical design reference, not new
observed anatomical evidence. Current v18 model geometry, arm lengths, rig and
animations remain unchanged. All other views reuse v18 references and renders.

The comparison opens the T-pose directly at `/avatar/compare/?view=tpose`.
Its new reference segmentation, contours, metrics and overlays are rebuilt by
`python3 blender/tpose-reference-v19/build.py`. The original generation, exact
prompt and provenance are preserved. Historical v17 and v18 audits are unchanged.
Metric changes caused by the regenerated reference are not model improvements.
A separately validated derivative generated directly from the approved front and three-quarter is now preserved in `public/compare/live-v20/` and used by Compare. The v19 revision remains unchanged for comparison history.

The v19 method tests are documented in `blender/method-tests-v19/` and published separately at `/avatar/experiments/`. At that test publication the main model remained v18; the current contour pass is v22. A regenerated compact-arm T-pose reference replaces the earlier overlong-arm derivative; the reference update is explicitly distinguished from a model improvement.

## Viewer T-pose

The viewer offers a static T-pose alongside Idle, Wave, Walk and Dance. It derives a constant rig clip at load time from the named upper-arm, forearm and hand bones, retaining the idle torso/legs and aligning actual distal hand geometry horizontally. This uses the comparison pose recipe and does not alter the GLB or default arms-down idle. Mixer crossfades preserve transitions; wave morph corrections reset on entry to T-pose. A model without the required named arm rig disables this control.

Run `node avatar/scripts/verify-tpose.mjs avatar/public/models/kevin.glb` from `frontend` to verify evaluated horizontal arms/hands, static pose stability, morph reset, and return to the existing clips. This check also runs before deployment.
