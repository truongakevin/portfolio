# Shape v10, neck, shoulder placement and sleeve profile

Source: c51bdd9293e2c2bc9844b06573ad73cced48ae172616898c245a51edd1ebb9bb (outfit-v6).
Intermediate neck source: ff81b160614830c58042a8d81c745678c8c6cf61b6a1e33523b1f9bc722cdd8e.
Final candidate: bcff047aa321f0f8937ff6792f211a9715bc96d618498a3daa4fac3075641484.

## Reproduce without Blender

Requires numpy, Pillow and scipy. Supply the exact source explicitly in maintained checkouts.

```sh
python3 build-neck.py --input /path/to/c51bdd.glb --output /tmp/shape-v10-neck.glb
python3 build-arms.py --input /tmp/shape-v10-neck.glb --output /tmp/shape-v10.glb
python3 verify-data.py --input /path/to/c51bdd.glb --candidate /tmp/shape-v10.glb
```

Both build stages assert their source SHA. Only build-neck.py and build-arms.py are required to produce the asset. Verification and compact JSON reports accompany them. The local Blender helpers require the historical proportions-v3/candidate.blend solely to reuse camera and lighting, not for reproduction.

## Changes and constraints

The separate neck surface narrows from radius.25 toward.15, with an upper flare extended inside the existing jaw. Original connected jaw skin stays unchanged to avoid chips. Tee neckline rises.04. The inner cloth collar footprint stays unchanged: an earlier8% narrowing caused a material-boundary split and was removed.

Arm roots move inward.10. Forearm reach shortens.04. Rest joint translations, arm inverse bind matrices and corresponding animation translation tracks change together. Relaxed upper-arm abduction increases7degrees, fading for an already-raised waving arm. This preserves approximately horizontal cuff placement while moving roots inward and cuffs upward. Targeted middle/lower sleeve cross-section fullness replaces the former gradual widening. Existing hand geometry is translated with the shortened reach, not scaled.

Sparse wave correction deltas transform consistently with the sleeve. Four clip names/timing remain intact. Weights, UVs, colors, materials and images remain exact; non-arm animation payloads and inverse bind matrices remain exact. The preservation report checks15158 fully head-weighted upper vertices/normals and10256 lower-body vertices/normals against the source. The source's pale atlas speckles and approximate hood shape remain limitations.

## Evidence

verify-export.py imports the actual candidate and renders idle/wave/walk/dance in front, right-facing three-quarter and side views. audit-export.py checks the imported clip frames. neck-final-close.png and neck-baseline-close.png use identical close cameras and lights. Parent owns external contour overlays, application playback, integration and deployment. No production files were edited by this worker.
