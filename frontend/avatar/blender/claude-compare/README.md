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
