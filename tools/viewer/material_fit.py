"""Whether a game material can be offered on a kind of made piece (the asset library plan, 11 and 15; stage M2), from
its material index entry (material_rows.entry) alone.

  fitness(entry, use, install=None)   dict(path, use, status (offered | refused | unknown), evidence (played | measured
                                      | inferred, for an offered one), reasons [{code, words}] (why it is refused or
                                      unknown), notes [{code, words}] (what a made piece in it shows), repeat (the
                                      world units of one repeat, its source), tiling, destroyed (a fracturing piece's
                                      DestroyedMaterials entry for it: its twin, or None), facts (what it was read
                                      from: its shaders' vertex factories, permutation, blend, sides, lighting, its
                                      root's static lighting and fracturing flags, where the game draws it))
  table(entries, install=None)        the counts over an index: offered per use and evidence, the reasons
  python -B tools/viewer/material_fit.py --cache <cache> [--out <file.json>]    the table of a cache's index

The uses (USES): `plain`, a made shape or another plain static mesh; `fracturing`, a made wall, a made breakable floor
or roof (a FracturedStaticMeshComponent); `ground`, a ground shape (a plain mesh whose top and sides take the material
by world position). Every made piece is lightmapped.

Refused only for what would show wrong in the game: a material no map holds, a map's own instance, one no copy can be
brought of, one whose shaders the install lacks or lack the vertex factory plain and fracturing meshes draw with
(FLocalVertexFactory: F-430), one a game run saw fail, and one whose root lacks `bUsedWithStaticLighting` (a cooked
game draws the engine's default material where a material lacks the usage the mesh asks for, and the game's maps put a
material on a lit piece only with it: F-594). Unknown where nothing says: its root in no map read, the shader cache
unread. Everything else is offered, with its evidence: a game run (played), the game's maps drawing it on that kind of
piece (measured), or its shaders and usage fitting a kind it is not drawn on (inferred: one vertex factory draws plain
and fracturing meshes, and the game does not check `bUsedWithFracturedMeshes`, F-430 and F-594). The notes say what a
piece in it shows that its look's own would not: a cut-out or see-through blend, two sides, no lighting, painted vertex
colours, no repeat to tile by, and on a fracturing piece what a break shows (F-590).
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

USES = ('plain', 'fracturing', 'ground')
KIND = dict(plain='plain', fracturing='fracturing', ground='plain')     # the support row each use reads
STATIC_LIGHTING = 'bUsedWithStaticLighting'
FRACTURED = 'bUsedWithFracturedMeshes'      # read and shown, never a reason: the game does not check it (F-594)
SEE_THROUGH = ('BLEND_Translucent', 'BLEND_Additive', 'BLEND_Modulate', 'BLEND_AlphaComposite')


def _r(code, words):
    return dict(code=code, words=words)


def fitness(entry, use, install=None):
    """Whether the material of `entry` (its index entry, or None for a path no map holds) can be offered for `use`
    (USES) on an install of the kind `install` (settings.game_kind's): the module's form."""
    if use not in USES:
        raise ValueError('a use is one of %s' % ', '.join(USES))
    out = dict(path=entry['path'] if entry else None, use=use, status='offered', evidence=None, reasons=[], notes=[],
               repeat=None, tiling=None, destroyed=None, facts=facts(entry))
    if entry is None:
        return dict(out, status='refused', reasons=[_r('not-indexed', 'no map of the install holds it')])
    refused, unknown = _refusals(entry, use, install)
    if refused:
        return dict(out, status='refused', reasons=refused)
    if unknown:
        return dict(out, status='unknown', reasons=unknown)
    support = entry['support'][KIND[use]]
    out['evidence'] = {'played': 'played', 'measured': 'measured'}.get(support['status'], 'inferred')
    if out['evidence'] == 'inferred':
        out['notes'].append(_r('not-drawn-so', 'no map of the game draws it on a %s piece: its shaders and usage fit '
                               'one (%s)' % ('fracturing' if use == 'fracturing' else 'plain', support['reason'])))
    out['notes'] += _looks(entry, use)
    out['repeat'], out['tiling'], notes = _repeat(entry, use)
    out['notes'] += notes
    if use == 'fracturing':
        out['destroyed'] = entry.get('twin')
        out['notes'].append(_r('break', 'once broken it shows its twin %s, the same look damaged' % entry['twin'])
                            if entry.get('twin') else
                            _r('break', 'once broken it keeps its look: the game\'s maps give it no destroyed material'))
    return out


def facts(entry):
    """What the fitness was read from, for a reader to see: dict(factories (the vertex factories its shader map was
    compiled for), permutation (none | own | parent), blend, twoSided, lighting, staticLighting and fracturedFlag (its
    root's usage flags: None where its root is in no map read), drawn {plain, fracturing} (the game's maps' sections)),
    or None for no entry."""
    if entry is None:
        return None
    usage = entry.get('usage')
    uses = entry.get('uses') or {}
    return dict(factories=sorted(((entry.get('shader') or {}).get('factories') or {})), permutation=entry.get('permutation'),
                blend=entry.get('blend'), twoSided=entry.get('twoSided'), lighting=entry.get('lighting'),
                staticLighting=None if usage is None else STATIC_LIGHTING in usage,
                fracturedFlag=None if usage is None else FRACTURED in usage,
                drawn=dict(plain=uses.get('plain', 0) + uses.get('debris', 0), fracturing=uses.get('fracturing', 0)))


def _refusals(entry, use, install):
    """(refused reasons, unknown reasons) of an entry for a use."""
    codes = {r['code']: r for r in entry.get('restrictions') or []}
    refused = [_r(c, codes[c]['words']) for c in ('level', 'refused') if c in codes]
    support = entry['support'][KIND[use]]
    if support['status'] in ('incompatible', 'failed'):
        refused.append(_r('shaders' if support['status'] == 'incompatible' else 'failed', support['reason']))
    usage = entry.get('usage')
    if usage is not None and STATIC_LIGHTING not in usage:
        refused.append(_r('no-static-lighting', 'its root %s is not marked for lit meshes (%s): a made piece is '
                          'lightmapped, and the game draws its default material where a material lacks the use'
                          % (entry['root'], STATIC_LIGHTING)))
    unknown = []
    if not refused:
        if support['status'] == 'unknown':
            unknown.append(_r('shaders-unknown', support['reason']))
        elif usage is None:
            unknown.append(_r('usage-unknown', 'its root %s is in no map read, so what it is marked for is not known'
                              % entry['root']))
    return refused, unknown


def _looks(entry, use):
    """What a piece in it shows that its look's own material would not."""
    notes = []
    blend = entry.get('blend')
    if blend == 'BLEND_Masked':
        notes.append(_r('masked', 'cut-out: where its mask is clear the piece has holes (light, sight and cover are the '
                                  'mesh\'s, not the picture\'s)'))
    elif blend in SEE_THROUGH:
        notes.append(_r('see-through', 'see-through (%s): the piece shows what is behind it, and a lightmap does not '
                                       'light it' % blend.split('_', 1)[1].lower()))
    if entry.get('twoSided'):
        notes.append(_r('two-sided', 'two-sided: its faces are drawn from behind too'))
    if entry.get('lighting') == 'MLM_Unlit':
        notes.append(_r('unlit', 'unlit: the map\'s light does not change it'))
    paint = entry.get('paint')
    if paint and paint.get('share', 0) >= 0.5 and paint.get('colour') not in ('ffffffff', None):
        notes.append(_r('paint', 'the game\'s pieces paint it (%s on %d%% of their area): a made piece\'s own vertex '
                                 'colours change how it looks' % (paint['colour'], round(100 * paint['share']))))
    if any(r['code'] == 'imported' for r in entry.get('restrictions') or []):
        notes.append(_r('imported', next(r['words'] for r in entry['restrictions'] if r['code'] == 'imported')))
    if any(r['code'] == 'variants' for r in entry.get('restrictions') or []):
        notes.append(_r('variants', next(r['words'] for r in entry['restrictions'] if r['code'] == 'variants')))
    return notes


def _repeat(entry, use):
    """(repeat dict(u, v, source) or None, tiling kind, notes): the index's repeat, a use's default (F-463: a made
    piece's own coordinates set its repeat)."""
    tiling = (entry.get('tiling') or {}).get('kind') or 'unknown'
    r = entry.get('repeat')
    repeat = dict(u=r['u'], v=r['v'], source=r.get('source')) if r and r.get('u') and r.get('v') else None
    notes = []
    if tiling == 'once':
        notes.append(_r('no-repeat', 'each of the game\'s pieces lies within one repeat of it (an unwrapped sheet): '
                                     'tiled over a made %s it repeats its whole picture' % ('ground' if use == 'ground' else 'piece')))
    elif tiling == 'bands':
        notes.append(_r('bands', 'a band: it tiles along its run only (a trim, a course of bricks)'))
    elif tiling == 'ambiguous':
        notes.append(_r('repeat-ambiguous', entry['tiling'].get('why') or 'its uses disagree on its repeat'))
    elif tiling == 'unknown':
        notes.append(_r('repeat-unknown', 'no placed mesh of the game draws it: its repeat is not known'))
    return repeat, tiling, notes


# ---------------------------------------------------------------------------------------------------- over an index
def table(entries, install=None):
    """dict(materials, uses {use: dict(offered {evidence: n}, refused, unknown, reasons {code: n}, notes {code: n})})
    over the game's entries (an imported map's left out)."""
    game = [e for e in entries if not e.get('imported')]
    out = dict(materials=len(game), uses={})
    for use in USES:
        offered, reasons, notes, status = Counter(), Counter(), Counter(), Counter()
        for e in game:
            f = fitness(e, use, install)
            status[f['status']] += 1
            if f['status'] == 'offered':
                offered[f['evidence']] += 1
                notes.update({n['code'] for n in f['notes']})
            else:
                reasons.update(r['code'] for r in f['reasons'])
        out['uses'][use] = dict(offered=dict(sorted(offered.items())), offeredTotal=status['offered'],
                                refused=status['refused'], unknown=status['unknown'],
                                reasons=dict(reasons.most_common()), notes=dict(notes.most_common()))
    return out


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('--cache', type=Path, required=True)
    a.add_argument('--out', type=Path)
    args = a.parse_args(argv)
    import material_index
    index = material_index.load_index(args.cache)
    if index is None:
        sys.exit("the cache has no index of the game's materials: Cache everything, or mapmaker looks material --scan")
    result = dict(table(index['materials'], (index.get('install') or {}).get('kind')), install=index.get('install'),
                  counts=index.get('counts'))
    text = json.dumps(result, indent=1, sort_keys=True) + '\n'
    if args.out:
        with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    print(text, end='')


if __name__ == '__main__':
    main()
