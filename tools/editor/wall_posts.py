"""Posts at the joints of made walls (the holding floors plan, Part D, decisions D7 to D10): where separate made walls
meet, each keeps a strip of itself by the joint that no blast breaks in battle, so a blasted building leaves posts
standing under its floors. walls.js madeWallPosts and heldStrips are the page's twins, and the join case files
(tests/wall_join_cases.json, tests/free_join_cases.json) hold the cases both pass.

A strip is a stretch [a, b] of a wall along its own frame's x, through its whole thickness and height. The Build cuts
the wall's outline at its strips' edges, makes each strip storey-high fragments and saves them in none of the wall's
damage columns and not destroyable (tools/bake/frac_wall.py, frac_walls.py): the battle takes a fragment's health only
through its columns (research/native/frac-hold.md). Where the strips go (D7), each POST long (D8):
- an L corner (two ends at an angle: the older form's 'corner' and 'butt', the free form's 'mitre'): each wall's strip
  runs POST along it from the joint's outer corner, where the two walls' outer faces cross, so together they make an
  L POST by POST outside;
- a T (a 'stem' join): the stem's strip runs POST along it from the far face of the wall it meets; that wall, and one
  in line with it through the joint (a pair end to end), each get a strip round the stem's footprint on its middle
  line (half way between its faces), POST wide, or the footprint where that is wider;
- two walls crossing between their ends (crossings, which no join lists): each a strip round the other's footprint,
  as a T's through wall has. They cross where their middle lines do, strictly between both walls' ends (the walls
  themselves, not their frames' lines: a wall whose faces stand off its line crosses where they are); walls crossing
  at under CROSS_LEAST degrees, two walls the joins join, and two with an end of each within REACH of each other (the
  joins' or the point's below) are left to those;
- three or more ends at one point on one storey with no join among them (the free form leaves them square): each
  end's strip runs POST along it from its end. Each end looks at the ends there on its own storey (the walls whose
  heights overlap its wall's), so the strips do not hang on the walls' order.
None where walls meet end to end ('line'), at a free end, against one of the map's own walls, or between the pieces
the Build cuts a long wall into (made_split): the compiler works the strips out on the walls as drawn and gives each
piece its part (made_edits.MadeEdits.join_made_walls). A wall whose request has `posts: false` (its panel's Posts at
joints, D9) has none of its own; the walls it meets keep theirs. Stacked walls meet on their own storey, so their
posts stand in line. A wall's heights are those it is built with (compiler_tables.stacked_heights: an older wall
taller than its look its pieces stacked).

made_wall_posts gives each wall's strips as the rule finds them; held_strips cuts them to the wall's solid as its ends
leave it, on its frame's line or as far as a leaning end reaches past it, and drops a strip with none of the solid
in it (inside a gap: the Build cuts them so again: frac_wall.post_strips, strip_solid), so a wall whose strips hold
nothing has numbers, and a mesh, as with none."""
import math

from compiler_tables import stacked_heights, tidy, wall_heights
import frac_wall

POST = 32.0             # units along a wall from the joint's corner (D8)
REACH = 1.0             # an end within this of a point or a line meets it (made_edits.WALL_JOIN_REACH)
FLOOR = 32.0            # walls meet when their heights overlap by more than this (made_edits.WALL_JOIN_FLOOR)
CROSS_LEAST = 30.0      # degrees: walls crossing at less run along each other, and get no posts
MIN_STRIP = 1.0         # units: a strip shorter than this on a wall's solid is none
IN_LINE = math.cos(math.radians(1.0))       # two walls this nearly parallel are in line (a pair through a T's joint)
L_JOINS = ('corner', 'butt', 'mitre')


def _info(w):
    """A wall's frame and extents in plan for the rule, or None for one pitched or rolled (as the joins skip)."""
    rot = w['rotation']
    if round(rot[0]) % 65536 or round(rot[2]) % 65536:
        return None
    n = w['wall']
    yaw = round(rot[1]) * 2 * math.pi / 65536
    d = (math.cos(yaw), math.sin(yaw))
    o = (float(w['location'][0]), float(w['location'][1]))
    half = wall_heights(n)[3]
    bottom, top = stacked_heights(n)
    y0, y1 = (float(n['y0']), float(n['y1'])) if n.get('free') == 1 else (-half, half)
    x0, x1 = float(n['x0']), float(n['x1'])
    z = float(w['location'][2])
    return dict(key=w['key'], o=o, d=d, n=(-d[1], d[0]), x0=x0, x1=x1, y0=y0, y1=y1, z=(z + bottom, z + top),
                p=[(o[0] + d[0] * x, o[1] + d[1] * x) for x in (x0, x1)], own=w.get('posts', True) is not False)


def _dot(u, v):
    return u[0] * v[0] + u[1] * v[1]


def _along(w, p):
    return (p[0] - w['o'][0]) * w['d'][0] + (p[1] - w['o'][1]) * w['d'][1]


def _across(w, p):
    return (p[0] - w['o'][0]) * w['n'][0] + (p[1] - w['o'][1]) * w['n'][1]


def _face(w, y):
    """Wall w's face (or line) y across, in plan: (a point on it, its direction)."""
    return (w['o'][0] + y * w['n'][0], w['o'][1] + y * w['n'][1]), w['d']


def _middle(w):
    """Wall w's middle line, half way between its faces, in plan: (a point on it, its direction)."""
    return _face(w, (w['y0'] + w['y1']) / 2)


def _meet(p, u, q, v):
    """Where the lines p + s u and q + t v cross (None when they run alongside)."""
    det = u[0] * -v[1] - u[1] * -v[0]
    if abs(det) < 1e-9:
        return None
    rx, ry = q[0] - p[0], q[1] - p[1]
    s = (rx * -v[1] - ry * -v[0]) / det
    return (p[0] + s * u[0], p[1] + s * u[1])


def _away(w, k):
    """The way wall w runs from its end k, into the wall."""
    return w['d'] if k == 0 else (-w['d'][0], -w['d'][1])


def _floor(a, b):
    return min(a['z'][1], b['z'][1]) - max(a['z'][0], b['z'][0]) > FLOOR


def _on_line(w, p):
    """Whether the point p lies on wall w's line within REACH, between its ends or at them."""
    return abs(_across(w, p)) <= REACH and w['x0'] - REACH <= _along(w, p) <= w['x1'] + REACH


def _end_strip(k, c):
    """A strip POST long from the corner at c along the wall, into the wall from its end k."""
    return [c - POST, c] if k == 1 else [c, c + POST]


def _corner(a, k, b):
    """Wall a's strip at its end k, which meets wall b at an L: POST along a from where their outer faces cross (the
    outer face of each is the one away from the other wall)."""
    m = min((0, 1), key=lambda e: math.dist(b['p'][e], a['p'][k]))
    u, v = _away(a, k), _away(b, m)
    out_a = a['y0'] if _dot(v, a['n']) > 0 else a['y1']
    out_b = b['y0'] if _dot(u, b['n']) > 0 else b['y1']
    corner = _meet(*_face(a, out_a), *_face(b, out_b))
    return None if corner is None else _end_strip(k, _along(a, corner))


def _stem(s, k, t):
    """The stem s's strip at its end k against wall t: POST along s from where its line crosses t's far face."""
    u = _away(s, k)
    far = t['y0'] if _dot(u, t['n']) > 0 else t['y1']
    x = _meet(s['o'], s['d'], *_face(t, far))
    return None if x is None else _end_strip(k, _along(s, x))


def _footprint(w, s):
    """Wall w's strip round wall s's footprint on w's middle line (where s's faces cross it), POST wide, or the
    footprint where that is wider."""
    a = _meet(*_face(s, s['y0']), *_middle(w))
    b = _meet(*_face(s, s['y1']), *_middle(w))
    if a is None or b is None:
        return None
    lo, hi = sorted((_along(w, a), _along(w, b)))
    mid, half = (lo + hi) / 2, max(POST / 2, (hi - lo) / 2)
    return [mid - half, mid + half]


def merged(strips):
    """Strips [[a, b]] sorted, those that overlap or touch made one, each number to a millionth."""
    out = []
    for a, b in sorted(strips):
        if out and a <= out[-1][1] + 1e-6:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [[tidy(a, 6), tidy(b, 6)] for a, b in out]


def made_wall_posts(walls, joins):
    """The strips of the made walls `walls` ([dict(key, location, rotation, wall, and posts False for one whose own are
    off)]) by the rule (the module's docstring), `joins` being where they meet (made_edits.made_wall_joins(walls)):
    {key: [[a, b]] along the wall's own frame, merged, as found (they may reach past its solid: held_strips cuts
    them)}."""
    info = [i for i in (_info(w) for w in walls) if i]
    by_key = {i['key']: i for i in info}
    found = {w['key']: [] for w in walls}

    def put(w, strip):
        if strip is not None and w['own']:
            found[w['key']].append(strip)
    for a in info:
        for j in (joins.get(a['key']) or {}).get('joins') or []:
            b = by_key.get(j['other'])
            if b is None:
                continue
            if j['how'] in L_JOINS:
                put(a, _corner(a, j['end'], b))
            elif j['how'] == 'stem':
                put(a, _stem(a, j['end'], b))
                pt = a['p'][j['end']]
                for w in info:
                    if w is not a and _floor(a, w) and _on_line(w, pt) and abs(_dot(w['d'], b['d'])) >= IN_LINE:
                        put(w, _footprint(w, a))
    paired = {frozenset((key, j['other'])) for key, rec in joins.items() for j in rec.get('joins') or []}
    for x, a in enumerate(info):
        for b in info[x + 1:]:
            if not _floor(a, b) or abs(a['d'][0] * b['d'][1] - a['d'][1] * b['d'][0]) < math.sin(math.radians(CROSS_LEAST)):
                continue
            # (a joint the joins have, or ends at one point: the joins' or the point's below)
            if frozenset((a['key'], b['key'])) in paired or any(math.dist(p, q) <= REACH for p in a['p'] for q in b['p']):
                continue
            cross = _meet(*_middle(a), *_middle(b))
            if cross is None or not (a['x0'] < _along(a, cross) < a['x1'] and b['x0'] < _along(b, cross) < b['x1']):
                continue
            put(a, _footprint(a, b))
            put(b, _footprint(b, a))
    joined = {}
    for key, rec in joins.items():
        for j in rec.get('joins') or []:
            joined.setdefault((key, j['end']), set()).add(j['other'])
    posted = set()
    for x, a in enumerate(info):
        for k in (0, 1):
            pt = a['p'][k]
            # (the ends at its point on its own storey, its own among them)
            ends = [(y, m) for y, b in enumerate(info) for m in (0, 1)
                    if (y == x or _floor(a, b)) and math.dist(b['p'][m], pt) <= REACH]
            keys = {info[y]['key'] for y, _ in ends}
            if len(ends) < 3 or any(joined.get((info[y]['key'], m), set()) & keys for y, m in ends):
                continue
            mine = {y for y, _ in ends}
            if any(y not in mine and _floor(a, b) and _on_line(b, pt) for y, b in enumerate(info)):
                continue            # (a wall passing through the point: its stems are the joins')
            posted.update(ends)
    for y, m in sorted(posted):
        put(info[y], _end_strip(m, info[y]['x0'] if m == 0 else info[y]['x1']))
    return {key: merged(strips) for key, strips in found.items()}


def solid_span(wall, ends):
    """Where a made wall's solid starts and stops on its frame's line, its ends as joined (`ends`: the x0 end's and
    the x1 end's, a style or {inset, lean}; None, both free): frac_wall.solid_wall's x0 and x1."""
    _, _, inset, half = wall_heights(wall)
    styles = {'free': inset, 'line': 0.0, 'through': -half}
    ins = [styles[e] if isinstance(e, str) else float(e['inset']) for e in (ends or ('free', 'free'))]
    return float(wall['x0']) + ins[0], float(wall['x1']) - ins[1]


def end_reach(wall, ends):
    """How far past its solid on its frame's line (solid_span) a made wall's ends reach along it, the x0 end's and
    the x1 end's: a leaning end's corners stand its lean times its faces' furthest across off the line (a mitre's outer
    corner), any other end's 0."""
    _, _, _, half = wall_heights(wall)
    across = max(abs(float(wall['y0'])), abs(float(wall['y1']))) if wall.get('free') == 1 else half
    return [abs(float(e.get('lean', 0.0))) * across if isinstance(e, dict) else 0.0 for e in (ends or ('free', 'free'))]


def held_strips(strips, wall, ends):
    """The strips cut to the wall's solid on its frame's line (solid_span), or as far as a leaning end reaches past it
    (end_reach: the Build makes a strip there its end's post, frac_wall.post_strips), those left shorter than
    MIN_STRIP gone, and those with none of the solid in them (inside a gap: frac_wall.strip_solid between its bottom and
    top, a band's for a band of a stretched wall), merged: what the Build makes posts of."""
    lo, hi = solid_span(wall, ends)
    r0, r1 = end_reach(wall, ends)
    lo, hi = lo - r0, hi + r1
    bottom, top = (wall.get('band') or stacked_heights(wall)) if wall.get('free') == 1 else stacked_heights(wall)
    openings = wall.get('openings') or []
    cut = [[max(a, lo), min(b, hi)] for a, b in strips if min(b, hi) - max(a, lo) >= MIN_STRIP]
    return merged([s for s in cut if frac_wall.strip_solid(s, openings, float(bottom), float(top))])


def shifted(strips, by):
    """Strips moved `by` along (a piece of a split wall: the whole's strips in the piece's frame)."""
    return [[a - by, b - by] for a, b in strips]
