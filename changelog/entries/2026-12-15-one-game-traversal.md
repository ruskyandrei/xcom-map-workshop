### Update the Game world once per draw

[The post chain](../../tools/viewer/web/post_chain.js) shares one world traversal between pieces,
soft particles and helpers, updating the inserted copy plane explicitly. The renderer and scene
settings are restored even if a pass throws. Neutral rendering is unchanged.

[The probe](../../tools/viewer/perf_probe.py) with `--verify-game` counted one traversal instead of
three. The starting version leaked the target on interruption. The new one passed both interruptions.
At 1600 × 1000 the helper-free pixels used for captures matched on all three maps, as did helpers
on Barrens and Slaughterhouse. Bar's helper pass varied even across repeated controls on the starting
commit (up to four channel levels), with the same range after the change. Installed `mapmaker shots
sides <key> --look game` uses the same renderer. No default quality settings changed.
