# Claude snapshot contour comparison

`render.py` imports the frozen uploaded Claude GLB and renders only authored
`mk_default` / `mk_always` variants, with covered base-body parts hidden.
See the render script for invocation. The comparison does not modify the GLB.

`contours.py` builds `public/claude-compare/data.json`, overlay images and a
contact sheet from the registered model images and the existing four-view
reference pack. Run with the system Python that has NumPy, Pillow and OpenCV:

```sh
python3 frontend/avatar/blender/claude-compare/contours.py
```

Blue outer contours are measured from the model render alpha threshold at 128.
Pink silhouettes and approximate pink inner guides come from the existing
`compare/live-v22` pack. Blue inner guides in `inner-guides.json` are separately
manually traced on this Claude snapshot's shaded renders. They describe hood
lower rims and sleeve/torso creases. Their uncertainty is approximately 10 pixels;
they are not automatic topology extraction. T-pose has no invented inner guide.

Rendered images are uniformly crown-to-sole registered, then centered near the
soles. This preserves width discrepancies. Front and three-quarter are primary
approved references; back and T-pose are generated interpretations. Measurements
are projected image pixels, not physical dimensions. Full silhouettes include
pose. An outer overlap score does not establish facial, material or fold likeness.

The frozen revision, SHA256, pose, camera and registration are recorded in
`public/claude-compare/assets/render-provenance.json`. The uploaded model may
continue changing independently of this comparison snapshot.

## Whole-figure alignment revision

The comparison retains the original fit behind **Before alignment**. `align.py`
fits one uniform scale, x/y translation and a small roll against the whole
silhouette. `camera-search.py` uses the unchanged evaluated mesh exported by
`export-geometry.py` to compare yaw/pitch candidates. Search metrics are retained
in `assets/camera-search.json`.

The reviewed three-quarter view uses yaw -25 degrees, pitch 0 degrees. This was
selected over the silhouette-only winner (-32, 1) because eyes and mouth overlap
more closely in the shaded overlay. Remaining hood and sleeve differences are
visible geometry discrepancies. Other views retain their original camera angle.
No uploaded GLB vertices, rig or animation keys are edited by this alignment pass.

`align-inner.py` transforms blue manual guides with the same affine matrix as the
image. Three-quarter guides are independently retraced on the new camera render.
`publish-alignment.py` assembles the before/after data and regenerated contours.
Exact transforms are in `assets/alignment.json`; original comparison data is in
`assets/before-data.json`. Pixel metrics have the same approximate-reference
limitations as the initial comparison.

Public URL: `/avatar/claude/codex/`, an Nginx alias to the static
`/avatar/claude-compare/` asset directory. Both addresses serve the same snapshot.
