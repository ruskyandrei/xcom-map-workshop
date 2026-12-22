"""Pieces the Build makes from numbers, drawn in the editor as the Build makes them (custom geometry plan, section 0).

A fracturing wall made from numbers (an added copy's `generated` of kind 'fracWall': tools/bake/frac_wall.py) is
drawn from its own mesh, not its template's: GET /generated/fracwall.glb?wall=<its numbers as JSON> answers the
mesh tools/bake/frac_wall.py builds from them, as the export's mesh files are (mesh.write_glb), its six sections in
slot order (each side's face by storey, the trims, the inside faces), which the page binds to its template's
materials. A slot the wall has no triangles in (openings over a whole storey's face) is drawn as one triangle of no
area inside the wall, so every slot keeps its place in that order. The geometry is the numbers' and the recipe's
alone, so no map is read. Meshes are kept by their numbers while the server runs: the last CACHE_SIZE of those made
quickly, and apart from them those that took SLOW seconds or more to make (the most lately used, SLOW_BYTES together),
so that a project's long made shapes are made once a server's run and not at every opening.

A floor or roof slab made from numbers (kind 'fracSlab': tools/bake/frac_slab.py, custom geometry plan M5) is drawn
the same way: GET /generated/fracslab.glb?slab=<its numbers as JSON>, its two sections (the top with the edges, the
underside) in slot order. A ground shape (kind 'ground': tools/bake/ground.py, M6): GET /generated/ground.glb?ground=
<numbers>, its one section.

A piece whose look is named by its donor (custom geometry plan, M4: `look: {mesh, measure}`, a ground look's also its
material; tools/bake/looks.py) is drawn in the recipe the catalogue holds for it, with as many sections as its donor
has (the recipe's `sections`); a donor look no catalogue holds can't be drawn here (the Build measures it). A wall
whose face shows a side of another look (its `sides`' {look, side}: the wall faces from any look plan) has that look's
sections after its own, which the page binds to that look's donor's materials.

A wall of any length and storeys and a slab of any size (custom geometry editing plan, B4, D-3) are drawn as the Build
makes them: cut into pieces the game is known to take (tools/bake/made_split.py: walls at most 16 tiles long and
their look's storeys tall, joined end to end and stacked; slabs at most 16 by 16 tiles), each built on its own and
put at its place, joined into one mesh with the same sections.

A made wall, floor or roof built broken (B5: its blasts, made_blasts) is drawn with the fragments its blasts knock out
left out: ?blasts=<its blasts as JSON> beside its numbers. A made wall's numbers may hold its posts (the holding floors
plan, Part D: `posts`, the strips at its joints the page works out as the compiler does, walls.js madeWallPosts): its
cells are cut at them as the Build cuts them, and a blast leaves them standing.

A made shape (kind 'shell': tools/bake/made_shell.py, the made shells plan) is asked for by POST /generated/shell.glb
with {shell: <its numbers>} as the body (its numbers can pass what a request line holds), a section a skin in its
skins' order."""
from collections import OrderedDict
import hashlib
import json
import math
from pathlib import Path
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
# (after the viewer's own modules, so no module of the Build's can stand in for one of them)
if str(HERE.parent / 'bake') not in sys.path:
    sys.path.append(str(HERE.parent / 'bake'))
import frac_slab  # noqa: E402
import frac_wall  # noqa: E402
import ground as ground_shapes  # noqa: E402
import looks  # noqa: E402
import made_blasts  # noqa: E402
import made_shell  # noqa: E402
import made_store  # noqa: E402
import made_split  # noqa: E402
from mesh import glb_bytes, write_glb  # noqa: E402
import wall_profile  # noqa: E402

CACHE_SIZE = 32
SLOW = 1.0            # a mesh that took this many seconds or more to make is kept apart from the quick ones
SLOW_BYTES = 256 * 1024 * 1024      # the slow meshes kept: the most lately used, this many bytes together
PIECES_KEPT = 96      # the made pieces kept (Meshes.piece)
# the longest wall drawn (its tile edges' distance), the widest slab and the most storeys: the compiler's bounds
# (MADE_MAX_TILES, MADE_MAX_STOREYS); the Build cuts them into pieces the game takes (made_split)
MAX_TILES = 128
MAX_LENGTH = MAX_TILES * 96.0
MAX_STOREYS = made_split.MAX_STOREYS
MAX_OPENINGS = 64
MIN_LENGTH = 24 + 2 * frac_wall.RECIPE['endInset']
SLOTS = 6
SLAB_SLOTS = 2
GROUND_SLOTS = 1
MAX_HOLES = 256


class GeneratedError(ValueError):
    pass


def donor_look(kind, look):
    """A look named by its donor, checked and in one spelling ({mesh, measure}, a ground look's also its material);
    GeneratedError when malformed."""
    try:
        looks.check_look(kind, look)
    except looks.LookError as error:
        raise GeneratedError(str(error))
    return {k: look[k] for k in ('mesh', 'material', 'measure') if k in look}


def with_recipe(kind, numbers):
    """The numbers with their donor look's recipe put in (looks.resolve, from the catalogues), and how many sections
    the piece has: (numbers, sections or None for a look id's). GeneratedError for a donor look no catalogue holds."""
    look = numbers.get('look')
    sections = None
    if isinstance(look, dict):
        try:
            resolved = looks.resolve(kind, look)
        except looks.LookError as error:
            raise GeneratedError('%s (the Build measures it from its donor)' % error)
        numbers, sections = dict(numbers, look=resolved), int(resolved['recipe'].get('sections') or 0) or None
    if kind == 'wall' and isinstance(numbers.get('sides'), dict):
        # (a face showing a side of another look, the wall faces from any look plan: that look's recipe too, its
        # sections after the wall's own, one look's once: wall_profile.faced)
        try:
            sides = looks.resolved_faces(numbers['sides'])
            others = wall_profile.other_faces(sides)
        except ValueError as error:
            raise GeneratedError(str(error))
        if others:
            extra = {o['mesh']: int(o['recipe'].get('sections') or 6) for o, _ in others.values()}
            numbers, sections = dict(numbers, sides=sides), (sections or SLOTS) + sum(extra.values())
    if kind == 'wall' and isinstance(numbers.get('trims'), dict):
        # (a face's trims of another look: that look's recipe and sections, after the faces' looks, one look's once)
        try:
            trims = looks.resolved_faces(numbers['trims'])
            taken = {o['mesh'] for o, _ in wall_profile.other_faces(numbers.get('sides')).values()}
            found = [v[0] for v in wall_profile.face_trims(trims).values() if v != wall_profile.NO_TRIMS and v[0]]
        except ValueError as error:
            raise GeneratedError(str(error))
        extra = {}
        for look in found:
            if look['mesh'] not in taken and look['mesh'] not in extra:
                extra[look['mesh']] = int(look['recipe'].get('sections') or 6)
        numbers = dict(numbers, trims=trims)
        if extra:
            sections = (sections or SLOTS) + sum(extra.values())
    return numbers, sections


def free_text(text):
    """Whether a request's numbers (JSON `text`) are in the free form (the custom geometry improvements plan, section
    10.2: `free: 1`); False for anything else, which the older parsers then say what is wrong with."""
    try:
        numbers = json.loads(text)
    except (TypeError, ValueError):
        return False
    return isinstance(numbers, dict) and numbers.get('free') == 1


def free_numbers(kind, text):
    """A free-form piece's numbers (`kind` 'wall', 'slab' or 'ground') from the request's JSON, their donor look in
    one spelling, checked by the generator's own check of the free form (check_free), in one spelling for the cache's
    key: the numbers as the page sends them (made_free.js freeNumbers). GeneratedError when malformed."""
    numbers = json.loads(text)
    if isinstance(numbers.get('look'), dict):
        numbers = dict(numbers, look=donor_look(kind, numbers['look']))
    elif 'look' in numbers and numbers['look'] == {'wall': frac_wall.DEFAULT_LOOK, 'slab': frac_slab.DEFAULT_LOOK,
                                                   'ground': ground_shapes.DEFAULT_LOOK}[kind]:
        numbers = {k: v for k, v in numbers.items() if k != 'look'}
    if kind == 'wall':
        ends = numbers.get('ends')
        if ends is not None and (not isinstance(ends, list) or len(ends) != 2):
            raise GeneratedError("a wall's ends are two")
        if 'sides' in numbers:
            # (the sides of its look its faces show, or of other looks, in the tidy spelling: the same wall is the same
            # key)
            own = numbers.get('look')
            try:
                sides = wall_profile.tidy_sides(numbers['sides'], own=own.get('mesh') if isinstance(own, dict) else None)
            except ValueError as error:
                raise GeneratedError(str(error))
            numbers = {k: v for k, v in numbers.items() if k != 'sides'}
            if sides:
                numbers['sides'] = sides
        if 'trims' in numbers:
            # (each face's trims, apart from what it shows, in the one spelling: wall_profile.tidy_trims)
            own = numbers.get('look')
            try:
                trims = wall_profile.tidy_trims(numbers['trims'], own=own.get('mesh') if isinstance(own, dict) else None)
            except ValueError as error:
                raise GeneratedError(str(error))
            numbers = {k: v for k, v in numbers.items() if k != 'trims'}
            if trims:
                numbers['trims'] = trims
    generator = {'wall': frac_wall, 'slab': frac_slab, 'ground': ground_shapes}[kind]
    if not hasattr(generator, 'check_free'):
        raise GeneratedError('this editor makes no free-form %s yet' % kind)
    try:
        built = with_recipe(kind, numbers)[0]
        # (a wall or slab is checked piece by piece, as the Build cuts it: one piece is at most the splitter's chunk; a
        # wall's posts' form on the whole first, which its pieces' share would pass over: their count piece by piece)
        if kind == 'wall':
            frac_wall.posts_of(numbers, most=None)
            pieces = [n for _, _, n in made_split.wall_pieces(built, wall_look_storeys, wall_heights)]
        elif kind == 'slab':
            if not made_split.slab_left(built):
                raise ValueError("the slab's holes leave none of it")
            pieces = [n for _, _, n in made_split.slab_pieces(built)]
        else:
            pieces = [built]
        for piece in pieces:
            generator.check_free(piece)
    except (ValueError, TypeError, KeyError) as error:
        raise GeneratedError(str(error))
    return numbers


def wall_numbers(text):
    """The wall's numbers from the request's JSON, checked, in one spelling (the cache's key): dict(x0, x1, openings,
    seed), storeys when given (1 to MAX_STOREYS; a look id's 2, the default, is left out), ends when one is joined
    (two free ends are left out) and posts when it has some (the strips at its joints, the holding floors plan's Part D:
    frac_wall.posts_of; their count is each piece's, check_piece_posts). GeneratedError when malformed."""
    try:
        wall = json.loads(text)
    except (TypeError, ValueError):
        raise GeneratedError('the wall is not JSON')
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)  # noqa: E731
    if not isinstance(wall, dict) or not num(wall.get('x0')) or not num(wall.get('x1')):
        raise GeneratedError('a wall needs its ends, x0 and x1')
    x0, x1 = float(wall['x0']), float(wall['x1'])
    if not MIN_LENGTH <= x1 - x0 <= MAX_LENGTH:
        raise GeneratedError('a wall drawn here is %d to %d long' % (MIN_LENGTH, MAX_LENGTH))
    seed = wall.get('seed', 1)
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise GeneratedError('a wall\'s seed is a whole number')
    openings = wall.get('openings') or []
    if not isinstance(openings, list) or len(openings) > MAX_OPENINGS:
        raise GeneratedError('a wall has up to %d openings' % MAX_OPENINGS)
    out = []
    for o in openings:
        if not (isinstance(o, dict) and all(num(o.get(k)) for k in ('x0', 'x1', 'z0', 'z1'))
                and x0 <= o['x0'] < o['x1'] <= x1 and o['z0'] < o['z1']):
            raise GeneratedError('an opening outside its wall or of no size')
        out.append({k: float(o[k]) for k in ('x0', 'x1', 'z0', 'z1')})
    storeys = wall.get('storeys')
    if storeys is not None and (not isinstance(storeys, int) or isinstance(storeys, bool)
                                or not 1 <= storeys <= MAX_STOREYS):
        raise GeneratedError('a wall has 1 to %d storeys' % MAX_STOREYS)
    # its end styles where it is joined to another made wall (custom geometry plan, M3 item 2): two free ends left out
    ends = wall.get('ends', ['free', 'free'])
    if not isinstance(ends, list) or len(ends) != 2 or any(not isinstance(e, str) or e not in frac_wall.END_INSETS for e in ends):
        raise GeneratedError("a wall's ends are each %s" % ', '.join(frac_wall.END_INSETS))
    # its look (M4 item 1): the default left out; or named by its donor (M4)
    look = wall.get('look', frac_wall.DEFAULT_LOOK)
    if isinstance(look, dict):
        look = donor_look('wall', look)
    elif look not in frac_wall.LOOKS:
        raise GeneratedError('a wall\'s look is one of %s, or its donor {mesh, measure}' % ', '.join(frac_wall.LOOKS))
    if storeys == 2 and not isinstance(look, dict):
        storeys = None
    try:
        posts = [list(s) for s in frac_wall.posts_of(wall, most=None)]
    except ValueError as error:
        raise GeneratedError(str(error))
    return dict(x0=x0, x1=x1, openings=out, seed=seed, **({'storeys': storeys} if storeys is not None else {}),
                **({'ends': list(ends)} if ends != ['free', 'free'] else {}),
                **({'look': look} if look != frac_wall.DEFAULT_LOOK else {}), **({'posts': posts} if posts else {}))


def slab_numbers(text):
    """A slab's numbers from the JSON `text`, checked (whole tiles, 1 to MAX_TILES each way, and each piece the Build
    cuts it into by frac_slab.check: holes of whole tiles inside it; at most MAX_HOLES holes), in the form frac_slab.build
    takes: x0, x1, y0, y1, holes, seed, and its look when it is not the first."""
    try:
        slab = json.loads(text)
    except (TypeError, ValueError):
        raise GeneratedError('a slab is its numbers as JSON')
    if not isinstance(slab, dict):
        raise GeneratedError('a slab is its numbers as JSON')
    holes = slab.get('holes') or []
    if not isinstance(holes, list) or len(holes) > MAX_HOLES:
        raise GeneratedError('a slab has at most %d holes' % MAX_HOLES)
    def number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    if not all(number(slab.get(k)) for k in ('x0', 'x1', 'y0', 'y1')) or \
            not all(isinstance(h, dict) and all(number(h.get(k)) for k in ('x0', 'x1', 'y0', 'y1')) for h in holes):
        raise GeneratedError("a slab's footprint and holes are numbers")
    out = dict(x0=float(slab['x0']), x1=float(slab['x1']), y0=float(slab['y0']), y1=float(slab['y1']),
               holes=[{k: float(h[k]) for k in ('x0', 'x1', 'y0', 'y1')} for h in holes], seed=slab.get('seed', 1))
    look = slab.get('look', frac_slab.DEFAULT_LOOK)
    if isinstance(look, dict):
        out['look'] = donor_look('slab', look)
    elif look != frac_slab.DEFAULT_LOOK:
        out['look'] = look
    if not all(1 <= round((out[b] - out[a]) / 96.0) <= MAX_TILES for a, b in (('x0', 'x1'), ('y0', 'y1'))):
        raise GeneratedError('a slab drawn here is 1 to %d tiles each way' % MAX_TILES)
    try:
        # a slab cut into pieces drops the pieces its holes cover whole, so the whole slab is asked first: one its
        # holes leave none of is said, not drawn as nothing (the compiler leaves it out with the same words)
        if not made_split.slab_left(out):
            raise ValueError("the slab's holes leave none of it")
        for _, _, piece in made_split.slab_pieces(with_recipe('slab', out)[0]):
            frac_slab.check(piece)
    except ValueError as error:
        raise GeneratedError(str(error))
    return out


def check_piece_posts(pieces):
    """Each piece's posts (the numbers of the pieces the Build cuts a wall into, made_split.wall_pieces) at most
    frac_wall.MAX_POSTS, as the Build takes them: a long wall's strips are counted piece by piece, as the compiler gives
    them (review of the holding floors branch, finding 12). GeneratedError for a piece of more."""
    for numbers in pieces:
        try:
            frac_wall.posts_of(numbers)
        except ValueError as error:
            raise GeneratedError(str(error))


def joined(parts):
    """viewer_mesh's meshes [(mesh, (dx, dy, dz): its place in game axes)] as one mesh, each slot's triangles in one
    section, in slot order."""
    if len(parts) == 1 and not any(parts[0][1]):
        return parts[0][0]
    out = dict(positions=[], normals=[], tangents=[], uvs=[[], []], colors=[], indices=[], sections=[])
    by_slot = {}
    for mesh, (dx, dy, dz) in parts:
        # One drawn mesh may be several actors in the package. Keep their local cutaway bounds
        # in game axes, including the offsets from made_split.
        if 'floorBox' in mesh:
            out.setdefault('floorBoxes', []).append([v + d for v, d in zip(mesh['floorBox'], (dx, dx, dy, dy, dz, dz))])
        base = len(out['positions']) // 3
        p = mesh['positions']
        for i in range(0, len(p), 3):
            out['positions'].extend((p[i] + dx, p[i + 1] + dz, p[i + 2] + dy))     # (the page's axes: x z y)
        for key in ('normals', 'tangents', 'colors'):
            out[key].extend(mesh[key])
        for channel in range(2):
            out['uvs'][channel].extend(mesh['uvs'][channel])
        for s in mesh['sections']:
            by_slot.setdefault(s['slot'], []).extend(v + base for v in mesh['indices'][s['first']:s['first'] + s['count']])
    for slot in sorted(by_slot):
        out['sections'].append(dict(slot=slot, first=len(out['indices']), count=len(by_slot[slot])))
        out['indices'].extend(by_slot[slot])
    return out


def blasts_of(text):
    """A piece's blasts from the JSON `text` ('' for none), checked (made_blasts.check)."""
    if not text:
        return []
    try:
        return made_blasts.check(json.loads(text))
    except (TypeError, ValueError) as error:
        raise GeneratedError('its blasts: %s' % error)


def wall_look_storeys(numbers):
    """(its look's own storeys, whether a wall one storey tall can be made in it) of a wall whose look is resolved."""
    own = frac_wall.storeys_of(frac_wall.look_of(numbers))
    return max(own), max(own) > 1 and 1 in own


def wall_heights(numbers):
    """A wall's bottom and top in its frame, its look resolved (frac_wall.shaped)."""
    R = frac_wall.shaped(numbers)
    return float(R['bottom']), float(R['top'])


def ground_numbers(text):
    """A ground shape's numbers from the JSON `text`, checked (ground.check), in one spelling: shape, x0, x1, y0, y1,
    height (a block's, ramp's or rock's), seed (a rock's), and its look when it is not the first."""
    try:
        g = json.loads(text)
    except (TypeError, ValueError):
        raise GeneratedError('a ground shape is its numbers as JSON')
    if not isinstance(g, dict):
        raise GeneratedError('a ground shape is its numbers as JSON')
    if isinstance(g.get('look'), dict):
        g = dict(g, look=donor_look('ground', g['look']))
    try:
        ground_shapes.check(with_recipe('ground', g)[0])
    except (ValueError, TypeError) as error:
        raise GeneratedError(str(error))
    out = dict(shape=g['shape'], **{k: float(g[k]) for k in ('x0', 'x1', 'y0', 'y1')})
    if g['shape'] != 'patch':
        out['height'] = float(g['height'])
    if g['shape'] == 'rock':
        out['seed'] = int(g['seed'])
        if g.get('points') is not None:
            out['points'] = [[float(v) for v in p] for p in g['points']]
    if g.get('look', ground_shapes.DEFAULT_LOOK) != ground_shapes.DEFAULT_LOOK:
        out['look'] = g['look']
    return out


def painted_glb(shape):
    """The ground path in viewer_mesh, preserving native UV and colour precision.
    Keep the arrays packed through to the GLB writer. Index and attribute types stay identical."""
    import baked_paint
    if baked_paint.is_baked(shape.get('surfacePaint')):
        return glb_bytes(viewer_mesh(ground_shapes.build(shape)))
    import numpy as np
    m = ground_shapes.paint_arrays(shape)
    def floats(values):
        return memoryview(np.ascontiguousarray(values, dtype='<f4').reshape(-1))
    normal = (m['normals'].astype(np.float64) - 127.5) / 127.5
    tangent = (m['tangents'].astype(np.float64) - 127.5) / 127.5
    tangent[:, 3] = -normal[:, 3]
    indices = memoryview(np.ascontiguousarray(m['indices'], dtype='<u4').reshape(-1))
    return glb_bytes(dict(positions=floats(m['positions'][:, [0, 2, 1]]),
                          normals=floats(normal[:, [0, 2, 1]]), tangents=floats(tangent[:, [0, 2, 1, 3]]),
                          uvs=[floats(m['uv'][:, j]) for j in range(2)],
                          colors=floats(m['colours'][:, [2, 1, 0, 3]] / 255.0), indices=indices,
                          sections=m['sections']))


def viewer_mesh(built, gone=()):
    """frac_wall.build's mesh in the form mesh.write_glb writes (mesh.read_mesh's: the page's axes, x z y), every slot
    with triangles: an empty one gets a triangle of no area at the middle of the wall's box (inside it). `gone`: the
    fragments left out (made_blasts.hidden)."""
    lod = built['mesh']['lods'][0]
    if gone:
        indices, sections = [], []
        for slot, kept in made_blasts.kept_indices(lod, gone):
            sections.append(dict(slot=slot, first=len(indices), count=len(kept)))
            indices.extend(kept)
    else:
        indices = list(lod['indices'][1])
        sections = [dict(slot=s['slot'], first=s['first'], count=3 * s['triangles']) for s in lod['sections']]
    out = dict(positions=[], normals=[], tangents=[], uvs=[[], []], colors=[], indices=indices, sections=sections)
    if built['mesh'].get('fractured') and built.get('fragments'):
        boxes = [f['box'] for f in built['fragments']]
        out['floorBox'] = [(max if k % 2 else min)(b[k] for b in boxes) for k in range(6)]
    empty = [s for s in out['sections'] if not s['count']]
    for (x, y, z), (tangent, normal, uvs), colour in zip(lod['positions'], lod['vertices'], lod['colours']):
        t = [(v - 127.5) / 127.5 for v in tangent]
        n = [(v - 127.5) / 127.5 for v in normal]
        out['positions'].extend((x, z, y))
        out['normals'].extend((n[0], n[2], n[1]))
        out['tangents'].extend((t[0], t[2], t[1], -n[3]))
        for channel in range(2):
            out['uvs'][channel].extend(uvs[channel])
        b, g, r, a = colour
        out['colors'].extend((r / 255, g / 255, b / 255, a / 255))
    if empty:
        n = len(out['positions']) // 3
        middle = [(lo + hi) / 2 for lo, hi in zip(*(map(min, zip(*lod['positions'])), map(max, zip(*lod['positions']))))]
        out['positions'].extend((middle[0], middle[2], middle[1]))
        out['normals'].extend((0.0, 1.0, 0.0))
        out['tangents'].extend((1.0, 0.0, 0.0, 1.0))
        for channel in range(2):
            out['uvs'][channel].extend((0.0, 0.0))
        out['colors'].extend((1.0, 1.0, 1.0, 1.0))
        # the sections stay in slot order, each empty one a triangle at the new vertex, after the real ones
        for s in empty:
            s['first'] = len(out['indices'])
            s['count'] = 3
            out['indices'].extend((n, n, n))
        out['sections'].sort(key=lambda s: s['slot'])
    return out


class _Bytes:
    """What mesh.write_glb writes to, kept in memory."""
    data = b''

    def write_bytes(self, data):
        self.data = data


# The files that decide a made shape's mesh file beyond its generator's (made_store.SOURCES): this module (the meshes
# joined, the fragments left out) and the mesh writer. Relative to tools.
PAGE_SOURCES = ('viewer/generated.py', 'viewer/mesh.py')


def page_key(key):
    """What a made shape's mesh file is kept under in the store (made_store 'page'): the digest of PAGE_SOURCES and
    the mesh's key, so a change to this module or the writer never serves an old file."""
    return made_store.code_digest(HERE.parent, PAGE_SOURCES).hex() + '|' + key


class Meshes:
    """The made walls' and slabs' mesh files, by their numbers."""

    def __init__(self, size=CACHE_SIZE, slow=SLOW, slow_bytes=SLOW_BYTES):
        self.size = size
        self.slow, self.slow_bytes = slow, slow_bytes
        self.kept = OrderedDict()
        self.slow_kept = OrderedDict()      # the meshes that took SLOW or more to make (made)
        self.piece_kept = OrderedDict()     # (maker, a piece's numbers) -> its build (piece)
        self.lock = threading.Lock()
        self.shell_turn = threading.Lock()  # one made shape made at a time (shell)
        self.painted = OrderedDict()       # byte-limited separately from the small shape cache

    def kept_mesh(self, key):
        """The mesh kept under `key` (quick or slow), now the most lately used of its kind; None where none is."""
        with self.lock:
            for store in (self.kept, self.slow_kept):
                if key in store:
                    store.move_to_end(key)
                    return store[key]
        return None

    def keep_slow(self, key, data):
        """`data` kept among the slow meshes, the most lately used SLOW_BYTES of them (the lock held)."""
        self.slow_kept[key] = data
        while len(self.slow_kept) > 1 and sum(len(d) for d in self.slow_kept.values()) > self.slow_bytes:
            self.slow_kept.popitem(last=False)

    def piece(self, build, numbers):
        """build(numbers), kept (PIECES_KEPT): a long or tall made wall is cut into pieces, and the page asks for the
        whole wall at each step of a handle's drag; a gap moved changes only the pieces it is in, so the rest are not
        made again (19 November 2026: gap edits on a wall of 29 tiles and six storeys were slow)."""
        key = (build.__module__, build.__name__, json.dumps(numbers, sort_keys=True))
        with self.lock:
            if key in self.piece_kept:
                self.piece_kept.move_to_end(key)
                return self.piece_kept[key]
        built = build(numbers)
        with self.lock:
            self.piece_kept[key] = built
            while len(self.piece_kept) > PIECES_KEPT:
                self.piece_kept.popitem(last=False)
        return built

    def pieces(self, build, cut, blasts=(), slab=False):
        """A build of each piece the Build cuts a piece into (`cut`: [(dx, dy, dz, numbers)]), as one mesh; with the
        fragments `blasts` knock out (each piece's in its frame) left out."""
        def made():
            out = []
            for dx, dy, dz, numbers in cut:
                built = self.piece(build, numbers)
                span = [(0.0, numbers['x1'] - numbers['x0'])] + ([(0.0, numbers['y1'] - numbers['y0'])] if slab else [None])
                mine = made_blasts.for_piece(blasts, (dx, dy, dz), span) if blasts else []
                out.append((built, (dx, dy, dz), made_blasts.hidden(built, mine)))
            return out
        return made

    def fracwall(self, text, blasts=''):
        """The GLB of the wall whose numbers are the JSON `text`, broken by `blasts` (JSON, '' for none)."""
        wall = free_numbers('wall', text) if free_text(text) else wall_numbers(text)
        blasts = blasts_of(blasts)
        key = json.dumps(wall, sort_keys=True) + ('|' + json.dumps(blasts) if blasts else '')
        kept = self.kept_mesh(key)
        if kept is not None:
            return kept
        built, sections = with_recipe('wall', wall)
        try:
            cut = made_split.wall_pieces(built, wall_look_storeys, wall_heights, ends=True)
        except ValueError as error:
            raise GeneratedError('the wall could not be made: %s' % error)
        check_piece_posts([n for _, _, n in cut])
        # (a piece of a cut wall is in its own frame, from 0: put at its start in the wall's)
        cut = [(0.0, 0.0, 0.0, built)] if len(cut) == 1 else [(built['x0'] + dx, 0.0, dz, n) for dx, dz, n in cut]
        return self.made(key, self.pieces(frac_wall.build, cut, blasts), sections or SLOTS, 'wall')

    def fracslab(self, text, blasts=''):
        """The GLB of the slab whose numbers are the JSON `text`, broken by `blasts` (JSON, '' for none)."""
        slab = free_numbers('slab', text) if free_text(text) else slab_numbers(text)
        blasts = blasts_of(blasts)
        key = 'slab:' + json.dumps(slab, sort_keys=True) + ('|' + json.dumps(blasts) if blasts else '')
        kept = self.kept_mesh(key)
        if kept is not None:
            return kept
        built, sections = with_recipe('slab', slab)
        cut = made_split.slab_pieces(built)
        cut = ([(0.0, 0.0, 0.0, built)] if len(cut) == 1
               else [(built['x0'] + dx, built['y0'] + dy, 0.0, n) for dx, dy, n in cut])
        return self.made(key, self.pieces(frac_slab.build, cut, blasts, slab=True), sections or SLAB_SLOTS, 'slab')

    def painted_slab(self, body, game):
        """Use the donor component's own vertex colours as the basis for wear."""
        import slab_preview
        return slab_preview.glb(body, game)

    def painted_ground(self, numbers):
        """POST carries the resolved path in the body. Cache by canonical content including mapping."""
        if not isinstance(numbers, dict) or numbers.get('free') != 1 or 'surfacePaint' not in numbers:
            raise GeneratedError('Expected a free ground piece with surfacePaint.')
        key = hashlib.sha256(json.dumps(numbers, sort_keys=True, separators=(',', ':')).encode()).digest()
        with self.lock:
            if key in self.painted:
                self.painted.move_to_end(key)
                return self.painted[key]
        shape = numbers
        if isinstance(numbers.get('look'), dict):
            shape = dict(numbers, look=donor_look('ground', numbers['look']))
        built, _ = with_recipe('ground', shape)
        payload = painted_glb(built)
        with self.lock:
            self.painted[key] = payload
            while len(self.painted) > self.size or sum(map(len, self.painted.values())) > 64 * 1024 * 1024:
                self.painted.popitem(last=False)
        return payload

    def ground(self, text):
        """The GLB of the ground shape whose numbers are the JSON `text`."""
        shape = free_numbers('ground', text) if free_text(text) else ground_numbers(text)
        if 'surfacePaint' in shape:
            return self.painted_ground(shape)
        key = 'ground:' + json.dumps(shape, sort_keys=True)
        kept = self.kept_mesh(key)
        if kept is not None:
            return kept
        built, sections = with_recipe('ground', shape)
        return self.made(key, lambda: [(ground_shapes.build(built), (0.0, 0.0, 0.0), [])], sections or GROUND_SLOTS,
                         'ground shape')

    def shell(self, numbers):
        """The GLB of the made shape whose numbers are `numbers` (made shells plan: the request's body, already
        parsed), a section a skin in order."""
        try:
            made_shell.check(numbers)
        except made_shell.ShellError as error:
            raise GeneratedError('%s (%s)' % (error, error.code))
        key = 'shell:' + made_shell.canonical(numbers)
        kept = self.kept_mesh(key)
        if kept is not None:
            return kept
        # Its mesh file as this code made it before, kept on disk (made_store 'page'; with no store folder nothing is
        # read or written): a server started again reads it rather than build the shape's meshes from its kept faces
        # (a ground shape of 56,000 faces: 3 s to build, 0.1 s to read).
        stored = page_key(key)
        kept = made_store.read('page', stored)
        if isinstance(kept, bytes):
            with self.lock:
                self.keep_slow(key, kept)
            return kept
        # One shape is made at a time: a page asks for a project's every shape at once, each request on a thread of
        # its own, and pure Python made together takes turns at every step (a project's twelve shapes, three of them
        # ground of 50,000 faces: 88 s one after another, 200 s together).
        with self.shell_turn:
            kept = self.kept_mesh(key)      # (asked for twice: made by the request before this one)
            if kept is not None:
                return kept
            # (a shape too large for one mesh is drawn as all the meshes the Build makes of it: made_shell.build_all)
            data = self.made(key, lambda: [(out, (0.0, 0.0, 0.0), []) for out in made_shell.build_all(numbers)],
                             len(numbers['skins']), 'made shape')
        made_store.write('page', stored, data)
        return data

    def ground_corners(self, text):
        """A rock's points and corners (ground.rock_corners) for the editor's blue dots: {points: [[x, y, z]],
        corners: [index]}."""
        shape = free_numbers('ground', text) if free_text(text) else ground_numbers(text)
        try:
            points, corners = ground_shapes.rock_corners(with_recipe('ground', shape)[0])
        except ValueError as error:
            raise GeneratedError(str(error))
        return dict(points=[[round(v, 4) for v in p] for p in points], corners=corners)

    def made(self, key, build, slots, what):
        started = time.monotonic()
        try:
            built = build()
        except GeneratedError:
            raise
        except Exception as error:      # (a recipe the generator can't make: said, not a dropped answer)
            raise GeneratedError('the %s could not be made: %s' % (what, error))
        mesh = joined([(viewer_mesh(b, gone), at) for b, at, gone in built])
        if len(mesh['sections']) != slots:
            # the page binds the parts to the materials in slot order
            raise GeneratedError('the %s has %d slots, not %d' % (what, len(mesh['sections']), slots))
        sink = _Bytes()
        write_glb(mesh, sink)
        took = time.monotonic() - started
        with self.lock:
            if took >= self.slow:
                # (a long made shape took half a minute to make: a project of 83 made pieces, ten of them such
                # shapes, pushed every one out of the last CACHE_SIZE and made them all again at each opening)
                self.keep_slow(key, sink.data)
            else:
                self.kept[key] = sink.data
                while len(self.kept) > self.size:
                    self.kept.popitem(last=False)
        return sink.data
