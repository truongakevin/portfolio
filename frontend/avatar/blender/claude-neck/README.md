# Lower collar, crew neckline and shoulder hood

Input is Codex working revision 2, `779e72de906e4d59a3f4ee8ec2a29ddd`, SHA256
`eb1b0bdd0419788a66f268c89e1522628dd99ed259cba04bafac564157439ce4`.
Output SHA256: `399378813e4425b4cfeea96da57a35ee457fc732ff0e49864debb21087423951`.
Viewer: `/avatar/claude/codex/`. Comparison: `/avatar/claude/codex/compare/`.

Kevin requested a short visible neck, a lower shirt neckline and a hood folded
onto the shoulders instead of the previous upright, flared collar.

`hood.py` lowers the high side collar roll up to 28 mm, spreads its upper portion
slightly outward and reduces its forward projection. The back hood bag is
flattened modestly in height and depth, with its footprint kept controlled.
Upper zipper teeth follow the changed roll. Only hoodie components 10 and 11
and the top zipper geometry change.

`shirt.py` lowers the tee's front-center neckline up to 20 mm and sides 6 mm,
with a curved U profile. This exposes existing neck skin rather than changing
the head, neck geometry or bones. The previous narrowed underlayer remains.

Build both independently from the same input, then combine:

```sh
python3 hood.py --input BASE.glb --output hood.glb
python3 shirt.py --input BASE.glb --output shirt.glb
python3 ../claude-triangle/merge.py --base BASE.glb --candidate hood.glb --candidate shirt.glb --output candidate.glb
python3 verify.py --before BASE.glb --after candidate.glb
```

The allowed changed accessors are 281/282 (hood), 286/287 (upper zipper), and
321/322 (white tee). `merge.py` verifies metadata and all protected binary spans.
`verify.py` additionally verifies the prior torso and sleeve component positions
are exact, along with all pants, head, neck skin, hair, hands, shoes, rig,
skinning, morphs and animation data. Updated normals follow the deformation
Jacobian; local determinants remain positive.

Use `../claude-compare/render.py --three-yaw -25 --three-pitch 0`, then
`../claude-triangle/register-fixed.py` to apply the existing camera registration
unchanged. Source bounds and normalization are also unchanged. `closeups.py`
creates reference/before/after views from the same image crop, without warping.

Review covers front, three-quarter, back and T-pose plus sampled Walk/Wave/Dance
renders. These samples do not prove the absence of clipping throughout every
frame. Inner hood guides are newly traced, with approximately 10-pixel manual
uncertainty. Remaining fold and hood-bag details still differ from the reference.

Published revision: `c318e36660924d26b59b3d8b84679b9f` (viewer version 3).
