# Four-view pants fit

Isolated geometry-only candidate from published v15 `0c0ffcee33900c7d89d72b275a7507406d337ed1a28ec8b72a1c46872138f413`.
Candidate: `22ce021bf6dd1f0662d2819c9bd5883113a71fa7a5f2dc8649da683d87a5899c`.

`apply.py --input source.glb --output candidate.glb` accepts the parent's combined hood/sleeve intermediate. It does not require a particular input hash. The fixed `width-profile.json` was derived from published v15 and remains an incremental field, not a fresh target fit for arbitrary models. Apply once. Only main body material positions and normals below posed vertical1.121 change. Head, neck, upper-arm, forearm and hand-weighted vertices are explicitly protected. Shoe materials, upper body, UVs, joint weights, mesh connectivity, nodes, skins and clip arrays are untouched. The analytic warp is applied in idle posed space and inverse-skinned to rest positions. Normals use inverse-transpose local Jacobians. Available shape-position targets are handled through the same field.

The approved front contributes80% and inferred rear20% to a smoothed half-width residual profile. The profile is bounded to[-0.035,+0.045] model units and fades at the upper leg/ankle. Additional lower-front pant depth is bounded to0.18 units to address the approved oblique silhouette. Local Jacobian minimum0.965, no inversion. No global widening, stretching, camera or alignment changes.

Render: `/Applications/Blender.app/Contents/MacOS/Blender --background --python render.py -- --input candidate.glb --prefix candidate`. `audit.py` compares these with the exact before PNGs, using live-v17 reference contours and frozen per-view uniform alignment. Front0/0, three-quarter-30/6, rear180/0; T-pose uses the already verified static horizontal bone pose. Back and T-pose references are inferred designs with lower confidence than front/three-quarter. All supplied references stay fixed.

Mean absolute left/right row-edge error in pixels:

| View | Before | Candidate | Band |
| --- | ---: | ---: | --- |
| Front |3.05|1.76|y850–1014|
| Three-quarter |12.59|9.12|y850–1009|
| Back, inferred |5.26|3.57|y850–1014|
| T-pose, inferred |5.80|4.93|y550–694|

These are lower-leg/hem metrics, not whole-body likeness scores. Front and rear y795–820 outer contours are dominated by hands, so they are excluded. Remaining oblique hem error peaks42px in a narrow vertical transition near shoe contact, versus53px before. The model's oblique lower-front fabric was too shallow, whereas frontal widths were already close. This is why depth was adjusted separately from width. T-pose remains wider in the generated reference, but the candidate still improves its lower-leg score. Generative reference inconsistencies cannot establish a single exact3D target. Camera calibration was retained rather than altered to conceal width errors.

`pants-four-view-review.jpg` and `before-after-*.jpg` were visually inspected. Candidate has fuller front-facing lower-leg drape in the oblique view. No new silhouette regressions in measured views; original hair, hood and sleeve errors remain outside this change. No claim of exact likeness or animation-quality improvement. Parent should run full motion and combined-field checks after integration.

`verify.py` proves exact equality of rig/skin/clip structures and all UV, topology, joint-weight and animation arrays, and all nonmain material geometry. `verification.json` and `changes.json` hold the records. `audit.json` holds all contour arrays, frozen alignment, row bands and detailed numbers. `prototype-candidate.glb` and `prototype-audit.json` retain the rejected first fit, which mildly worsened front/back/T-pose and was replaced.
