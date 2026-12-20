### A saved look's offer is checked end to end naming the user's revision of its material

KB-184's fix ([offer_references.py](../../tools/mapmaking/offer_references.py)) sends an offer's references to other
assets as the user's revisions of the same content; its look case was unit-tested only. A test now runs a look offer
through two real editor servers, beside the material and wreck cases in
[test_offer_fidelity.py](../../tools/mapmaking/tests/test_offer_fidelity.py)
(`test_a_looks_offer_names_the_users_revision_of_a_material_held_as_here`): a material from pictures saved twice in the
workspace and offered to the user's library (their revision 1, the same content), then a saved look naming the
workspace's revision 2 on a face's surface offered with `mapmaker asset import <look> --editor <url> --type look`. The
review notes the reference as the user's revision 1 and its proposal names it; applied, the user's library holds the
look naming revision 1 with its game material as it was, their editor lists the look's material as held (not missing),
the workspace's look is unchanged, and offered again the look is the same.

It passed as written: nothing needed fixing. With the look's references left as they are (a probe, not kept) it fails,
the review making no note and the look arriving naming revision 2, past the user's revision 1.

Agent use: unchanged; the test goes through `mapmaker asset import ... --type look`, which the shipped skill describes.
