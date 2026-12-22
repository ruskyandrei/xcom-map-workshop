"""Join the tops of adjacent fresh starter lightmaps before the atlas write.

At a prop, the tactical cutaway can expose buried floor texels. Filling each plane
separately leaves a right angle through a shadow. Share one row at the common edge
and borrow real samples across it for the same four passes as the ordinary fill.
"""
import numpy as np

import lightmap_encode as codec
import lightmap_texels
from starter_lighting import pad_top
from starter_surface import block_at


def capture(matrix, points, covered, images, scale):
    """Snapshot the top only. Atlas columns run along +Y, rows along -X."""
    if not np.allclose(matrix[:3, :3], np.eye(3)):
        return None
    try:
        # Stock centres vary by fractions of a unit, even between adjacent rows.
        origin = block_at(matrix[:3, 3].tolist())
    except ValueError:
        return None
    u, v = np.ceil(points.min(axis=0)).astype(int)
    x, y = np.floor(points.max(axis=0)).astype(int) + 1
    rect = np.s_[v:y, u:x]
    nac, dmc = codec.decode(images['nac'][rect], images['dmc'][rect], scale)
    # Restore colour-weighted coefficients. Averaging the colour of a black
    # texel separately from its brightness would darken its neighbours twice.
    light = dmc[..., :, None] * nac[..., None, :]
    return dict(origin=origin, rect=rect, points=points, valid=covered[rect].copy(),
                light=light.reshape(*nac.shape[:2], 9))


def neighbourhood(charts, chart):
    """A small shared grid with the original observations in linear space, never a map-sized array."""
    x, y = chart['origin']
    h, w = chart['valid'].shape
    pad = 4
    light = np.zeros((h + 2*pad, w + 2*pad, 9))
    shared = np.zeros((h, w), bool)
    count = np.zeros(light.shape[:2])
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            other = charts.get((x - i, y + j))
            if other is None or other['valid'].shape != (h, w):
                continue
            dy, dx = i*(h-1), j*(w-1)
            if i or j:
                # Keep the ordinary component fill outside the reach of any neighbour.
                shared[max(0, dy-pad):min(h, dy+h+pad), max(0, dx-pad):min(w, dx+w+pad)] = True
            a, b = pad + dy, pad + dx
            top, left = max(0, a), max(0, b)
            bottom, right = min(a+h, count.shape[0]), min(b+w, count.shape[1])
            src = np.s_[top-a:bottom-a, left-b:right-b]
            dst = np.s_[top:bottom, left:right]
            valid = other['valid'][src]
            light[dst] += other['light'][src] * valid[..., None]
            count[dst] += valid
    light /= np.maximum(count, 1)[..., None]
    core = np.s_[pad:pad+h, pad:pad+w]
    filled, mask = lightmap_texels.dilate(light, count > 0, passes=pad)
    return filled[core], shared & mask[core] & (~chart['valid'] | (count[core] > 1))


def join(pieces):
    """Adjust only shared edges and their buried samples. Never reuse the fill as an observation."""
    pieces = [(r.pop('grass'), r) for r in pieces]
    charts = {c['origin']: c for c, _ in pieces}
    for chart, r in pieces:
        light, changed = neighbourhood(charts, chart)
        if not changed.any():
            continue
        images = r['images']
        encoded = codec.encode(light[changed].reshape(-1, 3, 3))
        images['nac'][chart['rect']][changed] = encoded['nac']
        dmc = encoded['dmcLinear']
        # A neighbour may carry brighter light. Expand the scale without changing
        # the decoded values elsewhere on this component, including the side charts.
        old = np.asarray(r['scale'])
        new = np.maximum(old, dmc.max(axis=0))
        if np.any(new > old):
            images['dmc'] *= (old / new) ** (1 / codec.GAMMA)
            r['scale'][:] = new.tolist()
        images['dmc'][chart['rect']][changed] = (dmc / new) ** (1 / codec.GAMMA)
        pad_top(images, chart['points'])
