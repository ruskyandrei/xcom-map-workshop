### Read a tactical save’s outgoing movement links

The [lab reader](../../tools/lab/save_tiles.py) accepts repeated `--links X Y Z` options.
Check both ends of a ladder for matching `ClimbLadder Landing` entries, including their
positions and the reference pair within that save. A drop has its own `DropDown` entry.
The [shared reader](../../tools/upk/world_links.py) keeps save references separate from
package export indices. This command reports available routes. Identifying a soldier’s
chosen action still needs evidence from the move.

[Tests](../../tools/bake/tests/test_save_tiles.py) cover both directions, drops, missing floors,
malformed stores and package round trips. Archived Bar saves distinguished a one-way climb
from a reciprocal pair and from a cleared roof. Agents can find the command with
`python -B tools/lab/save_tiles.py --help`. This is a read-only developer check. The installed
editor and mapmaker have no lab dependency or new command.
