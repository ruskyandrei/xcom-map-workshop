### What a model comes to, kept in the cache under its content digest

[asset_model.py](../../tools/bake/asset_model.py) works out what one of the user's models gives a map from its kept
files (the asset library plan, 6.2, 6.7 and 4.2's last paragraph): `geometry(record, data)` its triangles in its own
frame in the game, through the one checked reader, at the asset's size and less its pivot (a point of the model at
size 1, so a change of size keeps it at the same point); `facts` its box and size in tiles, levels and storeys;
`limit_table` each import limit against what the model comes to. `cached(cache, digest, record, data)` keeps the
geometry in `<cache>/assets/<digest>/geometry`, the digest the asset's content digest
([asset_store.py](../../tools/viewer/asset_store.py) `content_digest`: its canonical record and its files' bytes), in
the made shapes' format (`made_store.encode`, a header naming the code that made it: a changed reader is never served
an old entry), written to a temporary file and moved into place, the folder held to 2 GiB with the entries read
longest ago going first. A missing, cut off, damaged or other code's entry is made again from the files and written
over; the cache is never the only copy of anything, and a folder that can't be written costs only the making.
`ASSET_MODEL_VERSION` names what an entry holds.

- Checked with [test_asset_model.py](../../tools/bake/tests/test_asset_model.py) (the frame, size and pivot, the
  limits, an entry made once and read back exactly, damaged, deleted and other code's entries made again, no cache,
  an unwritable cache, the cap, and a code digest that holds every module the geometry is made by).
- Known gaps: the page's mesh, the collision and the thumbnails join the entry in later stages.
- Agent use: `mapmaker asset show` and `asset check` read the geometry through it (the next commit).
