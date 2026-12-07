# Skull proportion revision, viewer version 9

Input: version8, SHA256 `0c890cee1f0694f81e7bf7cdf846ece0562cb29ef1c75ec8e78e05364f464789`.
Published revision: `25121050ea6647c6a597512eb1965974`.
Final SHA256: `9d749149eee56e31fae9c0d2fbaf613eda07cf1099138390782c0bcee7bd3438`.

Run skull.py against version8, then hair-fit.py, then ../claude-hair/cheek.py.
The first stage changes only the connected main skull component, preserving lower
face and central feature contact. A smooth upper Y compression lowers the crown
44mm. A latitude-dependent X profile widens the forehead; the side gate blends to
full-ring expansion above the eyes. Depth stays exact. Area-smoothed upper custom
normals soften the coarse forehead strip. A first trial with depth expansion was
rejected because it clipped the eyelid meshes. A sharp side-only expansion was
rejected because it produced temple shading dents and forehead shoulders.

Hair fit widens the contact area of all three hairstyles without changing their
height, depth, outer tips or crown. Final cheek normal smoothing removes the new
temple shading band. verify.py compares the final result with v8, allowing only
head positions/normals and the six hair position/normal accessors. Facial feature
meshes/morphs, ears, neck, outfit, palette, rig, weights, topology and animation
keys remain exact. Hair heights and depths remain exact.

Render using ../claude-hair/render-fixed.py and ../claude-bald/render.py with yaw
-25 and pitch0 for the three-quarter view. Register both through the unchanged
../claude-triangle/register-fixed.py fixture. Never fit the candidate to the head.
The bald registered references and pink contours stay frozen. build-bald-compare.py
reuses those references, creates before/after assets and records reference hashes.
Main comparison uses ../claude-triangle/compare.py and contour-review.py.

Validation: four hair-hidden and haired views, Happy/Surprised expressions,
Walk/Wave/Dance sampled at frame12, and three hairstyles front/three-quarter.
These rendered samples check contact, not every frame of every animation.

Bald front crown error improves54 to8px; forehead width error at row280 improves
48 to5px. Three-quarter crown error improves35 to11px. Whole-body silhouette IoU
improves in all four bald views. Some fixed-row widths, especially T-pose, worsen.
The upper dome remains more angular than the reference. Generated bald scalp,
back and T-pose references are inferred designs, not measured anatomical truth.
