# Revised T-pose reference, independent validation

Generated source: `reference-tpose-original.png`,1536x1024, derived by the parent from Kevin's approved front/three-quarter references. It is an inferred pose derivative, not a calibrated view or3D scan. `reference-tpose-old-original.png` and `reference-tpose-old-normalized.png` preserve the prior longer-arm derivative. No model was altered.

`prepare.py` segments the full new silhouette with a manually seeded GrabCut mask. `segmentation-proof.jpg` was visually inspected around the entire hair, hand tips, cuffs, underarms, cargo pants and white sole edges. Typical edge uncertainty~3px on the final canvas; hands/sole contact~6px. Normalization to1152x768 uses uniform scale and translation only: crown24, sole734, feet-center576. No width stretching, limb edits or pixel warps. `reference-tpose.png`, `reference-tpose-mask.png` and `data.json` provide the final image, mask and outer contour. Background outside the transformed image is filled with the original corner color.

`model-v18-tpose.png` copies the exact published v18 static T-pose render, SHA `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`. It was not scaled horizontally or posed again. The original render fixture uses horizontal arms and aligns actual distal hand geometry without changing arm lengths or source asset. `overlay-v18.jpg` uses pink new-reference contour and blue actual model contour.

## Pose span audit

| Source | Fingertip span / crown-to-sole height | Span at710px height |
| --- | ---: | ---: |
| Prior T-pose derivative |0.97465|692px|
| New derivative |0.83099|590px|
| Current model static T-pose |0.80563|572px|

The new derivative differs from the model by18px total (3.15% of model span), versus120px previously. This demonstrates greater pose consistency, not calibrated anatomical truth, and was not used to tune the image width. Model/ref silhouette IoU is recorded in `data.json` solely as an overlay audit.

## Identity check against the approved arms-down front

`landmarks.py` records manually picked head, hood, hem, ankle and hand landmarks before comparing them with the model. `identity-measurement-sheet.jpg` shows the approved front and new derivative normalized to the same body height.

| Measurement / body height | Approved front | New derivative |
| --- | ---: | ---: |
| Head height |40.41%|40.42%|
| Visible hood rim width |28.24%|28.23%|
| Hoodie hem vertical position from crown |69.52%|68.23%|
| Pants hem-to-ankle drape length |24.73%|25.31%|
| Hoodie hem width |26.58%|27.92%|
| Maximum pants width |37.59%|39.01%|
| Hair width |51.02%|53.10%|

Core identity and vertical proportions remain close. Hoodie hem is1.29 body-height percentage points higher; hem width+5%, pants width+3.8%, hair width+4.1%. These small generative changes mean approved front/three-quarter stay primary body-shape evidence.

The true shoulder joint is hidden by the hoodie. Visible hood rim width is an observable proxy and is stable; it must not be mislabeled bone shoulder width. Projected hand length is7.21% of body height in arms-down versus9.59% in the T-pose, approximately33% longer. Palm orientation and finger extension differ, so that projected measurement does not establish a33% anatomical hand-length change. Keep hand anatomy uncertain rather than blindly fitting to either image.

Verdict: use this as the preferred inferred T-pose derivative, replacing the previous overly broad arm-span reference for pose comparison. Retain the approved front/three-quarter for likeness and clothing proportions. All measurement coordinates and uncertainty notes are in `landmarks.json` and `data.json`. No repository/public/deployment edits were made by this worker.
