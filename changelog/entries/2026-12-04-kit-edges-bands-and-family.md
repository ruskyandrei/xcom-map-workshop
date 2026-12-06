### The kit tools go on: open edges, sockets, density, a family's numbers and the band catalogue

The made shells plan's kit tools (section 7.2, its `heights` and `land` left to another stage) for the agent that
makes shells, not shipped.

- [kit.py](../../tools/shapes/kit.py) `edges(piece, frame, neighbours)`: a piece's open edges as loops (where it
  expects another piece). Each loop has its plane (and how far it strays from it), its length, width and height, the
  way the surface goes on past each point, its section on the plane (an end's profile, with slots, materials and
  texture coordinates as `section` gives them), its runs between corners (a vault's rim is its two ends and two
  feet), and, for an open run, the piece cut square to it at its middle: the profile a part carried on along it
  takes. Each loop and run says which neighbour closes it (a share of its length within 6 units of the neighbour's
  faces) or whether the piece's own other faces do (those further than twice that from the edge along the surface).
- `sockets(pieces)`: which open edges of some pieces fit which (the same length and shape, laid on each other
  rigidly, to within a tolerance) and whether they are joined as they stand.
- `density(piece)`: each slot's texels a unit along u and v (its texture's size read by `material_info`), the world
  units one repeat spans, and its lightmap's texels a unit.
- [kit_family.py](../../tools/shapes/kit_family.py) `family`, `read_family`: a building's or a box's pieces as
  numbers: its module (the tile fraction its large pieces' sides keep to), wall top and crest, the radii of its
  curves in plan and section, its materials' shares, its repeated small details with how far apart and how high they
  stand, and a plan picture.
- [bands.py](../../tools/shapes/bands.py) and the band catalogue
  [tools/bake/looks/bands.json](../../tools/bake/looks/bands.json): for each material the ship kits (small and large
  scout, overseer, abductor, supply ship and battleship) and the alien base draw, how its texture lies on the
  pieces: tiles, bands along u, bands along v or mixed, and each band's place across the texture, share, world height,
  repeat along the run, whether it runs level or upright and which way up it is laid. A band is where the pieces lay
  their strips, split where their density dips (audit A2's rule, carried further). 68 materials from 376 meshes.
  Written by `bands.py build` (a field a line, the same bytes for the same catalogue); not shipped.
- `kit.py` gains the subcommands `edges`, `sockets`, `density`, `kit <map> <building or box>` and `bands <material>`,
  each printing JSON and drawing into a folder given with `--shots`.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) section 2's rows for the kit tools, the family and the catalogue.

Checked: [test_kit_edges.py](../../tools/shapes/tests/test_kit_edges.py) (11 tests: a vault's rim and its runs, an
open tube's two rims, a box with none, an edge closed by a neighbour or by the piece itself, tubes that fit and are
joined, density by texture and lightmap), [test_bands.py](../../tools/shapes/tests/test_bands.py) (7, on a made-up
wall of strips), [test_kit_family.py](../../tools/shapes/tests/test_kit_family.py) (4), all on made-up meshes in
[kit_fixtures.py](../../tools/shapes/tests/kit_fixtures.py), and
[test_band_catalogue.py](../../tools/bake/tests/test_band_catalogue.py) (5: the file well formed and written the
one way, every band inside the texture, the kits read, the small scout's hull sheet keeping audit A2's four bands);
the shapes, repo and bake (band catalogue) suites. Run on LSmallScout_River: the side shell's open edges (the dome's
rim is closed by the shell, all its length), the scout's family (module 32 on 70 per cent of its sides, wall top 408,
crest 606), the shell's density (the hull sheet about 3.6 texels a unit, its lightmap 0.22).

Known gaps: sockets lay edges on each other rigidly, so a mirrored partner does not fit; a building's family takes in
the ground pieces its floors list; a band is a cluster of use, not a mark on the texture; the catalogue reads the
install's kit maps (rebuild it with `bands.py build` if a kit changes).
