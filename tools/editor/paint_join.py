"""One stroke across a joined selection. Each owner receives a complete, detachable local history.

Match whole top edges in the game's yaw frame, unfold rises, and check the final sampled colours
and texture phase before committing any part of the edit. The selection must not enclose a gap.
"""
import math

import numpy as np

import made_edits
import ground
import looks
import surface_paint


class _Top:
    def __init__(self, piece):
        self.piece = dict(piece)
        self.g = piece.get('generated')
        if not (isinstance(self.g, dict) and self.g.get('kind') == 'ground' and self.g.get('version') == 5):
            raise ValueError('Select version 5 free-form ground tops.')
        self.bounds = surface_paint.check_target(self.g)
        n = self.g['ground']
        self.look = n['look']
        self.palette = ((piece.get('surfacePaint') or {}).get('surfaces') or [{}])[0].get('palette')
        if self.palette and self.palette['mode'] == 'baked':
            raise ValueError('Paint baked pages on a single ground patch at a time.')
        for key in ('rotation', 'location'):
            pose = piece.get(key)
            if (not isinstance(pose, list) or len(pose) != 3 or
                    not all(type(v) in (int, float) and abs(v) <= surface_paint.MAX_UNIT for v in pose)):
                raise ValueError('Use a three-number ground %s in game units.' % key)
        self.rotation = piece['rotation']
        if (self.rotation[0] or self.rotation[2] or (piece.get('sizeBy') or [1, 1, 1]) != [1, 1, 1]):
            raise ValueError('Across a selection use upright tops at their authored scale.')
        at = piece['location']
        world = dict(surfaces=dict(top=dict(world=True)))
        dx, dy = made_edits.mapping_origin('ground', world, at, self.rotation)['top']
        self.numbers = dict(n, look=looks.resolve('ground', self.look), mappingOrigin=dict(top=[dx, dy]))
        ground.check_free(self.numbers)
        mapping = ((n.get('mapping') or {}).get('surfaces') or {}).get('top') or {}
        self.mapping = {k: v for k, v in mapping.items() if k not in ('offsetU', 'offsetV', 'world')}
        if ((not mapping and n['shape'] == 'ramp') or (mapping and
                (mapping['mode'] != 'size' or mapping.get('modeV', 'size') != 'size'))):
            raise ValueError('Give joined slopes and tops a common size mapping before painting across them.')
        x0, y0, x1, y1 = self.bounds
        high = at[2] + n['z1']
        low = at[2] + n['z0'] if n['shape'] == 'ramp' else high
        self.corners = [(dx+x0, dy+y0, low), (dx+n['x1'], dy+y0, high),
                        (dx+n['x1'], dy+y1, high), (dx+x0, dy+y1, low)]
        self.local = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.edges = {}
        self.shift = None

    def connect(self, other, side):
        # Both ends have the same local displacement on matching, equally oriented edges.
        i, j = side, (side + 3) % 4
        a, b = self.local[i], other.local[j]
        shift = [origin + p - q for origin, p, q in zip(self.shift, a, b)]
        if other.shift is not None:
            if math.dist(other.shift, shift) > 1e-6:
                raise ValueError('These ramps do not unfold into one connected brush frame.')
            return False
        other.shift = shift
        return True

    def translated(self, stroke):
        """Keep subpaths intact. Even a brush whose centre stays on another top can reach this one."""
        if stroke is None:
            return None
        dx, dy = self.shift
        clip = self.bounds
        if 'clip' in stroke:
            x0, y0, x1, y1 = stroke['clip']['bounds']
            clip = [x0 - dx, y0 - dy, x1 - dx, y1 - dy]
        local = dict(stroke, clip=dict(bounds=clip))
        if 'paths' in stroke:
            local['paths'] = [[[x-dx, y-dy] for x, y in path] for path in stroke['paths']]
            if 'variation' in stroke or 'frame' in stroke:
                x, y, sx, sy = stroke.get('frame', [0, 0, 1, 1])
                local['frame'] = [x-dx, y-dy, sx, sy]
        return local

    def samples(self):
        """Use the Build's top stream and half-float texture coordinates, including extra edge splits."""
        paint = self.piece.get('surfacePaint')
        n = self.numbers
        if paint:
            arrays = ground.paint_arrays(dict(n, surfacePaint=paint))
            top = np.r_[0:4, (14 if n['shape'] == 'ramp' else 20):len(arrays['positions'])]
            xy = arrays['positions'][top, :2]
            uv = arrays['uv'][top, 0]
            colour = arrays['colours'][top]
        else:
            poly = ground.faces_of(n).polys[0]
            xy = np.asarray(poly['points'])[:, :2]
            uv = np.asarray(poly['uv0'])
            colour = np.broadcast_to(np.frombuffer(surface_paint.ORIGINAL[self.look['material']], np.uint8), (4, 4))
        edges = []
        for side in range(4):
            axis = 1 - side % 2
            edge = n[('y0', 'x1', 'y1', 'x0')[side]]
            member = np.flatnonzero(np.abs(xy[:, axis] - np.float32(edge)) <= 1e-6)
            along = xy[member, 1-axis]
            order = np.argsort(along)
            edges.append((along[order] - along.min(), uv[member][order].astype(np.float16).astype(float), colour[member][order]))
        return edges


def _layout(tops):
    """Find neighbours without a pairwise search. The same edge must be traversed in opposite directions."""
    first = tops[0]
    edges = {}
    for top in tops:
        if top.look != first.look or top.rotation != first.rotation or top.mapping != first.mapping:
            raise ValueError('Across a selection match the look, orientation and scale on all ground pieces.')
        if top.look['material'] == surface_paint.ROCK and top.palette != first.palette:
            default = surface_paint.palette(surface_paint.ROCK)
            if (top.palette or default) != (first.palette or default):
                raise ValueError('Use identical tiled pictures on every top before painting across the selection.')
        corners = [tuple(round(v, 6) for v in p) for p in top.corners]
        for i, a in enumerate(corners):
            b = corners[(i+1) % 4]
            if (a, b) in edges:
                raise ValueError('Overlapping pieces cannot share a stroke.')
            if (b, a) in edges:
                other, j = edges[b, a]
                if (i+2) % 4 != j:
                    raise ValueError('The selected edges run in incompatible directions.')
                top.edges[i], other.edges[j] = other, top
            edges[a, b] = top, i
    first.shift = [0, 0]
    queue = [first]
    for top in queue:
        queue.extend(n for side, n in top.edges.items() if top.connect(n, side))
    if len(queue) != len(tops):
        raise ValueError('Select touching tops with full shared edges at matching heights.')
    bounds = [(t.bounds[0]+t.shift[0], t.bounds[1]+t.shift[1],
               t.bounds[2]+t.shift[0], t.bounds[3]+t.shift[1]) for t in tops]
    area = sum((c-a)*(d-b) for a, b, c, d in bounds)
    width = max(r[2] for r in bounds) - min(r[0] for r in bounds)
    height = max(r[3] for r in bounds) - min(r[1] for r in bounds)
    if not math.isclose(width * height, area):
        raise ValueError('Select a rectangular area without holes, or split the stroke at each gap.')


def _match(a, b):
    def samples(edge):
        along, uv, colours = edge
        return np.column_stack([np.interp(points, along, col) for col in np.column_stack((uv, colours)).T])

    points = np.union1d(a[0], b[0])
    diff = samples(a) - samples(b)
    if np.max(np.abs(diff[:, :2] - np.round(diff[0, :2]))) > 1e-6:
        raise ValueError('The selected tops have a texture seam. Give them a common world size mapping or align the offsets.')
    if np.max(np.abs(diff[:, 2:])) > 1e-6:
        raise ValueError('The selected tops differ at a painted join. Fill or reset before painting across it.')


def selection(pieces):
    if (not isinstance(pieces, list) or not 2 <= len(pieces) <= surface_paint.MAX_STROKES
            or any(not isinstance(p, dict) or not isinstance(p.get('actor'), str) or not p['actor'] for p in pieces)
            or len({p['actor'] for p in pieces}) < len(pieces)):
        raise ValueError('Choose two or more distinct pieces for a shared stroke.')
    surface_paint.validate_document(dict(added=pieces))
    tops = [_Top(p) for p in pieces]
    _layout(tops)
    return tops


def _check_samples(tops):
    pending = {}
    for top in tops:
        samples = top.samples()
        for side, other in top.edges.items():
            key = (other, (side+2) % 4)
            if key in pending:
                _match(samples[side], pending.pop(key))
            else:
                pending[top, side] = samples[side]


def candidate(g, bounds, old, stroke, *, material=None):
    """Append one complete local stroke. Leave the prior record intact, including on a no-op."""
    area = surface_paint.affected(stroke, bounds) if stroke else bounds
    prior = old['surfaces'][0]['strokes'] if old else []
    if stroke is None:
        return None, bounds
    if (area is None or stroke.get('strength') == 0 or (not old and stroke['op'] in ('erase', 'smooth'))
            or stroke['op'] == 'fill' and prior and prior[-1] == stroke):
        return old, area
    leaves = stroke.get('layer') == 'leaves' or bool(old and len(old['surfaces'][0]['palette']['layers']) == 3)
    if g['kind'] == 'fracSlab':
        import slab_paint
        paint = slab_paint.record([], g)
    else:
        paint = surface_paint.record([], material or g['ground']['look']['material'], leaves)
        if old and old['surfaces'][0]['palette']['mode'] in ('tiled', 'baked'):
            paint['surfaces'][0]['palette'] = old['surfaces'][0]['palette']
    if old:
        paint['surfaces'][0]['detail'] = old['surfaces'][0]['detail']
    paint['surfaces'][0]['strokes'] = [*prior, stroke]
    return paint, area


def apply(tops, stroke):
    """The resolved stroke is in the first top's frame. Validate before multiplying path data."""
    if not isinstance(stroke, dict):
        raise ValueError('A shared stroke needs a paint record.')
    if stroke.get('op') == 'smooth':
        raise ValueError('Smooth works on one logical surface. Smooth each independent top separately.')
    if stroke == {'op': 'reset'}:
        stroke = None
    else:
        first = tops[0]
        single = surface_paint.record([], first.look['material'], leaves=stroke.get('layer') == 'leaves')
        single['surfaces'][0]['strokes'].append({'clip': dict(bounds=first.bounds), **stroke})
        surface_paint.validate(single, first.g)
        if sum(map(len, stroke.get('paths', ()))) * len(tops) > surface_paint.MAX_POINTS:
            raise ValueError('This shared stroke exceeds the path point budget. Use fewer points or select fewer tops.')
    edits = []
    for top in tops:
        local = top.translated(stroke)
        old = top.piece.get('surfacePaint')
        paint, area = candidate(top.g, top.bounds, old, local)
        if paint is None:
            top.piece.pop('surfacePaint', None)
        else:
            top.piece['surfacePaint'] = paint
        edits.append(dict(changed=old != paint, bounds=area if old != paint else None, stroke=local))
    surface_paint.validate_document(dict(added=[t.piece for t in tops]))
    if stroke and any(e['changed'] for e in edits):
        _check_samples(tops)
    return edits
