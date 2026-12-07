# Hair and cheek revision

`hair.py` starts from the frozen version 4 GLB and changes only `hair_messy`
POSITION 225 and NORMAL 226. It retains topology, material, facial morphs,
weights, rig, customization metadata and all animation arrays.

The accepted candidate should be reviewed with `render-fixed.py`, which uses
version 4 normalization and frozen cameras. Compare front and three-quarter
renders, not just the silhouette score. The base scalp and side canopy remain
unchanged after broad deformations exposed forehead gaps and were rejected.
The final conservative pass gently shortens flare tips and reduces their depth while retaining their height, narrows/lengthens
the temple locks, tapers the lower fringe above the eye bars, while preserving the crown and main top sweep exactly. Experiments that moved
the separate crown pieces exposed shelves and sharp roots, so they were rejected. Normals follow each local deformation's
inverse-transpose Jacobian. Every Jacobian remains positive.

This does not recreate the reference's complete hairstyle. The large top masses
remain smoother and more ribbon-like than the reference. The baseline crown and
three-quarter canopy separation still need an artist-led coherent topology pass.
Do not claim those details are corrected by this limited edit.

`cheek.py` changes only the head NORMAL accessor52. Original normals follow a real
curvature concentration in the lower jaw rings. Area-weighted normal smoothing
with a .11m radius broadens that lighting transition, preserving all positions,
head/ear contours, materials, expression contact geometry and facial morphs.

Build both candidates independently, then merge with
`../claude-triangle/merge.py --allow-node hair_messy --allow-node body_head`.
`verify.py` enforces the protected binary spans and metadata. `render-fixed.py`
freezes version4 source bounds and scale numerically. Use yaw -25, pitch0, then
`../claude-triangle/register-fixed.py`. No camera refit or image warping is used.
`closeups.py` shows the reference, version4 and version5 using identical crops.
`render-motion.py` samples Walk/Wave/Dance; `render-expressions.py` checks Happy
and Surprised. These are sampled checks, not exhaustive rig validation.

The comparison is at `/avatar/claude/codex/compare/`. Front and three-quarter are
primary references. Clothing inner guides remain unchanged, with about10px trace
uncertainty. Outer contour scores do not measure facial or hairstyle likeness.

Published final revision: `284606ac8d1f40fc85b6d6f9caf42d92` (version6).
SHA256: `0b3ad85798c8f4caadc10c7074a5702e7723bd035f6f728253b396d1569f11fc`.
Version5 was an intermediate with over-shortened flares, corrected after width review.
