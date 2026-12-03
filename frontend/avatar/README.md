# Mini Kevin avatar studio

Maintained source for the standalone public `https://kevinatruong.com/avatar/` viewer.
The source was promoted from the local `mini-kevin-avatar-studio` experiment.

## Build

Use the repository's Node 22.22.1 runtime. From `frontend`:

```sh
npm ci
npm run build:avatar
npm run test:avatar
npm run build
npm run check
```

The regular frontend build invokes `build:avatar` automatically before Astro.
Source `avatar/public/` is copied to ignored `public/avatar/`; `avatar/src/main.js`
is bundled with the frontend's pinned Three.js and esbuild dependencies.
Astro then copies the generated output into `dist/avatar/`.
Do not edit generated `public/avatar/` or `dist/avatar/` files.

Before publishing the completed model, require it and all five animation clips:

```sh
node avatar/scripts/check-build.mjs --require-model
```

## Model assets

Place the final self-contained GLB at `avatar/public/models/kevin.glb`.
It must contain named `idle`, `wave`, `walk`, `dance`, and `sleepy` clips.
`src/model-loader.js` centers and scales it for the viewer and uses its actual
embedded clips. Missing clips disable their buttons rather than faking motion.
The older rejected procedural model in `src/avatar.js` is retained only as an
explicitly labeled loading/error fallback, not the accepted replacement.

`public/concept.png` is the approved Animal Crossing / subtle low-poly target.
The viewer provides orbit/zoom, camera presets, auto rotation, a concept panel,
five animation controls, pause, and speed. Assets use relative links for `/avatar/`.

## Blender source

The replacement is authored directly in Blender, without fal. `blender/build_character.py`
creates the sculptable reference-based surfaces and static review scene.
`blender/rig_and_export.py` adds the weighted skeleton, eyelid movement and five actions,
then exports into `public/models/kevin.glb`. Run these sequentially with Blender 4.3.1
in background mode (`blender -b -t 4 --python <script>`). The scripts create local
blend files, logs and renders for review. The approved image guides the character;
hidden surfaces are interpreted and the result is not an exact reconstruction.

Run `python3 avatar/scripts/verify-glb.py avatar/public/models/kevin.glb` and
`node avatar/scripts/verify-motion.mjs avatar/public/models/kevin.glb` from frontend
after replacing the export. These check structure and sampled deformation, not
visual likeness, clothing intersections or animation quality.

## Publish and rollback

The portfolio's existing frontend workflow publishes pushes to `main` touching
`frontend/**`. No Nginx edit, new port, or service is required. The route is served
from `/srv/kevin/web/kevinatruong.com/avatar/` by the existing static root.

Verify live HTML, JS, CSS, and GLB responses and the full mobile browser flow.
The existing deployment uses rsync without deletion. To withdraw the new route,
archive its server directory explicitly; reverting source alone will not remove
already served files. To roll back an update, redeploy its prior known-good commit.
