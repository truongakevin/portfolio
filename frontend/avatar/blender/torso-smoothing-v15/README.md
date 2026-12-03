# Torso-to-inner-sleeve surface fill v15

Source: published v14, SHA `5bb240a0eb81b619850fd763653e1204889428db47d507e5d46d68fa386d6fe7`.
Candidate: `0c0ffcee33900c7d89d72b275a7507406d337ed1a28ec8b72a1c46872138f413`.

This is a local surface-volume correction, not another reference-contour fit. Diagnostic uniform-clay renders confirm a concave channel at torso/sleeve contact. The published-v14 whole field had shifted both the sleeve and body/pouch, leaving a dent at their meeting point. The accepted v15 field fills that channel forward with a smooth curved Gaussian band centered on the actual seam, up to0.080world units (about2% of character height). It does not alter x/y coordinates, outer-front shape, mesh topology, UVs, materials, skin weights, bones or animation keys. It keeps the natural sleeve/body separation crease rather than welding the arm to the body.

The field is continuous for duplicated seam vertices, shared by body/pockets/welts, and restricted near the visible front surface using a frozen sampled front-depth grid. It updates normals with the inverse-Jacobian map and transforms sparse corrective morph deltas consistently. Positive local Jacobian minimum is about0.904. Hood region above posed y2.02, head, neck and shoes remain outside its support.

## Rebuild

With Python3, numpy and scipy:

`python3 build.py --input /path/to/v14.glb --output /tmp/v15.glb`

Keep `front-surface.npz` next to `build.py`. This is the only required field asset; the earlier rejected depth-envelope field is not required. The exact output hash was reproduced after removing unused dependencies.

## Verification and audit

`python3 verify.py --input /path/to/v14.glb --candidate candidate.glb` checks exact original bones, nodes, bind matrices, four animation key arrays, UVs/weights/colors, and15,158 head plus2,355 shoe position/normal vertices. Repository `verify-glb.py` and `verify-motion.mjs` both passed all four clips and corrective-morph transitions.

`render.py`, `clay.py`, `motion.py`, `sample-depth.py` and `compare.py` are local audit recipes using the sibling studio Blender fixture/prototype. The samples use front0/0, three-30/6 and side90/0 with identical cameras before/after. Wave25, walk18 and dance30 snapshots were visually checked with no new holes or detachment observed. Existing hood wrinkles and some normal cloth creasing remain.

Before/after output: `before-after-{front,three,side}.jpg`, `before-after-clay.jpg`. `comparison.json`, `verification.json`, `changes.json` and render/motion provenance tie the checks to this candidate.

Rejected test: a fine depth-envelope fill introduced secondary sharp creases; it remains isolated as `rejected-depth-envelope.glb`. A mild broad fill was too subtle; a broad strong fill rounded the belly more than necessary. The accepted curved-band version targets the concavity more locally.
