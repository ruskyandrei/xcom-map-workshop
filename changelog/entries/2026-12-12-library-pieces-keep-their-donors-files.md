### A donor map's library pieces no longer write its shared files again while the page reads them

Every piece of another map the server exports (the Add panel's All maps, a look's sample in the look picker, Cache
everything's pictures, a prefab's first use, a made shape's materials, an EXALT model, an effect's drawing) is
written into one folder for its donor map, and every piece of that map used to write the meshes, textures and
painted colours it uses again, in place, though another piece's record already named them. A page reading one of
those files at that moment could get it empty: Cache everything's pictures, which draws six looks at once, failed
looks of a donor read for the first time with "not a DDS file" (the browser check `precache-pictures`: the first
four of CAbductor_Cliffside's on a fresh cache, two of EWI_MeldTutorial's on another), and a placed piece could have
drawn without a texture. The files were written this way since the library's first pieces; Cache everything's
pictures (2013068c, 24 November) made the reads concurrent enough to meet it, and the DDS textures (export 43) gave
it those words.

Now an export into a donor's folder keeps a file that is there and writes a missing one whole, through a temporary
file of its own and one replace ([atomic_files.py](../../tools/viewer/atomic_files.py) `write_once`;
[export.py](../../tools/viewer/export.py) `Exporter(shared_folder=True)` and `put`, for meshes, channel pictures and
painted colours; [texture.py](../../tools/viewer/texture.py) `export_texture`'s `keep`;
[mesh.py](../../tools/viewer/mesh.py) `glb_bytes`), and each of [library.py](../../tools/viewer/library.py)'s four
exports asks for it. A map's own export, written into a stage folder, is as it was. ARCHITECTURE.md's row for
`atomic_files.py` says so.

Checked: a probe exporting two pieces of CAbductor_Cliffside ten times each while another process read one of their
shared textures (2.8 MB) without a pause: as before, the texture was written again by all 20 exports and 24 of 6678
reads found it empty; with the change none of 6879 reads did and the file was not written again. New tests:
test_atomic_files.py (`write_once` keeps and writes whole, a library piece folder's writers through refused
replaces, every `Exporter` of library.py made with `shared_folder=True`) and test_texture_dds.py (`keep`). The viewer
tests the change reaches (294, those of the library's pieces, effects and materials read from the game among them,
and test_piece_version, test_precache, test_pictures), the bake tests reading the exporter, the textures and the
meshes, the shapes kit tests, and the browser check `precache-pictures` on test servers.

Known gap: a file kept is never written again, so a later change to the bytes the exporter writes under a name in a
donor's folder (a texture's or a mesh's, for an effect's drawing or a material as for a piece) shows only in a new
folder, which takes a raised `PIECE_VERSION`; library.py's note at that number says so.
