### A workspace model's geometry is made from one revision (KB-167)

The map maker's reader of the workspace's models read a model's record once, then, when its geometry was asked for,
read the files and digest again and made the geometry from the first record with the second read's bytes, kept in
the cache under the second digest. An asset saved between the two reads (a resize during a check) left the cache
holding the old size under the new revision's digest, and every later check or build read that wrong mesh. The
geometry is now made at the first read, from the same capture as the record, digest and facts (the store's, under
its lock), and kept with them. [model_assets.py](../../tools/mapmaking/model_assets.py) (`Assets.model`,
`Assets.geometry`).

- **Checked:** the `mapmaking` suite `-k OneRevision` (new: a box read, its size doubled, the first reader's geometry
  asked for; a later reader with the same cache measured 128 by 256 by 64 before the fix, and now measures 256 by 512
  by 128 as one with a clean cache does), and `-k model`, `-k cover`, `-k project_checks`, `-k breaking`.
- **For agents:** no command changes: `mapmaker check`, `generate` and `build` read the workspace's models through
  this reader, and their boxes and meshes now agree with `mapmaker asset show <id>`.
- **Known gaps:** a cache entry the old reader wrote wrongly before this fix is not found by it; the branch was not
  released, and `mapmaker asset check <id>` names one (`cache-stale`).
