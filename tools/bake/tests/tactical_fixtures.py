"""Small synthetic stored tile records. No installed maps or collision world required."""
from types import SimpleNamespace

import tile_links
import tile_rule
from tile_build import VALID


def grid(dims=(24, 12, 5)):
    m = SimpleNamespace(dims=dims, corner=(0, 0, 0), static={}, floor={}, cover={}, coverloc={}, p=None)
    for i in range(dims[0]):
        for j in range(dims[1]):
            floor(m, (i, j, 0))
    return m


def floor(m, t, extra=0):
    loc = (96 * t[0] + 48, 96 * t[1] + 48, 64 * t[2])
    m.static[t] = tile_links.FLOOR | VALID | extra
    m.floor[t] = dict(loc=loc, normal=(0, 0, 1), links=[], actor=0)
    m.coverloc[t] = loc


def crossing():
    m = grid()
    m.cover[3, 4, 0] = 1 | 4 | 0x40
    m.cover[5, 4, 0] = 1 | tile_rule.DIAGONAL
    floor(m, (6, 4, 0), tile_links.RAMP)
    floor(m, (7, 4, 3))
    floor(m, (8, 4, 3))
    for a, b, kind, cost in [
            ((3, 4, 0), (4, 4, 0), 9, 1), ((4, 4, 0), (5, 4, 0), 2, 2),
            ((5, 4, 0), (6, 4, 0), None, 1), ((6, 4, 0), (7, 4, 3), 4, 3),
            ((7, 4, 3), (8, 4, 3), None, 1), ((8, 4, 3), (9, 4, 0), 5, 1)]:
        m.floor[a]['links'].append(tile_links.link(b, cost, [kind] if kind else []))
    return m
