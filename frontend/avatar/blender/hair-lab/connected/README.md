# Connected voxel-remeshed hair experiment

Source is the extracted Codex v22 hairstyle, SHA
`e603efe0217ebbcd19ef4b893fdd568a59ecee4b53fd1c94ce669581d2160e4a`.
This method rebuilds the visible hair topology as one closed connected volume.
It does not invent new reference-matching leaf shapes or claim that topology
cleanup alone establishes better likeness.

Procedure in Blender4.3.1:

1. Merge coincident source corners and recalculate normals.
2. Solidify4mm inward using constant normal thickness, no even-offset.
3. Actual voxel-remesh union at2.4mm.
4. Three gentle smoothing iterations atfactor.25.
5. Decimate marching-grid topology, then reduce toward24kvertices.
6. Package only new hair arrays on the exact original V9 binary prefix.

Trial1 used even-offset solidify on the narrow clipped source triangles. It
created an extreme diagonal spike, was rejected, and is not a delivered option.
Trial2 corrects the cause by disabling even-offset. Bounds checks now reject
exploded/nonfinite positions before packaging. The final mesh has23,991vertices,
48,002triangles, one connected component, zero boundary edges and zero
nonmanifold edges. Headjoint5 receives weight1 for every vertex.

Final SHA `a5a9a9032a50bcef3a757605febd02732cc844fbb4766b6d20bf1d117048b8f1`.
All original nonhair meshes, skins, animations, materials and binary prefix stay
exact. Source broad overlapping leaf shapes survive; closeup edges are smoother.
Nape folds and connected lower-temple imperfections remain inherited. Silhouette
changes are modest. This is a usable optional topology method, not a likeness win.

Scripts: run remesh.py and reduce.py in backgroundBlender, package.py inPython.
Render candidate using claude-hair/render-fixed.py atyaw-25/pitch0 to
/tmp/hair-lab-connected/render2, then run register.py. That script applies saved
baseline matrices verbatim, with no candidate image fit.

Outputs are under /tmp/hair-lab-connected: candidate.glb, connected-sculpt-web.blend,
aligned/model-front.png, model-three.png, model-back.png and report.json.
