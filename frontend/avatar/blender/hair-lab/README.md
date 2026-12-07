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
