### The readers take a package Enemy Unknown cooked

- A package's licensee number says who cooked it: 64 is Enemy Within's, 0 the UDK's, 59 Enemy Unknown's (the base
  game's own maps, in `XComGame\CookedPCConsole`). The package reader
  ([package.py](../../tools/viewer/package.py)) refused anything but 64 and 0; it now reads 59 too, and its refusal
  names the three.
- The native layouts ([native_fields.py](../../tools/upk/native_fields.py)) for 59 are EW's but for one: a
  material's tail is the one EW's has (the test there was for 64 alone, to tell it from the UDK's), and a fractured
  mesh's fragment ends before the index EW added. Measured on Enemy Unknown's four maps that EW left out
  ([research/eu-maps-log.md](../../research/eu-maps-log.md), EU-10).
- What this opens: the exporter reads such a map (a converted `URB_GasStation` exported whole, with its tile grid
  and buildings), and the cross-map copier walks its exports. Arrays that EW's scripts no longer declare are typed
  only by a schema built from Enemy Unknown's own script packages (`schema.build` on the base game's folder).
- Checked: [test_native_fields.py](../../tools/upk/tests/test_native_fields.py) (`EnemyUnknown`: every material,
  instance and fractured mesh of the install's `URB_GasStation` read to its last byte; skipped where the install has
  no base game's maps), [test_damaged_inputs.py](../../tools/viewer/tests/test_damaged_inputs.py)
  (`test_a_package_is_read_by_its_licensee`), the `upk` suite, and the fractured mesh and transplant tests of
  `bake`.
- Known gaps: the Build has not run on such a map. Its lighting tools refuse any licensee but 64
  (`lightmap_fields`, `lightmap_writer`, `inline_lighting`), so a project on one opens and plays but does not build
  with relit pieces. The wall and slab catalogues call every package that is not 64 one of Long War Rebalance's own.
