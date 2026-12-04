# v19 method tests and T-pose reference correction

Baseline and main deployed model remain v18, SHA `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`. This release publishes experiments and updates a generated reference. It does not replace the main GLB.

Five method families were tested on isolated model copies: clean procedural hood geometry (three shapes), joint regularized sleeve fitting (two amplitudes), normals/atlas appearance changes (three alternatives), volume-proxy deformation (four strengths), and coherent vertex-color tone correction (two strengths). Each family has a report/recipe in its own directory. Failed geometry is never integrated into the main model. The coherent-color preview is a small appearance-only improvement candidate, not a geometric repair.

The public `/avatar/experiments/` page shows actual reference/current/test images and outlines for all four views. One representative per family is presented, with contact sheets for the other trials. Raw render provenance and reports remain in the local `mini-kevin-avatar-studio/reconstruction/method-tests-v19` experiment. The maintained evaluator accepts frozen v18 reference/alignment data, raw per-method renders, source GLB and output directory. `results.json` records exact representative hashes.

The main lesson from the tested settings is that the hood and inner sleeve discrepancies are encoded in the reconstructed geometry. Texture-free clay and normals-only tests retain the fins and groove. Fresh hood sweeps eliminate horns but fail at shape and garment joins. Smooth inverse-fit/volume fields improve some projected edges but introduce jagged lines, collapse or tearing at stronger amplitudes. These outcomes do not prove every possible retopology or fitting method will fail. A deliberately modeled complete hoodie, including neckline, shoulders and sleeves, is the next substantial construction approach; repeated local tip patches are not justified by these tests.

## Revised T-pose

Built-in image generation derived a compact-arm T-pose from the approved front and three-quarter, without feeding the current model as its target. Exact prompt and source paths are in `reference-generation.json`. The arm-span prompt was a provisional compact-character estimate, not calibrated anatomy. Independent landmark validation retains the head/hood ratios closely, with about5% hem-width drift and pose-sensitive hand-projection differences. Generated views remain inferred. No independent horizontal image stretching is used.

At710px normalized character height, fingertip span is590px, versus692px in the old reference and572px for the actual v18 model. Historical refs remain under `live-v18`. The new target and validation are in `live-v20`. Changed T-pose fit scores reflect a changed reference, not a new model improvement. Front and three-quarter remain primary shape evidence.

## Reproduction limits

Recipes use numpy/scipy/Pillow/OpenCV and the existing local Blender fixture `surface-v4/exported-review.blend` plus `hoodie-v5/prototype.py` under the studio reconstruction directory. That large fixture is not copied into Git. Use the recipes in the isolated experiment directory, passing the baseline explicitly. Reports record accepted versus rejected settings. Structural checks do not establish visual likeness; parent inspected the actual rendered trials and excluded failed candidates.

Primary method references: https://pytorch3d.org/tutorials/fit_textured_mesh and https://docs.blender.org/manual/en/5.3/modeling/modifiers/modify/data_transfer.html . These informed the experiments; results are from this model's actual tests.
