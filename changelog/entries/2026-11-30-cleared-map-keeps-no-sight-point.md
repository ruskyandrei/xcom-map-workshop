### A cleared map keeps no sight point of its base map

A build of a project that clears a map's pieces and its triggers now takes every sight point of the base map out,
also one whose script does more than speak. Before, such a point stayed: on a map made on a cleared Chryssalid Hive
a soldier who saw the middle of the map got the base map's line about the shark, and the hive's script then went on
to spawn a Chryssalid at the aliens' turn's end. A clear of the triggers alone keeps those points as before, since
the map's pieces and mission are still there. A project built before this needs a Build to lose the point.

- [tools/editor/build.py](../../tools/editor/build.py): the clear's mark names no sight point to keep when the
  Pieces part is cleared with the triggers.
- [tools/bake/native_copy.py](../../tools/bake/native_copy.py): the comment on the triggers part says so.
- [tools/editor/tests/test_build.py](../../tools/editor/tests/test_build.py): the mark with the triggers alone, with
  the effects, with the pieces, and without the triggers.
- [research/findings-register.md](../../research/findings-register.md): F-285, with what the hive's sighting starts
  and why seagulls were heard on the same map (two seagull effects past the grid's edge, which a clear that keeps
  the outside leaves and the project now deletes).
- Checked: the editor suite's talk test; a quick Build of the reported project read back (no sight point and
  neither seagull effect in the built map's actor list, where the build before held all three). Not played.
- Known gap: on a map whose pieces are cleared, a kept Meld tutorial or Temple Ship mission loses the steps its
  sight points start (four points in all).
