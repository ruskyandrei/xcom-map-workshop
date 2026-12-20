# EXP-210 · A New map plays the chosen background sound

20 December 2026 · LWR 3.00.01 · two hidden lab3 runs · [F-997 and F-998](../findings-register.md)

The New map starter has an empty main sequence. An explicit sound choice now adds the Bar's
level-loaded event and its untargeted play action to the build. The action points at the selected cue.
The older [EXP-94](EXP-94-background-sound-and-clear.md) tested changing a sound on a game map.
This check asks whether a new action works on a map that started with none.

## Setup

Both quick builds used the same flat 54 by 54 by 12 independent Abduction map, `ForestRun`, with
the Forest bed from Deep Woods. Each run used the package's own map and landing records and
the test squad with saving enabled. The test slot and map packs stayed untouched.
After each run the temporary packages were removed and both original configuration files
verified by hash. The hidden runner restored the profile and saves.

## Playback near and far

In the first build the action had a volume of 150%. The package held the new event and play action
in its main sequence, with the latter pointing at `SoundAmbience-NorthAmerica.ForestAmbienceCue`.
On turn one `ListWaves` showed ForestAmbience owned by the tactical sound manager at both
(720, -336, 67) and (2300, 2700, 67), with the camera 400 units away. No traffic or paper from
the template played. The wave was present again after loading the quicksave. The new sound
manager's audio component named the chosen Forest cue.

The running action's `PlaySound` read None and its `VolumeMultiplier` read 1.5. The active
component's multiplier was 1. The game script explains the difference.
`XComTacticalSoundInfo_Names.FindKismetOverlayAmbience` takes the cue from a sound action
directly linked to the load event and clears that reference. It does not take the action's volume.

## A private cue at 20%

The second build applied the requested multiplier to a private cue under the play action.
The package kept the original cue and its gain of 1.75. Both cues pointed to the same looping
node, export 1346, and the same Forest wave. The private gain was 0.35.

On turn one and after the quicksave loaded, `getall AudioComponent SoundCue` identified
`MapWorkshopBackground` on the active tactical sound manager. `getall SoundCue VolumeMultiplier`
showed 0.35 for that cue and 1.75 for the original both times. The game's active sound display
paired the private cue with ForestAmbience after the load.

**Result.** The selected bed played and survived both reloads. The second run confirmed the
requested 20% setting on the playing cue and an unchanged original. `ListWaves` reported 0.60
for the Forest wave in both runs. The hidden game was muted, so these checks do not establish
the audible difference between the settings.
