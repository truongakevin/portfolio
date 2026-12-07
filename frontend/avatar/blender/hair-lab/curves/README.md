# Curve clumps experiment

This is a selectable experiment, not a declared reference match.

Input is V9, SHA256 `9d749149eee56e31fae9c0d2fbaf613eda07cf1099138390782c0bcee7bd3438`.
Final candidate SHA256 is `7cc8ac96c0b913c371d927d060c9e78f226e770e80e28473147a5a110ac3e523`.

`build.py` retains V9's continuous scalp and rear layers, then replaces the seven
front/swept loft pieces with rounded cubic Bézier locks. Each lock's elliptical
crosssections use a frame derived from its tangent and the head's radial normal.
The rounded depth is intended to avoid the flat-card appearance of the rejected
leaf revision. Fuller roots begin behind the continuous cap. Three fringe locks
curve down above the eyelids, and two side locks drape beside the temples.

The output preserves every original binary byte. New arrays append to the GLB,
and only mesh19's default hair primitive is replaced. All nodes, materials,
nonhair meshes, skin, bones, weights and animation metadata remain original.
New vertices bind to skin0 joint index5, the original hair's head joint. Geometry
has 16049 vertices and31736 triangles. `verify.py` checks the binary prefix,
nonhair metadata, normal lengths, indices and head binding independently.

This topology has no authored hat morphs. The combined app must use the V9 hair
under beanie/bucket hats and explain that fallback. Do not silently apply an old
morph with a different vertex count.

Two distinct trials were inspected front and three-quarter. Moving fringe roots
forward and lengthening the sweep exposed cut top ends, so that trial was
rejected. The first rounded-root design was retained. Remaining limitations:
V9 scalp band and rear canopy gap remain, front locks look smoother and more
separate than the reference, and supporting rear/temple layers still retain V9's
shape language. The reference has subtler faceting and more naturally integrated
clump transitions. The app buttons allow Kevin to judge this approach directly.

Reproduction from the repository root:

```sh
python3 frontend/avatar/blender/hair-lab/curves/build.py --input version9.glb --output candidate.glb
python3 frontend/avatar/blender/hair-lab/curves/verify.py --before version9.glb --after candidate.glb
/Applications/Blender.app/Contents/MacOS/Blender -b --python frontend/avatar/blender/claude-hair/render-fixed.py -- --model candidate.glb --output render --views front,three --three-yaw -25 --three-pitch 0
python3 frontend/avatar/blender/claude-triangle/register-fixed.py --raw render --output aligned --fixtures frontend/avatar/public/claude-compare/assets
```

Evidence is `/tmp/hair-lab-curves/curves-closeup-front.jpg` and
`/tmp/hair-lab-curves/curves-closeup-three.jpg`. Their camera and registration
are frozen to the existing comparison fixture, with no candidate fitting.
