# Whole-body review against adopted front

This replaces old-front measurement assumptions. Source is reference-front-v7/front-arms-down.png versus exact c51bdd baseline. Uniform crown-to-sole1027px fit only, shoe midpoint centered; no independent XY scaling. Reference manual anchors34..1430 map to48..1075. Model camera orthographic front, zero pitch. Reference camera is generated and not calibrated. No neck candidate is included.

## Priorities

1. **Neck and shoulder transition.** Visible neck width59px versus110px at y470 (endpoint uncertainty±4px), consistent with adjacent rows. Neck opening is much wider; white tee opening is comparatively close85/92px. Do not halve the full collar V. Reference has a broad sloping hood panel and turned-down shoulder lip; model has a narrow ridge blended into sleeve. Outer hood width alone is not reliable because the model lacks a separately readable boundary.
2. **Sleeve shape and cuff/hand placement.** Upper sleeve envelope361/369px is close; lower left sleeve96/75px suggests insufficient balloon volume, but endpoint uncertainty±8px makes a precise correction unjustified. Reference bulges before gathering into cuffs; model hangs straighter. Cuff bottom y744/758 and lowest hand y822/851: model hands hang visibly lower. Correct garment gathering and cuff placement first; do not automatically shorten arm bones. Reference hands are curved, model fingers remain slab-like.
3. **Cargo trousers and pocket shape.** New reference calf envelope384/354px at y940 differs beyond combined±5px endpoint uncertainty. Thigh351/338px is a smaller difference. More lower-leg cloth volume and angular folds are supported by this new reference; the old derivative target355px must not be reused. Pocket stack already occupies broadly similar height bands, but model pockets form thick shelf-like ledges, while reference pockets are flatter broad cloth panels with beveled edges. Reference middle pockets center around y855; model around y863. These approximate placement differences are small compared with their shape mismatch. Hoodie reference pouch starts near y620 and lower edge~725; model small slash detail starts~635 with panel bottom~730, so its upper footprint and diagonal openings need reshaping, not simply darkening.
4. **Hair facets and face details.** Hair envelope519/531px and visible cheeks304/303px are close enough to avoid wholesale head scaling. Strong mismatch is coherent broad hair planes versus melted ridges, plus face/ear surface definition, not head width. Hair color and face warmth differ too, but lighting contributes.
5. **Shoes.** Sole widths109/113 and111/113px are close. Reference visible sole height~35px versus model~48px; difference is apparent screen-space thickness, not proven geometry correction. Reference shows more shoe top due to camera pitch, while model is zero-pitch orthographic, so validate camera and shoe geometry before reducing sole thickness. Laces and canvas boundaries are still simplified.

## Vertical landmarks (reference / model y)

Crown48/48; chin~460/460; exposed-neck bottom485/495; hood turned lip~525/510; hem bottom760/774; cuffs744/758; fingertips822/851; crotch split~840/846; trouser ankle opening~997/998; sole top~1040/1027; sole bottom1075/1075. Uncertainty2px for alignment,4-5px for clear hems,8-10px for shaded/occluded boundaries. Crotch/ankle are occlusion landmarks, not anatomical joint positions.

Hem width267/268px is essentially identical. Moving every body part wider or shorter would erase already-close proportions. Prioritize neck, hood drape, sleeve gathering, and lower trouser volume individually.

## Rendering versus geometry

Reference warmer skin, darker charcoal cloth and coherent faceting are not explained by width changes. Model lighting, albedo, normals and reference lighting all contribute. Broad silhouette/landmark differences above are shape evidence; color alone is not.

Artifacts: whole-body-widths.jpg; whole-body-landmarks.jpg; whole-body-overlay.jpg (50% model over reference); whole-body-measurements.json. Values are approximate manual image picks except model outer alpha spans. Uncertainty applies per endpoint; small differences within combined uncertainty do not justify rescaling. No model edits or deployment performed.
