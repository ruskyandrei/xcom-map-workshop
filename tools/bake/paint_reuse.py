"""Use the existing tiled material on clean parts of a painted top.

The ordinary 512 page has 496 visible samples. Its four quarters have exactly
248 each plus four samples of gutter on each side. Both use the same texel
centres, without stretching or downsampling the brushwork. Only split a page
when that actually avoids texture exports. Group all clean quads in one slot.
"""
import numpy as np

import baked_mips
import baked_pages
import baked_paint


def _parts(count):
    size = baked_paint.SIDE // count
    step = baked_pages.WIDTH // count
    pad = baked_paint.BORDER - baked_paint.BORDER // count
    return [slice(pad + i*step, pad + i*step + size) for i in range(count)]


def _cuts(coverage, room):
    """Same division across a connected patch so shared mips can be fitted together."""
    if coverage.ndim == 2:
        coverage = coverage[None, None]
    ny, nx = coverage.shape[:2]
    for count in (4, 2, 1):
        parts = _parts(count)
        # Include the overlap, so paint just beyond a visible edge keeps its filtering taps.
        used = [coverage[j, i, y, x].any()
                for j in range(ny) for y in parts for i in range(nx) for x in parts]
        if count == 1 or (any(used) and sum(used) <= min(room + nx*ny, .75*len(used))):
            return count, used


def _children(fields, count):
    """Interleave neighbouring parents in the raster order expected by the mip writer."""
    parts = _parts(count)
    for row in fields:
        for y in parts:
            for field in row:
                for x in parts:
                    yield {role: im[y, x].copy() for role, im in field.items()}


def _rectangles(bounds, nx, ny):
    x, y, u, v = bounds
    xs = [x + (u-x)*i/nx for i in range(nx)] + [u]
    ys = [y + (v-y)*i/ny for i in range(ny)] + [v]
    return [(xs[i], ys[j], xs[i+1], ys[j+1]) for j in range(ny) for i in range(nx)]


def plan(shape, source, pool):
    """Reuse plain ground after evaluating all brush operations. Bound temporary pixel storage."""
    return layout(shape, *grids(shape, source, pool))


def grids(shape, source, pool, prepare=None):
    """Subdivision and linked mip chains in raster order. A clean cell is None."""
    target = dict(kind='ground', version=3, ground=shape)
    nx, ny = baked_paint._grid(target)
    used = []
    # At most four uncompressed pages for a finer grid. Keep large patches streaming.
    split = nx * ny <= 4
    coverage = []

    def sample(page, strokes, make):
        mask = np.empty((baked_paint.SIDE, baked_paint.SIDE), dtype=bool)
        field = make(coverage=mask)
        if split:
            coverage.append(mask)
        else:
            used.append(mask.any())
        return field

    count = 1
    fields = baked_pages.iter_render(shape, source, output=sample, prepare=prepare)
    if split:
        parents = list(fields)
        masks = np.asarray(coverage).reshape(ny, nx, baked_paint.SIDE, baked_paint.SIDE)
        count, used = _cuts(masks, 24)
        fields = _children([parents[i:i+nx] for i in range(0, len(parents), nx)], count)
        nx, ny = nx*count, ny*count
    return count, baked_mips.stream(fields, baked_pages.ROLES, nx, ny, pool, keep=used.__getitem__)


def layout(shape, count, pixels):
    """Restore the section order from the grid with all clean rectangles sharing the last slot."""
    target = dict(kind='ground', version=3, ground=shape)
    nx, ny = baked_paint._grid(target)
    clean, sections, maps = [], [], []
    for rect, page in zip(_rectangles(baked_paint.texture_bounds(target), nx*count, ny*count), pixels):
        if page is None:
            clean.append(rect)
        else:
            sections.append([rect])
            maps.append(page)
    if clean:
        sections.append(clean)
        maps.append(None)
    return sections, maps
