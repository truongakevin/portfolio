# Surface appearance method tests, v19

Verdict: retain v18. None of these appearance-only alternatives creates a clear likeness improvement worth integrating. The primary mismatch is reconstructed garment geometry, particularly the hood ridge and sleeve/torso fold. No repository or public asset was edited.

Source GLB SHA `10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6`. Fixed studio lighting, idle1, front0/0, three-quarter-30/6, rear180/0, ortho4.48415. `render-provenance.json` binds each test asset to its renders.

## Tests and results

1. `normals.glb`: area-weighted rest-surface normals, pooled only at truly coincident positions, mixed80% recomputed/20% original on1466 projected gray garment vertices. Mean normal change4.18degrees, maximum53.29. No opposing-normal replacements. Subtle local shading improvement, but hood fins and vertical pinches remain. Not recommended standalone. This test uses the projected midgray garment region, so it does not constitute a complete back-garment normal rebuild.
2. `albedo.glb`: garment-projected atlas midgray darkened9% in sRGB, preserving protected non-garment UV regions and a dilated bright-detail guard around zipper/tee.47046 pixels eligible. Produces patchy triangular tone boundaries rather than coherent fabric facets, particularly at projected/uniform appearance transitions. Rejected.
3. `combined.glb`: both changes, inherits the tonal patching. Rejected.

All alternatives preserve exact positions, skinning, hierarchy, clips, UVs, connectivity and material definitions. Only NORMAL accessor1 changes in normals/combined. Albedo changes only the embedded atlas image. Across all three views, alpha is exactly identical for every alternative. This is not a silhouette correction or image-warp trick. `verification.json` holds byte and rendered-alpha checks.

## Why repainting is insufficient

The main garment material has no normal map, metallic0 and roughness0.9. Roughness is already matte. The projected atlas's main hoodie region is already flattened to roughlyRGB127. However the GLB also uses COLOR_0, with23361 main primitive vertices sharing one uniform-swatch UV. The appearance combines projected front texture and vertex-colored uniform side/back surfaces. Texture-only repaint therefore affects a subset of the surface and exposes tonal transitions. UVs remain in[0,1]; this is not a texture-wrap problem. A future albedo correction should operate on the combined texture/vertex-color appearance and explicit semantic garment masks, then check all views.

Most decisively, `clay-three-review.jpg` compares actual baseline rendering, uniform texture-free clay, and clay plus normal cleanup. The sharp hood fins, vertical pinches and deep inner sleeve groove remain without any texture. Their silhouette and geometric self-shadow cannot be removed with albedo. The original vertex normals contribute local shading, but simply averaging them cannot manufacture the broad rounded hood mass in the reference.

`appearance-{front,three,back}.jpg` put the approved/inferred reference beside baseline and all three alternatives using the same uniform alignment for each model image. The reference's gray is darker, but a color change does not solve the larger missing hood volume, fold placement or sleeve boundary. Geometry workers received the clay evidence.

## Reproduction

`apply.py --input <v18.glb> --output <test.glb> --mode normals|albedo|combined`. These are rejected experiments, not a recommended production transform. `render.py` renders all tests and baseline/clay, or accepts version names after `--` to rerender selected variants. `review.py` builds comparison sheets. The generated GLBs and reports are kept as evidence.
