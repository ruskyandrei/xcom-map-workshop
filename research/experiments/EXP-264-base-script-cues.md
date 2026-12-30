# EXP-264 · Script cue translation through a saved map

30 December 2026 · LWR 3.00.02 · F-1078

## Question

Can a generator keep a persistent level's discovery points and trigger
brushes with moved scenery through a project save, a lighting bake and
compression? [EXP-262](EXP-262-alien-base-discoveries.md) tested the
translation in a separate copy of a built package.

## Procedure

1. Prepare a retained variant of `AlienBase01` with the original triggers.
   List the named actors with `mapmaker cues <key> --json`. Keep the source
   digest, export index, direct script links, location, turn and bounds.
2. Move each discovered fixture and its linked pieces, effects and sounds.
   Give the corresponding `d.move_cue` records the same displacement.
   Leave the entrance, six PointInSpace actors, gates and beacon alone.
   Preview the saved destinations. Open a disposable copy in the editor,
   change an unrelated prop, save, open again and use Save As.
3. Compile the variant and compare a quick build and a full bake using
   `mapmaker cues <key> --built --json`. Read the built actor array and
   compare direct references, brush exports and bounds to the source.
   In a separate temporary package, translate one member of each supported
   class and check every other cue.
4. Check the original mission separately. The trial variant kept the
   patches at the fixed gates using the same record treatment as EXP-262.
   The cue command does not infer group membership, add patch levels,
   move visible props or simulate a battle.

## Observations

The original contains 44 trigger volumes, eight sight points and six
PointInSpace actors. The project translated 30 volumes and seven sight
points. All 37 had direct script references. The final bake retained
their export indices, rotations, actor classes, direct references and
the original brush models' bytes. The largest coordinate difference
from the requested location was 0.000123 game units or less.

A second, independent package read counted all 34 collectibles, 872
original sequence members, 45 remote events and 73 action targets.
The visible objects that were cloned by the scenery pass were checked
separately from the 37 in-place translations.

The first page round trip kept every cue, but dropped five other
deletions. Those actors had only hidden components. The restoration
pass excluded every component from an ordinary Delete and never kept
the original record. Carrying the record when no component can accept
it preserved all 1,017 original overrides in both copies. A second
fixture retained malformed records for the compiler to diagnose.

These checks establish persistence and the named properties. A fresh
battle is still needed for the timing and framing of each discovery,
damage, one-shot events and the outcome of the mission.
