"""Made shapes ("shells", the made shells plan): a fourth kind of piece made from numbers, whose numbers describe parts
(a profile swept along a path, a flat plate cut to an outline) in the record's own frame (game units: x along, y
across, z up), each part with a place and turn of its own. One record is one mesh in the map: a plain static mesh on
a donor's template (the ground kind's way), its collision made apart from its drawn shape.

  generated: {kind: 'shell', version: 1, shell: {
    role       'structure' (the default) or 'ground': which flags, collision and checks it takes (made shells plan,
               3.4, 6.3, 6.4); geometry is the parts' alone
    skins      [{look: {mesh, material, map?, measure?}, map: {mode, repeat, offset, origin, turn}, colour?}, ...]:
               one slot each, in order. `look` names the material through a game mesh that draws it (its map where
               the base map lacks it); `map` how its texture lies: mode 'run' (a sweep's: along the path by its
               repeat, across by the profile's bands) or 'flat' (a plate's: from above, by its origin, turn and
               repeat), `repeat` world units a repeat ([along, across] or one number), `offset` [u, v]; `colour`: the
               painted colour its corners take (8 hex digits in the mesh's byte order, B G R A; left out, white);
               `seeThrough`: 'glass' (a material seen through: the record's sight off) or 'field' (seen and walked
               through, as the game's energy fields: its walking, cover, sight and mouse off), the record's own flags
               over them (tools/viewer/piece_flags.py shell_roles; its collision stays as its mode says). A glowing
               skin needs nothing of its own: a skin whose material glows, a band of it the lit strip. Map mode 'box'
               lays its texture by each face's own direction, and `paint` paints its corners by slope
               (made_shell_skin.py)
    parts     [{kind: 'sweep' | 'turn' | 'loft' | 'plate' | 'surface', at: [x, y, z], turn: [pitch, yaw, roll]
               (degrees), ...}, ...]: made_shell_sweep.py's, made_shell_turn.py's, made_shell_loft.py's,
               made_shell_plate.py's and made_shell_surface.py's numbers; a profile's thickness and lining
               made_shell_profile.py's, a sweep's, turn's and loft's openings made_shell_opening.py's; any part's
               `rough`, made_shell_rough.py's
    collision  {mode: 'shell' | 'solid' | 'none' | 'given' | 'land', tolerance, thickness, solids}: made_shell.solids;
               mode 'land' made_shell_land.py's (left out: 'land' for the ground role, else 'shell')
    light      {density}: lightmap texels a unit (left out, LIGHT_DENSITY)
    tolerance  how far a chord may stray from its arc (left out, TOLERANCE)
    cut        [k, n]: written by the compiler, never by hand: the shape is made as n meshes (MAX_VERTICES, the
               lightmap's MAX_TEXELS), and this record is the k-th (0 first)
  }}

Its limits (made shells plan, 3.3, decision D16): LIMITS, which the prefab's check (tools/viewer/prefabs.py) and the
compiler's (tools/editor/made_edits.py) hold too; a record over one is refused by the limit's name and number.

build(shell, template) gives the mesh as the Build writes it (made_mesh.assemble with a normal a corner) and its
collision elements; the editor draws the same mesh (tools/viewer/generated.py).

A shape too large for one mesh (over MAX_VERTICES, or with charts that MAX_TEXELS can't hold) is made as several
(made shells plan, 6.6): its faces are made whole, each carrying its cut (a sweep's run, a turn's step, a loft's row,
a surface's grid row, a plate's piece), and shared out between meshes by whole cuts, in order (groups: a plate's
pieces together where they fit); each mesh's charts are its own share of the
whole's, so the meshes hold the same points with the same normals and texture where they meet; the collision is made
whole and each element goes to the mesh it stands in. The compiler makes a copy for each mesh (cut_count), each
built with its `cut`.

What a shape's numbers come to is kept once made (_facts, _made): a shape cut into several meshes is asked for once a
mesh, by the compiler (cut_count, then local_box a copy), by the map edit (the box of each copy, twice) and by
build. Where a store folder is set (made_store.py: the Build and the editor's server set it under the cache), it is
kept on disk too, so the next process or build of the same numbers and code makes nothing."""
import collections
import hashlib
import json
import math
import threading

import frac_slab
import frac_wall
import hulls
import made_mesh
import made_shell_loft
import made_shell_land
import made_shell_plate
import made_shell_profile as prof
import made_shell_rough
import made_shell_skin
import made_shell_surface
import made_shell_sweep
import made_shell_turn
import made_store

PART_KINDS = ('sweep', 'turn', 'loft', 'plate')
PART_MODULES = dict(sweep=made_shell_sweep, turn=made_shell_turn, loft=made_shell_loft, plate=made_shell_plate)
PART_FIELDS = dict(sweep={'path', 'profile', 'ends', 'endSkin', 'openings'},
                   turn={'profile', 'from', 'to', 'ends', 'endSkin', 'openings'},
                   loft={'sections', 'closed', 'sides', 'thickness', 'liningSkin', 'edgeSkin', 'ends', 'endSkin',
                         'openings'},
                   plate={'outline', 'holes', 'z0', 'z1', 'faces', 'skin', 'edgeSkin'})
ROLES = ('structure', 'ground')
MODES = ('shell', 'solid', 'none', 'given')
TOLERANCE = 1.5             # a chord's most distance from its arc, drawn (game units)
COLLISION_TOLERANCE = 12.0  # the collision's simplified profile's
COLLISION_THICKNESS = 16.0  # how thick the collision's pieces are behind a surface
LIGHT_DENSITY = 0.12        # lightmap texels a unit (the ground looks' default)
MAX_VERTICES = 65535        # a mesh's most (16-bit indices): a larger shape is made as several meshes
MAX_TEXELS = 1024           # a mesh's lightmap's longest side (made shells plan, 6.2): past it, more meshes
CUT_VERTICES = 60000        # how many vertices a mesh of a cut shape is given at most (some room under MAX_VERTICES)
# a record's limits (decision D16): how deep its numbers nest, its parts, the points of any one line (a profile, a
# path, an outline, a hole), and every value in it counted; and what its numbers come to (size): any one line's points
# as drawn, its triangles and its collision's pieces
LIMITS = dict(depth=9, parts=64, points=512, values=32768, heights=16384, chords=2048, triangles=250000, pieces=8000)
RECIPE = dict(slots={}, colours=dict(outside='ffffffff', interior='ffffffff'),
              lightmap=dict(density=LIGHT_DENSITY, margin=2, interiorDensity=1.0, block=4))
SKIN_MODES = ('run', 'flat')
SEE_THROUGH = ('glass', 'field')    # a see-through skin: seen through, or seen and walked through (made shells plan, 6.4)


def see_through(shell):
    """The see-through kinds of the shape's skins ('glass', 'field'), sorted."""
    return sorted({s.get('seeThrough') for s in shell.get('skins') or [] if isinstance(s, dict)} & set(SEE_THROUGH))

# the ground role's part, collision and texture mapping (made shells plan, stage S6): heights over an outline
# (made_shell_surface.py), collision filled to a simplified surface (made_shell_land.py), a texture laid by each face's
# own direction (made_shell_skin.py); any part may be made rough (made_shell_rough.py) and a skin painted by slope
PART_KINDS += ('surface',)
PART_MODULES['surface'] = made_shell_surface
PART_FIELDS['surface'] = made_shell_surface.FIELDS
MODES += ('land',)
SKIN_MODES += ('box',)


def skin_looks(generated, map_name):
    """The skins of a made shape's request (`generated`, {kind 'shell', shell}) whose look names a map other than
    `map_name` (any case): [dict(map, material)], each once. Their materials are brought from that map into the one
    being built where it lacks them (made shells plan, section 5; tools/bake/wall_faces.py stage); [] for any other
    request."""
    if not isinstance(generated, dict) or generated.get('kind') != 'shell' or not isinstance(generated.get('shell'), dict):
        return []
    out = []
    for s in generated['shell'].get('skins') or []:
        look = s.get('look') if isinstance(s, dict) else None
        if not isinstance(look, dict) or not isinstance(look.get('map'), str) or not isinstance(look.get('material'), str):
            continue
        if look['map'].lower() == str(map_name).lower():
            continue
        row = dict(map=look['map'], material=look['material'])
        if row not in out:
            out.append(row)
    return out


class ShellError(ValueError):
    """A shell's numbers that can't be built: its code (a limit's name among them) and the reason."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


# ---------------------------------------------------------------------------------------------------- limits
def measure(value, depth=1):
    """(how deep `value` nests, how many values it holds): a list or dict counts as one level, each number, string,
    boolean or null as one value."""
    if isinstance(value, dict):
        inner = [measure(v, depth + 1) for v in value.values()]
        return max([depth] + [d for d, _ in inner]), sum(n for _, n in inner)
    if isinstance(value, list):
        inner = [measure(v, depth + 1) for v in value]
        return max([depth] + [d for d, _ in inner]), sum(n for _, n in inner)
    return depth - 1, 1


def limits_problem(shell):
    """The first limit `shell` (its numbers, as a record holds them under generated.shell) is over: (name, its number,
    what it has), or None. The prefab's check and the compiler's ask the same: its counts, then its size (what its
    numbers come to: size)."""
    return measured_limits(shell)[0]


def measured_limits(shell):
    """Return the first problem and the measurement needed by check_fields.
    Never evaluate the size of an oversized input record.
    """
    problem = _counts_problem(shell)
    if problem or not isinstance(shell, dict):
        return problem, None
    sized = size(shell)
    return _over(sized), sized


def _counts_problem(shell):
    """The first of the limits on what the numbers hold (depth to heights) `shell` is over, or None."""
    depth, values = measure(shell)
    if depth > LIMITS['depth']:
        return 'depth', LIMITS['depth'], depth
    if values > LIMITS['values']:
        return 'values', LIMITS['values'], values
    parts = shell.get('parts') if isinstance(shell, dict) else None
    if isinstance(parts, list):
        if len(parts) > LIMITS['parts']:
            return 'parts', LIMITS['parts'], len(parts)
        for part in parts:
            if not isinstance(part, dict):
                continue
            lines = []
            for key in ('outline',):
                lines.append(part.get(key))
            lines += list(part.get('holes') or []) if isinstance(part.get('holes'), list) else []
            if isinstance(part.get('path'), dict):
                lines.append(part['path'].get('points'))
            if isinstance(part.get('profile'), dict):
                lines.append(part['profile'].get('points'))
            if isinstance(part.get('sections'), list):
                lines += [s.get('points') for s in part['sections'] if isinstance(s, dict)]
            for line in lines:
                if isinstance(line, list) and len(line) > LIMITS['points']:
                    return 'points', LIMITS['points'], len(line)
            heights = part.get('heights')
            if isinstance(heights, list) and len(heights) > LIMITS['heights']:
                return 'heights', LIMITS['heights'], len(heights)
    return None


LIMIT_WORDS = dict(depth='its numbers nest %d deep, past the %d a shape may', values='it holds %d values, past the %d '
                   'a shape may', parts='it has %d parts, past the %d a shape may', points='a line of it has %d points, '
                   'past the %d a line may', heights='a surface of it has %d heights, past the %d a surface may',
                   chords='a line of it would be drawn with about %d points, past the %d a line may',
                   triangles='it would be made of about %d triangles, past the %d a shape may',
                   pieces='its collision would be about %d pieces, past the %d a shape may')


# ---------------------------------------------------------------------------------------------------- size
# What a shape's numbers come to before anything is made of them (a sweep of two points far apart, a turn of a great
# radius, a fine tolerance or a rough grain each passes the counts above and would make millions of faces): any one
# line's points as drawn, its triangles and its collision's pieces, worked out by each part's `size` from its lengths,
# radii, tolerances and counts (a loft's rows from its sections, made without its rows), each an upper bound or, for
# a rough part's triangles, about one (rough's refine counts its triangles before it makes them). LIMITS' numbers are
# set against the made shapes so far: the largest 60,000 triangles (worked out at about 60,000; cut into three
# meshes, built in about 5 s and 170 MB) and 1,611 collision pieces (worked out at 3,630; about 5 s of hulls); a line
# is filled (a plate's top, a flat end) in time that grows with its points squared (about 4 s at 2,000 points, 12 s
# for a star of them).


def size_context(shell):
    """The tolerances and longest run a shape's size is worked out at: dict(tolerance (the shape's), collision (its
    collision's, None for mode 'none' or 'given'), lines (the least a line is cut at anywhere: drawn, checked or
    collided), max_run, mode). Numbers out of their range taken as the finest they may be (the check refuses them)."""
    def within(v, lo, hi, default, finest):
        if v is None:
            return default
        return float(v) if _num(v) and lo <= v <= hi else finest
    tol = within(shell.get('tolerance'), 0.1, 64.0, TOLERANCE, 0.1)
    c = shell.get('collision') if isinstance(shell.get('collision'), dict) else {}
    mode = c.get('mode', default_mode(shell))
    coll = within(c.get('tolerance'), 0.5, 256.0, COLLISION_TOLERANCE, 0.5) if mode not in ('none', 'given') else None
    light = shell.get('light') if isinstance(shell.get('light'), dict) else {}
    d = within(light.get('density'), 0.001, 4.0, LIGHT_DENSITY, 4.0)
    m = RECIPE['lightmap']
    return dict(tolerance=tol, collision=coll, lines=min(tol, coll or tol, 1.0), mode=mode,
                max_run=(MAX_TEXELS - 4 * m['margin'] - 2 * m['block']) / d, chords=LIMITS['chords'])


def size(shell, strict=False):
    """What the shape comes to (the module's notes on size): dict(triangles, pieces, chords: its longest line's points
    as drawn), and `passed`: how many parts it passed over, whose numbers it could not read (their check refuses
    them). `strict` (numbers already checked): nothing passed over, what can't be worked out raised (a ProfileError
    where the numbers can't be built, as the build would)."""
    at = size_context(shell)
    parts = [p for p in shell.get('parts') if isinstance(p, dict)] if isinstance(shell.get('parts'), list) else []
    sizes = [None] * len(parts)

    def measure(k, exact=False):
        part = parts[k]
        kind = part.get('kind')
        if not isinstance(kind, str) or kind not in PART_MODULES:
            return None
        try:
            if kind == 'loft':
                rows = made_shell_loft.exact_rows(part, at) if exact else None
                got = made_shell_loft.size(part, at, rows)
            else:
                got = PART_MODULES[kind].size(part, at)
            if part.get('rough') is not None:
                got = dict(got, triangles=made_shell_rough.size(part['rough'], got['triangles'], got['area']))
            return got
        except Exception:           # (a ProfileError where the numbers can't be built: strict, their refusal)
            if strict:
                raise
            return None

    def total():
        out = dict(triangles=0.0, pieces=0.0, chords=0.0)
        for got in sizes:
            if got:
                out['triangles'] += got['triangles']
                out['pieces'] += got['pieces']
                out['chords'] = max(out['chords'], got['points'])
        solids = (shell.get('collision') or {}).get('solids') if isinstance(shell.get('collision'), dict) else None
        if at['mode'] == 'given' and isinstance(solids, list):
            out['pieces'] += len(solids)
        return out
    for k in range(len(parts)):
        sizes[k] = measure(k)
        # a loft's rows taken at their most (MAX_STEPS a pair), its collision's points as every section's and its
        # surface from its sections' reach are far too many: worked out on its sections as placed (Loft's sections
        # made, no row: as many points as one row a pair has faces, which the limits hold first)
        got = sizes[k]
        if got and parts[k].get('kind') == 'loft' and got['points'] <= LIMITS['chords'] and \
                got['pairs'] * got['points'] <= LIMITS['triangles']:
            try:
                # (its sections are made only once its own check passes: one it refuses is passed over, refused there)
                made_shell_loft.check(parts[k], 1 << 30, 'part %d' % k)
            except prof.ProfileError:
                if strict:
                    raise
                sizes[k] = None
                continue
            sizes[k] = measure(k, exact=True) or got
    out = total()
    out['passed'] = sum(1 for got in sizes if got is None)
    return out


def _over(got):
    """The first size limit `got` (size's) is over: (name, its number, what it has, a whole number), or None."""
    for name in ('chords', 'triangles', 'pieces'):
        if not got[name] <= LIMITS[name]:         # ('not': a size past every number, or none, is over too)
            has = got[name]
            return name, LIMITS[name], int(math.ceil(has)) if math.isfinite(has) and has < 1e18 else 10 ** 18
    return None


def size_problem(shell, strict=False):
    """The first size limit (chords, triangles, pieces) the shape is over, as limits_problem gives it, or None."""
    return _over(size(shell, strict))


def limit_words(problem):
    name, most, has = problem
    return LIMIT_WORDS[name] % (has, most)


# ---------------------------------------------------------------------------------------------------- the record
def check(shell):
    """The shell's numbers checked: ShellError (code, reason) for anything that can't be built. Returns the shell's
    numbers as they are."""
    if not isinstance(shell, dict):
        raise ShellError('shell', 'a shell is its numbers, {skins, parts, ...}')
    if 'surfacePaint' in shell:
        # Compiler output only. The project reader keeps stroke budgets separate from shape limits.
        import shell_paint
        plain = {k: v for k, v in shell.items() if k != 'surfacePaint'}
        try:
            shell_paint.validate(shell['surfacePaint'], dict(kind='shell', version=1, shell=plain))
        except ValueError as error:
            raise ShellError('paint', str(error)) from error
        return shell
    # (limits_problem's: its counts, then its size, before anything below cuts a line or fills an outline)
    problem, sized = measured_limits(shell)
    if problem:
        raise ShellError(problem[0], 'a shape over its limits: %s' % limit_words(problem))
    return check_fields(shell, sized)


def check_fields(shell, sized):
    """Check the fields after measured_limits has accepted these numbers."""
    if not isinstance(shell, dict):
        raise ShellError('shell', 'a shell is its numbers, {skins, parts, ...}')
    unknown = sorted(set(shell) - {'role', 'skins', 'parts', 'collision', 'light', 'tolerance', 'cut'})
    if unknown:
        raise ShellError('field', 'a shape has fields this editor does not know: %s' % ', '.join(unknown))
    if shell.get('role', 'structure') not in ROLES:
        raise ShellError('role', "a shape's role is 'structure' or 'ground' (it has %r)" % (shell.get('role'),))
    skins = shell.get('skins')
    if not isinstance(skins, list) or not skins:
        raise ShellError('skins', 'a shape needs at least one skin')
    for k, s in enumerate(skins):
        check_skin(s, k)
    parts = shell.get('parts')
    if not isinstance(parts, list) or not parts:
        raise ShellError('parts', 'a shape needs at least one part')
    tol = shell.get('tolerance', TOLERANCE)
    if not (_num(tol) and 0.1 <= tol <= 64):
        raise ShellError('tolerance', "a shape's tolerance is 0.1 to 64 units (it has %r)" % (tol,))
    for k, part in enumerate(parts):
        what = 'part %d' % k
        if not isinstance(part, dict) or part.get('kind') not in PART_KINDS:
            raise ShellError('part', '%s is one of %s (it has %r)' % (what, ', '.join(PART_KINDS),
                                                                    part.get('kind') if isinstance(part, dict) else part))
        for key, n in (('at', 3), ('turn', 3)):
            if key in part and not (isinstance(part[key], list) and len(part[key]) == n and all(_num(v) for v in part[key])):
                raise ShellError('place', '%s: its %s is %d numbers' % (what, key, n))
        allowed = {'kind', 'at', 'turn'} | PART_FIELDS[part['kind']]
        allowed |= {'rough'}        # (any part may be made rough: made_shell_rough.py)
        extra = sorted(set(part) - allowed)
        if extra:
            raise ShellError('field', '%s (a %s) has fields this editor does not know: %s' % (what, part['kind'], ', '.join(extra)))
        try:
            PART_MODULES[part['kind']].check(part, len(skins), what)
        except prof.ProfileError as error:
            raise ShellError(error.code, str(error))
        if 'rough' in part:
            try:
                made_shell_rough.check(part['rough'], what)
            except prof.ProfileError as error:
                raise ShellError(error.code, str(error))
    check_collision(shell.get('collision'), shell)
    cut = shell.get('cut')
    if cut is not None and not (isinstance(cut, list) and len(cut) == 2 and all(isinstance(v, int) and not isinstance(v, bool)
                                                                           for v in cut) and 0 <= cut[0] < cut[1]):
        raise ShellError('cut', "a shape's cut is [k, n]: the k-th of the n meshes it is made as (the compiler's)")
    light = shell.get('light', {})
    if not isinstance(light, dict) or set(light) - {'density'} or \
            ('density' in light and not (_num(light['density']) and 0.001 <= light['density'] <= 4)):
        raise ShellError('light', "a shape's light is {density}: 0.001 to 4 texels a unit")
    if sized['passed']:
        # (its size again on its checked numbers where the first measure passed over a part it could not read)
        try:
            problem = size_problem(shell, strict=True)
        except prof.ProfileError as error:
            raise ShellError(error.code, str(error))
        if problem:
            raise ShellError(problem[0], 'a shape over its limits: %s' % limit_words(problem))
    return shell


def check_skin(skin, k):
    if not isinstance(skin, dict) or set(skin) - {'look', 'map', 'colour', 'seeThrough', 'paint'}:
        raise ShellError('skin', 'skin %d is {look, map, colour?, seeThrough?, paint?}' % k)
    if 'seeThrough' in skin and skin['seeThrough'] not in SEE_THROUGH:
        raise ShellError('skin', "skin %d's seeThrough is one of %s" % (k, ', '.join(SEE_THROUGH)))
    if 'paint' in skin:
        why = made_shell_skin.check_paint(skin['paint'], k)
        if why:
            raise ShellError('paint', why)
    look = skin.get('look')
    if not (isinstance(look, dict) and isinstance(look.get('mesh'), str) and isinstance(look.get('material'), str)
            and not set(look) - {'mesh', 'material', 'map', 'measure', 'slot'}):
        raise ShellError('skin', "skin %d's look is {mesh, material, map?} (a game mesh that draws the material)" % k)
    m = skin.get('map', {})
    if not isinstance(m, dict) or set(m) - {'mode', 'repeat', 'offset', 'origin', 'turn'}:
        raise ShellError('skin', "skin %d's map is {mode, repeat, offset, origin, turn}" % k)
    if m.get('mode', 'run') not in SKIN_MODES:
        raise ShellError('skin', "skin %d's map mode is one of %s" % (k, ', '.join(SKIN_MODES)))
    r = m.get('repeat', 256.0)
    if not ((_num(r) and r > 0.01) or (isinstance(r, list) and len(r) == 2 and all(_num(v) and v > 0.01 for v in r))):
        raise ShellError('skin', "skin %d's repeat is world units a repeat, one number or [along, across]" % k)
    for key in ('offset', 'origin'):
        if key in m and not (isinstance(m[key], list) and len(m[key]) == 2 and all(_num(v) for v in m[key])):
            raise ShellError('skin', "skin %d's %s is [a, b]" % (k, key))
    if 'turn' in m and not _num(m['turn']):
        raise ShellError('skin', "skin %d's turn is degrees" % k)
    c = skin.get('colour')
    if c is not None and not (isinstance(c, str) and len(c) == 8 and all(ch in '0123456789abcdefABCDEF' for ch in c)):
        raise ShellError('skin', "skin %d's colour is 8 hex digits" % k)


def check_collision(c, shell):
    if c is None:
        return
    if not isinstance(c, dict) or set(c) - {'mode', 'tolerance', 'thickness', 'solids'}:
        raise ShellError('collision', "a shape's collision is {mode, tolerance, thickness, solids}")
    if c.get('mode', default_mode(shell)) not in MODES:
        raise ShellError('collision', "a shape's collision mode is one of %s" % ', '.join(MODES))
    for key, lo, hi in (('tolerance', 0.5, 256.0), ('thickness', 1.0, 256.0)):
        if key in c and not (_num(c[key]) and lo <= c[key] <= hi):
            raise ShellError('collision', "a shape's collision %s is %g to %g" % (key, lo, hi))
    if c.get('mode') == 'given':
        solids = c.get('solids')
        if not isinstance(solids, list) or not solids:
            raise ShellError('collision', "a shape's given collision lists its solids: [{box} or {hull}]")
        for k, s in enumerate(solids):
            if isinstance(s, dict) and set(s) == {'box'}:
                b = s['box']
                if not (isinstance(b, list) and len(b) == 6 and all(_num(v) for v in b) and b[0] < b[1] and b[2] < b[3] and b[4] < b[5]):
                    raise ShellError('collision', 'solid %d: a box is [x0, x1, y0, y1, z0, z1] of some size' % k)
            elif isinstance(s, dict) and set(s) == {'hull'}:
                h = s['hull']
                if not (isinstance(h, list) and 4 <= len(h) <= 64 and all(isinstance(p, list) and len(p) == 3 and all(_num(v) for v in p) for p in h)):
                    raise ShellError('collision', 'solid %d: a hull is 4 to 64 points [x, y, z]' % k)
            else:
                raise ShellError('collision', 'solid %d is {box: [...]} or {hull: [[x, y, z] ...]}' % k)
    elif 'solids' in c:
        raise ShellError('collision', "a shape's solids go with collision mode 'given'")


def default_mode(shell):
    """A shape's collision mode left out: 'land' for the ground role (made shells plan, 6.3), else 'shell'."""
    return 'land' if isinstance(shell, dict) and shell.get('role') == 'ground' else 'shell'


def role_of(shell):
    return shell.get('role', 'structure')


def collision_mode(shell):
    return (shell.get('collision') or {}).get('mode', default_mode(shell))


# ---------------------------------------------------------------------------------------------------- the frame
def rotator(turn):
    """The 3 x 3 rows (the turned x, y and z axes) of a turn [pitch, yaw, roll] in degrees, as UE3 turns a piece
    (FRotationMatrix: roll about x, then pitch about y, then yaw about z)."""
    p, y, r = (math.radians(float(v)) for v in (turn or [0, 0, 0]))
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    return ((cp * cy, cp * sy, sp),
            (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp),
            (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp))


def placer(part):
    """(point -> point, vector -> vector) from the part's frame to the record's."""
    rows = rotator(part.get('turn'))
    at = [float(v) for v in part.get('at', [0, 0, 0])]

    def vector(v):
        return tuple(v[0] * rows[0][k] + v[1] * rows[1][k] + v[2] * rows[2][k] for k in range(3))

    def point(p):
        q = vector(p)
        return (q[0] + at[0], q[1] + at[1], q[2] + at[2])
    return point, vector


class Surface:
    """What a part adds to the mesh: polygons in the part's frame, put in the record's (`point`, `vector`), as
    made_mesh.Faces with a normal a corner and each skin's colour."""

    def __init__(self, faces, point, vector, colours):
        self.faces = faces
        self.point, self.vector = point, vector
        self.colours = colours
        self.cut = None         # the cut the faces added now are of (a part sets it: its run, step or cell)

    def chart(self, key, width, height):
        self.faces.chart(key, max(width, 1e-3), max(height, 1e-3))

    def _add(self, corners, normals, slot, uv, chart, cuv, face_normal=None):
        pts = [self.point(c) for c in corners]
        ns = [self.vector(n) for n in normals] if normals else None
        n = _newell(pts)
        if face_normal is not None:
            fn = self.vector(face_normal)
            if _dot(n, fn) < 0:
                n = tuple(-v for v in n)
        elif ns:
            mean = [sum(v[k] for v in ns) for k in range(3)]
            if _dot(n, mean) < 0:
                n = tuple(-v for v in n)
        if not any(n):
            return          # (a face of no area: a degenerate stretch)
        colour = self.colours[slot]
        self.faces.add(pts, n, slot, 0, [tuple(map(float, t)) for t in uv], chart, cuv, normals=ns,
                       colours=[colour] * len(pts))
        if self.faces.polys:
            self.faces.polys[-1]['cut'] = self.cut

    def quad(self, corners, normals, slot, uv, chart, cuv):
        """A four-cornered face, split into two triangles where its corners are not in one plane; one with two
        corners in one place (a turn's on its axis) a triangle."""
        keep = [k for k in range(4) if math.dist(corners[k], corners[(k + 1) % 4]) > 1e-9]
        if len(keep) < 3:
            return
        if len(keep) == 3:
            self._add([corners[k] for k in keep], [normals[k] for k in keep], slot, [uv[k] for k in keep], chart,
                      [cuv[k] for k in keep])
            return
        pts = [self.point(c) for c in corners]
        if _planar(pts):
            self._add(corners, normals, slot, uv, chart, cuv)
        else:
            for tri in ((0, 1, 2), (0, 2, 3)):
                self._add([corners[i] for i in tri], [normals[i] for i in tri], slot, [uv[i] for i in tri], chart,
                          [cuv[i] for i in tri])

    def flat(self, corners, normal, slot, uv, chart, cuv):
        """A flat face (a plate's, an end's): one normal for every corner. One of four corners or more is fanned from
        its first corner when it is written (made_mesh; from its centre where a corner lies on a straight run). Where
        that fan would hold a corner under FAN_SLIVER (an end merged across a game section's near-straight runs), it
        is laid here as the triangles of the fan from the corner whose fan's least angle is the largest, or of the fan
        from its centre where that is larger still."""
        n = len(corners)
        if n > 3 and not made_mesh.collinear_corner(corners) and _fan_least(corners, 0) < FAN_SLIVER:
            best = max(range(n), key=lambda k: _fan_least(corners, k))
            if _centre_least(corners) > _fan_least(corners, best):
                def mean(rows):
                    return tuple(sum(r[i] for r in rows) / n for i in range(len(rows[0])))
                c, cu, cc = mean(corners), mean(uv), mean(cuv)
                fan = [((c, cu, cc), k, (k + 1) % n) for k in range(n)]
            else:
                apex = (corners[best], uv[best], cuv[best])
                fan = [(apex, (best + i) % n, (best + i + 1) % n) for i in range(1, n - 1)]
            for (pc, pu, pcu), j, k in fan:
                self._add([pc, corners[j], corners[k]], [normal] * 3, slot, [pu, uv[j], uv[k]], chart,
                          [pcu, cuv[j], cuv[k]], face_normal=normal)
            return
        self._add(corners, [normal] * n, slot, uv, chart, cuv, face_normal=normal)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


FAN_SLIVER = 1.0           # degrees: a flat face's fan with a corner under this is laid another way (G8's slivers: 0.5)


def _least_angle(a, b, c):
    """The least corner of triangle abc, in degrees (0 for one of no size)."""
    out = 180.0
    for p, q, r in ((a, b, c), (b, c, a), (c, a, b)):
        u = [q[i] - p[i] for i in range(3)]
        v = [r[i] - p[i] for i in range(3)]
        lu, lv = math.sqrt(_dot(u, u)), math.sqrt(_dot(v, v))
        if lu < 1e-9 or lv < 1e-9:
            return 0.0
        out = min(out, math.degrees(math.acos(max(-1.0, min(1.0, _dot(u, v) / (lu * lv))))))
    return out


def _fan_least(corners, k):
    """The least corner of the fan of a flat face from its corner k."""
    n = len(corners)
    return min(_least_angle(corners[k], corners[(k + i) % n], corners[(k + i + 1) % n]) for i in range(1, n - 1))


def _centre_least(corners):
    """The least corner of the fan of a flat face from its centre."""
    n = len(corners)
    c = [sum(p[i] for p in corners) / n for i in range(3)]
    return min(_least_angle(c, corners[k], corners[(k + 1) % n]) for k in range(n))


def _newell(pts):
    n = [0.0, 0.0, 0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    ll = math.sqrt(_dot(n, n))
    return tuple(v / ll for v in n) if ll > 1e-9 else (0.0, 0.0, 0.0)


def _planar(pts, tolerance=1e-3):
    if len(pts) < 4:
        return True
    n = _newell(pts)
    if not any(n):
        return True
    d0 = _dot(n, pts[0])
    return all(abs(_dot(n, p) - d0) <= tolerance for p in pts[1:])


def skin_colours(shell):
    return [bytes.fromhex(s.get('colour', 'ffffffff')) for s in shell['skins']]


def faces_of(shell):
    """The mesh's polygons (made_mesh.Faces), every part's in the record's frame."""
    check(shell)
    tol = float(shell.get('tolerance', TOLERANCE))
    faces = made_mesh.Faces()
    colours = skin_colours(shell)
    longest = max_run(shell)
    rough = []
    for k, part in enumerate(shell['parts']):
        point, vector = placer(part)
        # (a rough part is made apart, then cut finer and moved into the shape's faces: made_shell_rough.py)
        out = Surface(made_mesh.Faces() if part.get('rough') else faces, point, vector, colours)
        out.cut = (k, 0)
        try:
            if part['kind'] in ('sweep', 'loft'):
                PART_MODULES[part['kind']].build(part, out, shell['skins'], tol, k, longest)
            else:
                PART_MODULES[part['kind']].build(part, out, shell['skins'], tol, k)
            if part.get('rough'):
                for key, chart in out.faces.charts.items():
                    faces.charts.setdefault(key, chart)
                made = made_shell_rough.roughen(out.faces.polys, part['rough'])
                rough += range(len(faces.polys), len(faces.polys) + len(made))
                faces.polys += made
        except prof.ProfileError as error:
            raise ShellError(error.code, str(error))
    if not faces.polys:
        raise ShellError('empty', 'the shape has no faces')
    if rough:
        # (rough parts cut to different grains meet point for point: made_shell_rough.conform)
        faces.polys = made_shell_rough.conform(faces.polys, rough)
    made_shell_skin.apply(faces, shell)
    if 'surfacePaint' in shell:
        import shell_paint
        try:
            shell_paint.apply(faces, shell['surfacePaint'], LIMITS['triangles'])
        except (ValueError, prof.ProfileError) as error:
            raise ShellError('paint', str(error)) from error
    return faces


# ---------------------------------------------------------------------------------------------------- collision
def solids(shell):
    """The collision as frac_walls.body_setup_boxes takes it: hull elements (hulls.hull_element's fields) and boxes
    ((lo, hi)), by its mode: 'shell' thin pieces behind every surface, 'solid' each part filled, 'given' its own
    solids, 'none' nothing."""
    c = shell.get('collision') or {}
    mode = c.get('mode', default_mode(shell))
    if mode == 'none':
        return []
    if mode == 'given':
        out = []
        for s in c['solids']:
            if 'box' in s:
                b = [float(v) for v in s['box']]
                out.append(((b[0], b[2], b[4]), (b[1], b[3], b[5])))
            else:
                out.append(hulls.hull_element([tuple(map(float, p)) for p in s['hull']]))
        return out
    tol = float(c.get('tolerance', COLLISION_TOLERANCE))
    thick = float(c.get('thickness', COLLISION_THICKNESS))
    out = []
    for k, part in enumerate(shell['parts']):
        point, _ = placer(part)
        try:
            if mode == 'land':
                pieces = made_shell_land.pieces(part, tol, thick, k, max_run(shell), shell['skins'],
                                                float(shell.get('tolerance', TOLERANCE)))
            elif part['kind'] == 'sweep':
                pieces = made_shell_sweep.collision(part, tol, thick, mode, k, max_run(shell))
            elif part['kind'] == 'turn':
                pieces = made_shell_turn.collision(part, tol, thick, mode, k, float(shell.get('tolerance', TOLERANCE)))
            elif part['kind'] == 'loft':
                pieces = made_shell_loft.collision(part, tol, thick, mode, k, max_run(shell),
                                                   float(shell.get('tolerance', TOLERANCE)), shell['skins'])
            elif part['kind'] == 'surface':
                pieces = made_shell_surface.collision(part, tol, thick, mode, k)
            else:
                pieces = made_shell_plate.collision(part, tol, thick, k)
        except prof.ProfileError as error:
            raise ShellError(error.code, str(error))
        for corners in pieces:
            pts = [point(p) for p in corners]
            try:
                out.append(hulls.hull_element(pts))
            except ValueError:
                continue        # (a piece of no volume: a stretch the simplified profile left flat)
    return out


# ---------------------------------------------------------------------------------------------------- the mesh
def default_template():
    """A plain static mesh's layout as the cooked ones have it (ground.default_template's)."""
    return dict(frac_wall.default_template(), fractured=None)


def density(shell):
    return float((shell.get('light') or {}).get('density', LIGHT_DENSITY))


def max_run(shell):
    """The longest run of a sweep one lightmap chart takes, in units, at the shape's density."""
    m = RECIPE['lightmap']
    return (MAX_TEXELS - 4 * m['margin'] - 2 * m['block']) / density(shell)


def _whole(shell):
    """The shape's numbers without the compiler's cut."""
    return {k: v for k, v in shell.items() if k != 'cut'}


def _units(faces, members=None, whole=False):
    """The faces' cuts in the order they were made: [(cut, [face indices])], of all the faces or of `members`. A cut
    of three numbers (a plate's piece, (part, 0, piece)) counted as its first two unless `whole` (a plate's pieces
    are kept together where they fit: groups)."""
    order, at = [], {}
    for i in (range(len(faces.polys)) if members is None else members):
        poly = faces.polys[i]
        key = poly.get('cut')
        if key is not None and not whole:
            key = tuple(key[:2])
        if key not in at:
            at[key] = len(order)
            order.append((key, []))
        order[at[key]][1].append(i)
    return order


def _group_faces(faces, members):
    """A Faces of the polygons `members` (indices into faces.polys) with charts of their own: each chart cut down
    to these faces' share of it (its own extent, its coordinates moved to start at 0)."""
    share = made_mesh.Faces()
    low = {}
    for i in members:
        poly = faces.polys[i]
        for s, t in poly['cuv']:
            lo = low.get(poly['chart'])
            low[poly['chart']] = (min(lo[0], s), min(lo[1], t), max(lo[2], s), max(lo[3], t)) if lo else (s, t, s, t)
    for key, (s0, t0, s1, t1) in low.items():
        share.chart(key, max(s1 - s0, 1e-3), max(t1 - t0, 1e-3), faces.charts[key][2])
    for i in members:
        poly = faces.polys[i]
        s0, t0 = low[poly['chart']][:2]
        share.polys.append(dict(poly, cuv=[(s - s0, t - t0) for s, t in poly['cuv']]))
    return share


def _extent(faces, members):
    """What _fits asks of these faces: their corners (a fanned face's centre counted) and each chart's share of
    them, {chart: (s0, t0, s1, t1)} (as _group_faces finds it)."""
    corners, low = 0, {}
    for i in members:
        poly = faces.polys[i]
        corners += len(poly['points']) + 1
        for s, t in poly['cuv']:
            lo = low.get(poly['chart'])
            low[poly['chart']] = (min(lo[0], s), min(lo[1], t), max(lo[2], s), max(lo[3], t)) if lo else (s, t, s, t)
    return corners, low


def _joined(a, b):
    """Two extents (_extent) as the one of their faces together."""
    low = dict(a[1])
    for key, e in b[1].items():
        lo = low.get(key)
        low[key] = (min(lo[0], e[0]), min(lo[1], e[1]), max(lo[2], e[2]), max(lo[3], e[3])) if lo else e
    return a[0] + b[0], low


def _extent_fits(faces, extent, shell):
    """Whether faces of this extent make one mesh: under CUT_VERTICES corners and their charts, each cut down to
    its share, packed within MAX_TEXELS a side."""
    corners, low = extent
    if corners > CUT_VERTICES:
        return False
    m = RECIPE['lightmap']
    charts = {key: [max(s1 - s0, 1e-3), max(t1 - t0, 1e-3), faces.charts[key][2]] for key, (s0, t0, s1, t1) in low.items()}
    _, rect = made_mesh.pack_rect(charts, density(shell), m['margin'], m['block'])
    return max(rect) <= MAX_TEXELS


def _fits(faces, members, shell):
    """Whether these faces make one mesh: under CUT_VERTICES corners (a fanned face's centre counted) and their
    charts packed within MAX_TEXELS a side."""
    return _extent_fits(faces, _extent(faces, members), shell)


def groups(shell, faces=None):
    """The meshes the shape is made as: [[face indices]], whole cuts in order, each mesh as many as fit
    (a whole shape that fits: one); a plate's pieces kept together where they fit in one mesh, else shared out by
    piece. ShellError where one cut alone does not fit."""
    faces = faces if faces is not None else faces_of(_whole(shell))
    everything = list(range(len(faces.polys)))
    if _fits(faces, everything, shell):
        return [everything]
    # (a mesh's extent grows a cut at a time: read anew from every face at each cut, a shape of many cuts took
    # most of a build's time here)
    out, current, held = [], [], None
    for key, members in _units(faces):
        units = [(key, members)]
        if not _fits(faces, members, shell):
            units = _units(faces, members, whole=True)
            for piece, them in units:
                if len(units) == 1 or not _fits(faces, them, shell):
                    raise ShellError('cut', 'part %d of the shape is too large for one mesh between two of its cuts '
                                     '(its run, step, cell or piece %s): make it finer or smaller'
                                     % (piece[0], piece[-1]))
        for _, them in units:
            own = _extent(faces, them)
            both = _joined(held, own) if current else own
            if current and not _extent_fits(faces, both, shell):
                out.append(current)
                current, both = [], own
            current = current + them
            held = both
    if current:
        out.append(current)
    return out


# What a shape's numbers come to, kept from one asking to the next by its numbers without their cut (canonical):
# - the boxes of the whole and of each of its meshes (_FACTS): small, kept for every shape asked for;
# - its faces, its meshes' faces and its collision (_MADE): large, the shapes last asked for, up to MADE_KEPT faces
#   together (the last one always);
# - each of them on disk as well where made_store has a folder (its facts, faces and solids): read before anything
#   is made, written once made. With the store on, a shape's meshes (groups) are worked out as its faces are made, so
#   its entries are whole: the compile then reads its facts alone.
MADE_KEPT = 60000           # in a process that stays (the editor's server): about 150 MB of faces
BUILD_KEPT = 300000         # in a build's process, which ends with its map (native_copy.py): a large map's every shape
FACTS_KEPT = 4096
_MADE = collections.OrderedDict()       # numbers -> [faces, groups or None, solids or None]
_FACTS = collections.OrderedDict()      # numbers -> [the whole's box, its meshes' boxes or None]
_MADE_LOCK = threading.Lock()


def _stored_or_made(whole, key):
    """[faces, groups or None, None] of a shape's numbers (`key` their canonical form): the store's (made_store
    'faces') where it holds them, else made (faces_of) and, with the store on, its groups too (None where they are
    refused: asked for again, and refused, where they are needed) and kept there."""
    kept = made_store.read('faces', key)
    if kept is not None:
        faces = made_mesh.Faces()
        faces.polys, faces.charts = kept[0], kept[1]
        return [faces, kept[2], None]
    faces = faces_of(whole)
    if not made_store.folder():
        return [faces, None, None]
    try:
        parts = groups(whole, faces)
    except ShellError:
        parts = None
    made_store.write('faces', key, (faces.polys, faces.charts, parts))
    return [faces, parts, None]


def _made(whole):
    """What is kept of a shape's numbers without their cut, its faces made if they are not kept (faces_of): [faces,
    groups or None, solids or None] (_meshes and _solids fill the rest). None of it is to be changed by who takes
    it."""
    key = canonical(whole)
    with _MADE_LOCK:
        held = _MADE.get(key)
        if held is not None:
            _MADE.move_to_end(key)
    if held is None:
        held = _stored_or_made(whole, key)
        with _MADE_LOCK:
            held = _MADE.setdefault(key, held)
            _MADE.move_to_end(key)
            count = sum(len(h[0].polys) for h in _MADE.values())
            while count > MADE_KEPT and len(_MADE) > 1:
                count -= len(_MADE.popitem(last=False)[1][0].polys)
    return held


def _meshes(whole):
    """The shape's faces and the meshes it is made as (groups), kept."""
    held = _made(whole)
    if held[1] is None:
        held[1] = groups(whole, held[0])
    return held[0], held[1]


def _solids(whole):
    """The shape's collision (solids), kept (in the store too: made_store 'solids')."""
    held = _made(whole)
    if held[2] is None:
        key = canonical(whole)
        got = made_store.read('solids', key)
        if got is None:
            got = solids(whole)
            made_store.write('solids', key, got)
        held[2] = got
    return held[2]


def _facts(whole, meshes=False):
    """The box of the whole shape's faces and, with `meshes`, of each mesh it is made as: [(lo, hi), [(lo, hi)] or
    None], kept (in the store too, with its meshes' boxes where they can be had: made_store 'facts')."""
    key = canonical(whole)
    with _MADE_LOCK:
        facts = _FACTS.get(key)
    if facts is None:
        facts = made_store.read('facts', key)
        if facts is None:
            faces, parts = _made(whole)[:2]
            facts = [_box_of(faces, range(len(faces.polys))), None]
            if made_store.folder():
                if parts is not None:
                    facts[1] = [_box_of(faces, members) for members in parts]
                made_store.write('facts', key, facts)
        with _MADE_LOCK:
            facts = _FACTS.setdefault(key, facts)
            while len(_FACTS) > FACTS_KEPT:
                _FACTS.popitem(last=False)
    if meshes and facts[1] is None:
        faces, parts = _meshes(whole)
        facts[1] = [_box_of(faces, members) for members in parts]
    return facts


def cut_count(shell):
    """How many meshes (and so copies) the shape is made as."""
    return len(_facts(_whole(shell), meshes=True)[1])


def _assemble(shell, faces, members, template, part_key):
    template = frac_slab.two_channels(template or default_template())
    share = _group_faces(faces, members) if len(members) != len(faces.polys) else faces
    R = dict(RECIPE, lightmap=dict(RECIPE['lightmap'], density=density(shell)))
    pts = [p for poly in share.polys for p in poly['points']]
    centre = tuple((min(p[k] for p in pts) + max(p[k] for p in pts)) / 2 for k in range(3))
    records = [dict(centre=centre, neighbours=[], dims=[])]
    guid = hashlib.md5(('shell|' + canonical(shell) + part_key).encode()).digest()
    try:
        return made_mesh.assemble(share, records, template, R, guid, slots=len(shell['skins']), what='a shape',
                                  slivers_centred=True)
    except ValueError as error:
        raise ShellError('vertices', str(error))


def _box_of(faces, members):
    pts = [p for i in members for p in faces.polys[i]['points']]
    return [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]


def _shared(elements, boxes):
    """Each collision element given to one mesh: the one whose box holds its middle, else the nearest."""
    out = [[] for _ in boxes]
    for e in elements:
        if isinstance(e, dict):         # a hull (hulls.hull_element): the middle of its corners
            corners = e['VertexData']
            mid = [sum(c[k] for c in corners) / len(corners) for k in range(3)]
        else:                           # a box (lo, hi)
            mid = [(e[0][k] + e[1][k]) / 2 for k in range(3)]

        def away(box):
            lo, hi = box
            return sum(max(lo[k] - mid[k], 0.0, mid[k] - hi[k]) ** 2 for k in range(3))
        best = min(range(len(boxes)), key=lambda g: (away(boxes[g]), g))
        out[best].append(e)
    return out


def build(shell, template=None):
    """The mesh of `shell` (gen_mesh's form, a plain static mesh, a section a skin) on the donor's decoded mesh
    `template` (default_template() when None), with dict(solids, lightmapRect, counts). A shape made as several
    meshes is built with its `cut` (the compiler's): its own share; asked for whole it is refused (build_all gives
    every mesh)."""
    return build_checked(check(shell), template)


def build_checked(shell, template=None):
    """Build a checked shell. The generated copy's request already ran check."""
    whole = _whole(shell)
    faces, parts = _meshes(whole)
    cut = shell.get('cut')
    if cut is None:
        if len(parts) > 1:
            raise ShellError('cut', 'the shape is made as %d meshes: each is built with its cut' % len(parts))
        return _covering(dict(_assemble(whole, faces, parts[0], template, ''), solids=list(_solids(whole))), whole)
    k, n = cut
    if n != len(parts):
        raise ShellError('cut', 'the shape is made as %d meshes, not the %d its cut says: compile it again' % (len(parts), n))
    boxes = _facts(whole, meshes=True)[1]
    return _covering(dict(_assemble(whole, faces, parts[k], template, '|%d/%d' % (k, n)),
                          solids=_shared(_solids(whole), boxes)[k]), whole)


def build_all(shell, template=None):
    """Every mesh the shape is made as, each as build gives it (the editor's preview draws them together)."""
    check(shell)
    whole = _whole(shell)
    faces, parts = _meshes(whole)
    if len(parts) == 1:
        return [_covering(dict(_assemble(whole, faces, parts[0], template, ''), solids=list(_solids(whole))), whole)]
    boxes = _facts(whole, meshes=True)[1]
    shared = _shared(_solids(whole), boxes)
    return [_covering(dict(_assemble(whole, faces, members, template, '|%d/%d' % (k, len(parts))), solids=shared[k]), whole)
            for k, members in enumerate(parts)]


def _covering(built, shell):
    """A ground shape's mesh bounds grown to take its collision in: the game's occupancy step reads a piece's mesh
    bounds and passes over one whose box is flat (under 2 units half-high) and under 192 half-wide, so a top drawn
    alone over its solid would fill no tile, and the floor search, starting inside the solid, would give the tiles
    under the top floors of their own (S6's E11 specimens; tile_world's occupancy rule)."""
    if shell.get('role') != 'ground' or not built.get('solids'):
        return built
    import gen_mesh
    pts = [tuple(v) for v in built['mesh']['lods'][0]['positions']]
    for e in built['solids']:
        if isinstance(e, dict):
            pts += [tuple(c) for c in e['VertexData']]
        else:
            lo, hi = e
            pts += [tuple(lo), tuple(hi)]
    built['mesh']['bounds'] = gen_mesh.bounds_of(pts)
    return built


def canonical(shell):
    return json.dumps(shell, sort_keys=True, separators=(',', ':'))


def local_box(shell):
    """The box the shape stands in, in its mesh's frame: [x0, x1, y0, y1, z0, z1] of its drawn faces (with its `cut`,
    of its own mesh's)."""
    whole = _whole(shell)
    if shell.get('cut') is not None:
        lo, hi = _facts(whole, meshes=True)[1][shell['cut'][0]]
    else:
        lo, hi = _facts(whole)[0]
    return [v for k in range(3) for v in (lo[k], hi[k])]


def mesh_name(shell):
    """A name for the shape's mesh from its numbers."""
    digest = hashlib.sha256(canonical(_whole(shell)).encode()).hexdigest()
    cut = shell.get('cut')
    return 'Shell_%d_%s' % (len(shell['parts']), digest[:12]) + ('_%dof%d' % (cut[0] + 1, cut[1]) if cut else '')


def counts_words(out):
    """What a built shape is, in words: its triangles and collision elements."""
    return '%d triangles, %d collision element%s' % (out['counts']['triangles'], len(out['solids']),
                                                     '' if len(out['solids']) == 1 else 's')
