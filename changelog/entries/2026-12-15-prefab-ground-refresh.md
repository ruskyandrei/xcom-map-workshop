### Redraw prefab ground without taking a snapshot

[The builder](../../tools/viewer/web/builder_session.js) calls the existing size calculation on its
physical bounds and any unresolved envelope. [Camera movement](../../tools/viewer/web/app.js) only
adjusts ground extent from the last size. Scene changes and replacement meshes invalidate bounds.
Full records, save and `mapmaker prefab check <prefab>` keep their existing contracts.

The prefab document suite passed. The browser opened a 177-record scratch copy with 125 mesh roots
and the Problems chip reached four warnings. Camera motion no longer calls builderRecords every
quarter second and idle frames no longer call it every two seconds. No timing threshold was used.
