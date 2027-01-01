"""Library rows, ranking and deterministic donor merge and removal."""
import datetime
import re

from library_records import LINKED


INDEX_VERSION = 11      # 2: an entry says what blocks it (`blocked`), and the family gate is the compiler's;
                        # 3: scanned with the families EXP-39 switched on, and assemblies are one entry each;
                        # 4: with cars and framed doors switched on (EXP-40 run 1); 5: and ladders (run 2);
                        # 6: an entry says how it is brought when that waits for a check (`held`);
                        # 7: vans come with their buildings, and EXP-41's two ways are switched on;
                        # 8: vans switched on (EXP-42); 9: the base maps' effects and ambient sounds (FX4: the
                        # number itself stayed 8 until FX6b); 10: the base maps' lens flares (FX6b); 11: what an
                        # effect's particles play in the game (`sounds`, `soundKind`: the fires that crackle are
                        # listed under Sounds too)


KINDS = {'XComDestructibleActor': 'Destructible', 'XComLevelActor': 'Scenery', 'StaticMeshActor': 'Scenery',
         'XComOpacityFadeLevelActor': 'Scenery',
         'XComFracLevelActor': 'Fracturing', 'XComDecoFracLevelActor': 'Fracturing',
         'XComInteractiveLevelActor': 'Door', 'KAsset': 'Physics', 'XComLadder': 'Ladder',
         'XComCollectible': 'Collectible'}


# properties whose cut references to other pieces leave a piece whole: the list of what it takes down with it
LOOSE_LINKS = ('AffectedChildren',)


# the entries that are effects, ambient sounds and lens flares (no mesh: effect(), not piece(), reads them)
EFFECT_FAMILIES = ('effect', 'sound', 'flare')
# what an effect, sound or flare entry says of itself beside the mesh entries' fields
EFFECT_FIELDS = ('system', 'emitters', 'lit', 'startsOn', 'scripted', 'waves', 'seconds', 'cue', 'sharedCue', 'flare',
                 'colour', 'sounds', 'soundKind')


def now():
    return datetime.datetime.now().isoformat(timespec='seconds')


def effect_reason(piece, families, placeable=None):
    """reason_of for an effect, sound or lens flare: 'unavailable' (the editor can't bring it: its own map's data says why),
    'closure' (something it needs can't be brought, or it names something of its map that doesn't come with it) or
    'family' (the compiler's gate, FOREIGN_FAMILIES or `placeable`, which an experiment's build lifts)."""
    if placeable is None:
        import compiler
        placeable = compiler.FOREIGN_FAMILIES
    if piece.get('reason'):
        return 'unavailable', 'It can\'t be brought into another map: %s.' % piece['reason']
    if lacking(piece):
        return 'closure', lacking(piece)
    if piece.get('refused'):
        m = (re.search(r': an? ([A-Za-z0-9_]+) has \d+ bytes of native data', piece['refused'])
             or re.search(r'\(([A-Za-z0-9_]+)\)', piece['refused']))
        return 'closure', ('It needs %s, which can\'t be brought into another map yet.'
                           % ('an object of class ' + m.group(1) if m else 'an object'))
    if piece.get('cuts'):
        return 'closure', ('It names %s of its own map, which doesn\'t come with it.'
                           % ' and '.join(piece['cuts']))
    family = piece['kind']
    if family not in placeable or not families.get(family, {}).get('builds'):
        what = families.get(family, {}).get('what') or 'a kind with no build recipe'
        return 'family', 'It is %s: these come from other maps with a later step.' % what
    return None, None


def reason_of(piece, family, families, placeable=None):
    """Why a piece can't be placed in another map yet: (what blocks it, the sentence), or (None, None). What blocks
    it is 'assembly' (it is linked to other pieces), 'hidden', 'closure' (something it needs can't be brought), or
    'family': nothing but the compiler's gate (FOREIGN_FAMILIES, or FOREIGN_ASSEMBLIES for an assembly; `placeable`
    in its place), which an experiment's build can lift."""
    whole = piece.get('assembly')
    if placeable is None:
        import compiler
        placeable = compiler.FOREIGN_ASSEMBLIES if whole else compiler.FOREIGN_FAMILIES
    # (a fracturing piece's cut references are its columns' lists of the pieces beside it, which the Build drops and
    # rebuilds for where the copy stands: no assembly; a whole assembly's are its glass's lists of its neighbours)
    # (a prop's list of the pieces it takes down with it, AffectedChildren, is emptied: it stands and breaks alone)
    loose = bool(piece.get('links')) and set(piece['links']) <= set(LOOSE_LINKS)
    if not whole and (piece['partner'] or (family != 'fracturing' and not loose and set(piece['cuts']) & set(LINKED))):
        return 'assembly', ('It is linked to other pieces (a car\'s body and its glass, a prop and what it turns '
                            'into): assemblies from other maps come with a later step.')
    if piece['hidden']:
        return 'hidden', 'It is hidden in its own map (a helper, not something to see).'
    if lacking(piece):
        return 'closure', lacking(piece)
    if piece['refused']:
        m = (re.search(r': an? ([A-Za-z0-9_]+) has \d+ bytes of native data', piece['refused'])
             or re.search(r'\(([A-Za-z0-9_]+)\)', piece['refused']))
        return 'closure', ('It needs %s, which can\'t be brought into another map yet.'
                           % ('an object of class ' + m.group(1) if m else 'an object'))
    if family not in placeable or not families.get(family, {}).get('builds'):
        what = families.get(family, {}).get('what') or 'a piece of a kind with no build recipe'
        return 'family', 'It is %s: pieces of this kind from other maps come with a later step.' % what
    import compiler
    if set(held_by(piece, family)) & set(compiler.FOREIGN_UNCHECKED):
        return 'check', 'Brought as any other piece.'
    return None, None


def lacking(piece):
    """The reason for a piece of a map of Enemy Unknown's format that saves what Enemy Within's classes lack
    (scan_donor's refusal, transplant.undeclared), or None."""
    import transplant
    refused = piece.get('refused') or ''
    if not refused.startswith(transplant.UNDECLARED):
        return None
    return ('It saves what Enemy Within\'s classes lack (%s): it can\'t be brought into another map.'
            % refused[len(transplant.UNDECLARED):])


def held_by(piece, family='', whole=None):
    """The ways a piece is brought that the compiler may hold for a game check (compiler.FOREIGN_UNCHECKED): 'links'
    (its list of other pieces is emptied), 'prefab' (its Prefab comes as a shell)."""
    out = []
    if not piece.get('assembly') and family != 'fracturing' and set(piece['cuts']) & set(LINKED) and piece.get('links'):
        out.append('links')
    if piece.get('shelled'):
        out.append('prefab')
    return out


def build_index(results, seconds=None):
    """The index from scan_donor's results."""
    import compiler
    from export import EXPORT_VERSION
    listed, failed, entries = [], [], {}
    for r in sorted(results, key=lambda r: r['package'].lower()):
        if 'error' in r:
            failed.append(dict(package=r['package'], role=r['role'], error=r['error'],
                               **({'imported': True} if r.get('imported') else {})))
            continue
        number = len(listed)
        listed.append(_listed(r))
        # each piece, effect, sound and flare (scan_effects): one entry per recipe
        for piece, family, blocked, reason, is_effect in _rows(r):
            e = entries.setdefault(piece['key'], dict(count=0, donors=set(), floorMaps=set(), best=None))
            e['count'] += 1
            e['donors'].add(number)
            if piece.get('floor') and not is_effect:
                e['floorMaps'].add(number)
            # the exemplar (_rank): a game map's before an imported map's, then a placeable one before any other (then
            # one only the family gate holds back), then the fewest bytes brought, then by name
            rank = _rank(r, piece, blocked)
            if e['best'] is None or rank < e['best'][0]:
                e['best'] = (rank, r['package'], piece, family, reason, blocked, is_effect)
    out = []
    for e in entries.values():
        rank, package, piece, family, reason, blocked, is_effect = e['best']
        where, floor_maps = sorted(e['donors']), sorted(e['floorMaps'])
        out.append(dict(_described(piece, family, is_effect), placed={'maps': len(where), 'count': e['count'], 'in': where},
                        **({'floorMaps': floor_maps} if floor_maps else {}),
                        **_sourced(family, package, piece, reason, blocked, rank[0])))
    out.sort(key=lambda e: (e['name'].lower(), e['key']))
    # Old indexes stay usable for existing projects. Set the marker only when scanning all the listed donors.
    return dict(version=INDEX_VERSION, exporterVersion=EXPORT_VERSION, scannedAt=now(), seconds=seconds, floorKinds=1,
                destroyedLooks=1, donors=listed, failed=failed, entries=out)


def _listed(r):
    """A scanned donor as the index lists it."""
    return dict(package=r['package'], role=r['role'], sha256=r['sha256'], size=r['size'], mtime=r['mtime'],
                pieces=len(r['pieces']), effects=len(r.get('effects') or []), **({'imported': True} if r.get('imported') else {}))


def _rank(r, piece, blocked):
    """A copy's rank as its entry's exemplar (the lowest wins): a game map's before an imported map's, a placeable
    one before any other (then one only the family gate holds back), the fewest bytes brought, then by name."""
    closure = piece['closure']
    return (bool(r.get('imported')), (None, 'family').index(blocked) if blocked in (None, 'family') else 2,
            closure['bytes'] if closure else 1 << 62, r['package'].lower(), piece['actor'])


def _described(piece, family, is_effect):
    """An entry's fields that describe its recipe, from its exemplar `piece` (its size and whether it is hidden, an
    effect's fields, are the exemplar copy's)."""
    if is_effect:
        return dict(key=piece['key'], name=piece['name'], family=piece['kind'], kind=piece['group'],
                    actorClass=piece['actorClass'], recipe=piece['recipe'], **{k: piece.get(k) for k in EFFECT_FIELDS})
    whole = piece.get('assembly')
    prop = piece['actorClass'] == 'XComDestructibleActor'
    return dict(key=piece['key'], name=piece['name'], family=family,
                kind={'car': 'Car', 'van': 'Van', 'door': 'Door'}[family] if whole
                else KINDS.get(piece['actorClass'], 'Other'), **({'assembly': whole} if whole else {}),
                actorClass=piece['actorClass'], mesh=piece['recipe']['parts'][0]['mesh'], recipe=piece['recipe'],
                size=piece['size'], hidden=piece['hidden'],
                **({'destroyedLook': piece.get('destroyedLook', 'unknown')} if prop else {}))


def _sourced(family, package, piece, reason, blocked, imported):
    """An entry's fields that come from its exemplar `piece` of the map `package`."""
    held = held_by(piece, family)
    return dict(source=dict(kind='map', package=package, level='base', actor=piece['actor'],
                            **({'imported': True} if imported else {})),
                placeable=reason is None, reason=reason, blocked=blocked, cuts=piece['cuts'],
                **({'held': held} if held else {}), closure=piece['closure'])


def _entry_rank(entry):
    """The rank (_rank's) of an entry's present exemplar, from what the entry says of it."""
    source, blocked, closure = entry['source'], entry.get('blocked'), entry.get('closure')
    return (bool(source.get('imported')), (None, 'family').index(blocked) if blocked in (None, 'family') else 2,
            closure['bytes'] if closure else 1 << 62, source['package'].lower(), source['actor'])


def _rows(r):
    """A scanned donor's pieces and effects, each with its entry's family, blocked and reason, as build_index takes
    them: [(piece, family, blocked, reason, is an effect)]."""
    import compiler
    out = []
    for piece in r.get('pieces') or []:
        whole = piece.get('assembly')
        family = whole['family'] if whole else compiler.CLASS_FAMILY.get(piece['actorClass'], 'other')
        blocked, reason = reason_of(piece, family, compiler.FAMILIES)
        out.append((piece, family, blocked, reason, False))
    for piece in r.get('effects') or []:
        blocked, reason = effect_reason(piece, compiler.FAMILIES)
        out.append((piece, piece['kind'], blocked, reason, True))
    return out


def _renumbered(index, donors_after):
    """The index's donor numbers (placed.in, floorMaps) moved to the donor list `donors_after` (by package); a donor
    gone leaves its number out."""
    where = {d['package'].lower(): k for k, d in enumerate(donors_after)}
    move = {k: where.get(d['package'].lower()) for k, d in enumerate(index['donors'])}
    for e in index['entries']:
        e['placed']['in'] = sorted(move[k] for k in e['placed']['in'] if move.get(k) is not None)
        if e.get('floorMaps'):
            floors = sorted(move[k] for k in e['floorMaps'] if move.get(k) is not None)
            if floors:
                e['floorMaps'] = floors
            else:
                e.pop('floorMaps')
    index['donors'] = donors_after


def merge_donor(index, r):
    """The index with one imported map's scan `r` (scan_donor's) merged in, as build_index over every donor would make
    it: its placings counted, its new recipes added, and its copy the exemplar only where no game map places the piece
    and it ranks before the imported copy that was (_rank). A donor of that name in the index already is a ValueError
    (drop_donor it first). Returns the index (changed in place)."""
    package = r['package']
    if any(d['package'].lower() == package.lower() for d in index['donors']):
        raise ValueError('%s is in the index already: drop it first' % package)
    index['failed'] = [f for f in index.get('failed') or [] if f['package'].lower() != package.lower()]
    if 'error' in r:
        index['failed'].append(dict(package=package, role=r['role'], error=r['error'], imported=True))
        return index
    after = sorted(index['donors'] + [_listed(dict(r, imported=True))], key=lambda d: d['package'].lower())
    _renumbered(index, after)
    number = next(k for k, d in enumerate(after) if d['package'].lower() == package.lower())
    entries = {e['key']: e for e in index['entries']}
    r = dict(r, imported=True)
    for piece, family, blocked, reason, is_effect in _rows(r):
        e = entries.get(piece['key'])
        if e is None:
            e = dict(_described(piece, family, is_effect), placed={'maps': 0, 'count': 0, 'in': []},
                     **_sourced(family, package, piece, reason, blocked, True))
            entries[piece['key']] = e
            index['entries'].append(e)
        elif _rank(r, piece, blocked) < _entry_rank(e):
            _resourced(e, package, piece, family, reason, blocked, is_effect)
        placed = e['placed']
        placed['count'] += 1
        if number not in placed['in']:
            placed['in'] = sorted(placed['in'] + [number])
            placed['maps'] = len(placed['in'])
        if piece.get('floor') and not is_effect and number not in (e.get('floorMaps') or []):
            e['floorMaps'] = sorted((e.get('floorMaps') or []) + [number])
    index['entries'].sort(key=lambda e: (e['name'].lower(), e['key']))
    return index


def drop_donor(index, package, scans):
    """The index without the imported map `package`: its placings taken out of each entry's counts (by `scans`:
    {package folded: scan_donor's result} of the imported donors, its own among them), an entry it alone placed gone,
    and an entry whose exemplar it was given the best copy of the other imported maps that place it (no game map
    does, or it would be the exemplar). A ValueError when its scan, or another's that is needed, is not in `scans`
    (then the index needs a scan, and is left as it was). Returns the index (changed in place)."""
    key = package.lower()
    number = next((k for k, d in enumerate(index['donors']) if d['package'].lower() == key), None)
    if number is None:
        index['failed'] = [f for f in index.get('failed') or [] if f['package'].lower() != key]
        return index
    if not index['donors'][number].get('imported'):
        raise ValueError('%s is a game map: the index is scanned again for it' % package)
    own = scans.get(key)
    if own is None or own.get('sha256') != index['donors'][number]['sha256']:
        raise ValueError('the scan of %s is not kept: scan the library again' % package)
    counts = {}
    for piece, *_ in _rows(own):
        counts[piece['key']] = counts.get(piece['key'], 0) + 1
    # first what becomes of each entry it places (nothing changed yet: a scan that is needed and not kept leaves the
    # index as it was), then the changes
    plan = {}
    for e in index['entries']:
        left = [k for k in e['placed']['in'] if k != number]
        if len(left) == len(e['placed']['in']) or not left or e['source']['package'].lower() != key:
            continue
        best = None
        for k in left:
            d = index['donors'][k]
            scan = scans.get(d['package'].lower())
            if not d.get('imported') or scan is None or scan.get('sha256') != d['sha256']:
                raise ValueError('the scan of %s is not kept: scan the library again' % d['package'])
            for piece, family, blocked, reason, is_effect in _rows(dict(scan, imported=True)):
                if piece['key'] == e['key']:
                    rank = _rank(dict(scan, imported=True), piece, blocked)
                    if best is None or rank < best[0]:
                        best = (rank, d['package'], piece, family, reason, blocked, is_effect)
        if best is None:
            raise ValueError('no other map is known to place %s: scan the library again' % e['name'])
        plan[e['key']] = best[1:]
    out = []
    for e in index['entries']:
        if number in e['placed']['in']:
            if len(e['placed']['in']) == 1:
                continue                    # it alone placed it
            e['placed']['count'] -= counts.get(e['key'], 0)
            if e['key'] in plan:
                _resourced(e, *plan[e['key']])
        out.append(e)
    index['entries'] = out
    index['failed'] = [f for f in index.get('failed') or [] if f['package'].lower() != key]
    _renumbered(index, [d for k, d in enumerate(index['donors']) if k != number])
    for e in index['entries']:
        e['placed']['maps'] = len(e['placed']['in'])
    return index


def _resourced(e, package, piece, family, reason, blocked, is_effect):
    """The entry `e` given the imported map `package`'s copy `piece` as its exemplar (merge_donor, drop_donor): its
    source and its description, its placings kept."""
    placed, floors = e['placed'], e.get('floorMaps')
    e.clear()
    e.update(_described(piece, family, is_effect), placed=placed, **({'floorMaps': floors} if floors else {}),
             **_sourced(family, package, piece, reason, blocked, True))
