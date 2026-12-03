# Contour fit v12

Input: released v11 GLB, SHA7997ce98887f4e6a548283c64ba5ce436dd634cd8edb0d2a855c85a79ecbc2c2.
Requires numpy and scipy. Reproduce:

python3 build.py --input /path/to/v11.glb --output /tmp/contour-raw.glb
python3 smooth-hood-normals.py --input /tmp/contour-raw.glb --output /tmp/v12.glb

The build evaluates idle skinning, applies a continuous image-space contour-guided field in 3D posed coordinates, then solves back to rest-space. Hood uses a bounded60% target correction, sleeves80%, lower pants full target correction with smooth transition. The smaller hood step avoids excessive folding of the reconstructed surface. Shoes/head/neck are spatially protected. Sleeve interior curve has a localized visual-guide correction. Normals use the inverse Jacobian; sparse wave morph coordinates are mapped consistently. A localized normal cleanup reduces hood shading roughness. Mesh topology, joints, weights, textures, and four animation clips remain unchanged.

Outer contour measurements use actual final export renders, uniform totalheight1027px and the same camera. Inner lines are manual picks, roughly10px uncertain, not subpixel seam accuracy. Cloth folds and materials remain visibly different from the reference. No new hood geometry from rejected experiments is included.
