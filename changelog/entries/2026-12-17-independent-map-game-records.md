### Independent map identity in Compile and Build

Added a [shared mission planner](../../tools/viewer/map_identity.py). An author can choose an
independent family and optional title for ordinary rotating Abduction, Terror, Data recovery
and Covert extraction records. The family follows the allocated output name. The planner keeps
the game’s suffix and gives distinct records stable labels. It explains blocked cases by mission.
The original Variant workflow is still the default for existing projects.

[Compile](../../tools/editor/compiler.py) validates schema 21 and checks an opt-in project's
selection against its [actual mission records](../../tools/editor/mission_edits.py).
[Build](../../tools/editor/build.py) can publish an identity-only edit, restores a New map
source when necessary, checks for changed records or a conflicting game display, and records
the policy and resolved lines in its manifest and notes. Independent projects default to no
borrowed picture and no MiniMods suggestions. The source, landing lines and streams remain
available. A New map needs independent identity and its starting Abduction mission.

The page and agent settings preview use the same planner. An agent can inspect the report
through `mapmaker compile <key>` and compare `mapIdentity`, `config.identity` and
`config.maps` after `mapmaker build <key> --quick`. The
[identity checks](../../tools/editor/tests/test_identity_compatibility.py) cover both spellings
of the first campaign mission, blocked and added missions, stale input, aliases, temporary Play
names and pack reading. The [Build tests](../../tools/editor/tests/test_build.py) also check
identity-only output.

Ran the targeted compiler, Build, mission identity and stream suites, the repository checks and
changelog gathering. Compared isolated LWR Office Paper builds with identical mission selections.
The Variant and Independent map and intro packages matched byte for byte. The independent lines
retained five landing zones and re-exported with both selected names. No game was started.
Plain Enemy Within was checked with synthetic data. Actual campaign play and engine display
limits remain unverified. UFO, bomb, scripted and by-name missions remain available as variants.
