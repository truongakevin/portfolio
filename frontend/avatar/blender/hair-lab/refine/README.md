# Refined Reshaped V9

The independent comparison ranks Reshaped V9 narrowly closest to the references,
with originalV9 nearsecond. This refinement preserves that existing39-component
hair construction and uses fixed front/three-quarter evidence. It is not a
replacement of the original V9 default.

Input mesh stage: `/tmp/hair-lab-reshape/mesh.glb`, SHA256
3384916de3138eb57d390df04c7ceb2438596a237ef67d4752884f8387df498b.
The input is reproducible with the sibling reshape/build.py from version9.

Main sweep component33 has a localized lower-belly expansion centered at loft
parameter.58. It moves the lower edge downward by up to20mm, with the upper
edge, root and endpoint anchored. Reference guide estimates put the desired
rounded belly10-15px below the old nearly straight edge near imageX250-300;
manual correspondence uncertainty is about10-15px. Modest depth convexity
supports the volume. This improves the internal clump boundary rather than
claiming a better whole-head silhouette.

The hidden frontal cap retracts behind existing fringe roots, and those roots
rise6mm without moving forward through the right crown. A local rear-side
support at Y.835/Z-.075 extends the cap inside the existing outer hair boundary.
It closes the old transparent gap at frozen three-quarter bbox(171,197,11,16).

Three bounded trials were tested. Trial1 moved the main endpoint forward and
lifted the temple ends; it made the leaf more pointed and the temple lock more
rectangular, so both changes were rejected. Trial2 localized the lower sweep
belly with all original temple geometry restored. Independent review accepted
that limited shape improvement. Trial3 retains trial2 and closes the precise
cap hole. No further trials were made.

build.py changes only hair_messy POSITION225/NORMAL226. The independent strict
claude-hair-v10/verify.py passes against version9. All body, head, alternate
styles, material colors, rig, weights, topology and animation arrays stay exact.
Then claude-hair-v10/fit-hat-morphs.py restores full hat surfaces/normals to
version9 within floatprecision. Mesh SHA67b057c2a393dff41ebbea3dbd3164e560b3a902b11bceeb7b8f16c3f8d07389.
Final candidate SHAaaf61245105847603996c66fd6170ae1dfc4fc40e02a15173102c66991a13474.

Render through claude-hair/render-fixed.py at frontyaw0/pitch0 and three-quarter
yaw-25/pitch0; register with claude-triangle/register-fixed.py. No image or camera
fit is performed. measure.py compares aligned alpha at threshold128 for head
rows0:500. Three-quarter interior-hole pixels improve44 to0, with0 changed
filled outer-head silhouette pixels. Front remains hole-free and differs by
only1 outer silhouette pixel. These measurements prove gap closure, not total
hairstyle likeness. The sweep still differs in surface detail and the old cap
band and temple hook remain imperfect.
