# Contour and width audit

Baseline c51bdd9293e2c2bc9844b06573ad73cced48ae172616898c245a51edd1ebb9bb versus newly adopted reference-front-v7/front-arms-down.png. Crown-to-sole height1027px, crown y48, sole y1075, combined shoe midpoint x395. Original reference anchors34..1430 and x512. Uniform scaling only. No candidate or geometry edits.

## Method and validation

Reference outer silhouette: OpenCV GrabCut foreground initialized from a coarse manually traced perimeter, with conservative foreground/background seeds. Model: rendered alpha>127. Both contours visually checked against images, including ears, hair tips, cuffs and shoe edges. Ground shadow excluded. Narrow background wedges near hair/hood, hand/pants contact, and sole shadows remain ambiguous, about6-10px. Typical clear outer edges3-6px. Contours are image-space measurements, not reconstructed mesh sections.

Internal neck, hood rim, sleeve seams and pocket corners are manual polylines with5-10px uncertainty. They trace readable boundaries, not inferred hidden geometry. Hood ridge and reference turned rim may not be identical topology. Source images plus contour-internal.jpg make these picks reviewable.

width-profile.csv samples total silhouette envelope every5px. That envelope can contain arms, hands or pockets and must not be called torso width. sleeve-width-profile.csv separately measures left sleeve outer edge to shadow-defined inner seam at same body rows and normalized shoulder-to-pre-cuff positions. Shoulder y540, reference pre-cuff710, model730. Inner edge±10px, outer±5px; individual small deltas are uncertain.

## Findings and priority

1. Neck remains strongest: visible width roughly59px reference versus110px baseline at y470, ±4px per endpoint. Narrow neck separately from tee/zipper opening.
2. Sleeve root placement and thickness are different: at y540 widths51/53px are close, but both model edges sit about28px farther outward. This supports moving the sleeve root inward, not simply thinning it. Sleeve shape is not captured by combined envelope. Along normalized sleeve length, widths reference/model are51/53,71/59,91/64,95/76,73/70px. Reference has a middle/lower bulge followed by gathering; model widens gradually and gathers later. The end widths73/70px are close but occur20px lower in the model. Internal lines are schematic shadow-defined guides, not accurate seam-curvature measurements; hood shadow boundaries do not prove thickness. Because shadow seam uncertainty is large, use the repeated profile shape rather than prescribe an exact percentage. Model cuffs sit about14px lower and fingertips29px lower.
3. Lower trousers are narrower against the newly adopted reference, approximately384 versus354px around y940; larger than typical combined endpoint error. The hem width remains essentially the same. Additions should target lower-leg cloth shape, not global body inflation.
4. Hood needs a broad sloping cloth surface and clear turned rim. Current shoulder ridge is narrow and blended. Manual fold traces show where the visible contour turns, but do not establish a precise hidden hood volume.
5. Pouch footprint begins lower and reads as slash openings/small panels. Cargo pocket middle corners are broadly aligned; thickness and shelf-like profile differ more than placement. Do not move all pockets based on tiny corner differences.
6. Hair width, cheek width and sole widths are relatively close. Hair's broad planar clumps, simplified hand shape, shoe canvas/laces and material warmth remain separate likeness problems.

## Landmarks and shoes

Vertical landmarks from the adopted-front audit are included in audit.json with uncertainty: chin~460 both; neck bottom485/495; hem760/774; cuff744/758; handtip822/851; crotch~840/846; ankle opening~997/998; sole top~1040/1027 and bottom1075 both. Approx exposed sole height35/48px is NOT proof of a geometric thickness correction: reference pitch shows more shoe top, model zero-pitch orthographic.

## Side depth

side-depth-context.jpg shows baseline front/side evidence carried from exact c51bdd and its original three-quarter comparison. The original three-quarter concept is a generated/inferred depiction of hidden depth and has a different arm pose and unknown camera. Side model shows boxy rear hem and thick cargo ledges, useful for diagnosis, but no exact chest/hood/trouser depth ratio can be measured against that image. No fabricated side-reference measurements.

## Rendering

Model and reference differ in skin warmth, cloth darkness and shading. These cannot be attributed entirely to geometry. Outer contours and internal fold shapes are the geometry evidence; color differences require separate material/lighting review. No width percentage claims or old-reference measurements were reused.
