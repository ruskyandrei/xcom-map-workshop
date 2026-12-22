"""Pieces' flags edited in a project (the piece flags plan, P4: walking, cover, sight, floor and mouse), for the
compiler.

A record's `flags` checked (flags_valid) and planned against the piece's settings as the export has them (flag_plan,
with tools/viewer/piece_flags.py): a map's own piece whose flags change where it stands goes into `edits`, the spec's
`pieceFlags` object, which compiler.native_split hands to the Build's writer (tools/bake/native_copy.py set_roles)
(stationary_flags); a copy's flags go with the copy (copy_flags). `floor_off` and `floor_on` hold the map's own pieces
whose floor such an edit takes away or gives (the compiler's floor, ladder and landing checks count with them), and
`counts` the report's counts.

This family was moved out of compiler.Compiler as SpawnEdits was (review finding 23). A FlagEdits works for one
Compiler: it reads the scene and the meshes from it, asks it for a piece's boxes (boxes), and says what it finds
through its error, warn and note, so the report and the pieces left out are the compiler's as before.

Its own tables (FLAGS_EXPORT, FLAGS_WALL) are here; nothing reads them through the compiler. What the family shares
with the compiler (short, tidy, tile_corner) it takes from compiler_tables, so it never imports the compiler.
"""
import math

# (compiler_tables puts tools/viewer on the path, for piece_flags)
from compiler_tables import short, tidy, tile_corner
import piece_flags

# Pieces' flags (piece flags plan, P4): read from the export's pieceFlags (export 27; a piece of another map from its
# library record), checked with piece_flags.plan, and built by the Build's writer from the package itself (native_copy
# set_roles). A piece this wide or tall (units) with walking, cover or sight turned off is noted (flags-wall).
FLAGS_EXPORT = 27
FLAGS_WALL = 192.0


class FlagEdits:
    def __init__(self, compiler):
        self.c = compiler
        # pieces' flags (piece flags plan): the map's own pieces whose flags change where they stand (the spec's
        # `pieceFlags` object), the actors whose floor such an edit takes away or gives, and the report's counts
        self.edits = []
        self.warned_collision = set()
        self.floor_off, self.floor_on = set(), {}
        self.counts = dict(requested=0, applied=0, leftOut=0, roles={r: 0 for r in piece_flags.ROLES}, companions=0)

    def flags_valid(self, rec, where):
        """Whether a record's `flags` (if any) is well formed: an object of known roles, each strictly true or false,
        never empty. A malformed one leaves the record out, as any malformed field does."""
        if 'flags' not in rec:
            return True
        f = rec['flags']
        if isinstance(f, dict) and f and all(k in piece_flags.ROLES for k in f) and all(isinstance(v, bool) for v in f.values()):
            return True
        self.c.error('malformed', 'flags must name walking, cover, sight, floor or mouse, each true or false (it has %r)'
                   % (f,), **where)
        return False

    def flag_plan(self, src, flags, name, where, box=None, made=None, scenery=False, shell=None):
        """(the request applied, piece_flags.plan) of a piece's flags against its settings as the export has them, or
        (None, None) with a warning when they can't be checked (the piece is built without them). Roles the class
        doesn't have are noted and dropped; a request a prop's gate makes ambiguous (a hand-edited file: the page
        asks) is a warning and nothing of it is built. box: the piece's world box where it ends up (a copy's), else
        the one where it stands. made: the generated kind of a wall, floor or ground made from numbers, whose flags
        are planned on what the Build makes of its donor (piece_flags.made: simple collision of its own; a ground
        shape's class and settings as native_copy.ground_collision leaves them). scenery: whether the Build's floor for
        low scenery reaches the piece's place (copy_flags, stationary_flags): a piece it gives collision
        (piece_flags.low_scenery) is planned on what it leaves (piece_flags.scenery_floor: Floor on, until the request
        turns Floor off; F-289), as the page plans it."""
        self.counts['requested'] += 1
        record = src.get('pieceFlags')
        cls = src.get('actorClass')
        if not record:
            why = ('the flags are not a setting of %s %s' % ('an' if str(cls)[:1] in 'AEIOUX' else 'a', cls)
                   if piece_flags.family_of(cls) is None else
                   'its export predates pieces\' flags (export %d): open the map in the editor to prepare it again, then '
                   'build' % FLAGS_EXPORT)
            self.c.warn('flags-unavailable', '%s\'s flags are not built: %s' % (name, why), **where)
            self.counts['leftOut'] += 1
            return None, None
        if made:
            # (a made shape's role flags written first, as the Build writes them: `shell`, its numbers)
            cls, record = piece_flags.made(cls, record, made, shell)
        raw, assumed = piece_flags.raw_of(record)
        if box is None:
            box = self.c.boxes([src], src['location'], src['rotation']) if src.get('mesh') in self.c.meshes else None
        # (a made shape or model is never low scenery: the Build's floor for it passes made shapes by, so one that collides with
        # nothing stays so; review finding 6c)
        scenery = scenery and made not in ('shell', 'model') and piece_flags.low_scenery(cls, record.get('collides'), box)
        if scenery:
            raw, collides, scenery = piece_flags.scenery_floor(raw, flags)
            record = dict(record, collides=collides)
        plan = piece_flags.plan(cls, raw, flags, assumed)
        plan['collides'] = record.get('collides')
        plan['scenery'] = scenery or None      # the Build's floor for low scenery: 'on', 'off' (Floor off), or None
        for role, why in sorted(plan['unsupported'].items()):
            self.c.note('flags-unsupported', '%s: %s is not built (%s)' % (name, piece_flags.LABELS.get(role, role), why),
                      role=role, **where)
        if plan['conflicts']:
            self.c.warn('flags-conflict', '%s\'s flags are not built: %s' % (name, '; '.join(plan['conflicts'].values())),
                      **where)
            self.counts['leftOut'] += 1
            return None, None
        for role, why in sorted(plan['unmet'].items()):
            self.c.note('flags-limited', '%s: %s' % (name, why), role=role, **where)
        applied = {k: v for k, v in flags.items() if k not in plan['unsupported']}
        if not applied:
            self.counts['leftOut'] += 1
            return None, None
        changed = [r for r in piece_flags.ROLES if plan['after'][r] != plan['before'][r]]
        # the tile build's occupancy counts a piece by its walking whatever its collision (piece_flags.fills_tiles)
        occupies = piece_flags.family_of(cls) in piece_flags.OCCUPYING and record.get('bodySetup') is not False
        # (walking, cover and sight all turned off, the Floor left as it is: the reported body, F-289)
        quiet = ('walking', 'cover', 'sight')
        if scenery == 'on' and plan['after']['floor'] == 'on' and all(plan['after'][r] == 'off' for r in quiet) \
                and any(plan['before'][r] != 'off' for r in quiet):
            self.c.warn('flags-scenery-floor', '%s collides with nothing, but the Build gives it collision as low scenery '
                        'where the tile grid reaches it, so units stand on it though it blocks no walking, gives no cover '
                        'and blocks no sight: turn its Floor off to keep it scenery they walk through' % name, **where)
        if record.get('collides') is False and changed:
            none = [r for r in changed if r != 'walking' or not occupies]
            if none:
                self.c.note('flags-no-collision', '%s collides with nothing, so no trace of the game meets it: its %s take '
                          'effect only if it gets collision' % (name, ' and '.join(piece_flags.LABELS[r] for r in none)),
                            **where)
            if 'walking' in changed and occupies:
                self.c.note('flags-no-collision-walking', '%s collides with nothing. With Blocks walking %s'
                          % (name, 'on, it may close tiles but still allow a crossing'
                                                               if plan['after']['walking'] in ('on', 'partial')
                                                               else 'off, units walk through it'), **where)
        elif record.get('bodySetup') is False and any(r in changed for r in ('walking', 'cover', 'sight')):
            self.c.note('flags-limited', '%s\'s mesh has no simple collision (BodySetup): the pathing, cover and sight sweeps '
                      'pass through it whatever its flags say' % name, **where)
        opened = [r for r in ('walking', 'sight') if plan['after'][r] == 'off' and plan['before'][r] != 'off']
        if cls == 'XComInteractiveLevelActor' and opened:
            self.c.note('flags-door', '%s is a door with %s off: units %s through it when it is shut too'
                      % (name, ' and '.join(piece_flags.LABELS[r] for r in opened),
                         ' and '.join(dict(walking='walk', sight='see')[r] for r in opened)), **where)
        if flags.get('walking') is True and plan['after']['walking'] in ('on', 'partial') \
                and (record.get('collides') is not False or occupies) \
                and piece_flags.low_piece(box, (tile_corner(self.c.scene.get('tileGrid')) or [None] * 3)[2]):
            corner = tile_corner(self.c.scene.get('tileGrid'))[2]
            reach = box[5] - (corner + piece_flags.LEVEL * math.floor((box[4] + 8 - corner) / piece_flags.LEVEL))
            self.c.warn('flags-low', '%s is too low for Blocks walking to stop anyone: it reaches %d over the bottom of its '
                      'level, under the %d the game\'s tiles need, so its tiles are only partly occupied and units still '
                      'walk into them' % (name, round(reach), piece_flags.STOPS_FROM), **where)
        # a piece units are meant to walk through that still takes the floor from the tiles under it (F-363: bPathColliding
        # on with bCanStepUpOn off ends the game's floor line, which runs down each tile's middle)
        if plan['after']['floor'] == 'closed' and plan['after']['walking'] == 'off' and record.get('collides') is not False:
            under = self.middles_under(box)
            if under:
                self.c.warn('flags-closes-tile', '%s has Blocks walking off but still closes %s: it saves bCanStepUpOn off, '
                            'so the game finds no floor for a tile whose middle is under it and units can\'t enter it. '
                            'Turn its Floor off to open %s (units then stand on its top if it is low), or stand it clear of the '
                            'tiles\' middles'
                            % (name, 'the tile under it' if under == 1 else 'up to %d tiles under it' % under,
                               'it' if under == 1 else 'them'), tiles=under, **where)
        if box and any(plan['after'][r] == 'off' and plan['before'][r] != 'off' for r in ('walking', 'cover', 'sight')) \
                and (cls in ('XComFracLevelActor', 'XComDecoFracLevelActor') or max(box[1] - box[0], box[3] - box[2], box[5] - box[4]) > FLAGS_WALL):
            self.c.note('flags-wall', '%s is a large piece (or a fracturing wall) that no longer blocks %s: units may walk or see '
                      'through what looks solid' % (name, ' or '.join(piece_flags.LABELS[r].split()[-1] for r in ('walking', 'cover', 'sight')
                                                                     if plan['after'][r] == 'off' and plan['before'][r] != 'off')), **where)
        self.counts['applied'] += 1
        self.counts['companions'] += len(plan['companions'])
        for r in changed:
            self.counts['roles'][r] += 1
        return applied, plan

    def middles_under(self, box):
        """How many tiles of the grid have their middle under a piece's world box [x0, x1, y0, y1, z0, z1] (across
        only; a turned piece's box is wider than the piece, so this is the most it covers); 0 without a box or a
        grid's corner."""
        grid = self.c.scene.get('tileGrid') or {}
        corner, dims = tile_corner(grid), grid.get('dimensions')
        if not box or not corner:
            return 0
        count = 1
        for k in (0, 1):
            first = max(0, math.ceil((box[2 * k] - corner[k] - 48.0) / 96.0))
            last = min(dims[k] - 1 if dims else math.inf, math.floor((box[2 * k + 1] - corner[k] - 48.0) / 96.0))
            count *= max(0, last - first + 1)
        return count

    def stationary_flags(self, target, parts, flags, where):
        """An original's flags changed where it stands (no move): the spec's `pieceFlags` entry, written in the map by
        the Build (native_copy set_roles), with its box for the tiles it rebuilds."""
        src, name = parts[0], short(target['actor'])
        box = self.c.boxes(parts, src['location'], src['rotation'])
        applied, plan = self.flag_plan(src, flags, name, where, box, scenery=self.c.floor_edits.scenery_reaches(box))
        if applied is None:
            return
        if plan['after']['floor'] in ('off', 'closed') and plan['before']['floor'] == 'on':
            self.floor_off.add(target['actor'])
            owned = sum(1 for f in ((self.c.scene.get('tactical') or {}).get('floorTiles') or []) if f.get('actor') == target['actor'])
            if owned:
                self.c.warn('flags-floor', '%s is no floor now: the %d tiles it is the floor of lose it unless another piece '
                          'gives floor there; the landing, mission and ladder checks count without it' % (name, owned),
                          tiles=owned, **where)
        elif plan['after']['floor'] == 'on' and plan['before']['floor'] != 'on' and plan['collides'] is not False:
            self.floor_on[target['actor']] = (name, box)
        self.edits.append(dict(name=name, target=target['actor'], flags=applied, box=[tidy(v, 3) for v in box],
                                    tiles=plan['tiles'], actorClass=src['actorClass']))
        self.c.entities.append(dict(kind='flags', target=target['actor'], actorClass=src['actorClass'], flags=applied,
                                  before=plan['before'], after=plan['after'], writes=[list(w) for w in plan['writes']],
                                  companions=plan['companions'], tiles=plan['tiles']))

    def copy_fills_tiles(self, copy, src, name, where):
        """Warn once per mesh. Occupancy sometimes shuts the tile (KB-43), but a copy with
        collision off can still be crossed in battle (KB-66). The flags alone cannot tell which."""
        record = src.get('pieceFlags') or {}
        if (copy.get('generated') or piece_flags.family_of(src.get('actorClass')) not in piece_flags.OCCUPYING
                or not (record.get('collides') is False or record.get('bodySetup') is False)):
            return
        walking = ((copy.get('flagPlan') or {}).get('after') or record.get('roles') or {}).get('walking')
        if walking not in ('on', 'partial'):
            return
        if piece_flags.low_piece(copy.get('box'), (tile_corner(self.c.scene.get('tileGrid')) or [None] * 3)[2]):
            return
        key = (src.get('sourcePackage'), src.get('mesh'))
        if key in self.warned_collision:
            return
        self.warned_collision.add(key)
        why = 'has no simple collision' if record.get('bodySetup') is False else 'has collision switched off'
        self.c.warn('flags-walking-risk', '%s %s. With Blocks walking on, copies of this mesh may close tiles '
                    'yet allow units through in battle. Test the crossing or add a thin Blocker along the barrier.'
                    % (name, why), **where)

    def copy_flags(self, copy, src, flags, name, where):
        """A copy's flags (a moved original's, an added piece's): its request goes with the copy, which the Build
        writes once it is made."""
        kind = (copy.get('generated') or {}).get('kind')
        # (a placed model's facts stand for a made shape's numbers: model_edits.facts)
        shell = (self.c.model_edits.facts(copy['generated']) if kind == 'model'
                 else (copy.get('generated') or {}).get('shell'))
        box = copy.get('box')
        reached = self.c.floor_edits.scenery_reaches(box, copy=True)
        applied, plan = (self.flag_plan(src, flags, name, where, box, made=kind, scenery=reached, shell=shell)
                         if flags else (None, None))
        if applied is None:
            # No effective request. Read the same defaults without creating a flag edit or reporting an omission.
            self.default_floor(copy, src, kind, shell, reached)
            return
        # A StaticMeshActor has only one tile setting, Floor. Keep all five explicit off values together so the
        # writer can distinguish decoration from a copy that only asked to stop giving floor.
        if not kind and not copy.get('assembly') and piece_flags.decorative_static(src.get('actorClass'), flags):
            copy['flags'] = dict(flags)
        else:
            copy['flags'] = applied
        copy['collidesAfter'] = plan['collides']
        copy['floorAfter'] = plan['after']['floor']
        copy['flagPlan'] = dict(before=plan['before'], after=plan['after'], companions=plan['companions'],
                                writes=[list(w) for w in plan['writes']])

    @staticmethod
    def default_floor(copy, src, kind, shell, reached):
        """A copy's floor and collision with no flag writes. Unknown legacy floors retain the box estimate.
        Model and shell roles are set by their own families once the flag request is known."""
        if kind in ('shell', 'model'):
            copy['collidesAfter'] = (piece_flags.shell_collides(shell) if kind == 'shell'
                                     else piece_flags.model_collides(shell))
            return
        cls, record = src.get('actorClass'), src.get('pieceFlags') or {}
        if kind and record:
            cls, record = piece_flags.made(cls, record, kind)
        collides = True if kind == 'ground' else record.get('collides', src.get('collides'))
        floor = (record.get('roles') or {}).get('floor')
        if floor is None and record.get('raw') and piece_flags.family_of(cls):
            floor = piece_flags.states(cls, piece_flags.raw_of(record)[0])['floor']
        if reached and piece_flags.low_scenery(cls, collides, copy.get('box')):
            raw, _ = piece_flags.raw_of(record)
            raw, collides, _ = piece_flags.scenery_floor(raw, {})
            floor = piece_flags.states(cls, raw)['floor']
        copy['collidesAfter'] = collides
        copy['floorAfter'] = floor
