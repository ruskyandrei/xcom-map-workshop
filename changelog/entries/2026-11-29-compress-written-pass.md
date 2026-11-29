### A pass that compresses a package's literal blocks (F-266, stage S2 of the compressed builds plan)

The pass that will make a built map small, written and checked on its own before the Build runs it.

- [package_edit.py](../../tools/upk/package_edit.py): `compress_written(src, dst)`. Every literal block (its packed size
  not below its unpacked size: what an edit re-encodes and what package_grow appends) is decoded, compressed with
  `lzo1x.compress`, and the smaller of the two kept, so no block grows. The game's own blocks are copied byte for
  byte, and so is the summary but for its chunk table, which gets each chunk's new physical offset and size; no
  logical offset changes, so no export, table or bulk record is touched. A package stored uncompressed is put in the
  compressed layout first. The written file is read back (`check_compressed`): the summary and header the same but
  for the chunk table, every block at the source's place and size, a copied block the source's bytes, every
  compressed block decoded and compared with the block it came from, so the package decodes to the source's image
  with no decode of the game's blocks. Nothing is written when nothing would change. `--compress` runs it from the
  command line.
- New tests: `CompressWritten` in [test_package_edit.py](../../tools/upk/tests/test_package_edit.py) (upk suite): a
  package of literal blocks, blocks compressed as the game's are and one of random bytes; the result decodes to the
  same image with the same summary, the game's blocks and the random one are the same bytes at their new places, the
  chunk table adds up, a second run writes nothing, a package with no literal block is left alone, writing over the
  input is refused, a package stored uncompressed comes out compressed, and a compressor that wrote another block's
  stream fails the pass, saying where.
- Measured by hand on copies of built maps (`package_edit.py <in> <out> --compress`):

  | Map | Built | Compressed | Pass |
  |---|---|---|---|
  | ParkingLot (URB_Bar, 330 copies) | 77.4 MB | 40.0 MB | 5.7 s |
  | Forest_railway (LSmallScout_River grown, 645 added) | 86.6 MB | 33.7 MB | 5.9 s |
  | Frostbite_cove (EWI_ChryssalidHive cleared, about 1,250 added) | 123.5 MB | 57.9 MB | 8.6 s |
  | New_farm_map_complete (LAbductor_FarmOutskirts, 763 added) | 99.1 MB | 47.4 MB | 6.7 s |

  Each intro copy beside them loses 0.1 to 0.25 MB (6.05 to 5.81 MB) in a few hundredths of a second.
- A second decoder: the LZO library's (minilzo, in the lab's copy of UPKUtils' DecompressLZO.exe) decode of each of
  the five compressed packages equals our decoder's image of the package as built, from the first chunk on, and its
  summary fields are the same.
- Known gaps: nothing runs the pass yet; the Build's stage is next.
