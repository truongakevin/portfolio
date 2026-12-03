# Hunyuan T-pose candidate

This is a generated-geometry candidate, not the rejected procedural Blender avatar. Promoted into the avatar viewer after browser review.

## Provenance

- Input: `reference.png`, the supplied neutral T-pose image (960 x 1024).
- Generation: public `tencent/Hunyuan3D-2.1` space, shape model `tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1`.
- Submission: one generation submission, seed 1234, 30 steps, guidance 5, octree resolution 256, remove background enabled.
- `provenance.json` records generation parameters and original mesh counts.
- Raw `source.glb` remains unmodified: 239325 vertices and 478654 faces.
- Rebuild locally without submitting another generation.

## Rebuild without generation

Using Blender 4.3.1:

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --python frontend/avatar/blender/reconstruction/preview.py
/Applications/Blender.app/Contents/MacOS/Blender -b --python frontend/avatar/blender/reconstruction/color.py
/Applications/Blender.app/Contents/MacOS/Blender -b --python frontend/avatar/blender/reconstruction/rig.py
```

`preview.py` normalizes the source and renders clay views. `color.py` trims the generated floor slab fused into the soles (cut z = 0.104423), caps only the resulting sole boundaries, reduces the mesh to 45458 triangles, and creates a projected reference atlas with uniform side/back colors. It does not cut or cap limbs. The mouth neighborhood is flattened into a fitted cheek surface. `rig.py` adds rounded platform soles and creates an 18-bone armature with continuous spatial weights, explicitly keeps only four normalized influences per vertex, and exports `candidate.glb` and `candidate.blend`.

Exactly four original looping actions: `idle`, `walk`, `wave`, `dance`. Default idle has relaxed lowered arms. No pocket pose or sleepy action. No facial blink is claimed on this continuous generated face mesh.

## Verification

`deformation-audit.json` measures evaluated adjacent-edge length relative to the rest mesh over 21 frames of each action. It records the worst edge, frame, rest position, and absolute change. This is stricter than an overall finite-bounds test, but still requires visual review. Current maxima are approximately 1.70x idle, 2.29x walk, 1.86x wave, and 2.25x dance. The walk outlier is in the inner lower leg and changes by about 0.064 model units, rather than a detached limb spike.

Rendered checks: `pose-idle.png`, `pose-wave.png`, `pose-walk.png`, `pose-dance.png`, `pose-idle-side.png`, `pose-idle-back.png`. Export contains one image, a base-color texture, COLOR_0, JOINTS_0 and WEIGHTS_0.

## Remaining limitations

This is a closer stylized reconstruction, not an exact model of the concept. Geometry was inferred from one view; the rear hair and hood are generated interpretations. Finger detail is simplified. Crotch geometry has a narrow connected bridge, so walking uses conservative in-place motion and continuous central weights. Rounded 0.225-unit platform soles with a black foxing stripe are attached to the foot bones. Reference projection is manually aligned, so small color boundaries around the hairline, ear, hem and footwear remain. Back colors are broad hand-assigned regions, not a generated texture atlas. All four motions and the revised footwear have been reviewed in the narrow browser viewer.
