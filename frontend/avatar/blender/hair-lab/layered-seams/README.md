# Layered hair-to-face seam cleanup

The layered source canopy keep-mask disconnects four cap fragments. Their welded
vertexcounts are42,25,19and3, while the mainrearcap has6722vertices. The25/19
fragments sit under the temples on the face. The separate source sidecorrection
has major543/512vertexbands plus a detached16vertexstrip.

cleanup.py classifies positional connectivity without changing retainedvertex
positions or normals. Call clean_retained(q,t,pi) after the original keepmask,
before compacting vertices. For cap0 keep its largestcomponent. For side1 keep
both majorbands. It removes113captriangles and19sidetriangles. Do not drop the
whole sideprimitive, that was already shown to create above-ear gaps.

build-test.py applies only this filter to the original layeredcandidate. Fixed
front/yaw-25 and oppositeyaw+25renders show the floating cheekpatch gone and
continuous earcoverage. Tiny inherited ear-outline/nape roughness remains.

clearance.py uses actual headtriangles for a limited closestpointcheck of the
retained source hair. It is not exhaustive trianglecollision or livez-fighting
proof. No broad frontcoplanar vertexcluster is found. Thickenedleaf geometry
needs a separate final surfaceclearance review. All evidence is recorded in
audit-report.json and /tmp/hair-lab-layered-seams.

A final per-group color diagnostic on the thickened revision shows the remaining
thin far-cheek strip is the connected major oldsidecorrectionband (green), while
tiny lowerbits belong to connected rearcap (red). It is not another detached
fragment. Preserve this band to avoid known above-ear gaps, and document the
small inherited sideburnedge rather than claim a fully clean faceboundary.
