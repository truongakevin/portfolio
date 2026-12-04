# Joint sleeve inverse-fit, v19 method test, REJECTED

No candidate in this directory is approved for production. Keep v18.

Source `before.glb` is v18 SHA256 `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`.

Frozen mild candidate `candidate.glb`: SHA256 `ea0fd1fbfe6c6306b1af549bf69d0a22f578b4010c3fc549de24c45c1245bb48`.

Strong rejected draft `rejected-strong.glb`: SHA256 `b1a9ce25b3cf50ee28c12913bf6c5790bcc9ebb3a4164d6d761cbfa7edc2bd9e`. See `rejected-strong-surface.jpg` for obvious jagged lines near the sleeve/torso folds. The mild draft reduces their visibility but does not solve the reference mismatch.

## Method

The primary methodological reference is [PyTorch3D's fit a mesh via rendering tutorial](https://pytorch3d.org/tutorials/fit_textured_mesh), which combines multiple-view silhouette evidence with shape regularization. This test uses SciPy rather than installing PyTorch3D and does not claim differentiable rasterization.

`fit.py` fits a symmetric cubic tensor B-spline displacement lattice (4 by5 by4, three displacement coordinates) to approved front and three-quarter outer silhouette row residuals and existing approximate inner-sleeve guides. Inferred rear silhouettes have a lower0.35 weight versus front2.0 and three1.5. The T-pose is a crosscheck only, not an arm-length target. Bending and coordinate ridge penalties discourage high-frequency fields; coefficient bounds are0.12 units, with a final gain0.25 for the mild draft. The support fades between posed heights1.37 and2.12 and absolute x0.27 to0.98. A proximity fade protects the separate kangaroo pocket layers.

The first inverse-skinned field produced five rest-triangle inversions despite a positive posed-space Jacobian. This draft was rejected before rendering. The final method regularizes inverse-skinned displacement on the source rest-mesh graph with an anchored Laplacian solve. Unchanged support vertices are hard anchors. Source normals are transported by area-weighted geometric normal change. Shape-key deltas follow locally estimated affine displacement gradients. Only main cloth material0 vertices/normals and corresponding morph deltas change. Rig, all animation keys, natural wrists, head, hood above2.12, pants, shoes and separate pocket objects are unchanged.

Reproduce the final mild draft:

```
python3 fit.py --input INPUT.glb --gain .25
python3 apply.py --input INPUT.glb --output OUTPUT.glb
```

Keep `common.py` beside both scripts and the produced `field.npz` beside `apply.py`. Do not apply incrementally twice. The coefficient fit uses the frozen live-v18 references and source controls saved in `fit.json`.

## Results and rejection

The mild draft moves2097 main-cloth vertices by at most0.02184 units. Minimum estimated local rest Jacobian determinant0.8364; minimum affected triangle normal cosine0.9238. These numerical checks show no new local inversion in the tested basis; they do not rule out interlayer self-intersection or establish visual likeness.

| Projected outer band | Before px | Mild after px |
|---|---:|---:|
| Front lower sleeve and torso |1.576|1.638|
| Three-quarter lower sleeve and torso |14.117|13.134|
| Back lower sleeve and torso |2.003|2.045|
| T-pose lower sleeve and torso |11.590|11.630|

Approximate tracked inner-guide errors: front1.105 to1.114px; three-quarter3.717 to3.793px. These guide samples are approximate projected surface correspondences, not an independent automatic crease detector. Their source uncertainty is about10px. Tiny changes are not meaningful wins.

The field reduces the three-quarter sleeve's projected depth slightly but does not make the inner sleeve rounder or less pleated. It introduces new jagged lines in the front torso/inner sleeve region. `surface-three.jpg` shows the mild unblended textured before/after; `clay-three.jpg` shows uniform-material before/after with the same line artifacts still faintly visible. Stable normal transport did not remove them. We reject both amplitudes rather than trade a small one-view silhouette gain for worse garment surfaces.

No animation visual pass or deployment acceptance is claimed for a visibly rejected draft. All animation arrays are retained but that alone does not validate modified cloth deformation.

## Frozen render assets

- Raw `before-{front,three,back,tpose}.png` are exact v18 model renders.
- Raw `after-{front,three,back,tpose}.png` are final mild candidate renders, matching both render-provenance hashes.
- Front0/0, three-quarter-30/6, rear180/0, orthographic4.48415 at768 by1152. T-pose uses the same corrected distal-hands-horizontal recipe as v18, orthographic6.726225 at1152 by768.
- `compare/` contains unblended normalized reference/model images, all four contour overlays, before/after sheets and numeric metrics. The per-view uniform alignment is frozen from v18. No horizontal scaling or per-candidate camera adjustment.
- `surface-{front,side}.jpg` were made during the earlier strong draft and must not be labeled as the final mild draft. Use `surface-three.jpg`, `clay-three.jpg` or the frozen raw after images for the final mild display.

The test demonstrates a limitation of warping the existing reconstructed garment: correspondence loss can improve while layered folds and seams degrade. A new garment surface with explicit sleeve/torso topology and controlled folded boundaries is a better next experiment than increasing spline resolution or amplitude on this mesh.
