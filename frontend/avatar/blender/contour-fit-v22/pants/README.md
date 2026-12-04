# v22 lower-pants contour fit on accepted v18

Accepted candidate C: `candidate.glb` (same bytes as `c.glb`), SHA256 `326f994eb5b085363d8a4e678705dd9d582258c754d9f3acb62c9c5921127960`. Source accepted v18 SHA `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`, preserved as `before.glb`.

Incremental transform: `python3 apply.py --input <compatible same-topology.glb> --output <combined.glb> --variant c`. Apply once. C is the default. No input-hash lock, so parent can combine disjoint hood changes. Field acts only in idle posed GLTF y0.193–0.559 (vertical),2486 main-material vertices. All vertices y>=0.56 or y<=0.19 and all vertices within0.025 of the original shoe-material surface are exactly anchored. Cargo/upper-leg geometry above the band is untouched. Head/neck/arm/hand weighted vertices and all nonmain materials, including shoe5/8/10, are byte-identical. No shoe motion is used to chase reference mismatch.

C uses a small signed outer-hem width profile (narrow slightly above ankle, wider at lower drape), narrows the inner negative-space gap without crossing the centerline, lowers the existing cloth bridge by at most0.02units, and adds at most0.06units of localized front depth. Smooth shoe-distance and vertical support prevent moving the shoe attachment. Maximum actual displacement0.05813units (about1.45% of four-unit character height). No silhouette scaling or image warps.

Normals use the local warp Jacobian inverse transpose in rest space; available position morphs use the same field. Only main POSITION/NORMAL accessors0/1 differ. Rig/node hierarchy, animations, UVs, topology, all weight arrays and morph arrays remain byte-identical. Source output head/hood/upper outfit is unchanged. Jacobian determinant range0.587–1.630 and singular values0.538–1.986, with no local inversion. These measure this idle-space geometry field, not physical fabric strain or animated self-collision.

## Tested alternatives

Exactly three rendered variants:

- A: broader positive hem-width profile plus inner-gap/bridge correction. Improvements in approved views, but unnecessary extra width near the inferred T-pose ankle.
- B: A plus0.12-unit depth push. Three-quarter ankle mean15.46px, but twice C's maximum displacement and stronger local Jacobian distortion (max singular2.954); same T-pose tradeoff as A.
- C: narrower signed width profile and half the depth push. Best balanced evidence: better front/back/T-pose, only0.40px less three-quarter improvement than B, less distortion. Chosen after contact-sheet review. Subpixel inferred-view differences are not treated as calibrated truth.

## Fixed-view measurements

Uses live-v20 approved front/three-quarter and inferred rear/corrected compact T-pose. Canonical cameras front0/0,three-30/6,back180/0. T-pose is the same static horizontal-arm/distal-hand geometry pose as the published audit. Per-view uniform alignment is frozen from the unmodified v18 and applied identically to before/after. No independent width scaling.

| View | Lower-leg edge MAE before→C | Ankle/hem edge MAE before→C | Inner gap-width MAE before→C |
| --- | ---: | ---: | ---: |
| Front |2.01→1.51px|4.90→3.02px|9.17→4.26px|
| Three-quarter |9.08→8.61px|18.13→15.86px|13.77→12.83px|
| Back, inferred |3.59→3.00px|4.91→2.84px|9.63→4.03px|
| T-pose, inferred |4.60→4.35px|3.57→2.78px|6.17→3.87px|

Exact row bands, all contour arrays, gap opening rows, conditional inner-edge errors, IoU and width bias are in `c-audit.json`. These are regional outline/gap measurements, not whole-body likeness scores. Near the bottom, gap measurements include shoe occlusion. The oblique model shoes overlap while the reference has a visible gap; preserving shoes limits what a pants-only field can fix. No claim of exact contour matching.

`contact-c.jpg` and all four `c-before-after-*.jpg` were inspected. Fabric drapes more closely over the ankles and the early inner gap is smaller. Differences are modest relative to segmentation uncertainty (roughly3–6px in the generated references), but consistent across views. `verification.json` and `scope-verification.json` verify exact protected geometry and structure. `motion-verification.json` passes all four actual clip samples and the existing sleeve morph activation/reset checks. Parent owns final combined-field visual/motion review and deployment. This worker did not edit repository/public/deployment files.

`motion-contact.jpg` compares actual walk19 and dance22 before/after renders. Both were visually inspected; no new obvious garment/shoe intersections were observed in those samples. This does not establish collision-free motion at every frame.
