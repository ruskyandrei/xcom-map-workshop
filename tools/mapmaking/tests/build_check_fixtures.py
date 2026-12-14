"""Made-up builds for the build, weight and shape checks' tests: tiles with their flags, floors and links, buildings as
the Build's survey reads them back, pieces of the level, lit pieces, scenes of prepared maps. No game install is read."""
import types

from mapmaking_fixtures import Computer, fake_game  # noqa: F401 (re-exported for the tests of this family)
import build_checks as bc

FLOOR, VALID, OCCUPIED, PARTLY, RAMP = bc.FLOOR, bc.VALID, bc.OCCUPIED, bc.PARTLY, bc.RAMP
STOP = FLOOR | VALID                 # a floor a unit can end a move on
CORNER = (0.0, 0.0, 0.0)


def link(to, kind=None, obj=0):
    """A link as the stored lists and the link step have it."""
    return dict(to=tuple(to), types=[] if kind is None else [kind, 7], obj=obj, cost=1.0, pos=[])


def plain_links(tiles):
    """Plain steps both ways between the tiles side by side on one level."""
    have = set(tiles)
    out = {t: [] for t in have}
    for t in sorted(have):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (t[0] + dx, t[1] + dy, t[2])
            if n in have:
                out[t].append(link(n))
    return out


def joined(*groups):
    """Plain steps both ways within each group of tiles, none between groups (a wall between them)."""
    out = {}
    for g in groups:
        for t, row in plain_links(g).items():
            out.setdefault(t, []).extend(row)
    return out


def add(links, a, b, kind=None, both=True, obj=0):
    """A link from a to b (and back, unless `both` is False) added to `links`."""
    links.setdefault(tuple(a), []).append(link(b, kind, obj))
    if both:
        links.setdefault(tuple(b), []).append(link(a, kind, obj))
    return links


def tiles(floors, rebuilt=None, stored=None, flags=None, dims=(12, 12, 6), actors=None):
    """BuildTiles over `floors` (tiles, each a destination at its level's floor unless `flags` says otherwise):
    `rebuilt` and `stored` {tile: [link]} (default: plain steps between them, both), `actors` {tile: the floor piece's
    export}."""
    floors = [tuple(t) for t in floors]
    rebuilt = plain_links(floors) if rebuilt is None else rebuilt
    stored = rebuilt if stored is None else stored
    all_flags = {t: STOP for t in floors}
    all_flags.update({tuple(t): f for t, f in (flags or {}).items()})
    records = {t: dict(loc=(96 * t[0] + 48.0, 96 * t[1] + 48.0, 64.0 * t[2]), normal=(0.0, 0.0, 1.0),
                       links=list(stored.get(t, [])), actor=(actors or {}).get(t, 0)) for t in floors}
    return bc.BuildTiles(dims, CORNER, all_flags, records, {t: list(v) for t, v in rebuilt.items()})


def square(i0, j0, i1, j1, level):
    """The tiles of a box of tiles on one level, ends included."""
    return [(i, j, level) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]


def building(name, floors, members=None):
    """A building as buildings.survey reads it back: `floors` [box [x0, y0, z0, x1, y1, z1]] (one volume each),
    `members` [[(actor, cutdown, mask)]] a floor."""
    members = members or [[] for _ in floors]
    box = [min(f[k] for f in floors) for k in range(3)] + [max(f[k + 3] for f in floors) for k in range(3)]
    return dict(name=name, box=box, floors=[dict(volumes=[dict(box=list(f), name='FloorVolume_%d' % k, number=k + 1)],
                                                 members=[dict(actor=a, cutdown=c, mask=m) for a, c, m in row])
                                            for k, (f, row) in enumerate(zip(floors, members))])


def piece(box, label, collides=True, hidden=False, mask=False, record=None):
    """A piece of the level near a building: its box [x0, x1, y0, y1, z0, z1] and what the floor lists check reads."""
    return dict(box=list(box), label=label, collides=collides, hidden=hidden, mask=mask, record=record)


def lit(mesh, kind='texture', scale=1.0, shadows=1, flags=None, actor=1, cls='XComLevelActor'):
    """A row of weight_checks.lit_pieces."""
    return dict(component=actor * 10, actor=actor, actorName='%s_%d' % (cls, actor), cls=cls, mesh=mesh, kind=kind,
                shadows=shadows, scale=scale, flags=dict(flags or {'bAcceptsLights': True}))


def scene(name, objects, meshes=None):
    """A prepared map's export, made up: `objects` [dict(actor, mesh, actorClass, scale, ...)] (the rest defaulted),
    `meshes` {key: full name} (default: each object's mesh key as its own name)."""
    import game_scene
    objs = []
    for k, o in enumerate(objects):
        objs.append(dict(dict(actor='TheWorld.PersistentLevel.%s' % o['actor'], component='StaticMeshComponent_%d' % k,
                              actorClass='XComLevelActor', location=[96.0 * k, 0.0, 0.0], rotation=[0, 0, 0],
                              scale=[1.0, 1.0, 1.0], materials=None), **{k2: v for k2, v in o.items() if k2 != 'actor'}))
    meshes = meshes or {o['mesh']: o['mesh'] for o in objs}
    data = dict(name=name, source=dict(sha256='0' * 64), meshes={k: dict(name=v) for k, v in meshes.items()},
                objects=objs, tileGrid=dict(origin=[0, 0, 0], dimensions=[10, 10, 4]))
    return game_scene.Scene(data)


def args(**values):
    return types.SimpleNamespace(**values)
