"""Made-up scenes for the shape checks' tests: rooms of quads, a wall with a hole, a stand-in package for the drawn
rule. Each test file imports this, never another test file."""
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake', 'upk', 'viewer')
import geometry  # noqa: E402

LO = np.array([0.0, 0.0, 0.0])
HI = np.array([480.0, 480.0, 240.0])


def rect(axis, value, a0, a1, b0, b1, facing):
    """Two triangles of a rectangle in the plane `axis` = value, spanning the other two axes (in x, y, z order) from
    a0 to a1 and b0 to b1, its front toward +axis (facing 1) or -axis (facing -1)."""
    others = [k for k in range(3) if k != axis]

    def point(a, b):
        p = [0.0, 0.0, 0.0]
        p[axis], p[others[0]], p[others[1]] = value, a, b
        return p
    q = geometry.quad(point(a0, b0), point(a1, b0), point(a1, b1), point(a0, b1))
    n = np.cross(q[0, 1] - q[0, 0], q[0, 2] - q[0, 0])
    if np.sign(n[axis]) != facing:
        q = q[:, ::-1].copy()
    return q


def wall_with_hole(axis, value, a0, a1, b0, b1, hole, facing):
    """A wall rectangle with a rectangular hole (h_a0, h_a1, h_b0, h_b1) cut out of it, as four rectangles."""
    ha0, ha1, hb0, hb1 = hole
    parts = [rect(axis, value, a0, a1, b0, hb0, facing), rect(axis, value, a0, a1, hb1, b1, facing),
             rect(axis, value, a0, ha0, hb0, hb1, facing), rect(axis, value, ha1, a1, hb0, hb1, facing)]
    return np.concatenate(parts)


def room(lo=LO, hi=HI, hole=None, roof=True, skip=()):
    """A closed box room of six pieces facing in (floor, roof, wall -x, wall +x, wall -y, wall +y); `hole` (a0, a1,
    b0, b1) cut in wall +x (a along y, b along z); `skip` the names left out."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    parts = {
        'floor': rect(2, z0, x0, x1, y0, y1, 1),
        'roof': rect(2, z1, x0, x1, y0, y1, -1),
        'wall -x': rect(0, x0, y0, y1, z0, z1, 1),
        'wall +x': (wall_with_hole(0, x1, y0, y1, z0, z1, hole, -1) if hole else rect(0, x1, y0, y1, z0, z1, -1)),
        'wall -y': rect(1, y0, x0, x1, z0, z1, 1),
        'wall +y': rect(1, y1, x0, x1, z0, z1, -1),
    }
    if not roof:
        parts.pop('roof')
    return {k: v for k, v in parts.items() if k not in skip}


def seeds(lo=LO, hi=HI, head=96.0):
    """Tile middles at head height over the room's floor, a tile (96) apart."""
    xs = np.arange(lo[0] + 48, hi[0], 96.0)
    ys = np.arange(lo[1] + 48, hi[1], 96.0)
    return np.array([[x, y, lo[2] + head] for x in xs for y in ys])


class StandIn:
    """Just enough of a package and a resolver for geometry.drawn_components: actors with components, each a
    class, a mesh and its properties. actors: {name: (class, {property: value}, [(component name, class, mesh,
    {property: value})])}."""

    def __init__(self, actors):
        self.names, self.classes, self.props, self.children, self.level = {}, {}, {}, {}, []
        index = 0
        for name, (cls, props, comps) in actors.items():
            index += 1
            a = index
            self.names[a], self.classes[a], self.props[a] = name, cls, dict(props)
            self.level.append(a)
            self.children[a] = []
            for cname, ccls, mesh, cprops in comps:
                index += 1
                self.names[index], self.classes[index] = '%s.%s' % (name, cname), ccls
                self.props[index] = dict(cprops, StaticMesh=mesh, SkeletalMesh=mesh)
                self.children[a].append(index)

    # the package's side
    def cls(self, i):
        return self.classes.get(i, 'None')

    def name(self, i):
        return self.names[i]

    def effective(self, i, key, default=None):
        return self.props.get(i, {}).get(key, default)

    # the resolver's side
    def value(self, i, key, default=None):
        return self.props.get(i, {}).get(key, default)
