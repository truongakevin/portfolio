# Reshaped V9 hair experiment

This approach preserves all39 authored components and all existing topology.
It sculpts each existing loft section instead of replacing it with separate new
leaves or a continuous shell. The main sweep's middle sections receive less
vertical thickness and more depth convexity, with a small diagonal center offset.
The old temple curves remain in contact with the scalp but become narrower.
Fringe roots rise9mm and tip widths taper gently; side flare tips curve slightly
upward. All other character geometry remains exact.

Two trials were reviewed at the frozen front and three-quarter cameras. Trial2
moved fringe roots forward22mm and upward14mm to cover the old cap band; this
caused crossings with the right crown leaf, so it was rejected. Final geometry
uses coherent trial1. The old cap band and left canopy void remain visible.
This is a conservative, testable variation, not a claim of improved full likeness.

Build the mesh stage from the version9 GLB using build.py --input V9 --output mesh.glb.
Verify with ../../claude-hair-v10/verify.py. Then run
../../claude-hair-v10/fit-hat-morphs.py --before V9 --input mesh.glb --output candidate.glb.
The mesh stage changes only messy hair POSITION225/NORMAL226. Hat correction
appends dense values for targets230-233 so full hat surfaces and normals reproduce
version9 within float precision. Facial morphs, original other-style meshes,
rig, skinning weights, animation keys, materials and all body meshes stay exact.

Render with ../../claude-hair/render-fixed.py, yaw-25/pitch0, and use shared
../../claude-triangle/register-fixed.py for unchanged camera registration.
