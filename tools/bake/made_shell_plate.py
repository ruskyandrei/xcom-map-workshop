"""A made shape's plate (made shells plan, 3.1): an outline with holes, cut flat between two heights, in the part's own
frame (its plane the frame's x and y).

  outline   [[x, y, {arc?, crease?, skin?}] ...] (made_shell_profile.py's line options; any way round)
  holes     [[[x, y, {...}] ...] ...] inside it
  z0, z1    its bottom and top (z0 <= z1; equal: a plate of no thickness, its top alone, facing up)
  faces     which of 'top', 'bottom' and 'edge' it has (left out, all three; a plate of no thickness, its top)
  skin      its top's and bottom's skin; an outline stretch's own `skin` is its edge's (left out, `edgeSkin`, else
            `skin`)

The top and bottom are cut into convex pieces (outline.convex_pieces) and laid flat in their skin's texture: u and v
from x and y over its repeat, turned by its map's `turn` (degrees) about its `origin`, the bottom seen from below. The
edge runs round the outline and each hole: u along it (its length over the skin's repeat), v down it; its arcs are
smooth, its corners creases unless a point says otherwise. The lightmap has a chart for the top, one for the bottom
and one for each smooth run of the edge.

Each piece of the top and the bottom, and each face of the edge, carries a cut of its own (made_shell.py cuts a plate
too large for one mesh between them)."""
import itertools
import math

import made_shell_profile as prof
import outline


def check(part, skins, what):
    """A plate's numbers checked (made_shell_profile.ProfileError)."""
    prof.check_line(part.get('outline'), True, "%s's outline" % what, skins, least=3)
    holes = part.get('holes') or []
    if not isinstance(holes, list):
        raise prof.ProfileError('holes', '%s: its holes are a list of outlines' % what)
    for k, h in enumerate(holes):
        prof.check_line(h, True, "%s's hole %d" % (what, k), skins, least=3)
    for key in ('z0', 'z1'):
        if not prof._num(part.get(key)):
            raise prof.ProfileError('height', '%s needs its %s, a number' % (what, key))
    if part['z1'] < part['z0']:
        raise prof.ProfileError('height', '%s: its top z1 is under its bottom z0' % what)
    faces = part.get('faces', ['top', 'bottom', 'edge'])
    if not (isinstance(faces, list) and faces and all(f in ('top', 'bottom', 'edge') for f in faces)):
        raise prof.ProfileError('faces', "%s: its faces are some of 'top', 'bottom' and 'edge'" % what)
    for key in ('skin', 'edgeSkin'):
        if key in part and not (isinstance(part[key], int) and not isinstance(part[key], bool) and 0 <= part[key] < skins):
            raise prof.ProfileError('skin', '%s: its %s is one of the record\'s skins' % (what, key))
    try:
        outline.triangulate(_line(part['outline'], 1.5), [_line(h, 1.5) for h in holes])
    except ValueError as error:
        raise prof.ProfileError('outline', '%s: %s' % (what, error))


def size(part, at):
    """What the plate comes to, from its numbers with nothing made (made_shell.limits_problem, before they are
    checked): dict(triangles, pieces, points, area) as made_shell_sweep.size gives them, `points` the outline's and its
    holes' together (they are filled as one ring)."""
    holes = [h for h in part.get('holes') if isinstance(h, list)] if isinstance(part.get('holes'), list) else []
    lines = [prof.line_size(part.get('outline'), True, at['lines'])] + [prof.line_size(h, True, at['lines'])
                                                                         for h in holes]
    points = sum(sum(line['chords']) for line in lines)
    z0 = float(part['z0']) if prof._num(part.get('z0')) else 0.0
    z1 = float(part['z1']) if prof._num(part.get('z1')) else z0
    box = lines[0]['box'] or [0.0, 0.0, 0.0, 0.0]
    tris = 2 * (points + 2 * len(holes)) + 2 * points
    faces = part.get('faces') if isinstance(part.get('faces'), list) else ['top', 'bottom', 'edge']
    area = ((('top' in faces) + ('bottom' in faces)) * (box[1] - box[0]) * (box[3] - box[2])
            + ('edge' in faces) * sum(line['length'] for line in lines) * abs(z1 - z0))
    pieces = 0.0
    if at['mode'] not in ('none', 'given'):
        pieces = sum(sum(prof.line_size(line, True, at['collision'])['chords'])
                     for line in [part.get('outline')] + holes) + 2 * len(holes)
    return dict(triangles=tris, pieces=pieces, points=points, area=area)


def _line(points, tolerance):
    return prof.dense(points, True, tolerance)


def _flat_uv(skin, x, y, below=False):
    m = skin.get('map') or {}
    r = m.get('repeat', 256.0)
    ru, rv = (float(r), float(r)) if isinstance(r, (int, float)) else (float(r[0]), float(r[1]))
    ox, oy = (float(v) for v in m.get('origin', [0.0, 0.0]))
    a = math.radians(float(m.get('turn', 0.0)))
    c, s = math.cos(a), math.sin(a)
    dx, dy = x - ox, y - oy
    u, v = dx * c + dy * s, -dx * s + dy * c
    off = m.get('offset', [0.0, 0.0])
    return ((-u if below else u) / ru + float(off[0]), v / rv + float(off[1]))


def build(part, out, skins, tolerance, index):
    """The plate's faces added to `out` (made_shell.Surface) in the part's frame, each piece of its top and its bottom
    and each face of its edge with a cut of its own, (index, 0, j) in the order they are made (made_shell.groups keeps
    a plate's cuts together in one mesh where they fit, as (index, 0), and shares them out where they don't)."""
    z0, z1 = float(part['z0']), float(part['z1'])
    made = itertools.count()

    def next_cut():
        out.cut = (index, 0, next(made))
    thin = z1 - z0 < 1e-6
    faces = part.get('faces', ['top'] if thin else ['top', 'bottom', 'edge'])
    if thin:
        faces = [f for f in faces if f == 'top'] or ['top']
    ring = outline.counter_clockwise(_line(part['outline'], tolerance))
    holes = [outline.clockwise(_line(h, tolerance)) for h in part.get('holes') or []]
    skin_index = int(part.get('skin', 0))
    skin = skins[skin_index]
    pieces = outline.convex_pieces(ring, holes)
    lo = (min(p[0] for p in ring), min(p[1] for p in ring))
    hi = (max(p[0] for p in ring), max(p[1] for p in ring))
    for face, z, normal in (('top', z1, (0.0, 0.0, 1.0)), ('bottom', z0, (0.0, 0.0, -1.0))):
        if face not in faces:
            continue
        chart = ('plate', index, face)
        out.chart(chart, hi[0] - lo[0], hi[1] - lo[1])
        for piece in pieces:
            next_cut()
            pts = piece if face == 'top' else list(reversed(piece))
            corners = [(x, y, z) for x, y in pts]
            uv = [_flat_uv(skin, x, y, below=face == 'bottom') for x, y in pts]
            cuv = [((x - lo[0]) if face == 'top' else (hi[0] - x), y - lo[1]) for x, y in pts]
            out.flat(corners, normal, skin_index, uv, chart, cuv)
    if 'edge' in faces and not thin:
        edge_default = int(part.get('edgeSkin', skin_index))
        for loop_index, (points, is_hole) in enumerate([(part['outline'], False)] + [(h, True) for h in part.get('holes') or []]):
            # the loop's options kept with its points: counter-clockwise for the outline, clockwise for a hole, so the
            # edge faces away from the plate's body on both
            area = outline.area([(p[0], p[1]) for p in points])
            pts = list(points) if (area >= 0) != is_hole else _reversed_line(points)
            edges, runs = prof.expand(_with_default_skin(pts, edge_default), True, tolerance)
            for e in edges:
                next_cut()
                sk = skins[e['skin']]
                m = sk.get('map') or {}
                r = m.get('repeat', 256.0)
                ru, rv = (float(r), float(r)) if isinstance(r, (int, float)) else (float(r[0]), float(r[1]))
                off = m.get('offset', [0.0, 0.0])
                a, b = e['a'], e['b']
                corners = [(a[0], a[1], z1), (a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1)]
                normals = [(e['na'][0], e['na'][1], 0.0), (e['na'][0], e['na'][1], 0.0),
                           (e['nb'][0], e['nb'][1], 0.0), (e['nb'][0], e['nb'][1], 0.0)]
                ua, ub = e['ta'] / ru + float(off[0]), e['tb'] / ru + float(off[0])
                va, vb = -z1 / rv + float(off[1]), -z0 / rv + float(off[1])
                uv = [(ua, va), (ua, vb), (ub, vb), (ub, va)]
                chart = ('plate-edge', index, loop_index, e['run'])
                out.chart(chart, runs[e['run']], z1 - z0)
                cuv = [(e['ta'], 0.0), (e['ta'], z1 - z0), (e['tb'], z1 - z0), (e['tb'], 0.0)]
                # (the edge faces outward: its right going round counter-clockwise; its quad wound by assemble)
                out.quad(corners, normals, e['skin'], uv, chart, cuv)


def _reversed_line(points):
    """A closed line's points in the other order, each stretch's options moved with it (a stretch from k to k+1
    becomes the stretch from k+1 to k, its bulge turned the other way)."""
    n = len(points)
    out = []
    for k in range(n):
        p = points[(n - k) % n]          # the point; the stretch now leaving it is the one that came into it
        came = points[(n - k - 1) % n]   # the point that stretch started from
        o = dict(prof.options(came))
        po = prof.options(p)
        new = {}
        if 'arc' in o:
            new['arc'] = -o['arc']
        for key in ('skin', 'band'):
            if key in o:
                new[key] = o[key]
        if 'crease' in po:
            new['crease'] = po['crease']
        out.append([p[0], p[1], new] if new else [p[0], p[1]])
    return out


def _with_default_skin(points, skin):
    """The line with its first stretch's skin given where none is (so a stretch left without one takes `skin`)."""
    if not points:
        return points
    first = list(points[0])
    o = dict(prof.options(first))
    o.setdefault('skin', skin)
    return [[first[0], first[1], o]] + [list(p) for p in points[1:]]


def collision(part, tolerance, thickness, index):
    """The plate's collision as convex pieces' corners [[(x, y, z)]]: each convex piece of its simplified outline,
    from its bottom to its top (a plate of no thickness: `thickness` under its top)."""
    z0, z1 = float(part['z0']), float(part['z1'])
    if z1 - z0 < 1.0:
        z0 = z1 - thickness
    ring = outline.counter_clockwise(outline.simplify(_line(part['outline'], max(tolerance, 1.0)), tolerance, True))
    holes = [outline.clockwise(outline.simplify(_line(h, max(tolerance, 1.0)), tolerance, True))
             for h in part.get('holes') or []]
    try:
        pieces = outline.convex_pieces(ring, holes)
    except ValueError:
        # (the simplified outline crossing a hole: the drawn one's pieces)
        pieces = outline.convex_pieces(outline.counter_clockwise(_line(part['outline'], tolerance)),
                                       [outline.clockwise(_line(h, tolerance)) for h in part.get('holes') or []])
    return [[(x, y, z0) for x, y in p] + [(x, y, z1) for x, y in p] for p in pieces]
