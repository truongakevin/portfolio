# Hood contour profile adjustment, v22

Source is accepted v18, SHA256 `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`. Approved references and frozen alignment come from `compare/live-v20`. This test edits the original hood cloth positions and normals, preserving topology and rig data. It does not use the rejected full-garment reconstruction.

## Recommendation

**D is a modest contour-fit candidate for root integration/review. It is not a completed hood repair.** It improves front and three-quarter mean outer-edge placement, slightly blunts the tips and leaves the original lower pleats. Back mean error remains unchanged, while back/T-pose IoU slightly declines. Root must rerender the combined garment changes.

**E is the stronger visual rounding test and is rejected as an all-view fit.** It clearly lowers the rim but worsens front/back contour placement and compresses some thin faces. The rendered dark lower folds remain. All unblended images and scalar regressions are retained rather than claiming the more obvious visual change is automatically better.

## Mechanism

Signed three-quarter row checks reveal opposite errors at different heights: the original hood is too wide at rows470–490, but too narrow around510–530. Uniform widening therefore fails. The final profile modestly widens lower hood sides, narrows the highest side tip by0.007 and lowers the upper side band. Smooth spatial support anchors lower shoulders, zipper and neckline. Main cloth material0 and fin material4 are included; coincident positions across material splits move consistently or are jointly protected when touching skin/high head/neck weights.

Original normals are transported through the inverse-transpose spatial Jacobian. Sparse morph position deltas use the corresponding rest-space Jacobian. No morph vertices intersect this edit. The script checks positive local Jacobians and affected face orientations before writing a candidate.

## Settings tested

- A: uniform outward0.018, rearward0.018. Front/back improve, three-quarter regresses.
- B: uniform outward0.028, rearward0.032. Rejected before export by the face-orientation assertion. No B model is recommended or rendered.
- C: uniform outward0.012, rearward0.025. Same tradeoff as A.
- D: lower-side outward0.028, upper-side inward0.007, upper drop0.018, no rearward shift.
- E: lower-side outward0.015, upper-side inward0.007, upper drop0.050, no rearward shift. This additional root-requested trial tests visibly stronger lowering rather than only tiny shifts.

D SHA256: `da41a8d555105d5504c225a299c824d17c5083a0b119bde5ca0887f78617fdd3`.

E SHA256: `9be08f688ed1beca0509a79e6776932285b0868537d1e637a1cb7347acb29615`.

## Actual four-view results

Every exported setting has actual front, three-quarter, back, T-pose and side renders with camera/hash provenance. `tip-before-after.jpg` presents v18/D/E unblended crops from all four requested views. Candidates are transformed by the identical frozen published alignment before cropping. No reference blend hides geometry. `contours-{view}.jpg` and metrics.json include the complete settings. No static old inner guide is copied onto new geometry.

The hood/upper-sleeve region uses exactly the existing per-view row band. T-pose row extrema are dominated by extended arms, so unchanged outer-edge error cannot establish matching inner hood geometry.

| View | v18 mean edge error | D mean edge error | E mean edge error | v18 IoU | D IoU | E IoU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Front |8.172px|7.500px|10.608px|0.93904|0.94325|0.92252|
| Three-quarter |12.878px|11.867px|11.096px|0.90677|0.91410|0.91893|
| Back |7.733px|7.733px|9.474px|0.94491|0.94366|0.93199|
| T-pose |28.612px|28.612px|28.612px|0.85000|0.84677|0.84098|

These small mean-score changes do not resolve lower pleats, inner hood shape, or all contour discrepancies. Front/three-quarter are authoritative; generated back/T-pose are secondary design references.

## Scope and safety verification

Both D/E move1161 welded positions, corresponding to2007 original packed vertices. D maximum displacement0.028, minimum spatial Jacobian0.7300, affected face-normal cosine0.6620 and face area ratio0.6235. E maximum0.05049, minimum Jacobian0.2446, face-normal cosine0.3827 and area ratio0.2034. Zero face flips in either candidate.

scope-checks.json confirms exact original node/skin/clip/material/image/texture definitions, primitive layout, UVs, weights, joints, vertex colors and face-index bytes remain unchanged. Geometry changes are limited to the bounded hood support in original cloth0/4; other parts retain their original positions. alpha-hole-check.json finds no new enclosed transparent hood-band holes at least4pixels in any view. This is an image-space hole check, not proof against every possible hidden self-intersection. Darkened lower folds are still a visible limitation. Root owns combined motion and deployment validation.

## Frozen integration CLI

Modest D:

```sh
python3 build.py --input BASE.glb --output OUT.glb --profile lower-tips --dx .028 --dz 0 --tip-drop .018
```

Stronger E, retained as a rejected test:

```sh
python3 build.py --input BASE.glb --output OUT.glb --profile lower-tips --dx .015 --dz 0 --tip-drop .05
```

The input accepts the same rig/topology with previously composed garment changes. Source coordinates and skin conventions must remain compatible. Each invocation recalculates pose-space support and safety checks against the actual input. D/E were rebuilt after final script edits and reproduce the exact hashes above. No deployment-tree edits occurred.

## Mechanical contact-preserving revision

Independent root review found four tiny head/hood alpha-coverage seams in the combined D+pants render. They had alpha80 to112, not fully transparent pixels. The earlier broad hole check (enclosed components at least4pixels after alignment) did not detect these small partial-coverage defects. That check must not be interpreted as proof of perfectly sealed subpixel coverage.

A single mechanical revision adds `--contact-guard .06`. Distance is measured to the original protected head/hair/neck/skin surface points. Hood displacement is exactly zero within0.06 units and smoothly returns to its original profile by0.12 units. This preserves the existing join while retaining the lower hood adjustment. No new appearance sweep or change to the profile parameters was introduced.

The guard was applied to root's exact pre-hood `review/pants.glb`, SHA256 `326f994eb5b085363d8a4e678705dd9d582258c754d9f3acb62c9c5921127960`. Output `contact-guard.glb`, SHA256 `b172aac43a1045f799fdd2ee2ca702329b485dc80f28147985b67947f991679c`, already includes root's pants change.

Raw front/back renders were compared to root's actual raw before/after images. All four reported alpha matrices match baseline exactly after the guard:

| View and raw box x,y,w,h | Baseline minimum alpha | Combined D | Guarded |
| --- | ---: | ---: | ---: |
| Front312,463,4,3 |255|80|255|
| Front466,460,4,3 |175|96|175|
| Back318,460,4,3 |191|96|191|
| Back473,463,3,3 |255|112|255|

There are zero pixels below128 in these guarded boxes. `contact-alpha-check.json` contains every exact alpha value, including the baseline's own partial edge coverage. `contact-guard-comparison.jpg` shows unblended raw source/D/guarded front and back. This proves the four reported coverage regressions are repaired; it is not a claim that every hidden intersection has been excluded.

Guarded maximum displacement remains0.028, minimum spatial Jacobian0.7300, face-normal cosine0.6335 and face area ratio0.6235, with zero face flips. It moves1099 welded points instead of1161. Source topology/material/skin/clip preservation is unchanged. Root will rerender all four combined views and recalculate final contour metrics.

Final guarded CLI:

```sh
python3 build.py --input BASE.glb --output OUT.glb --profile lower-tips --dx .028 --dz 0 --tip-drop .018 --contact-guard .06
```

The old unguarded command remains reproducible for audit, but the contact-preserving command is recommended for composition.
