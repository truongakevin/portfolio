# Default messy hair sweep revision

Input is published viewer version9, SHA256
`9d749149eee56e31fae9c0d2fbaf613eda07cf1099138390782c0bcee7bd3438`.

The authored messy hair contains39 disconnected components. `hair.py` rebuilds
only the main front sweep (component33) using its existing25x16 loft topology.
A cubic Bezier centerline and convex elliptical crosssections replace the broad
horizontal shelf with a diagonal, tapering leaf. The left endpoint is
(-.20,.810,.100), the crown root begins inside the cap at (0,.940,.010).
The sweep's uppermost projection is gently compressed aboveY.955 to avoid a
new crown point. Existing cap front edges retreat upward35mm and the upper side
cap expands locally18mm to reduce exposed band/gap. These are actual vertices,
not fitted image silhouettes or camera changes.

The existing right/front crown leaf34 remains authored below its root. Only its
upper root is smoothly tucked downward by up to28mm so the newly exposed end
does not stick above the crown. Small crown plaques are tucked behind the cap.
Existing temple locks retain their safe contact curves, with bounded thickness
and width reduction. Original lower fringe curves are retained with gentle tip
tapering; their wholesale replacement with isolated leaves was rejected.
Side flare tips receive a small upward curve and reduced depth.

Several iterations were rejected: shifted original sweep floated over the cap;
a new loft with wrong handedness rendered black; over-forward sweep became a
small teardrop in three-quarter projection; rebuilt temple leaves became thin
blades; rebuilt lower fringe produced disconnected parallel strips and crossed
the right crown leaf. The final pipeline keeps the coherent main-sweep change
and conservative original supporting clumps.

The hair.py mesh stage changes only POSITION225 and NORMAL226 of `hair_messy`. Geometric smooth normals
are rebuilt for changed surfaces. Topology, UVs, materials, joints/weights,
facial features, head/scalp, all alternate styles, outfit, morph deltas and all
animation data remain byte-exact. `verify.py` checks this independently.
Preserving old hat morph arrays was insufficient: integration checks caught
protrusion, corrected by the hat delta step documented below.

Reproduce with:

```
python3 hair.py --input version9.glb --output candidate.glb
python3 verify.py --before version9.glb --after candidate.glb
/Applications/Blender.app/Contents/MacOS/Blender -b --python ../claude-hair/render-fixed.py -- --model candidate.glb --output render --three-yaw -25 --three-pitch 0
python3 ../claude-triangle/register-fixed.py --raw render --output aligned --fixtures ../../public/claude-compare/assets
```

The shared registration now reads permanent frozen-render-registration.json.
Front/three-quarter fixed-camera closeups are compared against the unchanged
references. This is a limited improvement to the main sweep, not a complete
reference reconstruction. The older left three-quarter canopy gap, remaining
cap seams, temple tip shape and smoother surface language still differ.

Integration: version10 revision14d19e036964417b8fe9a6a3659108eb, final SHA256
c693828b52a64373ff344136c65297d68d0db04a294da1caad9c330abc8c2b36.
The mesh-only candidate is a02c7770ee05ddd408d7f444ecebb2c4788ae9911ea9550b44dcfb324c962b81.
Hat checks exposed protrusion of the new sweep. fit-hat-morphs.py corrects the
two hat POSITION/NORMAL targets: old basis plus old delta minus new basis.
At full hat weight the prior surface and normal field are reproduced within
float precision. Four sparse targets are replaced by appended dense storage.
The existing binary prefix remains exact, and only those target storage records,
bufferViews and buffer length change. Facial morphs and all default geometry
remain untouched by this correction. render-hats.py uses AVATAR_REVIEW_HAT.
