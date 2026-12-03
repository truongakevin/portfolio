# Avatar visual review

## Reference and scope

The approved appearance target is `public/concept.png`, the arms-down image.
The original hands-in-pockets concept is historical. Kevin has not accepted the
3D model as a close likeness. His latest feedback rejected both its appearance
and movement. Passing controls, export gates, or deformation checks does not
establish visual acceptance.

The visible default is relaxed arms alongside the body. There are exactly four
clips: idle, walk, wave, and dance. The character keeps the gray half-zipped
full-zip hoodie, white tee, baggy black cargos, platform black/white shoes,
textured fringe, tired eyes, no brows or nose, and small O mouth.

## Revised model and rig

- Continuous neck and tee surfaces replace broken generated neckline geometry.
- Lower-jaw smoothing and skin cleanup reduce mottling and the jagged under-ear boundary.
- Split hoodie pockets restore the diagonal pocket openings.
- Rounded white toe caps are confined to the front, with black canvas behind.
- Hands are modestly shortened and rounded while preserving the thumb gap and wrist.
- Arm pivots follow sleeve centers and the wave palm faces outward.
- Wave raises, greets, and lowers; dance keeps the arms relaxed below shoulder height.
- Walking uses separate stance/swing paths and garment bones to preserve trouser volume.

The earlier isolated calf inflation was not carried into this revision.
Overall clothing dimensions stay close to the approved front silhouette.

## Export verification

Review must use the exported GLB, not only the Blender scene. Two material bugs
were caught during roundtrip checks: constant colors multiplied by inherited
vertex colors, and a merge selecting a temporary mask instead of the actual
Color attribute. Constant and baked-texture material corners must retain white
multipliers where appropriate, and active/render color names must be preserved.

The current rig source is `blender/refinement-v2`. Its source GLB contains the
reviewed surface corrections before the animation rebuild. The historical
`blender/reconstruction` pipeline is preserved for provenance.

## Remaining visual limits

This is a revised preview, not a claim of near-identical likeness. Hair still has
smoother, more rounded clumps than the reference's broad low-poly planes. Cargo
pockets remain simplified and similarly stacked. Hands and laces are simplified.
Rear geometry is inferred from a front reference. The small inner-leg connector
still stretches during walking, and the gait uses flat feet without toe roll.

Before release, inspect actual front, side, and back playback for material
regressions, silhouette collapse, foot contact, shoulder deformation, and loop
transitions. Then verify the phone layout, controls, four-clip export, and live
asset hash. Keep these visual limits distinct from numerical test results.

## Verification of this revision

Reviewed actual exported GLB reimport renders for all four clips from front,
three-quarter, and side views. Browser checks at 390 by 844 verified visible
controls, rotation, pause, and clip switching with correct materials. The
localized wave-sleeve corrective improves the raised elbow; a fold remains
visible from the side. A numerical test using the actual viewer loader confirms
the corrective activates during wave and resets after switching to idle, walk,
or dance. Build, asset gate, four-clip structure, skinning, and Astro checks pass
(the project retains seven existing hints).
