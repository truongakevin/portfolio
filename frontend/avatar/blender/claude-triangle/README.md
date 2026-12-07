# Codex triangular garment revision

Working model viewer: `/avatar/claude/codex/`. Fixed-camera contour evidence:
`/avatar/claude/codex/compare/`.

Input is frozen Claude Pass 4, revision `be5f9ae190b3455bab151caebc46e96f`, SHA256
`5a23b7702d93d86cc366044e2bd792650ce055c4ffb906ec33146f76fb4a9141`.
The generated GLB is stored in the independent progress service, not as another
copy of the main Codex avatar.

The change addresses Kevin's observation that the torso and legs read as boxes
rather than the reference's triangular, flared clothing envelopes.

- Hoodie: upper chest narrowed about 18.6%, lower torso about 6.1%, plus subtle
  convex belly volume and rising side hems. Zipper and pocket geometry follows.
  The covered white tee body follows the narrower jacket to prevent poke-through.
- Cargo pants: less mid-shin side bulk, retained lower-shin flare, convex front
  surfaces and an arched gathered hem above each shoe. Crotch, inner seams,
  uppermost waist and footwear stay fixed.
- Reference interpretation: the torso between sleeves and each individual pant
  leg has an A-shaped envelope. This is not a global enlargement of all clothing.

Build from the same base for each independent garment script, then merge:

```sh
python3 torso.py --input BASE.glb --output torso.glb
python3 legs.py --input BASE.glb --output legs.glb
python3 merge.py --base BASE.glb --candidate torso.glb --candidate legs.glb --output candidate.glb
```

Python requires numpy/scipy/Pillow/OpenCV. The scripts patch existing accessor
arrays rather than re-exporting the character. `merge.py` verifies all metadata
and every binary span outside the approved garment positions/normals is unchanged.
Bones, skinning weights, bind matrices, UVs, morphs, triangle indices, materials,
customizer metadata and every animation key remain exact. Normals follow the
local deformation Jacobian. The source is still five embedded animation clips.

Render via `../claude-compare/render.py` with `--three-yaw -25 --three-pitch 0`.
`register-fixed.py` applies the previous baseline transforms without fitting the
candidate to the reference again. `render-motion.py` samples Walk/Wave/Dance for
visual inspection. `compare.py` builds actual outer contours and before/after
images. Inner guide annotations remain approximate, about 10 pixels, and are
checked on the changed render rather than assumed from the baseline.

This pass improves a specific garment silhouette. It does not establish complete
reference likeness. Three-quarter mid-leg widths still differ, and hood, hair,
pocket layout and fabric folds retain visible differences.

Published revision: `779e72de906e4d59a3f4ee8ec2a29ddd`.
Output SHA256: `eb1b0bdd0419788a66f268c89e1522628dd99ed259cba04bafac564157439ce4`.

`contour-review.py` generates clean contour-only images and outer-silhouette
difference fills for the current revision, with fixed alignment. Pink fill means
reference-only area, blue fill means model-only area, gray means overlap. Inner
lines remain approximate manual guides. The comparison page exposes Contours,
Image overlay and Difference modes without changing the model.
