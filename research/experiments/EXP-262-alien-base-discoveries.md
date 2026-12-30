# EXP-262 · Moving a discovery in an Alien Base assault

30 December 2026 · Workshop 1.0.1 · LWR 3.00.02 · F-1076

## Question

Can a different layout keep the narrative cues and destruction behaviour
of the original mission? [EXP-260](EXP-260-alien-base-variants.md) kept the
original discovery objects in place. This trial moved sets of them in a
private variant of `AlienBase01`.

## Method

Use the same source package for inspection and building. Suffix numbers
below identify objects only in that source. Keep the entrance, landing,
stasis actors, beacon, six door poses and both stock patch streams. A
partial Pieces clear removes old path blockers. It also makes the normal
build omit patch streams. In the experiment the two patch entries were
retained at their original offsets in slots 1 and 5, alongside the
variant's own introduction in slot 0. Reusing an old patch at an edited
door could put its hidden blockers in the wrong place.

1. Starting at each collectible or console, record the event names and
   direct action targets. Follow those references, including hidden
   breakable senders, into the physical assembly. Preserve each member's
   displacement from the group's anchor. Keep the orientation fixed.
2. Use ordinary project moves for the meshes, sounds, emitters and local
   lights. Check the surviving actor and its actions in the built package.
   An actor can be replaced by a clone during the build. Seeing its old
   name in the export table does not mean two actors are live.
3. On a separate copy of that build, translate only the matching base
   `TriggerVolume` and `XComSquadVisiblePoint` actors in place. Check their
   classes, prior poses, brush bounds, sequence references and attachment
   state. This is a private experiment outside the installed map commands.
4. Compare the original sequence nodes and their references before and
   after that step. With [ambient motion](EXP-261-ambient-marine-motion.md)
   present, check the additions separately. Compare the tactical arrays,
   movement graph and named streaming entries, then play that exact copy.

The numbers on the trigger, display and event can differ. In this source,
two destructibles share the event ending in 022. One sender at another
console drives a nearby emitter directly and also sends 020 to a second
display. Matching by the closest name would split a set.

## Battle evidence

- **bw-pilot01.** Moved surgery table 2 with sight point 3, emitter 51
  and sound 6. The squad passed door 3. At 239.01 seconds the game
  reported `AlienExperimentsSighted` and played the discovery over comms.
  Both waves finished and control stayed with the squad. Ordinary
  movement orders with action resets crossed the optional shelf in both
  directions and also passed on the lower deck.
- **The same pilot.** A relocated display used volume 19. A diagnostic
  explosion removed its projection and left the neighbouring display on.
  At the same soldier position the cover value fell from 30 to zero.
  The saved tile gained three outgoing links across the wreck. After
  reloading, the wreck, lost cover and six soldier locations persisted.
  The touch counter rose during the blast. The approach alone did not
  establish that walking triggered it.
- **bw-sea01.** The larger layout translated 30 volumes and seven sight
  points. After a diagnostic setup, an ordinary move on the storage
  approach triggered `AlienFoodSighted` at 676.54 seconds. The tanks were
  visible from the approach and the camera stayed on the soldier.
- **bw-glow01.** A lit build restored the six soldiers, action counts and
  six real pod records on reload. Two entrance stand-ins received
  different actor numbers. Comparing raw unit suffixes alone would have
  reported a deployment change. The 47 moving parts still moved after
  loading, including changes to all 22 fish tails relative to their bodies.

On both larger builds, package inspection retained all 34 collectibles,
44 trigger volumes, eight sight points, 872 original sequence members,
45 remote-event properties and 73 direct action targets. Nine tactical
stores were byte-identical across the late edit. The lab inventories
matched before and after each session.

## Limits

These runs check the two observed discovery lines, one display's damage
and tactical reload. The old pilot positions were clear in tile data,
but no soldier visited both old positions. Individual display triggers,
all damage-before-sight branches and campaign rewards need separate
observations. The installed editor does not reproduce the late edits.
