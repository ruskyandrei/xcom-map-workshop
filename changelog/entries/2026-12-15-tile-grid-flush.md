### Flush footprint changes for synchronous readers

The browser grid check changed a matrix directly between calls. The early return reused the old
tiles. [Synchronous tile queries](../../tools/viewer/web/test_api.js) now request a [fresh comparison](../../tools/viewer/web/cutaway.js)
even for the same selection. Ordinary animation callbacks retain the fast path. Browser tile-grid,
tile-footprints, floor-tiles and size-tool passed on Bar. The test hook keeps its signature and
there is no installed agent interface change.
