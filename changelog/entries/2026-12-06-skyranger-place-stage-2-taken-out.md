### The landing intro's flight by the zone used is taken out: the game's intro can't tell where the squad landed

The Skyranger place plan's stage 2 (the intro copy's Kismet reading where the squad stands and playing the zone's own
flight at the zone) was played in [EXP-130](../../research/experiments/EXP-130-intro-chain.md) and failed: when the
intro's event fires the squad's pawns are already in the dropship's cabin at the rig's place, so the read finds the
cabin, never a zone (F-350; F-346, which read the opposite from the code, is marked wrong). As the plan says for that
case, stage 2 stops at stage 1: every landing plays the Skyranger place's flight, the intro's ship landing at the
Skyranger.

- **Taken out:** the commit that built stage 2 is reverted whole (tools/bake/intro_chain.py, the chain and end move
  in [intro_copy.py](../../tools/bake/intro_copy.py) and [kismet_links.py](../../tools/upk/kismet_links.py), each
  zone's flight place and `flight` in [spawns.py](../../tools/viewer/spawns.py) and
  [spawns.js](../../tools/viewer/web/spawns.js), the zone panel's Flight row, the lane's `chain` and `end`, the map
  pack's branches in [manager.py](../../tools/viewer/manager.py), their tests, and its ledger entry, never released).
  The attempt is kept on the branch `skyranger-place-chain`, not merged; the findings say which nodes worked.
- **Kept from it:** a Skyranger place set west of the origin no longer stops the Build: build.py passes the place as
  one word (`--place=<x,y,z,yaw>`), which argparse takes though it starts with a minus (F-351;
  [build.py](../../tools/editor/build.py), [test_build.py](../../tools/editor/tests/test_build.py),
  [test_skyranger.py](../../tools/bake/tests/test_skyranger.py)).
- **An added mission's landing measured from the Skyranger:** the note for an added data recovery or covert
  extraction whose landing stands more than eight tiles from where the intro's dropship lands (`landing-exalt-intro`)
  measured from the map's landing 1; the intro lands at the Skyranger now, set by hand or beside zone 1, so the note
  and the zone panel's line measure from it, and name it ([stream_edits.py](../../tools/editor/stream_edits.py)
  `intro_apart`, [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) `introApart`; a map with no Skyranger place
  measures from landing 1 as before).
- **A piece on a soldier point:** the `landing-blocked` warning now says what the game does with the soldier sent
  there: put on top of it, or left in the air where the intro's Skyranger landed (F-352, seen in five of EXP-130's
  runs on a zone placed for the experiment over a trash can;
  [mission_edits.py](../../tools/editor/mission_edits.py)).
- **The release ships the eight flights:** [make_release.py](../../tools/release/make_release.py) lists
  `viewer/dropship_flights.json`, which stage 1's Skyranger panel and compiler read (never released without it).
- [ARCHITECTURE.md](../../ARCHITECTURE.md): a row for a change to a variant's landing intro.

Checked: EXP-130's eight hidden runs on the LWR v3 lab copy (runs A to H); the editor, viewer, upk, release, node, repo
and full bake suites; browser checks skyranger, api-names and exalt (the exalt check read the EXALT view off 60 ms
after Shift+T on the Police Station on a test server just started, twice; warm, it passed, under browser_smoke and
run directly). Not tried: reading where the squad landed in the map's own Kismet and handing it to the intro by remote
events. In run B's previews (`ce DS1` to `ce DS8`) flights 01 and 08 showed nothing 5 seconds in.
