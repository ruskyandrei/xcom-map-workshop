"""A model's levels of detail (the asset library plan, 6.1): a file may hold the same thing at several levels, its
drawing nodes named with a suffix such as `_LOD0`, `_LOD1`, `.lod1` or `LOD2` (Blender's `.001` on a copied name left
aside). The game draws one mesh a piece, so the asset builds one level: its record's `detail` (`{level: n}`, the finest
when an import finds levels), every node without such a suffix at every level. Nothing is discarded by its name alone
without being said: the import and `mapmaker asset show` list the levels with their triangles, and the asset's notes
say which level is built and what is left out. A record without `detail` builds every part, as before levels were read.

    level_of(name)          (base, level) of a node's name with a level's suffix, else None
    groups(model)           None where fewer than two levels are named, else dict(levels [dict(level, parts,
                            triangles)], other dict(parts, triangles) (the nodes of no level), finest)
    chosen(model, detail)   (keep (n,) which triangles are built, drawn (the parts' names built), notes)
"""
import re

import numpy as np

LEVEL = re.compile(r'^(?P<base>.*?)[_.\- ]?lod(?P<level>\d{1,2})(?:\.\d{3})?$', re.IGNORECASE)
LEVELS = 100                # a record's level: 0 to 99


def level_of(name):
    """(base, level) of a drawing node's name ending in a level's suffix, else None."""
    m = LEVEL.match(name or '')
    if not m or not m.group('base'):
        return None
    return m.group('base'), int(m.group('level'))


def _part_levels(model):
    return [level_of(name) for name in model['parts']]


def groups(model):
    """The model's levels (the module's notes), or None where its node names give fewer than two."""
    levels = _part_levels(model)
    named = sorted({lv[1] for lv in levels if lv})
    if len(named) < 2:
        return None
    counts = np.bincount(np.asarray(model['part'], np.int64), minlength=len(model['parts']))
    rows = []
    for n in named:
        parts = [k for k, lv in enumerate(levels) if lv and lv[1] == n]
        rows.append(dict(level=n, parts=[model['parts'][k] for k in parts], triangles=int(counts[parts].sum())))
    other = [k for k, lv in enumerate(levels) if not lv]
    return dict(levels=rows, other=dict(parts=[model['parts'][k] for k in other], triangles=int(counts[other].sum())),
                finest=named[0])


def chosen(model, detail=None):
    """(keep, drawn, notes): which triangles the asset builds for its record's `detail` (None: every part), the names of
    the parts built, and what is said of it ([dict(code, words)])."""
    n = len(model['part'])
    found = groups(model)
    if found is None:
        return np.ones(n, bool), list(model['parts']), []
    levels = _part_levels(model)
    words = ', '.join('level %d %d triangles in %d part%s' % (r['level'], r['triangles'], len(r['parts']),
                                                               '' if len(r['parts']) == 1 else 's') for r in found['levels'])
    level = (detail or {}).get('level')
    if level is None:
        return np.ones(n, bool), list(model['parts']), [dict(code='detail-all', words='its parts are named as %d levels '
                                                             'of detail (%s), and every one is built, one over another: '
                                                             'set the asset\'s detail level to build one' % (
                                                                 len(found['levels']), words))]
    have = [r['level'] for r in found['levels']]
    if level not in have:
        raise ValueError('the asset builds its detail level %d, and its file names levels %s' % (
            level, ', '.join(map(str, have))))
    take = np.array([lv is None or lv[1] == level for lv in levels], bool)
    keep = take[np.asarray(model['part'], np.int64)] if n else np.zeros(0, bool)
    left = [r for r in found['levels'] if r['level'] != level]
    note = dict(code='detail-level', words='its parts are named as %d levels of detail (%s): level %d is built%s, the '
                'others (%d triangles) left out' % (len(found['levels']), words, level,
                                                    ' with the %d part%s of no level' % (
                                                        len(found['other']['parts']),
                                                        '' if len(found['other']['parts']) == 1 else 's')
                                                    if found['other']['parts'] else '',
                                                    sum(r['triangles'] for r in left)))
    return keep, [name for k, name in enumerate(model['parts']) if take[k]], [note]


__all__ = ['LEVELS', 'chosen', 'groups', 'level_of']
