# Fresh reference-traced hair experiment

The default scratch hair uses zero vertices from the previous hair. All18,464
vertices are newly generated: one scalp/nape envelope derived from the bare head
proportions, and eleven puffed polygon volumes for crown, fringe, temples and
paired side flips. The original hair exists only as unused binary history in
the GLB prefix and as other selectable styles, not in the scratch primitive.

Reference boundaries for main sweep, left fringe, left temple and right crown
were manually traced in the registered768x1152front and three-quarter images.
reference-guides.json records those guides and their12px uncertainty. Additional
fringe and side-flip polygons are explicitly recorded by build.py, not generated
from old hair shapes. New roots use a fresh scalp envelope.

project.py derives affine GLB-to-image projection matrices from the frozen
Blender rig/camera and fixed registration. It uses old vertices only to calibrate
the coordinate transform; no old positions become new hair geometry. Calibration
maximum residual is0.00013px. Projection fixtures are retained as JSON here.

build.py solves approximate paired-boundary depth, then regularizes it outside
the new scalp. Front XY is adjusted to preserve the traced image boundary.
Puffed front/back surfaces provide volume. The point correspondence between two
AI-generated reference views is approximate and not anatomical truth.

Three trials were tested:
1. Boundary-only scalp depth constraints let surface interiors pass inside the
   convex shell, losing upper clump separation.
2. Per-vertex scalp-depth constraint plus second side-flip layer, coherent but
   still cap-like. This is the selected prototype.
3. Recessed front shell exposed a small skin slit between main sweep and fringe.
   Rejected, restored trial2.

The result is NOT judged closer than the refined Reshaped V9. The crown still
reads like a cap with attached puffed clumps, and side flips resemble tabs.
Front construction-boundary residual is effectively zero by construction, but
this is not visible-edge likeness. Skull coverage forces substantial3/4error:
main sweep mean44.4px/max71.3px; left fringe mean51.2px. No camera or image fit
was changed to conceal that discrepancy. The differences remain in the overlays.

The fresh primitive is bound to original skin0/head joint5. All original binary
bytes, nonhair meshes, node transforms, materials, skin and animation arrays are
unchanged. verify.py checks independent metadata identity, new accessor IDs,
finite unit normals, indices and exact head weights. No hat morphs are authored;
integration should use the declared fittedV9 hair fallback under hats.

Build from version9 at /tmp/claude-skull/final.glb:

```
python3 build.py
python3 verify.py
/Applications/Blender.app/Contents/MacOS/Blender -b --python ../../claude-hair/render-fixed.py -- --model /tmp/hair-lab-scratch/candidate.glb --output /tmp/hair-lab-scratch/final-render --three-yaw -25 --three-pitch 0 --views front,three
python3 ../../claude-triangle/register-fixed.py --raw /tmp/hair-lab-scratch/final-render --output /tmp/hair-lab-scratch/aligned --fixtures ../../../public/claude-compare/assets
python3 evidence.py
```

The trace evidence shows manual pink guides and actual blue constructed edges,
including edges occluded by other hair pieces. They are not automatic visible
hair contours. Default hairstyle should remainV9, with this named as a test.
