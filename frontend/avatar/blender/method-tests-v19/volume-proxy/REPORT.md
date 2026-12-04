# Volumetric proxy deformation test, v19

All candidates are rejected. Keep published v18, source SHA256 `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`.

## Distinct method actually tested

Source hood cloth triangles from both material0 and material4 are densely rasterized into a 3D occupancy grid. Dilation supplies finite thickness; morphological closing/opening and a Gaussian density filter produce a rounded proxy envelope. A nearest-envelope displacement field is spatially smoothed on the grid and sampled at original vertices. Its bounded hood support protects skin, neck, central zipper and shoulder anchors. Coincident positions across material splits receive the same transform or are jointly protected. Original topology, UVs, vertex colors, joint weights and clips are retained. Normals use the inverse-transpose field Jacobian; intersecting sparse morph deltas would use the corresponding rest-space transform. No morph vertices intersected this support.

This targets an actual processed 3D volume, not a neighbor Laplacian, hand-picked Gaussian tip position, or new collar geometry. `proxy-slice-{voxel}.png` shows original occupancy beside processed volume at an upper-hood horizontal slice.

## Amplitudes actually reached

| Candidate | Voxel | Field multiplier | Shift bound | Actual maximum shift | Inverted faces | Minimum local Jacobian |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fine | 0.012 | 1 | 0.035 | 0.018407 | 0 | 0.4805 |
| Coarse | 0.020 | 1 | 0.035 | 0.021201 | 0 | 0.4832 |
| Strong | 0.040 | 1 | 0.070 | 0.029142 | 1 | 0.5013 |
| Amplified unsafe preview | 0.040 | 3 | 0.070 | 0.069999 | 40 | -0.7922 |

The amplified case deliberately disables Jacobian damping to test a meaningful 0.05 to0.07 movement instead of inferring method failure from tiny changes. It is explicitly unsafe experimental output. The strong case also shows why a positive field Jacobian does not prove individual source triangles remain correctly oriented near protected garment boundaries.

## Actual rendered result

`method-contact.jpg` presents front and three-quarter crops at the same aspect ratio for v18, fine, coarse, strong and amplified. Full front, three-quarter and side renders exist for every candidate, each with hash/camera provenance. Fine and coarse preserve the old fins almost unchanged. Strong moves more material but does not remove the pointed structure. Amplified changes the shape substantially and produces torn-looking dark slivers and pinching at both upper corners, consistent with the 40 flipped triangles. It is not a plausible fabric fold.

Small regional metrics were computed for fine and coarse using the exact published v18 uniform alignment and the same approved front/three-quarter segmentation. No independent width scaling. The band includes hood and upper sleeves, so it does not directly measure the inner rim:

| View | v18 mean outer-edge error | Fine | Coarse |
| --- | ---: | ---: | ---: |
| Front | 8.172 px | 7.933 px | 7.728 px |
| Three-quarter | 12.878 px | 13.289 px | 13.474 px |

The small front improvement is offset by worse three-quarter placement and no clear removal of sharp tips. Full figures are in metrics.json and contours-front/three.jpg. No back/T-pose or animation acceptance is claimed for candidates rejected in the authoritative front/three-quarter review.

## Reproduction

`python3 build.py --input source.glb --output fine.glb --voxel .012`

`python3 build.py --input source.glb --output coarse.glb --voxel .020`

`python3 build.py --input source.glb --output strong.glb --voxel .040 --max-shift .07`

`python3 build.py --input source.glb --output amplified.glb --voxel .040 --max-shift .07 --field-gain 3 --unsafe-preview`

Dependencies are numpy, scipy and Pillow, already available. The input transform accepts a source GLB with the same rig conventions. Blender render helpers reuse the v18 camera fixture. No external package install, source repo edit, reference edit or deployment occurred.

Hashes:
- Fine: `aac83313c8c1a91e318a261c94ca2712ad7251cc18de56162abbe413183fd886`
- Coarse: `cc04a3011f4c960f452bb205e3ba838666835d315c1dd86f98c2e3fff7315809`
- Strong: `43bbc2606ec6d9744598f98474bd997d9b2eed0b79808b3e8c2f3904b9d65eeb`
- Amplified: `ee46ecdb90df0c0881898ad68404d6695414caa5d0c970b8b83db86c854f8981`

Conclusion limited to these actual settings: small volume projections do not correct the visible fins; a meaningful displacement breaks this source fold and boundary structure. This does not establish that every possible volume-guided retopology would fail. It does establish that these mesh-preserving proxy deformations are not suitable to ship.
