---
name: map-review
description: "Review an existing XCOM Map Workshop map for believable placement, room use, cover, movement, sight lines, missions and atmosphere. Use when the user asks for a map design or playability review, requests a review and fixes, or accepts the optional review at handoff. Never start on map completion alone."
---

# Review an XCOM map

Start only on request. **Report findings by default.** Carry through repairs when requested. An offer, a
routine build, a cover check and the `mapmaker review <key>` comparison do not start this process.

- When limited to **supplied evidence**, stay within those files. Skip workspace operations, builds and game
  tests. A picture can suggest a blockage but cannot prove a missing link or a shield.
- For a **focused review** of a room, mission or view, use only the relevant checks. Give brief findings,
  locations, suggested fixes and evidence limits. Skip unrelated report sections and playtest plans.
- For a **full review** follow the passes below, then check the findings from a second perspective.

## Establish what the player should experience

1. Read the brief and, when using a workspace, its `AGENTS.md` and relevant `LESSONS.md`. Identify the intended game,
   revision, missions, landings, critical routes and deliberate exceptions. Preserve the author's style, tactical
   trade-offs and special movement options. Turn the brief into testable expectations before counting props.
2. Use the [field checks](references/field-checks.md) for commands, an example route test and how to read the
   results. Establish which save is current. Keep a baseline including the build ID, warnings and camera views.
   Never run a generator over an editor project.
3. For a full pass, track each landing, floor, room, exterior lane, vertical connection and objective by mission.
   Mark which you actually inspected. Reuse current evidence. Distinguish absent inputs, stale builds, skipped
   checks and confirmed failures. Go on with independent checks if one cannot run.

## Walk the map in passes

**Read the place first.** From the arrival view, trace how people, vehicles and supplies would move. Compare
the actual meshes with game examples at player scale. For each suspect piece ask who uses it, how it got
there, what supports it and whether it belongs in that weather. Check facing, clearance, clipping and repetition.
A tall electronics rack outdoors might actually be a sealed enclosure. Inspect it before proposing a swap.
Prefer a plausible replacement with the same useful shield and footprint, or move it to a working area.

**Give rooms a purpose.** Inspect roof-off and eye-level views. Identify a job for each room and one or two
groups that explain it, such as a workbench with tools against a service wall. Preserve space to use the bench.
Keep windows, doors, aisles, firing positions and both ends of stairs and ladders clear. Leave purposeful
empty space. Treat flat roofs as potential destinations even without a ladder. Check footing and cover for
flyers or grapples separately from the walking network.

**Follow the squad.** From each start test a protected first move, a faster exposed choice, flanks, access
to objectives and the return trip. Walk every lane of wide openings and the steps beyond them both ways.
Check along both sides of buildings, behind props and through choke points with one ally in the way.
Check each climb and descent directly. Distinguish a purposeful choke point from a prop that strands units
or forces an unintended detour.

**Fight from each side.** Check actual high and low shields, their direction, leans, vaults, firing angles
and exposure between stops. Test windows and solid walls, opposing corners, long lanes, slopes and stacked
floors in both directions, with a clear and a blocked control. A piece can give cover while blocking the route
it should protect. Compare useful positions against real threats before recommending more cover.

**Play out each supported mission.** Check insertion clearance and camera room, enemy starts, objectives,
reinforcements and extraction. Account for occupants and devices that can close an otherwise usable lane. For
example, check civilian rescue access in Terror, canister approaches in Abduction, and separated encoder and
transmitter approaches, array distribution and operative routes where EXALT calls for them. Check floors above
and below each device. Apply counts and spacing from this map's brief and mission rules.

**Look and listen.** Rotate the camera and cut through each storey. Check what remains visible, floating props,
cursor headroom and upper floors hiding lower routes. Inspect distant and unlit areas after baking. Check
environmental effects against their source, scale and direction, including shelter and contact with surfaces.
Reserve moving cutaways, unseen versus scouted terrain, sound, weather timing and dynamic mission behaviour for
battle evidence.

## Challenge the findings and close the loop

- For a full review, where available and permitted, give a separate reviewer agent the brief, baseline and views
  without leading conclusions. Ask for exact locations, missed alternatives and evidence against each concern.
  Keep that review read-only. Otherwise take a second pass from the opposing approach. Reproduce findings,
  resolve disagreements with evidence and inspect every repeated instance of a faulty piece.
- For authorised fixes, follow `map-making` for the workspace copy, change lists, permissions and transfer.
  Preserve hand edits. Fix the smallest cause, rebuild and compare the same views, lanes, directions and
  missions. Recheck adjoining rooms, floor cuts, return routes and the rest of the map for regressions.
  Revalidate the final baked attempt if lighting matters. Keep the user's existing approval in scope.
  A review alone never authorises editing, publishing or launching a game.
- In an installed workspace the user controls Play. Give a short, reproducible battle checklist for remaining
  uncertainties. In a development checkout with an authorised, available `game-test` setup, use its isolated
  lab procedure for questions that need a battle. Keep one runner separate from the reviewer. Verify the
  actual build, mission, run evidence and restoration yourself. Protect the player's game, installation and saves.

## Hand back a decision

Lead with what most affects play. Group findings by **blocked play**, **tactical or visual problems** and
**optional polish**. For each give the mission, location or tile, expected and observed behaviour, impact,
evidence and smallest useful fix. Label predictions and visual judgements. Include a positive finding worth
preserving. If nothing failed, say what the checks covered.

In a full review name the project, revision and build. Report checks run versus planned, link the most useful
views and list remaining unknowns. For changes, show the matching before and after results, including any
trade-off. Distinguish a workspace copy, an editor save and a battle observation. End with any specific
playtest still needed. Do not offer another review of the same handoff.
