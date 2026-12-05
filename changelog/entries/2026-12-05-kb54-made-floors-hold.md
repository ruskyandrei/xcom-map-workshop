### Known bug KB-54 taken out: a made floor broken by a rocket left a floor no one sees

The holding floors branch merges into main with its fix: a made floor or roof holds in battle by default, and one with
Breaks in battle has its keep-whole setting turned off so its holes open their tiles
([frac_walls.py](../../tools/bake/frac_walls.py) `slab_holds`; finding F-294). Both were played in
[EXP-120](../../research/experiments/EXP-120-holding-floors.md) run B on LWR v3: the holding floor took rockets from
below and above with nothing broken, and the breaking one opened every tile over its hole.
[KNOWN-BUGS.md](../../KNOWN-BUGS.md) no longer lists KB-54; the
[findings register](../../research/findings-register.md)'s F-294 says so.

Checked: on the branch as merged, the editor (538), node (64 files), repo, viewer (844; one editor-log test failed
once under the bake suite's load and passed alone three times) and full bake (1,133) suites, all OK.
