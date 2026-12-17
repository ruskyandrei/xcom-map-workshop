### Save independent map identity and check it before installation and pack export

[Project storage](../../tools/viewer/projects.py) writes schema 21 and still reads every earlier schema.
The original map and SHA-256 stay bound to the document. A variant omits the new fields. A project
created from [New map](../../tools/viewer/new_map.py) keeps its recipe and independent identity.
[The editor service](../../tools/viewer/viewer.py) exposes read-only mission previews and separate preview,
creation and recovery requests for the local starter. The saved-page preview checks the revision, output
and current package. The [mission planner](../../tools/viewer/map_identity.py) detects active name
collisions. See [the contract](../../research/editor-contracts.md) and [module index](../../ARCHITECTURE.md).

[Install](../../tools/viewer/installs.py) validates independent records against the manifest and the target's
missions. [Manage projects](../../tools/viewer/manager.py) rejects incompatible Replace selections and
changed bindings before installation or export, preserves independent pack metadata and reports identity
changes since the previous export. [Map pictures](../../tools/viewer/pictures.py) require explicit borrowing
when independent. Older variants keep their existing behaviour.

Agents can use `mapmaker settings identity --help` and `mapmaker blank --help` in the installed editor.
Their previews call the same planner. The existing [workspace checks](../../tools/mapmaking/tests/test_blank_workspace.py)
exercise transfer, reconstruction and generation with disposable stores. No command installs anything for the user.

Checked 154 focused viewer tests including [storage and preview](../../tools/viewer/tests/test_projects.py),
[manager and packs](../../tools/viewer/tests/test_manager.py), generated sources, import and output naming.
A temporary game fixture kept the original records and restored both configuration files byte for byte after full
removal. Checked release contents and repository rules. Real campaign selection, deployment, enemies and saves
remain unverified. The experimental starter has no landing intro.
