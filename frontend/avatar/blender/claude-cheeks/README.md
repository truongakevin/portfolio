# Local cheek width revision

Input is viewer version7, SHA256
`7f04a45026cc21ec574c9b69abdd54067d553bb4115b4dfe2714a647d1863686`.

`cheeks.py` increases only the main head's X coordinate through a smooth middle
and lower cheek profile, with maximum local gain5%. The gain fades to zero near
the chin and upper temples. The central face beneath the eyes and mouth stays
fixed. Ears, head height/depth, neck, hair and all clothing remain unchanged.
Normals follow the deformation Jacobian, preserving the softened cheek shading.

`verify.py` checks that only head POSITION51/NORMAL52 change. All Y/Z positions
and every ear position remain exact. Geometry outside the head, topology, colors,
rig, skinning weights, facial morphs and all animation keys are byte-exact.

Use `../claude-hair/render-fixed.py --three-yaw -25 --three-pitch0`, then
`../claude-triangle/register-fixed.py`. Both versions use the same camera,
normalization and registration. `closeups.py` shows identical reference/before/
after crops. Skin-row width estimates have about3px endpoint uncertainty;
rows crossing ears, hair or the mouth are not reliable cheek measurements.
This is a local width revision, not a complete head-shape or hairstyle match.

Published revision: `be899568c79746258573a5e438aa15e0` (version8).
SHA256: `0c890cee1f0694f81e7bf7cdf846ece0562cb29ef1c75ec8e78e05364f464789`.
