# T-pose reference-only revision v19

The new generated pose is a technical interpretation of the approved arms-down
character with shorter, more compact arms than the v17 generated pose. Horizontal
shoulder-to-wrist alignment and full hand visibility are retained. Stylized palms
are viewed edge-on and do not establish detailed finger anatomy.

Run `python3 blender/tpose-reference-v19/build.py` from `frontend/avatar`. The
original generated image is preserved in `public/compare/live-v19/`. The build
uses a new manually seeded GrabCut segmentation, a uniform crown-to-sole scale
and translation, and the unchanged aligned v18 model PNGs. It regenerates only
the T-pose reference contour, overlays and measurements. Other views and model
images are linked to live-v18 to avoid redundant copies. Do not horizontally
stretch the reference or model to hide remaining arm, sleeve or hand mismatch.

`prompt.txt` contains the exact image generation prompt. `reference-generation.json`
records actual inputs, source hash, unchanged model hash and mask seed. The
source generation used approved `public/concept.png` and the previous generated
T-pose, not the three-quarter reference.

This is a reference revision, not a geometry release. Before remains v15 and
After remains v18. Changes in error relative to the old generated target cannot
be reported as an improvement to the unchanged model. Historical live-v17 and
live-v18 assets are retained byte-for-byte.
