### Every Build compresses its packages last, and Export map pack compresses older builds (F-266, stage S3)

Everything a Build wrote into a map was stored as literal LZO blocks, so built maps were several times the game's.
Now the Build's last stage compresses them in the game's own LZO, in full and quick builds alike.

- [build.py](../../tools/editor/build.py): a stage `compress` (`Build.compress`), after the lightmaps go inside the
  map and the intro and stream copies are made, before the files are hashed for the manifest: every `.upk` of the
  package folder through `package_edit.compress_written` (`compress_package`), each put in place by
  `atomic_files.replace`. The log says `compressed: 77.4 MB to 40.0 MB in 5.0 s` (and the server's build step reads
  "compressing the packages" meanwhile); the stage and the manifest's new `compressed` record carry the files, the
  bytes before and after and the pass's seconds; the manifest's hashes are of the compressed files. A failure fails
  the build with its reason (it can only be a compressor fault, which an uncompressed map shipped quietly would hide).
  `BuildInputs.compress` and `build.py --no-compress` leave it out, on the command line only; the editor has no
  setting for it.
- [manager.py](../../tools/viewer/manager.py) (Export map pack): a build whose manifest has no `compressed` (one from
  before this change, or made with `--no-compress`) has its packages compressed in the pack's own copies, and
  pack.json records them by the packed copies' hashes, with `compressedInPack` on the map; a package that can't be
  compressed leaves its project out, saying why. The pack's own copy of a landing intro is compressed too. The
  packed manifests carry `compressed`.
- [build_outputs.py](../../tools/editor/tests/build_outputs.py): each Build's packages are also recorded by what they
  hold decoded (`decoded`), and `compare --decoded` compares them so, with the manifests' compress stage,
  `compressed` and package hashes left out; a record of an earlier tool is read from the packages it kept (`--keep`).
- Tests: in [test_build.py](../../tools/editor/tests/test_build.py) every package compressed last and hashed as
  compressed, quick builds too; `--no-compress` leaves them as written; a pass that fails fails the build and keeps
  the last package; and, with the real pass on a package as the tools write one
  ([editor_fixtures.py](../../tools/editor/tests/editor_fixtures.py) `literal_package`, from
  [shared_fixtures.py](../../tools/tests/shared_fixtures.py) `compressible_package`), a build with the pass decodes as
  the one without, at a quarter of its size. In [test_pack_export.py](../../tools/viewer/tests/test_pack_export.py) an
  older build compressed in the pack, recorded by its packed hashes and decoding the same, its own files untouched.
  In [test_record_tools.py](../../tools/editor/tests/test_record_tools.py) the decoded compare. The viewer's fake
  builds' manifests carry `compressed`, as every build's now do.
- Measured on the ParkingLot project (URB_Bar, 330 copies, 137 pieces of other maps), built into a scratch folder:
  a full build 245 s, its map 77.4 MB to 40.0 MB and its intro copy 6.05 to 5.81 MB, the pass 5.0 s for both (2% of
  the build); the same build with `--no-compress` decodes to the same bytes, file for file. A quick build of it
  45 s, its map 32.7 MB to 23.9 MB, the pass 1.2 s.
- Known gaps: the game's own decoder on our streams is the next stage's game run.
