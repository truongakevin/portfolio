> Historical procedural model, retained for reference. Its five-clip result was rejected for likeness. The active four-clip reconstruction is documented in [reconstruction/README.md](reconstruction/README.md). Do not run these legacy builders to replace the current asset.

# Kevin Blender reconstruction

This is an original, editable Blender reconstruction guided by the approved
three-quarter image at `../public/concept.png` and a neutral-front study. It is a stylized
approximation, not photogrammetry, a scan, or an exact image-to-mesh conversion.
No Fal assets or rejected Three.js avatar geometry were used.

## Files

- `build_character.py`: authors custom contour-ring meshes, open hoodie surfaces,
  curved hair blades, clothing pockets, hands, face patches and footwear.
- `kevin-static-review.blend`: sculptable geometry with subdivision/thickness
  modifiers and named materials. Studio objects are separate from the character.
- `rig_and_export.py`: evaluates that geometry, assigns normalized vertex weights,
  creates a 20-bone armature and five original keyed actions, then exports GLB.
- `kevin-rigged.blend`: weighted, animated source. Original sculptable topology
  remains separately available in the static-review file.
- `renders/`: static front/three-quarter reviews and actual posed mesh renders.
- `../public/models/kevin.glb`: self-contained web asset with embedded materials,
  skin, joints and actions.

## Rebuild

From `frontend/avatar` (the blend files and renders are generated locally):

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --python blender/build_character.py
/Applications/Blender.app/Contents/MacOS/Blender -b --python blender/rig_and_export.py
cd ..
npm run build
```

The rig has continuous weighted sleeve and trouser surfaces. The actions are
`idle`, `wave`, `walk`, `dance`, and `sleepy`, all four-second loops at 30 fps.
Idle includes a short blink; sleepy compresses the dark eyes to closed lids
through two weighted eyelid bones. Walking stays in place. The web viewer uses
these embedded clips, not the previous procedural JavaScript animation.

## Limits

Single-view references leave unseen surfaces open to interpretation. Hair shape,
hood folds, cloth volume and hands are artistic approximations. Skinning uses
linear blend deformation for web parity; extreme arm bends can show compressed
cloth folds. The model has no facial lip sync, individual finger controls, physics
cloth or production retopology claim. Review the rendered model and animation
before treating it as final character art.
