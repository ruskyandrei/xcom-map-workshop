# EXP-108: a built map with the bytes and lighting texels nothing reads set to zero

Date: 29 November 2026. Status: **played: passed** ([F-274](../findings-register.md)). Played unattended in the LWR
2.x lab copy by the game-test skill, named with `--game lab`.

## The question

The compressed builds plan's stages S5 and S7 zero, before the Build's compress pass, the bytes no export and no
table covers (old tables and old copies of objects a stage wrote again) and the texels of the map's lighting textures
that no record reads (outside every reader's rectangle and a ring round it, in every mip). Offline every export and
table is the same bytes and every reader's rectangle and ring the same texels. What only the game can show: does
anything in it read what was zeroed? The map would fail to load or to save and load if a table or an object lay in
the zeroed bytes; a copy's edge, a piece on a relit sheet or a base piece beside a deleted one would show a dark seam
or patch if a record read past what was kept; a far view, which reads the lower mips, would show it there.

## The maps

The ParkingLot project of [EXP-107](EXP-107-compressed-built-map.md), built again by the same code with every stage:
- **C**: the map 77.4 MB as written, 33.1 MB after the pass (35.2 MB of the two packages written with what nothing
  reads at zero; 276 lighting textures with texels zeroed, 82 left whole because another object may name them);
- the baselines: EXP-107's B (`--no-compress`, nothing zeroed) for the three views of that experiment, and a new run
  **D** of EXP-107's A (compressed, nothing zeroed) for the close and far shots.

Each staged in the lab copy's test slot by `tools/lab/lab_install.py` and opened bare (`--map ParkingLot`).

## Runs

1. **C** (`--saving`), out folder `<lab>\hidden-runs\exp108-c-zeroed`. Turn 1, no crash, nothing in `Launch.log`
   about the package. With the fog lifted:
   - EXP-107's three views (the relit middle, the copy by the pavement at (408, -1512), the police car of
     URB_PoliceStation at (340, 675)): each the same as B's but for the cursor and its path line (median pixel
     difference 0; 0.2% to 0.4% of the pixels differ by more than 24 levels);
   - close views (the camera pulled in four steps): the copy's edge at the pavement, the asphalt and painted lines of
     the relit middle beside a police car, a copied car's roof and door at (650, -1300): no seam, dark patch or
     garbled texel;
   - a far view of the whole car park (pulled back eight steps), the base map's buildings round it: no dark patch;
   - a quicksave (F10) and its load: "Save File Loaded", the map and its intro copy loaded again, the middle drawn
     as before.
2. **D**, out folder `<lab>\hidden-runs\exp108-d-baseline`: the same close and far shots on A. Beside C's, the plain
   ground and the pieces are the same pixels; what differs is a clump of the alien environment's grass with its dark
   patch that this run placed in the middle (absent in C's), an alien, the cursor's path line and the alien count of
   the interface (D's view of the middle: 61% of the clump's pixels differ, 1% to 7% of the plain asphalt's, by more
   than 8 levels, the cursor line among them).

## What it settles

Nothing the game reads lies in the bytes S5 zeroes (the map loads, saves and loads), and no record reads past the
rectangles and rings S7 keeps, near or far: F-274's two zeroing stages hold in the game. What it does not change is
what the game loads and holds: the textures keep their sizes (a copy's rectangles packed in place of one box,
F-273's fix, is a plan of its own).
