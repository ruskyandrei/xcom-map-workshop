"""Made-up kit pieces for the kit, making and fitting tests: a vault (an open half tube, its texture laid as a ship's
hull sheet is: u along its run, v up its section), a sloped sheet with an open lower edge (a dome's rim standing in),
an open tube, a box, a strip sheet of two bands. Each test file imports this, never another test file."""
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake', 'upk', 'viewer', 'editor')
import kit  # noqa: E402

HULL = 'Kit.Materials.Hull'
TRIM = 'Kit.Materials.Trim'


def _faces_out(pos, tris, outward):
    """The triangles wound so that UE3's front (cross(c - a, b - a)) points the way `outward(middle)` does."""
    tris = np.array(tris, np.int64)
    out = []
    for t in tris:
        n = np.cross(pos[t[2]] - pos[t[0]], pos[t[1]] - pos[t[0]])
        out.append(t if n @ outward(pos[t].mean(axis=0)) >= 0 else t[[0, 2, 1]])
    return np.array(out)


def vault(radius=100.0, length=200.0, arc_steps=24, runs=4, repeat_u=300.0, repeat_v=600.0, v0=0.1, at=(0.0, 0.0, 0.0),
          name='Vault'):
    """A half tube about the y axis from y = 0 to `length`, from (radius, 0) over the top to (-radius, 0) across x and
    z, its faces looking out, open at its feet and ends; UV0 u = y / repeat_u, v = v0 + (its length up the section) /
    repeat_v; a second channel laid flat for the lightmap."""
    pos, uv, uv1 = [], [], []
    for j in range(runs + 1):
        y = length * j / runs
        for k in range(arc_steps + 1):
            a = math.pi * k / arc_steps
            pos.append((at[0] + radius * math.cos(a), at[1] + y, at[2] + radius * math.sin(a)))
            uv.append((y / repeat_u, v0 + radius * a / repeat_v))
            uv1.append((y / length, k / arc_steps))
    w = arc_steps + 1
    tris = []
    for j in range(runs):
        for k in range(arc_steps):
            a, b, c, d = j * w + k, j * w + k + 1, (j + 1) * w + k + 1, (j + 1) * w + k
            tris += [(a, b, c), (a, c, d)]
    pos = np.array(pos)
    tris = _faces_out(pos, tris, lambda m: np.array([m[0] - at[0], 0.0, m[2] - at[2]]))
    return kit.Piece(pos, tris, None, {0: HULL}, uv, name=name, mesh='Kit.Meshes.' + name,
                     source=dict(map='TestMap', read='made'), uv1=np.array(uv1), lightmap=(64, 32),
                     textures={0: dict(name='Kit.Textures.Hull_DIF', width=1024, height=512)})


def sheet(width=400.0, rise=120.0, run=150.0, steps=6, repeat_u=250.0, name='Sheet'):
    """A sheet sloping up from its open lower edge along the x axis (from x = 0 to `width` at y = 0, z = 0) to y =
    `run`, z = `rise`, bending up as it goes (a dome's first stretch from its rim), facing up and out (-y); UV0 u =
    x / repeat_u, v = 0.9 - (its length up from the edge) / 1000; its lower edge's slot 0, its upper band slot 1."""
    pos, uv = [], []
    prof = []
    for k in range(steps + 1):
        f = k / steps
        prof.append((run * f, rise * f ** 0.7))
    lengths = [0.0]
    for a, b in zip(prof, prof[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    cols = 5
    for k, (y, z) in enumerate(prof):
        for i in range(cols + 1):
            x = width * i / cols
            pos.append((x, y, z))
            uv.append((x / repeat_u, 0.9 - lengths[k] / 1000.0))
    w = cols + 1
    tris, slots = [], []
    for k in range(steps):
        for i in range(cols):
            a, b, c, d = k * w + i, k * w + i + 1, (k + 1) * w + i + 1, (k + 1) * w + i
            tris += [(a, b, c), (a, c, d)]
            slots += [0 if k < steps // 2 else 1] * 2
    pos = np.array(pos)
    tris = _faces_out(pos, tris, lambda m: np.array([0.0, -0.6, 0.8]))
    return kit.Piece(pos, tris, slots, {0: HULL, 1: TRIM}, uv, name=name, mesh='Kit.Meshes.' + name,
                     source=dict(map='TestMap', read='made'))


def tube(radius=50.0, height=100.0, sides=32, name='Tube'):
    """An open cylinder about the z axis from 0 to `height`, its faces looking out; UV0 u round it, v up it."""
    pos, uv = [], []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        pos += [(radius * math.cos(a), radius * math.sin(a), 0.0), (radius * math.cos(a), radius * math.sin(a), height)]
        uv += [(k / sides, 0.0), (k / sides, height / 200.0)]
    tris = []
    for k in range(sides):
        b0, t0, b1, t1 = 2 * k, 2 * k + 1, 2 * ((k + 1) % sides), 2 * ((k + 1) % sides) + 1
        tris += [(b0, t0, t1), (b0, t1, b1)]
    pos = np.array(pos)
    tris = _faces_out(pos, tris, lambda m: np.array([m[0], m[1], 0.0]))
    return kit.Piece(pos, tris, None, {0: HULL}, uv, name=name, mesh='Kit.Meshes.' + name)


def strips(name='Strips', length=600.0, bands=((0.10, 0.30, 100.0), (0.55, 0.78, 200.0)), repeat=300.0, pieces=4):
    """A wall of level strips stacked up z, each strip a run of quads `length` long laid on one band of a sheet:
    (v0, v1, height) a band, u = x / repeat along; strips of a band split in `pieces` quads; facing -y."""
    pos, uv, tris = [], [], []
    z = 0.0
    for v0, v1, h in bands:
        for i in range(pieces):
            x0, x1 = length * i / pieces, length * (i + 1) / pieces
            base = len(pos)
            for (x, zz, vv) in ((x0, z, v1), (x1, z, v1), (x1, z + h, v0), (x0, z + h, v0)):
                pos.append((x, 0.0, zz))
                uv.append((x / repeat, vv))
            tris += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
        z += h
    pos = np.array(pos)
    tris = _faces_out(pos, tris, lambda m: np.array([0.0, -1.0, 0.0]))
    return kit.Piece(pos, tris, None, {0: HULL}, uv, name=name, mesh='Kit.Meshes.' + name,
                     source=dict(map='TestMap', read='made'))


def box(size=(100.0, 60.0, 40.0), name='Box'):
    """A closed box from the origin to `size`, its faces looking out."""
    sx, sy, sz = size
    corners = np.array([(sx * (k & 1), sy * (k >> 1 & 1), sz * (k >> 2 & 1)) for k in range(8)], float)
    quads = [(0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6), (0, 1, 3, 2), (4, 6, 7, 5)]
    tris = []
    for a, b, c, d in quads:
        tris += [(a, b, c), (a, c, d)]
    centre = corners.mean(axis=0)
    tris = _faces_out(corners, tris, lambda m: m - centre)
    return kit.Piece(corners, tris, None, {0: HULL}, name=name, mesh='Kit.Meshes.' + name)


def moved(piece, shift=(0.0, 0.0, 0.0), yaw=0.0, name=None):
    """A copy of the piece placed by a turn about z and a shift."""
    import copy
    out = copy.copy(piece)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    m = np.eye(4)
    m[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    m[:3, 3] = shift
    out.matrix = m
    if name:
        out.name = name
    return out
