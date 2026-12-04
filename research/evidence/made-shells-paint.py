"""Read-only audit A8 of the made shells plan (private/plans/todo/made-shells-plan.md, sections 5 and 9): the high
ground's paint by material instance, and the first paint catalogue (tools/bake/looks/paint.json). Nothing in the game:
it reads the install's map packages and shader cache, the editor's cache of exports, and the high-ground audit's
JSON (made-shells-high-ground.py, A7), and writes two JSON files.

For each material instance the high-ground pieces draw with (the A7 audit's `paint` records), and the extra instances
named with --extra (by default RocksRiver_VertPaint, the instance F-167 was read on and experiment E12 names):

  program      the material's compiled colour program (tools/viewer/shader_slice.py's form): the likeness export's
               where the editor's cache holds it (the newest export of a map that places the instance), else sliced
               from the install's RefShaderCache as the export does (material_programs.shader_key, match,
               shader_slice.slice_material); its shader map's base and switches, and the material's chain to its
               master
  layers       the textures whose colour reaches the program's colour other than through a lerp's weight, read off
               the program as a formula (`Symbolic`): the colour is a chain of lerps, the first layer the base and each
               later one mixed in over what lies under it by its weight, which names the vertex colour's channel that
               brings it (R, G, B, A) and how (as saturate(2 x R - Dirt.a)), or the mask texture that does (`mix`); a
               lerp whose upper side is itself a chain is laid out flat. Checked on numbers: each sampled texture's
               colour at 0 and at 1 (its alpha as it is, tools/viewer/shader_eval.py) moves the colour for the layers
               (`probeMoved`, beside `layersFromFormula`); the way each channel moves its layer (more of the channel,
               more of the layer, or less) is read the same way. A texture a map imports (the cliff kit's mask) is
               read from the install's Startup.upk, else taken as mid grey (`texturesUnread`)
  named        the instance's texture parameters down its chain (the master's defaults with each instance's values
               over them) that are colour textures (not normals, masks, specular or the like by name) and that its
               program never samples: named and not drawn
  slopes       where each layer is on the game's own pieces: for every painted colour the A7 audit saw on the
               instance's slots (its histogram: slope band, the colour to eighths, area), the share of the colour
               each layer gives, averaged over the textures' alpha (a grid of 16 by 16 UVs over the real textures at
               128 texels), weighed by area: the layer's share in each slope band, and the slopes between which the
               middle 80% of its area lies. An instance mixed by a mask texture (its mask lies on the mesh's own UVs)
               is read instead at every vertex of the meshes that draw it, the mask sampled at the vertex's UVs, each
               mesh weighed by its placings
  white        what the instance draws with no colours (white): each layer's share
  uv           the UV channels its program reads (each layer's coordinate as a formula) and the compiled record's
               NumUserTexCoords

The catalogue keeps one record per instance (tools/bake/looks/paint.json, `instances`): path, master, switches,
layers in order (texture, channel, direction, weight formula, UV), layers named and not drawn, observed slope ranges per
layer, the maps and pieces it was read from, and the UV channels it needs. What it cannot tell: what the game does
with a made mesh's colours (experiment E12), and lighting (the colour alone is read).

  python -B research/evidence/made-shells-paint.py [--high-ground <A7 json>] [--extra <material> ...]
         [--output <file.json>] [--catalogue <paint.json>]
"""
import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import re
import struct
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
for folder in ('viewer', 'upk', 'lab', 'bake'):
    sys.path.insert(0, str(ROOT / 'tools' / folder))
import material_programs  # noqa: E402
import materials as viewer_materials  # noqa: E402
import shader_cache  # noqa: E402
import shader_eval  # noqa: E402
import shader_slice  # noqa: E402
from package import Package, FormatError  # noqa: E402

DEFAULT_HG = HERE / 'made-shells-high-ground-2026-12-04.json'
EXTRA = ['RocksVertPaint.Materials.RocksRiver_VertPaint']
NOT_COLOUR = re.compile(r'norm|nrm|_n$|spec|spc|mask|msk|emis|ems|opac|opc|refl|cube|height|bump|noise|gloss|detail',
                        re.I)
CHANNELS = 'RGBA'
SLOPE_BANDS = (0, 10, 20, 30, 45, 60, 75, 90, 181)
BAND_NAMES = ['%d-%d' % (a, b) if b <= 90 else 'overhang' for a, b in zip(SLOPE_BANDS[:-1], SLOPE_BANDS[1:])]
UV_GRID = 16


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------------------------------- formulas
class Symbolic:
    """A program's rows run on expressions instead of numbers, one a component: a node is ('k', value),
    ('in', 'color', c) (the vertex colour's channel), ('in', 'uv', channel, c), ('in', kind, c), ('t', texture, c),
    or an operation: ('add', a, b), ('mul', a, b), ('neg', a), ('sat', a), ('lrp', w, a, b), ('min' | 'max', a, b),
    ('abs', a), ('rcp', a), ('f', op, args) for the rest."""

    def __init__(self, program):
        self.program = program
        self.regs = {}
        self.coords = {}            # texture -> its coordinate's (x, y) nodes, the last read
        for name, sources in program['inputs'].items():
            comps = []
            for s in sources:
                if s is None:
                    comps.append(('k', 0.0))
                    continue
                kind = s['kind']
                if kind == 'uv':
                    node = ('in', 'uv', s['channel'], s['component'])
                elif kind == 'color':
                    node = ('in', 'color', s['component'])
                elif kind == 'const':
                    node = ('k', float(s['value']))
                else:
                    node = ('in', kind, s.get('component', 0))
                scale, bias = s.get('scale', 1.0), s.get('bias', 0.0)
                if scale != 1.0:
                    node = mul(node, ('k', float(scale)))
                if bias:
                    node = add(node, ('k', float(bias)))
                comps.append(node)
            self.regs[name] = comps
        for name, rec in program['constants'].items():
            self.regs[name] = [('k', float(v)) for v in rec['value']]
        for row in program['code']:
            self.row(row)

    def src(self, s, comp):
        if s['r'].startswith('t') and s['r'] in self.program['textures']:
            return None
        reg = self.regs.get(s['r'], [('k', 0.0)] * 4)
        node = reg['xyzw'.index(s['w'][comp])]
        if s.get('a'):
            node = ('abs', node)
        if s.get('n'):
            node = neg(node)
        return node

    def row(self, row):
        op, dest, mask = row['op'], row['d'], row['m']
        reg = self.regs.setdefault(dest, [('k', 0.0)] * 4)
        if op == 'texld':
            tex = next(s['r'] for s in row['s'] if s['r'] in self.program['textures'])
            coord = row['s'][0]
            self.coords[tex] = (self.src(coord, 0), self.src(coord, 1))
            out = [('t', tex, c) for c in range(4)]
        elif op in ('dp3', 'dp4', 'dp2add'):
            n = {'dp3': 3, 'dp4': 4, 'dp2add': 2}[op]
            total = ('k', 0.0)
            for c in range(n):
                total = add(total, mul(self.src(row['s'][0], c), self.src(row['s'][1], c)))
            if op == 'dp2add':
                total = add(total, self.src(row['s'][2], 0))
            out = [total] * 4
        else:
            out = []
            for c in range(4):
                args = [self.src(s, c) for s in row['s']]
                if op == 'mov':
                    node = args[0]
                elif op == 'add':
                    node = add(args[0], args[1])
                elif op == 'sub':
                    node = add(args[0], neg(args[1]))
                elif op == 'mul':
                    node = mul(args[0], args[1])
                elif op == 'mad':
                    node = add(mul(args[0], args[1]), args[2])
                elif op == 'lrp':
                    node = lrp(args[0], args[1], args[2])
                elif op in ('min', 'max'):
                    node = (op, args[0], args[1])
                elif op == 'abs':
                    node = ('abs', args[0])
                elif op in ('rcp', 'rsq', 'exp', 'log', 'frc', 'sgn'):
                    node = ('f', op, (self.src(row['s'][0], 0) if op in ('rcp', 'rsq', 'exp', 'log') else args[0],))
                else:
                    node = ('f', op, tuple(args))
                out.append(node)
        for c in mask:
            k = 'xyzw'.index(c)
            reg[k] = ('sat', out[k]) if row.get('sat') else out[k]

    def output(self, name):
        o = self.program['outputs'].get(name)
        if not o or 'r' not in o:
            return None
        return [self.regs.get(o['r'], [('k', 0.0)] * 4)['xyzw'.index(c)] for c in o['m']]


def const(node):
    return node[0] == 'k'


def add(a, b):
    if const(a) and const(b):
        return ('k', a[1] + b[1])
    if const(a) and a[1] == 0:
        return b
    if const(b) and b[1] == 0:
        return a
    return ('add', a, b)


def mul(a, b):
    if const(a) and const(b):
        return ('k', a[1] * b[1])
    for x, y in ((a, b), (b, a)):
        if const(x) and x[1] == 0:
            return ('k', 0.0)
        if const(x) and x[1] == 1:
            return y
    return ('mul', a, b)


def neg(a):
    if const(a):
        return ('k', -a[1])
    if a[0] == 'neg':
        return a[1]
    return ('neg', a)


def lrp(w, a, b):
    if const(w) and w[1] == 1:
        return a
    if const(w) and w[1] == 0:
        return b
    return ('lrp', w, a, b)


def words(node, names):
    """A node as a formula: textures by parameter (Dirt.a), the vertex colour by channel (R, G), numbers short."""
    kind = node[0]
    if kind == 'k':
        return '%g' % round(node[1], 4)
    if kind == 'in':
        if node[1] == 'color':
            return CHANNELS[node[2]]
        if node[1] == 'uv':
            return 'uv%d.%s' % (node[2], 'uv'[node[3]] if node[3] < 2 else node[3])
        return '%s.%s' % (node[1], 'xyzw'[node[2]])
    if kind == 't':
        return '%s.%s' % (names.get(node[1], node[1]), 'rgba'[node[2]])
    if kind == 'add':
        a, b = node[1], node[2]
        if b[0] == 'neg':
            return '%s - %s' % (words(a, names), paren(b[1], names))
        if b[0] == 'k' and b[1] < 0:
            return '%s - %g' % (words(a, names), -round(b[1], 4))
        return '%s + %s' % (words(a, names), words(b, names))
    if kind == 'mul':
        step = smoothstep_of(node)
        if step is not None:
            return 'smoothstep(%s)' % words(step, names)
        a, b = node[1], node[2]
        if a[0] == 'k':
            a, b = b, a
        if b[0] == 'k':
            return '%g x %s' % (round(b[1], 4), paren(a, names))
        return '%s x %s' % (paren(a, names), paren(b, names))
    if kind == 'neg':
        return '-%s' % paren(node[1], names)
    if kind == 'sat':
        return 'saturate(%s)' % words(node[1], names)
    if kind == 'lrp':
        return 'lerp(%s, %s, %s)' % (words(node[3], names), words(node[2], names), words(node[1], names))
    if kind in ('min', 'max'):
        return '%s(%s, %s)' % (kind, words(node[1], names), words(node[2], names))
    if kind == 'abs':
        return 'abs(%s)' % words(node[1], names)
    if kind == 'f':
        return '%s(%s)' % (node[1], ', '.join(words(a, names) for a in node[2]))
    return str(node)


def factors_of(node):
    if node[0] == 'mul':
        return factors_of(node[1]) + factors_of(node[2])
    return [node]


def smoothstep_of(node):
    """s where the node is s x s x (3 - 2 s) in any order (a material's SmoothStep, as compiled), else None."""
    fs = factors_of(node)
    if len(fs) != 3:
        return None
    for k in range(3):
        s, rest = fs[k], fs[:k] + fs[k + 1:]
        if rest[0] == s and rest[1][0] == 'add' or rest[1] == s and rest[0][0] == 'add':
            other = rest[1] if rest[0] == s else rest[0]
            terms = [other[1], other[2]]
            if ('k', 3.0) in terms:
                t = terms[1] if terms[0] == ('k', 3.0) else terms[0]
                if t in (('mul', s, ('k', -2.0)), ('mul', ('k', -2.0), s)):
                    return s
    return None


def colour_textures(node):
    """The textures whose colour reaches the node other than through a lerp's weight: its layers (a texture read only
    as a weight, a mask, is none)."""
    out = set()
    stack = [node]
    while stack:
        n = stack.pop()
        if not isinstance(n, tuple) or not n:
            continue
        if isinstance(n[0], tuple):         # an operation's arguments ('f', op, args)
            stack.extend(n)
            continue
        if n[0] == 't':
            if n[2] < 3:
                out.add(n[1])
            continue
        if n[0] == 'lrp':
            stack += [n[2], n[3]]
            continue
        for a in n[1:]:
            if isinstance(a, tuple):
                stack.append(a)
    return out


def paren(node, names):
    text = words(node, names)
    return '(%s)' % text if node[0] in ('add',) else text


def channels_in(node):
    out = set()
    stack = [node]
    while stack:
        n = stack.pop()
        if not isinstance(n, tuple) or not n:
            continue
        if isinstance(n[0], tuple):
            stack.extend(n)
            continue
        if n[0] == 'in' and n[1] == 'color':
            out.add(CHANNELS[n[2]])
            continue
        for a in n[1:]:
            if isinstance(a, tuple):
                stack.append(a)
            elif isinstance(a, (list,)):
                stack.extend(a)
    # ('f', op, args) keeps its args in a tuple of nodes
    return sorted(out, key=CHANNELS.index)


def textures_in(node):
    out = set()
    stack = [node]
    while stack:
        n = stack.pop()
        if not isinstance(n, tuple) or not n:
            continue
        if isinstance(n[0], tuple):         # an operation's arguments ('f', op, args)
            stack.extend(n)
            continue
        if n[0] == 't':
            out.add(n[1])
            continue
        for a in n[1:]:
            if isinstance(a, tuple):
                stack.append(a)
    return out


def lerp_chain(node, colour_textures):
    """The colour as layers, base first: [dict(texture, weight node or None)], and the factors it is scaled by.
    A lerp's second operand is what lies under, its first what is mixed in by its weight."""
    factors = []
    while node[0] == 'mul':
        a, b = node[1], node[2]
        if textures_in(b) & colour_textures and not textures_in(a) & colour_textures:
            a, b = b, a
        if textures_in(a) & colour_textures and not textures_in(b) & colour_textures:
            factors.append(b)
            node = a
        else:
            break
    if node[0] == 'sat':
        node = node[1]
    if node[0] == 'lrp':
        w, over, under = node[1], node[2], node[3]
        below, f1 = lerp_chain(under, colour_textures)
        above, f2 = lerp_chain(over, colour_textures)
        factors += f1
        if len(above) == 1:
            return below + [dict(above[0], weight=w)], factors
        return below + [dict(texture=None, weight=w, composite=above)], factors
    if node[0] == 't' and node[1] in colour_textures:
        return [dict(texture=node[1], weight=None)], factors
    return [dict(texture=None, weight=None, expression=node)], factors


# ---------------------------------------------------------------------------------------------------- materials
def chain_of(p, mat):
    chain = [mat]
    while chain[-1] > 0 and p.cls(chain[-1]) not in ('Material', 'DecalMaterial') and len(chain) < 12:
        parent = p.own(chain[-1], 'Parent', 0)
        if not parent:
            break
        chain.append(parent)
    return chain


def param_values(p, index, key, value_key='ParameterValue'):
    out = {}
    for st in p.structs(p.own(index, key)):
        name = st.get(('ParameterName', 0), {}).get('value')
        val = st.get((value_key, 0), {}).get('value')
        if name is not None:
            out[name] = val
    return out


def parameters(p, mat):
    """The instance's texture parameters (name to texture object), scalars, vectors and switches, the master's defaults
    with each instance's values over them, and its chain's names."""
    chain = chain_of(p, mat)
    root = chain[-1]
    textures, scalars, vectors, switches = {}, {}, {}, {}
    if root > 0:
        for e in p.refs(p.own(root, 'Expressions')):
            if e <= 0:
                continue
            cls, name = p.cls(e), p.own(e, 'ParameterName')
            if name is None:
                continue
            if cls.startswith('MaterialExpressionTextureSampleParameter'):
                textures[name] = p.own(e, 'Texture', 0)
            elif cls == 'MaterialExpressionScalarParameter':
                scalars[name] = p.own(e, 'DefaultValue', 0.0)
            elif cls == 'MaterialExpressionVectorParameter':
                vectors[name] = p.own(e, 'DefaultValue')
            elif cls == 'MaterialExpressionStaticSwitchParameter':
                switches[name] = bool(p.own(e, 'DefaultValue', False))
    for c in reversed(chain[:-1]):
        if c <= 0:
            continue
        textures.update(param_values(p, c, 'TextureParameterValues'))
        scalars.update(param_values(p, c, 'ScalarParameterValues'))
        vectors.update(param_values(p, c, 'VectorParameterValues'))
        try:
            switches.update(viewer_materials.static_switches(p, c))
        except (ValueError, struct.error, FormatError):
            pass
    return dict(chain=[p.name(c) for c in chain], root=p.name(root), textures=textures, scalars=scalars,
                vectors=vectors, switches=switches)


def compiled_uvs(p, mat):
    """NumUserTexCoords of the compiled record (the nearest instance with a static permutation, else the root)."""
    for c in chain_of(p, mat):
        if c > 0 and (p.cls(c) in ('Material', 'DecalMaterial') or p.own(c, 'bHasStaticPermutationResource', False)):
            try:
                r = p.native(c)
                for _ in range(r.count()):
                    n = r.i32()
                    r.take(n if n >= 0 else -2 * n)
                r.take(r.count() * 8)
                r.i32()
                r.take(16)
                uvs = r.u32()
                return uvs if uvs <= 8 else None
            except (ValueError, struct.error, FormatError):
                return None
    return None


def newest_export(folder):
    found = [g for g in Path(folder).glob('*-map*') if (g / 'scene.json').is_file() and re.search(r'-v(\d+)-', g.name)]
    if not found:
        return None
    return max(found, key=lambda g: (int(re.search(r'-v(\d+)-', g.name).group(1)), -len(g.name)))


def cached_program(cache_folder, maps, mat):
    """(program, map, export version) from the newest export of the first map (in `maps`' order) whose scene holds
    the instance with a program, else (None, None, None)."""
    if cache_folder is None:
        return None, None, None
    for name in maps:
        folder = Path(cache_folder) / name
        export = newest_export(folder) if folder.is_dir() else None
        if export is None:
            continue
        scene = json.loads((export / 'scene.json').read_text(encoding='utf-8'))
        for rec in scene.get('materials', {}).values():
            if rec.get('name') == mat and rec.get('program'):
                return rec['program'], name, scene.get('exporterVersion')
    return None, None, None


def sliced_program(p, mat, cache, params):
    how, base, switches, owner = material_programs.shader_key(p, mat)
    kind, smap = material_programs.match(cache, base, switches)
    if smap is None:
        raise shader_slice.Refused('unmatched', 'no shader map')
    values = {'vectors': {k: v for k, v in params['vectors'].items() if v is not None},
              'scalars': {k: v for k, v in params['scalars'].items() if isinstance(v, float)}}
    prog = shader_slice.slice_material(cache, smap, values)
    prog['map'] = dict(base=smap.base_id, switches=[[n, v] for n, v, _ in smap.switches], matched=kind, by=how)
    return prog, owner


def texture_names(p, mat, prog, params):
    """{program texture key: the texture object's name} by parameter (the instance's values over the master's
    defaults), else by the resource's list."""
    owner = material_programs.shader_key(p, mat)[3]
    defaults = viewer_materials.resource_textures(p, owner)
    out = {}
    for key, t in prog['textures'].items():
        if t.get('engine'):
            continue
        src = params['textures'].get(t.get('parameter')) if t.get('parameter') else None
        if not (isinstance(src, int) and src) and t.get('index') is not None and t['index'] < len(defaults):
            src = defaults[t['index']]
        out[key] = (p.name(src), src) if isinstance(src, int) and src else (None, None)
    return out


# ---------------------------------------------------------------------------------------------------- numbers
def inputs_for(colours, n_uv):
    """shader_eval inputs: each colour (k, 4) against a grid of n_uv by n_uv UVs."""
    g = (np.arange(n_uv) + 0.5) / n_uv
    u, v = np.meshgrid(g, g)
    uv = np.stack([u.ravel(), v.ravel()], 1)
    k = len(colours)
    m = len(uv)
    out = {'uv%d' % c: np.tile(uv, (k, 1)) for c in range(4)}
    out['color'] = np.repeat(np.asarray(colours, float), m, axis=0)
    n = k * m
    out['cameraVector'] = np.tile([0.0, 0.0, 1.0], (n, 1))
    out['worldPosition'] = np.tile([0.0, 0.0, -600.0, 1.0], (n, 1))
    for name, axis in (('worldTangent', [1.0, 0, 0]), ('worldBinormal', [0, 1.0, 0]), ('worldNormal', [0, 0, 1.0])):
        out[name] = np.tile(axis, (n, 1))
    return out, m


def sampler(pixels, rgb=None):
    h, w = pixels.shape[:2]

    def sample(uv):
        x = (np.floor(uv[:, 0] * w).astype(np.int64)) % w
        y = (np.floor(uv[:, 1] * h).astype(np.int64)) % h
        px = pixels[y, x].copy()
        if rgb is not None:
            px[:, :3] = rgb
        return px
    return sample


def run_diffuse(prog, colours, pixels, override=None, chunk=150):
    """The mean diffuse (luminance of its first three components) for each colour over the UV grid; `override`
    {texture key: rgb value} sets those textures' colour (their alpha kept)."""
    override = override or {}
    out = []
    for s in range(0, len(colours), chunk):
        part = colours[s:s + chunk]
        inputs, m = inputs_for(part, UV_GRID)
        textures = {k: sampler(px, override.get(k)) for k, px in pixels.items()}
        d = shader_eval.run(prog, inputs, textures)['diffuse']
        lum = d[:, :3] @ np.array([0.2126, 0.7152, 0.0722]) if d.shape[1] >= 3 else d[:, 0]
        out.append(lum.reshape(len(part), m).mean(1))
    return np.concatenate(out) if out else np.zeros(0)


def layer_shares(prog, colours, pixels, layers):
    """Each layer's share of the colour at each vertex colour: its texture's colour at 1 and the other layers' at 0,
    over all layers at 1 (alphas as they are)."""
    ones = {k: 1.0 for k in layers}
    total = run_diffuse(prog, colours, pixels, ones)
    shares = {}
    for k in layers:
        one = {q: (1.0 if q == k else 0.0) for q in layers}
        shares[k] = run_diffuse(prog, colours, pixels, one) / np.maximum(total, 1e-9)
    return shares


def slope_range(by_band_area):
    """The slopes (degrees) between which the middle 80% of an area lies, from its area by band (overhang as 90 to
    180), linearly within a band."""
    edges = list(SLOPE_BANDS[:-1]) + [180]
    areas = np.array([by_band_area.get(b, 0.0) for b in BAND_NAMES])
    total = areas.sum()
    if total <= 0:
        return None
    cum = np.concatenate([[0], np.cumsum(areas)]) / total

    def at(q):
        k = int(np.searchsorted(cum, q, side='right')) - 1
        k = min(max(k, 0), len(areas) - 1)
        span = cum[k + 1] - cum[k]
        f = (q - cum[k]) / span if span > 0 else 0
        return round(float(edges[k] + f * (edges[k + 1] - edges[k])), 1)
    return [at(0.1), at(0.5), at(0.9)]


def srgb8(linear):
    c = np.clip(np.asarray(linear, dtype=np.float64), 0, 1)
    return [int(round(255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))) for v in c]


# ---------------------------------------------------------------------------------------------------- one instance
def vertex_shares(prog, pixels, keys, mesh_uses, mat):
    """({layer key: share a vertex}, slope band a vertex, area a vertex) over the meshes that draw the instance
    (mesh_uses: [(package, mesh index, placings, light shape)]), each vertex's UVs and colours as the mesh gives them,
    its area times the mesh's placings (at scale 1: a mask lies on the UVs, which no scale moves)."""
    out = {k: [] for k in keys}
    bands, areas = [], []
    for p, mi, count, shape, uvs in mesh_uses:
        sel = np.zeros(len(shape['pos']), bool)
        for slot, name in shape['materials'].items():
            if name in (mat, None):
                sel |= shape['vslot'] == slot
        if not sel.any():
            sel[:] = True
        n = int(sel.sum())
        inputs = {'uv%d' % c: (uvs[c][sel] if c < len(uvs) else np.zeros((n, 2))) for c in range(4)}
        colours = (shape['colours'][sel].astype(float) / 255.0 if shape['colours'] is not None else np.ones((n, 4)))
        inputs['color'] = colours
        inputs['cameraVector'] = np.tile([0.0, 0.0, 1.0], (n, 1))
        inputs['worldPosition'] = np.tile([0.0, 0.0, -600.0, 1.0], (n, 1))
        for name, axis in (('worldTangent', [1.0, 0, 0]), ('worldBinormal', [0, 1.0, 0]),
                           ('worldNormal', [0, 0, 1.0])):
            inputs[name] = np.tile(axis, (n, 1))

        def lum(override):
            textures = {k: sampler(px, override.get(k)) for k, px in pixels.items()}
            d = shader_eval.run(prog, inputs, textures)['diffuse']
            return d[:, :3] @ np.array([0.2126, 0.7152, 0.0722])
        total = lum({k: 1.0 for k in keys})
        for k in keys:
            out[k].append(lum({q: (1.0 if q == k else 0.0) for q in keys}) / np.maximum(total, 1e-9))
        slope = np.degrees(np.arccos(np.clip(shape['vnormal'][sel, 2], -1, 1)))
        bands.append(np.digitize(slope, SLOPE_BANDS[1:-1]))
        areas.append(shape['varea'][sel] * count)
    if not areas:
        return {k: np.zeros(0) for k in keys}, np.zeros(0, int), np.zeros(0)
    return {k: np.concatenate(v) for k, v in out.items()}, np.concatenate(bands), np.concatenate(areas)


def instance_record(mat, p, cache, cache_folder, maps, observed, small_texture, mesh_uses=None):
    index = p.by_name.get(mat)
    if not index:
        raise KeyError('%s is not in %s' % (mat, p.path.name))
    params = parameters(p, index)
    prog, from_map, version = cached_program(cache_folder, maps, mat)
    if prog is not None:
        source = 'the likeness export of %s (export %s)' % (from_map, version)
        prog = json.loads(json.dumps(prog))
    else:
        prog, _ = sliced_program(p, index, cache, params)
        source = 'sliced from the install (%s)' % p.path.stem
    names = texture_names(p, index, prog, params)
    pixels, means, alpha, unread = {}, {}, {}, []
    for key, (tname, tindex) in names.items():
        px = small_texture(p, tindex) if tindex and tindex > 0 else None
        if px is None and tname:
            px = elsewhere_texture(tname, small_texture)
        if px is None:
            # a texture no package here holds: mid grey, so that neither a mask nor a layer reads as all or nothing
            px = np.full((4, 4, 4), 0.5)
            unread.append(tname or key)
        pixels[key] = px
        means[key] = srgb8(px[..., :3].reshape(-1, 3).mean(0))
        alpha[key] = round(float(px[..., 3].mean()), 3)
    param_of = {k: (t.get('parameter') or '#%s' % t.get('index')) for k, t in prog['textures'].items()}
    sym = Symbolic(prog)
    diffuse = sym.output('diffuse')
    # the layers: the textures whose colour reaches the diffuse other than through a lerp's weight
    colour_keys = set().union(*(colour_textures(n) for n in diffuse[:3])) if diffuse else set()
    # and the numbers' check: each texture's colour at 0 and at 1 moves the colour (where its weight lets it)
    probe = np.array([[1, 1, 1, 1], [0.5, 0.5, 0.5, 0.5], [0, 0, 0, 0], [1, 0, 0, 1], [0, 1, 0, 1]], float)
    moved = set()
    if diffuse:
        for key in pixels:
            lo = run_diffuse(prog, probe, pixels, {key: 0.0})
            hi = run_diffuse(prog, probe, pixels, {key: 1.0})
            if np.abs(hi - lo).max() > 1e-4:
                moved.add(key)
    chain, factors = lerp_chain(diffuse[0], colour_keys) if diffuse else ([], [])
    # a lerp whose upper operand is itself a chain (the cliff kit's mask: a grass-over-dirt pair over rock) is laid
    # out flat: its first layer comes in by the outer weight, each later one by the outer weight times its own
    flat = []
    for item in chain:
        if item.get('composite'):
            for c in item['composite']:
                w = item['weight'] if c.get('weight') is None else mul(item['weight'], c['weight'])
                flat.append(dict(c, weight=w, within=True))
        else:
            flat.append(item)
    layers = []
    for k, item in enumerate(flat):
        key = item.get('texture')
        rec = dict(layer=param_of.get(key) if key else None, texture=names.get(key, (None,))[0] if key else None,
                   key=key)
        if key:
            rec['meanColour'] = means[key]
            rec['alphaMean'] = alpha[key]
            cx, cy = sym.coords.get(key, (None, None))
            rec['uv'] = words(cx, param_of).replace('.u', '') if cx is not None else None
        if item.get('weight') is None:
            rec['role'] = 'base' if k == 0 else 'whole'
            rec['mix'] = 'none'
        else:
            w = item['weight']
            rec['role'] = 'over'
            rec['weight'] = words(w, param_of)
            rec['channels'] = channels_in(w)
            rec['weightTextures'] = sorted(param_of.get(t, t) for t in textures_in(w))
            rec['weightUV'] = {param_of.get(t, t): words(sym.coords[t][0], param_of).replace('.u', '').replace('.v', '')
                               for t in textures_in(w) if sym.coords.get(t, (None,))[0] is not None}
            rec['mix'] = ('vertex colour' if rec['channels'] and not rec['weightTextures'] else
                          'vertex colour and texture' if rec['channels'] else 'texture mask')
        if item.get('expression') is not None:
            rec['expression'] = words(item['expression'], param_of)
        layers.append(rec)
    keys = [l['key'] for l in layers if l.get('key')]
    # the direction each channel moves its layer: from a mid colour, the channel at 0 and at 1
    for rec in layers:
        if not rec.get('channels'):
            continue
        rec['direction'] = {}
        for ch in rec['channels']:
            c = CHANNELS.index(ch)
            lo = np.full((1, 4), 0.75)
            hi = np.full((1, 4), 0.75)
            lo[0, c], hi[0, c] = 0.0, 1.0
            s_lo = layer_shares(prog, lo, pixels, keys)[rec['key']][0]
            s_hi = layer_shares(prog, hi, pixels, keys)[rec['key']][0]
            rec['direction'][ch] = ('more %s, more of it' % ch if s_hi > s_lo + 1e-3 else
                                    'more %s, less of it' % ch if s_hi < s_lo - 1e-3 else 'no change')
            rec.setdefault('shareAt', {})[ch] = [round(float(s_lo), 3), round(float(s_hi), 3)]
    # what white draws
    white = layer_shares(prog, np.ones((1, 4)), pixels, keys) if keys else {}
    for rec in layers:
        if rec.get('key') in white:
            rec['whiteShare'] = round(float(white[rec['key']][0]), 3)
    # the slopes each layer is found on: a layer mixed by the vertex colour from the A7 audit's histogram (the
    # textures' alpha averaged over a grid of UVs); a layer mixed by a mask texture, whose mask lies on the mesh's own
    # UVs, from every vertex of the pieces that draw it, the mask read at the vertex's UVs
    slopes = {}
    masked = any(l.get('mix') == 'texture mask' for l in layers)
    shares = None
    if masked and mesh_uses:
        shares, band, area = vertex_shares(prog, pixels, keys, mesh_uses, mat)
    elif observed and observed.get('histogram') and keys:
        hist = np.array(observed['histogram'], float)
        colours = hist[:, 1:5] / 8.0
        area = hist[:, 5]
        band = hist[:, 0].astype(int)
        shares = layer_shares(prog, colours, pixels, keys)
    if shares is not None and len(area):
        for rec in layers:
            if not rec.get('key'):
                continue
            s = shares[rec['key']]
            by_band = {}
            by_band_area = {}
            for b, name in enumerate(BAND_NAMES):
                sel = band == b
                if area[sel].sum() > 0:
                    by_band[name] = round(float((s[sel] * area[sel]).sum() / area[sel].sum()), 3)
                    by_band_area[name] = float((s[sel] * area[sel]).sum())
            rng = slope_range(by_band_area)
            slopes[rec['layer']] = dict(shareByBand=by_band, range=[rng[0], rng[2]] if rng else None,
                                        median=rng[1] if rng else None,
                                        share=round(float((s * area).sum() / area.sum()), 3))
    sampled = sorted({param_of[k] for k in prog['textures'] if not prog['textures'][k].get('engine')})
    colour_params = {name for name, t in params['textures'].items()
                     if t and not NOT_COLOUR.search(name) and not NOT_COLOUR.search(p.name(t).rsplit('.', 1)[-1])}
    named_not_drawn = [dict(layer=name, texture=p.name(params['textures'][name]))
                       for name in sorted(colour_params - set(sampled))]
    uv_read = sorted({s['channel'] for srcs in prog['inputs'].values() for s in srcs if s and s.get('kind') == 'uv'})
    mixes = {l.get('mix') for l in layers}
    mix = ('vertex colour' if mixes & {'vertex colour', 'vertex colour and texture'} else
           'texture mask' if 'texture mask' in mixes else 'none')
    return dict(
        material=mat, master=params['root'], chain=params['chain'], mix=mix,
        texturesUnread=unread, probeMoved=sorted(param_of[k] for k in moved),
        layersFromFormula=sorted(param_of[k] for k in colour_keys),
        switches=params['switches'], shaderMap=prog.get('map'), program=source,
        colourForm=prog.get('ends', {}).get('diffuse'),
        textures={name: (p.name(t) if t else None) for name, t in sorted(params['textures'].items())},
        sampled=sampled, layers=layers, factors=[words(f, param_of) for f in factors],
        namedNotDrawn=named_not_drawn, slopes=slopes,
        uvRead=uv_read, uvChannels=(max(uv_read) + 1) if uv_read else 0, numUserTexCoords=compiled_uvs(p, index),
        readFrom=p.path.stem, programInputs=sorted({s['kind'] for srcs in prog['inputs'].values() for s in srcs if s}),
        vertexColour=any(s and s.get('kind') == 'color' for srcs in prog['inputs'].values() for s in srcs))


_ELSEWHERE = {}


def elsewhere_texture(name, small_texture):
    """A texture a map imports (a startup package's: the cliff kit's DifferenceClouds), read from the install's
    Startup.upk when it holds it."""
    import settings
    if 'startup' not in _ELSEWHERE:
        try:
            game, _ = settings.game_install(settings.load_settings())
            _ELSEWHERE['startup'] = Package(Path(settings.game_cooked(game)) / 'Startup.upk')
        except (OSError, ValueError, FormatError, struct.error):
            _ELSEWHERE['startup'] = None
    p = _ELSEWHERE['startup']
    if p is None:
        return None
    index = p.by_name.get(name)
    return small_texture(p, index) if index and index > 0 else None


def catalogue_record(rec, observed):
    """The paint catalogue's record of an instance (tools/bake/looks/paint.json)."""
    layers = []
    for l in rec['layers']:
        out = dict(layer=l['layer'], texture=l['texture'], role=l['role'], mix=l.get('mix'))
        if l.get('weight'):
            out['weight'] = l['weight']
        if l.get('channels'):
            out['channels'] = l['channels']
            out['direction'] = l.get('direction')
        if l.get('weightTextures'):
            out['weightTextures'] = l['weightTextures']
            out['weightUV'] = l.get('weightUV')
        if l.get('uv'):
            out['uv'] = l['uv']
        out['meanColour'] = l.get('meanColour')
        out['whiteShare'] = l.get('whiteShare')
        slope = rec['slopes'].get(l['layer'])
        if slope:
            out['slopes'] = dict(range=slope['range'], median=slope['median'], share=slope['share'],
                                 byBand=slope['shareByBand'])
        layers.append(out)
    obs = observed or {}
    return dict(
        material=rec['material'], master=rec['master'], switches=rec['switches'], mix=rec['mix'],
        shaderMap=dict(base=(rec.get('shaderMap') or {}).get('base'), switches=(rec.get('shaderMap') or {}).get('switches'),
                       matched=(rec.get('shaderMap') or {}).get('matched')),
        program=rec['program'], vertexColour=rec['vertexColour'], sampled=rec['sampled'], layers=layers,
        namedNotDrawn=rec['namedNotDrawn'], uvChannels=rec['uvChannels'], numUserTexCoords=rec['numUserTexCoords'],
        readFrom=dict(maps=obs.get('maps'), pieces=obs.get('pieces'), placings=obs.get('placings'),
                      painted=obs.get('painted'), stream=obs.get('stream'), white=obs.get('white')))


def dump(value, depth=0, open_to=3):
    if depth >= open_to or not isinstance(value, (dict, list)) or not value:
        return json.dumps(value, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    pad, inner = ' ' * depth, ' ' * (depth + 1)
    if isinstance(value, dict):
        rows = ['%s%s: %s' % (inner, json.dumps(k), dump(v, depth + 1, open_to)) for k, v in value.items()]
        return '{\n%s\n%s}' % (',\n'.join(rows), pad)
    return '[\n%s\n%s]' % (',\n'.join(inner + dump(v, depth + 1, open_to) for v in value), pad)


def extra_observed(hg, mat, maps_hint):
    """The extra instance's paint histogram, read the A7 way from the placings of its map that draw it."""
    import library
    import settings
    game, _ = settings.game_install(settings.load_settings())
    paths = {n: Path(path) for n, role, path in library.donors(game) if role == 'base'}
    agg = dict(histogram=Counter(), placings=0, painted=0, stream=0, white=0, pieces=Counter(), maps=Counter())
    for name in maps_hint:
        if name not in paths:
            continue
        p = Package(paths[name])
        import native_copy
        import lightmap_texels
        for a in native_copy.level_actors(p):
            if a <= 0:
                continue
            for c in hg.components(p, a):
                mi = p.effective(c, 'StaticMesh', 0)
                if mi <= 0 or p.cls(mi) != 'StaticMesh':
                    continue
                overrides = p.refs(p.effective(c, 'Materials')) if p.effective(c, 'Materials') else []
                try:
                    m = lightmap_texels.world_matrix(p, c)
                except (ValueError, KeyError, IndexError):
                    continue
                shape = None
                for slot in range(max(len(overrides), 8)):
                    ref = overrides[slot] if slot < len(overrides) and overrides[slot] else 0
                    if ref and p.name(ref) != mat:
                        continue
                    if shape is None:
                        try:
                            shape = light_shape(hg, p, mi, hg.scale_of(m))
                        except (ValueError, KeyError, IndexError, FormatError, struct.error):
                            shape = False
                    if not shape:
                        break
                    base = shape['materials'].get(slot)
                    if (p.name(ref) if ref else base) != mat:
                        continue
                    painted = material_programs.painted_colours(p, c, len(shape['pos']))
                    if painted is not None:
                        cols = np.frombuffer(painted, np.uint8).reshape(-1, 4)
                        agg['painted'] += 1
                    elif shape['colours'] is not None:
                        cols = shape['colours']
                        agg['stream'] += 1
                    else:
                        cols = np.full((len(shape['pos']), 4), 255, np.uint8)
                        agg['white'] += 1
                    R = m[:3, :3] / np.array(shape['scale'])[None, :]
                    vslope = hg.slope_deg((shape['vnormal'] @ R.T)[:, 2])
                    sel = shape['vslot'] == slot
                    _, hist = hg.paint_bins(cols[sel], vslope[sel], shape['varea'][sel])
                    agg['histogram'].update(hist)
                    agg['placings'] += 1
                    agg['pieces'][p.name(mi).rsplit('.', 1)[-1]] += 1
                    agg['maps'][name] += 1
    return dict(histogram=[list(k) + [round(v, 1)] for k, v in sorted(agg['histogram'].items())],
                placings=agg['placings'], painted=agg['painted'], stream=agg['stream'], white=agg['white'],
                pieces=dict(agg['pieces'].most_common()), maps=dict(agg['maps'].most_common()))


def light_shape(hg, p, mi, scale):
    """A mesh's vertex arrays for its paint (no height field): positions, normals, slots, colours."""
    from mesh import read_mesh
    m = read_mesh(p, mi)
    swap = [0, 2, 1]
    pos = np.array(m['positions'], float).reshape(-1, 3)[:, swap] * np.array(scale)
    tris = np.array(m['indices'], np.int64).reshape(-1, 3)
    normal, area = hg.face_normals(pos, tris, float(np.prod(np.sign(scale))) < 0)
    vn = np.zeros_like(pos)
    va = np.zeros(len(pos))
    slot = np.full(len(tris), -1)
    mats = {}
    for s in m['sections']:
        slot[s['first'] // 3:(s['first'] + s['count']) // 3] = s['slot']
        mats[s['slot']] = p.name(s['material']) if s['material'] else None
    vslot = np.full(len(pos), -1)
    for k in range(3):
        np.add.at(vn, tris[:, k], normal * area[:, None])
        np.add.at(va, tris[:, k], area / 3)
        vslot[tris[:, k]] = slot
    colours = (np.round(np.array(m['colors'], float).reshape(-1, 4) * 255).astype(np.uint8) if m['colors'] else None)
    return dict(pos=pos, vnormal=vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None], varea=va, vslot=vslot,
                colours=colours, materials=mats, scale=list(scale),
                uvs=[np.array(u, float).reshape(-1, 2) for u in m['uvs']])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--high-ground', type=Path, default=DEFAULT_HG, help='the A7 audit\'s JSON')
    ap.add_argument('--extra', nargs='*', default=EXTRA, help='more instances, with --extra-maps')
    ap.add_argument('--extra-maps', nargs='*', default=['COverseer_TheBarrens'])
    ap.add_argument('--output', type=Path)
    ap.add_argument('--catalogue', type=Path, help='write the paint catalogue here (tools/bake/looks/paint.json)')
    args = ap.parse_args()
    import library
    import settings
    sys.path.insert(0, str(ROOT / 'tools' / 'upk'))
    audit_shaders = load_module(ROOT / 'tools' / 'upk' / 'audit_shaders.py', 'audit_shaders')
    hg = load_module(HERE / 'made-shells-high-ground.py', 'made_shells_high_ground')
    t0 = time.time()
    data = json.loads(args.high_ground.read_text(encoding='utf-8'))
    game, _ = settings.game_install(settings.load_settings())
    if game is None:
        raise SystemExit('the game install is not set (python tools/viewer/viewer.py settings)')
    paths = {n: Path(path) for n, role, path in library.donors(game) if role == 'base'}
    cache_folder = settings.configured('cache')
    cooked = settings.game_cooked(game)
    kept = Path(cache_folder) if cache_folder and any(Path(cache_folder).glob('shader-cache-*.bin')) else None
    cache = shader_cache.open_cache(Path(cooked) / shader_cache.FILE_NAME, keep=kept)
    observed = dict(data['paint'])
    for mat in args.extra or []:
        if mat not in observed:
            observed[mat] = extra_observed(hg, mat, args.extra_maps)
    records, errors, packages = {}, {}, {}
    full = {m['mesh'].rsplit('.', 1)[-1]: m['mesh'] for m in data['meshes'].values()}
    shapes = {}

    def uses_of(mat):
        """[(package, mesh index, placings, light shape, UVs)] of the meshes whose placings draw the instance."""
        short = mat.rsplit('.', 1)[-1]
        count, where = Counter(), {}
        for r in data['placings']:
            if short in r['materials'] and r['mesh'] in full:
                count[full[r['mesh']]] += 1
                where.setdefault(full[r['mesh']], r['map'])
        out = []
        for mesh, n in count.items():
            name = where[mesh]
            if name not in paths:
                continue
            if name not in packages:
                packages[name] = Package(paths[name])
            q = packages[name]
            mi = q.by_name.get(mesh)
            if not mi:
                continue
            if mesh not in shapes:
                shapes[mesh] = light_shape(hg, q, mi, [1.0, 1.0, 1.0])
            out.append((q, mi, n, shapes[mesh], shapes[mesh]['uvs']))
        return out
    for mat, obs in sorted(observed.items()):
        maps = list(obs.get('maps') or {}) or args.extra_maps
        name = next((m for m in maps if m in paths), None)
        if name is None:
            errors[mat] = 'no base map places it'
            continue
        try:
            if name not in packages:
                packages[name] = Package(paths[name])
            records[mat] = instance_record(mat, packages[name], cache, cache_folder, maps, obs,
                                           audit_shaders.small_texture, uses_of(mat))
        except (shader_slice.Refused, ValueError, KeyError, FormatError, struct.error) as err:
            errors[mat] = '%s: %s' % (type(err).__name__, err)
        print('%-62s %s' % (mat, 'ok' if mat in records else errors[mat]), flush=True)
    result = dict(
        scope='Read-only: the material instances the high-ground pieces draw with (%s) and %s; programs from the '
              "editor's cache of exports or sliced from the install's shader cache; nothing written to the game"
              % (args.high_ground.name, ', '.join(args.extra or []) or 'no others'),
        seconds=round(time.time() - t0, 1), instances=records, errors=errors)
    for mat, rec in records.items():
        order = ' then '.join('%s%s' % (l['layer'], (' by %s' % '+'.join(l['channels'])) if l.get('channels') else '')
                              for l in rec['layers'])
        print('  %s: %s; not drawn: %s' % (mat.rsplit('.', 1)[-1], order,
                                           ', '.join(n['layer'] for n in rec['namedNotDrawn']) or 'none'))
    if args.output:
        args.output.write_text(dump(result) + '\n', encoding='utf-8', newline='\n')
        print('written', args.output)
    if args.catalogue:
        cat = dict(
            about='The paint catalogue (made shells plan, section 5, audit A8): for each material instance the game\'s '
                  'high ground draws with, the layers its compiled shader draws, base first, each later one mixed '
                  'in over what lies under it by its weight, which names the painted vertex colour\'s channel that '
                  'brings it and the way the channel moves it; the colour textures its parameters name and its '
                  'shader never samples (namedNotDrawn); the slopes each layer is found on, on the game\'s own pieces '
                  '(range: the middle 80% of its share of the area, in degrees; byBand: its mean share in each slope '
                  'band, overhang past 90); what white (no colours) draws (whiteShare); the UV channels its program '
                  'reads (uvChannels) and its compiled record\'s NumUserTexCoords; the maps and pieces it was read '
                  'from. A layer is named by its texture parameter and the texture this instance gives it: the '
                  'names can mislead (RocksRiver_VertPaint gives Grass a mud texture). Written by `python -B '
                  'research/evidence/made-shells-paint.py --catalogue tools/bake/looks/paint.json`; read by no tool '
                  'yet (the ground role\'s paint, stage S6).',
            built='<game>: %d instances from the high-ground audit of %s' % (len(records), args.high_ground.name),
            instances=[catalogue_record(rec, observed.get(mat)) for mat, rec in sorted(records.items())])
        args.catalogue.write_text(dump(cat, open_to=4) + '\n', encoding='utf-8', newline='\n')
        print('written', args.catalogue)


if __name__ == '__main__':
    main()
