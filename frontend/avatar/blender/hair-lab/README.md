# Hair approach comparison lab

Kevin rejected version10. Version9 is restored as the actual default geometry.
The rejected version10 is retained as a separate authored hairstyle.
Three independent approaches were tested and retained as explicitly experimental
choices, rather than claiming that any one is a likeness winner:

- Sculpted shell: one connected volume with integrated fringe/ridges. Gap-free,
  but cap-like and missing the reference's overlapping clumps.
- Curve clumps: rounded 3D Bezier locks on the V9 cap/rear coverage. More volume,
  but separate-looking locks, cap band and canopy gap remain.
- Reshaped V9: existing topology with cross-section sculpting and slimmer temples.
  Preserves the prior structure, including its cap band and canopy gap.

Each approach's build/verification/rejected-trial details are in its directory.
No paid model services were used. Reference views and camera registration remain
unchanged. Agents rendered front and three-quarter views and inspected the results.

combine.py appends each isolated hair mesh as a new variant on the original skin
and node transform. It remaps accessor/bufferView references and preserves the
entire V9 binary prefix, including original hair, outfit, palette, rig and clips.
The rejectedV10 target fits are retained. New-topology Shell/Curves have no hat
morphs, so mk_hat_fallback selects fittedV9 hair under hats with a visible notice.
Removing a hat returns to the selected experiment. The saved preference remains
that experiment. Other styles preserve their authored hat morph behavior.

Published version12 revision4cbd285bf293469d9cc7bfb39d874afa, SHA256
784b211c777bcad713a02ee5f5c1f99ad88442935fa17dd60de44b796d069287.
Restoration was first published as version11, ca7ce47c6eb447dd9c80329500931eb9.
Current model URL: /avatar/claude/codex/.

Validation: actual GLTFLoader parse, each hairstyle isolated correctly, default
V9 selection, all five real clips preserved, hat fallback and restoration tested.
Live browser checked all six quick buttons and Customize entries, camera retained
when switching, and 390x844 layout fits one screen. Default left at V9 original.

## Front and three-quarter comparison, then fresh construction tests

Aligned head overlays for every approach are now at
/avatar/claude/codex/compare/hair-lab/, linked directly from the viewer.
Opacity/reveal/side-by-side controls preserve the identical pixel crop, cameras
and body registration. No per-style head fit or image warping is performed.
Manual clump guides have about12px uncertainty. The original five-way visual
review chose ReshapedV9 narrowly overV9, especially in three-quarter view.

Refine worker then rounded its main-sweep lower belly and closed a visible
canopy hole. Independent alpha review found44 interior transparent pixels in
three-quarter reduced to0, with0 changed exterior silhouette pixels there and
1 in front. This is a local improvement, not a complete hair likeness score.
It was published as version13, ada4ad19352848918158172c2f68d477.

Kevin then requested a genuine from-scratch experiment. Two fresh methods were
built, rendered and independently reviewed, with all rendered hair geometry new:

- Reference traced: fresh scalp plus reference polygon clumps, using calibrated
  dual-view affine projection. Calibrating the projection to0.00013px does not
  mean the hairstyle fits that accurately. Skull coverage and occlusion leave
  the main clump's three-quarter construction-boundary residual around44px.
  Cap-like crown, puffy fringe and tab-like flares remain.
- Two-view volume: intersection of signed-distance silhouette prisms, followed
  by smooth volume extraction. The first4 paths were partial dominant guides;
  the final experiment includes11 traced groups plus a fresh rear shell.
  The main clump has a roughly4px isolated projection-boundary error, but this
  excludes head/clump occlusion and does not establish a coherent visible style.
  Detached fringe roots, bare forehead and blunt cap transitions remain.

Neither fresh experiment beat Improvedreshape. The visible-surface structure
and coherent roots matter in addition to projected construction outlines.
The two methods remain selectable experiments, without replacing V9 default.
All hats for the fresh-topology methods use the existing declared V9 fallback.
The thought-through alternatives also include connected-volume sculpting with
remeshing, and image-to-3D followed by manual cleanup. Those new production
pipelines were not executed in this pass; no paid generation was used.

Method background:
https://ieeexplore.ieee.org/abstract/document/273735/authors
https://docs.blender.org/manual/en/4.5/modeling/meshes/retopology.html

Final combined viewer version14:9ff53050fb2041ceb892ad04f276d870,
SHA2563147f3aeccefbc6179962d8b5038efb80ffb9581776e5b94774b91c37373ef57.
V9 remains the actual default. check-hair-lab.mjs parses the actual combinedGLB
and checks every style isolation, hat fallback/restoration, default and5clips.
Live buttons, opacity/reveal endpoints and390x844phone layout were verified.

## Extracted original Codex v22 hair

Version15 adds Codex v22 hair, extracted from the original /avatar/codex/ GLB
and fitted to the current head. Source and verification live in codex-v22/.
Broad locks/cap/nape are retained, with four disconnected segmentation islands
removed and source charcoal replacing contaminated atlas skin flecks. Minor
connected fringe/temple/nape seams remain. Independent review approves an
optional extracted style, not a reference-likeness winner. V9 stays default.

Combined revision18d7759b762d4cd19c5dee67ec7745d4, SHA256
21af29234a8cd1969f930bc2391bcff061cab8d8e88040c9c2b0ebd8d108fe2c.
All earlier model binary data remains exact; all11authored hair styles isolate
and restore after hats, all5clips remain. Live front/three/back and Wave checked.
The ninth front/three comparison retains the frozen crop and registration.
Desktop1280x720 and mobile390x844 controls fit without page scrolling.

## Second method round

Version16 adds Connected sculpt, Layered locks and Cleaned v22. Their independent
builds, trials and provenance are in connected/, layered/ and codex-clean/.
Connected is an actual closed voxel-united volume, not the earlier radialShell.
Cleaned v22 welds/smooths source boundaries without remeshing. Its side-fringe
removal trial made gaps and was rejected; retained trial1keeps both primitives.
Layered locks uses broad polygon leaves and remains flatter/caplike, with low
fringe. Independent review retains it explicitly as an experiment. Top darkseam
is shading, not a transparenthole. No method is claimed to fully match refs.

Combined revision12b442af75d64d5fa0c8e6a3ffda361d, SHA256
45b6d62268314c88f65584d14ed6904cfbb3bf3b5c21efa8236327eb6b43807d.
27,311,856bytes, all earlierbinarydata exact, V9default retained. Actual
GLTFLoader/customizer check passes all14authored hairchoices, hatfallback and
5clips. Live all3newbuttons and Wave/Idle tested. Desktop1280x720 and
phone390x844controls fit onscreen. New fixed front/three overlays are added
to the same hair-lab page, whose image-only default now opens Connected sculpt.

## Thickened Layered locks and face-fragment cleanup

Kevin preferred Layered locks and asked for actual chunks rather than sheets.
Volume locks preserves those explicit front outlines/order but uses eight closed
convex lock volumes, roundedsharedrims and cappedcenters. First polefan winding
was inconsistent and made blackcenter marks; corrected before publication.
Each chunk verifies zero boundary/nonmanifold/orientationconflict edges.

Selective retainedsource cleanup removes132triangles of disconnected clipping
debris, fixing floating cheekpatches. Main sidebands remain. A thin farsideband
edge, rough ear/nape and crownsupport seam are inherited limitations. Fiveviews
(front,three,back,opposite25,side90) independently reviewed with scopedapproval.
Source is layered-volume/, helper and diagnosis layered-seams/. Original layered
style remains selectable for before/after. Face/body/rig and fiveclips exact.

Version17 revision30b88f0db2444204896403fdb31f6963, SHA256
9ec10ea2a6cb3172d6603c2c647c84cab62088990467e2f4b779f12ba3b66e8c.
All15authoredhairchoices and hatfallback restore pass actualGLTFLoader check.
Live original/new switch, Wave/Idle, thirteen-wayoverlays and390x844controls
verified. Viewerreleasehair-volume-1, V9actualdefault retained.
