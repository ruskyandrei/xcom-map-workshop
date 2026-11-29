### A built map compressed by the tools plays in the game (F-266, stage S4)

The game run of the compressed builds plan's stage S4, written up as
[EXP-107](../../research/experiments/EXP-107-compressed-built-map.md): the ParkingLot project built with the new
compress stage (its map 77.4 MB to 40.0 MB) and with `--no-compress`, each played unattended in the LWR 2.x lab copy.
The compressed map loaded, drew its relit middle, a copy and a piece of another map as the uncompressed one does
(the pictures the same but for an alien that moved and the cursor), and saved and loaded, its compressed intro copy
streamed with it. So the game's own LZO decoder reads the streams `lzo1x.compress` writes. Nothing in the tools
changed.
