### Switch off lights, holograms and ambient sounds when a prop breaks

[Break together](../../tools/viewer/web/groups.js) now accepts one breakable prop and
direct lights, emitters or sounds on a map or in a prefab. [The compiler](../../tools/editor/group_edits.py)
reports the actions and any skipped items. [The clipboard](../../tools/viewer/web/clipboard.js)
and [prefab capture](../../tools/viewer/web/prefab_place.js) bring an independently
controlled stock lamp along with its prop.

[Staging](../../tools/bake/transplant.py) preserves donor identities.
[The copy writer](../../tools/bake/break_links.py) reconnects destruction actions
to the placed companions and detaches unmatched references, including on the same map.
[Native actions](../../tools/bake/break_actions.py) stop particles and audio.
[Live lights](../../tools/bake/live_lights.py) illuminate nearby receivers until
destruction. [The light reader](../../tools/viewer/lights.py) recognises switchable
points. Removed KB-234 and KB-235 from [known bugs](../../KNOWN-BUGS.md).

Agents can find `together=True` with `mapmaker api group` and in the
[installed skill](../../tools/mapmaking/skill/references/light-weather.md).
Check `groups[].breakEffects` and `group-effect-skipped` with
`mapmaker compile <key> --json`. [Map and prefab API tests](../../tools/mapmaking/tests/test_map_doc.py)
check both routes. The [guide](../../tools/release/guide/guide.html#groups-mixed)
covers the controls and lighting build.

Independent UI review covered map and prefab selection, keyboard and pointer toggles,
undo, reopening, skipped items, narrow layouts, guide, light labels, and the Game
look with a real bake and scratch manifest. Rechecked a clearer mission warning
and fixed group loss on reselect and prefab capture. Copying a car twice, including
across maps, kept each body, glass and headlight together. The Police Station
destination used an older prepared export.

Checked targeted bake, compiler, viewer, JavaScript, mapmaking, release and repository
tests and the quick and baked `bar-effects` regression input. In the
[lab battle](../../research/experiments/EXP-271-group-switches.md) the copied core,
hologram, ATM, point and spot pools and sound loops shut down independently of
their sources and stayed off after a save and reload. A separate full bake checked an original static lamp.
A full lighting build removes an old static lamp's baked contribution.
The new live masks provide no wall occlusion. Mission sequences and lens flares
remain separate. Battle verification covered LWR 3.
