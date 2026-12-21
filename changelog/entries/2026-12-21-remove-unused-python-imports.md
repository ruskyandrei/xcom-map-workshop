### Remove unused Python imports

Dropped `os` from [asset writes](../../tools/viewer/asset_writes.py), `struct` from
[model meshes](../../tools/bake/model_mesh.py), `hashlib` from the
[model writer](../../tools/bake/model_writer.py), `json` from
[fracturing walls](../../tools/bake/frac_walls.py) and
[project checks](../../tools/mapmaking/project_checks.py), and `math` from the
[map](../../tools/mapmaking/play_checks_map.py) and [prefab](../../tools/shapes/play_checks.py)
play checks. Removed the unused `PL` alias in [edit operations](../../tools/mapmaking/change_ops.py).
The other imports from the same module still supply the edit operations.

Checked tracked Python syntax trees and references for local uses, aliases, patches and
public imports. The [release inventory](../../tools/release/make_release.py) contained the
same 415 Python module paths before and after. Passed 58 offline tests across the viewer,
bake, mapmaking and shapes suites, including the project check command. No shipped agent
command, help or API uses the removed names.
