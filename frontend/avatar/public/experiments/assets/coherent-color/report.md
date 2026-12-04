# Coherent garment color multiplier test

Verdict: useful isolated appearance preview. The9% linear vertex-color version is subtly closer to the reference gray and avoids the atlas-only test's triangular tone breaks. It does not correct the hood, sleeves or garment construction. Main v18 remains the accepted published model unless Kevin chooses this preview separately.

Source v18 SHA256: `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`.

Frozen9% linear `candidate.glb` SHA256: `a788a491f8c434dfc0d8c0a21ab51c94df1326814beb9a086444ede4e57e8899`.

Frozen4% linear `mild.glb` SHA256: `bcbe895d9b2168683da07c1cfa744580379a28eefb2b04397a0e71117583178f`.

## Why this version stays coherent

The source appearance is base texture multiplied by COLOR_0 and material factor. The atlas-only previous test darkened projected front surfaces but missed vertex-colored uniform-swatch side/back surfaces. This version changes COLOR_0 only, which multiplies both representations exactly once. Neither embedded texture nor material baseColorFactor changes.

Semantic gray is classified using effective linear albedo (bilinear-sampled sRGB texture converted to linear, multiplied by source linear COLOR_0), posed anatomical height and protected head/neck weights. Soft gray-luminance and neutral-chroma transitions protect skin, hair, white tee, bright zipper and black pants/shoes. An anchored graph diffusion regularizes uncertain mask transitions while full gray vertices stay at exactly1 and protected vertices stay at0. Gray cloth then receives one RGB multiplier,0.96 or0.91. This changes6337 main-material vertices and368 material4 vertices;5614 and306 receive the full multiplier. The exact effective gray and mask counts are recorded in the adjacent JSON provenance.

Separate kangaroo-pocket and pocket-opening meshes use materials6/9 and had no COLOR_0. Matching uniform COLOR_0 attributes are appended to their vertices so the pocket surface remains coherent with the hoodie. This was authorized by the root agent after identifying the otherwise lighter-pocket mismatch. Their materials remain unchanged.

These are9% and4% reductions in linear shader color, not claims of exactly9% or4% lower display-sRGB brightness. Lighting and tone mapping affect the visible difference. The hue is retained, with no extra warmth or saturation operation.

## Reproduction

Keep `common.py` beside `apply.py`:

```
python3 apply.py --input V18.glb --output candidate.glb --factor .91
python3 apply.py --input V18.glb --output mild.glb --factor .96
python3 verify.py
```

The input hash is asserted to the frozen v18 source, preventing repeated darkening or accidental application to unrelated models.

## Render and review assets

- `candidate-{front,three,back,tpose}.png`: final9% raw images, full alpha, exact v18 cameras and natural distal-hands-horizontal T-pose. No camera changes or image recoloring.
- `mild-{front,three}.png`:4% version.
- `two-view-contact.jpg`: approved front/three-quarter references, v18,4%,9%, unblended. Every model column uses the same frozen uniform alignment. This was visually inspected and shows a subtle cleaner gray without the atlas-only triangular patch boundaries.
- `root-contact.jpg`: root's enlarged three-quarter comparison.
- `candidate*-provenance.json` bind all four raw images to the frozen candidate hash.

Front, three-quarter and rear were inspected for coherent projected/uniform side transitions and pocket tone. The underlying sharp hood and deep sleeve channel remain visibly wrong. Color is only an appearance improvement, not a geometry acceptance.

## Invariants

`verify.py` and `verification.json` prove all original binary bytes outside the two existing COLOR_0 accessor ranges are identical. Only uniform pocket color data is appended. All original position/normal/UV/weight/index/morph/animation/image buffers are untouched. Source materials, images, textures, nodes, skins, clips and original accessor definitions remain identical. Existing mesh definitions remain identical except the four appended pocket COLOR_0 attributes.

Every alpha pixel is identical to v18 for the9% front, three-quarter, back and T-pose renders, and for both4% views. Therefore all model contours and silhouette measurements are unchanged. No animation revalidation is claimed or needed to infer a shape improvement, since there is no shape change.
