# Proportion correction build

This pass follows the approved front reference and the equal-height width audit.
It preserves hair width and lower-trouser width, reduces footwear dimensions,
lengthens the head vertically, adjusts jacket and trouser coverage, and shortens
sleeve reach independently of hand length. Upper-chest taper fades toward the hem.

Build with Blender 4.3.1 from this directory:

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b -t 4 --python build.py
```

Inputs: `build.py`, `proportion_map.py`, and `../refinement-v2/source.glb`
(SHA256 `5046cfe294d0816b3582f75c5082182dbc30df242c2d4b43adb368aee045ec8f`).
The map is applied to the original rest geometry and bone pivots. Skin weights
are classified using retained original coordinates. Do not feed the generated
`rest-source-candidate.glb` back into the builder; that would apply the map twice.

Published candidate SHA256:
`bf6def4149a6da7d041f8be05dac941581edc9bb68e56fa1937b12618d8d89d2`.
Four clips: idle, walk, wave, dance. Default is arms down.

The independent equal-height front review found chin/eyes/hem/cuffs close to
reference landmarks, with hand length within endpoint uncertainty. GLB structure,
sampled motion and corrective transitions passed; exported front/three-quarter/
side poses and mobile-sized viewer controls were inspected. This demonstrates
proportion improvement, not completed likeness. Hair facets, face shading,
zipper/pocket details and mild wave elbow bunching remain unresolved.

The comparison page preserves the prior model audit and adds a clearly labeled
reference/before/after image. Old numeric measurements are not candidate metrics.
