### build_outputs.py's decoded compare leaves out the work folder's build-log.json

The compressed builds plan's stage S3 was checked with `build_outputs.py`: its 14 inputs recorded on the commit the
work started from and on S3, each with `--keep`, and compared with `--decoded`. Every package of every quick and
baked Build decoded to the same bytes, and every manifest was the same but for the compress stage and `compressed`
(28 Builds, 785.9 MB of packages as written, 688.6 MB compressed). The one difference left was the work folder's
`build-log.json`, which the record holds by its hash alone: it is the manifest with its folders, `compressed` among
them.

- [build_outputs.py](../../tools/editor/tests/build_outputs.py): `decoded_view` leaves `build-log.json` out of the
  work records; the manifest it repeats is compared field by field.
- Checked: the decoded compare of the two records now says the records are the same; the decoded compare's test in
  [test_record_tools.py](../../tools/editor/tests/test_record_tools.py) with a build-log.json that differs.
- Known gaps: `record` exits 1 on main as on this branch, for reasons of its own: with every input it stops on four
  lanes of the native edit no input holds (kismetCuts, pieceStates, streamClears, streamHides), and with `--only`
  naming all fourteen it still writes its record and exits 1 because bar-sky's baked Build names no built actor for
  some of its copies. Its inputs need a look of their own.
