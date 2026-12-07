# Codex boundary cleanup and constrained fit

Starts from actual extracted original Codexv22 hair, sourceSHA
 e603efe0217ebbcd19ef4b893fdd568a59ecee4b53fd1c94ce669581d2160e4a.
Default build.py reproduces accepted trial1 at /tmp/hair-lab-codex-clean/candidate.glb.
No global remesh. Position-welding reduces duplicated cap vertices51180to8967,
and side-fringe1605to1084 while retaining broad sculpted leaf geometry.
Only16weldedvertices of a detached side-strip component are removed.

Six iterations of boundary-loop smoothing are capped at6mm, spread two rings
at low weights. This rounds the jagged central fringe edge without replacing
clump shape. Normal correction blends source normals55%with coherent mesh
normals45%. Maximum movement including fit is12.86mm.

Reference-guided fit restrains low side-flare width by at most3.5%, lifts rear
nape by up to10mm and crown by up to5mm. These are bounded visual corrections,
not a proven silhouette/likeness optimization. Hair/head/face are not rescaled
independently in comparison images. Render-fixed.py uses frozen front/three/back
cameras (three yaw-25,pitch0). aligned images use the exact existing matrices
from /tmp/claude-skull/haired-aligned/fixed-registration.json, without new fit.

A second test (--trial2) removed the old separate side-fringe correction mesh.
It produced major rectangular gaps above both ears and disconnected sideburn
patches, so it is rejected. Final candidate restores the entire main side-fringe
coverage. Source thin connected nape flaps, ear-root notch and far-side strips
remain. Trial1 is a limited cleanup comparison option, not a likeness winner.

Verified exact originalbinaryprefix, allnonhairmeshes/materials/rig/5animation
arrays/node transforms. New hair is rigidly weighted to headjoint5. New hair
payload is under1MB after welding, with no texture added.

Final candidateSHA23d264a55353ad82f310762bc8abe16fa6dca453bf967f7be3c3aad63cebd6f0.
Before/after evidence /tmp/hair-lab-codex-clean/before-after.jpg.
