# EXP-238 · Deep Woods campaign checkpoint on LWR 3.00.01

Retest [KB-27](../../KNOWN-BUGS.md) in a disposable LWR 3.00.01 campaign.
In beta 17 the campaign could crash after the tactical checkpoint began, while
LWR added UFO fog viewers. A large initial tile rebuild made that failure much
more frequent. See F-171 in the [findings register](../findings-register.md).
A direct tactical launch or an F10 save after the intro misses that timing.

## Campaign control

Use the [lab game procedure](../../tools/skills/game-test/SKILL.md) with an empty
temporary save directory. Start a new Classic campaign as in [EXP-85](EXP-85-map-pack-cards.md),
complete the opening mission and enable Autosave. The first March produced two Scouts
and a Fighter. No Raider appeared. Use the documented LWR Trap command on the second
Scout and the LWR map test selector for the Crashed Raider Deep Woods record.
Keep the resulting strategy quicksave before dispatching the squad. Launch through
Mission Control, squad selection, the Skyranger and Begin Assault. Verify the actual
level file, fresh mission type 3, checkpoint completion, fog viewers and a playable
turn. This tests the campaign timing on the requested map. Enemy composition and
mission scripting differ from the original naturally generated Raider encounter.

One early attempt stopped during game initialization, before reaching the campaign
or loading any mission. That startup failure does not match KB-27. Subsequent
game starts reached the strategy save.

## Package comparison

First verify the map's rebuild volumes. The lab copy of the pack had the same
digest as the November control with the last 55 level slots emptied. Its first
run therefore measures the pack with no map-specific rebuild work. For the large
rebuild, use a separate copy of that archive. Match the 55 existing rebuild actors
by owner and sequential suffix, verify the final 55 slots are empty, then put those
actor references back into the level list. Reopen and verify all other export data,
including the complete world container, is identical. The package's queue returns
to 13,606 tiles, the count in the original 0.7.0 case. Use the unmodified game map
as the third comparison, leaving its campaign record active without the replacement.

## Results

Elapsed log seconds use each process's own clock. The last column is the interval
from asynchronous checkpoint completion to the first addition of 76 UFO fog viewers.

| Level | Initial queued tiles | Checkpoint start | Async finish | Fog | Interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stock | 1,184 | 208.99 | 209.13 | 209.31 | 0.18 s |
| Pack with empty volume slots | 1,200 | 371.51 | 371.67 | 371.88 | 0.21 s |
| Pack with 55 restored volumes | 14,149 | 150.58 | 150.74 | 150.85 | 0.11 s |

We loaded the tactical autosave on the stock map and on the empty-slot control.
Each restored the same map, 76 viewers and nine new sight maps. The original
campaign selection for the stock run advanced about eight in-game hours while
navigating Mission Control. The same crash site and six soldiers remained.
A soldier moved one tile on stock and two tiles on the empty-slot control.
Both returned control to the squad on turn two.

The large rebuild queued 13,606 tiles before the game added its own work.
At 150.66 s LWR detected the busy save and deferred its fog update. After four
checks it added the 76 viewers. The game rebuilt nine sight maps, accepted a
change of soldier and reached turn two. We checked only the fresh start for
this case. All three runs quit normally. The lab settings, saves and original
pack matched their starting hashes after restoration.

The large case reached the original overlap and demonstrated that LWR 3.00.01
waits for the save. No Workshop change was needed. This result covers the
Deep Woods startup race and leaves an ordinary Raider with its own crew as
the remaining campaign check.
