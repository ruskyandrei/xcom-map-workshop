"""The band catalogue (the made shells plan, section 5): for each material the game's kit pieces draw, how its texture
lies on them, read from the pieces themselves; written to tools/bake/looks/bands.json by `build`, read by the making
library (make.catalogue_band: a band as a profile line's band, its world height and repeat) and drawn by `kit.py bands
<material>`.

A material's triangles are read in their mesh's own frame (units as the world's at scale 1), each with its texture
coordinates' gradients (the change of u and of v a unit along the face) and the spans of u and v over it. As audit
A2 did (research/made-shells-audits.md; research/evidence/made-shells-kits.py), a material is:
  - 'tiles' where most of its area lies on triangles spanning more than TILES_SPAN of the texture both ways;
  - 'bands along u' where its triangles span little of v (90 per cent of the area under BAND_SPAN) and more of u:
    strips laid on bands stacked across v, repeating along u; 'bands along v' the other way round;
  - 'mixed' otherwise.
A band is where the strips (triangles spanning BAND_SPAN or less across) lie across the texture: their area spread
over the BINS of the across coordinate (modulo 1) their interval covers; a band is a run of bins holding USED of an
even spread's share or more (runs GAP bins apart or nearer joined), split again where its density dips under DIP of
the lower of the peaks either side (the finer split audit A2 left to this measurer). Each band:
  at           [from, to] across the texture (0 to 1)
  share        its share of the strips' area
  worldHigh    how tall it is in the world: its width across over the across coordinate's change a unit (the
               middle over its triangles, by area)
  repeatAlong  the world units one repeat of the along coordinate spans on it (the middle, by area)
  runs         'level' (its run lies level on 80 per cent of its area or more), 'upright' (on 20 per cent or less)
               or 'both'; levelShare the share
  acrossUp     +1 where the across coordinate grows going up the surface on the band's level runs (70 per cent of
               their area or more), -1 where it falls, 0 mixed or no level runs: which way up the band is laid
A material's record: material, root and parents (its Parent chain), kind, across ('v', 'u' or None), area, pieces,
kits and maps it was read in, the meshes it lies most on, worldPerRepeat (u and v, the middle), repeatAlong (over all
its strips), acrossUp, bands, density64 (its strips' density across in 64 steps), texture (its diffuse texture's
name and size, where the map resolves it).

  python -B tools/shapes/bands.py build [--kits "small scout" ...] [--out <file>]   (the install's kit maps)
  python -B tools/shapes/bands.py show <material> [--catalogue <file>] [--shots <folder>] [--cache]

`show` prints a material's record and, with --shots, draws its bands on its texture (the viewer cache's export of a
map it was read in, with --cache; else on grey): a band a box across the texture with its number, world height and
repeat. No game file is written.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
import re
import sys

import numpy as np

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))       # tools/paths.py
import paths  # noqa: E402

paths.use('shapes', 'bake', 'viewer', 'upk')
import kit  # noqa: E402

CATALOGUE = Path(__file__).resolve().parents[1] / 'bake' / 'looks' / 'bands.json'
MEASURE = 1
# the kits (audit A2's): the maps that show each whole, and the pattern of its meshes' names
KITS = [('small scout', ['LSmallScout_River'], r'^UFO_SmallScout\.'),
        ('large scout', ['LLrgScout_Hillside', 'CLrgScout_Stonewall'], r'^UFO_LargeScout\.'),
        ('overseer', ['COverseer_TheBarrens'], r'^UFO_EtherealScout\.'),
        ('abductor', ['LAbductor_FarmOutskirts'], r'^Abductor'),
        ('big ships', ['LSupplyShip_ForestGrove', 'CBattleship_01'], r'(?i)^(SupplyShip|AlienSupply|Battleship|alienBattleShip)'),
        ('alien base', ['AlienBase01'], r'(?i)^(AlienBase|AlienColumn|AlienIndusFloor)')]
MESH_COMPONENTS = ('StaticMeshComponent', 'FracturedStaticMeshComponent')
TILES_SPAN = 0.3
BAND_SPAN = 0.25
BINS = 256
USED = 0.25
GAP = 2
DIP = 0.35
LEAST_SHARE = 0.005     # a band with less of the strips' area than this is left out
LEVEL = 0.5             # a run is level where its along direction's rise is under this (sine of 30 degrees)
MERGE = 0.004           # a range lies on a band when it is inside it within this


class Tally:
    """A material's triangles as they are read: rows of (area, the along and across gradients' size, the along
    direction's rise, the across gradient's rise, u0, u1, v0, v1) and where they came from."""

    def __init__(self, name):
        self.name = name
        self.rows = []
        self.pieces = Counter()
        self.kits = Counter()
        self.maps = set()
        self.root = None
        self.texture = None

    def add(self, piece, kit_name=None, frame='piece', least=1.0):
        """The piece's triangles of this material (slots drawing it), those of more than `least` area."""
        pos, tris, _ = kit.framed(piece, frame)
        gu, gv, area = kit.gradients(pos, piece.uv0, tris)
        uv = piece.uv0[tris]
        sel = np.array([piece.material(s) == self.name for s in piece.slots]) & (area > least)
        if not sel.any():
            return 0.0
        nu, nv = np.linalg.norm(gu[sel], axis=1), np.linalg.norm(gv[sel], axis=1)
        self.rows.append(np.column_stack([
            area[sel], nu, nv, gu[sel][:, 2] / np.maximum(nu, 1e-12), gv[sel][:, 2] / np.maximum(nv, 1e-12),
            uv[sel][:, :, 0].min(1), uv[sel][:, :, 0].max(1), uv[sel][:, :, 1].min(1), uv[sel][:, :, 1].max(1)]))
        got = float(area[sel].sum())
        self.pieces[piece.mesh] += got
        if kit_name:
            self.kits[kit_name] += got
        if piece.source and piece.source.get('map'):
            self.maps.add(piece.source['map'])
        return got


def intervals(lo, hi):
    """Intervals [lo, hi] taken modulo 1, one crossing a whole number split in two: [(a, b, row)]."""
    out = []
    for k, (a, b) in enumerate(zip(lo, hi)):
        if b - a >= 1:
            out.append((0.0, 1.0, k))
            continue
        f = a - np.floor(a)
        g = f + (b - a)
        if g <= 1 + 1e-9:
            out.append((f, min(g, 1.0), k))
        else:
            out.append((f, 1.0, k))
            out.append((0.0, g - 1, k))
    return out


def spread(ivs, area, bins=BINS):
    """Each bin's share of the strips' area across the texture, a strip's area spread evenly over the bins its
    interval covers."""
    d = np.zeros(bins)
    for a, b, k in ivs:
        k0, k1 = int(np.floor(a * bins)), int(np.ceil(b * bins))
        k1 = min(max(k1, k0 + 1), bins)
        k0 = min(k0, bins - 1)
        d[k0:k1] += area[k] / (k1 - k0)
    return d / max(d.sum(), 1e-12)


def band_runs(d, used=USED, gap=GAP, dip=DIP):
    """The bands of a density across the texture (spread's): runs of bins holding `used` of an even spread's share or
    more, those `gap` bins apart or nearer joined, each split where it dips under `dip` of the lower of the peaks
    either side: [(first bin, past last)]."""
    bins = len(d)
    on = np.flatnonzero(d >= used / bins)
    runs = []
    for k in on:
        if runs and k - runs[-1][1] <= gap:
            runs[-1][1] = k + 1
        else:
            runs.append([int(k), int(k) + 1])
    out = []
    smooth = np.convolve(d, np.ones(3) / 3, mode='same')
    for k0, k1 in runs:
        pieces = [(k0, k1)]
        changed = True
        while changed:
            changed = False
            for n, (a, b) in enumerate(pieces):
                if b - a < 5:
                    continue
                s = smooth[a:b]
                best = None
                for m in range(2, b - a - 2):
                    left, right = s[:m].max(), s[m + 1:].max()
                    if s[m] < dip * min(left, right) and s[m] <= s[m - 1] and s[m] <= s[m + 1]:
                        if best is None or s[m] / min(left, right) < best[1]:
                            best = (m, s[m] / min(left, right))
                if best is not None:
                    m = a + best[0]
                    pieces[n:n + 1] = [(a, m), (m + 1, b)]
                    changed = True
                    break
        out += [(a, b) for a, b in pieces if b > a]
    return out


def _middle(values, weights):
    v, w = np.asarray(values, float), np.asarray(weights, float)
    if not len(v) or w.sum() <= 0:
        return None
    order = np.argsort(v)
    cum = np.cumsum(w[order]) / w.sum()
    return float(v[order][min(np.searchsorted(cum, 0.5), len(v) - 1)])


def _p90(spans, area, total):
    order = np.argsort(spans)
    cum = np.cumsum(area[order]) / total
    return float(spans[order][min(np.searchsorted(cum, 0.9), len(spans) - 1)])


def _up(rise, weights):
    """+1, -1 or 0 from rises (each the across gradient's up share) weighted by area."""
    w = np.asarray(weights, float)
    if w.sum() <= 0:
        return 0
    up = float(w[np.asarray(rise) > 0].sum() / w.sum())
    return 1 if up >= 0.7 else -1 if up <= 0.3 else 0


def record(t):
    """The catalogue's record of a material (the module's notes), or None for one with no triangles."""
    if not t.rows:
        return None
    R = np.vstack(t.rows)
    area, nu, nv, rise_u, rise_v, u0, u1, v0, v1 = R.T
    total = float(area.sum())
    us, vs = u1 - u0, v1 - v0
    both = float(area[(us > TILES_SPAN) & (vs > TILES_SPAN)].sum()) / total
    if both > 0.5:
        kind = 'tiles'
    elif _p90(vs, area, total) < BAND_SPAN and _p90(us, area, total) > _p90(vs, area, total):
        kind = 'bands along u'
    elif _p90(us, area, total) < BAND_SPAN and _p90(vs, area, total) > _p90(us, area, total):
        kind = 'bands along v'
    else:
        kind = 'mixed'

    def repeat(n, w):
        m = _middle(1 / np.maximum(n, 1e-9), w)
        return round(m, 1) if m is not None else None
    rec = dict(material=t.name, root=t.root[-1] if t.root else None, parents=list(t.root or [t.name]), kind=kind,
               across=None, area=round(total), pieces=len(t.pieces), mostOn=[m for m, _ in t.pieces.most_common(5)],
               kits={k: round(v) for k, v in sorted(t.kits.items(), key=lambda kv: (-kv[1], kv[0]))},
               maps=sorted(t.maps), texture=t.texture, bothWaysShare=round(both, 3),
               worldPerRepeat=dict(u=repeat(nu, area), v=repeat(nv, area)), repeatAlong=None, acrossUp=0, bands=[],
               density64=None)
    if not kind.startswith('bands'):
        return rec
    along_v = kind == 'bands along v'
    lo, hi = (u0, u1) if along_v else (v0, v1)
    n_along, n_across = (nv, nu) if along_v else (nu, nv)
    rise_along, rise_across = (rise_v, rise_u) if along_v else (rise_u, rise_v)
    strips = np.flatnonzero(hi - lo <= BAND_SPAN)
    ivs = [(a, b, strips[k]) for a, b, k in intervals(lo[strips], hi[strips])]
    d = spread(ivs, area)
    level = np.abs(rise_along) < LEVEL
    for k0, k1 in band_runs(d):
        a, b = k0 / BINS, k1 / BINS
        rows = np.array(sorted({k for x, y, k in ivs if x < b and y > a}), dtype=np.int64)
        share = float(d[k0:k1].sum())
        if share < LEAST_SHARE or not len(rows):
            continue
        w = area[rows]
        lvl = float(w[level[rows]].sum() / max(w.sum(), 1e-12))
        on_level = rows[level[rows]]
        rec['bands'].append(dict(
            at=[round(a, 4), round(b, 4)], share=round(share, 3), triangles=int(len(rows)),
            worldHigh=round(_middle((b - a) / np.maximum(n_across[rows], 1e-9), w), 1),
            repeatAlong=round(_middle(1 / np.maximum(n_along[rows], 1e-9), w), 1),
            runs='level' if lvl >= 0.8 else 'upright' if lvl <= 0.2 else 'both', levelShare=round(lvl, 3),
            acrossUp=_up(rise_across[on_level], area[on_level]) if len(on_level) else 0))
    rec['across'] = 'u' if along_v else 'v'
    rec['repeatAlong'] = repeat(n_along[strips], area[strips]) if len(strips) else None
    on_level = strips[level[strips]]
    rec['acrossUp'] = _up(rise_across[on_level], area[on_level]) if len(on_level) else 0
    rec['stripShare'] = round(float(area[strips].sum()) / total, 3)
    rec['density64'] = [round(float(d[4 * k:4 * k + 4].sum()), 3) for k in range(64)]
    return rec


def band_at(rec, lo, hi=None):
    """The index of the band of `rec` that the across range [lo, hi] (taken modulo 1) lies on, or None."""
    if not rec or not rec.get('bands'):
        return None
    hi = lo if hi is None else hi
    if hi < lo:
        lo, hi = hi, lo
    f = lo - np.floor(lo)
    g = f + (hi - lo)
    for k, b in enumerate(rec['bands']):
        if b['at'][0] - MERGE <= f and g <= b['at'][1] + MERGE:
            return k
    return None


# ---------------------------------------------------------------------------------------------------- reading
def root_of(p, name):
    """The Parent chain of material `name` in the map, to its root."""
    chain, index = [name], p.by_name.get(name)
    seen = set()
    while index and index > 0 and index not in seen:
        seen.add(index)
        parent = p.own(index, 'Parent')
        if not parent:
            break
        chain.append(p.name(parent))
        index = parent if parent > 0 else None
    return chain


def placings(p, pattern):
    """{mesh name: [(actor short name, placed plainly: neither mirrored nor scaled)]} of the persistent level's
    placings of meshes whose names match `pattern`."""
    import lightmap_texels
    level = p.by_name.get('TheWorld.PersistentLevel')
    out = {}
    for a in range(1, len(p.exports) + 1):
        if p.exports[a - 1]['outer'] != level:
            continue
        for c in p.children.get(a, []):
            if p.cls(c) not in MESH_COMPONENTS:
                continue
            mi = p.effective(c, 'StaticMesh', 0)
            if not mi or mi < 0 or not re.search(pattern, p.name(mi)):
                continue
            try:
                m = lightmap_texels.world_matrix(p, c)
            except ValueError:
                continue
            plain = np.allclose(np.linalg.norm(m[:3, :3], axis=0), 1, atol=1e-3) and np.linalg.det(m[:3, :3]) > 0
            out.setdefault(p.name(mi), []).append((p.name(a).split('.')[-1], bool(plain)))
    return out


def measure(pieces):
    """The catalogue's records of every material drawn by `pieces` ([(kit name, Piece)]), by material."""
    tallies = {}
    for kit_name, piece in pieces:
        for slot in sorted(set(piece.slots.tolist())):
            name = piece.material(slot)
            if not name:
                continue
            if name not in tallies:
                tallies[name] = Tally(name)
                tallies[name].root = getattr(piece, 'roots', {}).get(slot)
                tallies[name].texture = piece.textures.get(slot)
        for name in {piece.material(s) for s in set(piece.slots.tolist())} - {None}:
            tallies[name].add(piece, kit_name)
    out = {name: record(t) for name, t in tallies.items()}
    return {k: v for k, v in sorted(out.items()) if v}


def read_kits(kits=None, log=print):
    """[(kit name, Piece)]: each mesh of each kit placed in its maps, read once from a plain placing where there is
    one, with its slots' roots and diffuse textures."""
    from package import Package
    chosen = [k for k in KITS if not kits or k[0] in kits]
    out, seen = [], set()
    for kit_name, maps, pattern in chosen:
        count = 0
        for name in maps:
            p = Package(kit.install_map(name))
            for mesh, places in sorted(placings(p, pattern).items()):
                if mesh in seen:
                    continue
                seen.add(mesh)
                actor = next((a for a, plain in places if plain), places[0][0])
                piece = kit.read_install(p, actor)
                kit.material_info(p, piece)
                piece.roots = {slot: root_of(p, piece.material(slot)) for slot in piece.exports if piece.material(slot)}
                out.append((kit_name, piece))
                count += 1
        if log:
            log('%-12s %3d meshes' % (kit_name, count))
    return out


def dump(data):
    """The catalogue's text: its fields a line each, each material's fields a line each, every value deeper on one
    line; keys sorted, LF, the same bytes for the same catalogue."""
    def one(v):
        return json.dumps(v, sort_keys=True, ensure_ascii=False)
    rows = []
    for k in sorted(data):
        if k != 'materials':
            rows.append(' %s: %s' % (one(k), one(data[k])))
            continue
        items = ['  {\n%s\n  }' % ',\n'.join('   %s: %s' % (one(f), one(e[f])) for f in sorted(e)) for e in data[k]]
        rows.append(' %s: [\n%s\n ]' % (one(k), ',\n'.join(items)))
    return '{\n%s\n}\n' % ',\n'.join(rows)


ABOUT = ('The band catalogue (made shells plan, section 5): for each material the game\'s kit pieces draw, how its '
         'texture lies on them, read from the pieces in their meshes\' own frames: its kind (tiles, bands along u, '
         'bands along v, mixed), the coordinate its bands lie across, and each band: where across the texture (at), '
         'its share of the strips\' area, how tall it is in the world (worldHigh), its repeat along the run '
         '(repeatAlong, world units), whether its run lies level or upright, and which way up it is laid (acrossUp: '
         '+1 the across coordinate grows going up the surface, -1 it falls). A band is where the pieces lay their '
         'strips (a usage cluster), split where its density dips; a made part carried on from a piece takes the '
         'piece\'s own coordinates from its section (fit.carry_on), not a band. Written by `python -B '
         'tools/shapes/bands.py build`; read by tools/shapes/make.py (catalogue_band) and `kit.py bands`.')


def build(kits=None, out=CATALOGUE, log=print):
    """Reads the kits from the install and writes the catalogue to `out`; returns its data."""
    pieces = read_kits(kits, log)
    records = measure(pieces)
    chosen = [k for k in KITS if not kits or k[0] in kits]
    data = dict(about=ABOUT, measure=MEASURE,
                built='<game>: %d materials from %d meshes of the kits %s' % (
                    len(records), len(pieces), '; '.join('%s (%s)' % (k, ', '.join(ms)) for k, ms, _ in chosen)),
                materials=list(records.values()))
    if out:
        Path(out).write_text(dump(data), encoding='utf-8', newline='\n')
    return data


def load(path=CATALOGUE):
    """{material: record} of the catalogue (empty where there is none)."""
    path = Path(path)
    if not path.exists():
        return {}
    return {r['material']: r for r in json.loads(path.read_text(encoding='utf-8'))['materials']}


# ---------------------------------------------------------------------------------------------------- drawing
def texture_image(rec, cache=None):
    """The material's diffuse texture as a PIL image, from the viewer cache's newest export of a map it was read in
    (cache: the cache folder, else the settings'), or None."""
    from PIL import Image
    if cache is None:
        try:
            import settings
            cache = settings.load_settings()['cache']
        except Exception:  # noqa: BLE001  (no settings: no texture)
            return None
    for name in rec.get('maps') or []:
        try:
            folder = kit.cache_generation(cache, name)
        except SystemExit:
            continue
        scene = json.loads((Path(folder) / 'scene.json').read_text(encoding='utf-8'))
        mat = next((m for m in scene['materials'].values() if m.get('name') == rec['material']), None)
        tex = scene.get('textures', {}).get(str(mat.get('diffuse'))) if mat and mat.get('diffuse') else None
        if tex and (Path(folder) / tex['url']).exists():
            with Image.open(Path(folder) / tex['url']) as im:
                return im.convert('RGB')
    return None


def draw(rec, path, image=None, size=640):
    """The record's bands drawn on `image` (its texture; grey where None) into the PNG `path`: each band a box across
    the texture (across v: rows; across u: columns) with its number, world height, repeat and share; the strips'
    density as a bar beside it."""
    from PIL import Image, ImageDraw
    canvas = Image.new('RGB', (size + 260, size + 40), 'white')
    tex = image.resize((size, size)) if image is not None else Image.new('RGB', (size, size), (128, 128, 128))
    canvas.paste(tex, (10, 30))
    g = ImageDraw.Draw(canvas)
    g.text((10, 8), '%s  %s%s' % (rec['material'], rec['kind'], '' if image is not None else '  (no texture found)'),
           fill='black')
    across = rec.get('across')
    for k, b in enumerate(rec.get('bands') or []):
        a0, a1 = b['at']
        colour = kit.PALETTE[k % len(kit.PALETTE)]
        if across == 'v':
            box = [10, 30 + a0 * size, 10 + size, 30 + a1 * size]
        else:
            box = [10 + a0 * size, 30, 10 + a1 * size, 30 + size]
        g.rectangle(box, outline=colour, width=3)
        g.text((box[0] + 6, box[1] + 4), str(k), fill=colour)
        g.text((size + 24, 30 + 52 * k), '%d: %s to %s  %.0f%%' % (k, a0, a1, 100 * b['share']), fill=colour)
        g.text((size + 24, 44 + 52 * k), 'high %s, repeat %s, %s' % (b['worldHigh'], b['repeatAlong'], b['runs']),
               fill='black')
        g.text((size + 24, 58 + 52 * k), 'across %s up %+d' % (across, b['acrossUp']), fill='black')
    dens = rec.get('density64') or []
    if dens:
        peak = max(dens) or 1.0
        for k, v in enumerate(dens):
            w = 30 * v / peak
            if across == 'v':
                g.rectangle([size + 12, 30 + k * size / 64, size + 12 + w, 30 + (k + 1) * size / 64], fill=(60, 60, 60))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path)
    return path


def show(material, catalogue=CATALOGUE, shots=None, cache=False):
    """A material's record (exact name, or the one whose name ends with it), drawn into `shots` when given."""
    records = load(catalogue)
    rec = records.get(material) or next((r for m, r in records.items() if m.lower().endswith(material.lower())), None)
    if rec is None:
        raise SystemExit('no material %s in the band catalogue' % material)
    picture = None
    if shots:
        image = texture_image(rec) if cache else None
        picture = draw(rec, Path(shots) / ('bands-%s.png' % rec['material'].split('.')[-1]), image)
    return rec, picture


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='what', required=True)
    b = sub.add_parser('build', help='read the kits from the install and write the catalogue')
    b.add_argument('--kits', nargs='*', help='kits to read (default: all): %s' % ', '.join(k for k, _, _ in KITS))
    b.add_argument('--out', type=Path, default=CATALOGUE)
    s = sub.add_parser('show', help="a material's record, and its bands drawn")
    s.add_argument('material')
    s.add_argument('--catalogue', type=Path, default=CATALOGUE)
    s.add_argument('--shots', type=Path)
    s.add_argument('--cache', action='store_true', help="draw on the material's texture from the viewer cache")
    args = ap.parse_args(argv)
    if args.what == 'build':
        data = build(args.kits, args.out)
        kinds = Counter(r['kind'] for r in data['materials'])
        print(data['built'], dict(kinds))
        return
    rec, picture = show(args.material, args.catalogue, args.shots, args.cache)
    print(json.dumps(rec, indent=1))
    if picture:
        print(picture, file=sys.stderr)


if __name__ == '__main__':
    main()
