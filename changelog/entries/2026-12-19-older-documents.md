### Older projects and prefabs open, save and build as their editors built them

A new test, [test_older_documents.py](../../tools/editor/tests/test_older_documents.py), writes a project of schema
22 and 23 and a prefab of schema 10 and 11 as the editors that wrote those schemas saved them (the store's own file
form, their fields and none of the later ones): a free wall in another map's look with a face showing a side of the
Bar's look and a doorway, a slab in an older look by id, a ground block, a made shape whose skin names a game material
by its path, a base piece's durability, and in 23 and 11 a placed model. Each opens as it was written, the file not
written; saves as the page saves it, at the schema of now, with nothing else of it changed; and compiles and builds
the same before and after the save. Each made piece's compile record and geometry, and the model's, are held to the
numbers the same steps give on the tools of the editors that wrote them (the main line's for 22 and 10, the asset
library's last before schema 24 for 23 and 11), worked out once in scratch copies of those tools. A model's mesh is
compared without its GUID, which the raise of the model mesh's version to 3 (F-694) made new on purpose.

What the recorded build inputs ([build_outputs.py](../../tools/editor/tests/build_outputs.py)) already cover: a
Build's every file and record, byte for byte, between a stage's base and head, of sixteen projects that today's
example generators make at the schema of now, with an install. They miss what this holds: a document an older editor
wrote, opened and saved in this one; a prefab of an older schema; a made wall in another map's look; a made shape; a
base piece's durability; a placed model.

Checked with the editor suite's `-k older_documents`. No defect was found, and nothing an agent does changes: the
map maker opens and saves through the same stores. Known gaps: the Build's packages themselves are not built here
(no install); the page's own reading of an older document is the browser `documents` run's.
