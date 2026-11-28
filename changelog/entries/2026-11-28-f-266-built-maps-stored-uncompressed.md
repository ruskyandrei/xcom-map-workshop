### Finding F-266: what the Build writes is stored with no compression

A built map of 77 MB beside the game's 17 MB, read offline. Every chunk the tools write is literal LZO, so the built
map keeps the game's own 28.5 MB at 17.5 MB and adds 59.6 MB at full size: 43.1 MB of lightmaps and shadow maps (the
atlases the relight changed, which the game keeps compressed in its texture cache, and the copies' own), 7.6 MB of
other new objects, and 7.2 MB that nothing reads (tables and objects a later stage of the Build replaced). At the
game's compression the file would be about 40 MB. Nothing in the tools changed.

- [The findings register](../../research/findings-register.md): F-266, with the numbers and the fix to make (an LZO
  compressor in a last pass of the Build, the unread bytes zeroed first).
- [built-map-size.py](../../research/evidence/built-map-size.py): the measurement. A package's bytes by export
  class, by chunk (compressed or literal) and those no export and no table in use covers; with the game's map as a
  second argument, what the literal chunks would take compressed.
- Checked: run on the built map and on URB_Bar; the `repo` suite.
- Tried afterwards with a greedy LZO compressor in plain Python (not in the repository): the map's literal blocks
  compress from 61.1 MB to 23.9 MB in 3.4 s, the file to 39.9 MB, and decode to the same bytes with the tools'
  decoder. The register has the numbers.
- Gaps: the game has not read a block compressed that way. Not entered in the known bug register: the map loads
  and plays as it is.
