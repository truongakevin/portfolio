# Lower inner-sleeve correction v14

The published result improves only the lower inner sleeves. The hood is retained fromv13 after multiple attempted fixes failed front/three-quarter/side visual review. Do not describe this release as a hood repair.

Input is v13 SHA423db2c8b060c1bf224a5957466f27e60e0532420fbd46eb3c38e9602e172012. Run `python3 build.py --input /path/to/v13.glb --output /tmp/v14.glb` with numpy/scipy. The fixed manually seeded controls-3d.json makes this rebuild independent of Blender. Gaussian vector fields solve simultaneous front and three-quarter lower-sleeve constraints, with front outer-edge anchors. Normals and sparse corrective morphs transform consistently. A positive-Jacobian assertion rejects local folds.

The three-quarter camera was checked at yaw-15,-20,-30 degrees, pitch6. Yaw-30 fit eye foreshortening and far-ear visibility best. Both before and after were rerendered at-30/pitch6, using identical uniform alignment. Camera change does not contribute to reported before/after improvement.

Internal blue guides track actual mesh triangle points with barycentric coordinates from before. Pink targets are manually picked shaded curves, approximately10px uncertainty. The numerical distance is not a full silhouette or likeness score. Head/skin, shoes, UVs, weights, original skeleton, bind matrices and all four animation keys were verified identical.

Rejected studio experiments include a joint hood deformation (pinched fold and zipper thrust), geometric smoothing (openings), material replacement (hard seams), three draped-shell reconstructions (collar shape and joins), and older-hood transfer (jagged transition). They remain isolated under the local reconstruction/hood-sleeve-v14 experiment, not in the published asset. The hood requires further skilled mesh work.

Render/audit helpers use the local studio Blender fixture and sibling prototype; see their explicit paths. They are audit recipes, not needed for the standalone GLB rebuild.
