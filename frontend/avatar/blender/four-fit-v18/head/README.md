# Rigid head-forward placement

Frozen transform: `apply.py --input <source.glb> --output <output.glb>`. Apply once after the existing v15 shape. It accepts the parent's pants/wrist intermediate. Source verification SHA `0c0ffcee33900c7d89d72b275a7507406d337ed1a28ec8b72a1c46872138f413`. Standalone candidate SHA `d6f17634ed55a57a47195962e5ce66cab3baf7df15a83ecddf4a6201f20ab56e`.

The earlier `apply-test.py` and `test.glb` preserve the root's nonrigid vertical fade experiment. Its lower-jaw shear is avoided by translating the whole anatomical head surface forward0.25 GLTF z above posed y2.43. Low posterior hair belongs to the same rigid head (z<-.55, y>2.27). No head-width or vertical scaling. Exposed neck skin alone bridges below y2.43: materials1/4/7, center |x|<.25, z>-.35, smooth y2.34→2.43. Gray main material below y2.43 is anchored outside actual low posterior hair. The side hood fin at material4/y2.37 is outside the center-neck selection.

The head node rest translation and all four clips' head translation tracks receive the same parent-local translation. The head inverse bind matrix is adjusted consistently. This moves the nod/turn pivot along with the head, avoiding a displaced head rotating about its previous neck-centered pivot. Input idle-space desired positions are inverse-skinned into the new bind setup. Available position morph targets use the same change. Existing rotation/scale tracks, UVs, joint weights, connectivity and other joint transforms are preserved.

`verify.py` evaluates the actual GLTF skin matrices before/after. Maximum idle rigid-head displacement error is2.98e-8 model units, anchored idle clothing error1.11e-8. Across9 samples per clip, upper rigid-head shape follows its shifted pivot with maximum error3.34e-8. The existing lower-jaw mixed weights retain a small extra relative drift, at most0.00477 units in walk. Existing clothing vertices with partial head weights have at most0.00645 units of additional animated pivot coupling in wave; they are unchanged in idle. This small animation coupling is disclosed rather than claiming every cloth point is identical in all clips. `motion-verification.json` also passed the viewer's sampled deformation/transition checks for all four clips.

Fixed published cameras and uniform alignments are retained. Head-only IoU in the fixed top crop:

| View | Before | Candidate | Crop |
| --- | ---: | ---: | --- |
| Front |0.934956|0.934978|y0–454|
| Three-quarter |0.795471|0.891349|y0–454|
| Back |0.923611|0.923611|y0–454|
| T-pose |0.898604|0.898604|y0–304|

Back and front T-pose head alpha are exactly unchanged. Front has89 changed head-crop pixels near exposed neck/occlusion. This is distinct from a full-body likeness score. References are unchanged. Back and T-pose remain inferred views, not measured hidden design.

`before-after-{front,three,back,tpose}.jpg` show opacity/contour comparisons. The three-quarter sheet was visually inspected, with a rounded, coherent lower jaw and better facial feature alignment. `audit.json` and `verification.json` are the numerical provenance. Parent owns combined-field and final motion visual review.
