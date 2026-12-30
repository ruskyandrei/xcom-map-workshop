"""Pictures of a built map's or prefab's shape drawn by rays (made-shells plan, stage S2, section 7.4): the same
every run, whatever the page or the graphics card does, for an agent to look at and for the checks' findings.

  Camera(eye, target, fov, size)      a pinhole camera (UE3's field of view is across); Camera.ortho for a plan
  render(scene, camera, look, ...)    one picture (an RGB array) and what each pixel met
  turntable(centre, radius)           sixteen views round the thing at three heights, one rig (turntable_sheet)
  game_cameras(target)                the battle camera at its eight turns (game_views_sheet: the floors cut away
                                      one by one)
  eye_cameras(places)                 eye height at doors and openings and inside each room (eye_sheet)
  pair(a, b, cameras)                 the same views of two things side by side
  inspect(scene, camera, ...)         the looks that show faults: backs, pieces, a checker, lightmap density,
                                      collision over the drawn shape, floors and cover over the plan
  sheet(pictures, captions, columns)  pictures in a grid, each with its caption

The looks: 'shade' (grey by light), 'pieces' (each piece a colour of its own), 'checker' (a checker on the texture
coordinates: stretch shows as cells that are not square), 'density' (lightmap texels a unit, blue few to red many),
'collision' (the drawn shape with collision laid over it: red where collision stands with nothing drawn before it,
blue where something is drawn with no collision behind it). In every look the back of a one-sided face is magenta.

The battle camera (audit A5, research/made-shells-camera.md), read from the game's own script defaults in
XComGame.upk, nothing in the game: XGCameraView's m_vDirection (-0.59, 0.52, -0.62), a pitch of 38.25 degrees down,
yaw 138.6 degrees at the start; its m_fFOV 70 degrees; its m_fDistance 1256 from the point looked at, which the zoom
(XComPresentationLayer.ZoomCameraScroll: 0.25 to 4) multiplies; and its turns, 45 degrees a press
(XComTacticalInput's DPad_Left and DPad_Right in its ActiveUnit_Moving and ActiveUnit_Firing states call
XComTacticalController.YawCamera with 45 and -45), so eight turns. The mouse's own FOV and distance (m_fMouseFOV 30,
m_fMouseDefaultDistance 3500) are never taken: XGCameraView.PostBeginPlay tests false before them.
"""
import colorsys
import math
from pathlib import Path
import sys
import zlib

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('shapes')
import geometry  # noqa: E402

GAME_DIRECTION = np.array([-0.59, 0.52, -0.62])     # XGCameraView.m_vDirection (the way the battle camera looks)
GAME_PITCH = math.degrees(math.atan2(-GAME_DIRECTION[2], math.hypot(GAME_DIRECTION[0], GAME_DIRECTION[1])))
GAME_YAW = math.degrees(math.atan2(GAME_DIRECTION[1], GAME_DIRECTION[0]))
GAME_FOV = 70.0                                       # XGCameraView.m_fFOV
GAME_DISTANCE = 1256.0                                # XGCameraView.m_fDistance (at zoom 1)
GAME_ZOOM = (0.25, 4.0)                               # XComPresentationLayer.ZoomCameraScroll's bounds
GAME_TURN = 45.0                                      # XComTacticalInput DPad_Left/Right: YawCamera(-45), (45)
GAME_TURNS = 8
EYE = 80.0                                            # eye height over a floor, for the eye views (about a soldier's)
LIGHT = np.array([0.45, -0.35, 0.82]) / np.linalg.norm([0.45, -0.35, 0.82])
BACK = np.array([255, 0, 255], float)                 # the back of a one-sided face, in every look
SKY = (np.array([196, 214, 232], float), np.array([150, 170, 196], float))


class Camera:
    """A pinhole camera at `eye` looking at `target`; `fov` across in degrees; size (width, height) in pixels. With
    `ortho` (the width the picture spans, in units) it looks along eye -> target with parallel rays (a plan)."""

    def __init__(self, eye, target, fov=50.0, size=(320, 200), up=(0.0, 0.0, 1.0), ortho=None, name=''):
        self.eye = np.asarray(eye, float)
        self.target = np.asarray(target, float)
        self.fov, self.size, self.ortho, self.name = float(fov), (int(size[0]), int(size[1])), ortho, name
        f = self.target - self.eye
        self.forward = f / max(np.linalg.norm(f), 1e-9)
        up = np.asarray(up, float)
        if abs(float(self.forward @ up)) > 0.999:
            up = np.array([0.0, 1.0, 0.0])
        r = np.cross(self.forward, up)
        self.right = r / np.linalg.norm(r)
        self.up = np.cross(self.right, self.forward)

    def rays(self):
        """(origins (h * w, 3), directions (h * w, 3)), row by row from the top left."""
        w, h = self.size
        xs = (np.arange(w) + 0.5) / w * 2 - 1
        ys = 1 - (np.arange(h) + 0.5) / h * 2
        gx, gy = np.meshgrid(xs, ys)
        if self.ortho:
            half_w = self.ortho / 2
            half_h = half_w * h / w
            origins = self.eye + gx.reshape(-1, 1) * half_w * self.right + gy.reshape(-1, 1) * half_h * self.up
            dirs = np.broadcast_to(self.forward, origins.shape).copy()
            return origins, dirs
        t = math.tan(math.radians(self.fov) / 2)
        dirs = self.forward + gx.reshape(-1, 1) * t * self.right + gy.reshape(-1, 1) * t * h / w * self.up
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        return np.broadcast_to(self.eye, dirs.shape).copy(), dirs

    def project(self, points):
        """Pixel positions (x, y) of world points, and whether each lies in front of the camera."""
        pts = np.asarray(points, float).reshape(-1, 3)
        w, h = self.size
        rel = pts - self.eye
        z = rel @ self.forward
        x, y = rel @ self.right, rel @ self.up
        if self.ortho:
            half_w = self.ortho / 2
            px, py = x / half_w, y / (half_w * h / w)
        else:
            t = math.tan(math.radians(self.fov) / 2)
            with np.errstate(divide='ignore', invalid='ignore'):
                px, py = x / (z * t), y / (z * t * h / w)
        return np.stack([(px + 1) / 2 * w, (1 - py) / 2 * h], 1), z > 0


def aimed(place, toward=None, distance=420.0, fov=50.0, size=(320, 240), name=''):
    """A camera aimed at `place` from `distance` away on the side of `toward` (a point or a direction it is seen
    from; default from above and to the south-west at the battle camera's pitch)."""
    place = np.asarray(place, float)
    if toward is None:
        d = -GAME_DIRECTION / np.linalg.norm(GAME_DIRECTION)
    else:
        toward = np.asarray(toward, float)
        d = toward - place if np.linalg.norm(toward - place) > 1e-6 else np.array([0.0, 0.0, 1.0])
        if np.linalg.norm(toward) <= 1.0 + 1e-6:      # a direction
            d = toward
        d = d / max(np.linalg.norm(d), 1e-9)
    return Camera(place + d * distance, place, fov=fov, size=size, name=name)


def piece_colour(name):
    """A colour of its own for a piece, from its name (the same every run)."""
    h = (zlib.crc32(name.encode()) % 360) / 360.0
    r, g, b = colorsys.hsv_to_rgb(h, 0.55, 0.95)
    return np.array([r, g, b]) * 255


def _scene_without(scene, hide):
    """(the scene less the pieces `hide`, the old index of each kept piece)."""
    if not hide:
        return scene, np.arange(len(scene.pieces))
    keep = [k for k in range(len(scene.pieces)) if k not in hide]
    return scene.subset(keep), np.array(keep, np.int64)


def barycentric(points, tris):
    """Barycentric weights (n, 3) of points on their triangles (n, 3, 3)."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    v0, v1, v2 = b - a, c - a, points - a
    d00 = (v0 * v0).sum(1)
    d01 = (v0 * v1).sum(1)
    d11 = (v1 * v1).sum(1)
    d20 = (v2 * v0).sum(1)
    d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01
    with np.errstate(divide='ignore', invalid='ignore'):
        v = np.where(den != 0, (d11 * d20 - d01 * d21) / den, 0.0)
        w = np.where(den != 0, (d00 * d21 - d01 * d20) / den, 0.0)
    return np.stack([1 - v - w, v, w], 1)


def density(scene):
    """Lightmap texels a unit of each triangle (NaN without a lightmap texture)."""
    if scene.light is None:
        return np.full(len(scene.tris), np.nan)
    t = scene.light
    area = np.abs((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1])
                  - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1])) / 2
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.sqrt(area / np.maximum(scene.area, 1e-9))


def _ramp(x):
    """Blue (0) through green to red (1)."""
    x = np.clip(x, 0, 1)
    return np.stack([np.clip(2 * x - 0.6, 0, 1), np.clip(1.4 - np.abs(2 * x - 1) * 1.6, 0, 1),
                     np.clip(1.2 - 2 * x, 0, 1)], -1) * 255


def render(scene, camera, look='shade', hide=(), collision=None, far=1.0e6):
    """One picture of `scene` from `camera` (an (h, w, 3) uint8 array) and what each pixel met: dict(piece (the
    scene's own index, -1 for none), front, distance, point). `hide`: pieces left out (the cutaway); `collision`: a
    Scene of collision for the 'collision' look."""
    sub, old = _scene_without(scene, set(hide))
    origins, dirs = camera.rays()
    got = sub.rays().hit(origins, dirs, far=far) if len(sub.tris) else dict(
        triangle=np.full(len(dirs), -1), piece=np.full(len(dirs), -1), distance=np.full(len(dirs), np.inf),
        front=np.zeros(len(dirs), bool), point=origins + dirs * far, two_sided=np.zeros(len(dirs), bool))
    tri = got['triangle']
    hit = tri >= 0
    w, h = camera.size
    up = np.clip(dirs[:, 2] * 0.5 + 0.5, 0, 1)[:, None]
    img = SKY[0] * up + SKY[1] * (1 - up)
    n = np.zeros_like(dirs)
    n[hit] = sub.normal[tri[hit]]
    facing = np.where((n * dirs).sum(1) > 0, -1.0, 1.0)[:, None]
    shade = 0.38 + 0.62 * np.clip(((n * facing) * LIGHT).sum(1), 0, 1)
    base = np.full((len(dirs), 3), 200.0)
    if look == 'pieces':
        cols = np.array([piece_colour(pc.name) for pc in sub.pieces]) if sub.pieces else np.zeros((0, 3))
        base[hit] = cols[sub.owner[tri[hit]]]
    elif look == 'checker' and sub.uv is not None:
        b = barycentric(got['point'][hit], sub.tris[tri[hit]])
        uv = (sub.uv[tri[hit]] * b[:, :, None]).sum(1)
        cell = (np.floor(uv[:, 0] * 8) + np.floor(uv[:, 1] * 8)) % 2
        base[hit] = np.where(cell[:, None] > 0, [235.0, 235.0, 235.0], [90.0, 90.0, 110.0])
    elif look == 'density':
        dens = density(sub)
        known = np.isfinite(dens)
        lo, hi = (np.percentile(dens[known], 5), np.percentile(dens[known], 95)) if known.any() else (0, 1)
        dh = dens[tri[hit]]
        cols = np.where(np.isfinite(dh)[:, None], _ramp((dh - lo) / max(hi - lo, 1e-6)), [70.0, 70.0, 70.0])
        base[hit] = cols
    lit = base * shade[:, None]
    back = hit & ~got['front'] & ~got['two_sided']
    lit[back] = BACK * shade[back, None]
    img[hit] = lit[hit]
    if look == 'collision' and collision is not None and len(collision.tris):
        col = collision.rays().hit(origins, dirs, far=far)
        cd, dd = col['distance'], got['distance']
        before = np.isfinite(cd) & (cd < dd - 4)
        bare = hit & (~np.isfinite(cd) | (cd > dd + 24))
        img[before] = img[before] * 0.4 + np.array([255.0, 40.0, 40.0]) * 0.6
        img[bare] = img[bare] * 0.45 + np.array([40.0, 90.0, 255.0]) * 0.55
    piece = np.full(len(dirs), -1, np.int64)
    piece[hit] = old[sub.owner[tri[hit]]]
    out = np.clip(img, 0, 255).astype(np.uint8).reshape(h, w, 3)
    return out, dict(piece=piece.reshape(h, w), front=got['front'].reshape(h, w),
                     two_sided=got['two_sided'].reshape(h, w), distance=got['distance'].reshape(h, w),
                     point=got['point'].reshape(h, w, 3))


def collision_scene(world, pieces=None, kind='box'):
    """A Scene of a tile_world.World's collision as it is met with an extent ('box') or by a line ('line'): each
    convex element's hull and each per-triangle mesh, one piece per World piece (its name)."""
    from scipy.spatial import ConvexHull
    import tile_world
    tris, owner, names = [], [], []
    for k, pc in enumerate(world.pieces if pieces is None else pieces):
        els = pc.box_solids if kind == 'box' else pc.line_solids
        got = []
        for el in els:
            if isinstance(el, tile_world.Triangles):
                got.append(el.tri)
            else:
                try:
                    hull = ConvexHull(el.verts)
                except Exception:  # noqa: BLE001  a flat or degenerate element draws nothing
                    continue
                t = el.verts[hull.simplices]
                c = el.verts.mean(0)
                n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                flip = ((t[:, 0] - c) * n).sum(1) < 0
                t[flip] = t[flip][:, ::-1]
                got.append(t)
        if got:
            t = np.concatenate(got)
            tris.append(t)
            owner.append(np.full(len(t), len(names)))
            names.append(pc.name)
    if not tris:
        return geometry.Scene(np.zeros((0, 3, 3)), np.zeros(0), [])
    pieces_out = [geometry.Piece(nm) for nm in names]
    return geometry.Scene(np.concatenate(tris), np.concatenate(owner), pieces_out, two_sided=np.ones(
        sum(len(t) for t in tris), bool))


# ---------------------------------------------------------------- rigs

def bounds_of(scene, pieces=None):
    """(centre, radius) of the pieces' box (all of the scene's by default)."""
    sub = scene if pieces is None else scene.subset(pieces)
    lo, hi = sub.box()
    return (lo + hi) / 2, max(float(np.linalg.norm(hi - lo)) / 2, 1.0)


def turntable(centre, radius, size=(240, 150), azimuths=16, heights=(15.0, 35.0, 60.0), fov=40.0):
    """The turntable rig: `azimuths` views round `centre` at each of `heights` (degrees over the horizon), far enough
    that a sphere of `radius` fills the picture's height."""
    out = []
    t = math.tan(math.radians(fov) / 2) * size[1] / size[0]
    distance = radius / t * 1.05
    for e in heights:
        for k in range(azimuths):
            a = math.radians(360.0 * k / azimuths)
            d = np.array([math.cos(a) * math.cos(math.radians(e)), math.sin(a) * math.cos(math.radians(e)),
                          math.sin(math.radians(e))])
            out.append(Camera(np.asarray(centre) + d * distance, centre, fov=fov, size=size,
                              name='turn %d at %d' % (360 * k // azimuths, e)))
    return out


def game_direction(turn):
    """The battle camera's direction of view at `turn` presses of its turn keys (45 degrees each)."""
    a = math.radians(GAME_YAW + GAME_TURN * turn)
    c = math.cos(math.radians(GAME_PITCH))
    return np.array([math.cos(a) * c, math.sin(a) * c, -math.sin(math.radians(GAME_PITCH))])


def game_cameras(target, size=(320, 180), zoom=1.0, turns=GAME_TURNS):
    """The battle camera at each of its turns looking at `target`, `zoom` times its own distance (within its
    bounds)."""
    zoom = min(max(zoom, GAME_ZOOM[0]), GAME_ZOOM[1])
    target = np.asarray(target, float)
    return [Camera(target - game_direction(k) * GAME_DISTANCE * zoom, target, fov=GAME_FOV, size=size,
                   name='game turn %d' % k) for k in range(turns)]


def game_zoom(radius):
    """The zoom at which the battle camera's picture spans a sphere of `radius` across its height (within bounds)."""
    t = math.tan(math.radians(GAME_FOV) / 2) * 9 / 16
    return min(max(radius / t / GAME_DISTANCE, GAME_ZOOM[0]), GAME_ZOOM[1])


def cut_levels(floors):
    """Report indices of floors with another floor above them in the same building."""
    return [k for stack in geometry.floor_stacks(floors) for k in stack[:-1]]


def cutaway(floors, level):
    """Pieces above the cursor in this building, excluding those it also lists at or below the cursor (F-276)."""
    stack = next((ks for ks in geometry.floor_stacks(floors) if level in ks), ())
    below = set().union(*(floors[k]['pieces'] for k in stack if k <= level))
    return set().union(*(floors[k]['pieces'] for k in stack if k > level)) - below


# ---------------------------------------------------------------- sheets

def caption(img, text, scale=1):
    """The picture with a strip of text under it."""
    from PIL import Image, ImageDraw
    pic = Image.fromarray(img) if isinstance(img, np.ndarray) else img
    strip = 14 * scale
    out = Image.new('RGB', (pic.width, pic.height + strip), (24, 24, 28))
    out.paste(pic, (0, 0))
    ImageDraw.Draw(out).text((3, pic.height + 1), text[:max(8, pic.width // 6)], fill=(235, 235, 235))
    return out


def sheet(pictures, captions=None, columns=4, title=None):
    """Pictures (arrays or PIL images) in a grid, each with its caption; a title strip on top."""
    from PIL import Image, ImageDraw
    captions = captions or [''] * len(pictures)
    tiles = [caption(p, c) for p, c in zip(pictures, captions)]
    if not tiles:
        return Image.new('RGB', (320, 40), (24, 24, 28))
    w = max(t.width for t in tiles)
    h = max(t.height for t in tiles)
    columns = max(1, min(columns, len(tiles)))
    rows = math.ceil(len(tiles) / columns)
    top = 18 if title else 0
    out = Image.new('RGB', (columns * w, rows * h + top), (24, 24, 28))
    if title:
        ImageDraw.Draw(out).text((4, 3), title, fill=(255, 255, 255))
    for k, t in enumerate(tiles):
        out.paste(t, ((k % columns) * w, top + (k // columns) * h))
    return out


def mark(img, camera, points, colour=(255, 230, 0), radius=7):
    """The picture with a ring drawn at each of `points` the camera sees in front of it."""
    from PIL import Image, ImageDraw
    pic = Image.fromarray(img) if isinstance(img, np.ndarray) else img.copy()
    draw = ImageDraw.Draw(pic)
    xy, front = camera.project(points)
    for (x, y), ok in zip(xy, front):
        if ok and -radius <= x <= pic.width + radius and -radius <= y <= pic.height + radius:
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), outline=colour, width=2)
    return pic


def turntable_sheet(scene, pieces=None, size=(240, 150), look='shade'):
    """The turntable as one sheet (sixteen columns, three rows)."""
    centre, radius = bounds_of(scene, pieces)
    sub = scene if pieces is None else scene.subset(pieces)
    cams = turntable(centre, radius, size=size)
    pics = [render(sub, c, look)[0] for c in cams]
    return sheet(pics, [c.name for c in cams], columns=8, title='turntable: 16 round, at 15, 35 and 60 degrees')


def game_views_sheet(target, size=(320, 180), look='shade'):
    """The battle camera's eight turns, once with everything and once for each floor with those above cut away."""
    scene = target.scene.subset(target.own)
    remap = {old: new for new, old in enumerate(target.own)}
    floors = [dict(f, pieces={remap[k] for k in f['pieces'] if k in remap}) for f in target.floors]
    centre, radius = bounds_of(scene)
    zoom = game_zoom(radius)
    pics, caps = [], []
    levels = [None] + cut_levels(floors)
    for level in levels:
        hide = cutaway(floors, level) if level is not None else set()
        look_at = centre.copy()
        if level is not None and floors[level]['boxes']:
            look_at[2] = min(lo[2] for lo, _ in floors[level]['boxes'])
        for cam in game_cameras(look_at, size=size, zoom=zoom):
            pics.append(render(scene, cam, look, hide=hide)[0])
            caps.append('%s, %s' % (cam.name, 'whole' if level is None else 'cursor on floor %d' % level))
    return sheet(pics, caps, columns=8, title='the battle camera: pitch %.1f down, FOV %.0f, zoom %.2f' % (
        GAME_PITCH, GAME_FOV, zoom))


def eye_cameras(places, size=(240, 160), fov=80.0):
    """Eye-height cameras: places [(point on a floor, direction looked, name)]."""
    out = []
    for point, direction, name in places:
        eye = np.asarray(point, float) + [0, 0, EYE]
        d = np.asarray(direction, float)
        d = d / max(np.linalg.norm(d), 1e-9)
        out.append(Camera(eye, eye + d * 100.0, fov=fov, size=size, name=name))
    return out


def eye_sheet(scene, places, size=(240, 160), look='shade'):
    cams = eye_cameras(places, size=size)
    return sheet([render(scene, c, look)[0] for c in cams], [c.name for c in cams], columns=6,
                 title='eye height (%.0f over the floor): doors, openings and rooms' % EYE)


def pair(scene_a, scene_b, cameras_for, size=(320, 200), look='shade', names=('made', 'game')):
    """The same views of two things side by side: cameras_for(scene) gives the cameras for each (the same rig about
    each one's own box)."""
    pics, caps = [], []
    for ca, cb in zip(cameras_for(scene_a), cameras_for(scene_b)):
        pics += [render(scene_a, ca, look)[0], render(scene_b, cb, look)[0]]
        caps += ['%s: %s' % (names[0], ca.name), '%s: %s' % (names[1], cb.name)]
    return sheet(pics, caps, columns=2, title='side by side')


def inspect(scene, camera, collision=None, looks=('shade', 'pieces', 'checker', 'density', 'collision')):
    """One camera in each of the looks that show faults, as one sheet."""
    pics, caps = [], []
    for look in looks:
        if look == 'collision' and collision is None:
            continue
        pics.append(render(scene, camera, look, collision=collision)[0])
        caps.append(look)
    return sheet(pics, caps, columns=len(pics), title='inspect: %s' % camera.name)


def plan_picture(scene, tiles, corner, level_z, box, cover=None, scale=6, cut=None):
    """Floors and cover over the plan: the drawn shape seen from above (cut at `cut` over the floor, so the roof is
    off), each floor tile a square coloured by its state, cover marked on its sides. tiles {(x, y): state} with state
    'reached', 'not reached', 'not meant', 'roof reached'; corner: the game's tile corner (x, y); box (lo, hi) of the
    plan in the world; cover {(x, y): {direction: 'full' or 'low'}} with directions N, S, E, W as tile_rule names
    them (N toward +y, S toward -y, E toward -x, W toward +x)."""
    from PIL import Image, ImageDraw
    lo, hi = np.asarray(box[0], float), np.asarray(box[1], float)
    width = hi[0] - lo[0]
    w = max(8, int(width / 96 * scale * 4))
    h = max(8, int((hi[1] - lo[1]) / 96 * scale * 4))
    top = level_z + (cut if cut is not None else 150.0)
    centre = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, top])
    cam = Camera(centre, centre - [0, 0, 1], size=(w, h), ortho=width, up=(0, 1, 0), name='plan')
    sub = scene
    img, _ = render(sub, cam, 'shade')
    pic = Image.fromarray(img)
    draw = ImageDraw.Draw(pic, 'RGBA')
    colours = {'reached': (60, 200, 90, 110), 'not reached': (255, 150, 0, 150), 'not meant': (255, 0, 60, 150),
               'roof reached': (255, 0, 60, 200)}

    def px(x, y):
        xy, _ = cam.project([[x, y, level_z]])
        return xy[0]
    for (tx, ty), state in tiles.items():
        x0, y0 = corner[0] + tx * 96, corner[1] + ty * 96
        a, b = px(x0 + 4, y0 + 4), px(x0 + 92, y0 + 92)
        draw.rectangle((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])),
                       fill=colours.get(state, (120, 120, 255, 120)))
    for (tx, ty), sides in (cover or {}).items():
        x0, y0 = corner[0] + tx * 96, corner[1] + ty * 96
        for d, kind in sides.items():
            seg = {'N': ((x0 + 8, y0 + 90), (x0 + 88, y0 + 90)), 'S': ((x0 + 8, y0 + 6), (x0 + 88, y0 + 6)),
                   'E': ((x0 + 6, y0 + 8), (x0 + 6, y0 + 88)), 'W': ((x0 + 90, y0 + 8), (x0 + 90, y0 + 88))}[d]
            a, b = px(*seg[0]), px(*seg[1])
            draw.line((a[0], a[1], b[0], b[1]), fill=(20, 60, 255, 255) if kind == 'full' else (90, 190, 255, 255),
                      width=4 if kind == 'full' else 2)
    return pic, cam


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='Pictures of a built map\'s or prefab test\'s shape, drawn by rays.')
    ap.add_argument('built', help='a built map (.upk) or a prefab test folder')
    ap.add_argument('source', nargs='?', help='the project, prefab test project or prefab it was built from')
    ap.add_argument('--shots', required=True, help='the folder the pictures go in')
    ap.add_argument('--look', default='shade', choices=('shade', 'pieces', 'checker', 'density'))
    ap.add_argument('--only', nargs='*', default=('turntable', 'game', 'inspect'),
                    help='which sheets: turntable, game, inspect')
    args = ap.parse_args(argv)
    target = geometry.load(args.built, args.source)
    shots = Path(args.shots)
    shots.mkdir(parents=True, exist_ok=True)
    scene = target.scene.subset(target.own)
    if 'turntable' in args.only:
        turntable_sheet(scene, look=args.look).save(shots / 'turntable.png')
    if 'game' in args.only:
        game_views_sheet(target, look=args.look).save(shots / 'game_views.png')
    if 'inspect' in args.only:
        centre, radius = bounds_of(scene)
        cam = game_cameras(centre, size=(480, 270), zoom=game_zoom(radius))[0]
        inspect(scene, cam).save(shots / 'inspect.png')
    print('pictures in', shots)


if __name__ == '__main__':
    main()
