### F-276, F-277, KB-48 and KB-49 registered: pieces two floors list, and a cleared map's own buildings

Two faults found from a player's report on two built maps (a mezzanine that never cut away over a soldier under it,
a landed scout whose roof never cut away), neither fixed in the tools.

- [F-276](../../research/findings-register.md) and [KB-48](../../KNOWN-BUGS.md): a piece two floors of one building
  both list stays drawn while the cursor is on the lower one. The game's own maps save some decks and roofs so
  (URB_LiquorStore's bookstore deck, six of EWI_ChryssalidHive's eight container roofs), copies keep it, the Build's
  rule gives the same for a deck whose box reaches the ground, and a building made over a scout's pieces put its
  hull on both floors. Nothing sets the floor a piece hides with.
- [F-277](../../research/findings-register.md) and [KB-49](../../KNOWN-BUGS.md): a cleared map's Build takes out
  every building of the map the project does not edit in place, one left as the map has it among them.
- Checked: the built maps' floors read back with `tools/bake/buildings.py` before and after the ways round each
  (a made floor in the deck's place, a roof copied from a container that lists it rightly, the scout's own building
  kept by a box a unit taller); played unattended in the LWR 2.x lab copy: the bookstore open from above with the
  cursor on its ground floor, a soldier under the deck's place drawn whole, a soldier walking up onto the made deck,
  the scout's inside showing with the cursor in it, and the game's own scout map for comparison. The container's
  roof was read back only: its two shots did not have it in frame. Nothing in the tools changed.
