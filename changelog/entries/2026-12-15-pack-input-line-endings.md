### Check map pack records with either input line ending

The [installed packs test](../../tools/upk/tests/test_pack_lines.py) split source files only at CRLF,
so two LF test packs appeared to have no records. Compare each source record byte for byte after
splitting either line ending. The writer check still requires CRLF. Checked the pack tests with
the lab pack folder and the repo suite. No files in a pack changed. Agent discovery and behaviour
are unchanged because only the test's reading of its expected bytes changed.
