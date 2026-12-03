# Surface v4, isolated candidate

Input is frozen proportions-v3 bf6def4149a6da7d041f8be05dac941581edc9bb68e56fa1937b12618d8d89d2. Candidate is e47ad8b9aa06a2006b25a8d695d3bb06f1ecfc6441c21f44ea42e138952244ee. No geometry, skeleton, animation or morph coordinates change.

patch.py unifies localized face atlas skin and identified jaw/ear/neck skin albedo to the existing central-cheek color. The eye and O mouth pixels remain protected. This alone produces a modest improvement; albedo-only holds that checkpoint.

smooth_normals.py then averages only locally identified face normals, with distance weighting and feathered bounds. It includes the face beneath the eye and mouth texture marks so normal discontinuities do not create false shadows at those boundaries. It does not alter hair, clothing, silhouette vertices, UV coordinates, joints, weights or morph targets. The lower cheek and chin gradients become smoother under exactly the baseline lights. The original face geometry still limits its profile shape.

Both scripts accept --input, --output, --expected-sha. Their defaults pin the approved input hashes, and both check atlas dimensions. To compose with another independently reviewed patch, pass the explicitly verified input hash. Run patch.py first, then smooth_normals.py using the intermediate output hash. Python dependencies: numpy, Pillow, scipy. These direct GLB patches avoid Blender animation re-export.

verify.py checks identical scene/mesh/skin/animation definitions and every non-COLOR_0/non-NORMAL accessor payload, including sparse morph data. verify-export.py renders the actual imported GLB from front, three-quarter and side using the proportions baseline scene and lighting. comparison-*.jpg pair frozen baseline and current result. Parent reviewed the actual viewer at a phone-sized viewport, including the wave transition. The face cleanup was retained; experimental hair normal changes were rejected and are not included.

## Exact two-stage reproduction

Run from this directory:

```sh
python3 patch.py --input ../proportions-v3/candidate.glb --output /tmp/kevin-surface-albedo.glb --expected-sha bf6def4149a6da7d041f8be05dac941581edc9bb68e56fa1937b12618d8d89d2
python3 smooth_normals.py --input /tmp/kevin-surface-albedo.glb --output /tmp/kevin-surface-rebuilt.glb --expected-sha 06128172c98af2765808a5ead23153d2dd34d699f1e7a0ba063aeb7cf6fbd1f2
shasum -a 256 /tmp/kevin-surface-rebuilt.glb
python3 verify.py
```

This reproduction was run successfully and returned the exact candidate hash e47ad8b9aa06a2006b25a8d695d3bb06f1ecfc6441c21f44ea42e138952244ee. verify.py reads local candidate.glb versus ../proportions-v3/candidate.glb and writes verification.json. The first script requires numpy and Pillow; the normal stage additionally requires scipy. The verification renderer requires Blender and the baseline proportions-v3/candidate.blend for identical cameras and lights.
