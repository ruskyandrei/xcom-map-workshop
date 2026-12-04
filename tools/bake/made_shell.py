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
               painted colour its corners take (8 hex digits in the mesh's byte order, B G R A; left out, white)
    parts      [{kind: 'sweep' | 'plate', at: [x, y, z], turn: [pitch, yaw, roll] (degrees), ...}, ...]:
               made_shell_sweep.py's and made_shell_plate.py's numbers
    collision  {mode: 'shell' | 'solid' | 'none' | 'given', tolerance, thickness, solids}: made_shell.solids
    light      {density}: lightmap texels a unit (left out, LIGHT_DENSITY)
    tolerance  how far a chord may stray from its arc (left out, TOLERANCE)
  }}

Its limits (made shells plan, 3.3, decision D16): LIMITS, which the prefab's check (tools/viewer/prefabs.py) and the
compiler's (tools/editor/made_edits.py) hold too; a record over one is refused by the limit's name and number.

build(shell, template) gives the mesh as the Build writes it (made_mesh.assemble with a normal a corner) and its
collision elements; the editor draws the same mesh (tools/viewer/generated.py)."""
import hashlib
import json
import math

import frac_slab
import frac_wall
import hulls
import made_mesh
import made_shell_plate
import made_shell_profile as prof
import made_shell_sweep

PART_KINDS = ('sweep', 'plate')
ROLES = ('structure', 'ground')
MODES = ('shell', 'solid', 'none', 'given')
TOLERANCE = 1.5             # a chord's most distance from its arc, drawn (game units)
COLLISION_TOLERANCE = 12.0  # the collision's simplified profile's
COLLISION_THICKNESS = 16.0  # how thick the collision's pieces are behind a surface
LIGHT_DENSITY = 0.12        # lightmap texels a unit (the ground looks' default)
MAX_VERTICES = 65535        # a mesh's most (16-bit indices); cutting a larger one comes with stage S3
# a record's limits (decision D16): how deep its numbers nest, its parts, the points of any one line (a profile, a
# path, an outline, a hole), and every value in it counted
LIMITS = dict(depth=9, parts=64, points=512, values=32768, heights=16384)
RECIPE = dict(slots={}, colours=dict(outside='ffffffff', interior='ffffffff'),
              lightmap=dict(density=LIGHT_DENSITY, margin=2, interiorDensity=1.0, block=4))
SKIN_MODES = ('run', 'flat')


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
    what it has), or None. The prefab's check and the compiler's ask the same."""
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
            for line in lines:
                if isinstance(line, list) and len(line) > LIMITS['points']:
                    return 'points', LIMITS['points'], len(line)
            heights = part.get('heights')
            if isinstance(heights, list) and len(heights) > LIMITS['heights']:
                return 'heights', LIMITS['heights'], len(heights)
    return None


LIMIT_WORDS = dict(depth='its numbers nest %d deep, past the %d a shape may', values='it holds %d values, past the %d '
                   'a shape may', parts='it has %d parts, past the %d a shape may', points='a line of it has %d points, '
                   'past the %d a line may', heights='a surface of it has %d heights, past the %d a surface may')


def limit_words(problem):
    name, most, has = problem
    return LIMIT_WORDS[name] % (has, most)


# ---------------------------------------------------------------------------------------------------- the record
def check(shell):
    """The shell's numbers checked: ShellError (code, reason) for anything that can't be built. Returns the shell's
    numbers as they are."""
    if not isinstance(shell, dict):
        raise ShellError('shell', 'a shell is its numbers, {skins, parts, ...}')
    problem = limits_problem(shell)
    if problem:
        raise ShellError(problem[0], 'a shape over its limits: %s' % limit_words(problem))
    unknown = sorted(set(shell) - {'role', 'skins', 'parts', 'collision', 'light', 'tolerance'})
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
        allowed = {'kind', 'at', 'turn'} | ({'path', 'profile', 'ends', 'endSkin'} if part['kind'] == 'sweep'
                                           else {'outline', 'holes', 'z0', 'z1', 'faces', 'skin', 'edgeSkin'})
        extra = sorted(set(part) - allowed)
        if extra:
            raise ShellError('field', '%s (a %s) has fields this editor does not know: %s' % (what, part['kind'], ', '.join(extra)))
        try:
            (made_shell_sweep if part['kind'] == 'sweep' else made_shell_plate).check(part, len(skins), what)
        except prof.ProfileError as error:
            raise ShellError(error.code, str(error))
    check_collision(shell.get('collision'), shell)
    light = shell.get('light', {})
    if not isinstance(light, dict) or set(light) - {'density'} or \
            ('density' in light and not (_num(light['density']) and 0.001 <= light['density'] <= 4)):
        raise ShellError('light', "a shape's light is {density}: 0.001 to 4 texels a unit")
    return shell


def check_skin(skin, k):
    if not isinstance(skin, dict) or set(skin) - {'look', 'map', 'colour'}:
        raise ShellError('skin', 'skin %d is {look, map, colour?}' % k)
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
    return 'shell'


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

    def quad(self, corners, normals, slot, uv, chart, cuv):
        """A four-cornered face, split into two triangles where its corners are not in one plane."""
        pts = [self.point(c) for c in corners]
        if _planar(pts):
            self._add(corners, normals, slot, uv, chart, cuv)
        else:
            for tri in ((0, 1, 2), (0, 2, 3)):
                self._add([corners[i] for i in tri], [normals[i] for i in tri], slot, [uv[i] for i in tri], chart,
                          [cuv[i] for i in tri])

    def flat(self, corners, normal, slot, uv, chart, cuv):
        """A flat face (a plate's, an end's): one normal for every corner."""
        self._add(corners, [normal] * len(corners), slot, uv, chart, cuv, face_normal=normal)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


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
    for k, part in enumerate(shell['parts']):
        point, vector = placer(part)
        out = Surface(faces, point, vector, colours)
        try:
            (made_shell_sweep if part['kind'] == 'sweep' else made_shell_plate).build(part, out, shell['skins'], tol, k)
        except prof.ProfileError as error:
            raise ShellError(error.code, str(error))
    if not faces.polys:
        raise ShellError('empty', 'the shape has no faces')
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
            if part['kind'] == 'sweep':
                pieces = made_shell_sweep.collision(part, tol, thick, mode, k)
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


def build(shell, template=None):
    """The mesh of `shell` (gen_mesh's form, a plain static mesh, a section a skin) on the donor's decoded mesh
    `template` (default_template() when None), with dict(solids, lightmapRect, counts)."""
    check(shell)
    template = frac_slab.two_channels(template or default_template())
    faces = faces_of(shell)
    R = dict(RECIPE, lightmap=dict(RECIPE['lightmap'], density=float((shell.get('light') or {}).get('density', LIGHT_DENSITY))))
    pts = [p for poly in faces.polys for p in poly['points']]
    centre = tuple((min(p[k] for p in pts) + max(p[k] for p in pts)) / 2 for k in range(3))
    records = [dict(centre=centre, neighbours=[], dims=[])]
    guid = hashlib.md5(('shell|' + canonical(shell)).encode()).digest()
    try:
        out = made_mesh.assemble(faces, records, template, R, guid, slots=len(shell['skins']), what='a shape')
    except ValueError as error:
        raise ShellError('vertices', '%s (cutting a large shape into meshes comes with a later stage)' % error)
    return dict(out, solids=solids(shell))


def canonical(shell):
    return json.dumps(shell, sort_keys=True, separators=(',', ':'))


def local_box(shell):
    """The box the shape stands in, in its mesh's frame: [x0, x1, y0, y1, z0, z1] of its drawn faces."""
    faces = faces_of(shell)
    pts = [p for poly in faces.polys for p in poly['points']]
    return [v for k in range(3) for v in (min(p[k] for p in pts), max(p[k] for p in pts))]


def mesh_name(shell):
    """A name for the shape's mesh from its numbers."""
    digest = hashlib.sha256(canonical(shell).encode()).hexdigest()
    return 'Shell_%d_%s' % (len(shell['parts']), digest[:12])


def counts_words(out):
    """What a built shape is, in words: its triangles and collision elements."""
    return '%d triangles, %d collision element%s' % (out['counts']['triangles'], len(out['solids']),
                                                     '' if len(out['solids']) == 1 else 's')
