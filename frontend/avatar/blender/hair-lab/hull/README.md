# Two-view visual hull study

Experimental hairstyle reconstruction. No likeness winner is claimed. The main
sweep now has a broad convex diagonal silhouette and real enclosed volume. Final
trial includes all eleven visible trace groups, but lower fringe reads detached,
side flares are tab-like, and the recessed cap has a blunt exposed edge. Root
connectivity and depth are unresolved. This is not a complete hair solution.

All twelve rendered hair components are new: eleven independently reconstructed
reference-clump volumes and a separately generated recessed scalp/rear shell.
No old hair vertex, normal, index, or scalp geometry is read or reused. The V9
GLB supplies body, rig, head joint, materials, and original node transforms only.
Original old hair bytes remain as unreferenced binary prefix data. Only the
hair_messy primitive list is replaced. The original skin 0, head joint 5,
materials, animation, scene data, and all nonhair nodes are assertion-checked.

The two frozen aligned affine projections convert original GLB XYZ directly
into reference coordinates (768 by 1152). No camera or image fit is performed.
Each manually traced clump polygon creates a signed-distance prism. Intersecting
the two prisms on a 160 by 144 by 160 voxel grid and a declared outer anatomical
ellipsoid gives a bounded volume. Masks receive 4 px dilation against the
original stated 12 px manual tracing uncertainty. Gaussian smoothing, marching
cubes at step 2, and mild alternating Laplacian smoothing soften voxel edges.

Three trials were rendered. The initial four dominant clump guides were only
partial visible boundaries, not a full hairstyle segmentation. Missing fringe
in trials 1 and 2 came from this incomplete guide coverage, not only depth
ambiguity. Root authorized one final completeness pass using extended-traces.json
from scratch/traces.json, preserving the initial four hulls exactly. Trial 3
adds center/right fringes, right temple, side flares, and lower flips. All eleven
groups have nonempty two-view intersections, no single-view fallback used.

Trials 1 and 2 were earlier partial studies. Trial 1 additionally excluded an inner skull ellipsoid
and kept crown shell coverage above y=.932. Trial 2 removed this interior clip,
expanded the outer bound from 1.04 to 1.16 squared ellipsoid radius, and extended
fresh crown shell coverage to y=.875. Trial 1 remains in /tmp/hair-lab-hull/
trial1.glb and trial1-aligned. Trial 2 remains trial2.glb and trial2-aligned/. Final trial 3 is candidate.glb
and aligned/.

Two nearby views cannot establish hidden concavity, roots, thickness, or unique
depth placement. Paired silhouette perimeters do not imply point matches.
Clump reprojection quality does not establish visible hairstyle quality because
head occlusion and clump overlap change what is visible. The report measures
each complete isolated clump volume projected independently, before occlusion.
The 4 px main-sweep mean boundary error is local, not a full-hairstyle metric.

Dependencies installed only under /tmp/hair-lab-hull/deps:
python3 -m pip install --target /tmp/hair-lab-hull/deps scikit-image

Reproduce from repository root, requiring /tmp/claude-skull/final.glb:

    python3 frontend/avatar/blender/hair-lab/hull/build.py
    /Applications/Blender.app/Contents/MacOS/Blender -b --python frontend/avatar/blender/claude-hair/render-fixed.py -- --model /tmp/hair-lab-hull/candidate.glb --output /tmp/hair-lab-hull/raw --three-yaw -25 --three-pitch 0 --views front,three
    python3 frontend/avatar/blender/claude-triangle/register-fixed.py --raw /tmp/hair-lab-hull/raw --output /tmp/hair-lab-hull/aligned --fixtures frontend/avatar/public/claude-compare/assets

Candidate SHA256: b04763858eb5a9882a2a96f486691d2fa76c23b1766dfe81f09f2a02325e3716
No paid generation or services. No publication or commit. Hat morphs not authored;
retain the viewer's V9 under-hat fallback if this experiment is integrated.
