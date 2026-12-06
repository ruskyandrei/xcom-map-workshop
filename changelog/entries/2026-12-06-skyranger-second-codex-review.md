### The Skyranger branch's second Codex review fixed: stage 2's chain, its readback, the landing lines installs and packs write

A second Codex review (gpt-6.2-astra, extra-high effort) read the zone mission mark and stage 2's evac-volume chain.
What it found and what changed:

- **Which zones the intro tells apart** ([spawns.py](../../tools/viewer/spawns.py) and its twin
  [spawns.js](../../tools/viewer/web/spawns.js); [skyranger_edits.py](../../tools/editor/skyranger_edits.py) `chain`):
  - The box round a line's volume is two units across, not half a tile (`VOLUME_HALF`): the mutator puts the volume
    exactly where the line lays it out (EXP-131), so two zones 24 units apart no longer catch each other's volume.
  - A zone whose box holds another line zone's volume is left out, noted (`zone-flight-shared`); so is one whose box
    holds a volume plain EW keeps, now with every landing where the map has it when no zone holds one (`plain_volumes`,
    `flight_clashes`). The check reads the box as the package keeps it (three decimals, `in_box`), so a box rounded down
    onto a plain volume is caught.
  - A line kept for an EXALT kind alone gets no entry and no Flight row: Long War's mutator does not run there (F-336;
    `lands_by_line`, `NO_MUTATOR_MISSIONS`).
  - An alternate zone's flight lands behind its squad's own place (AltSpawnLoc), its box staying at the evac's
    (`zone_flight_place`, `zoneFlightPlace`).
  - A malformed zone (an id that is a list) no longer stops the compile: zones are numbered by their first valid id.
- **The landing zone panel** ([skyranger_wiring.js](../../tools/viewer/web/skyranger_wiring.js),
  [zones_wiring.js](../../tools/viewer/web/zones_wiring.js)): a zone the chain leaves out shows why in place of its
  Flight row; the flight's place follows a zone while it is dragged; the EXALT pill stands clear of a badge of three
  figures; the layer's line materials are freed when it is redrawn.
- **The chain's Kismet** ([intro_chain.py](../../tools/bake/intro_chain.py), [intro_copy.py](../../tools/bake/intro_copy.py),
  [kismet_links.py](../../tools/upk/kismet_links.py)):
  - A map whose case's Set Location saves no place in the stock intro (Street Hurricane Terror, which stage 1 fills;
    Marshlands' and Quagmire's group 0 save no turn) stopped the Build with "saves no place to clone": the chain's and
    the end's clones now write their place and turn, or add them (`set_location`).
  - A yaw any number of turns round (a saved hand yaw past 2147483647) stopped the Build in the zone 1 entry and the
    end: written as its turn, as stage 1 writes it (`turn_of`).
  - In a map pack, a map keeping the intro's own flight took the flight another map of its base had put there: its
    branch takes the stock flight (`stock_event`).
  - Read back: the end's place within a hundredth (a float kept to a hundredth no longer refused); the Get Vector
    Components read of the very vector the volume's place went to; a pack's switch of ends no longer read as a
    landing, and each of its cases followed to where the report says; a chain whose miss leads back is refused, not
    walked for ever (`intro_chains`, `intro_anchors`, `check_ends`).
- **The landing lines an install and a pack write** ([installs.py](../../tools/viewer/installs.py),
  [manager.py](../../tools/viewer/manager.py)), older than stage 2, which a moved zone or the lift made matter:
  - A newer build installed for campaigns over an earlier one of the same variant kept the earlier build's landing
    lines, so its zones never reached the game. The earlier install's lines now make way for the new build's in the
    same checked change, the ledger noting the new ones (`_campaign_zones_out`); a line edited by hand since is left,
    and then no line is added, as before. Plays under their play names are not touched.
  - A map pack exported from an install that has the variant (installed there for campaigns) carried no landing line:
    the pack asked which lines the author's install still lacked. It takes the build's own lines now
    (`installs.variant_zones`), so an author's plain EW install (no LZ file) gives the pack the project's lines too.
- Docs: [editor-contracts.md](../../research/editor-contracts.md) (the lane's chain), the guide's Skyranger part (an
  alternate zone), F-356 (the box's size).

Left as they are: a project made from an installed workshop map reads that map's lines as they are written, half a
unit high, and its own build lifts them again (half a unit a generation, nothing a player sees); Python's and
JavaScript's rounding of a flight place differ at a tie in the fourth decimal; a line kept for a council mission type
Long War's mutator skips (types 3 and 4, F-336) still gets an entry, which never plays; in a map pack, a second map
of a base with a flight of its own whose stock group 0 place saves none (Marshlands) keeps a copy of its own, as a map
whose nodes can't be made does.

Checked: the editor, viewer, upk, node, repo and full bake suites, with tests for each fix that failed before it
(the bake suite's IntroChain, the compiler's SkyrangerChain, test_manager's newer campaign build and pack lines,
test_install_recovery's stopped campaign update, the shared cases in skyranger_cases.json for spawns.py and
spawns.js); browser checks skyranger (a zone a unit from another: no Flight row, the panel says why), exalt and
api-names on a test server. Not played in the game: the chain's Kismet is the one EXP-131 played, its places and
compares as before.
