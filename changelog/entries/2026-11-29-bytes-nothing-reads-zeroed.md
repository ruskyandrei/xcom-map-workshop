### The bytes nothing reads set to zero before a built map is compressed (F-274, stage S5)

Each stage of the Build that adds names or exports writes the package's tables again at its end, and an object
written again longer leaves its old bytes: old tables, old copies of the tile data's container, of the level, of the
brushes' polygons. Nothing reads them, and they took 7 to 31 MB of a built map. They now go to zero in the Build's
compress pass, where they cost almost nothing; no offset moves.

- [upkinfo.py](../../tools/upk/upkinfo.py): `table_spans`, where the name, import, export and depends tables the
  summary points at lie, read as `tables` reads them.
- [package_edit.py](../../tools/upk/package_edit.py): `unread_spans`, the bytes from the first chunk on that no export
  and no table in use covers (none, with nothing zeroed, in a package with import or export GUIDs or a thumbnail
  table); `compress_written` takes new values for bytes nothing reads (`unread`) and writes a block with them when
  that makes it smaller: a literal block nearly always, a block of the game's only when ours of it comes out smaller
  than the game's (else the game's bytes stay, and its unread bytes with them); `compress_package`, the Build's
  pass: the unread bytes zeroed and every literal block compressed, a package whose tables can't be read compressed
  as it is with a note. `--compress --unread` runs it from the command line.
- [build.py](../../tools/editor/build.py): the compress stage runs `compress_package`; the manifest's `compressed` and
  the log line say how much was zeroed. [manager.py](../../tools/viewer/manager.py): Export map pack's compression of
  an older build does the same.
- New tests in [test_package_edit.py](../../tools/upk/tests/test_package_edit.py): the tables where the made-up package
  has them; a package as the game cooks it has no unread bytes, and neither has the game's URB_Bar (with an install);
  a package with an old copy past an export's size and after its last export: those bytes zero and every export and
  table the same; a block of the game's holding unread bytes keeps its bytes when ours would not be smaller, and is
  written zeroed when it is; a package with a thumbnail table, or an export outside it, is compressed with its bytes
  as they were and says why. In [test_build.py](../../tools/editor/tests/test_build.py) the real pass on a package
  with an old copy at its end.
- Checked offline: by this reading the game's own URB_Bar, LSmallScout_River, EWI_ChryssalidHive,
  LAbductor_FarmOutskirts, CIN_DropshipIntros and patch_bar hold no unread byte. On copies of built maps, every export
  and table read back from the result is the same bytes as before, every other byte the source's or zero, and the
  LZO library's decode of each result equals ours:

  | Map | Built | Unread | Compressed | Unread zeroed, compressed | Pass |
  |---|---|---|---|---|---|
  | ParkingLot | 77.4 MB | 9.9 MB | 40.0 MB | 36.9 MB | 6.0 s |
  | Forest_railway | 86.6 MB | 19.2 MB | 33.7 MB | 28.3 MB | 6.4 s |
  | Frostbite_cove | 123.5 MB | 30.7 MB | 57.9 MB | 50.2 MB | 10.6 s |
  | New_farm_map_complete | 99.1 MB | 21.5 MB | 47.4 MB | 41.6 MB | 7.8 s |

  0.2 to 0.7 MB of them stay as they were each map, in blocks of the game's that ours would not make smaller. The
  intro copy's old export table (0.29 MB) goes to zero too.
- Known gaps: played together with stage S7 in one game run.
