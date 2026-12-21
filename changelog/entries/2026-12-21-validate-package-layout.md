### Validate compressed packages before allocating the image

[The decoder](../../tools/upk/decomp.py) now checks physical and logical spans, headers,
block totals and expansion limits before reading a disk cache entry or allocating an image.
The reader allows padding and trailers. The writer still requires contiguous chunks ending at
the end of the file. [The summary reader](../../tools/upk/upkinfo.py) bounds the chunk count.
[Material lookup](../../tools/viewer/material_scan.py) maps the file read-only and decodes the
table chunks after validation. A damaged table previously sized a read of 1,000,167 bytes in
the small [material lookup test](../../tools/viewer/tests/test_material_index.py).

The supported image fits signed 32-bit bulk offsets. A package can have up to 65,536 chunks
and 65,536 blocks. A read-only check of 2,993 installed packages found 2,949 chunked, 32 plain
and 12 compressed whole. All passed. The largest image was 186,145,729 bytes, one block
expanded almost 250-fold, and a single chunk held 1,420 blocks.

Checked 78 package tests, including [allocation order](../../tools/upk/tests/test_bad_input.py),
[cache reads](../../tools/upk/tests/test_package_edit.py) and
[writer read-back](../../tools/upk/tests/test_package_grow.py), plus 15 viewer checks covering
damaged packages and material lookup. The [viewer check](../../tools/viewer/tests/test_catalogue.py)
keeps the previous generation on a bad extent and verifies that the writer creates no output.
The existing [mapmaker prepare command](../../tools/mapmaking/tests/test_game_scene.py)
reports the package error and stops before scanning the library. This resolves KB-220
([F-1030](../../research/experiments/EXP-228-editor-review.md)). No game run.
