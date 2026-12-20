"""Game materials named on made pieces' zones, for the Build (the asset library plan, 4.4 and 11.2; stage M2's second
half). Build calls these three steps; the compile between them is zone_edits.py's.

  capture(doc, cache, game, imported)   the table of the materials the document names, taken once as the attempt
                                        starts (material_source.capture), or None where it names none: the compile
                                        judges them from it alone, so a scan finishing mid-build changes nothing
  choose(natives, table, base, cooked, game, imported)   each named slot's material and destroyed twin given its source
                                        in the map being built (material_source.choose_named: the map's own, an
                                        always-loaded package's, the lightest holder; a twin from its intact's map),
                                        in place on the native edit's copies (`materialSlots` rows); a material no
                                        source is had for is taken off its slots (the piece keeps its look's own there)
                                        and a twin none is had for left out (no entry: the named material is kept when
                                        broken). Returns dict(sources, left [{path, code, words, twinOf?}], bring (a
                                        source to bring into the map: the staging step must run))
  table(table, chosen, brought, report) the manifest's `namedMaterials` (the module's form below), from the capture,
                                        the choice, the staging step's report of what it brought (its
                                        `namedMaterials`: material_source.bring's) and the compile report's rows
  line(named)                           the build log's one line of what they add to the map

The manifest's `namedMaterials`: {version, indexed, stale, notes, materials [{path, how (here | startup | holder |
pinned), package, sha256, file, cls, bytes, objects (what its copy adds, as chosen), zones [{actor, zone}],
twinOf?}], maps [{package, sha256, paths, objectsBrought, objectsReused, bytes}], objects, bytes (brought, each
dependency once a map), leftOff [{path, code, words, twinOf?}]}. A holder's or pinned map's `file` and `sha256` are
what asset_pins.build_changes compares to call the build stale when the install changed (`material-source`).
"""
TABLE_VERSION = 1
SOURCE_KEYS = ('how', 'package', 'sha256', 'cls')


def starter_source(cooked):
    """Pin the tested holder even for an otherwise empty New map with no material index.
    The stager verifies its hash. The drawing writer checks the actual destination shader."""
    import starter_surface
    from library_donors import digest_of
    path = cooked / (starter_surface.HOLDER + '.upk')
    if not path.is_file():
        raise ValueError(f'Starter paint requires the tested material holder {path.name}.')
    return dict(how='holder', package=starter_surface.HOLDER, file=str(path), sha256=digest_of(path),
                cls='MaterialInstanceConstant')


def capture(doc, cache, game, imported=None):
    """The capture of the game materials `doc` names on its zones, or None where it names none."""
    import made_materials
    import material_source
    paths = made_materials.document_paths(doc)
    if not paths:
        return None
    return material_source.capture(cache, game, paths, imported)


def _rows(natives):
    # (a game material's rows: a material from pictures' names its asset, written by the Build: custom_materials.py)
    return [(c, r) for c in natives or [] for r in c.get('materialSlots') or [] if 'path' in r['material']]


def choose(natives, table, base, cooked, game, imported=None, *, starter=None):
    """The rows' sources, in place (the module's words)."""
    import material_source
    import transplant
    rows = _rows(natives)
    out = dict(sources={}, left=[], bring=False)
    if starter:
        import surface_paint
        out['sources'][surface_paint.MATERIAL] = starter
        out['bring'] = True
        for _, row in rows:
            if row['material']['path'] == surface_paint.MATERIAL:
                row['material']['source'] = {k: starter[k] for k in SOURCE_KEYS}
    if not rows:
        return out
    wanted = [r['material']['path'] for _, r in rows if 'source' not in r['material']]
    if wanted:
        schema = transplant.schema_module.Schema(transplant.schema_module.build(cooked))
        opened = {}

        def opener(package):
            if package.lower() not in opened:
                path = transplant.donor_file(cooked, package, imported)
                opened[package.lower()] = transplant.Donor(path, transplant.donor_schema(path, cooked, schema))
            return opened[package.lower()]
        dest = transplant.Destination(base)
        sources = material_source.choose_named(dest, list(dict.fromkeys(wanted)), table or {}, opener,
                                               startup=material_source.always_loaded(game))
        out['sources'].update(sources)
        gone = set()
        for c, r in rows:
            path = r['material']['path']
            s = sources.get(path)
            if s is None:
                continue
            if s['how'] == 'unavailable':
                if path not in gone:
                    gone.add(path)
                    out['left'].append(dict(path=path, code=s['code'], words=s['words']))
                r['gone'] = True
                continue
            r['material']['source'] = {k: s[k] for k in SOURCE_KEYS if s.get(k)}
            d = r.get('destroyed')
            if d:
                t = sources.get(d['path'])
                if t is None or t['how'] == 'unavailable':
                    if d['path'] not in gone:
                        gone.add(d['path'])
                        out['left'].append(dict(path=d['path'], twinOf=path, code=(t or {}).get('code', 'not-chosen'),
                                                words=(t or {}).get('words', 'no source was chosen for it')))
                    r['destroyed'] = None
                else:
                    r['destroyed']['source'] = {k: t[k] for k in SOURCE_KEYS if t.get(k)}
        for c in natives:
            if c.get('materialSlots'):
                kept = [r for r in c['materialSlots'] if not r.get('gone')]
                if kept:
                    c['materialSlots'] = kept
                else:
                    del c['materialSlots']
    out['bring'] = bool(starter) or brings(natives)
    return out


def brings(natives):
    """Whether a material the rows name is to be brought into the map (a source other than the map's own)."""
    return any((n.get('source') or {}).get('how') not in (None, 'here') for _, r in _rows(natives)
               for n in (r['material'], r.get('destroyed')) if n)


def table(capture_table, chosen, brought, report):
    """The manifest's `namedMaterials` (the module's form)."""
    capture_table = capture_table or {}
    zones, pictured = {}, {}
    for row in (report or {}).get('namedMaterials') or []:
        if row.get('status') == 'named' and isinstance(row['material'], dict):
            # (a material made from pictures: its zones listed by its id, its weight the manifest's assetWeight)
            m = row['material']
            pictured.setdefault(m.get('asset'), dict(asset=m.get('asset'), revision=m.get('revision'), zones=[]))[
                'zones'].append(dict(actor=row.get('actor'), zone=row['zone']))
            continue
        if row.get('status') == 'named':
            zones.setdefault(row['material'], []).append(dict(actor=row.get('actor'), zone=row['zone']))
            if row.get('destroyed'):
                zones.setdefault(row['destroyed'], [])
    twin_of = {t: p for p, t in (capture_table.get('twins') or {}).items()}
    materials = []
    for path, s in sorted((chosen or {}).get('sources', {}).items()):
        if s.get('how') == 'unavailable':
            continue
        materials.append(dict(path=path, how=s['how'], package=s.get('package'), sha256=s.get('sha256'), file=s.get('file'),
                              cls=s.get('cls'), bytes=s.get('bytes', 0), objects=s.get('objects', 0),
                              zones=zones.get(path, []), **({'twinOf': twin_of[path]} if path in twin_of else {})))
    maps = [dict(package=r['package'], sha256=r['sha256'], paths=r['paths'], objectsBrought=r['objectsBrought'],
                 objectsReused=r['objectsReused'], bytes=r['bytes']) for r in (brought or {}).get('rows') or []]
    return dict(version=TABLE_VERSION, indexed=bool(capture_table.get('indexed')), stale=bool(capture_table.get('stale')),
                notes=capture_table.get('notes') or [], materials=materials, maps=maps,
                objects=sum(m['objectsBrought'] for m in maps), bytes=sum(m['bytes'] for m in maps),
                imported=list((brought or {}).get('imported') or []), leftOff=list((chosen or {}).get('left') or []),
                **({'pictured': [pictured[k] for k in sorted(pictured)]} if pictured else {}))


def line(named):
    """The build log's line: what the named materials add to the map."""
    if not named or not named.get('materials'):
        return None
    here = sum(1 for m in named['materials'] if m['how'] == 'here')
    return ('named materials: %d (%d the map\'s own), brought from %d map%s: %d objects, %.1f KB' % (
        len(named['materials']), here, len(named['maps']), '' if len(named['maps']) == 1 else 's', named['objects'],
        named['bytes'] / 1024.0))


__all__ = ['TABLE_VERSION', 'brings', 'capture', 'choose', 'table', 'line']
