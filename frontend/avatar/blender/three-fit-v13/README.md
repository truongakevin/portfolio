# Three-quarter contour fit v13

Source is v12 SHA073838ffa0cdd04c71b75b35b44b042633bd8211ac11ab96f422e4834a086183.
Run `python3 build.py --input /path/to/v12.glb --output /tmp/v13.glb` (numpy, scipy).
The frozen profile in fit-profile.json comes from the new arms-down reference.
Camera: yaw -25 degrees, pitch6, orthographic4.48415. Reference generation and segmentation have uncertainty. Shared smooth depth-only deformation preserves front projected vertex x/y, maps normals through its Jacobian and updates sparse morphs. Bones, weights, materials and animations remain unchanged.
The .45-unit first attempt was rejected for inverted local deformation and visible artifacts. Published field uses gaussian8 rows and bounded tanh .24-unit depth shift with head/shoe protection. Positive local Jacobians checked; likeness remains approximate, particularly hood inner rim, hands and head.
Render/compare audit scripts use local studio fixtures and paths, documented in their source. Render provenance and final-data.json tie the public comparison to the exact GLB.
