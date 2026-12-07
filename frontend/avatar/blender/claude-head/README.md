# Head, ears and neck revision

Input: Codex revision 3, `c318e36660924d26b59b3d8b84679b9f`, SHA256
`399378813e4425b4cfeea96da57a35ee457fc732ff0e49864debb21087423951`.
Output SHA256: `68c3b4a3db2de68b35e35e6dd6482701c3f93d06d99b3ac5680862239c132835`.

Viewer: `/avatar/claude/codex/`. Comparison: `/avatar/claude/codex/compare/`.

The reference has slightly fuller upper cheeks but a narrower, rounded lower
jaw. A global head shrink would worsen the cheeks. The prior model also had
outward, vertically oval ears and a broad cylindrical neck.

`head.py` changes only the body_head position/normal accessors 51/52:

- Local lower-jaw taper and reduced lower rear depth soften the flat underside.
- Positive cheek expansion is restricted to the outer rim, keeping the skin
  under existing facial feature footprints unchanged. The first unrestricted
  trial clipped the lower eyes and was rejected. An extra lower-rim Y lift was
  also removed to avoid a shading ledge.
- Ear bowls move inward 10 mm, broaden 8%, shorten 3%, move up 1.5 mm and have
  their oval orientation straightened slightly.
- Face, morph, hair and bone arrays are not edited.

`neck.py` changes only body_neck position/normal accessors 56/57. Its upper
visible section narrows, with a gentle flare into the shirt collar. Neck height,
hidden root and upper cap remain fixed. There is no blind lateral shift to force
an inconsistent three-quarter target.

Build both candidates independently from the same input, then combine:

```sh
python3 head.py --input BASE.glb --output head.glb
python3 neck.py --input BASE.glb --output neck.glb
python3 ../claude-triangle/merge.py --base BASE.glb --candidate head.glb --candidate neck.glb --allow-node body_head --allow-node body_neck --output candidate.glb
python3 verify.py --before BASE.glb --after candidate.glb
```

`verify.py` checks that only accessors 51/52/56/57 change. All clothing (including
version 3 collar/neckline), skinning weights, rig, UVs, triangle indices, facial
morph data, animation keys and customizer metadata remain exact. Normals follow
the local deformation Jacobian, with positive determinants.

Render with `../claude-compare/render.py --three-yaw -25 --three-pitch 0`, then
`../claude-triangle/register-fixed.py`. Camera, normalization and registration
remain unchanged. `closeups.py` makes identical reference/before/after crops.
`render-expressions.py` samples Happy and Surprised to check feature contact;
Walk/Wave/Dance motion samples are also reviewed.

This is a targeted fit improvement, not a full reference match. The hairstyle,
facial surface shading and exact three-quarter head/neck relationship retain
visible differences. Measurements have boundary/occlusion uncertainty; expression
and motion samples do not prove every possible customization or frame.

Published revision: `e5ae50764008411d8935935ced89de03` (viewer version 4).
