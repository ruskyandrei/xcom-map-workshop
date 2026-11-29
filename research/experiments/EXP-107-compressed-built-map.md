# EXP-107: a built map with its blocks compressed by the tools

Date: 29 November 2026. Status: **played: passed** ([F-266](../findings-register.md)). Played unattended in the LWR
2.x lab copy by the game-test skill, named with `--game lab`.

## The question

Until now every block the Build wrote into a map was a literal LZO run, which any LZO decoder reads by copying. The
compressed builds plan's last Build stage compresses those blocks with the tools' own LZO1X compressor
(`lzo1x.compress`, `package_edit.compress_written`). Our decoder and the LZO library's (minilzo, in the lab's copy of
UPKUtils) read the streams back to the same bytes offline. What only the game can show: does its own decoder read
them, the map's tables, meshes, lightmaps and shadow maps among them, and does the map then look and play as the
uncompressed one?

## The maps

The ParkingLot project (URB_Bar cleared to a car park: 330 copies of the map's pieces, 137 pieces of eleven other
maps, light edits), built twice into a scratch folder by the same code, full Builds:
- **A**: with the compress stage. The map 77.4 MB as written, 40.0 MB compressed (491 of its 498 literal blocks
  compressed), its intro copy 6.05 to 5.81 MB.
- **B**: with `--no-compress`, the map 77.4 MB of literal blocks. Its two packages decode to the same bytes as A's.

Each staged in the lab copy's test slot by `tools/lab/lab_install.py` and opened bare (`--map ParkingLot`, the default
squad and the map's Sectoid pods).

## Runs

1. **A** (`--saving`), out folder `<lab>\hidden-runs\exp107-a-compressed`. The map loaded and reached turn 1 with no
   crash and nothing in `Launch.log` about the package beyond the copies' usual "Cooking Convex" notes. With the fog
   lifted, three places photographed by `ViewLocation`: the car park's middle (0, 0), relit by the Build (police cars,
   sedans and pickups with their headlight pools and shadows), a copy of the map's own piece at (408, -1512) beside
   the pavement, and the police station's car brought from URB_PoliceStation at (340, 675). Every mesh, texture,
   lightmap and shadow showed whole: no black, missing or garbled surface. A quicksave (F10) and its load from the
   pause menu: "Save File Loaded" in the combat log, the map loaded again, its compressed intro copy streamed with it
   (`StreamingMap0=CIN_DropshipIntros_ParkingLot`), the squad where it stood, the middle of the car park drawn as
   before.
2. **B**, out folder `<lab>\hidden-runs\exp107-b-uncompressed`. The same three places, by the same commands.

Side by side, each of A's three pictures is B's: the median pixel difference is 0, and 0.8% to 1.7% of the pixels
differ by more than 24 levels, all of them the alien pod that moved between the runs, the 3D cursor and its path line.

## What it settles

The game's own decoder reads the streams `lzo1x.compress` writes: a map compressed by the Build's last stage loads,
draws its lighting, copies and pieces of other maps as the uncompressed map does, saves and loads. F-266's fix holds
in the game; the stages that zero the bytes and texels nothing reads (the plan's S5 and S7) are a game run of their
own.
