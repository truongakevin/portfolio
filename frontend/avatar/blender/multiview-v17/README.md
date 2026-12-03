# Back and T-pose comparison views

These are inferred design-reference views derived by built-in image generation from Kevin's approved front and three-quarter arms-down images. The rear design is not independently observed or calibrated. T-pose is a modeling-pose derivative and does not replace the approved arms-down appearance.

`render-extra.py --input /path/to/model.glb --prefix before` is run through Blender, using sibling `surface-v4/exported-review.blend` and `hoodie-v5/prototype.py` fixtures. It renders an actual back view at yaw180/pitch0 in idle1 and an exact frontal static T-pose. The temporary T-pose preserves idle torso/legs and aligns upper-arm, forearm and hand axes horizontally using construction-rest twist. Evaluated bone axes are checked for horizontal alignment. The GLB file and its animations are never written. Back is768x1152 with ortho4.48415; T-pose is1152x768 with ortho6.726225 so the full figure and hands fit.

`contours.py --before-prefix before --after-prefix after` creates reference GrabCut masks from manually seeded silhouette regions, model alpha contours, uniform height alignment and overlays. Back crown/sole targets48/1075 with feet center395. Tpose targets24/734, feet center576. Only uniform scaling and translation are used. Width differences stay visible. Outer edge uncertainty is generally3-6px; hands and sole/shadow contact can be6-10px. `segmentation-back.jpg` and `segmentation-tpose.jpg` are visual extraction checks.

`data-extra.json` provides per-view `size`, `contours:{reference,before,after}`, `internal`, `alignment`, inferred labels and source paths. The rear lower-hood fold is an approximate manually traced shaded boundary with10px uncertainty; it must be checked after geometry changes. T-pose has no invented inner guides.

The generated T-pose has longer arm span than the current model at equal crown-to-sole height. This remains a visible discrepancy rather than being hidden by horizontal stretching. Model T-pose cloth deformation reflects the current rig and geometry, not a claim of reference likeness.

Frozen model versions preserve the global Compare Before/After semantics: Before is `torso-smoothing-v15/before.glb` (v14), SHA256 `5bb240a0eb81b619850fd763653e1204889428db47d507e5d46d68fa386d6fe7`; After is current published v15 `frontend/avatar/public/models/kevin.glb`, SHA256 `0c0ffcee33900c7d89d72b275a7507406d337ed1a28ec8b72a1c46872138f413`. Full hashes and evaluated T-pose bone axes are in `before-extra-provenance.json` and `after-extra-provenance.json`, and every view records `before_sha` and `model_sha`. These are additional audit views of the same versions, not a new avatar geometry release.

Before/after rear lower-hood shading was visually checked and the same lower fold remains visible. Its manual guide is approximate; outer contours come directly from alpha. Generated-reference segmentation checks were inspected across the complete silhouette. Landscape T-pose and portrait Back were inspected for complete hair, hands and soles.

This release adds Compare views only. The current published model remains v15. A separate upper-hood tip repair experiment did not pass visual review and was excluded.
