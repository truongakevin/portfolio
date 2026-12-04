# v22 sleeve profile tests, all rejected

Source v18 SHA256 `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`. No repository or deployment files were edited.

Verdict: keep the existing sleeves. The corrected-support test genuinely lowers the T-pose upper puff toward pink, but worsens approved arms-down front and inferred back silhouettes. It is not a four-view improvement. The inner torso/sleeve guide residual is within its approximate10px uncertainty and was not treated as a precise optimization target.

## Actual settings tested

The method compresses the rest-space vertical cross section toward the original upper-arm/forearm centerline, preserving arm length and rig. A continuous anatomical spatial support and semantic neutral-gray cloth mask isolate middle sleeve volume. Coincident-position groups share the minimum eligible strength, preserving shared seams. All changed idle-pose vertices are below1.861, keeping the hood worker's region above2.12 untouched. Only source main-cloth material0 changes; the separate hood-fin material4 stays fixed.

- `mild.glb`:10% profile compression, original upper support fade2.32..2.45.684 vertices move, maximum0.02353 units; minimum rest Jacobian0.899, affected face-normal cosine0.945.
- `strong.glb`:18% same support.684 vertices, maximum0.04235; minimum Jacobian0.819, face cosine0.843.
- `corrected.glb`:18% with upper support extended to2.75..2.90, explicitly authorized after discovering the first support missed the actual uppermost T-pose puff near2.5.768 vertices, maximum0.06531; minimum Jacobian0.819, face cosine0.650. This variant reaches the intended upper outline.

An initial posed/weight-dependent support failed the triangle-normal guard before export (minimum cosine-0.833 at10%,-0.994 at18%) and was replaced with a continuous rest-space profile. No unsafe draft was rendered or offered as a candidate.

Final hashes:

- Mild `938b31b451208cb6bde807a1f61777ed7d50f4a683537e32ae8b9a5c02ae1ed2`
- Strong `17d5c9b00eb499e0342a89f11dde6a2df7d2bca2c57939b81239f94f254491a0`
- Corrected `af5439e1d1bb897426ec7a1d4147d27d6d9ded1ac0a5ce3560f0279205cec69d`

## Exact four-view results

All variants have actual front, three-quarter, back and natural-hands-horizontal T-pose raw renders. The camera fixture and source v18 transforms match the published comparison. `audit.py` now applies `live-v20/data.json`'s exact published `alignment_rule` parameters. It does not re-estimate scale or translation from the new baseline crown/sole. This correctly reproduces the published three-quarter baseline15.439px. Earlier recomputed-alignment scores15.890 were a calibration mismatch and are superseded by the frozen files.

Whole mean left/right outer-edge residual, pixels, lower is better:

| View | Baseline | Mild | Strong | Corrected upper support |
|---|---:|---:|---:|---:|
| Front |7.350|7.350|7.350|8.355|
| Three-quarter |15.439|15.436|15.435|15.519|
| Back |8.740|8.740|8.740|9.551|
| T-pose |11.004|11.040|11.145|10.280|

A localized T-pose arm metric checks top/bottom silhouette rows within y270..434 for232 columns (x330..445 and707..822), avoiding the central torso and most head overlap. Upper-edge error is14.091px baseline, unchanged for mild/strong, and10.030px corrected. The lower-edge error worsens7.134 to7.845px in the corrected test. These outer-edge differences are actual projected silhouettes, not approximate inner-guide picks. `localized-metrics.json` records the exact result and column selection.

The first support failed to reach the upper lobe, so its lack of upper-outline change does not show the idea had no effect. Correcting that support confirms the predicted tradeoff: reducing this static cross section lowers the T-pose upper puff but also changes the arms-down projected volume. No claim that all possible sleeve fitting is impossible follows. This bounded profile alone cannot deliver the requested four-view gain.

## Frozen evidence and invariants

- `mild-compare/`, `strong-compare/`, `corrected-compare/`: unblended normalized references/models, all four before/after overlays and metrics.
- Raw `{mild,strong,corrected}-{front,three,back,tpose}.png` and their render/extra provenance.
- `verification.json`: only cloth position, normal and sleeve morph-value bytes change. Topology, UVs, colors, skinning, nodes, inverse binds, materials, images and all four clip keys remain identical. Every raw render hash matches its GLB.

Normals follow the inverse-transpose rest deformation. Existing WaveSleeveRelax displacement follows the corresponding Jacobian. No animation visual acceptance is claimed for the rejected shape variants. Positive Jacobians and face tests were used as guards, not as evidence of reference likeness.

## Reproduction

Keep `common.py` beside the scripts. All builds assert the source v18 hash.

```
python3 apply-original-support.py --input before.glb --output mild.glb --factor .10
python3 apply-original-support.py --input before.glb --output strong.glb --factor .18
python3 apply-corrected-support.py --input before.glb --output corrected.glb --factor .18
python3 verify.py
python3 column-metrics.py
```

`apply.py` is the original-support recipe too. Source `before.glb` and raw `before-{view}.png` are frozen v18. Rendering reused sibling `four-fit-v18/render-front-three.py` (pitch6) and `render-extra.py`, with absolute output prefixes. No independent width stretching or candidate-specific camera adjustment occurred.
