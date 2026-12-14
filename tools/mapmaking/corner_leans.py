"""Corner leans: the cover audit's fourth list, and the sides `mapmaker cover why` explains (cover_checks.py).

A soldier can have a full shield at the last tile of a wall and no lean down the open lane beside it: the corner of
the wall, or of the one joined to it, catches the game's forward probe a few units before it clears, though the next
tile's middle is clear. The scan finds such sides on a built map without being told where to look:

1. every stored straight high-cover direction (low and diagonal cover are counted and left out) with a side whose
   step-out bit the build did not store;
2. that side kept when the tile beside it, on the soldier's level, is a floor and the lane ahead of the step-out, at
   the soldier's eye level, is open (neither tile's sight bit closes its first edge);
3. the game's cover rule for that direction worked out again with what decided each side (tile_rule.step_out, the one
   rule the Build uses): a side held by the forward probe alone, its lateral lines and its ground passing, is a
   candidate, its clearance measured (tile_rule.clears_at, up to 96; a measurement, never a move); a side held by a
   lateral obstruction or a floor test, or a probe still blocked at 96, is counted apart; a side the rule gives where
   the build stored none (or the other way round) is a mismatch, reported apart;
4. what the lean would give: the lane's open tiles up to six, and of them the ones the soldier's sources see now
   (its eye and the step-outs it has) and the ones seen with that one side added, by the game's tile walk over the
   stored static flags in memory (tile_sight). No hypothetical bit is ever written anywhere.

A candidate is an item to review, never a fault: a corner can be meant. Its kind says how it reads: `overrun` (a
square face reaching no more than SHORT past the probe: a wall's end a few units too long), `turned` (a face not
square to the probe: diagonal or shaped geometry), `wide` (a square face reaching further: a wider thing). Its
confidence: high for an overrun that opens sight, medium for the other two that open sight, low for any that opens
none. What the scan can't know is the battle's: a unit standing on the step-out tile, destruction, sight range and
where an enemy really stands.

`changes` compares the stored cover of two builds of one map (a fix and what it cost elsewhere): cover gained and
lost, high turned low, leans gained and lost, floors gained and lost."""
import collections

import numpy as np

import paths
paths.use('bake')

import tile_rule
import tile_sight

FLOOR, DIAGONAL = tile_rule.FLOOR, tile_rule.DIAGONAL
TABLE = tile_rule.TABLE
LANE = 6                    # the lane's tiles counted, at most
SHORT = 12.0                # a corner reaching no more than this past the probe is a short overrun (half a 24 wall)
SQUARE = 0.98               # the face the probe meets is square to it when its normal is this close to the probe's way
REVIEW = ('overrun', 'turned', 'wide')
SIGHT_WORDS = ('the game\'s tile walk over the stored static flags, in memory, from the soldier\'s eye and step-outs, '
               'with the lane empty and a sight radius of %d metres; a unit on the step-out tile, destruction, range '
               'and where an enemy stands are the battle\'s' % tile_sight.SIGHT_METRES)
# the sides left out before the rule is asked, and after, by why (the coverage's `excluded`)
EXCLUDED = (('noFloorBeside', 'no floor beside on the soldier\'s level (a filled or open tile)'),
            ('laneClosed', 'the lane ahead of the step-out closed at its first edge'),
            ('lateral', 'a lateral obstruction (something stands beside the soldier)'),
            ('floor', 'a floor test of the lean failed (missing ground, a floor the visiting order rejects, or a '
                      'height difference)'),
            ('blocked', 'the forward probe still blocked at 96 (an obstacle in the lane)'),
            ('noRule', 'no floor record at the standing tile, so the rule can\'t be worked out'))


def way_words(v):
    """(1, 0) as '+X', (0, -1) as '-Y'."""
    for k, axis in ((0, 'X'), (1, 'Y')):
        if v[k]:
            return '%s%s' % ('+' if v[k] > 0 else '-', axis)
    return '?'


def stored_side(word, i):
    """The stored cover word's part for direction `i`: dict(cover ('high', 'low' or None), left, right)."""
    e = TABLE[i]
    cover = None if not word & e['cover'] else ('low' if word & e['low'] else 'high')
    return dict(cover=cover, left=bool(cover and word & e['left']), right=bool(cover and word & e['right']))


def side_way(i, side):
    """The way a side of direction `i` steps out, (dx, dy): left is -R, right R (tile_rule.SIDES)."""
    R = TABLE[i]['R']
    sign = -1 if side == 'left' else 1
    return int(round(sign * R[0])), int(round(sign * R[1]))


class Leans:
    """A built map as the scan reads it: its stored static flags and cover words, the rule's view of its tiles (the
    Build's stored view), its pieces, and the project's names of them ({built piece: label})."""

    def __init__(self, built, names=None):
        self.built, self.world, self.dims = built, built.world, tuple(built.dims)
        self.flags, self.words = built.ld.flags, getattr(built.ld, 'cover', None) or {}
        self.view = built.view()
        self.names = names or {}
        self._rule = {}

    def rule(self, t, i):
        """The cover rule for direction `i` of tile `t` with each side's notes: (result or None, the step that stopped
        it or None, {side: notes}). Worked out once per direction."""
        key = (tuple(t), i)
        if key not in self._rule:
            why, sides = [], {}
            if tuple(t) not in self.view.floor:
                self._rule[key] = (None, 'no floor record', sides)
            else:
                r = tile_rule.direction(self.world, self.view, tuple(t), i, False, why, sides)
                self._rule[key] = (r, why[0] if why else None, sides)
        return self._rule[key]

    def piece(self, pc):
        """A built piece as a row names it: its name and class, and the project's record it is (None: the base
        map's own, or not told)."""
        if pc is None:
            return None
        return dict(piece=pc.name, cls=pc.cls, record=self.names.get(pc))

    def standable(self, t):
        return tile_sight.inside(self.dims, t) and bool(self.flags.get(t, 0) & FLOOR) and t in self.built.ld.floors

    def lane_of(self, t, i, way):
        """The step-out's eye tile and the lane's open tiles ahead of it along direction `i`."""
        e = tile_sight.eye(self.dims, t)
        start = (e[0] + way[0], e[1] + way[1], e[2])
        return start, tile_sight.lane(self.flags, self.dims, start, TABLE[i]['d'], LANE)

    def sight(self, t, word, way, lane):
        """Of the lane's tiles, how many the soldier on `t` sees now (its eye and the step-outs `word` gives) and how
        many with the step-out `way` added: dict(before, with, newly, of, method)."""
        before = tile_sight.viewer_sources(self.flags, self.dims, t, word, TABLE)
        added = tile_sight.step_out_tile(self.flags, self.dims, t, way)
        if added is None:
            return {'before': None, 'with': None, 'newly': None, 'of': len(lane),
                    'method': 'unavailable: the game finds no floor under the step-out tile, so it drops the step-out'}
        now = tile_sight.seen(self.flags, self.dims, before, lane)
        more = tile_sight.seen(self.flags, self.dims, [added], [t2 for t2 in lane if t2 not in now])
        return {'before': len(now), 'with': len(now) + len(more), 'newly': len(more), 'of': len(lane), 'method': 'tile walk'}

    # ---- one side ---------------------------------------------------------------------------------------------------
    def side(self, t, i, side, word, measure=True):
        """Everything known of one side of direction `i` at tile `t` (stored cover word `word`): a row. Its `kind`:
        'lean' (the rule's and the stored), 'stored-differs' (they disagree), else why it has none: 'lateral',
        'floor', 'obstacle', or a candidate's 'overrun', 'turned' or 'wide'; None when the rule gives the direction no
        cover and the stored word none either."""
        e = TABLE[i]
        t = tuple(t)
        way = side_way(i, side)
        lean_tile = (t[0] + way[0], t[1] + way[1], t[2])
        stored = stored_side(word, i)
        stored_lean = stored[side]
        r, why, sides = self.rule(t, i)
        rule_cover = None if r is None else ('low' if r['low'] else 'high')
        if stored['cover'] is None and rule_cover is None:
            return None
        note = sides.get(side) or {}
        rule_lean = bool(r and r['flags'] & e[side])
        row = dict(tile=list(t), face=e['name'], faceToward=list(e['d']), side=side, sideToward=list(way),
                   leanTile=list(lean_tile), stored=dict(word='0x%07x' % word, cover=stored['cover'], lean=stored_lean),
                   rule=dict(cover=rule_cover, why=why, lean=rule_lean, reason=note.get('reason'), failed=note.get('failed')))
        forward = note.get('forward')
        if note:
            row.update(probe=dict(start=list(note['probe']['start']), end=list(note['probe']['end'])),
                       ground=dict(z=(note.get('ground') or {}).get('z'), floor=note.get('floor'), difference=note.get('difference'),
                                   holder=list(note['holder']) if note.get('holder') else None, holderFloor=note.get('holderFloor')),
                       lateral=[dict(up=h['up'], at=list(h['at']), distance=h['distance'], **self.piece(h['piece'])) for h in note.get('lateral') or []])
            hit = forward or (note.get('lateral') or [None])[0]
            row['blocker'] = None if hit is None else dict(self.piece(hit['piece']), at=list(hit['at']), distance=hit['distance'],
                                                           normal=list(hit['normal']) if 'normal' in hit else None)
        if stored['cover'] != rule_cover or stored_lean != rule_lean:
            row['kind'] = 'stored-differs'
        elif stored_lean:
            row['kind'] = 'lean'
        elif note.get('reason') == tile_rule.LATERAL:
            row['kind'] = 'lateral'
        elif note.get('failed') != [tile_rule.FORWARD]:
            row['kind'] = 'floor'
        else:
            q = np.array([r['point'][0], r['point'][1], 0.0])
            clear = tile_rule.clears_at(self.world, q, r['point'][2], np.array(e['d'] + (0,), float),
                                        np.array(way + (0,), float)) if measure else None
            row['clearAt'] = clear
            row['clearance'] = None if clear is None else clear - int(tile_rule.SIDE_OUT)
            square = abs(float(forward['normal'][0] * e['d'][0] + forward['normal'][1] * e['d'][1])) >= SQUARE
            if clear is None:
                row['kind'] = 'obstacle'
            elif not square:
                row['kind'] = 'turned'
            else:
                row['kind'] = 'overrun' if clear - tile_rule.SIDE_OUT <= SHORT else 'wide'
        start, lane = self.lane_of(t, i, way)
        row.update(eyeTile=list(start), lane=len(lane), laneTiles=[list(x) for x in lane])
        if row['kind'] in REVIEW + ('obstacle', 'floor', 'lateral') or (row['kind'] == 'stored-differs' and not stored_lean):
            row['seen'] = self.sight(t, word, way, lane)
        row['review'] = row['kind'] in REVIEW and stored['cover'] == 'high'
        row['confidence'] = confidence(row) if row['review'] else None
        return row


def confidence(row):
    seen = row.get('seen') or {}
    if not seen.get('newly'):
        return 'low'
    return 'high' if row['kind'] == 'overrun' else 'medium'


# ---- the scan ----------------------------------------------------------------------------------------------------------

def scan(built, names=None):
    """The corner-lean scan over a built map (the module's steps): (rows, coverage). `rows`: a row (Leans.side) for
    every missing side that has a floor beside it and an open lane, the review items among them (`review`); its
    `coverage`: what it read and what it left out, by why."""
    leans = Leans(built, names)
    words = leans.words
    cov = dict(tiles=0, highDirections=0, lowDirections=0, diagonalTiles=0, leans=0, missing=0,
               excluded={key: 0 for key, _ in EXCLUDED}, storedDiffers=0, candidates=0, positions=0, gainedSight=0,
               kinds={}, sight=SIGHT_WORDS)
    rows = []
    for t in sorted(words, key=lambda t: (t[2], t[1], t[0])):
        word = words[t]
        if word & DIAGONAL:
            cov['diagonalTiles'] += 1
            continue
        if not word & 0xF:
            continue
        cov['tiles'] += 1
        for i, e in enumerate(TABLE):
            if not word & e['cover']:
                continue
            if word & e['low']:
                cov['lowDirections'] += 1
                continue
            cov['highDirections'] += 1
            for side, _, _ in tile_rule.SIDES:
                if word & e[side]:
                    cov['leans'] += 1
                    continue
                cov['missing'] += 1
                way = side_way(i, side)
                if not leans.standable((t[0] + way[0], t[1] + way[1], t[2])):
                    cov['excluded']['noFloorBeside'] += 1
                    continue
                if not leans.lane_of(t, i, way)[1]:
                    cov['excluded']['laneClosed'] += 1
                    continue
                if t not in leans.view.floor:
                    cov['excluded']['noRule'] += 1
                    continue
                row = leans.side(t, i, side, word)
                if row is None:
                    continue
                rows.append(row)
                kind = row['kind']
                cov['kinds'][kind] = cov['kinds'].get(kind, 0) + 1
                if kind == 'stored-differs':
                    cov['storedDiffers'] += 1
                elif kind in ('lateral', 'floor'):
                    cov['excluded'][kind] += 1
                elif kind == 'obstacle':
                    cov['excluded']['blocked'] += 1
    review = [r for r in rows if r['review']]
    cov.update(candidates=len(review), positions=len({tuple(r['tile']) for r in review}),
               gainedSight=sum(1 for r in review if (r.get('seen') or {}).get('newly')))
    return rows, cov


def row_words(row):
    """A row in words: the standing tile, its face, the side, what holds it and what the lean would give."""
    face = '%s (%s)' % (way_words(row['faceToward']), row['face'])
    head = '%s: %s cover toward %s, no lean toward %s' % (tuple(row['tile']), 'full' if row['stored']['cover'] == 'high' else
                                                         row['stored']['cover'] or 'no', face, way_words(row['sideToward']))
    return '%s: %s' % (head, side_words(row))


def blocker_words(b):
    """A blocking piece in words: the built piece, and the project's record it is (or that it is not one)."""
    if not b:
        return 'nothing'
    return '%s%s' % (b['piece'], ' = %s' % b['record'] if b.get('record') else ' (named by no record of the project: the '
                     'base map\'s own, or a piece not told apart)')


def side_words(row):
    """What decided one side, and what its lean would give, in words (Leans.side's row)."""
    kind, rule, g = row['kind'], row['rule'], row.get('ground') or {}
    seen = row.get('seen') or {}
    out = []
    if kind == 'lean':
        out.append('lean (clear)')
    elif kind == 'stored-differs':
        if rule['cover'] != row['stored']['cover']:
            out.append('the stored cover this way is %s, the rule gives %s%s' % (
                row['stored']['cover'] or 'none', rule['cover'] or 'none', ' (%s)' % rule['why'] if rule.get('why') else ''))
        else:
            out.append('the stored tiles %s a lean here, the rule %s (%s): where the battle works the tile out again it follows the rule' % (
                'hold' if row['stored']['lean'] else 'lack', 'gives one' if rule['lean'] else 'none', rule['reason']))
    elif kind == 'lateral':
        lat = row.get('lateral') or []
        out.append('no lean (lateral obstruction): %s' % '; '.join('the line %g over the floor meets %s %g out' % (
            h['up'], blocker_words(h), h['distance']) for h in lat))
    elif kind == 'floor':
        failed = [f for f in rule['failed'] or [] if f != tile_rule.FORWARD]
        words = {tile_rule.NO_GROUND: 'no ground within %g under the floor' % tile_rule.GROUND_DOWN,
                 tile_rule.ORDER: 'the ground lies in %s, which has no floor when the build reaches this tile' % (tuple(g['holder']) if g.get('holder') else '?',),
                 tile_rule.HEIGHT: 'the ground at %s is %s off the floor at %s (less than %g needed)' % (
                     g.get('z'), g.get('difference'), g.get('floor'), tile_rule.STEP)}
        out.append('no lean (%s): %s%s' % (failed[0] if failed else rule['reason'], '; '.join(words[f] for f in failed if f in words),
                                           '; the forward probe meets %s too' % blocker_words(row.get('blocker')) if tile_rule.FORWARD in (rule['failed'] or []) else ''))
    else:
        b = row.get('blocker') or {}
        probe = row.get('probe') or {}
        out.append('no lean (forward hit): the probe %g to the side, from %s, meets %s %g ahead' % (
            tile_rule.SIDE_OUT, tuple(probe.get('start') or ()), blocker_words(b), b.get('distance') or 0))
        if kind == 'obstacle':
            out.append('it is still met at %d: something stands in the lane' % int(tile_rule.SIDE_REACH))
        else:
            out.append('it first clears at %d, %d past the game\'s %d (%s)' % (
                row['clearAt'], row['clearance'], tile_rule.SIDE_OUT,
                {'overrun': 'a square face just too long', 'turned': 'a face not square to the probe',
                 'wide': 'a square face reaching further'}[kind]))
    if row.get('lane') is not None and kind != 'lean':
        lane = 'the lane %s of %s: %d open' % (way_words(row['faceToward']), tuple(row['eyeTile']), row['lane'])
        if seen.get('method') == 'tile walk':
            lane += ', %d seen now, %d with this lean' % (seen['before'], seen['with'])
        elif seen.get('method'):
            lane += ', sight %s' % seen['method']
        out.append(lane)
    if row.get('confidence'):
        out.append('%s, %s confidence' % (row['kind'], row['confidence']))
    return '; '.join(out)


def report(result, rows, coverage, identity=None, key=None):
    """The scan's rows on a check's answer: a review item (judge) for each candidate, one for each mismatch, a note of
    the coverage and what was left out; the rows (with the build's identity, `identity`) in data.leans."""
    for r in rows:
        if identity:
            for k, v in identity.items():
                r.setdefault(k, v)
    result.data['leans'] = rows
    why = '; mapmaker cover why %s <i> <j> <level> explains both sides of a tile' % key if key else ''
    for r in rows:
        if r['review']:
            result.judge('corner-lean', row_words(r), r['tile'], side=r['side'], face=r['face'], confidence=r['confidence'])
        elif r['kind'] == 'stored-differs':
            result.judge('lean-stored-differs', '%s %s side of %s (%s): %s' % (
                tuple(r['tile']), r['side'], way_words(r['faceToward']), r['face'], side_words(r)), r['tile'])
    ex = coverage['excluded']
    result.note('corner-leans', 'corner leans: %d straight high-cover direction(s) on %d tile(s) read, %d side(s) with a lean, %d '
                'without; %d candidate side(s) on %d position(s), %d of them opening sight down their lane; %d mismatch(es) '
                'between the stored tiles and the rule. Left out: %s; %d low direction(s), %d tile(s) of diagonal cover. '
                'Sight: %s%s' % (
                    coverage['highDirections'], coverage['tiles'], coverage['leans'], coverage['missing'], coverage['candidates'],
                    coverage['positions'], coverage['gainedSight'], coverage['storedDiffers'],
                    ', '.join('%d %s' % (ex[k], words) for k, words in EXCLUDED if ex.get(k)) or 'nothing',
                    coverage['lowDirections'], coverage['diagonalTiles'], coverage['sight'], why))
    return coverage


# ---- what a fix changed: the stored cover of two builds ------------------------------------------------------------------

def words_of(built):
    """The stored cover of a build, kept beside its check: {format, cover [[i, j, level, word]], floors [[i, j, level]]}
    (every tile with a cover word, every floor tile)."""
    ld = built.ld
    return dict(format=1, cover=[[*t, w] for t, w in sorted((getattr(ld, 'cover', None) or {}).items()) if w],
                floors=[list(t) for t in sorted(t for t, f in ld.flags.items() if f & FLOOR)])


def changes(before, after):
    """What changed in the stored cover from one build's words (words_of) to another's: [dict(tile, what, face, side)],
    `what` one of 'cover lost', 'cover gained', 'high to low', 'low to high', 'lean lost', 'lean gained', 'diagonal lost',
    'diagonal gained', 'floor lost', 'floor gained'."""
    a = {tuple(c[:3]): c[3] for c in before.get('cover') or []}
    b = {tuple(c[:3]): c[3] for c in after.get('cover') or []}
    out = []
    for t in sorted(set(a) | set(b), key=lambda t: (t[2], t[1], t[0])):
        wa, wb = a.get(t, 0), b.get(t, 0)
        if wa == wb:
            continue
        if bool(wa & DIAGONAL) != bool(wb & DIAGONAL):
            out.append(dict(tile=list(t), what='diagonal %s' % ('lost' if wa & DIAGONAL else 'gained'), face=None, side=None))
        for i, e in enumerate(TABLE):
            sa, sb = stored_side(wa, i), stored_side(wb, i)
            if sa == sb:
                continue
            if sa['cover'] and not sb['cover']:
                out.append(dict(tile=list(t), what='cover lost', face=e['name'], side=None))
                continue
            if sb['cover'] and not sa['cover']:
                out.append(dict(tile=list(t), what='cover gained', face=e['name'], side=None))
                continue
            if sa['cover'] != sb['cover']:
                out.append(dict(tile=list(t), what='%s to %s' % (sa['cover'], sb['cover']), face=e['name'], side=None))
            for side in ('left', 'right'):
                if sa[side] != sb[side]:
                    out.append(dict(tile=list(t), what='lean %s' % ('lost' if sa[side] else 'gained'), face=e['name'], side=side))
    fa = {tuple(t) for t in before.get('floors') or []}
    fb = {tuple(t) for t in after.get('floors') or []}
    for t in sorted(fa ^ fb, key=lambda t: (t[2], t[1], t[0])):
        out.append(dict(tile=list(t), what='floor %s' % ('lost' if t in fa else 'gained'), face=None, side=None))
    return out


LOSSES = ('cover lost', 'high to low', 'lean lost', 'diagonal lost', 'floor lost')


def report_changes(result, found, since):
    """The changes since an earlier build (`since`: its run or test) on a check's answer: data.coverChanges, a review
    item listing what was lost (a fix that cost cover or a floor elsewhere), a note counting the rest."""
    counts = collections.Counter(c['what'] for c in found)
    result.data['coverChanges'] = dict(since=since, counts=dict(sorted(counts.items())), changes=found)
    lost = [c for c in found if c['what'] in LOSSES]

    def said(c):
        return '%s %s%s%s' % (tuple(c['tile']), c['what'], ' (%s)' % c['face'] if c['face'] else '', ' %s side' % c['side'] if c['side'] else '')
    if lost:
        result.judge('cover-lost', 'since %s, %d thing(s) of the stored cover were lost: %s%s. Read each with mapmaker cover why '
                     'before calling a fix done' % (since, len(lost), '; '.join(said(c) for c in lost[:12]), '; ...' if len(lost) > 12 else ''))
    result.note('cover-changes', 'the stored cover since %s: %s' % (since, ', '.join('%d %s' % (n, w) for w, n in sorted(counts.items())) or 'no change'))
