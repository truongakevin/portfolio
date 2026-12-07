# Connected sculpted shell experiment

This contrasts with the authored39-disconnected-clump hairstyle. A single connected
radial surface covers the scalp, with a continuous scalloped fringe and integrated
swept relief/channels. An inner rim seals the visible boundary thickness. Every
vertex remains rigidly bound to the original head joint5 and same skin0.

`build.py` reads version9 at `/tmp/claude-skull/final.glb`, appends new geometry
buffers/accessors and replaces only the messy hair primitive. Original binary
bytes remain exact. The other nodes, meshes, rig, animation and materials remain
exact. Material13 is reused. New geometry has no UV dependency or texture.
`verify.py` checks the preserved prefix/metadata and new positions, unit normals,
indices and joint/weight assignment. Output `/tmp/hair-lab-shell/candidate.glb`.

Three trials were tested. Trial1 was gap-free but very helmet-like. Trial2 added
stronger integrated relief. Trial3 added narrower carved channels and uneven fringe tips, but exposed scalp
at one front valley and was rejected. Trial2 is the retained candidate. None
reproduces the overlapping reference clumps. This is a
comparison prototype, not a claimed improvement or replacement default.

Render using `../../claude-hair/render-fixed.py --three-yaw -25 --three-pitch 0`,
then register with `../../claude-triangle/register-fixed.py` and unchanged
`public/claude-compare/assets` fixture. Front and three-quarter are visually
inspected. Hat morphs are absent, so use version9 hair when a hat is selected.

Retained SHA256: `8cbd69cc081278827b1091bbcde98768319bafcedbf5bf3ebb0fa86cf6db4f30`.
