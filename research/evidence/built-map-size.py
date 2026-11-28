"""Read-only evidence for F-266: where a built map's bytes go, beside the game's map it was built from.

For each package: its file and decoded sizes, the bytes by export class, the bytes its chunks hold by compression
ratio (a chunk the tools wrote is literal LZO, ratio 1.0; the game's own are about 0.6), and the bytes no export
covers (the live name, import, export and depends tables aside): tables and exports an earlier stage of the Build
wrote and a later one replaced.

With two packages (a built map, then the game's map) it also says what the built map's literal chunks would take
compressed: zlib level 1 on each 128 KB block, scaled by what the game's own LZO takes against zlib level 1 on the
game's map (the tools have no LZO compressor to measure with).

  python -B research/evidence/built-map-size.py <built map.upk> [<the game's map.upk>] [--top 12]
"""
import argparse
from collections import Counter
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools' / 'upk'))
import upkinfo  # noqa: E402

BLOCK = 131072
LIGHTING = ('LightMapTexture2D', 'ShadowMapTexture2D')


def mb(n):
    return '%.1f MB' % (n / 1e6)


def deflated(data):
    return sum(len(zlib.compress(data[i:i + BLOCK], 1)) for i in range(0, len(data), BLOCK))


def read(path):
    """dict(file, data, chunks [(offset, size, stored offset, stored size)], classes {class: (bytes, count)},
    spans [(start, end, class)] of the exports, live [(start, end)] of the tables in use)."""
    raw = Path(path).read_bytes()
    chunks = upkinfo.summary(raw)['chunks']
    data, head = upkinfo.load(str(path))
    names, imports, exports = upkinfo.tables(data, head)
    classes, spans = {}, []
    for e in exports:
        cls = upkinfo.clsname(e['cls'], imports, exports)
        size, count = classes.get(cls, (0, 0))
        classes[cls] = (size + e['size'], count + 1)
        if e['size']:
            spans.append((e['off'], e['off'] + e['size'], cls))
    spans.sort()
    # the tables in use: names to the imports' start, the imports (28 bytes each), the exports to the depends
    # table, the depends table (4 bytes an export)
    live = [(head['nameoff'], head['impoff']), (head['impoff'], head['impoff'] + 28 * head['impcount']),
            (head['expoff'], head['dependsoff']), (head['dependsoff'], head['dependsoff'] + 4 * head['expcount'])]
    return dict(file=len(raw), data=data, chunks=chunks, classes=classes, spans=spans, live=live)


def uncovered(p):
    """[(start, end)] of the decoded bytes after the summary that no export and no table in use covers."""
    taken = sorted([(a, b) for a, b, _ in p['spans']] + p['live'])
    out, at = [], min(a for a, _ in taken)
    out.append((0, at))             # the head: the summary and whatever tables still lie there
    for a, b in taken:
        if a > at:
            out.append((at, a))
        at = max(at, b)
    if at < len(p['data']):
        out.append((at, len(p['data'])))
    return [(a, b) for a, b in out if b > a]


def literal(p):
    """[(offset, size)] of the chunks stored with no compression."""
    return [(uo, us) for uo, us, _, cs in p['chunks'] if cs >= us]


def within(ranges, a, b):
    return sum(max(0, min(b, o + s) - max(a, o)) for o, s in ranges)


def report(path, p, top):
    data, chunks = p['data'], p['chunks']
    print(Path(path).name)
    print('  file %s, decoded %s in %d chunks' % (mb(p['file']), mb(len(data)), len(chunks)))
    lit = literal(p)
    kept = [(us, cs) for _, us, _, cs in chunks if cs < us]
    print('  chunks compressed: %s stored as %s; chunks literal: %s'
          % (mb(sum(us for us, _ in kept)), mb(sum(cs for _, cs in kept)), mb(sum(us for _, us in lit))))
    gaps = uncovered(p)
    print('  covered by no export and no table in use: %s (%s of it in literal chunks)'
          % (mb(sum(b - a for a, b in gaps)), mb(sum(within(lit, a, b) for a, b in gaps))))
    light = sum(p['classes'].get(c, (0, 0))[0] for c in LIGHTING)
    print('  lightmaps and shadow maps: %s in %d textures (%s of it in literal chunks)'
          % (mb(light), sum(p['classes'].get(c, (0, 0))[1] for c in LIGHTING),
             mb(sum(within(lit, a, b) for a, b, cls in p['spans'] if cls in LIGHTING))))
    for cls, (size, count) in sorted(p['classes'].items(), key=lambda kv: -kv[1][0])[:top]:
        print('    %9s  %6d  %s' % (mb(size), count, cls))


def estimate(built, game):
    """What the built map's literal chunks would take at the game's compression, by kind."""
    body = sum(us for _, us, _, _ in game['chunks'])
    stored = sum(cs for _, _, _, cs in game['chunks'])
    start = game['chunks'][0][0]
    scale = stored / deflated(game['data'][start:start + body])
    print("the game's map: its LZO takes %.2f of zlib level 1" % scale)
    lit = literal(built)
    data = built['data']
    kept = sum(cs for _, us, _, cs in built['chunks'] if cs < us)
    whole = sum(deflated(data[o:o + s]) for o, s in lit) * scale
    print('the built map: its literal chunks (%s) compressed: about %s; the file: about %s'
          % (mb(sum(s for _, s in lit)), mb(whole), mb(kept + whole)))
    kinds = Counter()
    sizes = Counter()
    for a, b, cls in built['spans']:
        if within(lit, a, b) == b - a:
            kind = cls if cls in LIGHTING else 'other exports'
            sizes[kind] += b - a
            kinds[kind] += len(zlib.compress(data[a:b], 1))
    for a, b in uncovered(built):
        if within(lit, a, b) == b - a:
            sizes['covered by nothing'] += b - a
            kinds['covered by nothing'] += len(zlib.compress(data[a:b], 1))
    for kind in sizes:
        print('  %-20s %9s  compressed: about %s' % (kind, mb(sizes[kind]), mb(kinds[kind] * scale)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('built', type=Path)
    ap.add_argument('game', type=Path, nargs='?')
    ap.add_argument('--top', type=int, default=12, help='how many export classes to list')
    args = ap.parse_args()
    built = read(args.built)
    report(args.built, built, args.top)
    if args.game:
        game = read(args.game)
        report(args.game, game, args.top)
        estimate(built, game)
    return 0


if __name__ == '__main__':
    sys.exit(main())
