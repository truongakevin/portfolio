# Shoulders and hood v11

Rebuild from the pinned neck intermediate produced by shape-v10/build-neck.py:

python3 ../shape-v10/build-neck.py --input /path/to/outfit-v6-c51bdd.glb --output /tmp/neck.glb
python3 build.py --input /tmp/neck.glb --output /tmp/v11.glb
python3 verify-data.py --input /path/to/outfit-v6-c51bdd.glb --candidate /tmp/v11.glb

Dependencies: numpy, scipy. Source intermediate hash is checked. Arm roots move inward .17 total from outfit-v6, versus .10 in v10. Relaxed abduction is 10 degrees versus 7, fading on raised wave. Forearm fullness and shortening retained. A smooth spatial field broadens and projects the hood fold; it lowers the excessively tall inner peak. Position morph deltas and normals transform consistently; arm bind/translation tracks follow changed roots. Four animations preserved. Face and lower-body geometry/normals verified identical to outfit-v6. Surface speckling and approximate cloth shape remain limitations. Export renders and full-frame audit inspected locally; comparison includes exact model hash.
