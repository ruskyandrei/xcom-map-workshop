"""The dropship intro's flights, read from CIN_DropshipIntros (the Skyranger place plan's Part A read 5, for its flight
picker S9). Read-only: no package is changed.

  python -B tools/upk/intro_flights.py <game>/XEW/XComGame/CookedPCConsole/CIN_DropshipIntros.upk
                                       [--json <out.json>] [--evidence <evidence.json>]

The intro plays one of nine flights, each a matinee (SeqAct_Interp) fired by a remote event `CIN_PlayDS_01` to
`CIN_PlayDS_08` or `CIN_PlayDS_Highway1`. A map's case in the intro's Switch Strings leads to a Set Location of the
rig (`SkeletalMeshActor_6`, "CineDummy"), or through a Compare Int of `GroupNumber` to one of three, and each Set
Location to its own Activate Remote Event naming the flight (map_cases reads the places).

The ship's path in is not in the matinee's movement keys: the dropship (`SkeletalMeshActor_2`) and the "Calibrator"
it is hard-attached to (`SkeletalMeshActor_1`, based on the rig) each hold one key or a few, relative to their base;
the flight itself is the Skyranger skeleton's `Hover_bindjoint` translation in the dropship's animations
(`Anim_Land_Vertical2`, `Anim_ApproachAndHover1`...: AKF_VariableKeyLerp, translation ACF_None, rotation
ACF_Fixed48NoW or ACF_Float96NoW), played by the matinee's Anim Control track (start time, start and end offsets,
rate). So a point of the path at a matinee time is the Hover bone's place in the mesh (its root bone stays at the
origin in every flight), turned by the mesh's RotOrigin (yaw 180), then by the dropship's key and the Calibrator's
key: a place in the rig's frame (x forward, y, z up as the game's world axes turned by the rig's yaw; the place
read for a map is the rig's Set Location). A matinee's movement keys of an actor that has a base are relative to
that base (to a bone's frame when based on a bone), as the engine's InterpTrackMove does. In that frame the landed
ship's nose points to -y and its ramp to +y (the ship's left is -x), its Hover bone 222 over the rig: "ahead",
"behind", "left" and "right" in the picker's words are the ship's.

Each flight's cameras are read the same way (the Director's cuts, each camera's base: the Calibrator, or the
dropship's `apStagingArea` bone), for how far they go from the rig; the soldier and MEC slots a flight shows are
its groups bound to the named variables `Soldier1`..`Soldier6`, `Mec1`..`Mec6`.

--json writes the editor's data (tools/viewer/dropship_flights.json): each flight's id, event, name, line, MECs,
length, camera reach and path (a few dozen points), and for each map its places by group with the Set Location,
its Activate Remote Event and the flight it names. --evidence writes the fuller reading (every place's location,
yaw, event name offset, the cameras, the console preview events).
"""
import argparse
import collections
import json
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import upkinfo  # noqa: E402
from props import props_start, read_tags  # noqa: E402

RIG = 'SkeletalMeshActor_6'
FLIGHT_EVENTS = ['CIN_PlayDS_%02d' % k for k in range(1, 9)] + ['CIN_PlayDS_Highway1']
SHIP_BONE = 'Hover_bindjoint'
JUMP = 100.0          # the least step (units, a 30th of a second) taken for a jump, when 3 times its neighbours'
SLOTS = ['Soldier%d' % k for k in range(1, 7)] + ['Mec%d' % k for k in range(1, 7)] + ['Shiv%d' % k for k in range(1, 7)]

# The picker's words for each flight (read 5): what the matinee's tracks show, in a few words.
WORDS = {
    '01': ('Vertical landing', 'Drops straight down onto the spot from about 3,400 up, seen from one camera on the '
           'ground ahead and to the left. No soldiers shown.'),
    '02': ('From the left', 'Glides in from the left and behind, from about 2,800 away, seen from one camera ahead '
           'and to the right. The squad and MECs walk out.'),
    '03': ('Street, long', 'A long low curve in from far ahead and to the right (about 18,000 away) round to behind '
           'the spot; three shots, one riding the ship. The squad and MECs walk out.'),
    '04': ('Highway', 'Comes in high from far behind and to the left (about 24,000 away), hovers, then lands '
           'straight; opening, landing, cabin and exit shots. The squad and MECs walk out.'),
    '05': ('Helicopter shot', 'Curves in from the right (about 15,000 away) with one camera flying high alongside; '
           'ends still hovering about 230 up. No soldiers shown.'),
    '06': ('From the left, rear camera', 'The glide of 02 in from the left and behind, seen from one camera behind '
           'the ship. The squad and MECs walk out.'),
    '07': ('Street, short', 'Only the last 1,400 units of the street landing, low from behind, from one close '
           'camera. The squad and MECs walk out.'),
    '08': ('Highway, short', 'Only the last settle of the highway landing: a cabin shot, then the exit. The squad '
           'and MECs walk out.'),
    'Highway1': ('Highway, rain', 'Flight 04 with rain: the same approach, landing and shots, about 2 s longer, '
                 'with spray and rain effects in place of dust.'),
}


# ---------------------------------------------------------------------------------------------------- the package
class Intro:
    """The package's tables and a reader of each export's tagged properties."""

    def __init__(self, path):
        self.b, h = upkinfo.load(path)
        self.names, self.imps, self.exps = upkinfo.tables(self.b, h)
        self.full = [upkinfo.objname(n + 1, self.imps, self.exps) for n in range(len(self.exps))]
        self.cls = [upkinfo.clsname(e['cls'], self.imps, self.exps) for e in self.exps]
        self.index = {f: n + 1 for n, f in enumerate(self.full)}
        self.short = {}
        for n, f in enumerate(self.full):
            self.short.setdefault(f.split('.')[-1], n + 1)
        self._props = {}

    def props(self, i):
        """{name (with [k] past index 0): row} of export i; a row is (name, kind, sub, index, at, size)."""
        if i not in self._props:
            e = self.exps[i - 1]
            rows, after = read_tags(self.b, props_start(self.b, e, self.names), e['off'] + e['size'], self.names)
            self._props[i] = ({(r[0] if r[3] == 0 or r[1] == 'BoolProperty' else '%s[%d]' % (r[0], r[3])): r
                               for r in rows}, after)
        return self._props[i][0]

    def native(self, i):
        """The offset after export i's tagged properties."""
        self.props(i)
        return self._props[i][1]

    def name_at(self, at):
        k, n = struct.unpack_from('<ii', self.b, at)
        return self.names[k] + ('' if n == 0 else '_%d' % (n - 1))

    def ref(self, row):
        return struct.unpack_from('<i', self.b, row[4])[0]

    def obj(self, k):
        return None if k == 0 else upkinfo.objname(k, self.imps, self.exps).split('.')[-1]

    def float(self, row):
        return struct.unpack_from('<f', self.b, row[4])[0]

    def int(self, row):
        return struct.unpack_from('<i', self.b, row[4])[0]

    def vec(self, row):
        return struct.unpack_from('<3f', self.b, row[4])

    def rot(self, row):
        return struct.unpack_from('<3i', self.b, row[4])

    def text(self, row):
        n = struct.unpack_from('<i', self.b, row[4])[0]
        if n > 0:
            return self.b[row[4] + 4:row[4] + 3 + n].decode('latin-1')
        return self.b[row[4] + 4:row[4] + 4 - 2 * n - 2].decode('utf-16-le') if n < 0 else ''

    def structs(self, row):
        """The elements of an array of tagged structs, each a dict as props gives."""
        at, size = row[4], row[5]
        n = struct.unpack_from('<i', self.b, at)[0]
        o, out = at + 4, []
        for _ in range(n):
            rows, o = read_tags(self.b, o, at + size, self.names)
            out.append({(r[0] if r[3] == 0 or r[1] == 'BoolProperty' else '%s[%d]' % (r[0], r[3])): r for r in rows})
        return out

    def struct(self, row):
        rows, _ = read_tags(self.b, row[4], row[4] + row[5], self.names)
        return {(r[0] if r[3] == 0 or r[1] == 'BoolProperty' else '%s[%d]' % (r[0], r[3])): r for r in rows}

    def refs(self, row):
        n = struct.unpack_from('<i', self.b, row[4])[0]
        return list(struct.unpack_from('<%di' % n, self.b, row[4] + 4))

    def outputs(self, i):
        """[(link name, [(target export, input index)])] of a sequence op."""
        p = self.props(i)
        out = []
        for ol in self.structs(p['OutputLinks']) if 'OutputLinks' in p else []:
            links = []
            for l in self.structs(ol['Links']) if 'Links' in ol else []:
                if 'LinkedOp' in l:
                    links.append((self.ref(l['LinkedOp']), self.int(l['InputLinkIdx']) if 'InputLinkIdx' in l else 0))
            out.append((self.text(ol['LinkDesc']) if 'LinkDesc' in ol else '', links))
        return out

    def variables(self, i):
        """{link name: [variable export]} of a sequence op."""
        p = self.props(i)
        out = collections.OrderedDict()
        for vl in self.structs(p['VariableLinks']) if 'VariableLinks' in p else []:
            out[self.text(vl['LinkDesc']) if 'LinkDesc' in vl else ''] = (
                self.refs(vl['LinkedVariables']) if 'LinkedVariables' in vl else [])
        return out


# ------------------------------------------------------------------------------------------------------ the maths
def rot_matrix(pitch, yaw, roll):
    """The engine's FRotationMatrix of a rotator in radians, rows (a point is a row vector: p' = p M)."""
    sp, cp, sy, cy, sr, cr = (math.sin(pitch), math.cos(pitch), math.sin(yaw), math.cos(yaw), math.sin(roll),
                              math.cos(roll))
    return ((cp * cy, cp * sy, sp),
            (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp),
            (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp))


def quat_matrix(q):
    """The engine's FQuatRotationTranslationMatrix rows of a quaternion (x, y, z, w)."""
    x, y, z, w = q
    x2, y2, z2 = x + x, y + y, z + z
    xx, xy, xz, yy, yz, zz = x * x2, x * y2, x * z2, y * y2, y * z2, z * z2
    wx, wy, wz = w * x2, w * y2, w * z2
    return ((1 - (yy + zz), xy + wz, xz - wy), (xy - wz, 1 - (xx + zz), yz + wx), (xz + wy, yz - wx, 1 - (xx + yy)))


def mul(a, b):
    return tuple(tuple(sum(a[r][k] * b[k][c] for k in range(3)) for c in range(3)) for r in range(3))


def apply(m, p):
    return tuple(p[0] * m[0][c] + p[1] * m[1][c] + p[2] * m[2][c] for c in range(3))


def compose(child, parent):
    """A transform (M, T) of a child in its parent's frame, then the parent's: the child in the parent's parent's."""
    m = mul(child[0], parent[0])
    t = apply(parent[0], child[1])
    return m, (t[0] + parent[1][0], t[1] + parent[1][1], t[2] + parent[1][2])


def point(tf, p=(0.0, 0.0, 0.0)):
    q = apply(tf[0], p)
    return (q[0] + tf[1][0], q[1] + tf[1][1], q[2] + tf[1][2])


def euler_transform(pos, euler_deg):
    """A matinee key: its place and its Euler (roll, pitch, yaw in degrees, the engine's MakeFromEuler)."""
    roll, pitch, yaw = (math.radians(a) for a in euler_deg)
    return rot_matrix(pitch, yaw, roll), tuple(pos)


IDENTITY = (((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), (0.0, 0.0, 0.0))
UNIT = 65536.0


def rotator_transform(pos, rot):
    return rot_matrix(rot[0] * 2 * math.pi / UNIT, rot[1] * 2 * math.pi / UNIT, rot[2] * 2 * math.pi / UNIT), tuple(pos)


# ----------------------------------------------------------------------------------------------- matinee curves
def curve(intro, row, kind):
    """The points of an InterpCurveFloat or InterpCurveVector: [(in, out, arrive, leave, mode)]."""
    s = intro.struct(row)
    pts = []
    for p in intro.structs(s['Points']) if 'Points' in s else []:
        if kind == 'float':
            val = lambda k: intro.float(p[k]) if k in p else 0.0  # noqa: E731
        else:
            val = lambda k: intro.vec(p[k]) if k in p else (0.0, 0.0, 0.0)  # noqa: E731
        pts.append((intro.float(p['InVal']) if 'InVal' in p else 0.0, val('OutVal'), val('ArriveTangent'),
                    val('LeaveTangent'), intro.name_at(p['InterpMode'][4]).split('::')[-1] if 'InterpMode' in p
                    else 'CIM_Linear'))
    return pts


def evaluate(pts, t, default):
    """The engine's FInterpCurve::Eval: held before the first and after the last point, constant, linear or a
    Hermite curve with the saved tangents between."""
    if not pts:
        return default
    if t <= pts[0][0] or len(pts) == 1:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if a[0] <= t < b[0]:
            break
    span = b[0] - a[0]
    if span <= 0:
        return b[1]
    u = (t - a[0]) / span
    if a[4] == 'CIM_Constant':
        return a[1]
    if a[4] == 'CIM_Linear':
        h00, h10, h01, h11 = 1 - u, 0.0, u, 0.0
    else:
        u2, u3 = u * u, u * u * u
        h00, h10, h01, h11 = 2 * u3 - 3 * u2 + 1, u3 - 2 * u2 + u, -2 * u3 + 3 * u2, u3 - u2
    if isinstance(a[1], float):
        return h00 * a[1] + h10 * span * a[3] + h01 * b[1] + h11 * span * b[2]
    return tuple(h00 * a[1][k] + h10 * span * a[3][k] + h01 * b[1][k] + h11 * span * b[2][k] for k in range(3))


class Move:
    """An InterpTrackMove: its place and Euler at a time, from PosTrack and EulerTrack or its six axis subtracks."""

    AXES = ('AXIS_TranslationX', 'AXIS_TranslationY', 'AXIS_TranslationZ', 'AXIS_RotationX', 'AXIS_RotationY',
            'AXIS_RotationZ')

    def __init__(self, intro, i):
        p = intro.props(i)
        self.export = intro.full[i - 1].split('.')[-1]
        self.frame = intro.name_at(p['MoveFrame'][4]).split('::')[-1] if 'MoveFrame' in p else 'IMF_World'
        self.rotmode = intro.name_at(p['RotMode'][4]).split('::')[-1] if 'RotMode' in p else 'IMR_Keyframed'
        self.look_at = intro.name_at(p['LookAtGroupName'][4]) if 'LookAtGroupName' in p else None
        self.axes = None
        if 'SubTracks' in p:
            self.axes = {}
            for k, sub in enumerate(intro.refs(p['SubTracks'])):
                sp = intro.props(sub)
                axis = intro.name_at(sp['MoveAxis'][4]).split('::')[-1] if 'MoveAxis' in sp else self.AXES[0]
                self.axes[axis] = curve(intro, sp['FloatTrack'], 'float') if 'FloatTrack' in sp else []
            self.keys = sorted({q[0] for c in self.axes.values() for q in c})
        else:
            self.pos = curve(intro, p['PosTrack'], 'vector') if 'PosTrack' in p else []
            self.euler = curve(intro, p['EulerTrack'], 'vector') if 'EulerTrack' in p else []
            self.keys = [q[0] for q in self.pos]

    def at(self, t):
        """(place, Euler degrees) at matinee time t."""
        if self.axes is not None:
            v = [evaluate(self.axes.get(a, []), t, 0.0) for a in self.AXES]
            return tuple(v[:3]), tuple(v[3:])
        return evaluate(self.pos, t, (0.0, 0.0, 0.0)), evaluate(self.euler, t, (0.0, 0.0, 0.0))

    def transform(self, t):
        pos, euler = self.at(t)
        return euler_transform(pos, euler)


# ------------------------------------------------------------------------------------------- the ship's skeleton
def skeleton(intro, mesh='VEH_Lv1Skyranger.SM_SkyRanger'):
    """The mesh's reference skeleton {bone: (index, parent, quat, position)} and its RotOrigin, from its native data
    (bounds, materials, Origin, RotOrigin, then the bones: name, flags, orientation, position, children, parent,
    colour; 52 bytes each in this version)."""
    i = intro.index[mesh]
    o = intro.native(i) + 28
    o += 4 + 4 * struct.unpack_from('<i', intro.b, o)[0]
    origin = struct.unpack_from('<3f', intro.b, o)
    rot_origin = struct.unpack_from('<3i', intro.b, o + 12)
    o += 24
    count = struct.unpack_from('<i', intro.b, o)[0]
    o += 4
    bones = {}
    for k in range(count):
        name = intro.name_at(o)
        q = struct.unpack_from('<4f', intro.b, o + 12)
        p = struct.unpack_from('<3f', intro.b, o + 28)
        parent = struct.unpack_from('<i', intro.b, o + 44)[0]
        bones[name] = (k, parent, q, p)
        o += 52
    return bones, origin, rot_origin


def no_w(x, y, z):
    w2 = 1.0 - (x * x + y * y + z * z)
    return (x, y, z, math.sqrt(w2) if w2 > 0 else 0.0)


class Anim:
    """One AnimSequence of the dropship's set: its length and each track's keys (AKF_VariableKeyLerp)."""

    def __init__(self, intro, i, bone_names):
        p = intro.props(i)
        self.name = intro.name_at(p['SequenceName'][4])
        self.length = intro.float(p['SequenceLength'])
        self.frames = intro.int(p['NumFrames'])
        rot_format = intro.name_at(p['RotationCompressionFormat'][4]).split('::')[-1] \
            if 'RotationCompressionFormat' in p else 'ACF_Float96NoW'
        trans_format = intro.name_at(p['TranslationCompressionFormat'][4]).split('::')[-1] \
            if 'TranslationCompressionFormat' in p else 'ACF_None'
        key_format = intro.name_at(p['KeyEncodingFormat'][4]).split('::')[-1] \
            if 'KeyEncodingFormat' in p else 'AKF_ConstantKeyLerp'
        if key_format != 'AKF_VariableKeyLerp' or trans_format != 'ACF_None' or \
                rot_format not in ('ACF_Fixed48NoW', 'ACF_Float96NoW'):
            raise ValueError('%s: %s %s %s not read' % (self.name, key_format, trans_format, rot_format))
        offsets = intro.refs(p['CompressedTrackOffsets'])
        at = intro.native(i)
        if struct.unpack_from('<i', intro.b, at)[0] != 0:
            raise ValueError('%s keeps raw animation data' % self.name)
        s = at + 8                                   # the compressed byte stream after its count
        wide = self.frames > 0xFF
        b = self.b = intro.b
        self.tracks = {}
        for t in range(len(offsets) // 4):
            to, tn, ro, rn = offsets[4 * t:4 * t + 4]
            trans = [struct.unpack_from('<3f', b, s + to + 12 * k) for k in range(tn)]
            tf = self._table(s, s + to + 12 * tn, tn, wide) if tn > 1 else [0]
            if rn == 1:
                rots, rf = [no_w(*struct.unpack_from('<3f', b, s + ro))], [0]
            else:
                size = 6 if rot_format == 'ACF_Fixed48NoW' else 12
                rots = []
                for k in range(rn):
                    if size == 6:
                        rots.append(no_w(*((v - 32767) / 32767.0 for v in struct.unpack_from('<3H', b, s + ro + 6 * k))))
                    else:
                        rots.append(no_w(*struct.unpack_from('<3f', b, s + ro + 12 * k)))
                rf = self._table(s, s + ro + size * rn, rn, wide)
            self.tracks[bone_names[t] if t < len(bone_names) else t] = (trans, tf, rots, rf)

    def _table(self, s, o, n, wide):
        """A track's frame table after its keys, from the next 4-byte boundary of the stream: a byte or a word for
        each key, as the sequence has 256 frames or more."""
        o = s + ((o - s + 3) & ~3)
        return list(struct.unpack_from('<%dH' % n, self.b, o)) if wide else list(self.b[o:o + n])

    def bone(self, name, pos):
        """(translation, quaternion) of a bone's track at sequence position `pos` (seconds), lerped between keys."""
        trans, tf, rots, rf = self.tracks[name]
        frame = 0.0 if self.length <= 0 else max(0.0, min(pos / self.length, 1.0)) * (self.frames - 1)
        return lerp_keys(trans, tf, frame, False), lerp_keys(rots, rf, frame, True)


def lerp_keys(keys, table, frame, quat):
    if len(keys) == 1:
        return keys[0]
    if frame <= table[0]:
        return keys[0]
    if frame >= table[-1]:
        return keys[-1]
    for k in range(len(table) - 1):
        if table[k] <= frame < table[k + 1]:
            break
    u = (frame - table[k]) / float(table[k + 1] - table[k])
    a, b = keys[k], keys[k + 1]
    if quat:
        if sum(x * y for x, y in zip(a, b)) < 0:
            b = tuple(-x for x in b)
        q = tuple(x + (y - x) * u for x, y in zip(a, b))
        n = math.sqrt(sum(x * x for x in q)) or 1.0
        return tuple(x / n for x in q)
    return tuple(x + (y - x) * u for x, y in zip(a, b))


class AnimControl:
    """An InterpTrackAnimControl: which sequence plays at a matinee time, and where in it."""

    def __init__(self, intro, i):
        p = intro.props(i)
        self.keys = []
        for k in intro.structs(p['AnimSeqs']) if 'AnimSeqs' in p else []:
            self.keys.append(dict(
                start=intro.float(k['StartTime']) if 'StartTime' in k else 0.0,
                anim=intro.name_at(k['AnimSeqName'][4]) if 'AnimSeqName' in k else None,
                startOffset=intro.float(k['AnimStartOffset']) if 'AnimStartOffset' in k else 0.0,
                endOffset=intro.float(k['AnimEndOffset']) if 'AnimEndOffset' in k else 0.0,
                rate=intro.float(k['AnimPlayRate']) if 'AnimPlayRate' in k else 1.0,
                looping=bool(intro.b[k['bLooping'][4]]) if 'bLooping' in k else False,
                reverse=bool(intro.b[k['bReverse'][4]]) if 'bReverse' in k else False))

    def at(self, t, anims):
        """(sequence name, position in it in seconds) at matinee time t, as InterpTrackAnimControl does: before the
        first key its start, else the last key started, its position clamped (or looped) between its offsets."""
        if not self.keys:
            return None, 0.0
        if t < self.keys[0]['start']:
            k = self.keys[0]
            return k['anim'], k['startOffset']
        k = [x for x in self.keys if x['start'] <= t][-1]
        span = anims[k['anim']].length - k['startOffset'] - k['endOffset']
        pos = (t - k['start']) * k['rate']
        pos = math.fmod(pos, span) if k['looping'] and span > 0 else max(0.0, min(pos, span))
        pos += k['startOffset']
        if k['reverse']:
            pos = anims[k['anim']].length - pos
        return k['anim'], pos


# ------------------------------------------------------------------------------------------------- the flights
def flight_id(event):
    return event[len('CIN_PlayDS_'):]


def kismet(intro):
    """The ops of Main_Sequence: {export: class}, and each op's incoming links {target: [(source, output name,
    input index)]}."""
    ops = {i: intro.cls[i - 1] for i in range(1, len(intro.exps) + 1)
           if intro.full[i - 1].count('.') == 3 and '.Main_Sequence.' in intro.full[i - 1]}
    incoming = collections.defaultdict(list)
    for i, c in ops.items():
        if c.startswith('SeqVar') or c.startswith('Interp'):
            continue
        for desc, links in intro.outputs(i):
            for target, idx in links:
                incoming[target].append((i, desc, idx))
    return ops, incoming


def binding(intro, var):
    """What a matinee group's variable holds: ('named', name), ('object', actor) or ('list', export)."""
    p = intro.props(var)
    c = intro.cls[var - 1]
    if c == 'SeqVar_Named':
        return 'named', intro.name_at(p['FindVarName'][4]) if 'FindVarName' in p else None
    if c == 'SeqVar_ObjectList':
        return 'list', intro.full[var - 1].split('.')[-1]
    return 'object', intro.obj(intro.ref(p['ObjValue'])) if 'ObjValue' in p else None


def read_flights(intro):
    """[flight] as the module notes say, and the dropship's sequences {name: Anim}."""
    ops, _ = kismet(intro)
    bones, origin, rot_origin = skeleton(intro)
    animset = intro.index['Dropship.Dropship_Ship']
    bone_names = [intro.name_at(intro.props(animset)['TrackBoneNames'][4] + 4 + 8 * k)
                  for k in range(intro.int(intro.props(animset)['TrackBoneNames']))]
    anims = {}
    for i in intro.refs(intro.props(animset)['Sequences']):
        a = Anim(intro, i, bone_names)
        anims[a.name] = a
    mesh_tf = rotator_transform(origin, rot_origin)  # the mesh's RotOrigin (yaw 180), its Origin (0)
    ref = {name: (q, p) for name, (_, _, q, p) in bones.items()}
    parents = {name: [n for n, v in bones.items() if v[0] == par][0] for name, (_, par, _, _) in bones.items()}

    def bone_tf(name, anim, pos):
        """A bone's frame in the mesh at a sequence position: its track (or its reference pose) up its parents."""
        tf = IDENTITY
        chain = []
        while True:
            chain.append(name)
            if parents[name] == name:
                break
            name = parents[name]
        for n in chain:
            if anim is not None and n in anim.tracks:
                t, q = anim.bone(n, pos)
            else:
                q, t = ref[n]
            tf = compose(tf, (quat_matrix(q), tuple(t)))
        return tf

    cameras = {}
    for i in range(1, len(intro.exps) + 1):
        if intro.cls[i - 1] == 'CameraActor' and intro.full[i - 1].startswith('TheWorld.PersistentLevel.'):
            p = intro.props(i)
            cameras[intro.full[i - 1].split('.')[-1]] = dict(
                base=intro.obj(intro.ref(p['Base'])) if 'Base' in p else None,
                bone=intro.name_at(p['BaseBoneName'][4]) if 'BaseBoneName' in p else None)

    remote = {}
    for i, c in ops.items():
        if c == 'SeqEvent_RemoteEvent':
            p = intro.props(i)
            name = intro.name_at(p['EventName'][4]) if 'EventName' in p else None
            if name in FLIGHT_EVENTS:
                for _, links in intro.outputs(i):
                    for target, _ in links:
                        if ops.get(target) == 'SeqAct_Interp':
                            remote[name] = (i, target)
    previews = {}
    for i, c in ops.items():
        if c == 'SeqEvent_Console':
            p = intro.props(i)
            name = intro.name_at(p['ConsoleEventName'][4])
            for _, links in intro.outputs(i):
                for target, _ in links:
                    tp = intro.props(target)
                    for _, l2 in intro.outputs(target):
                        for m, _ in l2:
                            if ops.get(m) == 'SeqAct_Interp':
                                previews[m] = dict(console=name, action=intro.full[target - 1].split('.')[-1],
                                                   fires=intro.name_at(tp['EventName'][4]))

    flights = []
    for event in FLIGHT_EVENTS:
        if event not in remote:
            continue
        interp = remote[event][1]
        ip = intro.props(interp)
        binds = intro.variables(interp)
        data = binds.pop('Data')[0]
        dp = intro.props(data)
        length = intro.float(dp['InterpLength'])
        groups = {}
        director = None
        for g in intro.refs(dp['InterpGroups']):
            gp = intro.props(g)
            gname = intro.name_at(gp['GroupName'][4]) if 'GroupName' in gp else None
            tracks = intro.refs(gp['InterpTracks']) if 'InterpTracks' in gp else []
            if intro.cls[g - 1] == 'InterpGroupDirector':
                director = tracks
                continue
            groups[gname] = tracks
        held = {k: [binding(intro, v) for v in vs] for k, vs in binds.items() if vs}

        def track(group, cls):
            return [t for t in groups.get(group, []) if intro.cls[t - 1] == cls]

        calib = Move(intro, track('Calibrator', 'InterpTrackMove')[0])
        ship_moves = track('Dropship', 'InterpTrackMove')
        ship = Move(intro, ship_moves[0]) if ship_moves else None
        control = AnimControl(intro, track('Dropship', 'InterpTrackAnimControl')[0])

        def ship_frame(t):
            """The dropship's mesh frame in the rig's frame at matinee time t, and the anim playing."""
            tf = compose(mesh_tf, ship.transform(t) if ship else IDENTITY)
            tf = compose(tf, calib.transform(t))
            name, pos = control.at(t, anims)
            return tf, anims.get(name), pos

        step = 1.0 / 30
        samples = []
        t = 0.0
        while t <= length + 1e-6:
            tf, anim, pos = ship_frame(t)
            samples.append((round(t, 4), point(compose(bone_tf(SHIP_BONE, anim, pos), tf))))
            t += step
        landed = samples[-1][1]
        # a jump: a step between two samples much longer than the steps either side of it (a camera cut hides an
        # actor's key changing, or an Anim Control key starting its sequence at another place)
        steps = [math.dist(a_[1], b_[1]) for a_, b_ in zip(samples, samples[1:])]
        cuts_at = [k + 1 for k, d in enumerate(steps)
                   if d > JUMP and d > 3 * max(steps[k - 1] if k else 0.0, steps[k + 1] if k + 1 < len(steps) else 0.0)]
        jumps = [dict(at=samples[k][0], distance=round(steps[k - 1])) for k in cuts_at]
        # the flight is over when the ship stops moving: the last sample more than a unit from where it ends
        moving = [s for s in samples if math.dist(s[1], landed) > 1.0]
        touchdown = moving[-1][0] if moving else 0.0

        cuts = []
        for t_ in director or []:
            if intro.cls[t_ - 1] == 'InterpTrackDirector':
                for k in intro.structs(intro.props(t_)['CutTrack']) if 'CutTrack' in intro.props(t_) else []:
                    cuts.append((intro.float(k['Time']) if 'Time' in k else 0.0,
                                 intro.name_at(k['TargetCamGroup'][4]) if 'TargetCamGroup' in k else None))
        cuts.sort()
        shots = []
        for k, (start, group) in enumerate(cuts):
            end = cuts[k + 1][0] if k + 1 < len(cuts) else length
            actor = next((v for kind, v in held.get(group, []) if kind == 'object'), None)
            cam = cameras.get(actor, {})
            moves = track(group, 'InterpTrackMove')
            places = []
            if moves:
                mv = Move(intro, moves[0])
                tt = max(start, 0.0)
                while tt <= end + 1e-6:
                    key = mv.transform(tt)
                    if cam.get('base') == 'SkeletalMeshActor_2' and cam.get('bone'):
                        tf, anim, pos = ship_frame(tt)
                        base = compose(bone_tf(cam['bone'], anim, pos), tf)
                    else:
                        base = calib.transform(tt)
                    places.append(point(compose(key, base)))
                    tt += 0.25
            reach = max((math.hypot(q[0], q[1]) for q in places), default=0.0)
            shots.append(dict(group=group, camera=actor, base=cam.get('base'), bone=cam.get('bone'),
                              start=round(max(start, 0.0), 2), end=round(end, 2), reach=round(reach),
                              height=round(max((q[2] for q in places), default=0.0)),
                              lowest=round(min((q[2] for q in places), default=0.0)),
                              rides=bool(cam.get('bone'))))
        shown = [s for s in SLOTS if any(kind == 'named' and v == s for kind, v in held.get(s, []))
                 and any(intro.cls[t_ - 1] in ('InterpTrackAnimControl', 'InterpTrackMove') for t_ in groups.get(s, []))]
        fid = flight_id(event)
        flown = [q for t_, q in samples if t_ <= touchdown + 1e-6] + [landed]
        pieces, last = [], 0
        for k in [c for c in cuts_at if c < len(flown)] + [len(flown)]:
            pieces.append(flown[last:k])
            last = k
        path, breaks = [], []
        for piece in pieces:
            if path:
                breaks.append(len(path))
            share = max(4, round(36 * len(piece) / len(flown)))
            path += simplify(piece, share)
        flights.append(dict(
            id=fid, event=event, matinee=intro.full[interp - 1].split('.')[-1],
            comment=intro.text(ip['ObjComment']) if 'ObjComment' in ip else '',
            seconds=round(length, 2), touchdown=round(touchdown, 2),
            anims=control.keys, calibrator=dict(keys=len(calib.keys), at=[list(map(round2, x)) for x in calib.at(0)]),
            dropship=dict(keys=len(ship.keys) if ship else 0,
                          at=[list(map(round2, x)) for x in ship.at(0)] if ship else None),
            start=[round(c) for c in samples[0][1]], landed=[round(c, 1) for c in landed],
            pathReach=round(max(math.hypot(q[0], q[1]) for _, q in samples)),
            pathTop=round(max(q[2] for _, q in samples)),
            reach=round(max((s['reach'] for s in shots), default=0)),
            jumps=jumps, shots=shots, slots=shown, mecs=any(s.startswith('Mec') for s in shown),
            soldiers=[s for s in shown if s.startswith('Soldier')],
            groups=sorted(g for g in groups if g),
            preview=previews.get(interp),
            path=[[round(c) for c in q] for q in path], breaks=breaks))
    return flights, anims


def round2(x):
    return round(x, 2)


def simplify(points, most):
    """At most `most` points of a polyline: Douglas-Peucker with a tolerance raised until it fits."""
    if len(points) <= 2:
        return points

    def dp(pts, tol):
        if len(pts) <= 2:
            return pts
        a, b = pts[0], pts[-1]
        ab = [b[k] - a[k] for k in range(3)]
        n = math.sqrt(sum(x * x for x in ab)) or 1.0
        far, idx = -1.0, 0
        for k in range(1, len(pts) - 1):
            ap = [pts[k][j] - a[j] for j in range(3)]
            cr = (ap[1] * ab[2] - ap[2] * ab[1], ap[2] * ab[0] - ap[0] * ab[2], ap[0] * ab[1] - ap[1] * ab[0])
            d = math.sqrt(sum(x * x for x in cr)) / n
            if d > far:
                far, idx = d, k
        if far <= tol:
            return [a, b]
        return dp(pts[:idx + 1], tol)[:-1] + dp(pts[idx:], tol)

    tol = 5.0
    out = dp(points, tol)
    while len(out) > most:
        tol *= 1.5
        out = dp(points, tol)
    return out


# -------------------------------------------------------------------------------------------------- the places
COMPARE = {'A < B': lambda g, b: g < b, 'A <= B': lambda g, b: g <= b, 'A == B': lambda g, b: g == b,
           'A >= B': lambda g, b: g >= b, 'A > B': lambda g, b: g > b}


def map_cases(intro, ops):
    """{Set Location export: [(map, group)]}: each Switch String case on the map's name that leads to a Set
    Location (group None) or to a Compare Int of GroupNumber against its ValueB, whose outputs give the groups 0 to
    2 each covers. A two-landing map's `A >= B` covers groups 1 and 2 (kismet_links.intro_anchors reads it as no
    group)."""
    out = collections.defaultdict(list)
    for i, c in ops.items():
        if c != 'SeqCond_SwitchString':
            continue
        p = intro.props(i)
        names = [intro.text(e['StringName']) if 'StringName' in e else '' for e in intro.structs(p['StringArray'])]             if 'StringArray' in p else []
        for k, (_, links) in enumerate(intro.outputs(i)):
            if k >= len(names) or not names[k] or names[k] == 'Default':
                continue
            for target, _ in links:
                if ops.get(target) == 'SeqAct_SetLocation':
                    out[target].append((names[k], None))
                elif ops.get(target) == 'SeqCond_CompareInt':
                    tp = intro.props(target)
                    b = intro.int(tp['ValueB']) if 'ValueB' in tp else 0
                    for desc, l2 in intro.outputs(target):
                        test = COMPARE.get(desc.strip())
                        for t2, _ in l2:
                            if test and ops.get(t2) == 'SeqAct_SetLocation':
                                out[t2] += [(names[k], g) for g in range(3) if test(g, b)]
    return out


def read_places(intro):
    """Every Set Location of the rig with the map cases that lead to it and the Activate Remote Event it leads to."""
    ops, incoming = kismet(intro)
    cases = map_cases(intro, ops)
    by_action = {intro.full[i - 1].split('.')[-1]: sorted(set(v), key=lambda x: (x[0], str(x[1])))
                 for i, v in cases.items()}
    places = []
    for i, c in sorted(ops.items()):
        if c != 'SeqAct_SetLocation':
            continue
        name = intro.full[i - 1].split('.')[-1]
        p = intro.props(i)
        target = [intro.obj(intro.ref(intro.props(v)['ObjValue'])) for v in intro.variables(i).get('Target', [])
                  if 'ObjValue' in intro.props(v)]
        if RIG not in target:
            continue
        follow = [t for _, links in intro.outputs(i) for t, _ in links]
        events = [t for t in follow if ops.get(t) == 'SeqAct_ActivateRemoteEvent']
        row = dict(action=name, export=i, comment=intro.text(p['ObjComment']) if 'ObjComment' in p else '',
                   location=[round(x, 2) for x in intro.vec(p['LocationValue'])] if 'LocationValue' in p else None,
                   yaw=intro.rot(p['RotationValue'])[1] if 'RotationValue' in p else None,
                   cases=[dict(map=m, group=g) for m, g in by_action.get(name, [])])
        if len(events) == 1:
            e = events[0]
            ep = intro.props(e)
            ev = ep['EventName']
            off = ev[4] - intro.exps[e - 1]['off']
            first = props_start(intro.b, intro.exps[e - 1], intro.names) - intro.exps[e - 1]['off']
            row.update(event=intro.full[e - 1].split('.')[-1], eventExport=e, eventName=intro.name_at(ev[4]),
                       eventNameAt=off, eventNameFirst=(first == off - 24),
                       eventComment=intro.text(ep['ObjComment']) if 'ObjComment' in ep else '',
                       eventIncoming=[intro.full[s - 1].split('.')[-1] for s, _, _ in incoming.get(e, [])])
        else:
            row.update(event=None, follows=[intro.full[t - 1].split('.')[-1] for t in follow])
        places.append(row)
    return places


def editor_data(flights, places):
    """The data the editor ships (tools/viewer/dropship_flights.json)."""
    out = dict(flights=[], places={})
    for f in flights:
        name, line = WORDS.get(f['id'], (f['comment'], ''))
        out['flights'].append(dict(id=f['id'], event=f['event'], name=name, line=line, mecs=f['mecs'],
                                   seconds=f['seconds'], reach=f['reach'], path=f['path'], breaks=f['breaks']))
    for p in places:
        if not p.get('event'):
            continue
        for case in p['cases']:
            group = 'single' if case['group'] is None else str(case['group'])
            out['places'].setdefault(case['map'], {})[group] = dict(
                action=p['action'], event=p['event'], flight=flight_id(p['eventName']))
    out['places'] = {m: out['places'][m] for m in sorted(out['places'])}
    return out


def compact(text):
    """JSON text with each list of numbers on one line (a path's points)."""
    import re
    return re.sub(r'\[\s*(-?\d[\d.e+-]*(?:,\s*-?\d[\d.e+-]*)*)\s*\]',
                  lambda m: '[' + ', '.join(x.strip() for x in m.group(1).split(',')) + ']', text)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('intro', type=Path, help='CIN_DropshipIntros.upk (a copy of the game\'s)')
    a.add_argument('--json', type=Path, help='write the editor\'s data here')
    a.add_argument('--evidence', type=Path, help='write the fuller reading here')
    args = a.parse_args(argv)
    intro = Intro(args.intro)
    flights, anims = read_flights(intro)
    places = read_places(intro)
    for f in flights:
        print('%-9s %-22s %-32s %5.2f s, lands at %5.2f s; starts %s; path reach %d, top %d; cameras reach %d; '
              'slots %s' % (f['id'], f['event'], repr(f['comment']), f['seconds'], f['touchdown'], f['start'],
                            f['pathReach'], f['pathTop'], f['reach'], ','.join(f['slots']) or '-'))
        for k in f['anims']:
            print('            anim %s from %.2f s: offsets %.2f/%.2f, rate %.2f' % (
                k['anim'], k['start'], k['startOffset'], k['endOffset'], k['rate']))
        for s in f['shots']:
            print('            shot %-16s %-14s %5.2f-%5.2f s reach %5d height %5d..%5d%s' % (
                s['group'], s['camera'], s['start'], s['end'], s['reach'], s['lowest'], s['height'],
                ' (rides the ship)' if s['rides'] else ''))
        if f['preview']:
            print('            preview: console event %s (%s fires %s)' % (
                f['preview']['console'], f['preview']['action'], f['preview']['fires']))
    counts = collections.Counter(flight_id(p['eventName']) for p in places if p.get('event'))
    print('places: %d Set Locations of the rig, %d with one Activate Remote Event each; flights %s' % (
        len(places), sum(1 for p in places if p.get('event')), dict(sorted(counts.items()))))
    shared = [p['action'] for p in places if len({c['map'] for c in p['cases']}) > 1]
    if shared:
        print('Set Locations named by more than one map: %s' % ', '.join(shared))
    unreached = [p['action'] for p in places if not p['cases']]
    if unreached:
        print('Set Locations no map case reaches: %s' % ', '.join(unreached))
    odd = [p['action'] for p in places if p.get('event') and (p['eventNameAt'] != 28 or len(p['eventIncoming']) != 1)]
    if odd:
        print('Activate Remote Events of another layout or with other links in: %s' % ', '.join(odd))
    if args.json:
        args.json.write_text(compact(json.dumps(editor_data(flights, places), indent=1)) + '\n', encoding='utf-8',
                             newline='\n')
    if args.evidence:
        ev = dict(tool='tools/upk/intro_flights.py', flights=flights, places=places,
                  names={n: intro.names.index(n) if n in intro.names else None for n in FLIGHT_EVENTS},
                  anims={k: dict(length=v.length, frames=v.frames) for k, v in sorted(anims.items())})
        args.evidence.write_text(json.dumps(ev, indent=1) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
