"""What a built map's pieces are lit by, what makes the map heavy, and lighter places to copy its pieces from.

    mapmaker check light <key> <mesh words> [--props N]   a piece's baked light and saved properties, beside the game's
    mapmaker check size <key>                             what the built map weighs, and what makes it heavy
    mapmaker check size <key> --forecast                  what the saved project's assets would add before building
    mapmaker sources lightest <key> [--apply]             for each piece the map copies, the lightest placing of it

`check light` reads the mesh components of the build whose static mesh's name holds every word: the kind of their
first detail level's lightmap (a texture, per vertex or none), its colour scale (how bright the bake made it), how
many shadow maps they read and the lighting flags they and their actors save; then the same of the game's own pieces of
that mesh in the map the project is made on and in the maps its copies come from. A piece lit unlike the game's own
(no lightmap where the game's have one, much darker or brighter, other flags) is listed to judge. A quick build bakes no
light: its pieces carry their sources' lighting, so the comparison is for a full build.

`check size --forecast` estimates models and picture materials and counts painted ground geometry. It needs no
build. A previous build supplies lighting only for unchanged placements. Without --forecast, `check size` reads the
installed package files, estimated compressed shares of the main file and lightmaps held inside the map (and what they would weigh at the
size of what their pieces read), the meshes, textures and sounds held inside it, the largest by piece, and exports
whose bytes are another's; against what the Build itself reported (its manifest: the lightmaps it put inside, the
compression). Your assets: what each placed model adds, as the Build measured it (its manifest's assetWeight, never
worked out again): its placements, meshes and textures, its bytes on disk and in the game's memory, and their share
of the package. Game materials named on made pieces' zones: what the Build brought for them (its manifest's
namedMaterials: each material once a map, where it came from, the objects and bytes brought, the pieces that use it).

`sources lightest` weighs each piece the map copies by the lighting a copy of its source carries (the Build's crop
rule: the part of each lightmap and shadow map its records read), against every other placing of the same mesh, class,
scale, materials, collision and flags in the maps prepared in the workspace only, and says what switching would save and how
many of the install's maps with pieces are not prepared (preparing more may find lighter placings). `--apply` keeps
the lighter placings in the map's sources.json (its `lighter` choices, which a generator's pieces of one part copy
from at the next `generate`); nothing else is changed.
"""
import collections
import json
import statistics
from pathlib import Path

import paths
paths.use('bake', 'upk', 'viewer', 'editor')

from command_results import UNAVAILABLE, Result, Stop, progress
import game_scene
import map_runs
import project_checks
import workspace

P = 'TheWorld.PersistentLevel.'
# what a component saves of its lighting, compared with the game's own pieces where it is a plain value (a saved
# reference, such as a light environment's, is compared as there or not)
LIGHT_FLAGS = ('bAcceptsLights', 'bAcceptsDynamicLights', 'bUsePrecomputedShadows', 'bForceDirectLightMap',
               'bCastDynamicShadow', 'HiddenGame', 'bOverrideLightMapRes', 'OverriddenLightMapRes')
ACTOR_FLAGS = ('bHidden',)
DARKER, BRIGHTER = 0.5, 2.0     # a colour scale this far under or over the game's middle one is to judge
LIGHTER_SHARE = 0.75            # a placing worth switching to carries at most this share of the lighting ...
LIGHTER_TEXELS = 20000          # ... and this many texels less a copy
HEAVY_CLASSES = ('StaticMesh', 'FracturedStaticMesh', 'Texture2D', 'SoundNodeWave')
TOP = 8


LOOSE = 10e6                   # lightmaps inside this much over what their pieces read are worth a look


def mb(n):
    n = n or 0
    return '%.1f MB' % (n / 1e6) if n >= 1e5 else '%.0f KB' % (n / 1e3)


def short_actor(path):
    """The level actor a reader's path names (TheWorld.PersistentLevel.<actor>.<component>...)."""
    parts = str(path).split(' ')[0].split('.')
    return parts[2] if len(parts) > 2 and parts[0] == 'TheWorld' else None


# ---- check light ---------------------------------------------------------------------------------------------------------

def lit_pieces(p, words):
    """The mesh components of the level's actors (those in its list: not the pieces a build took out) whose static
    mesh's name holds every word: [dict(component, actor, actorName, cls, mesh, kind, shadows, scale (the lightmap's
    colour scale, its mean over r, g, b, or None), flags {name: value})]."""
    import lightmap_fields
    import native_copy
    import native_lights
    live = set(native_copy.level_actors(p))
    out = []
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) not in lightmap_fields.COMPONENT_CLASSES or not p.name(i).startswith('TheWorld'):
            continue
        if p.exports[i - 1]['outer'] not in live:
            continue
        mi = p.effective(i, 'StaticMesh', 0)
        if not isinstance(mi, int) or mi == 0:
            continue
        mesh = p.name(mi)
        if not game_scene.matches(words, mesh.split('.')[-1]):
            continue
        kind, shadows, scale = native_lights.lightmap_kind(p, i), None, None
        try:
            fields = lightmap_fields.component_fields(p, i)
            lod = fields['lods'][0] if fields['lods'] else None
            if lod:
                shadows = sum(1 for r in lod['shadowMaps'] if r > 0)
                slots = lod['lightmap'].get('slots') or []
                if slots:
                    scale = round(sum(float(v) for v in slots[0]['scale'][:3]) / 3, 3)
        except Exception as error:  # noqa: BLE001 (a record the reader does not take: said in its row, never skipped)
            kind = 'unread (%s)' % type(error).__name__
        actor = p.exports[i - 1]['outer']
        flags = {k: v for k in LIGHT_FLAGS for v in [p.effective(i, k, None)] if v is not None}
        flags.update({'actor.' + k: v for k in ACTOR_FLAGS for v in [p.effective(actor, k, None)] if v not in (None, False)})
        if p.effective(actor, 'LightEnvironment', None):
            flags['actor.LightEnvironment'] = 'set'
        out.append(dict(component=i, actor=actor, actorName=p.name(actor).split('.')[-1], cls=p.cls(actor),
                        mesh=mesh.split('.')[-1], kind=kind, shadows=shadows, scale=scale, flags=flags))
    return out


def plain(value):
    """A saved property's value in words a report can hold."""
    if isinstance(value, (bytes, bytearray)):
        return '<%d bytes>' % len(value)
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    return value if isinstance(value, (int, float, str, bool)) or value is None else str(value)


def lighting_rows(pieces):
    """The pieces counted by how they are lit: [dict(count, cls, kind, shadows, flags)], most first."""
    rows = collections.Counter((r['cls'], r['kind'], r['shadows'], json.dumps(plain(r['flags']), sort_keys=True)) for r in pieces)
    return [dict(count=n, cls=cls, kind=kind, shadows=shadows, flags=json.loads(flags))
            for (cls, kind, shadows, flags), n in rows.most_common()]


def compare_light(result, built, games, names):
    """Each built piece set beside the game's own pieces of its mesh (`games`: {map: [lit_pieces rows]}): a piece with
    another lightmap kind than most of the game's, a colour scale far from their middle one, or other lighting flags
    than most of them save is to judge. {mesh: what the game's are}."""
    out, judged = {}, 0
    for mesh in sorted({r['mesh'] for r in built}):
        theirs = [r for rows in games.values() for r in rows if r['mesh'] == mesh]
        if not theirs:
            result.skip('no-game-pieces', 'the game\'s maps read here place no %s: nothing to set the build\'s beside '
                        '(the map a copy of it came from is read when the game install has it)' % mesh, mesh)
            continue
        kinds = collections.Counter(r['kind'] for r in theirs)
        usual = kinds.most_common(1)[0][0]
        scales = [r['scale'] for r in theirs if r['scale'] is not None]
        middle = statistics.median(scales) if scales else None
        flags = collections.Counter(json.dumps(plain(r['flags']), sort_keys=True) for r in theirs)
        usual_flags = json.loads(flags.most_common(1)[0][0])
        out[mesh] = dict(pieces=len(theirs), kind=usual, scale=middle, flags=usual_flags)
        for r in (r for r in built if r['mesh'] == mesh):
            why = []
            if r['kind'] != usual:
                why.append('its lightmap is %s where the game\'s are %s (%d of %d)' % (r['kind'], usual, kinds[usual], len(theirs)))
            if middle and r['scale'] is not None and not DARKER * middle <= r['scale'] <= BRIGHTER * middle:
                why.append('its lightmap\'s colour scale is %.2f against the game\'s middle %.2f (%s)' % (
                    r['scale'], middle, 'darker' if r['scale'] < middle else 'brighter'))
            other = {k: (plain(r['flags'].get(k)), usual_flags.get(k)) for k in set(r['flags']) | set(usual_flags)
                     if plain(r['flags'].get(k)) != usual_flags.get(k)}
            if other:
                why.append('it saves %s' % ', '.join('%s %s (most of the game\'s: %s)' % (k, 'unset' if a is None else a,
                                                                                         'unset' if b is None else b)
                                                     for k, (a, b) in sorted(other.items())))
            if why:
                judged += 1
                result.judge('light-differs', '%s (%s): %s' % (names.get(r['actor']) or r['actorName'], mesh, '; '.join(why)),
                             r['actorName'])
    return dict(compared=len(built), judged=judged, game=out)


def prop_name(key):
    """A saved property's key ((name, array index) as the reader gives it) in words: name, or name[index]."""
    if isinstance(key, tuple) and len(key) == 2:
        return key[0] if not key[1] else '%s[%d]' % key
    return str(key)


def props_of(p, rows, count):
    """The saved properties of the first `count` components of `rows` and of their actors (a reference is an export's
    number in its own package: set two packages' side by side by name, not by number)."""
    out = []
    for r in rows[:count]:
        props, _ = p.properties(r['component'])
        aprops, _ = p.properties(r['actor'])
        out.append(dict(component=p.name(r['component']), actor=p.name(r['actor']),
                        properties={prop_name(k): plain(v) for k, v in sorted(props.items(), key=lambda kv: str(kv[0]))},
                        actorProperties={prop_name(k): plain(v) for k, v in sorted(aprops.items(), key=lambda kv: str(kv[0]))}))
    return out


def install_package(ws, name):
    """The game install's package of map `name` (its folders as the settings name them), or None."""
    import settings as editor_settings
    game, _ = editor_settings.game_install(ws.settings())
    if game is None:
        return None
    want = str(name).casefold() + '.upk'
    for folder in editor_settings.cooked_folders(game):
        if folder.is_dir():
            for f in folder.iterdir():
                if f.name.casefold() == want:
                    return f
    return None


def run_check_light(args):
    ws = workspace.current(args)
    with project_checks.BuiltRun(ws, args.key, getattr(args, 'build_run', None)) as run:
        return check_light(ws, run, args)


def check_light(ws, run, args):
    """`check light` on the build `run` (project_checks.BuiltRun) reads."""
    from package import Package
    import build_checks
    words = ' '.join(args.mesh)
    result = Result('check light', args.key)
    run.label(result)
    progress('reading the build of run %s (%s)' % (run.run.name, run.upk.name))
    p = Package(str(run.upk))
    built = lit_pieces(p, words)
    if not built:
        raise Stop(UNAVAILABLE, 'the build has no piece whose mesh\'s name holds %r' % words, code='no-piece',
                   next='mapmaker check light %s <other words> (a mesh\'s name, as mapmaker library shows it)' % args.key)
    if run.manifest.get('quick'):
        result.skip('not-baked', 'a quick build bakes no light: its pieces carry their sources\' lighting, so what is set '
                    'beside the game\'s here is the sources\', not this map\'s; build it full (mapmaker build %s) and check '
                    'again' % args.key)
    pieces = project_checks.Pieces(run.document, run.scene, run.sources, run.tags)
    matched = build_checks.record_names(p, {r['actor'] for r in built}, pieces, run.manifest)
    names = {a: item['label'] for a, item in matched.items()}
    # (the map the project is made on, and the maps these pieces were copied from)
    maps = [run.scene.map] + sorted({((item['record'] or {}).get('from') or {}).get('package') for item in matched.values()
                                     if ((item['record'] or {}).get('from') or {}).get('package')} - {run.scene.map})
    meshes = {r['mesh'] for r in built}
    games, read, opened = {}, [], {}
    for name in maps:
        path = install_package(ws, name)
        if path is None:
            result.skip('no-map-package', 'the game install has no package of %s: its pieces were not read' % name, name)
            continue
        progress('reading the game\'s %s' % name)
        opened[name] = Package(str(path))
        rows = [r for r in lit_pieces(opened[name], words) if r['mesh'] in meshes]
        if rows:
            games[name] = rows
            read.append(name)
    c = compare_light(result, built, games, names)
    report = dict(words=words, built=dict(pieces=len(built), rows=lighting_rows(built),
                                          scales=sorted(r['scale'] for r in built if r['scale'] is not None)),
                  game={name: dict(pieces=len(rows), rows=lighting_rows(rows),
                                   scales=sorted(r['scale'] for r in rows if r['scale'] is not None)) for name, rows in games.items()},
                  comparison=c)
    if args.props:
        report['props'] = dict(built=props_of(p, built, args.props),
                               game={name: props_of(opened[name], rows, args.props) for name, rows in games.items()})
    result.data.update(built=report['built'], game={k: v['pieces'] for k, v in report['game'].items()}, comparison=c)
    lines = ['In the build: %d piece(s) of %s' % (len(built), ', '.join(sorted({r['mesh'] for r in built})))]
    lines += ['  %3d  %-24s lightmap %-8s shadow maps %s' % (r['count'], r['cls'], r['kind'], r['shadows']) for r in report['built']['rows'][:6]]
    for name in read:
        g = report['game'][name]
        lines.append('In the game\'s %s: %d piece(s)' % (name, g['pieces']))
        lines += ['  %3d  %-24s lightmap %-8s shadow maps %s' % (r['count'], r['cls'], r['kind'], r['shadows']) for r in g['rows'][:4]]
    result.summary = '\n'.join(lines)
    # (what the pieces are lit by, here and in the game's maps)
    return run.finish(result, 'light', 'light-check-%s.json' % '-'.join(args.mesh)[:40].replace(' ', '-'), report=report)


# ---- check size ----------------------------------------------------------------------------------------------------------

def _group(cls, name):
    if cls in ('LightMapTexture2D', 'ShadowMapTexture2D'):
        return 'lighting'
    if cls in ('Texture2D', 'TextureCube', 'TextureFlipBook'):
        for prefix, label in (('XMW_M_paint_', 'paint'), ('XMW_M_', 'picture textures'), ('XMW_', 'model textures')):
            if name.startswith(prefix):
                return label
        return 'other textures'
    if cls in ('StaticMesh', 'FracturedStaticMesh', 'SkeletalMesh'):
        if name.startswith('Shell_'):
            return 'shells'
        return 'model geometry' if name.startswith('Model_') else 'other meshes'
    return 'sounds' if cls == 'SoundNodeWave' else 'other exports'


def _shares(blocks, spans, total):
    """Allocate each block once by logical overlap. Only the exclusive bytes are a lower bound."""
    spans = sorted((a, b, group) for a, b, group in spans if b > a)
    if any(prev[1] > cur[0] for prev, cur in zip(spans, spans[1:])):
        return None   # aliased exports cannot be assigned independently
    overhead, start = total, 0
    rows = collections.defaultdict(lambda: dict(logical=0, exclusive=0, estimate=0, inclusive=0))
    for pos, (size, _, packed) in blocks.items():
        overhead -= packed
        while start < len(spans) and spans[start][1] <= pos:
            start += 1
        hits = collections.Counter()
        for j in range(start, len(spans)):
            a, b, group = spans[j]
            if a >= pos + size:
                break
            hits[group] += min(pos + size, b) - max(pos, a)
        rest = size - sum(hits.values())
        if rest:
            hits['unassigned'] = rest
        # Round cumulative shares so each block's estimates sum to its exact stored size.
        covered = allocated = 0
        for group, count in hits.items():
            row = rows[group]
            covered += count
            end = round(packed * covered / size)
            row['estimate'] += end - allocated
            allocated = end
            row['inclusive'] += packed
            row['logical'] += count
            if count == size:
                row['exclusive'] += packed
    rows['headers'] = dict(logical=None, exclusive=overhead, estimate=overhead, inclusive=overhead)
    return dict(sorted(rows.items(), key=lambda kv: -kv[1]['estimate']))


def packed_groups(package):
    """Main-file bytes by category, independent of the lightmap and asset memory estimates."""
    import decomp
    import upkinfo
    if not package.header.get('chunks'):
        return None
    spans = [(e['off'], e['off'] + e['size'], _group(package.cls(k), e['name']))
             for k, e in enumerate(package.exports, 1) if e['size']]
    spans.extend((a, b, 'tables') for a, b in upkinfo.table_spans(package.data, package.header).values())
    raw = package.path.read_bytes()
    return _shares(decomp.blocks_of(raw, package.header), spans, len(raw))


def heavy_exports(p, classes=HEAVY_CLASSES, top=TOP):
    """What the map holds inside of each class: {class: dict(count, bytes, largest [[bytes, name]], sameBytes (bytes of
    exports whose bytes are another's))}."""
    import hashlib
    out = {}
    for cls in classes:
        rows = [(p.exports[k - 1]['size'], k) for k in range(1, len(p.exports) + 1)
                if p.cls(k) == cls and isinstance(p.exports[k - 1], dict) and p.exports[k - 1].get('size')]
        if not rows:
            continue
        seen, same = {}, 0
        for size, k in rows:
            e = p.exports[k - 1]
            digest = hashlib.sha1(p.data[e['off']:e['off'] + e['size']]).digest()
            if digest in seen:
                same += size
            seen.setdefault(digest, k)
        rows.sort(reverse=True)
        out[cls] = dict(count=len(rows), bytes=sum(s for s, _ in rows), sameBytes=same,
                        largest=[[s, p.name(k).split('.')[-1]] for s, k in rows[:top]])
    return out


def lighting_by_piece(textures, names, live=None, top=TOP):
    """The bytes of the lightmaps held inside the map by the pieces that read them (a texture's bytes shared among
    its readers): [[bytes, piece]], most first. A piece not in `live` (actor short names), when given, is one the
    build took out of the level: its lightmaps stay in the file."""
    by = collections.Counter()
    for t in textures:
        if not t['inside']:
            continue
        actors = sorted({a for a in (short_actor(r) for r in t['readers']) if a})
        for a in actors:
            gone = live is not None and a not in live
            by[(names.get(a) or a) + (' (taken out of the level)' if gone else '')] += t['inside'] / len(actors)
        if not actors:
            by['(read by nothing)'] += t['inside']
    return [[round(v), k] for k, v in by.most_common(top)]


def size_findings(result, survey, manifest, large):
    """The size's findings: lightmaps over the Build's own warning size, their weight against what their pieces read,
    and the survey against what the Build reported."""
    s = survey['summary']
    if s['inside'] > large:
        result.warn('large-lightmaps', 'the map holds %s of lightmaps inside it (%d whole 1,024-texel atlases): the game '
                    'loads them with the map and keeps them in memory all battle' % (mb(s['inside']), s['whole']))
    if s['inside'] - s['boxBytes'] > LOOSE and s['boxBytes'] < 0.5 * s['inside']:
        result.judge('lightmaps-loose', 'the lightmaps inside the map weigh %s, of which their pieces read %s: a build of '
                     'this editor crops what it copies, so a gap this large points at pieces brought whole' % (
                         mb(s['inside']), mb(s['boxBytes'])))
    held = ((manifest.get('lightingInside') or {}).get('held') or {})
    if held.get('bytes') is not None and abs(held['bytes'] - s['inside']) > 0.01 * max(held['bytes'], 1):
        result.note('report-differs', 'the Build reported %s of lightmaps inside the map, %d textures; read now: %s, %d '
                    '(the compression step sets texels nothing reads to zero after that count)' % (
                        mb(held['bytes']), held.get('textures', 0), mb(s['inside']), s['insideTextures']))


def asset_part(manifest, total):
    """What the user's assets add to the built map, as the Build measured it (its manifest's `assetWeight`, contracts
    section 26.2; never worked out again): dict(assets [dict(kind, id, placements, meshes, textures, materials, light,
    disk, memory, bytes, share)], disk, memory, share (of the package's bytes on disk)), or None when it places none."""
    weight = manifest.get('assetWeight')
    placed = collections.Counter(r.get('asset') for r in manifest.get('models') or [] if isinstance(r, dict))
    if not weight or not weight.get('assets'):
        return None if not placed else dict(assets=[], disk=None, memory=None, share=None, unweighed=sorted(placed))
    import asset_weight
    zones = asset_weight.pictured_zones(manifest)
    rows = []
    for a in weight['assets']:
        exports = a.get('exports') or []
        count = collections.Counter(e.get('kind') for e in exports if not e.get('collision'))
        rows.append(dict(kind=a.get('kind'), id=a.get('id'), placements=placed.get(a.get('id'), 0), meshes=count['mesh'],
                         textures=count['texture'], materials=count['material'], light=count['light'],
                         disk=a.get('disk'), memory=a.get('memory'), bytes=a.get('bytes'),
                         share=round(a.get('disk', 0) / total, 4) if total else None,
                         **(dict(zones=zones.get(a.get('id'), 0)) if a.get('kind') == 'material' else {})))
    return dict(assets=rows, disk=weight.get('disk'), memory=weight.get('memory'), diskEstimate='standard-per-export',
                share=round(weight.get('disk', 0) / total, 4) if total else None, version=weight.get('version'))


def asset_lines(part):
    """The assets part in words: its totals, then a line an asset."""
    if part is None:
        return []
    if not part['assets']:
        return ['Your assets: the build places %s but its manifest has no weight of them (a build of an earlier editor, or '
                'one whose weighing failed: its log says)' % ', '.join(part['unweighed'])]
    out = ['Your assets: %s on disk (%.1f%% of the package) and %s in the game\'s memory' % (
        mb(part['disk']), 100 * (part['share'] or 0), mb(part['memory']))]
    out[0] += ' Disk shares estimate each export with standard compression. Use packageBytes for the installed total.'
    for a in part['assets']:
        if a['kind'] == 'material' and a['id'] == 'paint' and not a.get('zones'):
            what = 'painted ground, %d texture(s)' % a['textures']
        elif a['kind'] == 'material':
            what = 'on %d zone(s) of made pieces, %d texture(s)' % (a.get('zones', 0), a['textures'])
        else:
            what = '%d placement(s), %d mesh(es), %d texture(s)' % (a['placements'], a['meshes'], a['textures'])
        out.append('  %s %s: %s: %s on disk, %s in memory' % (a['kind'], a['id'], what, mb(a['disk']), mb(a['memory'])))
    return out


def named_part(manifest, total):
    """What the game materials named on made pieces' zones add to the built map, as the Build brought them (its
    manifest's `namedMaterials`, tools/editor/build_materials.py: each counted once in the map): dict(materials
    [dict(path, how, package, objects, bytes, uses)], objects, bytes, share, leftOff), or None when it names none."""
    named = manifest.get('namedMaterials')
    if not isinstance(named, dict) or not named.get('materials'):
        return None
    rows = [dict(path=m.get('path'), how=m.get('how'), package=m.get('package'), objects=m.get('objects', 0),
                 bytes=m.get('bytes', 0), uses=len(m.get('zones') or []), **({'twinOf': m['twinOf']} if m.get('twinOf') else {}))
            for m in named['materials']]
    return dict(materials=rows, objects=named.get('objects', 0), bytes=named.get('bytes', 0),
                share=round(named.get('bytes', 0) / total, 4) if total else None, leftOff=named.get('leftOff') or [])


def named_lines(part):
    """The named materials part in words: its totals, then a line a material."""
    if part is None:
        return []
    out = ['Game materials named on made pieces: %d, bringing %d object(s), %s (%.1f%% of the package)' % (
        len(part['materials']), part['objects'], mb(part['bytes']), 100 * (part['share'] or 0))]
    for m in part['materials']:
        out.append('  %s: %s%s, %d zone(s)%s' % (
            m['path'], 'the map\'s own' if m['how'] == 'here' else 'always loaded' if m['how'] == 'startup'
            else 'from %s, %d object(s), %s' % (m['package'], m['objects'], mb(m['bytes'])),
            ' (the destroyed twin of %s)' % m['twinOf'] if m.get('twinOf') else '', m['uses'],
            '' if m['uses'] or m.get('twinOf') else ' (none: left off)'))
    for m in part['leftOff']:
        out.append('  left off: %s (%s)' % (m.get('path'), m.get('words')))
    return out


def run_check_size(args):
    ws = workspace.current(args)
    if getattr(args, 'forecast', False):
        return forecast_size(ws, args.key)
    with project_checks.BuiltRun(ws, args.key, getattr(args, 'build_run', None)) as run:
        return check_size(run, args)


def forecast_size(ws, key):
    """The same forecast as the Build options window, on the workspace's saved project and assets."""
    import asset_store
    import asset_weight
    import build_sizes
    import made_model
    from projects import ProjectError
    folder = map_runs.map_of(ws, key)
    doc, data = map_runs.saved_file(ws, None, folder.record()['id'])
    settings = ws.settings()
    variant = (doc.get('output') or {}).get('shipAs')
    last = asset_weight.last_manifest(settings['output'], variant, doc['id'])
    control = asset_weight.instance_bytes(settings.get('game')) if asset_weight.placements(doc) else None
    try:
        box = asset_weight.forecast_box(asset_store.AssetStore(settings['assets']), settings['cache'], doc, last, control)
    except (made_model.ModelBuildError, ProjectError, ValueError, OSError) as error:
        raise Stop(UNAVAILABLE, 'The asset forecast could not be made (%s)' % error,
                   next='mapmaker check project %s' % key) from None
    result = Result('check size', key)
    result.revision = doc.get('revision')
    result.data.update(forecast=box, inspected=dict(revision=result.revision, sha256=map_runs.sha256(data)))
    lines = ['Estimated assets for revision %s add %s on disk and %s in memory.' % (
        result.revision, mb(box['disk']), mb(box['memory']))]
    if last:
        measured = build_sizes.measure(settings['output'] / variant, last)
        if measured:
            result.data['lastBuild'] = dict(measured, quick=bool(last.get('quick')),
                                            revision=last['project'].get('revision'), packageOptions=last.get('packageOptions', {}),
                                            previousSizes=build_sizes.history(last))
            lines.append('Last %s build of revision %s used %.2f MB in the build folder and %.2f MB to install.' % (
                'quick' if last.get('quick') else 'full', last['project'].get('revision'),
                measured['folderBytes'] / 1e6, measured['packageBytes'] / 1e6))
    paint = box.get('surfacePaint')
    if paint:
        if paint.get('starter'):
            lines.append('Paint upper bound including %(blocks)d starter blocks and %(overrideBytes)d bytes of '
                         'starter colours. Inactive blocks are included.' % paint['starter'])
        prefix = 'Before texture reuse, painted' if paint.get('pages') else 'Painted'
        lines.append(prefix + ' ground on %(placements)d patch(es) uses %(vertices)d vertices and %(triangles)d triangles. '
                     'Paint adds %(extraVertices)d vertices and %(extraTriangles)d triangles.' % paint)
        if paint.get('pages'):
            lines.append('The initial grid of %(pages)d pages adds up to %(pageBytes)d texture bytes at full detail '
                         'or %(pageBytes256)d with --paint-256, before reuse and compression. The smaller pages lose '
                         'close-up detail. Splitting pages can change the mesh counts.' % paint)
        if paint.get('tiledInstances'):
            lines.append('Tiled paint adds %(tiledInstances)d material instance(s), '
                         '%(tiledInstanceBytes)d bytes beyond the picture estimate.' % paint)
    for row in box['assets']:
        lines.append('  %s %s - %s on disk, %s in memory' % (
            row['kind'], row['id'], mb(row['disk']), mb(row['memory'])))
    light = box['light']
    if light['known'] or light['left']:
        lines.append('Lighting from the last %sbuild covers %d placement(s). Lighting for %d is excluded.' % (
            'quick ' if light.get('quick') else '', light['known'], light['left']))
    if control is None and any(r['kind'] == 'model' for r in box['assets']):
        result.note('no-instance', 'The game material template was unavailable. Model material instances are excluded.')
    for aid in box['missing']:
        result.warn('asset-missing', 'The forecast could not include %s. Check the workspace library.' % aid, asset=aid)
    if box['warn']:
        result.warn('asset-weight', 'The estimate exceeds %s in memory. The largest asset is %s.' % (
            mb(box['limit']), box['warn']['id']), **box['warn'])
    result.summary = '\n'.join(lines)
    result.next = 'After building, run mapmaker check size %s for measured package sizes.' % key
    return result


def check_size(run, args):
    """`check size` on the build `run` (project_checks.BuiltRun) reads: its package's files are the copy's, the same
    files as the builds folder's."""
    from package import Package
    import build_checks
    import lighting_size
    result = Result('check size', args.key)
    run.label(result)
    m = run.manifest
    import build_sizes
    files = build_sizes.installed_files(run.package, m)
    progress('reading the lightmaps of %s' % run.upk.name)
    p = Package(str(run.upk))
    survey = lighting_size.survey(run.upk, package=p)
    pieces = project_checks.Pieces(run.document, run.scene, run.sources, run.tags)
    import native_copy
    live = [a for a in native_copy.level_actors(p) if a > 0]
    matched = build_checks.record_names(p, live, pieces, m)
    names = {p.name(a).split('.')[-1]: item['label'] for a, item in matched.items()}
    progress('reading what the map holds inside')
    heavy = heavy_exports(p)
    import build
    size_findings(result, survey, m, build.LARGE_LIGHTMAPS)
    for cls, h in heavy.items():
        if h['sameBytes'] > 1e6:
            result.judge('same-bytes', '%s of the map\'s %s exports are the same bytes as another (a piece brought in twice)'
                         % (mb(h['sameBytes']), cls))
    by_piece = lighting_by_piece(survey['textures'], names, {p.name(a).split('.')[-1] for a in live})
    compressed = m.get('compressed') or {}
    s = survey['summary']
    report = dict(mode='quick' if m.get('quick') else 'full', files=[[size, name] for size, name in files],
                  lightmaps=s, lightmapsByPiece=by_piece, heavy=heavy,
                  build=dict(lightingInside=m.get('lightingInside'), compressed={k: compressed.get(k) for k in ('before', 'after')}
                             if compressed else None, donors=[dict(map=d.get('map'), pieces=d.get('pieces'), bytes=d.get('bytes'))
                                                              for d in m.get('donors') or []]))
    total = sum(size for size, _ in files)
    groups = packed_groups(p)
    report.update(**build_sizes.measure(run.package, m, files), packageOptions=m.get('packageOptions', {}),
                  savedBytes=compressed.get('savedBytes', 0), packedGroups=groups)
    report['assets'] = asset_part(m, total)
    report['namedMaterials'] = named_part(m, total)
    if report['assets'] and report['assets'].get('unweighed'):
        result.note('assets-unweighed', 'the build places %s, and its manifest has no measure of what they add (assetWeight): '
                    'build it again with this editor' % ', '.join(report['assets']['unweighed']))
    lines = []
    if 'folderBytes' in report:
        lines.append('Build folder %.2f MB on disk, including %.2f MB of build records.' % (
            report['folderBytes'] / 1e6, report['metadataBytes'] / 1e6))
    lines.append('Install size %.2f MB in %d file(s)%s' % (total / 1e6, len(files),
                 ' (compressed from %s)' % mb(compressed['before']) if compressed.get('before') else ''))
    lines += ['  %-10s %s' % (mb(size), name) for size, name in files[:4]]
    if compressed.get('compact'):
        lines.append('Extra lossless compression saved %.2f MB.' % (report['savedBytes'] / 1e6))
    if report['packageOptions'].get('paint256'):
        lines.append('Paint pages limited to 256 pixels per side.')
    if groups:
        lines.append('Estimated shares of the compressed main map, with mixed blocks split by overlap')
        lines += ['  %-18s %s' % (name, mb(values['estimate'])) for name, values in groups.items()]
    lines.append('Lightmap payload before package compression: %s in %d texture(s), %d of them whole 1,024-texel atlases; at the size of what '
                 'their pieces read: %s' % (mb(s['inside']), s['insideTextures'], s['whole'], mb(s['boxBytes'])))
    if by_piece:
        lines.append('  the most by piece: ' + ', '.join('%s %s' % (k, mb(v)) for v, k in by_piece[:5]))
    for cls, h in heavy.items():
        lines.append('%s before package compression: %d, %s; the largest: %s' % (cls, h['count'], mb(h['bytes']),
                                                                  ', '.join('%s %s' % (n, mb(b)) for b, n in h['largest'][:4])))
    lines += asset_lines(report['assets'])
    lines += named_lines(report['namedMaterials'])
    if m.get('quick'):
        lines.append('(a quick build: its lighting is its sources\'; a full build bakes and crops its own)')
    result.summary = '\n'.join(lines)
    result.data.update(report)
    result.next = 'mapmaker sources lightest %s says which copies carry the most lighting, and lighter places to copy them from' % args.key
    # (what the built map weighs, by part)
    return run.finish(result, 'size', 'size-report.json', report=report)


# ---- sources lightest --------------------------------------------------------------------------------------------------

class Weigher:
    """The lighting a copy of a placing carries (the Build's crop rule, native_copy.lighting_boxes): texels, read once
    for each placing; None for a placing its map's package does not have."""

    def __init__(self, ws, find=None):
        self.ws, self.find = ws, find or (lambda name: install_package(ws, name))
        self.packages, self.costs = {}, {}

    def package(self, name):
        key = str(name).casefold()
        if key not in self.packages:
            import lighting_records
            path = self.find(name)
            self.packages[key] = lighting_records.Package(Path(path)) if path else None
        return self.packages[key]

    def cost(self, package, actor):
        key = (str(package).casefold(), game_scene.short(actor))
        if key not in self.costs:
            import native_copy
            p = self.package(package)
            i = p.by_name.get(P + game_scene.short(actor)) if p else None
            if i is None:
                self.costs[key] = None
            else:
                boxes, sizes, _ = native_copy.lighting_boxes(p, native_copy.subtree(p, i))
                self.costs[key] = sum((sizes[t][0] * sizes[t][1]) if b is None else b[2] * b[3] for t, b in boxes.items())
        return self.costs[key]


def alike(a, b, mesh_a, mesh_b):
    """Whether placing `b` copies as placing `a` does: the same mesh, class, scale, materials, archetype and flags,
    shown, and no part of an assembly."""
    return (mesh_a == mesh_b and a.get('actorClass') == b.get('actorClass') and not b.get('hidden')
            and all(abs(x - y) < 1e-3 for x, y in zip(a.get('scale') or [1, 1, 1], b.get('scale') or [1, 1, 1]))
            and a.get('materials') == b.get('materials') and a.get('archetype') == b.get('archetype')
            and (a.get('pieceFlags') or {}).get('collides') == (b.get('pieceFlags') or {}).get('collides')
            and (a.get('pieceFlags') or {}).get('roles') == (b.get('pieceFlags') or {}).get('roles')
            and not b.get('partner') and not b.get('prefab'))


def full_mesh(scene, o):
    return (scene.s['meshes'].get(o.get('mesh')) or {}).get('name')


def copied(document, lighter):
    """The placings the project copies whole (one record each: no assembly, no made piece, no effect or sound), by the
    placing a generator names: {(package, actor short name): copies}. A record copied from a lighter placing kept in
    `lighter` counts for the placing it stands for."""
    back = {(part['package'].casefold(), game_scene.short(part['actor'])): key for key, part in (lighter or {}).items()}
    out = collections.Counter()
    for a in document.get('added') or []:
        f = a.get('from') or {}
        if not f.get('package') or a.get('generated') or a.get('kind') or a.get('template') or a.get('prefab') or a.get('partner'):
            continue
        if f.get('level', 'base') != 'base':
            continue
        key = (f['package'], game_scene.short(f['actor']))
        original = back.get((key[0].casefold(), key[1]))
        out[tuple(original.split(':', 1)) if original else key] += 1
    return out


def lightest(used, scenes, weigh, lighter=None):
    """For each placing copied: dict(package, actor, mesh, copies, now (texels a copy of the placing in use carries),
    original (a copy of the placing named), best (the lightest alike placing: dict(package, object, texels)), saving
    (texels saved over all copies by the best), worth (whether it is worth switching)). `scenes`: {map: Scene} of the
    prepared maps; `weigh(package, actor)`: texels or None."""
    rows = []
    lighter = lighter or {}
    for (package, actor), n in sorted(used.items()):
        scene = scenes.get(str(package).casefold())
        me = scene.by.get(actor) if scene else None
        original = weigh(package, actor)
        kept = lighter.get('%s:%s' % (package, actor))
        now = weigh(kept['package'], kept['actor']) if kept else original
        row = dict(package=package, actor=actor, mesh=scene.mesh(me) if me else None, copies=n, original=original,
                   now=now, kept=dict(package=kept['package'], actor=game_scene.short(kept['actor'])) if kept else None,
                   best=None, saving=0, worth=False)
        if me is None or original is None:
            row['why'] = ('its map is not prepared here' if scene is None else 'its map has no such placing' if me is None
                          else 'the game install has no package of its map')
            rows.append(row)
            continue
        want = full_mesh(scene, me)
        best = (original, package, me)
        for name, other in scenes.items():
            for o in other.objs:
                if o['actor'] == me['actor'] and other is scene:
                    continue
                if not alike(me, o, want, full_mesh(other, o)):
                    continue
                c = weigh(other.map, o['actor'])
                if c is not None and c < best[0]:
                    best = (c, other.map, o)
        if best[2] is not me:
            row['best'] = dict(package=best[1], actor=game_scene.short(best[2]['actor']), texels=best[0], object=best[2])
            row['saving'] = n * ((now if now is not None else original) - best[0])
            row['worth'] = best[0] <= LIGHTER_SHARE * original and original - best[0] >= LIGHTER_TEXELS
        rows.append(row)
    return sorted(rows, key=lambda r: -(r['copies'] * (r['now'] or 0)))


def keep_lighter(kept, rows):
    """The lighter placings worth switching to put in a map's sources (`kept`: piece_sources.Sources.kept), keyed by
    the placing they stand for, as Sources.lighter reads them: [keys changed]."""
    import piece_sources
    changed = []
    for r in rows:
        b = r.get('best')
        if not (b and r.get('worth')) or r.get('kept') == dict(package=b['package'], actor=b['actor']):
            continue
        kept.setdefault('lighter', {})['%s:%s' % (r['package'], r['actor'])] = piece_sources.part_of(b['object'], b['package'])
        changed.append('%s:%s' % (r['package'], r['actor']))
    return changed


def unprepared_maps(ws, scenes):
    """The install's maps with pieces (the piece library's donors of the base role) that are not prepared here:
    [names], or None when the library has not been read."""
    import library
    try:
        index = library.load_index(ws.cache)
    except (OSError, ValueError):
        return None
    if not index:
        return None
    maps = {d.get('package') for d in index.get('donors') or [] if d.get('role', 'base') == 'base' and d.get('package')}
    return sorted((m for m in maps if m.casefold() not in scenes), key=str.casefold)


def run_lightest(args):
    import piece_sources
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    pid = folder.record()['id']
    document, data = map_runs.saved_file(ws, None, pid)
    run = map_runs.run_for(folder, document, data)
    result = Result('sources lightest', args.key)
    result.revision, result.run = document.get('revision'), run.name
    sources = piece_sources.Sources(folder.sources_file)
    used = copied(document, sources.kept.get('lighter'))
    if not used:
        result.summary = 'The project copies no whole piece of one part: nothing to weigh.'
        return result
    import catalogue
    try:
        maps = catalogue.load_catalogue(ws.cache, allow_empty=True)['maps']
    except (OSError, ValueError) as error:
        raise Stop(UNAVAILABLE, 'the workspace\'s cache can\'t be read (%s)' % error)
    scenes = {}
    for name, entry in maps.items():
        if entry.get('root'):
            try:
                scenes[name.casefold()] = game_scene.open_scene(ws, name)
            except Stop:
                continue
    weigher = Weigher(ws)
    progress('weighing %d placing(s) against their like in %d prepared map(s)' % (len(used), len(scenes)))
    rows = lightest(used, scenes, weigher.cost, sources.kept.get('lighter'))
    unprepared = unprepared_maps(ws, scenes)
    result.data.update(prepared=len(scenes), unprepared=unprepared)
    if unprepared is not None:
        result.note('weighed-against', 'weighed against the %d map(s) prepared in this workspace only; %d map(s) of the '
                    'install with pieces are not prepared%s' % (
                        len(scenes), len(unprepared), ', and preparing more (mapmaker prepare <map>) may find lighter placings'
                        if unprepared else ''))
    lines, applied = [], []
    for r in rows:
        if r.get('why'):
            result.skip('not-weighed', '%s:%s (%d copies) was not weighed: %s' % (r['package'], r['actor'], r['copies'], r['why']),
                        '%s:%s' % (r['package'], r['actor']))
            continue
        b = r['best']
        lines.append('%8.2f M  x%-3d %-22s %-26s %-24s %8d a copy%s' % (
            r['copies'] * (r['now'] or 0) / 1e6, r['copies'], r['package'][:22], r['actor'][:26], (r['mesh'] or '?')[:24], r['now'] or 0,
            '  -> %s:%s %d (saves %.2f M)' % (b['package'], b['actor'], b['texels'], r['saving'] / 1e6) if b and r['worth']
            else '  (the lightest of its kind)' if not b else '  (the lightest, %s:%s at %d, saves too little)' % (b['package'], b['actor'], b['texels'])))
        if b and r['worth']:
            result.note('lighter', '%s:%s: %d copies carry %d texels each; %s:%s carries %d (saves %.2f M texels)' % (
                r['package'], r['actor'], r['copies'], r['now'], b['package'], b['actor'], b['texels'], r['saving'] / 1e6),
                '%s:%s' % (r['package'], r['actor']))
    if args.apply:
        if folder.record()['id'] != pid or map_runs.saved_file(ws, None, pid)[1] != data:
            from command_results import CONFLICT
            raise Stop(CONFLICT, 'The save changed while weighing pieces. Run sources lightest again.')
        applied = keep_lighter(sources.kept, rows)
    if applied:
        sources.save()
        result.keep(folder.sources_file, 'the map\'s sources, with the lighter placings kept')
    total = sum(r['copies'] * (r['now'] or 0) for r in rows)
    after = sum(r['copies'] * (r['best']['texels'] if r['best'] and r['worth'] else (r['now'] or 0)) for r in rows)
    result.data.update(rows=[{k: v for k, v in r.items() if k != 'best'} | ({'best': {k: v for k, v in r['best'].items() if k != 'object'}}
                                                                           if r['best'] else {}) for r in rows],
                       texels=total, texelsAfter=after, applied=applied)
    result.summary = ('The copies carry %.1f M texels of lighting; with the lighter placings, %.1f M.\n' % (total / 1e6, after / 1e6)
                      + '\n'.join(lines))
    if applied:
        result.next = 'mapmaker generate %s (its pieces of one part now copy the lighter placings), then build and check again' % args.key
    elif any(r['worth'] for r in rows):
        result.next = 'mapmaker sources lightest %s --apply keeps the lighter placings for the next generate' % args.key
    return result


def add_commands(commands):
    commands.group('check', 'Check a map: its saved project, or its build')
    p = commands.leaf('light', run_check_light, 'A piece\'s baked light and saved properties in the newest build, beside the '
                      'game\'s own', group='check', description=__doc__.split('\n\n')[2])
    p.add_argument('key', help='the map\'s key')
    p.add_argument('mesh', nargs='+', help='words the mesh\'s name must all hold (any case)')
    p.add_argument('--props', type=int, default=0, metavar='N', help='also the saved properties of the first N pieces, '
                   'here and in each game map (kept in the run\'s report)')
    p.add_argument('--build-run', metavar='<run>', help=project_checks.BUILD_RUN_HELP)
    p = commands.leaf('size', run_check_size, 'Measure the build folder and installed files or forecast assets in the saved project', group='check',
                      description=__doc__.split('\n\n')[3])
    p.add_argument('key', help='the map\'s key')
    which = p.add_mutually_exclusive_group()
    which.add_argument('--build-run', metavar='<run>', help=project_checks.BUILD_RUN_HELP)
    which.add_argument('--forecast', action='store_true',
                       help='estimate assets and both paint resolutions (data.forecast) and show previous measured bytes when available (data.lastBuild)')
    commands.group('sources', 'The pieces a map copies from: resolved and measured')
    p = commands.leaf('lightest', run_lightest, 'For each piece the map copies, the lightest placing of it in the prepared '
                      'maps', group='sources', description=__doc__.split('\n\n')[4])
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--apply', action='store_true', help='keep the lighter placings in the map\'s sources.json for the next generate')
