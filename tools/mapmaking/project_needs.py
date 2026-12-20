"""What a saved project or prefab needs of the maps it is made of, and whether a workspace holds each, decided from
what was observed. Nothing here reads a file or asks a server: editor_reads.py observes, this decides.

    rows = requirements(project, prefabs=[...])     # its base map, and every map its records take pieces from
    rows = requirements(prefab)                     # a prefab's: the maps its pieces come from
    judged = [judge(row, observed[row['package'].casefold()], '--editor <url>') for row in rows]

A requirement is {package, role ('base' or 'donor'), want (the SHA-256 the document names for it, or None), wants
({SHA-256: [who names it]}), records (how many records name it as where they come from), prefabs (the names of the
prefabs that hold pieces of it)}. A project names its base map's hash (`source.sha256`); a prefab names its donors'
(`donors`); a project's donors are named by the prefabs it pasted, where the editor still has them, and otherwise by
the file the user's editor reads under that name (the game's, or its imported map's), which `judge` takes then.

What is observed of a package (editor_reads.observe):
    game      the SHA-256 of the game install's file of that name, or None (the game has none)
    local     the SHA-256 of the workspace's own imported map of that name, or None
    editor    the user's editor's imported map of that name ({sha256, files, missing}), 'none' (it has none), 'unknown'
              (it could not say: no answer, or an editor that serves no imported map) or None (not asked)
    exports   a base map's: the SHA-256 of each export the workspace's cache holds of that map
    usable    a base map's: those the Build takes (an export of a recent enough exporter)
    library   a donor's: the SHA-256 the workspace's piece library read it at, None when the library lists it not, or
              'none' when the library was never read

A New map's base names a recipe (`blankBase`). blank_status reports it as 'generated', checked
against the local inputs and export. It never needs a remote map file.

A placed model (contracts section 26) needs its asset, not a map: its `from` is only a hint of the copy the compiler
chooses in the map being built, so it names no map here. Each asset a document places is a row of role 'asset':
{package (its id, as a row names what it needs), role, kind ('model'), id, revision (the newest revision its records
name), revisions, records, prefabs, want (None: a record names no content digest)}. `judge_asset` judges it against
what the workspace's assets hold of it (editor_reads.observe_assets: {state ('ok', 'missing', 'newer', 'unreadable'),
revision, digest, reason}): present when the workspace holds it in a state a Build takes (the Build takes its current
revision, the record's being the last seen), else missing or unavailable with what makes it present. Asked of the
user's editor too (asset_transfers.needs_rows: {state, revision, digest, fetch?, offer?, newer?, older?, other?}), a
model or a material the workspace lacks, or holds an older copy of, and the user's library holds is fetched (`asset
fetch <id> --editor`, a material's with `--type material`), and one the user's library lacks, or holds at an older
revision than the workspace's, adds `offer`: the `asset import <id> --editor --proposal` line publish and put wait for
(the workspace's own checks and builds do not).

A normal judged row adds origin ('game' or 'imported': a map the user brought into the editor, which keeps its own package
name and companion files), have (the hash the workspace holds it at, or None), state, why (words), next (the command
that makes it, or None) and blocked (what can't run in the workspace while it is not present):
    present      the workspace holds it at the hash wanted
    missing      the workspace has none of it, and `next` makes it
    changed      the workspace holds, or can be given, only another file than the one wanted: a changed base map or a
                 changed donor. `next` is given only where a step makes the wanted one (a piece library read before
                 the file changed); otherwise it stays another file
    unavailable  neither the game, the workspace nor the user's editor supplies it (or the editor could not say): what is
                 missing, how the user provides it, and what can't run. An unavailable map is never taken as an empty
                 one
"""

PRESENT, MISSING, CHANGED, UNAVAILABLE = 'present', 'missing', 'changed', 'unavailable'
STATES = (PRESENT, MISSING, CHANGED, UNAVAILABLE)
REFERENCES = ('from', 'donor')          # a record's keys naming the map it comes from: {package, ...}


def _short(digest):
    return (digest or 'none')[:12]


def named_packages(document):
    """{package folded: [the package as first written, how many records name it]} of the records of `document` that
    name a map as where they come from (a copy's `from`, a lane's `donor`, at any depth), and the sky dome its sun
    takes (`sun.dome.map`)."""
    found = {}

    def count(package):
        if isinstance(package, str) and package:
            found.setdefault(package.casefold(), [package, 0])[1] += 1

    def walk(value):
        if isinstance(value, dict):
            generated = value.get('generated')
            if isinstance(generated, dict) and generated.get('kind') == 'model':
                return          # (a model's `from` is a hint only: it asks for no map)
            if isinstance(generated, dict) and generated.get('kind') in ('shell', 'fracWall'):
                import paths
                paths.use('bake', 'viewer')
                import made_shell
                import wall_faces
                for look in made_shell.skin_looks(generated, (document.get('source') or {}).get('map')):
                    count(look['map'])
                try:
                    # (the record read as the Build reads it: each face's base and trims, its zones apart, so a face
                    # naming a material, or taking its trims from another look, still asks for that look's map)
                    import made_materials
                    built = generated if made_materials.problem(generated) else made_materials.stripped(generated)
                    for face in wall_faces.face_donors(built):
                        count(face['map'])
                except wall_faces.FaceError:
                    pass  # The compiler diagnoses an unknown mesh.
            for key in REFERENCES:
                ref = value.get(key)
                if isinstance(ref, dict) and isinstance(ref.get('package'), str):
                    count(ref['package'])
                    break
            for inner in value.values():
                if isinstance(inner, (dict, list)): walk(inner)
        elif isinstance(value, list):
            for inner in value: walk(inner)
    walk({k: v for k, v in document.items() if k != 'sun'} if isinstance(document, dict) else document)
    if isinstance(document, dict) and document.get('starterSurface'):
        # Even a starter-only map with no added copies stages a real foreign material.
        import paths
        paths.use('bake')
        import starter_surface
        count(starter_surface.HOLDER)
    dome = ((document.get('sun') or {}).get('dome') or {}) if isinstance(document, dict) and isinstance(document.get('sun'), dict) else {}
    if isinstance(dome, dict): count(dome.get('map'))
    return found


def _row(package, role):
    return dict(package=package, role=role, want=None, wants={}, records=0, prefabs=[])


def _named(row, digest, who):
    if isinstance(digest, str) and digest:
        row['wants'].setdefault(digest, [])
        if who not in row['wants'][digest]: row['wants'][digest].append(who)


def _settle(rows):
    for row in rows:
        row['want'] = next(iter(row['wants'])) if len(row['wants']) == 1 else None
    return rows


def requirements(document, prefabs=()):
    """What a project (its `source` names its base map) or a prefab (its `donors` name its maps) needs: rows as the
    module's notes say, the base first, then the donors by name. `prefabs`: documents of the prefabs the project
    pasted (its groups' `prefab` label), whose `donors` name the hash of a map the project's pieces come from."""
    rows, by = [], {}
    source = document.get('source') if isinstance(document.get('source'), dict) else None
    base_key = None
    if source is not None and isinstance(source.get('map'), str) and source['map']:
        base = _row(source['map'], 'base')
        if 'blankBase' in document:
            base['blankBase'] = document['blankBase']
        _named(base, source.get('sha256'), 'the project')
        base_key = source['map'].casefold()
        rows.append(base)
        by[base_key] = base
    named = named_packages(document)
    for key, (package, count) in sorted(named.items()):
        if key == base_key:
            by[key]['records'] = count
            continue
        row = by.setdefault(key, _row(package, 'donor'))
        row['records'] = count
    if source is None:
        # a prefab: its own list of maps names their hashes
        for donor in document.get('donors') or []:
            if isinstance(donor, dict) and isinstance(donor.get('package'), str) and donor['package']:
                row = by.setdefault(donor['package'].casefold(), _row(donor['package'], 'donor'))
                _named(row, donor.get('sha256'), 'the prefab')
    for prefab in prefabs:
        name = prefab.get('name') or prefab.get('id')
        for donor in prefab.get('donors') or []:
            if not isinstance(donor, dict) or not isinstance(donor.get('package'), str): continue
            row = by.get(donor['package'].casefold())
            # (a prefab's pieces of the project's own base map are the base's: its export is the one they come from)
            if row is None or row['role'] != 'donor': continue
            _named(row, donor.get('sha256'), 'prefab %s' % name)
            if name not in row['prefabs']: row['prefabs'].append(name)
    rows += sorted((r for r in by.values() if r['role'] == 'donor'), key=lambda r: r['package'].casefold())
    return (_settle(rows) + asset_requirements(document, prefabs) + pictured_requirements(document)
            + material_requirements(document))


def pictured_requirements(document):
    """The materials made from pictures a project's or a prefab's made pieces name on their zones, a row each by id:
    {package (its id), role 'asset', kind 'material', id, revision, revisions, records, prefabs, want None}, judged as a
    model's is (judge_asset) against the workspace's assets."""
    import paths
    paths.use('viewer')
    import made_materials
    out = []
    for aid, revisions in made_materials.document_assets(document).items():
        records = sum(1 for rec in list(document.get('added') or []) + list(document.get('pieces') or [])
                      if isinstance(rec, dict) and isinstance(rec.get('generated'), dict)
                      and aid in made_materials.document_assets(dict(added=[rec])))
        out.append(dict(package=aid, role='asset', kind='material', id=aid, revision=revisions[-1], revisions=revisions,
                        records=records, prefabs=[], want=None, wants={}))
    return out


def material_requirements(document):
    """The game materials a project (its `added`) or a prefab (its `pieces`) names on its made pieces' zones
    (tools/viewer/made_materials.py), a row each by path: {package (its path), role 'material', kind 'game material',
    id, records (the pieces naming it), zones [zone names], want None}. A piece whose materials the rule refuses names
    nothing (the compiler leaves it out with its reason)."""
    import paths
    paths.use('viewer')
    import made_materials
    by = {}
    for rec in list(document.get('added') or []) + list(document.get('pieces') or []):
        g = rec.get('generated') if isinstance(rec, dict) else None
        if not isinstance(g, dict) or g.get('kind') not in made_materials.KINDS or made_materials.problem(g):
            continue
        seen = set()
        for zone, entry in made_materials.named(g):
            path = made_materials.path_of(entry)
            if not path:
                continue
            row = by.setdefault(path, dict(package=path, role='material', kind='game material', id=path, records=0, zones=[],
                                           prefabs=[], want=None, wants={}))
            if path not in seen:
                row['records'] += 1
                seen.add(path)
            if zone not in row['zones']:
                row['zones'].append(zone)
    return [by[k] for k in sorted(by)]


def judge_material(row, table):
    """A game material's requirement judged against the workspace's capture of it (`table`: material_source.capture
    from the workspace's cache and install): present where a map of the install (or the workspace's imported maps)
    holds it; missing where the cache has no index of the game's materials (`next` makes it); unavailable where no map
    holds it. Nothing is blocked: the Build leaves a material it can't have off, the zone keeping its look's own."""
    out = dict(row, origin='game', have=None, state=None, why=None, next=None, blocked=None)
    if not (table or {}).get('indexed'):
        note = ((table or {}).get('notes') or [{}])[0]
        out.update(state=MISSING, why='the workspace\'s cache has no index of the game\'s materials, so whether the install '
                   'holds %s is not known (%s)' % (row['id'], note.get('words', '')), next='mapmaker looks material --scan',
                   blocked='the zones naming it keep their look\'s own material in a build until it is known')
        return out
    entry = (table.get('entries') or {}).get(row['id'])
    if entry and entry.get('holders'):
        holder = entry['holders'][0]
        out.update(state=PRESENT, have=holder.get('package'), origin='imported' if entry.get('imported') else 'game',
                   why='%s holds %s (%d map%s in all)' % (holder.get('package'), row['id'], len(entry['holders']),
                                                          '' if len(entry['holders']) == 1 else 's'))
        return out
    out.update(state=UNAVAILABLE, why='no map of the install or the workspace\'s imported maps holds %s' % row['id'],
               provide='name another material (mapmaker looks material --on wall|floor|ground), or bring in the map that '
                       'holds it (mapmaker import)', blocked='the zones naming it keep their look\'s own material in a build')
    return out


def asset_requirements(document, prefabs=()):
    """The assets a project (its `added`) or a prefab (its `pieces`) places, a row each (the module's notes), by id; a
    request the compiler's rule refuses names nothing (the compiler leaves it out with its reason)."""
    import paths
    paths.use('viewer')
    import asset_refs
    by = {}
    for rec in list(document.get('added') or []) + list(document.get('pieces') or []):
        g = rec.get('generated') if isinstance(rec, dict) else None
        if not isinstance(g, dict) or g.get('kind') != 'model' or asset_refs.model_problem(g):
            continue
        ref = g['model']
        row = by.setdefault(ref['asset'], dict(package=ref['asset'], role='asset', kind='model', id=ref['asset'], revision=None,
                                               revisions=[], records=0, prefabs=[], want=None, wants={}))
        row['records'] += 1
        if ref['revision'] not in row['revisions']:
            row['revisions'] = sorted(row['revisions'] + [ref['revision']])
        row['revision'] = row['revisions'][-1]
    return [by[k] for k in sorted(by)]


def judge_asset(row, seen, theirs=None):
    """An asset's requirement judged against what the workspace's assets hold of it (`seen`, the module's notes) and,
    when the user's editor was asked, what their library holds (`theirs`): the row with have (the content digest held,
    or None), state, why, next, blocked, library (`theirs`) and offer (the step publishing waits for, or None)."""
    out = dict(row, origin='workspace', have=None, state=None, why=None, next=None, blocked=None, digest=None,
               library=theirs, offer=(theirs or {}).get('offer'))
    state = (seen or {}).get('state', 'missing')
    blocked = ('the %d placement(s) of %s, which compile and build leave out (model-missing); the project keeps them'
               % (row['records'], row['id']))
    if row['kind'] == 'material':
        # (a material from pictures: its zones keep their look's own until it is had; nothing is left out)
        blocked = ('the zones of the %d piece(s) naming %s, which a build leaves to their look\'s own material '
                   '(custom-material-missing)' % (row['records'], row['id']))
        state = (seen or {}).get('state', 'missing')
        if state == 'missing' and not (theirs or {}).get('fetch'):
            out.update(state=MISSING, blocked=blocked, why='the workspace has no material %s (its records name revision '
                       '%s)%s' % (row['id'], row['revision'], '' if theirs is None else '; the user\'s library %s' % (
                           'has none of it' if theirs.get('state') == 'none' else 'could not say')),
                       next='mapmaker asset new material %s --colour <the colour picture> ... (the pictures the user has)'
                       % row['id'])
            return out
    there = '' if theirs is None else '; the user\'s library %s' % (
        'has none of it' if theirs.get('state') == 'none' else 'could not say' if theirs.get('state') == 'unknown' else
        'holds it at revision %s, %s' % (theirs.get('revision'), 'older than the workspace\'s' if theirs.get('older') else
                                         'newer than the workspace\'s copy' if theirs.get('newer') else
                                         'another %s of its id' % row['kind'] if theirs.get('other') else 'the same'))
    if state == 'ok':
        out.update(have=seen.get('digest'), digest=seen.get('digest'), state=PRESENT, why='the workspace holds the %s %s at '
                   'revision %s (%s)%s%s' % (row['kind'], row['id'], seen.get('revision'), _short(seen.get('digest')),
                                             '; its records name revision %s, and a Build takes the one held' % row['revision']
                                             if seen.get('revision') != row['revision'] else '', there))
        if (theirs or {}).get('newer'):
            # (theirs is a newer revision of the workspace's copy: asset fetch copies it, a model's or a material's)
            out['next'] = theirs.get('fetch')
        return out
    if state == 'missing':
        fetch = (theirs or {}).get('fetch')
        out.update(state=MISSING, blocked=blocked, why='the workspace has no %s %s (its records name revision %s)%s' % (
            row['kind'], row['id'], row['revision'], there),
            next=fetch or ('mapmaker asset import <the %s\'s .glb> --id %s (the file the user has)%s' % (
                row['kind'], row['id'], '' if theirs is not None else ', or, if it is one of the user\'s models, mapmaker '
                'asset fetch %s --editor' % row['id'])))
        return out
    out.update(state=UNAVAILABLE, blocked=blocked, why='the workspace\'s %s %s %s%s' % (
        row['kind'], row['id'], 'was saved by a newer editor' if state == 'newer' else 'can\'t be read',
        ' (%s)' % seen['reason'] if seen.get('reason') else ''),
        provide='run the newer editor\'s mapmaker, or import the file again under another id' if state == 'newer'
        else 'mapmaker asset check %s says what is wrong' % row['id'])
    return out


def blank_status(row, requirements, error, key):
    """A recipe is satisfied by matching local game files and a prepared derived package.
    It must never suggest copying game-derived assets from another editor."""
    out = dict(row, origin='generated', requirements=requirements, have=None, next=None,
               blocked='opening, compiling and building the New map project')
    if error:
        return dict(out, state=UNAVAILABLE, why=error)
    if requirements.get('package'):
        out['have'] = requirements.get('sha256')
    if requirements['ready']:
        return dict(out, state=PRESENT, blocked=None, why='matching starting package and export are ready')
    return dict(out, state=MISSING, why='the local starting package or its export needs preparing',
                next='mapmaker prepare --blank %s --no-library' % (key or '<key>'))


def _blocked(row):
    if row['role'] == 'base':
        return 'mapmaker prepare, compile, build, and every check and picture of a map on %s' % row['package']
    return ('the %d record(s) of pieces from %s, which compile and build leave out (donor-missing, donor-changed)'
            % (row['records'], row['package']) if row['records'] else 'the pieces of %s in a paste or a test' % row['package'])


def _prepare(row):
    return 'mapmaker prepare %s' % row['package'] if row['role'] == 'base' else 'mapmaker prepare'


def judge(row, seen, editor):
    """A requirement judged against what was observed of its package (`seen`, the module's notes): the row with
    origin, have, state, why, next and blocked. `editor`: how a next step names the user's editor (`--editor <url>`)."""
    out = dict(row, origin=None, have=None, state=None, why=None, next=None, blocked=None)
    package, role = row['package'], row['role']
    what = 'the base map' if role == 'base' else 'the donor map'
    game, local, remote = seen.get('game'), seen.get('local'), seen.get('editor')
    out['origin'] = 'game' if game else 'imported' if (local or isinstance(remote, dict)) else None
    if out['origin'] == 'imported' and isinstance(remote, dict):
        out['files'] = [f['file'] for f in remote.get('files') or []] + [f['file'] for f in remote.get('missing') or []]

    def done(state, why, next=None):
        out.update(state=state, why=why, next=next, blocked=None if state == PRESENT else _blocked(row))
        return out

    if len(row['wants']) > 1:
        return done(CHANGED, 'two files of %s are named: %s' % (package, '; '.join(
            '%s by %s' % (_short(d), ', '.join(who)) for d, who in row['wants'].items())))
    if role == 'donor' and seen.get('unconverted') and not game:
        return done(UNAVAILABLE, '%s is an unconverted Enemy Unknown map. The piece library requires conversion '
                    'for Enemy Within. Preparing it again cannot add these pieces.' % package)
    supply = game or local
    expected = row['want'] or supply or (remote.get('sha256') if isinstance(remote, dict) else None)
    # what the workspace holds of it
    if role == 'base':
        usable, exports = seen.get('usable') or [], seen.get('exports') or []
        out['have'] = expected if expected in usable else next((d for d in sorted(exports) if d != expected), None)
    else:
        library = seen.get('library')
        out['have'] = library if library not in (None, 'none') else None
    if expected is None:
        return _unavailable(out, row, remote, done)
    # (present only when what was read here and the file a build reads are both the one wanted: an export or a piece
    # library read before the game's file changed compiles, and the Build then reads another file)
    if out['have'] == expected and supply == expected:
        return done(PRESENT, '%s %s is here at %s' % (what, package, _short(expected)))
    held = ''
    if role == 'base' and expected in (seen.get('exports') or []) and expected not in (seen.get('usable') or []):
        held = ' (its export here is of an older exporter)'
    elif out['have'] == expected:
        held = ' (what the workspace read of it is of that file, from before it changed)'
    elif out['have'] is not None:
        held = (' (the workspace\'s cache holds an export of another file of it, %s)' if role == 'base' else
                ' (the workspace\'s piece library read another file of it, %s)') % _short(out['have'])
    elif role == 'donor' and seen.get('library') == 'none':
        held = ' (the workspace\'s piece library was never read)'
    if supply == expected:
        where = 'the game' if game else 'the workspace\'s imported maps'
        state = CHANGED if out['have'] is not None else MISSING
        return done(state, '%s%s %s (%s) is not prepared here%s; %s has it' % (
            'a changed donor: ' if state == CHANGED and role == 'donor' else '', what, package, _short(expected), held, where),
            _prepare(row))
    if supply is not None:
        holder = 'the game\'s %s' % package if game else 'the workspace\'s imported %s' % package
        return done(CHANGED, '%s%s is another file (%s) than the one %s names (%s)%s: it is not made here' % (
            'a changed donor: ' if role == 'donor' else 'the base map changed: ', holder, _short(supply),
            ', '.join(row['wants'].get(expected) or ['the user\'s editor']), _short(expected), held))
    # only the user's editor may have it: a map imported there
    if isinstance(remote, dict):
        if remote.get('missing'):
            return _incomplete(out, row, remote, done)
        if remote.get('sha256') == expected:
            fetch = 'mapmaker fetch-map %s --sha256 %s %s' % (package, expected, editor)
            return done(MISSING, '%s %s is a map the user imported into the editor (%s): this workspace has no copy of it%s'
                        % (what, package, _short(expected), held), '%s, then %s' % (fetch, _prepare(row)))
        return done(CHANGED, '%sthe user\'s imported %s is another file now (%s) than the one %s names (%s)' % (
            'a changed donor: ' if role == 'donor' else 'the base map changed: ', package, _short(remote.get('sha256')),
            ', '.join(row['wants'].get(expected) or ['the project']), _short(expected)))
    return _unavailable(out, row, remote, done)


def _unavailable(out, row, remote, done):
    package = row['package']
    if remote == 'unknown':
        words = ('neither the game nor this workspace has %s, and the user\'s editor could not say whether it has it as an '
                 'imported map' % package)
    elif remote is None:
        words = 'neither the game nor this workspace has %s (the user\'s editor was not asked)' % package
    else:
        words = 'neither the game, this workspace nor the user\'s editor has %s' % package
    out['provide'] = ('the user imports %s into the editor again (the Open window\'s Imported maps) from the file they '
                      'have, or gives you that .upk with its companion files' % package)
    return done(UNAVAILABLE, '%s (%s): %s. Nothing is made of it here' % (words, ', '.join(
        '%s named by %s' % (_short(d), ', '.join(who)) for d, who in row['wants'].items()) or 'no hash named', out['provide']))


def _incomplete(out, row, remote, done):
    package = row['package']
    gone = ', '.join(f['file'] for f in remote['missing'])
    out['provide'] = ('the user puts %s back into the folder of %s in the editor\'s imported maps, or imports %s again in '
                      'the editor (the Open window\'s Imported maps) from the file they have' % (gone, package, package))
    return done(UNAVAILABLE, 'the user\'s editor has %s as an imported map, but without %s, which its record names: it is '
                'never copied in part. %s' % (package, gone, out['provide']))


def summary(rows):
    """{state: how many} of judged rows, every state named."""
    return {state: sum(1 for r in rows if r['state'] == state) for state in STATES}
