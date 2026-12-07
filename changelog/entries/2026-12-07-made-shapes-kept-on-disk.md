### Made shapes are kept on disk between builds and the editor's server

- A build made every made shape once in each process that needs it: the compile (its meshes' count and boxes), the
  map edit (its boxes, collision and meshes) and the editor's server for the page, at the first opening of a
  project after it starts. On a project of 13 made shapes (25 meshes, 225,000 faces, three rough ones of about
  50,000 faces) that was 38 seconds of the compile, about a minute and a half of the map edit, and about two minutes
  of the server's, every time, the shapes unchanged (made_shell already made each shape once a process).
- [made_store.py](../../tools/bake/made_store.py) (new) keeps what a shape's numbers come to in a folder:
  - three entries a shape: its facts (the whole's box and each mesh's: all the compile reads), its faces with their
    charts and the meshes they are shared out into, and its collision. The faces are kept rather than the built
    meshes: a mesh is built on its donor's template, which the numbers do not name, and the compile, the map edit
    and the server all start from the faces;
  - an entry's name is the SHA-256 of the shape's numbers without their cut and a digest of every file that decides
    what they come to (`SOURCES`: `made_shell.py`'s imports, whole, the looks files they read and the store itself),
    the format and the Python, so a change to any of that code never serves an old entry;
  - an entry is marshal's form of the values, compressed (zlib level 1), behind a header with its kind, name,
    length and CRC-32: it runs nothing as it is read, and gives floats, tuples and bytes back exactly. The largest
    shape (56,000 faces) is 25 MB in marshal's form, 6.6 MB written, read in about 0.25 s (made, 22 s);
  - an entry is written to a temporary file and moved into place, so a reader or a second build at once never sees
    half of one; one cut off, damaged or of other code is made again and written over; a read touches it, and past
    `CAP` (1 GiB) the entries read longest ago go, down to three quarters of it.
- [made_shell.py](../../tools/bake/made_shell.py) asks the store before it makes anything and writes what it made
  (`_facts`, `_made` through `_stored_or_made`, `_solids`); with the store on, a shape's meshes are worked out as
  its faces are made, so its entries are whole. What it keeps in memory (`MADE_KEPT`, `BUILD_KEPT`) is as before.
  With no folder set (the tests, tools/shapes' checks) nothing is read or written on disk.
- The folder is the environment's `XCOM_MADE_SHAPES`, as the decoded maps' are: the Build
  ([build.py](../../tools/editor/build.py) `unpacked`) sets it to `<cache>/.made-shapes` for its compile and the
  tools it starts, and the editor's server ([viewer.py](../../tools/viewer/viewer.py) `serve_cache`) to the same
  folder of the cache it serves. [run_tests.py](../../tools/run_tests.py) lists it; build_outputs.py's Builds and
  test_build.py's restore it after a Build.
- Checked, on that project, with a scratch store (the compile's spec and report and the map edit's map byte for byte
  the references each time):
  - the compile: 38.0 seconds with the store empty, 2.5 with it filled (it reads 13 facts entries and makes
    nothing); run from a copy of the code with one character added to a comment of `hulls.py`, every entry missed
    (13 new shapes' entries written) and the output was the same;
  - the map edit: 322 seconds with the store empty and 247 with it filled, on a computer busy with another build at
    the time (its 163 seconds were measured on a quiet one); the 75 seconds are the faces and collision it no longer
    makes;
  - the server's side (`generated.Meshes.shell` for each of the 13 shapes, as a first opening asks): about 100
    seconds made (faces 66, collision 17, meshes 19, measured apart), 21 seconds from the store.
  - The store held 39 entries, 25 MB.
- Checked: ten new tests in [test_made_store.py](../../tools/bake/tests/test_made_store.py) (what is read back is
  what making gives, to the type; the compile reads its facts alone; other numbers, a source changed by a character,
  another format or Python miss; a cut-off, damaged or empty entry is made again and written over; an entry is its
  kind and name whole; the cap lets the entries read longest ago go and a read is a use; no folder keeps nothing on
  disk; two writers and a reader in threads, and two processes making one shape; every file `made_shell.py` imports
  at any depth, and the looks files they read, is in the digest); the `bake` suite's made shape tests, the `shapes`,
  `repo`, `viewer` (generated) and `editor` (generated, made, build) suites.
- Not done: the meshes themselves are still built from the kept faces in each process (about 19 seconds of the map
  edit on that project, `made_mesh.assemble`): keeping them would need the donor's template in the name. A baked
  build's relight is apart from this.
