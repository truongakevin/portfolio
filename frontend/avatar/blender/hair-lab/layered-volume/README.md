# Rounded layered chunks

Kevin selected the Layered locks approach but found its broad leaves too thin.
This revision preserves the eight explicit front outlines and their authored
layer order. It replaces the slab construction with closed convex sculpted
chunks. It does not replace the style with tube sweeps or a global remesh.

Each chunk uses a shared equatorial ring, sinusoidal radial sections, a convex
front and back and single capped poles. The front outline remains the same in
the frozen affine front projection. This is construction preservation, not a
reference-likeness score. Main sweep center thickness is75.4mm in model units;
right crown60.4mm; smaller locks about55mm. Thickness tapers toward the endpoints.
All eight chunks have zero boundary edges, zero nonmanifold edges and zero
inconsistent-winding edges. Normals are recomputed on shared topology.

The first trial had center-pole fan winding opposite to its radial rings. It
created obvious black center marks despite having closed edge counts. It was
rejected. Trial2 corrects winding, adds oriented-edge verification and removes
those visible marks. This is why manifold counts alone are insufficient.

Retained v22 rear/side triangle duplicates are welded for a compact payload.
The sibling layered-seams/cleanup.py removes detached source-clipping debris
from those retained surfaces while preserving both main side correction bands.
Removing the entire correction primitive had previously caused scalp gaps and
is not done here. Main face patch and detached inner-temple debris disappear.
Some connected ear/nape edges and a crown/support overlap seam remain inherited.

Build with build.py from the repository root. The target base is
/tmp/claude-skull/final.glb; retained source is
/tmp/hair-lab-codex-v22/candidate.glb. Output is
/tmp/hair-lab-layered-volume/candidate.glb. verify.py checks the original binary
prefix, all nonhair meshes, every node transform, rig and five clips exact.
Hair uses head joint5, with no authored hat morphs. Integration should retain
V9 fitted hair beneath hats.

Render using claude-hair/render-fixed.py at yaw-25/pitch0 for front/three/back,
then register.py applies the baseline matrices unchanged. Additional raw +25
and side+90 renders inspect volume and face clearance from the opposite side.
Candidate294eb6ed0902415cf3ceddd7686ff4f2b21bb4904ab534b371a859f03a163bfa
has matching render2, opposite and side provenance. This revision is a scoped
volume and face-debris improvement, not a complete reference match.
