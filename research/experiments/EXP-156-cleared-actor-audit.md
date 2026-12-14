# EXP-156 · Mission scripts after clearing a level

14 December 2026 · [F-399](../findings-register.md) · Follow-up to
[the Frostbite Cove save crash](EXP-155-frostbite-reload.md)

## What the scan counted

For each main map package, compare the persistent level's [actor list](../../tools/bake/native_copy.py)
with the direct object properties and reference lists found by
[kismet_walk](../../tools/viewer/scene_metadata.py). Count each reference to an absent actor
that was placed in the source level. This excludes templates that were never placed. Multiple
actions can name one actor. A reference is a reason to inspect the script. It does not prove
that the action ever runs or causes a crash.

Read the 13 existing Workshop builds and, separately, all eight installed LWRExtended v4 maps.
Quick Build copies of the current saved projects in an isolated output folder and repeat the
scan on the final packages. Check the project SHA-256 in each new manifest against the saved
file. The two existing Snow Outpost builds were one revision behind the corresponding projects.
No sequence objects were unreadable in these scans. For actors still placed, compare each source
reference by sequence object, actor and property, including repeats. All 188 survived in the
rebuilt levels.

| Main map | Existing build revision | Existing links | v4 links | Rebuilt revision | Links left |
| --- | ---: | ---: | ---: | ---: | ---: |
| Atrium Mall | 43 | 0 | 0 | 43 | 0 |
| Forest Railway | 25 | 0 | 0 | 25 | 0 |
| Forest Railway Crash | 17 | 0 | 0 | 17 | 0 |
| Frostbite Cove | 38 | 106 | 106 | 38 | 0 |
| Lantern Market | 15 | 4 | — | 15 | 0 |
| New Farm Map Complete | 23 | 56 | 56 | 23 | 0 |
| Red Cut Quarry | 6 | 25 | — | 6 | 0 |
| Red Cut Quarry Crash | 5 | 25 | — | 5 | 0 |
| Snow Outpost | 15 | 3 | 3 | 16 | 0 |
| Snow Outpost Crash | 17 | 3 | 3 | 18 | 0 |
| Test EXALT Fast Food | 5 | 0 | — | 5 | 0 |
| Waterworks | 17 | 22 | — | 17 | 0 |
| Whiteout Office Park | 26 | 0 | 0 | 26 | 0 |

The existing builds contained 244 stale references across eight maps. The v4 pack contained
168 across four maps. Only Frostbite Cove had the 26 visibility links to 12 removed movable
decals implicated in EXP-155. Both Quarry variants and Waterworks also had visibility actions
using object lists with removed targets. Two of Waterworks' stale references appeared only
when the reader checked individual entries in a mixed object list.

## In-game check and limits

In the isolated LWR 3.00.00 test installation, replace just the v4 Frostbite Cove map with
the new Quick Build. Keep the pack's intro and map lines. Load a copy of the same turn-seven
abduction save. Repeat with a full lighting bake of revision 38. Both builds passed
`XGBattle_SP.PostLoadSaveGame`, reached the tactical HUD and changed the selected soldier on
each of two Tab presses. Both save copies matched the original byte for byte. The final baked
package also had zero stale references.

The other maps were checked offline. This scan covers the persistent level, excluding separate
mission streams, intro files and runtime script lookups by name. The first pass used separate
output folders. The narrower v4 repair from EXP-155 retains the original baked lighting.

## Full builds after the merge

The editor's build queue rebuilt the 12 projects above other than Test EXALT Fast Food at the
listed rebuilt revisions. All 12 completed with lighting baked. Each manifest matched the queue
attempt, the saved project's SHA-256 and its source map. All 26 output file hashes matched.
The final main packages had zero stale links and preserved all 149 references to actors still
placed. The excluded test project accounts for the other 39 in the initial scan.

Repeated the same save test with the exact Frostbite Cove UPK from the queue. Both soldier
switches worked and the save stayed byte-identical. The EXALT test build kept its earlier
build ID. The installed pack was left unchanged.
