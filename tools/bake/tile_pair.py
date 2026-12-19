"""Ordinary opponents on an intact map. A marker lifted from its floor has no cover or step-out."""
import math

import tile_flank
import tile_rule
import tile_sight as sight


def origins(grid, tile, towards, occupied, target=False, airborne=False):
    eye = sight.eye(grid.dims, tile)
    yield dict(tile=tile, eye=eye, lean='none', face=None, mask=sight.EYE_MASK, way=(0, 0),
               lateral=(0, 0), available=True, reason=None)
    if airborne: return
    word = grid.cover.get(tile, 0)
    diagonal = bool(word & tile_rule.DIAGONAL)
    masks = {}
    delta = (towards[0] - tile[0], towards[1] - tile[1])
    for e in tile_rule.TABLE:
        if not word & e['cover']:
            continue
        facing = tile_flank.dot(delta, e['dd' if diagonal else 'd'])
        for lean, sign, key in tile_rule.SIDES:
            way, lateral, mask = sight.peek(e, sign, diagonal)
            x, y, z = eye[0] + way[0], eye[1] + way[1], eye[2]
            step = (x, y, z)
            floor = next(((x, y, k) for k in (z, z-1, z-2, z+1) if (x, y, k) in grid.standing), None)
            reason = None
            if not word & e[key]:
                reason = 'side-unavailable'
            elif not sight.inside(grid.dims, step) or not floor:
                reason = 'no-floor'
            elif floor in occupied or floor == towards or grid.status(floor) == 'occupied':
                reason = 'occupied'
            # The viewer records the first mask for each eye tile before testing facing.
            # A target supplies sample positions only.
            elif not target and masks.setdefault(step, mask) != mask:
                reason = 'duplicate-source'
            elif facing < 0 or not target and facing == 0:
                reason = 'facing-away'
            yield dict(tile=floor or (x, y, tile[2]), eye=step, lean=lean, face=e['name'], way=way,
                       lateral=lateral, mask=mask, available=not reason, reason=reason)


def visibility(grid, a, b, occupied, metres, lifts=(0, 0)):
    samples = [s['eye'] for s in origins(grid, b, a, occupied, True, lifts[1]) if s['available']]
    sources = list(origins(grid, a, b, occupied, airborne=lifts[0]))
    centre = sources[0]['eye']
    for src in sources:
        trace = []
        src['visible'] = False
        if not src['available']:
            continue
        for sample in samples:
            source = src['eye']
            if sight.in_reach(centre, sample, metres) != sight.in_reach(source, sample, metres):
                src['boundary'] = True
            if sight.sees(grid.flags, grid.dims, source, sample, metres, trace):
                src['visible'] = True
                break
        if not src['visible']:
            src['reason'] = 'blocked' if trace else 'outside-viewer-map'
            if trace:
                src['blocker'] = trace[0]
    return sources


def lifted_point(grid, tile, lift):
    """Keep the anchor's exact floor height, including on ramps."""
    x, y, z = grid.point(tile)
    return x, y, z + lift * 64


def pair(grid, a, b, occupied=(), metres=27, profile='ordinary', lifts=(0, 0)):
    """Return LOS, flank and protection as separate conclusions, with the underlying evidence."""
    floors = a, b
    for tile, lift in zip(floors, lifts):
        if type(lift) is not int or (lift and not 0 <= tile[2] + lift < grid.dims[2]):
            raise ValueError('Height offsets must be whole levels inside the grid.')
    a, b = ((t[0], t[1], t[2] + lift) for t, lift in zip(floors, lifts))
    faces = [] if lifts[1] else grid.row(b)['faces']
    r = {'from': a, 'to': b, 'targetFaces': faces, 'selectedFace': None, 'selectedHeight': None,
         'effectiveCover': 'unknown', 'coverReason': 'unknown', 'los': 'unknown', 'flank': 'unknown',
         'standingVisible': None, 'firingTile': None, 'shooterLean': None, 'origins': [], 'flankCandidates': [],
         'blocker': None, 'assumptions': dict(profile=profile, sightMetres=metres, occupied=list(occupied),
                                             positions='estimated standing centres', geometry='intact'),
         'flankModel': 'native-unit', 'lwrFlank': 'unknown', 'predicted': True, 'uncertainties': []}

    def end(reason, cover='unknown', los=None, flank=None):
        r.update(coverReason=reason, effectiveCover=cover, los=los or r['los'], flank=flank or r['flank'])
        return r

    if any(lifts):
        r['assumptions'].update(fromLift=lifts[0], toLift=lifts[1], positions='estimated airborne offsets from the picked floors')
    if a == b or any(t not in grid.stops for t in floors) or a in occupied or b in occupied:
        return end('invalid-destination', 'no-shot', 'not-applicable', 'not-applicable')
    if any(lift and grid.status(t) == 'occupied' for t, lift in zip((a, b), lifts)):
        return end('occupied-level', 'no-shot', 'not-applicable', 'not-applicable')
    grounded = [t for t, lift in zip(floors, lifts) if not lift]
    if any(grid.cover.get(t, 0) & 0xF and t not in grid.locations for t in grounded):
        return end('missing-cover-location')
    if profile != 'ordinary':
        return end('unsupported-profile')
    pa, pb = (lifted_point(grid, t, lift) for t, lift in zip(floors, lifts))
    ranked = tile_flank.scores(faces, pb, pa)
    best = max(ranked, key=lambda f: f['score'], default=None)
    if best:
        r.update(selectedFace=best['face'], selectedHeight=best['height'], faceScores=ranked)
        if any(f['height'] != best['height'] and
               (best['score']-f['score'])*math.dist(pa, pb) <= 64 for f in ranked):
            r['uncertainties'].append('pawn-offset-may-change-height')
    distance = math.dist(pa, pb)
    r.update(distance=distance, outerRadius=metres*64 + 48)
    if abs(distance - r['outerRadius']) <= 48:
        r['uncertainties'].append('range-boundary')
    if distance > r['outerRadius']:
        return end('outside-sight-range', 'no-shot', 'outside-range', 'not-applicable')
    sources = visibility(grid, a, b, occupied, metres, lifts)
    chosen = next((s for s in sources if s['visible']), None)
    r.update(origins=sources, standingVisible=sources[0]['visible'], blocker=sources[0].get('blocker'))
    location = None if lifts[1] else grid.locations.get(b)
    checks = tile_flank.candidates(pa, pb, sources, [] if lifts[0] else grid.row(a)['faces'], faces, location)
    r.update(flankCandidates=checks, coverLocation=location)
    if any(s.get('boundary') for s in sources):
        r['uncertainties'].append('peek-range-boundary')
    if not chosen:
        if 'peek-range-boundary' in r['uncertainties']:
            return end('peek-range-boundary')
        if all(s.get('reason') == 'outside-viewer-map' for s in sources if s['available']):
            return end('outside-viewer-map', 'no-shot', 'outside-range', 'not-applicable')
        return end('blocked', 'no-shot', 'blocked', 'not-applicable')
    r.update(los='clear', firingTile=chosen['tile'], shooterLean=chosen['lean'],
             possiblePointBlank=a[2] == b[2] and max(abs(a[i]-b[i]) for i in (0, 1)) == 1)
    if not faces:
        return end('open', 'none', flank='not-applicable')
    if not checks:
        return end('missing-cover-location')
    for candidate in checks:
        if candidate['bypass'] and candidate['visible']:
            if candidate['lean'] != 'none':
                r['uncertainties'].append('lean-flank-unverified-in-lwr')
            r.update(firingTile=candidate['tile'], shooterLean=candidate['lean'])
            return end('flanked', 'none', flank='yes')
    if any(c['bypass'] is not False for c in checks):
        return end('incompatible-origins')
    return end('facing-shooter', best['height'], flank='no')
