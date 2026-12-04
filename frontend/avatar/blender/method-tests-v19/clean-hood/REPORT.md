# Clean procedural hood sweep test, v19

No candidate is recommended for deployment. Current published v18 is the baseline, SHA256 `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`.

## Method actually tested

A new U-shaped cloth centerline runs from the existing left zipper opening, over the left shoulder, around the back of the neck, and down to the right zipper opening. A closed elliptical sweep provides a thick rounded fold. A descending cloth skirt enters the original shoulder surface. Original faulty hood/fin faces are removed across both source cloth materials, while original tee, central zipper strip and protected head/neck faces remain.

This is fresh geometry, not smoothing or closure of the old interleaving cut loops. New UVs, vertex colors, rig weights and all source morph attributes are sampled barycentrically from nearby original cloth triangles. The replacement uses a neutral gray material instead of stretching the old projected texture over the new shape. Original nodes, skin, animation clips, textures and images remain byte-equivalent JSON, and the original binary data prefix is unchanged. Source index accessors are redirected to pruned face lists, with new geometry appended. See structural-checks.json.

## Three deliberate shapes

1. **Soft**, SHA `f223dffad8ec839f3ecd8655321ae83c687571b4bc399d4c113b526e43386ea9`: large 0.080 by0.092 fold. Rounded horns, but puffy collar silhouette, floating skirt hem, overly broad source face pruning.
2. **Compact**, SHA `ea3a4c6df644f0ac2b8a3c26c5638ce18d05ee415ac57004d938e107a631f263`: 0.064 by0.077 fold, lowered centerline, stronger all-vertex skin protection and skirt lower edge projected onto the actual remaining shoulder. Less puffy, but still a separate padded collar with a visible garment join.
3. **Drape**, SHA `28c78fada68edd18a8ef5cd748c48305ff7f0d38382046e3f40d1701f83cbb50`: broader, flatter 0.108 by0.061 fold, protected original skin and projected skirt join. This removes the pointed tips, but broadens the neckline too far and retains visible shoulder seam/cloth slivers.

The existing lower-jaw jagged line is also visible in the v18 baseline. It is not attributed to the hood test.

## Render and contour results

`method-contact.jpg` compares all three actual shape variants to v18 in front and three-quarter views. Drape also has back and T-pose renders, using the v18 orthographic fixture and the same natural-hand static T-pose recipe. `contours-before-after-{front,three,back,tpose}.jpg` uses the published v18 per-view uniform alignment unchanged, pink reference and blue model. No independent horizontal stretching. Back and T-pose references remain inferred generated designs.

Metrics apply to the same hood-and-upper-sleeve row band used by v18. They measure the outer silhouette, not the internal hood fold or seam quality:

| View | v18 mean outer-edge error | Drape mean outer-edge error | v18 IoU | Drape IoU |
| --- | ---: | ---: | ---: | ---: |
| Front | 8.172 px | 8.873 px | 0.93904 | 0.94017 |
| Three-quarter | 12.878 px | 14.304 px | 0.90677 | 0.89713 |
| Back | 7.733 px | 9.652 px | 0.94491 | 0.93640 |
| T-pose | 47.840 px | 47.840 px | 0.77046 | 0.77824 |

T-pose outer extrema are dominated by the extended arms, explaining unchanged row-edge error despite changed hood area. These numbers do not support a claim of overall reference improvement. The slight front IoU increase does not outweigh worse edge placement and visible seam failure. Motion validation was not used to imply acceptance of an already visually rejected construction.

## Reproduction

`build.py --input source.glb --output drape.glb --variant drape` accepts an input GLB for isolated experimentation. It needs numpy, scipy and trimesh. During this test trimesh was installed into `/tmp/hood-patch-deps`, invoked with `PYTHONPATH=/tmp/hood-patch-deps python3 build.py ...`. Source shared rig conventions must remain the same. `render-front-three.py` and `render-extra.py` use the existing Blender fixture; `measure.py` reads frozen published v18 alignment and references.

All test outputs stay in this directory. No repo source, reference assets or deployment were changed. The useful finding is that explicit clean geometry eliminates the fins, but the tested simple sweep does not reproduce the draped hood and cannot reconcile the underlying shoulder surface cleanly enough. Further progress requires a complete deliberate upper-jacket cloth panel and neckline construction, rather than treating the hood as a standalone padded band.
