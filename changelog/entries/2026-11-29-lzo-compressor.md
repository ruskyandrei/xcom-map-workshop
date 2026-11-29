### An LZO1X compressor beside the decoder (F-266, stage S1 of the compressed builds plan)

The tools read the game's LZO blocks and had no way to write one but a literal run, so everything a Build writes is
stored uncompressed (F-266). Now they have a compressor, used by nothing yet: the pass that compresses a built map's
blocks comes next.

- [lzo1x.py](../../tools/upk/lzo1x.py): `compress(data)`, one block in, one LZO1X stream out, in plain Python. Greedy,
  one pass, a dictionary of four-byte sequences and the LZO library's fast compressor's skip-ahead through data that
  does not match. It writes only the forms the library's own compressors write (literal runs, matches as M2, M3 and
  M4, the library's end marker; never the two- and three-byte special matches) and keeps the library's end-of-block
  rule: no match starts in a block's last 13 bytes or reaches into them, so every stream ends with a literal run.
- New tests: [test_lzo1x_compress.py](../../tools/upk/tests/test_lzo1x_compress.py) (upk suite): round trips of every
  length to 300, zeroes, a byte repeated, patterns of each period 1 to 20, random bytes (within 16 bytes of a literal
  run), repeats planted at each form's farthest distance and the next (49,152 back is not matched), matches of each
  length where the encoding changes (to 70,000), literal runs of each length between matches, full 128 KB blocks of
  each kind; the stream's shape read instruction by instruction (it ends with a literal run and the end marker, no
  match in the last 13 bytes, no special match); every block of a made-up package, and of the game's URB_Bar.
- Measured on a full Build's ParkingLot.upk (URB_Bar with 330 copies): its 498 literal blocks, 61.3 MB as stored,
  compress to 23.9 MB in 3.7 to 4.7 s in one process; decoding them again takes 0.9 s. The game's URB_Bar recompressed
  comes within 10% of the game's own blocks (the test's bound), so the pass will leave the game's blocks as they are.
- A second decoder: the LZO library itself (minilzo, in the lab's copy of UPKUtils' XComLZO.exe, which unpacks one
  UE3 chunk) decoded 931 test blocks, ParkingLot's 498 literal blocks and its intro copy's 78 blocks, each
  compressed by `compress`, to the same bytes. (That tool takes one block a chunk: several blocks of other sizes in
  one chunk crash it, literal or not.)
- Known gaps: none in the compressor; the game's own decoder reads our streams only once a Build writes them (stage
  S4's game run).
