### F-266 and F-274 verified: compressed and zeroed built maps play in the game (stage S6)

The compressed builds plan's last stage of records, after its game runs.

- [EXP-108](../../research/experiments/EXP-108-zeroed-built-map.md): the ParkingLot project built with every stage
  (its map 77.4 MB to 33.1 MB: compressed, with the bytes and lighting texels nothing reads at zero), played
  unattended in the LWR 2.x lab copy. It loaded, saved and loaded; its relit middle, a copy and a piece of another
  map looked as the uncompressed build's (the pictures the same but for the cursor), and close and far views showed
  no seam or dark patch beside the same views of the build compressed alone.
- [findings-register.md](../../research/findings-register.md): F-266 verified (EXP-107), with its fix and checks; F-274
  verified for the file (EXP-108), with what stays open: what the game loads and holds, a copy's rectangles packed
  (F-273's fix), a plan of its own.
- The guide has no line on a built map's size, so it is unchanged; KB-46 stays (the file of such a map is now much
  smaller, but the game still loads its textures whole).
- Checked: every suite, the bake suite included (every baked build's output changes).
