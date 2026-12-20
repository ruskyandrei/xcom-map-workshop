"""The material index's rows (the asset library plan 4.1, audits A1 and A2): the package records material_scan.py
writes merged into one entry a material path, ranked, measured and judged. Pure: material_index.py hands it the
records, the shader cache's answers and the catalogues.

  build(records, shaders, inputs, catalogue, install)   the index (material_index.py's index.json)
  entry_words(entry)                                    the words a search matches an entry by

What an entry says, and how it is worked out:

- **holders**: the maps that hold the path as an export, game maps first, then by the bytes a copy brings (the
  closure's), then by name. A map that only imports the path is no holder (`importers` counts them).
- **variants**: holders whose records differ (another parent, switches, parameters, textures, physical material or
  compiled list: T-31's exceptions) are listed in `differing` with what differs and are never the source. The entry's
  own record is the variant most game maps hold. A map of the library of imported maps never replaces a game map's
  record: where only imported maps hold a path the entry says so (`imported`), and an imported map whose record of
  a game path differs is a differing variant.
- **shader** (A1): the shader map the material draws with in the install's shader cache (material_programs' rule,
  through material_facts.matched_map) and its vertex factories. One factory, FLocalVertexFactory, draws plain and
  fracturing meshes alike (F-430), so what a made wall needs of a material is that map, not a usage flag.
- **support** for a plain and a fracturing piece: `played` or `failed` where a game run tried the base, its
  permutation and that kind of mesh (RUNS, the support table's game runs); `incompatible` where the install has no
  shader map for it or the map has no FLocalVertexFactory (the game would draw its default material: confirmed);
  `measured` where its shaders are there and the game's own maps draw it on that kind of piece; `untested` where its
  shaders are there and no map of the game draws it so; `unknown` where that could not be read (its root is held by
  no map read, or the shader cache could not be read). Each with its reason in words.
- **repeat** and **tiling** (A2): the world units one repeat spans along u and v, the median over its uses weighted
  by area and count, with `spread` (the 10th and 90th percentile over the median); from the band catalogue
  (tools/bake/looks/bands.json) where it measured the material. `tiling` is `tiles` (its uses run past one repeat
  and agree on it), `bands` (a trim strip: tiles along its run only, the band catalogue's), `once` (each piece's
  coordinates lie within one repeat: an unwrapped prop or a sheet of parts), `ambiguous` (the uses disagree, or some
  tile and some do not) or `unknown` (no use was read), with the reason.
- **paint**: the colour its uses mostly paint (bytes as stored: B, G, R, A) and the share of their area it holds;
  **twin**: what a fracturing piece draws in its place once broken, where the game's maps give it one.
- **tags**: the settings the looks catalogues give the looks that use it, then the settings its name suggests
  (ground_measure's and slab_catalogue's word lists); **catalogue**: how many wall, slab and ground looks use it,
  whether the band and paint catalogues measured it.
- **restrictions**: what limits it on this install, each {code, words}: `imported`, `variants`, `root-not-held`,
  `no-shaders`, `level` (a map's own instance under its level, made for one placed piece: listed, as the audits
  count it, but no material to copy), `refused` (a copy can't be brought).
- **counts** are of the game's maps' materials (`game`, `roots`, `instances`, `ownPermutation`, `levelOwn`, `tiles`),
  with `imported` the paths only imported maps hold and `unheld` those only imported by maps.
"""
from collections import Counter, defaultdict
import json

import material_facts as facts

# The support table's game runs (research/evidence/asset-library-support.md): (base, permutation, mesh kind) ->
# (status, evidence, words, the installs it was played on: settings.game_kind's). A row is added here in the commit
# that adds it there (test_material_index holds them). On another install the run is named, not taken as played.
RUNS = {('PROP_Objects', 'none', 'plain'): ('played', 'EXP-146', 'a game run drew a copy of a PROP_Objects instance '
                                                                 'with no permutation on a plain mesh', ('lwr',))}
KINDS = ('plain', 'fracturing')
LOCAL = 'FLocalVertexFactory'
# what makes two holders' records of a path the same material
CONTENT = ('cls', 'parent', 'textures', 'scalars', 'vectors', 'permutation', 'phys', 'resource', 'compiled', 'BlendMode',
           'LightingModel', 'TwoSided', 'OpacityMaskClipValue')
ONCE = 1.05         # a section whose coordinates span no more than this many repeats (both ways) lies within one
TILES = 1.25        # one whose coordinates span more than this (either way) runs past one repeat
EVEN = 2.0          # uses agree on a repeat when the 90th percentile is within this of the 10th
SHARE = 0.5         # ... and when at least this share of the area runs past one repeat
MESHES_LISTED = 6   # the meshes an entry names, most used first
LEVEL_OWN = 'TheWorld.'     # a path under a map's own level: an instance made for one placed piece


def _content(rec):
    return json.dumps({k: rec.get(k) for k in CONTENT}, sort_keys=True, default=str)


def _differs(a, b):
    return [k for k in CONTENT if json.dumps(a.get(k), sort_keys=True, default=str)
            != json.dumps(b.get(k), sort_keys=True, default=str)]


def short(path):
    return str(path).rsplit('.', 1)[-1]


def _quantiles(values, weights, qs):
    pairs = sorted((v, w) for v, w in zip(values, weights) if v is not None and w > 0)
    if not pairs:
        return [None] * len(qs)
    total = sum(w for _, w in pairs)
    out = []
    for q in qs:
        acc = 0.0
        for v, w in pairs:
            acc += w
            if acc >= q * total:
                out.append(v)
                break
        else:
            out.append(pairs[-1][0])
    return out


# ---------------------------------------------------------------------------------------------------- the index
def build(records, shaders, inputs, catalogue, install, digest=None):
    """The index of the package `records` (material_scan's, the current donors' only): dict(version, install,
    inputs, packages, failed, counts, materials [entry], unheld [{path, importers}], textures {digest: where it is}).
    `shaders(materials, path)` gives a material's shader facts (dict(match, map, factories)) from the records of its
    package, or None where they can't be read; `inputs` the versions of what the entries are made from (the shader
    cache, the texture caches: dict(shaderCache, caches {name: identity})); `catalogue` the catalogues' facts by
    material (catalogue_facts); `install` dict(kind, label); `digest(package record, texture path)` a texture's
    export digest."""
    from material_scan import MATERIAL_INDEX_VERSION
    packages, failed, held, importers = [], [], defaultdict(list), Counter()
    for r in sorted(records, key=lambda r: r['package'].lower()):
        row = dict(package=r['package'], role=r['role'], sha256=r['sha256'], size=r['size'], mtime=r['mtime'],
                   materials=len(r.get('materials') or {}), **({'imported': True} if r.get('imported') else {}))
        if r.get('error'):
            row['error'] = r['error']
            failed.append(dict(package=r['package'], error=r['error'], **({'imported': True} if r.get('imported') else {})))
        packages.append(row)
        for path, rec in (r.get('materials') or {}).items():
            held[path].append((r, rec))
        for path in r.get('imports') or {}:
            importers[path] += 1
    textures = {}
    entries = [entry(path, held[path], importers[path], shaders, catalogue, digest, textures, (install or {}).get('kind'))
               for path in sorted(held, key=str.lower)]
    unheld = [dict(path=p, importers=n) for p, n in sorted(importers.items()) if p not in held]
    game = [e for e in entries if not e.get('imported')]
    counts = dict(materials=len(entries), game=len(game), imported=len(entries) - len(game),
                  roots=len({e['root'] for e in game}),
                  instances=sum(1 for e in game if e['cls'] == 'MaterialInstanceConstant'),
                  ownPermutation=sum(1 for e in game if e['permutation'] == 'own'),
                  levelOwn=sum(1 for e in game if e['path'].startswith(LEVEL_OWN)),
                  tiles=sum(1 for e in game if e['tiling']['kind'] == 'tiles'), unheld=len(unheld))
    return dict(version=MATERIAL_INDEX_VERSION, install=install, inputs=inputs, packages=packages, failed=failed,
                counts=counts, materials=entries, unheld=unheld, textures=textures)


def entry(path, holders, importers, shaders, catalogue, digest, textures, kind=None):
    """The index's entry of `path` from its `holders` [(package record, its material record)], on an install of
    `kind` (settings.game_kind's)."""
    groups = defaultdict(list)
    for r, rec in holders:
        groups[_content(rec)].append((r, rec))
    ranked = {key: sorted(members, key=_rank) for key, members in groups.items()}

    def choice(key):
        members = ranked[key]
        game = [m for m in members if not m[0].get('imported')]
        return (-len(game), -len(members), _rank(members[0]))
    main = min(ranked, key=choice)
    members = ranked[main]
    source, rec = members[0]
    only_imported = all(m[0].get('imported') for m in members)
    out = dict(path=path, name=short(path), cls=rec['cls'])
    out['holders'] = [_holder(r, m) for r, m in members]
    out['differing'] = [dict(packages=[m[0]['package'] for m in ms], differs=_differs(rec, ms[0][1]),
                             **({'imported': True} if all(m[0].get('imported') for m in ms) else {}))
                        for key, ms in sorted(ranked.items(), key=lambda kv: kv[1][0][0]['package'].lower())
                        if key != main]
    if only_imported:
        out['imported'] = True
    out['importers'] = importers
    materials = source.get('materials') or {}
    links = facts.chain(materials, path)
    root = links[-1]
    root_rec = materials.get(root) if materials.get(root, {}).get('cls') == 'Material' else None
    out.update(root=root, chain=links, rootHeld=root_rec is not None)
    if root_rec is not None:
        out.update(blend=root_rec.get('BlendMode') or 'BLEND_Opaque', lighting=root_rec.get('LightingModel') or 'MLM_Phong',
                   twoSided=bool(root_rec.get('TwoSided')), usage=list(root_rec.get('usage') or []))
    else:
        out.update(blend=None, lighting=None, twoSided=None, usage=None)
    out['permutation'] = ('own' if 'permutation' in rec else
                          'parent' if any('permutation' in materials.get(x, {}) for x in links[1:-1]) else 'none')
    out['switches'] = switches(materials, links)
    out['parameters'] = dict(textures=effective_textures(materials, links), scalars=dict(rec.get('scalars') or {}),
                             vectors=dict(rec.get('vectors') or {}))
    out['phys'] = rec.get('phys')
    out['dependencies'] = rec.get('dependencies')
    shader = shaders(materials, path) if root_rec is not None else None
    out['shader'] = shader or dict(match='unknown', map=None, factories={})
    use_from = [m for m in members if not m[0].get('imported')] or members
    uses = [u for _, m in use_from for u in m.get('uses') or []]
    out['uses'] = use_counts(uses)
    out['repeat'], out['tiling'] = repeat_of(uses, (catalogue.get(path) or {}).get('bands'))
    out['paint'] = paint_of(uses)
    out['twin'] = twin_of(uses)
    out['support'] = {k: support(out, k, kind) for k in KINDS}
    out['catalogue'] = {k: v for k, v in (catalogue.get(path) or {}).items() if k != 'tags'}
    out['textures'] = texture_rows(out, source, digest, textures)
    out['tags'] = tags_of(path, out, catalogue.get(path))
    out['restrictions'] = restrictions(out, members)
    return out


def _rank(member):
    """A holder's rank (the lowest first): a game map's before an imported map's, then the fewest bytes a copy brings,
    then by name."""
    r, rec = member
    dep = rec.get('dependencies') or {}
    return (bool(r.get('imported')), dep.get('bytes') if dep.get('bytes') is not None else 1 << 62,
            r['package'].lower())


def _holder(r, rec):
    """A holder as an entry lists it (its file's SHA-256 is the index's `packages` row's)."""
    dep = rec.get('dependencies') or {}
    return dict(package=r['package'], bytes=dep.get('bytes'), objects=dep.get('objects'),
                **({'imported': True} if r.get('imported') else {}), **({'refused': dep['refused']} if dep.get('refused') else {}))


# ---------------------------------------------------------------------------------------------------- what it is
def switches(materials, links):
    """{name: on} of the material's static switches: its root's defaults, overridden by the nearest permutation up its
    chain (the one it draws with)."""
    root = materials.get(links[-1]) or {}
    out = {name: bool(e.get('default')) for name, e in (root.get('expressions') or {}).items()
           if 'Switch' in (e.get('cls') or '')}
    for link in links[:-1]:
        perm = (materials.get(link) or {}).get('permutation')
        if perm:
            for name, value, override in perm.get('switches') or []:
                if override:
                    out[name] = bool(value)
            break
    return dict(sorted(out.items()))


def effective_textures(materials, links):
    """{parameter: texture path} the material draws with: its root's texture parameters' defaults, then each instance
    down its chain over them."""
    root = materials.get(links[-1]) or {}
    out = {name: e.get('default') for name, e in (root.get('expressions') or {}).items()
           if (e.get('cls') or '').startswith('TextureSample') and 'Parameter' in (e.get('cls') or '')}
    for link in reversed(links[:-1]):
        for name, value in ((materials.get(link) or {}).get('textures') or {}).items():
            if value:
                out[name] = value
    return dict(sorted(out.items()))


def use_counts(uses):
    """{plain, debris, fracturing, instanced (sections drawn so), meshes [{mesh, kind, count}]} of an entry's uses."""
    kinds = Counter()
    meshes = Counter()
    for u in uses:
        kinds[u['kind']] += u['count']
        meshes[(u['mesh'], 'plain' if u['kind'] == 'debris' else u['kind'])] += u['count']
    return dict(plain=kinds['plain'], debris=kinds['debris'], fracturing=kinds['fracturing'], instanced=kinds['instanced'],
                meshes=[dict(mesh=m, kind=k, count=n) for (m, k), n in
                        sorted(meshes.items(), key=lambda kv: (-kv[1], kv[0]))[:MESHES_LISTED]],
                distinctMeshes=len({m for m, _ in meshes}))


def repeat_of(uses, bands=None):
    """(repeat, tiling) of an entry from its uses (A2) or the band catalogue's measure (`bands`: its kind and
    worldPerRepeat)."""
    read = [u for u in uses if u.get('repeat') and u.get('area') and None not in u['repeat']]
    weights = [u['area'] * u['count'] for u in read]
    repeat = None
    if read:
        ru = _quantiles([u['repeat'][0] for u in read], weights, (0.1, 0.5, 0.9))
        rv = _quantiles([u['repeat'][1] for u in read], weights, (0.1, 0.5, 0.9))
        repeat = dict(u=ru[1], v=rv[1], spread=[round(min(ru[0] / ru[1], rv[0] / rv[1]), 3),
                                                round(max(ru[2] / ru[1], rv[2] / rv[1]), 3)] if ru[1] and rv[1] else None,
                      uses=len(read), source='uses')
    if bands:
        per = bands.get('worldPerRepeat') or {}
        measured = repeat
        repeat = dict(u=per.get('u'), v=per.get('v'), spread=None, uses=len(read), source='bands')
        if measured:
            repeat['uses'] = measured['uses']
            repeat['measured'] = [measured['u'], measured['v']]
        kind = bands.get('kind') or ''
        if kind == 'tiles':
            return repeat, dict(kind='tiles', why='the band catalogue measured it tiling on the kits\' pieces')
        if kind.startswith('bands'):
            return repeat, dict(kind='bands', why='the band catalogue measured it as %s: a strip that tiles along its '
                                                  'run only' % kind)
        return repeat, dict(kind='ambiguous', why='the band catalogue measured it %s: no one repeat across it' % (kind or 'mixed'))
    if not read:
        return None, dict(kind='unknown', why='no map of the game draws it on a mesh the index could read')
    total = sum(weights)
    once = sum(w for u, w in zip(read, weights) if u.get('extent') and max(u['extent']) <= ONCE)
    runs = sum(w for u, w in zip(read, weights) if u.get('extent') and max(u['extent']) > TILES)
    lo, hi = repeat['spread'] or (None, None)
    even = lo is not None and hi is not None and lo > 0 and hi / lo <= EVEN
    if once >= total * 0.999:
        return repeat, dict(kind='once', why='each piece\'s texture coordinates lie within one repeat (an unwrapped '
                                             'prop or a sheet of parts): no repeat to tile by')
    if runs >= SHARE * total and even:
        return repeat, dict(kind='tiles', why='its uses run past one repeat and agree on it (%.0f by %.0f units)'
                                              % (repeat['u'], repeat['v']))
    if not even and lo is not None:
        return repeat, dict(kind='ambiguous', why='its uses disagree on its repeat (from %.2f to %.2f times the median)'
                                                  % (lo, hi))
    return repeat, dict(kind='ambiguous', why='some of its uses tile and some lie within one repeat (%.0f%% of the area '
                                              'runs past one)' % (100.0 * runs / total))


def paint_of(uses):
    """dict(colour, share, painted) of an entry's uses: the colour that paints most of their area (as stored), its
    share, and the share painted by the components themselves; None for no use with colours."""
    by, total, own = Counter(), 0.0, 0.0
    for u in uses:
        w = (u.get('area') or 0.0) * u['count']
        total += w
        if u.get('paint'):
            by[u['paint']] += w
            if u.get('painted') == 'component':
                own += w
    if not by or total <= 0:
        return None
    colour, w = max(by.items(), key=lambda kv: (kv[1], kv[0]))
    return dict(colour=colour, share=round(w / total, 3), painted=round(own / total, 3))


def twin_of(uses):
    """The material a fracturing piece mostly draws in this one's place once broken (DestroyedMaterials), or None."""
    by = Counter()
    for u in uses:
        if u.get('twin'):
            by[u['twin']] += u['count']
    return max(by.items(), key=lambda kv: (kv[1], kv[0]))[0] if by else None


def support(e, kind, install=None):
    """dict(status, reason, evidence?) of the entry `e` on a piece of `kind` (plain | fracturing) on an install of
    the kind `install`: the module's words."""
    noun = 'plain' if kind == 'plain' else 'fracturing'
    if not e['rootHeld']:
        return dict(status='unknown', reason='its root material %s is held by no map read, so which shaders draw it '
                                             'is not known' % e['root'])
    shader = e['shader']
    if shader['match'] == 'unknown':
        return dict(status='unknown', reason='the install\'s shader cache could not be read')
    if shader['map'] is None:
        return dict(status='incompatible', reason='the install\'s shader cache has no compiled shaders for it (%s): '
                                                  'the game would draw its default material' % shader['match'])
    if LOCAL not in (shader.get('factories') or {}):
        return dict(status='incompatible', reason='its compiled shaders have no %s, which plain and fracturing meshes '
                                                  'draw with' % LOCAL)
    run = RUNS.get((short(e['root']), 'none' if e['permutation'] == 'none' else 'own', kind))
    if run and (install is None or install in run[3]):
        return dict(status=run[0], reason=run[2], evidence=run[1])
    elsewhere = ('; %s on %s (%s)' % (run[2], ', '.join(run[3]), run[1])) if run else ''
    drawn = e['uses']['plain'] + e['uses']['debris'] if kind == 'plain' else e['uses']['fracturing']
    if drawn:
        return dict(status='measured', reason='its shaders are in the install and the game\'s maps draw it on %d %s '
                                              'section%s%s' % (drawn, noun, '' if drawn == 1 else 's', elsewhere))
    return dict(status='untested', reason='its shaders are in the install, but no map of the game draws it on a %s '
                                          'piece%s' % (noun, elsewhere))


def restrictions(e, members):
    out = []
    if e.get('imported'):
        out.append(dict(code='imported', words='only maps of your library of imported maps hold it (%s): a project '
                                               'that uses it needs them' % ', '.join(m[0]['package'] for m in members)))
    if e['differing']:
        n = sum(len(d['packages']) for d in e['differing'])
        out.append(dict(code='variants', words='%d map%s hold%s another version of it (%s): never its source' % (
            n, '' if n == 1 else 's', 's' if n == 1 else '', ', '.join(sorted({k for d in e['differing'] for k in d['differs']})))))
    if not e['rootHeld']:
        out.append(dict(code='root-not-held', words='its root %s is in no map read' % e['root']))
    elif e['shader']['match'] != 'unknown' and e['shader']['map'] is None:
        out.append(dict(code='no-shaders', words='no compiled shaders for it in the install\'s shader cache'))
    if e['path'].startswith(LEVEL_OWN):
        out.append(dict(code='level', words='a map\'s own instance, made for one placed piece in its level: not one '
                                            'of the game\'s materials to copy'))
    elif all(h.get('refused') for h in e['holders']):
        out.append(dict(code='refused', words='a copy can\'t be brought: %s' % e['holders'][0]['refused']))
    return out


COMPILED_COLOUR = '[Compiled colour]'


def compiled_colour(records, links, readable):
    """An instance's own compiled colour texture and its other inputs, else its nearest parent's."""
    import export
    import materials
    if links[-1] not in materials.BY_KIND:
        for link in links:
            names = {t: short(t) for t in records.get(link, {}).get('compiled') or []
                     if t and readable(t) and not export.placeholder(t)}
            colour = export.compiled_colour(names)
            if colour:
                return colour, names
    return None, {}


def texture_rows(e, source, digest, textures):
    """[{parameter, path, digest, format, size, cache, mips}] of the textures an entry draws with, as its source
    holds them (`digest(record, path)` names each one's export; `textures` gathers {digest: where it is}), the colour
    texture first (`swatch` its digest on the entry)."""
    import export
    import ground_measure
    rows = []
    held = source.get('textures') or {}
    params = e['parameters']['textures']
    # A direct shader input may have no named parameter. Offer an explicit diffuse in
    # the texture list without manufacturing a parameter on the material itself.
    if not any(name in params and params[name] in held for name in ground_measure.DIFFUSE_PARAMS):
        path, _ = compiled_colour(source.get('materials') or {}, e['chain'],
                                  lambda t: held.get(t, {}).get('cls') == 'Texture2D')
        if path and path not in params.values() and (export.DIFFUSE_NAME.search(short(path))
                                                     or 'diffuse' in short(path).lower()):
            params = {**params, COMPILED_COLOUR: path}
    for name, path in params.items():
        t = held.get(path) if path else None
        row = dict(parameter=name, path=path)
        if t is not None:
            d = digest(source, path) if digest else None
            row.update(digest=d, format=t.get('format'), size=t.get('size'), cache=t.get('cache'))
            if d:
                textures.setdefault(d, dict(package=source['package'], sha256=source['sha256'], path=path,
                                            cache=t.get('cache'), format=t.get('format')))
        rows.append(row)
    colour = next((r for k in ground_measure.DIFFUSE_PARAMS for r in rows if r['parameter'] == k and r.get('digest')), None) \
        or next((r for r in rows if r.get('digest') and ground_measure.DIFFUSE_NAME.search(r['parameter'])
                 and not ground_measure.NOT_DIFFUSE.search(r['parameter'])), None)
    e['swatch'] = colour['digest'] if colour else None
    return sorted(rows, key=lambda r: (r is not colour, r['parameter']))


# ---------------------------------------------------------------------------------------------------- the catalogues
def catalogue_facts(walls=None, slabs=None, ground=None, bands=None, paint=None):
    """{material path: dict(walls, slabs, ground (how many looks use it), bands {kind, worldPerRepeat}, paint (the
    paint catalogue measured it), tags [the looks' settings])} from the catalogues' documents (tools/bake/looks)."""
    out = defaultdict(lambda: dict(tags=[]))

    def add(material, kind, setting):
        if not material:
            return
        e = out[material]
        e[kind] = e.get(kind, 0) + 1
        if setting and setting not in e['tags']:
            e['tags'].append(setting)
    for look in (walls or {}).get('looks') or []:
        for s in (look.get('facts') or {}).get('slots') or []:
            add(s.get('material'), 'walls', look.get('setting'))
    for look in (slabs or {}).get('looks') or []:
        for material in ((look.get('facts') or {}).get('materials') or {}).values():
            add(material, 'slabs', look.get('setting'))
    for look in (ground or {}).get('looks') or []:
        add(look.get('material'), 'ground', look.get('setting'))
    for m in (bands or {}).get('materials') or []:
        if m.get('material'):
            out[m['material']]['bands'] = dict(kind=m.get('kind'), worldPerRepeat=m.get('worldPerRepeat'))
    for m in (paint or {}).get('instances') or []:
        if m.get('material'):
            out[m['material']]['paint'] = True
    return dict(out)


def tags_of(path, e, known):
    """The entry's tags: its looks' settings, then the settings its name or colour texture's name suggests."""
    import ground_measure
    import slab_catalogue
    tags = list((known or {}).get('tags') or [])
    colour = next((t['path'] for t in e.get('textures') or [] if t.get('digest') == e.get('swatch')), None)
    words = ground_measure.setting_of(path, short(colour) if colour else None)
    if words and words not in tags:
        tags.append(words)
    for word, rx in slab_catalogue.SETTINGS:
        if (rx.search(short(path)) or (colour and rx.search(short(colour)))) and word not in tags:
            tags.append(word)
    return tags


def entry_words(e):
    """What a search matches an entry by: its path, its root's name, its tags and its tiling."""
    return ' '.join([e['path'], short(e['root']), ' '.join(e.get('tags') or []), e['tiling']['kind']]).lower()
