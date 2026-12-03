# Reviewed avatar refinement source

`source.glb` is the reviewed rest-geometry input for the revised rig. It includes
continuous neck and tee surfaces, a smoothed lower jaw and skin boundary, split
hoodie pockets, corrected shoe caps, and shorter rounded hands. Its proportions
remain under review against the approved reference; the matched-view audit
identifies remaining silhouette and height differences. The earlier
reconstruction pipeline is retained
in `../reconstruction` for provenance, not as the current export recipe.

The source was assembled from separately reviewed geometry, shoe, and hand
passes. `shoe-correction.py` and `hand-refinement.py` retain the bounded
correction functions for future source work. Their corrections are already
applied to `source.glb`; do not apply them a second time during rig rebuilding. Shoe textures contain baked color; their CORNER Color values are white
to prevent double multiplication during glTF export. Constant-material corners
are likewise white. Do not globally rebake or tint these values.

The animation rebuild uses anatomical arm centers, calibrated palm orientation,
independent torso counterposes, stance/swing foot paths, and two garment bones
to preserve baggy trouser volume. A localized sleeve corrective activates only
during the raised wave and resets in every other clip. It exports idle, walk,
wave, and dance.

Run with Blender 4.3.1 from this directory:

```sh
KEVIN_MOTION_SOURCE="$PWD/source.glb" /Applications/Blender.app/Contents/MacOS/Blender -b -t 4 --python build.py
```

The result is `candidate.glb`. The structural and skinning checks in
`../../scripts` are necessary but do not establish likeness or natural motion.
Review the exported model from front, side, and back, including full clips,
before copying it to `../../public/models/kevin.glb`.
