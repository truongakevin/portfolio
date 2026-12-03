# v18 hood experiment, rejected

No asset in this directory is approved for integration. Retain v15 hood.

Base source: deployment `frontend/avatar/public/models/kevin.glb`, SHA256 `0c0ffcee33900c7d89d72b275a7507406d337ed1a28ec8b72a1c46872138f413`.

The prior bounded displacement/fairing pass was repeated with a materially different topology strategy: conforming midpoint subdivision of source material 0 and 4, interpolation of UVs and skin weights, dense interpolation of morph targets, and posed midpoint correction to retain the idle surface before fairing. Local upper-fin fairing follows, welded at coincident surface positions. It transports original normals with the inverse transpose local deformation gradient instead of averaging across material seams.

Candidate SHA256: `dd386a6173342015755548a9dc4e31253a001a6a601af522b6ebf6b326d8e2e7`. 1650 welded positions move, maximum 0.02205, minimum local Jacobian determinant 0.635, minimum affected face normal cosine 0.502. Interpolated source morph data remains present and 2239 dense morph vertices pass through the local transform. Numeric bounds passed, visual acceptance failed.

Matched source and candidate front, three-quarter and side renders and enlarged contact sheets are in this directory. `before-after-three.jpg` exposes additional vertical pleats at the rear of the fold, while `before-after-front.jpg` retains a pointed upper silhouette. That is insufficient reference improvement, so full motion, four-view contour scoring and deployment checks were intentionally not used to imply acceptance.

`subdivide.py --input source.glb --output subdiv.glb`, then `fair.py --input subdiv.glb --output candidate.glb` reproduces the draft. These scripts accept alternate input for experiment reproducibility, but must not be combined into production. Subdivision changes coarse topology over material 0 and 4 even where geometry stays still, and therefore adds verification cost without enough visual benefit.

A proper replacement patch must cut and reconcile a closed boundary around the original fin, then build a thick folded hood volume with continuous neck and shoulder joins. Simply placing a shell over the current surface leaves the sharp source points or seam holes, as earlier rejected attempts showed. No successful patch replacement is claimed here.

## Actual local patch replacement, also rejected

`patch.py` goes beyond smoothing. It removes 1063 fin-region source faces from the union of main cloth material 0 and fin material 4, welding coincident boundaries before extraction. Six oriented cut cycles are rebuilt with 911 vertices and 1629 triangles. Source UV, vertex colors, skin weights and morph data are barycentrically sampled from removed triangles. Material assignment follows the source rather than assuming material 4 shares the main texture. The resulting patch SHA256 is `2441c38b57f8ecbd9f35cedd5a2e2f1140d8ed938becff00fe010eb68c2ae64e`.

This is rejected because the boundary cycles interleave through the folded source shell. Independently closing them produces intersecting folds and visible gaps at the upper neck. See `patch-crop-three.jpg`, not the earlier white-material debug contact sheet. No rig or motion acceptance is claimed for a visibly failed patch.

## Broader anatomical cut investigation

`broad-union-probe.py` expands the cut over the whole local hood band (posed y2.20 to2.52, x within0.70, z-0.55 to0.30, protected head/neck weights excluded) and includes both main cloth0 and fin cloth4. It still returns ten boundary cycles, recorded in `broad-boundaries.txt`. The 190-point lower loop ranges y2.157 to2.424 and folds into the upper zipper opening. The 89-point upper loop ranges y2.390 to2.485 around the head/neck. Eight additional cycles occur at original material holes, side folds and rear cloth. Consequently this union is not a clean two-loop garment band. Connecting these loops by a generic ring strip would cross the separate white tee and create unverified shoulder joins. That is a concrete boundary-selection failure, not merely failure to smooth enough.

No final candidate is recommended. A broader fresh garment model with explicit neckline, zipper and shoulder boundaries is required before a safe hood replacement can be reviewed. Current scripts and patches are isolated experiments only.
