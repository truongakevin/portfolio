# Outfit v6, bounded volume pass

Source SHA256: e47ad8b9aa06a2006b25a8d695d3bb06f1ecfc6441c21f44ea42e138952244ee.
Candidate SHA256: c51bdd9293e2c2bc9844b06573ad73cced48ae172616898c245a51edd1ebb9bb.

The hoodie body gains localized width and depth, with fuller sleeve cross-sections tapering to unchanged cuffs. Trouser lower-calf expansion is limited to2.5%, transitioning to7% in the upper region, with modest depth fullness above the ankle. The original ankle/shoe boundary remains pinned. Hood, neck junction, head and hands remain unchanged. A thicker hood is still outstanding, rather than included with cracks.

The first broad hood/cuff prototype caused boundary gaps and was rejected. The final pass uses smooth spatial support away from those junctions, transforms tee and pocket surfaces coherently with the torso, and preserves the existing skeleton and four clips. Normal vectors use inverse-Jacobian transport. Wave corrective position deltas use D(rest+delta)-D(rest), including sparse target storage. POSITION accessor bounds are updated after deformation.

## Reproduce

Python dependencies: numpy and Pillow. Supply the exact source explicitly in maintained checkouts; it need not live beside this script.

```sh
python3 build.py --input /path/to/source-e47ad8.glb --output /tmp/outfit-v6.glb
python3 verify-data.py --input /path/to/source-e47ad8.glb --candidate /tmp/outfit-v6.glb
```

The input SHA is asserted. The build writes change diagnostics beside the script. The compact change-summary.json excludes per-vertex indices; changes.json is local detailed evidence only. verification.json records exact preserved accessor/scene evidence. Texture, material, UV, weights and animation payloads remain unchanged. The geometry and wave-corrective coordinates intentionally change.

verify-export.py and audit-export.py are local Blender review helpers using the original proportions-v3 scene for matched cameras and lighting. Actual export renders cover idle, wave, walk and dance from three views. Parent owns matched-reference comparison, integration and browser validation. This is an incremental clothing silhouette correction, not an exact match to the hands-in-pockets concept.
