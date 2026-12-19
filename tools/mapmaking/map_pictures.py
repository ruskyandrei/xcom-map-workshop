"""Pictures of a map for an agent to look at: a project of the workspace, a game map as it is, or a prefab, taken in
the editor's own page on the workspace's test server, so a saved project can be looked over before it is built.

    mapmaker shots top <key>          the whole grid from straight above (and in sections, for a large map)
    mapmaker shots sides <key>        each edge of the grid and what lies past it, at a battle camera's angle
    mapmaker shots floors <key>       each storey with the floors above it cut away, from above and at an angle
    mapmaker shots eye <key>          eye height views from the landing zones toward the middle and the buildings
    mapmaker shots fronts <key>       each building's four fronts, square on
    mapmaker shots sheet <key>        one contact sheet of a set of the above
    mapmaker shots marked <key> [<shots file>]   numbered circles and a legend on places to look at
    mapmaker shots prefab <prefab>    a prefab of the workspace from its four sides and above
    mapmaker shots map <map>          a game map with no project, for study
    mapmaker shots asset <id>         a model of the workspace in the asset view (asset_pictures.py)

A project's pictures go into the run of its saved project (map_runs.run_for: the newest run when it is about the
very file saved, else a new one), as runs/<run>/shots/<name>.png, and runs/<run>/shots.json lists them: each
picture's file, camera, target, floor, look and what it is for, in the shots file form of tools/viewer/mark_shots.py
(so a list can be given marks and taken again with `shots marked`). A game map's go into study/<map>/<moment>/.

Every picture is the editor's preview, never the game: the neutral look is even studio light; the game look is the
editor's likeness of the map's lighting (its baked light, the added pieces lit live). The shot list says which look
each picture has. A command opens one headless browser on the workspace's own server for all its pictures.

Places are game units (x, y across, z up). The page's camera has the axes (x, up, y). Every camera is placed from the
grid as the project has it (its stage.grid when it resized the map), so it fits any map. An overhead has game +x to
the right and +y down the picture, as `scene plan` draws a map.
"""
import base64
import datetime
import json
import math
from pathlib import Path

import paths
paths.use('viewer')
import mark_shots  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop, progress
import game_scene
from game_scene import LEVEL, TILE
import map_runs
import workspace

WIDTH, HEIGHT = 1600, 1000      # the page's size; the pictures are its view, the editor's panels hidden
SECTION = 32                    # an overhead of a grid wider or deeper than this many tiles is also taken in sections
TOP_FOV = 20                    # a narrow lens from far above: tall pieces lean little at the picture's edges
BATTLE_PITCH = 45               # how far a battle camera looks down, in degrees
BATTLE_FOV = 50
OUTWARD = 4 * TILE              # how far past an edge its side picture is aimed
EYE = 115                       # a soldier's eyes over the ground, in game units
EYE_FOV = 60
FRONT_FOV = 40
MARKS = 'marks.json'            # a map folder's own shots file for `shots marked`, kept beside its generator
SETS = ('top', 'sides', 'floors', 'eye', 'fronts')
SHEET_SETS = ('top', 'sides', 'floors', 'eye')
PREVIEW = ('Pictures of the editor\'s preview, not of the game: the neutral look is even studio light; the game look '
           'is the editor\'s likeness of the map\'s lighting.')

# The view made ready for a picture: nothing picked, the floors control and the Scene control set, the landing zones'
# markers, the light markers and the effects as the shot says, and the editor's panels hidden (the picture is the
# canvas). Gives what was set: the floor the page took and the canvas's place. The look is set by mark_shots' LOOK.
VIEW = """
const [floor, scenery, markers, effects, lights] = arg;
viewer.select(null);
if (!document.getElementById('mapmakerShots')) {
  const style = document.createElement('style');
  style.id = 'mapmakerShots';
  style.textContent = '#viewport > :not(canvas) { visibility: hidden !important; }';
  document.head.append(style);
}
const pick = (id, value) => {
  const button = document.querySelector(`#${id} button[data-value="${value}"]`);
  if (button && !button.classList.contains('on')) button.click();
  return document.getElementById(id)?.value ?? null;
};
const floorNow = pick('floor', floor), sceneryNow = pick('scenery', scenery);
viewer.setLightsShown?.(Boolean(lights));
viewer.setNormalEffects?.(Boolean(effects));
viewer.setNormalZones?.(Boolean(markers));
// (the page's spawn markers show some kinds only, and a no-spawn volume as a ring over everything under it: an
// overhead draws its own, small and labelled, from viewer.spawns())
viewer.setNormalSpawns?.(false);
const r = viewer.renderer.domElement.getBoundingClientRect();
return {floor: floorNow, scenery: sceneryNow, canvas: {x: r.left, y: r.top, width: r.width, height: r.height}};
"""
LOOK_NOW = "return document.getElementById('lighting')?.value === 'game' ? 'game' : 'neutral';"

# The camera as mark_shots places it, with the near and far planes a picture from this far away needs (a far camera
# with the page's own near plane draws the flat ground pieces through each other).
CAMERA = """([t, c, fov, near, far]) => {
  (%s)([t, c, fov]);
  if (near) { viewer.camera.near = near; viewer.camera.far = far; viewer.camera.updateProjectionMatrix(); }
}""" % mark_shots.CAMERA

# Waits for the picture: the Game look's shaders compiled for the view (it draws nothing until then), then two frames
# drawn with the camera where it is now. A piece's textures load before its piece is put in the view (the page builds
# a piece once its materials are made), and PageSession.open waits for the pieces to stop arriving.
DRAWN = """
const [game] = arg;
if (game) {
  const end = performance.now() + 180000;
  while (!viewer.post.ready()) {
    if (performance.now() > end) return {late: 'the Game look\\'s shaders were not ready in three minutes'};
    await new Promise(resolve => requestAnimationFrame(resolve));
  }
}
await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
return {calls: viewer.renderer.info.render.calls, triangles: viewer.renderer.info.render.triangles, pixelRatio: viewer.renderer.getPixelRatio()};
"""

# A tile grid over an overhead: a line on each tile side, brighter every fifth, with the numbers of every fifth along
# the top and the left. Points are projected through the editor's camera by mark_shots' PROJECT.
GRID = """([lines, labels, spots, areas]) => {
  document.getElementById('mapmakerGrid')?.remove();
  const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg');
  svg.id = 'mapmakerGrid';
  Object.assign(svg.style, {position: 'fixed', left: 0, top: 0, width: innerWidth + 'px', height: innerHeight + 'px',
                            pointerEvents: 'none', zIndex: 9998});
  svg.setAttribute('viewBox', `0 0 ${innerWidth} ${innerHeight}`);
  for (const [a, b, strong] of lines) {
    const l = document.createElementNS(ns, 'line');
    for (const [k, v] of Object.entries({x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: strong ? '#ffe14a' : '#ffffff',
                                         'stroke-opacity': strong ? 0.75 : 0.22, 'stroke-width': strong ? 1.6 : 1})) l.setAttribute(k, v);
    svg.append(l);
  }
  for (const [p, text] of labels) {
    const t = document.createElementNS(ns, 'text');
    for (const [k, v] of Object.entries({x: p[0], y: p[1], 'text-anchor': 'middle', 'dominant-baseline': 'middle',
                                         'font-size': 13, 'font-weight': 700, fill: '#ffe14a', stroke: '#000', 'stroke-width': 3,
                                         'paint-order': 'stroke', 'font-family': 'Segoe UI, sans-serif'})) t.setAttribute(k, v);
    t.textContent = text;
    svg.append(t);
  }
  for (const corners of areas || []) {
    const p = document.createElementNS(ns, 'polygon');
    for (const [k, v] of Object.entries({points: corners.map(c => c.join(',')).join(' '), fill: '#ff5050', 'fill-opacity': 0.12,
                                         stroke: '#ff5050', 'stroke-width': 2, 'stroke-dasharray': '8 5'})) p.setAttribute(k, v);
    svg.append(p);
  }
  for (const [p, letter, colour] of spots || []) {
    const c = document.createElementNS(ns, 'circle');
    for (const [k, v] of Object.entries({cx: p[0], cy: p[1], r: 9, fill: colour, stroke: '#000', 'stroke-width': 1.5})) c.setAttribute(k, v);
    svg.append(c);
    const t = document.createElementNS(ns, 'text');
    for (const [k, v] of Object.entries({x: p[0], y: p[1] + 0.5, 'text-anchor': 'middle', 'dominant-baseline': 'middle',
                                         'font-size': 11, 'font-weight': 700, fill: '#000', 'font-family': 'Segoe UI, sans-serif'})) t.setAttribute(k, v);
    t.textContent = letter;
    svg.append(t);
  }
  document.body.append(svg);
}"""

# The spawn markers an overhead draws (those of the project now, not taken out): a letter and a colour per kind, as
# `scene plan` letters them; a no-spawn volume is a dashed red area.
SPAWN_SPOTS = {'pod': ('P', '#ff5a5a'), 'point': ('a', '#ffb14a'), 'meld': ('M', '#c77dff'), 'start': ('S', '#5ad1ff'),
               'soldier': ('S', '#5ad1ff'), 'dropIn': ('D', '#ff8ad8')}
SPAWNS = """
return (viewer.spawns() || []).filter(s => !s.deleted).map(s => ({kind: s.kind, at: s.at, box: s.box ?? null, actor: s.actor ?? null,
                                                                  layer: s.layer ?? null}));
"""

CLEAR_OVERLAYS = "() => { document.getElementById('mapmakerGrid')?.remove(); document.getElementById('markLayer')?.remove(); }"

# Pieces whose box holds a point (a camera put at a soldier's eyes inside a crate or a ship sees nothing): the highest
# top among them and their meshes. Ground and building shells (wider than eight tiles both ways) are passed over.
INSIDE = """
const [p] = arg;
let top = null; const names = [];
for (const [id, root] of viewer.roots) {
  if (!root.visible) continue;
  const b = viewer.pieceBox(id);
  if (!b || (b[1] - b[0] > 768 && b[3] - b[2] > 768)) continue;
  if (p[0] > b[0] + 4 && p[0] < b[1] - 4 && p[1] > b[2] + 4 && p[1] < b[3] - 4 && p[2] > b[4] && p[2] < b[5]) {
    top = Math.max(top ?? -Infinity, b[5]);
    names.push((viewer.data.meshes[root.userData.source?.mesh]?.name ?? '?').split('.').pop());
  }
}
return {top, names: [...new Set(names)].slice(0, 4)};
"""

BUILDINGS = """
return (viewer.buildingsNow?.() ?? []).map(b => ({name: b.name, floors: b.floors}));
"""
FLOORS = "return [...document.querySelectorAll('#floor button')].map(b => b.dataset.value).filter(v => v !== 'all');"
GROUND = "const [x, y, z] = arg; return viewer.groundAt(x, y, z);"
PREFAB_BOX = """
const r = viewer.builderRecords?.();
return r ? {bounds: r.size?.bounds ?? null, tiles: r.size?.tiles ?? null, pieces: r.counts?.pieces ?? (r.pieces ?? []).length} : null;
"""


# ---- the cameras: pure arithmetic of the grid ---------------------------------------------------------------------

def half_wide(fov, aspect):
    """Half the picture's width as an angle, in radians, for a vertical field of view (degrees) and an aspect."""
    return math.atan(aspect * math.tan(math.radians(fov) / 2))


def fit_distance(width, depth, fov, aspect, margin=1.06):
    """How far a camera looking straight at a w by d rectangle stands so the whole of it is in the picture."""
    return max(width / 2 * margin / math.tan(half_wide(fov, aspect)), depth / 2 * margin / math.tan(math.radians(fov) / 2))


def grid_box(origin, dims):
    """The grid's area across: [x0, y0, x1, y1]."""
    return [origin[0], origin[1], origin[0] + TILE * dims[0], origin[1] + TILE * dims[1]]


def overhead(name, box, ground, aspect, what, margin=1.5 * TILE, floor='all'):
    """A shot straight down over an area [x0, y0, x1, y1] (with a margin round it), +x to the right and +y down the
    picture: the camera stands a little toward +y of its target, so the page's up is the game's -y."""
    x0, y0, x1, y1 = box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin
    d = fit_distance(x1 - x0, y1 - y0, TOP_FOV, aspect, margin=1.0)
    return dict(out=name + '.png', title=what, target=[(x0 + x1) / 2, (y0 + y1) / 2, ground], camera=[0, d * 1e-3, d],
                fov=TOP_FOV, near=max(10, d * 0.25), far=d * 3, floor=floor, grid=True, markers=True, what=what, area=list(box[:4]))


def top_shots(origin, dims, ground, aspect, section=SECTION, base=None):
    """The whole grid from above; for a grid wider or deeper than `section` tiles, also each section of it (at most
    `section` tiles a side, a tile shared with the next), so its pieces stay large enough to read. `base`: the base
    map's grid (origin, dimensions), said beside a project's own where the project's differs."""
    box = grid_box(origin, dims)
    shots = [overhead('top', box, ground, aspect, '%s (%d by %d tiles%s) from straight above: +x right, +y down, the numbers '
                      'count tiles' % (('the project\'s whole grid',) + tuple(dims[:2]) + (other_grid(origin, dims, base),)
                                       if base is not None else ('the whole grid',) + tuple(dims[:2]) + ('',)))]
    if dims[0] <= section and dims[1] <= section:
        return shots
    across, deep = math.ceil(dims[0] / section), math.ceil(dims[1] / section)
    for a in range(across):
        for b in range(deep):
            i0, j0 = round(a * dims[0] / across), round(b * dims[1] / deep)
            i1, j1 = round((a + 1) * dims[0] / across), round((b + 1) * dims[1] / deep)
            i0, j0 = max(0, i0 - (a > 0)), max(0, j0 - (b > 0))
            part = [origin[0] + TILE * i0, origin[1] + TILE * j0, origin[0] + TILE * i1, origin[1] + TILE * j1]
            shots.append(overhead('top-%d-%d' % (a, b), part, ground, aspect, 'tiles %d to %d across, %d to %d down, from '
                                  'straight above' % (i0, i1 - 1, j0, j1 - 1), margin=TILE))
    return shots


def other_grid(origin, dims, base):
    """What a project's grid is beside its base map's: '' where they are one; else the base map's size, and where the
    project's tile 0, 0 stands on it."""
    base_origin, base_dims = base
    if list(dims[:2]) == list(base_dims[:2]) and all(abs(a - b) < 0.01 for a, b in zip(origin[:2], base_origin[:2])):
        return ''
    shift = [(a - b) / TILE for a, b in zip(origin[:2], base_origin[:2])]
    return ('; its base map\'s is %d by %d%s' % (base_dims[0], base_dims[1], '' if not any(abs(s) > 0.01 for s in shift) else
                                                 ', the project\'s tile 0, 0 its %g, %g' % tuple(round(s, 2) for s in shift)))


EDGES = (('y0', (0, 1), 'the low-y edge (the top of the overhead)'), ('x1', (-1, 0), 'the high-x edge (the right of the overhead)'),
         ('y1', (0, -1), 'the high-y edge (the bottom of the overhead)'), ('x0', (1, 0), 'the low-x edge (the left of the overhead)'))


def side_shots(origin, dims, ground, aspect, pitch=BATTLE_PITCH, fov=BATTLE_FOV):
    """Each edge of the grid from over the grid, looking out across it at a battle camera's angle, the whole edge in
    the picture: the boundary and what lies past it, as a player sees it scrolled to that edge."""
    x0, y0, x1, y1 = grid_box(origin, dims)
    middle = {'y0': [(x0 + x1) / 2, y0], 'y1': [(x0 + x1) / 2, y1], 'x0': [x0, (y0 + y1) / 2], 'x1': [x1, (y0 + y1) / 2]}
    length = {'y0': x1 - x0, 'y1': x1 - x0, 'x0': y1 - y0, 'x1': y1 - y0}
    shots = []
    for name, (ix, iy), words in EDGES:
        # (aimed a few tiles past the edge: the edge then lies low in the picture, and most of it is what is past it;
        # the edge, that much nearer the camera than its target, is fitted whole)
        d = max(length[name] / 2 * 1.05 / math.tan(half_wide(fov, aspect)) + OUTWARD * math.cos(math.radians(pitch)), 12 * TILE)
        back, up = d * math.cos(math.radians(pitch)), d * math.sin(math.radians(pitch))
        target = [middle[name][0] - ix * OUTWARD, middle[name][1] - iy * OUTWARD, ground]
        shots.append(dict(out='side-%s.png' % name, title='looking out across %s' % words, target=target, edge=middle[name] + [ground],
                          camera=[ix * back, iy * back, up], fov=fov, near=max(4, d * 0.05), far=max(120000, d * 30),
                          floor='all', grid=False, markers=False, grab=True, scenery='full',
                          what='looking out across %s from over the grid at a battle camera\'s angle: the boundary and '
                               'what lies past it' % words))
    return shots


def union_box(boxes):
    """The box round boxes [x0, y0, z0, x1, y1, z1]: the same form."""
    return [min(b[k] for b in boxes) for k in range(3)] + [max(b[k] for b in boxes) for k in range(3, 6)]


def floor_shots(buildings, values, aspect, pitch=50, fov=BATTLE_FOV):
    """Each storey (the floors control's values '1', '2', ...) of the buildings: from straight above and from above at
    an angle, with the floors above it cut away. `buildings`: [{name, floors: [[box, ...], ...]}], boxes
    [x0, y0, z0, x1, y1, z1]."""
    boxes = [box for b in buildings for f in b['floors'] for box in f]
    if not boxes or not values:
        return []
    whole = union_box(boxes)
    shots = []
    for value in values:
        k = int(value) - 1
        at = [box for b in buildings for box in (b['floors'][k] if k < len(b['floors']) else [])]
        z = min(box[2] for box in at) if at else whole[2]
        words = 'storey %s with the floors above it cut away' % value
        top = overhead('floors-%s-above' % value, [whole[0], whole[1], whole[3], whole[4]], z, aspect,
                       words + ', from straight above', margin=TILE, floor=value)
        top.update(markers=False)
        shots.append(top)
        d = fit_distance(max(whole[3] - whole[0], whole[4] - whole[1]), whole[5] - whole[2] + 2 * LEVEL, fov, aspect)
        back, up = d * math.cos(math.radians(pitch)), d * math.sin(math.radians(pitch))
        shots.append(dict(out='floors-%s-angle.png' % value, title=words + ', from above at an angle', what=words + ', from above at an angle',
                          target=[(whole[0] + whole[3]) / 2, (whole[1] + whole[4]) / 2, z], camera=[-0.6 * back, -0.8 * back, up],
                          fov=fov, near=max(4, d * 0.05), far=max(60000, d * 20), floor=value, grid=False, markers=False))
    return shots


def look_from(name, eye, toward, what):
    """A shot from a point toward another, both [x, y, z]."""
    offset = [eye[k] - toward[k] for k in range(3)]
    if math.hypot(offset[0], offset[1]) < 1:
        offset[0] -= 1          # (straight above: a camera needs a way to face)
    return dict(out=name + '.png', title=what, what=what, target=list(toward), camera=offset, fov=EYE_FOV, near=4, far=120000,
                floor='all', grid=False, markers=False, grab=True, scenery='full')


def eye_shots(froms, tos):
    """A shot from each named place toward each named target, at a soldier's eye height: `froms` and `tos` are
    [{name, at: [x, y, ground z]}]."""
    shots = []
    for a in froms:
        for b in tos:
            if math.hypot(a['at'][0] - b['at'][0], a['at'][1] - b['at'][1]) < TILE: continue
            eye = [a['at'][0], a['at'][1], a['at'][2] + EYE]
            toward = [b['at'][0], b['at'][1], b['at'][2] + (b.get('high') or EYE)]
            shot = look_from('eye-%s-to-%s' % (a['name'], b['name']), eye, toward, 'eye height from %s toward %s' % (a['words'], b['words']))
            shot['from'] = a['name']
            dx, dy = -shot['camera'][0], -shot['camera'][1]
            # The editor camera uses X right, Z up and Y into the top view.
            def direction(x, y):
                return ('+X', '+X +Y', '+Y', '-X +Y', '-X', '-X -Y', '-Y', '+X -Y')[
                    round(math.atan2(y, x) / (math.pi / 4)) % 8]
            shot['orientation'] = dict(forward=direction(dx, dy), right=direction(-dy, dx))
            shot['caption'] = '%s to %s    |    Looking %s    |    Right %s' % (
                a['words'], b['words'], shot['orientation']['forward'], shot['orientation']['right'])
            shots.append(shot)
    return shots


FACES = (('y0', (0, -1)), ('x1', (1, 0)), ('y1', (0, 1)), ('x0', (-1, 0)))


def front_shots(buildings, aspect, fov=FRONT_FOV):
    """Each building's four fronts, square on from outside at its middle height, the whole front in the picture."""
    shots = []
    for n, b in enumerate(buildings):
        boxes = [box for f in b['floors'] for box in f]
        if not boxes: continue
        x0, y0, z0, x1, y1, z1 = union_box(boxes)
        name = slug(b.get('name') or 'building-%d' % (n + 1))
        for face, (nx, ny) in FACES:
            wide = (x1 - x0) if ny else (y1 - y0)
            d = fit_distance(wide, z1 - z0, fov, aspect, margin=1.15)
            at = [(x0 + x1) / 2 if ny else (x0 if nx < 0 else x1), (y0 + y1) / 2 if nx else (y0 if ny < 0 else y1), (z0 + z1) / 2]
            words = '%s\'s %s front, square on' % (b.get('name') or 'building %d' % (n + 1), face.replace('y0', 'low-y').replace('y1', 'high-y')
                                                                                   .replace('x0', 'low-x').replace('x1', 'high-x'))
            # (the near plane two tiles short of the front: what stands further out, a neighbour or a tree, is cut
            # away and the front is seen whole)
            shots.append(dict(out='front-%s-%s.png' % (name, face), title=words, what=words, target=at, camera=[nx * d, ny * d, 0.5],
                              fov=fov, near=max(4, d - 2 * TILE), far=max(60000, d * 20), floor='all', grid=False, markers=False,
                              grab=True, building=b.get('name')))
    return shots


def prefab_shots(bounds, aspect, pitch=30, fov=FRONT_FOV):
    """A prefab from its four sides, from a little above, and from straight above: `bounds` [x0, y0, z0, x1, y1, z1]."""
    x0, y0, z0, x1, y1, z1 = bounds
    middle = [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]
    shots = []
    for face, (nx, ny) in FACES:
        wide, deep = (x1 - x0, y1 - y0) if ny else (y1 - y0, x1 - x0)
        # (seen from a little above, the picture holds the side's height and some of the top's depth)
        tall = (z1 - z0) * math.cos(math.radians(pitch)) + deep * math.sin(math.radians(pitch))
        d = fit_distance(wide, tall, fov, aspect, margin=1.25) + deep / 2
        back, up = d * math.cos(math.radians(pitch)), d * math.sin(math.radians(pitch))
        words = 'the prefab from its %s side, a little above' % face.replace('y0', 'low-y').replace('y1', 'high-y').replace(
            'x0', 'low-x').replace('x1', 'high-x')
        shots.append(dict(out='prefab-%s.png' % face, title=words, what=words, target=middle, camera=[nx * back, ny * back, up],
                          fov=fov, near=4, far=max(60000, d * 20), floor='all', grid=False, markers=False, grab=True))
    top = overhead('prefab-above', [x0, y0, x1, y1], z0, aspect, 'the prefab from straight above', margin=TILE)
    top.update(markers=False, grid=False, grab=True)
    shots.append(top)
    return shots


def place_shots(places, distance=900, pitch=45, fov=BATTLE_FOV):
    """A close look at each place of a map ({name, at: [x, y, z]}), from above at an angle (from the low-x, low-y
    side), the place in the middle."""
    back, up = distance * math.cos(math.radians(pitch)), distance * math.sin(math.radians(pitch))
    return [dict(out='at-%s.png' % p['name'], title='%s, from above at an angle' % p['words'], what='%s, from above at an angle' % p['words'],
                 target=list(p['at']), camera=[-0.6 * back, -0.8 * back, up], fov=fov, near=4, far=120000, floor=p.get('floor', 'all'),
                 grid=False, markers=False, grab=True) for p in places]


def slug(words):
    out = ''.join(c if c.isascii() and c.isalnum() else '-' for c in str(words).lower()).strip('-')
    while '--' in out: out = out.replace('--', '-')
    return out[:40] or 'x'


def parse_place(text, origin):
    """A place given on the command line as tiles, 'i,j' or 'i,j,level' (fractions allowed): {name, words, at}, `at` at
    the tile's middle (or the given fraction) and the level's bottom."""
    try:
        values = [float(v) for v in str(text).split(',')]
    except ValueError:
        values = []
    if len(values) not in (2, 3):
        raise Stop(USAGE, 'a place is tiles: i,j or i,j,level (such as 12,7 or 12.5,7,1), not %r' % text)
    i, j, level = values[0], values[1], values[2] if len(values) == 3 else 0
    at = [origin[0] + TILE * (i + (0.5 if i == int(i) else 0)), origin[1] + TILE * (j + (0.5 if j == int(j) else 0)), origin[2] + LEVEL * level]
    return dict(name=slug('%g-%g%s' % (i, j, '-%g' % level if len(values) == 3 else '')), words='tile (%g, %g)%s' % (
        i, j, ', level %g' % level if len(values) == 3 else ''), at=at, level=level)


# ---- the shot list and the contact sheet ----------------------------------------------------------------------------

def merged(existing, new):
    """A shot list with the new shots in place of those of the same file, the rest kept in their order."""
    names = {s['out'] for s in new}
    return [s for s in existing if s.get('out') not in names] + list(new)


def contact_sheet(items, out, title, width=1800, columns=None):
    """One picture of several, each with its caption under it: items [(picture path, caption)]. Gives the path."""
    from PIL import Image, ImageDraw, ImageFont
    columns = columns or (2 if len(items) <= 4 else 3)
    cell = width // columns
    font, head = ImageFont.load_default(size=15), ImageFont.load_default(size=18)
    thumbs = []
    for path, caption in items:
        with Image.open(path) as im:
            im = im.convert('RGB')
            h = round(im.height * cell / im.width)
            thumbs.append((im.resize((cell, h), Image.LANCZOS), caption))
    caption_h, title_h = 44, 34
    rows = [thumbs[k:k + columns] for k in range(0, len(thumbs), columns)]
    heights = [max(t[0].height for t in row) + caption_h for row in rows]
    sheet = Image.new('RGB', (width, title_h + sum(heights)), (24, 28, 32))
    draw = ImageDraw.Draw(sheet)
    draw.text((10, 8), title, fill=(255, 255, 255), font=head)
    y = title_h
    for row, h in zip(rows, heights):
        for k, (im, caption) in enumerate(row):
            x = k * cell
            sheet.paste(im, (x, y))
            for n, line in enumerate(wrap(caption, cell // 8)[:2]):
                draw.text((x + 8, y + im.height + 4 + 18 * n), line, fill=(230, 230, 230), font=font)
        y += h
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def caption(shot):
    """A picture's caption on a sheet: its title and its look."""
    return '%s [%s look]' % (shot.get('title') or shot.get('what') or shot.get('out'), shot.get('lookUsed') or shot.get('lighting') or 'neutral')


def wrap(text, width):
    lines, line = [], ''
    for word in str(text).split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = (line + ' ' + word).strip()
    return lines + ([line] if line else [])


def plain(path, caption=False):
    """Whether a picture is all of one colour (a black or empty frame): its brightness hardly varies."""
    from PIL import Image, ImageStat
    with Image.open(path) as im:
        body = im.crop((0, 50, im.width, im.height)) if caption and im.height > 50 else im
        return ImageStat.Stat(body.convert('L')).stddev[0] < 2.0


# ---- taking pictures in the page -----------------------------------------------------------------------------------

EYE_CAPTURE = """
const image = new Image();
image.src = await viewer.grabView();
await image.decode();
const canvas = document.createElement('canvas');
canvas.width = image.width;
canvas.height = image.height;
const ctx = canvas.getContext('2d');
ctx.drawImage(image, 0, 0);
ctx.font = '600 16px Segoe UI, sans-serif';
ctx.fillStyle = 'rgba(12, 20, 26, 0.87)';
ctx.fillRect(12, 12, Math.min(canvas.width - 24, ctx.measureText(arg).width + 28), 36);
ctx.fillStyle = '#ffe14a';
ctx.fillText(arg, 26, 36, canvas.width - 52);
return canvas.toDataURL('image/png');
"""


def take(page, shot, path):
    """One picture: the view set as the shot says, waited for, and kept as `path`. `grab` shots are the view as the
    Map picture takes it (no markers, handles or grid); the others are the canvas with the landing zones, spawn
    markers and the shot's own overlay (a tile grid, marks). Gives what the page did: {floor, look, calls, ...}."""
    page.run('(%s)()' % CLEAR_OVERLAYS)
    got = page.run(VIEW, [shot.get('floor', 'all'), shot.get('scenery', 'full'), bool(shot.get('markers')),
                          bool(shot.get('effects')), bool(shot.get('lights'))])
    page.run('(%s)(arg)' % mark_shots.MISSION_OBJECTS, bool(shot.get('missionObjects')))
    page.run('(%s)(arg)' % mark_shots.LOOK, shot.get('lighting', 'neutral'))
    got['look'] = page.run(LOOK_NOW)
    page.run('(%s)(arg)' % CAMERA, [shot['target'], shot['camera'], shot.get('fov'), shot.get('near'), shot.get('far')])
    drawn = page.run(DRAWN, [got['look'] == 'game'])
    if drawn.get('late'):
        raise Stop(FAILED, '%s: %s' % (shot['out'], drawn['late']))
    path.parent.mkdir(parents=True, exist_ok=True)
    if shot.get('grab'):
        if shot.get('caption'):
            url = page.run(EYE_CAPTURE, shot['caption'])
        else:
            url = page.run('return viewer.grabView();')
        if not url or ',' not in url:
            raise Stop(FAILED, '%s: the page gave no picture of its view' % shot['out'])
        path.write_bytes(base64.b64decode(url.split(',', 1)[1]))
    else:
        if shot.get('grid') and shot.get('gridOrigin'):
            page.run('(%s)(arg)' % GRID, grid_overlay(page, shot, got['canvas']))
        if shot.get('marks') is not None or shot.get('box'):
            marks = shot.get('marks') or []
            points = page.run('return await (%s)(arg);' % mark_shots.PROJECT, [[m['at'] for m in marks]])
            box = page.run('return await (%s)(arg);' % mark_shots.PROJECT, [shot['box']]) if shot.get('box') else None
            drawn_marks = [dict(n=m['n'], x=p[0], y=p[1], r=m.get('r', 42), color=m.get('color', '#5ad17a'), side=m.get('side'))
                           for m, p in zip(marks, points)]
            legend = [dict(n=m['n'], text=m['text'], color=m.get('color', '#5ad17a')) for m in marks if m.get('text')]
            page.run('(%s)(arg)' % mark_shots.OVERLAY, [drawn_marks, legend, shot.get('title', ''), box])
        page.run(DRAWN, [False])
        c = got['canvas']
        page.page.screenshot(path=str(path), clip=dict(x=c['x'], y=c['y'], width=c['width'], height=c['height']))
        page.run('(%s)()' % CLEAR_OVERLAYS)
    return dict(floor=got['floor'], scenery=got['scenery'], look=got['look'], calls=drawn.get('calls'),
                triangles=drawn.get('triangles'), pixelRatio=drawn.get('pixelRatio'))


GRID_STEP = 5


def grid_lines(origin, dims, area, z):
    """The tile grid over an overhead's area [x0, y0, x1, y1], in game units: (lines [(a, b, every fifth)], labels
    [(point, text)]): a line on each tile side in the area, the number of every fifth tile along its top and left."""
    ox, oy = origin[:2]
    i0, i1 = max(0, math.floor((area[0] - ox) / TILE + 1e-6)), min(dims[0], math.ceil((area[2] - ox) / TILE - 1e-6))
    j0, j1 = max(0, math.floor((area[1] - oy) / TILE + 1e-6)), min(dims[1], math.ceil((area[3] - oy) / TILE - 1e-6))
    xa, xb, ya, yb = ox + TILE * i0, ox + TILE * i1, oy + TILE * j0, oy + TILE * j1
    lines = [([ox + TILE * i, ya, z], [ox + TILE * i, yb, z], i % GRID_STEP == 0) for i in range(i0, i1 + 1)] \
        + [([xa, oy + TILE * j, z], [xb, oy + TILE * j, z], j % GRID_STEP == 0) for j in range(j0, j1 + 1)]
    labels = [([ox + TILE * i, ya - TILE * 0.6, z], str(i)) for i in range(i0, i1) if i % GRID_STEP == 0] \
        + [([xa - TILE * 0.6, oy + TILE * j, z], str(j)) for j in range(j0, j1) if j % GRID_STEP == 0]
    return lines, labels


def spawn_moves(scene, document):
    """What the project does to the base map's spawn points, as the overhead's markers follow it: {short actor name:
    where it stands now, or None when the project deletes it} for each one the project moves or deletes."""
    import map_doc
    return {r['actor']: r['now'] for r in map_doc.base_spawns(scene, document, scene.origin) if r['state'] != 'kept'}


def moved_spawns(spawns, moves):
    """The page's spawn markers with the project's own moves and deletions of the base map's points over them: a
    record the page carries without taking it (a move written with no turn) still says where the Build puts the
    point."""
    if not moves:
        return list(spawns)
    out = []
    for s in spawns:
        name = str(s.get('actor') or '').split('.')[-1]
        if s.get('layer') in (None, 'base') and name in moves:
            if moves[name] is None:
                continue
            if s.get('kind') != 'noSpawn':
                s = dict(s, at=list(moves[name]))
        out.append(s)
    return out


def spawn_spots(spawns, area, margin=TILE):
    """The spawn markers in an overhead's area [x0, y0, x1, y1]: (spots [(point, letter, colour)], areas [corners]),
    in game units; a no-spawn volume's four corners at its bottom."""
    spots, areas = [], []
    for s in spawns:
        at, box = s.get('at'), s.get('box')
        if s.get('kind') == 'noSpawn' and box and len(box) == 6:
            if box[3] < area[0] - margin or box[0] > area[2] + margin or box[4] < area[1] - margin or box[1] > area[3] + margin:
                continue
            areas.append([[box[0], box[1], box[2]], [box[3], box[1], box[2]], [box[3], box[4], box[2]], [box[0], box[4], box[2]]])
        elif at and area[0] - margin <= at[0] <= area[2] + margin and area[1] - margin <= at[1] <= area[3] + margin:
            letter, colour = SPAWN_SPOTS.get(s.get('kind'), ((s.get('kind') or '?')[:1].upper(), '#dddddd'))
            spots.append((list(at), letter, colour))
    return spots, areas


def grid_overlay(page, shot, canvas=None):
    """The tile grid's lines and numbers and the spawn markers for an overhead, projected through the camera: [lines,
    labels, spots, areas] in page pixels, as GRID draws them."""
    area = shot.get('area') or grid_box(shot['gridOrigin'], shot['gridDims'])
    lines, labels = grid_lines(shot['gridOrigin'], shot['gridDims'], area, shot['target'][2])
    spots, areas = spawn_spots(moved_spawns(page.run(SPAWNS) or [], shot.get('spawnMoves')), area) if shot.get('markers') else ([], [])
    points = [p for a, b, _ in lines for p in (a, b)] + [p for p, _ in labels] + [p for p, _, _ in spots] + [c for a in areas for c in a]
    projected = page.run('return await (%s)(arg);' % mark_shots.PROJECT, [points])
    n = 2 * len(lines)
    drawn = [[projected[2 * k], projected[2 * k + 1], strong] for k, (_, _, strong) in enumerate(lines)]
    texts = []
    for k, (_, text) in enumerate(labels):
        x, y = projected[n + k][:2]
        if canvas:
            # Coordinates are page pixels, but the saved image clips to the canvas.
            x = max(canvas['x'] + 15, min(x, canvas['x'] + canvas['width'] - 15))
            y = max(canvas['y'] + 11, min(y, canvas['y'] + canvas['height'] - 11))
        texts.append([[x, y], text])
    n += len(labels)
    dots = [[projected[n + k], letter, colour] for k, (_, letter, colour) in enumerate(spots)]
    n += len(spots)
    boxes = [projected[n + 4 * k:n + 4 * k + 4] for k in range(len(areas))]
    return [drawn, texts, dots, boxes]


class Pictures:
    """One command's pictures: the page open on what they are of, the folder they go to and the shot list kept
    there."""

    def __init__(self, page, folder, listing, source, look=None):
        self.page, self.folder, self.listing, self.source, self.look = page, Path(folder), Path(listing), source, look
        self.taken = []
        self.aspect = None

    def ready(self):
        """The page made ready for pictures; gives the canvas's aspect, which the cameras are fitted to."""
        got = self.page.run(VIEW, ['all', 'full', False, False, False])
        c = got['canvas']
        if not c['width'] or not c['height']:
            raise Stop(FAILED, 'the editor\'s view has no size in the headless page')
        self.aspect = c['width'] / c['height']
        return self.aspect

    def take(self, shots, kind, default_look='neutral'):
        """Take each shot (its look: the command's --look, else the set's), recording it in the list."""
        for shot in shots:
            shot.setdefault('lighting', self.look or default_look)
            shot['set'] = kind
            path = self.folder / shot['out']
            progress('  %s' % shot['out'])
            done = take(self.page, shot, path)
            shot.update(lookUsed=done['look'], floorUsed=done['floor'], drawCalls=done['calls'], pixelRatio=done['pixelRatio'], made=now(),
                        file=str(path.relative_to(self.listing.parent)).replace('\\', '/'))
            if done['look'] != ('neutral' if shot['lighting'] == 'neutral' else 'game'):
                shot['note'] = 'the %s look was asked for; the page has only the %s look here' % (shot['lighting'], done['look'])
            if str(done['floor'] or 'all') != str(shot.get('floor', 'all')) and shot.get('floor', 'all') != 'all':
                shot['note'] = 'the floors control has no %s here: the picture shows %s' % (shot['floor'], done['floor'])
            self.taken.append((shot, path))
        return shots

    def save(self):
        """The shot list written with the new shots in it."""
        existing = map_runs.read_json(self.listing) if self.listing.is_file() else {}
        listing = dict(self.source, preview=PREVIEW, shots=merged(existing.get('shots') or [], [s for s, _ in self.taken]))
        map_runs.write_json(self.listing, listing)
        return listing


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def report(result, pictures, kept_list=True):
    """The pictures into the result: each one kept, a warning for a picture of one colour, the notes."""
    for shot, path in pictures.taken:
        result.keep(path, '%s (%s look%s)' % (shot['what'], shot['lookUsed'], ', floor %s' % shot['floorUsed']
                                             if shot.get('floor', 'all') != 'all' else ''))
        if plain(path, bool(shot.get('caption'))):
            result.warn('blank-picture', '%s is all of one colour: the view drew nothing there' % path.name, shot['out'])
        if shot.get('note'):
            result.note('picture', shot['note'], shot['out'])
        if shot.get('raised'):
            result.note('eye-raised', shot['raised'], shot['out'])
    if kept_list:
        result.keep(pictures.listing, 'the shot list (mark_shots form)')


# ---- what a project's pictures are of --------------------------------------------------------------------------------

class Subject:
    """What a command takes pictures of: a project of the workspace, with its grid, its run and its folder."""

    def __init__(self, ws, key, client):
        import map_doc
        self.client = client
        self.folder = map_runs.map_of(ws, key)
        self.record = self.folder.record()
        self.document, data = map_runs.saved_file(ws, client, self.record['id'])
        self.run = map_runs.run_for(self.folder, self.document, data)
        self.scene = game_scene.scene_of(ws, self.document)
        doc = map_doc.Doc(self.document, self.scene, None)
        self.origin, self.dims = list(doc.origin), list(doc.dimensions)
        self.ground = ground_of(self.scene)
        self.map = self.record['map']

    def source(self):
        return dict(map=self.map, project=self.record['id'], revision=self.document.get('revision'), run=self.run.name,
                    grid=dict(origin=self.origin, dimensions=self.dims))

    def pictures(self, page, look):
        return Pictures(page, self.run.folder / 'shots', self.run.folder / 'shots.json', self.source(), look)


def ground_of(scene):
    """The height most of the map's ground floor tiles stand at; the grid's bottom where the export has none."""
    counts = {}
    for f in (scene.s.get('tactical') or {}).get('floorTiles') or []:
        if f['tile'][2] == 0:
            z = round(f['location'][2])
            counts[z] = counts.get(z, 0) + 1
    return max(counts, key=counts.get) if counts else scene.origin[2]


def with_grid(shots, origin, dims, moves=None):
    """The shots with the grid's corner and size, and (`moves`: spawn_moves) the project's moves of the base map's
    spawn points for those that draw the markers."""
    for s in shots:
        if s.get('grid'):
            s.update(gridOrigin=list(origin), gridDims=list(dims[:2]))
        if s.get('markers') and moves:
            s['spawnMoves'] = dict(moves)
    return shots


def buildings_of(page):
    """The buildings the page holds now (the map's left, the project's own), their floors' boxes as
    [x0, y0, z0, x1, y1, z1]."""
    out = []
    for b in page.run(BUILDINGS) or []:
        floors = [[list(box) for box in floor if isinstance(box, (list, tuple)) and len(box) == 6] for floor in b.get('floors') or []]
        if any(floors): out.append(dict(name=b.get('name'), floors=floors))
    return out


def zones_of(subject):
    """The project's landing zones as eye places: {name, words, at: [x, y, ground]}; the map's own landings where the
    project names none (the middle of its soldiers' places)."""
    out = []
    for n, z in enumerate(subject.document.get('landingZones') or []):
        loc = z.get('location')
        if isinstance(loc, list) and len(loc) == 3:
            out.append(dict(name='landing%d' % (n + 1), words='landing zone %d' % (n + 1), at=[loc[0], loc[1], loc[2] - LEVEL]))
    if out or subject.document.get('landingZones') is not None:
        return out
    for n, landing in enumerate(subject.scene.s.get('landings') or []):
        soldiers = [a['location'] for a in landing.get('actors') or [] if str(a.get('role') or '').startswith('soldier')]
        if soldiers:
            out.append(dict(name='landing%d' % (n + 1), words='landing %d' % (n + 1),
                            at=[sum(p[0] for p in soldiers) / len(soldiers), sum(p[1] for p in soldiers) / len(soldiers),
                                min(p[2] for p in soldiers) - 48]))
    return out


def eye_places(page, subject, froms, tos, buildings):
    """The named places of `shots eye`, each on the ground the page finds under it."""
    def grounded(p):
        z = page.run(GROUND, [p['at'][0], p['at'][1], p['at'][2] + 2 * LEVEL])
        return dict(p, at=[p['at'][0], p['at'][1], z if isinstance(z, (int, float)) else p['at'][2]])

    def places(words, role):
        out = []
        for word in words:
            if word == 'landing':
                out += zones_of(subject)
            elif word == 'spawns':
                pods = [s for s in moved_spawns(page.run('return viewer.spawns();') or [], spawn_moves(subject.scene, subject.document))
                        if s.get('kind') == 'pod' and not s.get('deleted')]
                out += [dict(name='pod%d' % (n + 1), words='alien pod %d' % (n + 1), at=list(s['at'])) for n, s in enumerate(pods)]
            elif word == 'middle':
                x0, y0, x1, y1 = grid_box(subject.origin, subject.dims)
                out.append(dict(name='middle', words='the grid\'s middle', at=[(x0 + x1) / 2, (y0 + y1) / 2, subject.ground]))
            elif word == 'buildings':
                for n, b in enumerate(buildings):
                    box = union_box([x for f in b['floors'] for x in f])
                    out.append(dict(name=slug(b['name'] or 'building%d' % (n + 1)), words=b['name'] or 'building %d' % (n + 1),
                                    at=[(box[0] + box[3]) / 2, (box[1] + box[4]) / 2, box[2]], high=min(box[5] - box[2], 2 * LEVEL)))
            else:
                out.append(parse_place(word, subject.origin))
        return [p if p.get('high') else grounded(p) for p in out]
    return places(froms, 'from'), places(tos, 'to')


def clear_eye(page, shot):
    """A camera at a soldier's eyes inside a piece (a crate, a ship) is put over the piece's top, and the shot says
    so."""
    eye = [shot['target'][k] + shot['camera'][k] for k in range(3)]
    inside = page.run(INSIDE, [eye])
    if inside.get('top') is not None:
        lift = inside['top'] + 20 - eye[2]
        shot['camera'][2] += lift
        shot['raised'] = 'the eye stood inside %s: raised %d units over it' % (', '.join(inside['names']), round(lift))
    return shot


# ---- commands ------------------------------------------------------------------------------------------------------

BUILD_SECONDS = 1800        # how long a picture waits for a build of its project that is running
BUILD_EVERY = 3


def open_project(page, subject):
    """The project open in the page. A build of it that is running is waited for first: the page shows the build's
    window over the view for as long as it runs, and a picture would be of that window."""
    path = '/projects/%s/build.json' % subject.record['id']
    said = []

    def waiting(answer):
        if not said:
            progress('waiting for the build of %s that is running: its window would cover the pictures' % subject.record.get('name'))
            said.append(1)
    try:
        subject.client.follow(path, lambda a: (a.get('job') or a).get('state') != 'running' or None, BUILD_SECONDS, every=BUILD_EVERY,
                              progress=waiting)
    except TimeoutError:
        raise Stop(CONFLICT, 'a build of %s is still running after %d seconds: no picture was taken'
                   % (subject.record.get('name'), BUILD_SECONDS), next='take the pictures when the build has ended')
    page.open(subject.map, project=subject.record['id'])


def plan_set(kind, page, subject, pictures, args):
    """The shots of one set for a project."""
    aspect = pictures.aspect
    if kind == 'top':
        return with_grid(top_shots(subject.origin, subject.dims, subject.ground, aspect,
                                   base=(list(subject.scene.origin), list(subject.scene.dimensions))),
                         subject.origin, subject.dims, spawn_moves(subject.scene, subject.document)), 'neutral'
    if kind == 'sides':
        return side_shots(subject.origin, subject.dims, subject.ground, aspect), 'game'
    if kind == 'floors':
        return with_grid(floor_shots(buildings_of(page), page.run(FLOORS) or [], aspect), subject.origin, subject.dims,
                         spawn_moves(subject.scene, subject.document)), 'neutral'
    if kind == 'eye':
        buildings = buildings_of(page)
        froms, tos = eye_places(page, subject, getattr(args, 'from_', None) or ['landing'],
                                getattr(args, 'to', None) or ['middle', 'buildings'], buildings)
        return [clear_eye(page, s) for s in eye_shots(froms, tos)], 'game'
    if kind == 'fronts':
        return front_shots(buildings_of(page), aspect), 'neutral'
    raise Stop(USAGE, 'no set of pictures called %r (%s)' % (kind, ', '.join(SETS)))


WHY_NONE = {'floors': 'the project has no building with floors: no storey to cut away',
            'fronts': 'the project has no building',
            'eye': 'no place to look from (the project has no landing zone, and none was named with --from)'}


def project_shots(args, kinds, sheet=False):
    """`shots top|sides|floors|eye|fronts|sheet <key>`: the sets' pictures of the saved project, in one page."""
    import workspace_server
    from page_runner import PageSession
    ws = workspace.current(args)
    name = 'shots ' + (' '.join(kinds) if not sheet else 'sheet')
    with workspace_server.session(ws, timeout=600) as client:
        subject = Subject(ws, args.key, client)
        result = Result(name, args.key)
        result.revision, result.run = subject.document.get('revision'), subject.run.name
        listing = map_runs.read_json(subject.run.folder / 'shots.json') if (subject.run.folder / 'shots.json').is_file() else {}
        reuse = {}
        if sheet:
            for s in listing.get('shots') or []:
                if s.get('set') in kinds and (subject.run.folder / s.get('file', '')).is_file() and (not args.look or s.get('lighting') == args.look):
                    reuse.setdefault(s['set'], []).append(s)
        wanted = [k for k in kinds if k not in reuse]
        pictures = subject.pictures(None, args.look)
        if wanted:
            progress('opening %s in the page' % subject.record.get('name'))
            with PageSession(client, WIDTH, HEIGHT) as page:
                pictures.page = page
                open_project(page, subject)
                pictures.ready()
                for kind in wanted:
                    shots, look = plan_set(kind, page, subject, pictures, args)
                    if not shots:
                        result.skip('no-%s' % kind, WHY_NONE.get(kind, 'nothing to take'))
                        continue
                    pictures.take(shots, kind, look)
            pictures.save()
            report(result, pictures)
        else:
            result.keep(subject.run.folder / 'shots.json', 'the shot list (mark_shots form)')
    if sheet:
        items = []
        listing = map_runs.read_json(subject.run.folder / 'shots.json') if (subject.run.folder / 'shots.json').is_file() else {}
        for kind in kinds:
            for s in listing.get('shots') or []:
                if s.get('set') == kind and (subject.run.folder / s.get('file', '')).is_file():
                    items.append((subject.run.folder / s['file'], caption(s)))
        if not items:
            raise Stop(FAILED, 'no picture to put on a sheet', next='mapmaker shots top %s' % args.key)
        out = contact_sheet(items, subject.run.folder / ('sheet-%s.png' % '-'.join(kinds)),
                            '%s, revision %s: the editor\'s preview, not the game' % (subject.record.get('name'), subject.document.get('revision')))
        result.keep(out, 'the contact sheet (%d pictures)' % len(items))
        result.summary = 'A sheet of %d picture(s) of %s (%s).' % (len(items), subject.record.get('name'), ', '.join(kinds))
    else:
        result.summary = '%d picture(s) of %s, revision %s, in %s. %s' % (
            len(pictures.taken), subject.record.get('name'), subject.document.get('revision'), pictures.folder, PREVIEW)
    result.data.update(run=subject.run.name, folder=str(pictures.folder), shots=[s for s, _ in pictures.taken])
    return result


def run_set(args):
    return project_shots(args, [args.command_name.split()[-1]])


def run_sheet(args):
    kinds = args.sets or list(SHEET_SETS)
    unknown = [k for k in kinds if k not in SETS]
    if unknown:
        raise Stop(USAGE, 'no set of pictures called %s (%s)' % (', '.join(unknown), ', '.join(SETS)))
    return project_shots(args, kinds, sheet=True)


def run_marked(args):
    """`shots marked <key> [shots file]`: the file's shots (mark_shots' form) of the saved project, with their marks;
    the map folder's marks.json when no file is named."""
    import workspace_server
    from page_runner import PageSession
    ws = workspace.current(args)
    path = Path(args.shots) if args.shots else map_runs.map_of(ws, args.key).folder / MARKS
    try:
        plan = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise Stop(USAGE, 'the shots file %s can\'t be read: %s' % (path, error),
                   next=None if args.shots else 'write maps/%s/%s (the form of tools/viewer/mark_shots.py), or name a shots file'
                   % (args.key, MARKS))
    shots = plan.get('shots') if isinstance(plan, dict) else None
    if not shots or not all(isinstance(s, dict) and s.get('target') and s.get('camera') and s.get('out') for s in shots):
        raise Stop(USAGE, 'a shots file is {"shots": [{"out", "title", "target", "camera", "marks": [...]}, ...]} '
                   '(tools/viewer/mark_shots.py says each field)')
    with workspace_server.session(ws, timeout=600) as client:
        subject = Subject(ws, args.key, client)
        result = Result('shots marked', args.key)
        result.revision, result.run = subject.document.get('revision'), subject.run.name
        if plan.get('map') and str(plan['map']).lower() != subject.map.lower():
            result.warn('other-map', 'the shots file names %s; the pictures are of %s, the map of %s' % (plan['map'], subject.map, args.key))
        pictures = subject.pictures(None, args.look)
        with PageSession(client, WIDTH, HEIGHT) as page:
            pictures.page = page
            open_project(page, subject)
            pictures.ready()
            taken = []
            for s in shots:
                shot = {k: v for k, v in s.items() if k not in ('grab', 'grid', 'markers')}
                shot['out'] = Path(s['out']).name if Path(s['out']).suffix else Path(s['out']).name + '.png'
                shot.setdefault('what', s.get('title') or shot['out'])
                shot.setdefault('marks', [])
                taken.append(shot)
            pictures.take(taken, 'marked', 'neutral')
        pictures.save()
        report(result, pictures)
    result.summary = '%d marked picture(s) of %s, revision %s, in %s. %s' % (len(pictures.taken), subject.record.get('name'),
                                                                              subject.document.get('revision'), pictures.folder, PREVIEW)
    result.data.update(run=subject.run.name, folder=str(pictures.folder), shots=[s for s, _ in pictures.taken])
    return result


def study_folder(ws, what):
    """A new folder for pictures of something that is no project of the workspace: study/<what>/<moment>/."""
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    root = ws.root / 'study' / slug(what)
    for n in range(1, 100):
        folder = root / (stamp if n == 1 else '%s-%d' % (stamp, n))
        try:
            folder.mkdir(parents=True)
            return folder
        except FileExistsError:
            continue
    raise Stop(FAILED, 'too many picture runs at once in %s' % root)


def open_prefab(page, prefab_id, timeout=300):
    """The prefab builder opened on a prefab, its pieces made."""
    return page.open(None, prefab=prefab_id, timeout=timeout)


def run_prefab(args):
    """`shots prefab <prefab>`: a prefab of the workspace's library in the prefab builder, from four sides and above."""
    import workspace_server
    from page_runner import PageSession
    ws = workspace.current(args)
    with workspace_server.session(ws, timeout=600) as client:
        listed = client.get('/prefabs.json').get('prefabs') or []
        found = [p for p in listed if p.get('id') == args.prefab or p.get('name') == args.prefab]
        if len(found) != 1:
            raise Stop(UNAVAILABLE if not found else USAGE, '%d prefabs of the workspace are called %s' % (len(found), args.prefab),
                       next='mapmaker prefab list')
        prefab = found[0]
        folder = study_folder(ws, 'prefab-' + (prefab.get('name') or prefab['id']))
        result = Result('shots prefab', prefab.get('name'))
        pictures = Pictures(None, folder / 'shots', folder / 'shots.json',
                            dict(prefab=prefab['id'], name=prefab.get('name'), revision=prefab.get('revision')), args.look)
        with PageSession(client, WIDTH, HEIGHT) as page:
            pictures.page = page
            open_prefab(page, prefab['id'])
            pictures.ready()
            box = page.run(PREFAB_BOX)
            bounds = (box or {}).get('bounds')
            if not bounds or len(bounds) != 6 or not (box or {}).get('pieces'):
                raise Stop(FAILED, 'the prefab builder shows no piece of %s' % prefab.get('name'))
            pictures.take(prefab_shots(bounds, pictures.aspect), 'prefab', 'neutral')
        pictures.save()
        report(result, pictures)
    sheet = contact_sheet([(p, caption(s)) for s, p in pictures.taken], folder / 'sheet.png',
                          'Prefab %s: the editor\'s preview, not the game' % prefab.get('name'))
    result.keep(sheet, 'the contact sheet')
    result.summary = '%d picture(s) of the prefab %s (%d pieces, %s tiles) in %s.' % (
        len(pictures.taken), prefab.get('name'), box['pieces'], ' by '.join(str(v) for v in box.get('tiles') or ['?']), folder)
    result.data.update(folder=str(folder), shots=[s for s, _ in pictures.taken])
    return result


def run_map(args):
    """`shots map <map>`: a game map as it is, for study: the places asked for (--at), else its grid from above and
    its four edges; and a contact sheet of them."""
    import workspace_server
    from page_runner import PageSession
    ws = workspace.current(args)
    with workspace_server.session(ws, timeout=600) as client:
        entry = game_scene.listed(client, args.map)
        if not entry.get('ready') or entry.get('outdated'):
            raise Stop(UNAVAILABLE, 'the map %s is not prepared in this workspace' % entry['id'], code='not-prepared',
                       next='mapmaker prepare %s' % entry['id'])
        scene = game_scene.open_scene(ws, entry['id'])
        origin, dims, ground = list(scene.origin), list(scene.dimensions), ground_of(scene)
        folder = study_folder(ws, entry['id'])
        result = Result('shots map', entry['id'])
        pictures = Pictures(None, folder / 'shots', folder / 'shots.json', dict(map=entry['id'], grid=dict(origin=origin, dimensions=dims)), args.look)
        with PageSession(client, WIDTH, HEIGHT) as page:
            pictures.page = page
            page.open(entry['id'])
            aspect = pictures.ready()
            if args.at:
                places = [dict(parse_place(p, origin), floor=args.floor or 'all') for p in args.at]
                for p in places:
                    z = page.run(GROUND, [p['at'][0], p['at'][1], p['at'][2] + 2 * LEVEL])
                    if isinstance(z, (int, float)): p['at'][2] = z
                pictures.take(place_shots(places, args.distance), 'places', 'neutral')
            else:
                pictures.take(with_grid(top_shots(origin, dims, ground, aspect), origin, dims), 'top', 'neutral')
                pictures.take(side_shots(origin, dims, ground, aspect), 'sides', 'game')
        pictures.save()
        report(result, pictures)
    sheet = contact_sheet([(p, caption(s)) for s, p in pictures.taken], folder / 'sheet.png',
                          '%s as the game ships it: the editor\'s preview' % entry['id'])
    result.keep(sheet, 'the contact sheet')
    result.summary = '%d picture(s) of %s in %s. %s' % (len(pictures.taken), entry['id'], folder, PREVIEW)
    result.data.update(folder=str(folder), shots=[s for s, _ in pictures.taken])
    return result


def add_commands(commands):
    commands.group('shots', 'Pictures of a project, a game map, a prefab or a model, in the editor\'s preview')
    common = dict(top='The whole grid from straight above, with a tile grid; a large map in sections too',
                  sides='Each edge of the grid and what lies past it, at a battle camera\'s angle',
                  floors='Each storey with the floors above it cut away, from above and at an angle',
                  eye='Eye height views from the landing zones toward the middle and the buildings',
                  fronts='Each building\'s four fronts, square on')
    more = dict(top=' The landing zones and spawn markers are drawn; +x is to the right and +y down the picture, as '
                    'mapmaker scene plan draws a map.',
                sides=' The camera stands over the grid looking out, the whole edge in the picture.',
                floors=' The page\'s floors control cuts each storey; a project with no building has none.',
                eye=' From each place --from names toward each --to names, at a soldier\'s eyes; an eye inside a piece '
                    'is raised over it. Each caption names the view and the approximate forward and right directions.',
                fronts=' From outside each building at its middle height, the whole front in the picture.')
    for kind in SETS:
        p = commands.leaf(kind, run_set, common[kind], group='shots', description=common[kind] + '.' + more[kind] +
                          ' The pictures go into the run of the saved project (runs/<run>/shots/), listed in its shots.json. Each shot reports pixelRatio, the drawing scale of the isolated browser (1). Paths appear on stdout and in JSON evidence.')
        p.add_argument('key', help='the map\'s key')
        p.add_argument('--look', choices=('neutral', 'game'), help='the look of every picture (default: neutral for '
                       'plans, game for views)')
        if kind == 'eye':
            p.add_argument('--from', dest='from_', nargs='+', metavar='place', help='where to look from: landing (each landing '
                           'zone, the default), spawns (each alien pod), or tiles i,j or i,j,level')
            p.add_argument('--to', nargs='+', metavar='place', help='what to look toward: middle, buildings (the default: '
                           'both), or tiles i,j or i,j,level')
    p = commands.leaf('sheet', run_sheet, 'One contact sheet of a project\'s pictures, with captions', group='shots',
                      description='Put the pictures of some sets of the saved project on one sheet, each with its caption. A '
                      'set the run has pictures of already (of this very saved project) is not taken again; the others '
                      'are taken first, in one page.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('sets', nargs='*', metavar='set', help='which sets: %s (default: %s)' % (', '.join(SETS), ' '.join(SHEET_SETS)))
    p.add_argument('--look', choices=('neutral', 'game'), help='the look of the pictures taken (and of those reused)')
    p = commands.leaf('marked', run_marked, 'Pictures with numbered circles and a legend on the places to look at',
                      group='shots', description='Take the shots a shots file lists (the form of tools/viewer/mark_shots.py: '
                      'each its out, title, target, camera and marks, in game units) of the saved project, each mark a '
                      'numbered circle and its text in a legend. A shots.json of an earlier run, given marks, is such a file; '
                      'with none named, the map folder\'s own maps/<key>/marks.json is taken, so the same marks are taken '
                      'again after each change.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('shots', type=Path, nargs='?', help='the shots file (default: maps/<key>/marks.json)')
    p.add_argument('--look', choices=('neutral', 'game'), help='the look of the shots that name none (default: neutral)')
    p = commands.leaf('prefab', run_prefab, 'A prefab of the workspace from its four sides and from above', group='shots',
                      description='Open a prefab of the workspace\'s library in the prefab builder and take it from each side, '
                      'a little above, and from straight above, with a contact sheet. The pictures go into '
                      'study/prefab-<name>/<moment>/.')
    p.add_argument('prefab', help='the prefab\'s name or id (mapmaker prefab list)')
    p.add_argument('--look', choices=('neutral', 'game'), help='the look (default: neutral)')
    p = commands.leaf('map', run_map, 'Pictures of a game map as it is, with no project, for study', group='shots',
                      description='Open a prepared game map as the game ships it and take the places --at names, each from above '
                      'at an angle, or else its grid from straight above and its four edges; and a contact sheet. So you can '
                      'see how the game itself dresses a thing before copying it. The pictures go into study/<map>/<moment>/.')
    p.add_argument('map', help='a prepared map')
    p.add_argument('--at', nargs='+', metavar='place', help='places to look at: tiles i,j or i,j,level of the map\'s own grid')
    p.add_argument('--floor', help='the floors control for the --at pictures (1, 2, ...; default all)')
    p.add_argument('--distance', type=float, default=900, help='how far the camera stands from an --at place (default 900)')
    p.add_argument('--look', choices=('neutral', 'game'), help='the look (default: neutral for plans and places, game for edges)')
