# Four-view sleeve and wrist review

Base is published v15, SHA256 `0c0ffcee33900c7d89d72b275a7507406d337ed1a28ec8b72a1c46872138f413`.

Candidate `candidate.glb`, SHA256 `d5df9f820a2a89bc1346e3336b99986cb15aa3965edc304f066e57c2ed5ad466`, corrects the splayed hanging wrists by 18 degrees inward. This is a hand-animation correction, not a cloth geometry change. Existing outer sleeves already track the approved front boundary within roughly 1–4 pixels over rows550–700. Changing their width to fit the inferred T-pose would spoil that approved arms-down silhouette.

Rebuild: `python3 build.py --input INPUT.glb --output OUTPUT.glb --angle 18`. The input can include other workers' geometry changes; only output quaternion arrays for `hand.L` and `hand.R` rotation channels in all four clips are written. A fixed local quaternion correction derived from the idle parent orientation is composed onto each authored wrist key. This preserves authored motion while changing the neutral wrist direction. It preserves skeleton rest transforms, inverse binds, vertex positions, normals, weights, UVs, morphs and clip timing. `verify.py` proves every binary byte outside those hand-key output ranges is identical to base, and JSON is identical.

## Measurements and visual result

Exact render camera0/0 front, -30/6 three-quarter,180/0 rear. Static T-pose uses the existing multiview-v17 fixture. Uniform alignment is frozen from live-v17, with no per-view horizontal stretching. `compare.py` generates all four `before-after-{view}.jpg` sheets. Pink reference, blue model. The hand-region distance is one-way mean distance from model contour to reference boundary, using rows740–830 for portrait views. This is a partial silhouette metric, not complete hand-surface likeness.

| View | Before px | After px |
|---|---:|---:|
| Front |18.91|6.97|
| Three-quarter |6.94|10.61|
| Back |15.42|5.68|
| Static T-pose |9.96|9.96|

Front and back improve substantially. Three-quarter has a small tradeoff: the inferred/approved three-quarter hanging-hand separation differs from front. The net three-view sum drops41.27→23.27px, but this does not mean all views now match. Parent should visually review the tradeoff before integrating. No claim of exact four-view contour matching is made.

`verify-glb.py` and `verify-motion.mjs` passed. `motion-sheet.jpg` was viewed for wave frame25, walk18 and dance30. Hands hang straighter, wave remains readable, no new wrist gap observed in these sampled poses. No claim of exhaustive collision checking.

## T-pose discrepancy

The generated T-pose's hand-tip span is around690px; current model roughly550px after equal crown-to-sole scaling. The current upperarm and forearm lengths are0.553 and0.367 units. Extending them about25percent to fit that generated view would lower the hands below the approved front arms-down target. No such length change is included.

There is a secondary static-pose limitation: the multiview-v17 renderer aligns hand-bone Y axes horizontally, preserving construction-rest twist. The skinned hand centroid is offset about34–37degrees from localY (localX magnitude0.16–0.18, Y0.25), so fingers/palm foreshorten. A genuine fingers-horizontal T-pose wrist orientation could modestly increase visible span but cannot explain all the inferred reference discrepancy. Current candidate leaves that fixture and static T-pose result unchanged for an honest comparison.

Back and T-pose are generated interpretations, so conflicting inferred measurements should not override the approved front and three-quarter shape.

## Corrected static T-pose recipe

`render-extra.py --input INPUT.glb --prefix PREFIX` now provides a genuine distal-hands-horizontal static pose. It first overrides upper-arm, forearm and hand transforms to the old construction-twist horizontal-bone pose, so animated wrist corrections are not applied twice. It then samples evaluated hand geometry with hand-bone weights greater than0.8, takes the distal30percent of these vertices by wrist distance, and aligns their centroid direction to worldX. Wrist positions and arm lengths stay fixed. The final geometric axis is asserted horizontal to1e-5. This is a static render-only pose and never writes the source model.

`natural-tpose.png`, `natural-extra-provenance.json` and `natural-tpose-overlay.jpg` show the corrected draft on the wrist candidate. Actual measured full span is572px versus old556px and generated reference692px. It recovers16px of foreshortening, leaving120px of contradictory inferred span. This does not change the old-fixture T-pose measurements in `comparison.json`; root should render both Before and After with the corrected recipe for the published release rather than compare different static poses.
