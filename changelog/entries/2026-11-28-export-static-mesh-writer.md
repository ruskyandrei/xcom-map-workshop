### The export's writer of a whole static mesh is one method

A refactor before a prop's broken looks are exported (the broken props plan, D1): the part of a mesh particle's
reading that writes a whole static mesh and its record (`mesh-<key>.glb`, `meshes`) is `Exporter.static_mesh` in
[export.py](../../tools/viewer/export.py), which `particle_mesh` calls. What an export holds is the same.

- **Checked:** `viewer`: [test_effects_draw.py](../../tools/viewer/tests/test_effects_draw.py) (its stand-in exporter
  gains the method) and [test_piece_version.py](../../tools/viewer/tests/test_piece_version.py) (the sample pieces'
  fingerprints unchanged).
