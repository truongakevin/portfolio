# Avatar acceptance review

Kevin's December 3 correction supersedes the original five-animation brief.
The published first model is not accepted as a close likeness.
Kevin subsequently approved the FLUX.3 Klein arms-down image as the active
reference. It is now `public/concept.png`; the earlier target is preserved as
`references/original-concept.png`. Do not mix rejected model renders into the
conditioning references.

## Current requirements

- Use the approved concept at `public/concept.png` as the appearance target.
- Default to relaxed arms alongside the body. Do not default to hands in pockets.
- Exactly four animation choices: idle, walking, wave, dance.
- Keep the large rounded head, tired eyelids, no nose or brows, small o mouth,
  black textured fringe with soft outward flares, gray full-zip hoodie halfway
  zipped over a white tee, baggy black cargo pants and black/white platform shoes.
- Free fal image tools are authorized for technical references. No paid generation.
- A temporary T-pose input is permitted for reconstruction and rigging. The
  visible default remains relaxed arms down, matching the approved reference.

## Visual review before the next release

Use equal-height, similarly angled reference and candidate images. A working rig
or passing build does not establish likeness. Compare:

1. Hair: layered silhouette and fringe, without oversized raised leaf clumps or
   cap intersections. Preserve rear scalp coverage.
2. Hoodie: broad cloth silhouette and recognizable hood, without balloon sleeves
   or pointed collar-like folds. Keep continuous zipper and white shirt opening.
3. Pants: baggy cloth with asymmetric folds and varied pockets, rather than
   straight columns of identical rectangular panels.
4. Shoes: black canvas upper and visible crossed white laces, white cap confined
   to the front, thick platform sole.
5. Face and proportions: preserve large head, check visible face area, eye/mouth
   placement and cheek outline against the approved image.

After the static comparison, inspect all four clips for shoulder deformation,
cloth intersections, foot grounding, loop seams and readable gestures. Then check
rotation, playback, narrow layouts and the deployed asset hash. Record remaining
visible mismatches explicitly. Do not describe structural checks as visual proof.

## Current reconstruction review

The T-pose Hunyuan reconstruction replaces the original procedural geometry.
Reviewed front, side and rear renders plus browser idle, wave, walk, dance,
rotation and pause at a narrow viewport. The default arms are relaxed.
Build, four-clip structure gate and sampled skinning checks pass.

This revision is for review, not a claim of near-identical likeness. Remaining
differences include flatter soles, simplified hands, smaller clothing details,
and small color boundaries near the hairline, ear, hem and footwear. Rear
geometry is inferred. Walking is conservative because the generated crotch
contains a narrow connecting surface.

## Platform and face refinement

Added rounded platform soles and black foxing, flattened the generated mouth
into a graphic O, cleaned the neckline and hem, and bent the wave elbow beside
the head. Walking amplitude is reduced to improve the inner-leg seam; dance
uses alternating lower wrist targets. A pole change that pinched the elbows
was rejected. Matched front/side renders and narrow browser playback confirmed
these improvements. Audit maxima: idle 1.70x, walk 2.29x, wave 1.86x, dance 2.25x.

Remaining likeness work: clothing is slimmer than the concept, cargo details
are simplified, and small neck recess shadows remain. The platform shape is
now present; finger and shoe-upper detail remain approximate.
