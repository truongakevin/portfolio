# Reference palette revision

Input is viewer version 6, SHA256
`0b3ad85798c8f4caadc10c7074a5702e7723bd035f6f728253b396d1569f11fc`.

`palette.py` changes only the listed material PBR factors. Palette chips are
sRGB and converted to linear-light `baseColorFactor` values for glTF. The full
GLB binary chunk, all geometry and normals, facial morphs, rig, animation keys,
scene and customization metadata are preserved exactly. The output JSON records
old/new factors and hashes.

The palette makes the skin peach rather than yellow cream, the hoodie a cooler
neutral gray, pants a less brown near-black and whites less yellow. Hair has a
lighter charcoal diffuse albedo and higher roughness. The site viewer and frozen
comparison use different lighting and tone mapping, so this is explicitly a
presentation compromise: hair is more legible in the live viewer but appears
brighter than the reference in some Cycles comparison patches.

Build:

```sh
python3 palette.py --input BASE.glb --output candidate.glb
```

Render with `../claude-hair/render-fixed.py --three-yaw -25 --three-pitch 0`,
then register with `../claude-triangle/register-fixed.py`. Both before/after
images retain the same camera, normalization and lights. Do not refit the model
or recolor the reference to improve apparent matching.

Local shaded-pixel rectangles are diagnostic, not physical material albedo
measurements. Geometry, shadows and highlights differ from the generated
references. Front skin midtones became much closer, but some highlights and
three-quarter clothing folds remain different. A perfect color match in one
rectangle would not establish complete likeness across views or renderers.

Published revision: `2f1c049076b346e792f67be0d63ce872` (version7).
SHA256: `7f04a45026cc21ec574c9b69abdd54067d553bb4115b4dfe2714a647d1863686`.
