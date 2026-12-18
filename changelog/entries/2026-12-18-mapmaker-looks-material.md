### mapmaker looks material: the game's materials searched by name

`mapmaker looks material <words>` searches the index of the game's materials (the change before this one) through
the workspace's server, beside `looks wall`, `looks slab` and `looks ground`
([piece_sources.py](../../tools/mapmaking/piece_sources.py) `run_materials`, `ensure_materials`): by words of the
path, root, tags or tiling, `--setting <words>`, `--tiles` (only those whose uses agree on a repeat), `--on plain` or
`--on fracturing` (only those the game draws on that kind of piece), `--limit`. Each line gives the path, the tiling
and repeat, the support on a plain and a fracturing piece and the first tags; `--json` gives the compact entries. An
index not made yet is said plainly, with `mapmaker looks material --scan` as the next step (it makes or updates the
index in the workspace's cache, about a minute cold); a stale one is a warning; an editor without the index another
stop. The material-only flags are refused on the other kinds. A running scan keeps the workspace's server from being
stopped ([workspace_server.py](../../tools/mapmaking/workspace_server.py) `busy`). The skill says how to search and
that a material by its path can't be put on a piece yet ([SKILL.md](../../tools/mapmaking/skill/SKILL.md), step 3);
[research/editor-contracts.md](../../research/editor-contracts.md) section 24 lists what the command reads.

Checked by [test_piece_sources.py](../../tools/mapmaking/tests/test_piece_sources.py) `MaterialsCommand` against a
stand-in editor (an index not made, a scan followed then a search with every filter, a stale index, the flags refused
on another kind, an editor without the routes), `test_workspace_server.py` (a running scan is the server's work) and
`test_skill_texts.py` (the skill's lines held to the command). Run once for real in a scratch workspace on the
installed game: `--scan` made the index through the workspace's own test server in 70 s (152 maps) and the search
answered brick walls that tile, with their repeats and support.

For agents: `mapmaker looks --help`; `mapmaker looks material --scan` once, then `mapmaker looks material <words>
--tiles --json`. No page or Build behaviour changes.
