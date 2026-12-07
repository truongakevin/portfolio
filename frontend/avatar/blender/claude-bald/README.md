# Bald diagnostic comparison

Source model: published version8, `be899568c79746258573a5e438aa15e0`, SHA256
`0c890cee1f0694f81e7bf7cdf846ece0562cb29ef1c75ec8e78e05364f464789`.

`render.py` hides every hair-slot mesh in the Blender scene, preserving all
geometry, rig, materials and original GLB bytes. It freezes the haired model's
normalization, so removing hair does not rescale the head or body. Camera yaw0,
-25,180,0 and pitch0 are retained for front, three-quarter, back and T-pose.

Register the rendered model using `../claude-triangle/register-fixed.py`, then
run `compare.py --root ../../public/claude-compare --model ALIGNED_DIRECTORY`.
The new bald reference edits are resized to the old reference canvas, then
registered using clothing/hand/shoe features below the head. Only uniform scale
and translation are fitted, with no head matching, rotation or nonuniform scaling.
Each transform and body-match residual is recorded in body-registration.json.

Pink reference silhouettes are extracted with GrabCut using the old body
silhouette as a loose envelope and skin-color seeds on the bald head. Blue
silhouettes use the actual model render alpha. This segmentation is approximate,
not anatomical truth. The generated bald scalps are inferred, not measured.
Front and three-quarter remain primary; back/T-pose are generated interpretations.

The independent diagnostic page is `/avatar/claude/codex/compare/bald/compare/`.
The main comparison and published haired avatar remain unchanged.
