"""What the map checks' tests share (project_checks.py, cover_checks.py, play_checks_map.py): a made-up map's export
and project document, written with the generator's own map_doc.Doc, and a made-up build: boxes in a tile_world.World
whose tiles are worked out by the game's own tile build (tile_build's passes), as the Build's are. No game install is
read. Each test file imports this, never another test file."""
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('mapmaking', 'viewer', 'editor', 'bake', 'upk', 'shapes')

import game_scene  # noqa: E402
import map_doc  # noqa: E402

TILE, LEVEL = 96, 64
P = 'TheWorld.PersistentLevel.'
ORIGIN = (0.0, 0.0, 0.0)            # the editor's grid corner; the game counts tiles from a unit under it
CORNER = (-1.0, -1.0, -1.0)
CRATE = [-45.0, 45.0, -45.0, 45.0, 0.0, 60.0]       # a crate's box about its pivot, as a source's measured box


def scene(objects=(), dims=(16, 16, 4), floors=(), landings=(), name='MadeMap'):
    """A map's export (game_scene.Scene) of made-up pieces: each object dict(actor, cls, mesh, size (x, y, z), at
    (x, y, z: its box's bottom middle), yaw (degrees), collides, role)."""
    meshes, objs = {}, []
    for n, o in enumerate(objects):
        key = str(n + 1)
        sx, sy, sz = o['size']
        meshes[key] = {'name': 'Made.%s' % o.get('mesh', o['actor']), 'bounds': [0, 0, sz / 2, sx / 2, sy / 2, sz / 2, max(sx, sy, sz)]}
        objs.append({'actor': P + o['actor'], 'actorClass': o.get('cls', 'XComLevelActor'), 'mesh': key,
                     'component': P + o['actor'] + '.StaticMeshComponent_0', 'location': list(o['at']),
                     'rotation': [0, int(round(o.get('yaw', 0) * 65536 / 360)), 0], 'scale': [1, 1, 1], 'hidden': False,
                     'pieceFlags': {'collides': o.get('collides', True)}, 'sceneryRole': o.get('role', 'interior')})
    data = {'name': name, 'source': {'sha256': 'made'}, 'meshes': meshes, 'objects': objs, 'buildings': [],
            'tileGrid': {'origin': list(ORIGIN), 'tiles': list(CORNER), 'dimensions': list(dims), 'size': [96, 96, 64]},
            'tactical': {'floorTiles': [dict(tile=list(t), location=list(loc), actor=actor) for t, loc, actor in floors]},
            'landings': list(landings)}
    return game_scene.Scene(data)


def source(name, actor, cls='XComDestructibleActor', box=CRATE, package='MadeDonor'):
    """A measured source as piece_sources keeps it: one part, its box about the part's pivot."""
    return {'name': name, 'kind': 'piece', 'tool': 1, 'box': list(box), 'size': [box[1] - box[0], box[3] - box[2], box[5] - box[4]],
            'packages': {package: 'made'},
            'parts': [{'actor': P + actor, 'component': P + actor + '.StaticMeshComponent_0', 'cls': cls, 'loc': [0.0, 0.0, 0.0],
                       'rot': [0, 0, 0], 'scale': [1, 1, 1], 'package': package, 'prefab': None, 'partner': None}]}


class Sources:
    """A map's sources (piece_sources.Sources' part a document uses): the crate, a planter, a level actor's rock, a
    wall look and a ground look."""

    def __init__(self, more=()):
        kept = [source('crate', 'XComDestructibleActor_1'),
                source('tall crate', 'XComDestructibleActor_2', box=[-45, 45, -45, 45, 0, 130]),
                source('rock', 'XComLevelActor_3', cls='XComLevelActor', box=[-45, 45, -45, 45, 0, 70]),
                source('picture', 'XComLevelActor_4', cls='XComLevelActor', box=[-40, 40, -4, 4, 0, 60]),
                source('wall donor', 'XComDecoFracLevelActor_5', cls='XComDecoFracLevelActor', box=[-100, 100, -8, 8, 0, 256]),
                source('ground donor', 'XComLevelActor_6', cls='XComLevelActor', box=[-100, 100, -100, 100, -10, 0])]
        kept += list(more)
        self.kept = {'version': 1, 'sources': {s['name']: s for s in kept}, 'lighter': {}}
        self.wall = {'name': 'look:wall:made', 'kind': 'look', 'donor': 'wall donor', 'mesh': 'Made.WallLook'}
        self.ground = {'name': 'look:ground:made', 'kind': 'look', 'donor': 'ground donor', 'mesh': 'Made.GroundLook',
                       'material': 'Made.Concrete'}

    def get(self, ref):
        return ref if isinstance(ref, dict) and ref.get('parts') else self.kept['sources'][ref]

    def lighter(self, part):
        return None


def base(**more):
    """A cleared project of the made-up map, as mapmaker new saves it."""
    d = {'schema': 'xcom-map-workshop/project', 'schemaVersion': 20, 'id': '00000000-0000-4000-8000-0000000000aa',
         'name': 'Made Yard', 'source': {'map': 'MadeMap', 'sha256': 'made'}, 'overrides': [], 'added': [], 'groups': [],
         'buildings': [], 'cleared': {'pieces': {'keepOutside': True}}, 'landingZones': [], 'nextSerial': 0}
    d.update(more)
    return d


def doc(the_scene=None, sources=None, **more):
    """A map_doc.Doc on the made-up map, its sources kept as `doc.sources`."""
    the_scene = the_scene or scene()
    sources = sources or Sources()
    return map_doc.Doc(base(**more), the_scene, sources)


def ground(d, sources):
    """Made ground over the whole grid, its top at 3 (as a ground patch lies)."""
    return d.ground(sources.ground, 'patch', d.x(0), d.y(0), d.z(0), d.dimensions[0] * TILE, d.dimensions[1] * TILE)


# ---- a made-up build ------------------------------------------------------------------------------------------------

def corners(lo, hi):
    return [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


class Build:
    """A build made up: boxes as the game's traces meet them (tile_world.solid_piece), each at a place and turn
    (`poses`, as a built package gives them), and its tiles worked out by the tile build's two passes (`bake`)."""

    def __init__(self, dims=(16, 16, 3), corner=CORNER):
        import tile_world
        self.world = tile_world.World.empty()
        self.dims, self.corner = tuple(dims), tuple(corner)
        self.poses, self.n = {}, 0

    def box(self, name, cls, lo, hi, at=None, yaw=0, flags=None, force=0):
        """A piece of one box, lo..hi in the world; `at` its place (default: lo), `yaw` its turn in game units."""
        import tile_world
        pc = tile_world.solid_piece(name, cls, [(corners(lo, hi), None, None)], flags=flags, force=force)
        self.n += 1
        pc.actor = self.n
        self.world.add(pc)
        self.poses[pc] = (list(at if at is not None else lo), [0, yaw, 0])
        return pc

    def ground(self, top=3.0):
        lo = [self.corner[0] + 1, self.corner[1] + 1, top - 8]
        hi = [self.corner[0] + 1 + TILE * self.dims[0], self.corner[1] + 1 + TILE * self.dims[1], top]
        return self.box('Ground', 'XComLevelActor', lo, hi, at=[lo[0], lo[1], 0.0])

    def crate(self, record, name=None, box=CRATE, cls='XComDestructibleActor'):
        """The built piece an added copy of a source with box `box` became, at the record's place and turn."""
        x, y, z = record['location']
        b = map_doc.turned_box(box, x, y, z, record['rotation'][1] * 360 / 65536)
        return self.box(name or record['actor'].split('.')[-1], cls, [b[0], b[2], b[4]], [b[1], b[3], b[5]],
                        at=record['location'], yaw=record['rotation'][1])

    def block(self, record):
        """The built piece a cover block became (a breaking block is a hidden prop)."""
        x, y, z = record['location']
        sx, sy = record['cover']['size']
        h0, h1 = record['cover']['heights']
        return self.box(record['actor'].split('.')[-1], 'XComDestructibleActor', [x, y, z + h0], [x + sx, y + sy, z + h1],
                        at=record['location'], force=2 if record['cover']['type'] == 'low' else 1)

    def wall(self, x0, y0, x1, y1, z0=0.0, z1=256.0, name='Wall'):
        """A wall's box from (x0, y0) to (x1, y1), 8 to each side of the line it is drawn on."""
        lo = [min(x0, x1) - (8 if x0 == x1 else 0), min(y0, y1) - (8 if y0 == y1 else 0), z0]
        hi = [max(x0, x1) + (8 if x0 == x1 else 0), max(y0, y1) + (8 if y0 == y1 else 0), z1]
        return self.box(name, 'XComDecoFracLevelActor', lo, hi)

    def bake(self):
        """The build's tiles worked out by the tile build's passes over every tile, in its order: a stand-in for
        diagonal_keep.Loaded (world, corner, dims, flags, floors, cover, view()) with `coverloc` and `p` (None)."""
        import tile_build
        import tile_rule
        view = tile_rule.Tiles(self.corner, self.dims, {}, {})
        order = sorted(((i, j, k) for i in range(self.dims[0]) for j in range(self.dims[1]) for k in range(self.dims[2])),
                       key=lambda t: (t[2], t[1], t[0]))
        for t in order:
            tile_build.first_pass(self.world, view, t)
        near = {t: bool(view.flag(t) & tile_build.NEAR) for t in order}
        cover, coverloc = {}, {}
        for t in order:
            r = tile_build.second_pass(self.world, view, t, near[t])
            if r:
                cover[t] = r['flags']
                if r['location'] is not None:
                    coverloc[t] = r['location']
        flags, floors = dict(view.flags), dict(view.floor)
        world, corner, dims = self.world, self.corner, self.dims
        return types.SimpleNamespace(world=world, corner=corner, dims=dims, flags=flags, floors=floors, cover=cover,
                                     coverloc=coverloc, p=None,
                                     view=lambda: tile_rule.Tiles(corner, dims, dict(flags), dict(floors)))


def tiles_map(loaded):
    """The baked tiles as tile_links.Map reads a package's: its static and cover flags, floor records and cover
    places."""
    import tile_links

    class MadeMap(tile_links.Map):
        def __init__(self):
            self.p = None
            self.corner, self.dims = loaded.corner, loaded.dims
            self.static, self.cover, self.coverloc, self.interact = dict(loaded.flags), dict(loaded.cover), dict(loaded.coverloc), {}
            self.floor = {t: dict(loc=tuple(f['loc']), normal=tuple(f['normal'])) for t, f in loaded.floors.items()}
    return MadeMap()


def tile_middle(i, j, corner=CORNER):
    """A tile's middle (x, y) as the game counts tiles."""
    return corner[0] + TILE * i + TILE / 2, corner[1] + TILE * j + TILE / 2
