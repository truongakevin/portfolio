# Broad layered leaves

Eight broad flattened leaf/slab volumes replace the frontal cap and fringe. Each
uses an explicit front polygon boundary and a skull-following depth field with a
broad convex face, tapering to thin edges. Buried crown roots overlap a reduced
continuous support. This avoids elliptical tube sweeps and visual hull methods.
The rear and lower exterior side coverage is retained from extracted Codex v22,
so this is a hybrid construction, not wholly new geometry. Source cap triangles
in front above the temples are removed, avoiding two competing front canopies.

Trial1 had no continuous support and opened upper crown/side gaps. Trial2 added
continuous support but its large ellipsoid read as a smooth helmet above the
leaves. Trial3 shrinks that support below the leaf envelope, removes interfering
upper front side triangles and adds the large left crown leaf. This is the last
of three bounded trials, followed by a local crown support lift and clipping the source side intrusion. The final design better displays broad leaves but is
not claimed closer overall than Codex v22 or Improved reshape.

Remaining limitations: the leaf faces still look flatter and more pasted-on
than the reference's sculpted overlaps. There is a dark crown root seam in the
three-quarter view, and the inherited v22 lower temple/nape edges remain rough.
Lower fringe tips sit lower than ideal. Width and overlap improvement should be
judged against both fixed reference views, not projection accuracy alone.

Build: python3 build.py. Output /tmp/hair-lab-layered/candidate.glb.
Verify: python3 verify.py. Original binary prefix, all nonhair meshes, rig,
transforms and five animation arrays remain exact. All new vertices use head
joint5. There are no hat morphs, so integration should use V9 hair under hats.

Render with claude-hair/render-fixed.py at yaw-25/pitch0, front/three/back.
Registration uses existing /tmp/claude-skull/haired-aligned/fixed-registration.json
unchanged, with no per-candidate fit. Final render provenance is in
/tmp/hair-lab-layered/aligned/render-provenance.json and report.json records SHA.

Final candidate SHA2563e990c810c2313e91e848cadcacd6b52dab263243ff2827e7df32957cf85a239.
Top dark split is a shaded overlap, not an enclosed transparent hole: alpha
check finds0 enclosed transparent head pixels in front and three-quarter. This
proves coverage only, not a convincing crown shape or reference likeness.
