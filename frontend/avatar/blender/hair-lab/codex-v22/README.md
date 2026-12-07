# Extracted original Codex v22 hairstyle

Extracts actual v22 cap, overlapping fringe and rear scallops, without remeshing
or smoothing its clumps. The source welded head is identified by connectivity.
Neutral-charcoal atlas-times-vertex-colour segmentation separates hair from skin,
then triangle boundary clipping separates the lower fringe. Full geometry above
source height3.32 is retained to avoid cutting atlas flecks out of the crown.
A depth-aware lower bound preserves the original nape scallops. The complete
separate charcoal side-fringe primitive is also retained.

Fit to current V9: scaleXYZ[.239,.249,.255], translation[.006,-.025,.012].
This is a skull-landmark fit, not a silhouette optimization or proof of likeness.
All new vertices use target head joint5. Hat choices use fittedV9 fallback.

Three trials: first colour-segmented cap had crown holes and a flat nape cut;
second preserved whole crown and restored original lower scallops; final uses
source uniform charcoal side-fringe material on cap as well. Its source projected
atlas contained pale skin-colour flecks on hair. UV/atlas provenance remains
embedded but is not used for visible hair colour. Clump shading is geometric.
No sculptural smoothing or restyling was applied. Four disconnected segmentation
islands near the cheeks/ears (208vertices total) were removed after a welded
connectivity audit. The large connected cap and authored side-fringe stay intact.

Remaining limitations: source reconstruction has small jagged temple/lower fringe
edges and layered rear overlap seams. These are retained source imperfections,
not a claim that this transfer is a final reference likeness winner.

Run build.py then verify.py. The candidate is /tmp/hair-lab-codex-v22/candidate.glb.
Render with claude-hair/render-fixed.py, yaw-25,pitch0, front/three/back. Apply the
existing /tmp/claude-skull/haired-aligned/fixed-registration.json unchanged.
Original binary prefix, every nonhair mesh, rig and all5clips stay exact.
