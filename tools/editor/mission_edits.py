"""The project's map grid, its clear, its landing zones, its missions and its spawn rule, and where a mission's points
and the squad's spots stand after the edit, for the compiler.

The map's grid made larger, or smaller on a cleared map (stage, stage_max: `stage_grid`), and what lies outside it
(stage_outside, grid_box); the parts the project cleared and what each keeps outside the grid (cleared_mark,
outside_box: `parts`, `pieces_cleared`, `triggers_cleared`); the drop-in rule (spawn_rules_mark, spawn_rules_notes:
`spawn_rules`); the landing zones and the map's own landings (landing_zones, check_zones: `zones`,
`own_landings_found`, `own_count`); the missions the variant keeps or adds (missions_kept, kept_missions, kept_streams,
missions_check, mission_list) and their objects (mission_objects); and the places the game drops units at
(projected_spawns, spawn_places). The compiler's run asks for each stage in its order, and its spec and report read the
state they leave: the larger grid, the clear, the landing zones and the spawn rule go into the spec for the Build (its
shell, its clear, its config lines), the rest into the report's warnings and notes.

This family was moved out of compiler.Compiler as SpawnEdits was (review finding 23). A MissionEdits works for one
Compiler: it reads the map, the scene, the document, the copies, the cover blocks, the entities and the other families'
state from it, asks its floor family for the floor the project leaves (floor_now, added_floors, scenery_floor) and it
for a mission object's place in its stream (moved_object), and says what it finds through its error, leave_out, warn and
note, so the report and what is left out are the compiler's as before.

Its own tables and helpers (STAGE_GRID_MAX, STAGE_LEVELS_MAX, stage_max, POD_DISTANCE, tidy_zone, zone_words,
scripted_users and the others) are here, and the compiler names again those that others read through it
(compiler.STAGE_GRID_MAX, compiler.STAGE_LEVELS_MAX, compiler.stage_max). What the family shares with the compiler
(TILE, STOREY, HEADROOM, FLOOR_THICK, STAGE_MAPS, tidy, tile_corner) it takes from compiler_tables, so it
never imports the compiler.
"""
import json
import math
from pathlib import Path

# (compiler_tables puts tools/viewer and tools/bake on the path, for missions and spawns)
from compiler_tables import FLOOR_THICK, HEADROOM, STAGE_MAPS, STOREY, TILE, tidy, tile_corner, world_box
import map_identity
import council_pairs
import map_sources
import mapsini
import missions
import mission_metadata
from scene_metadata import landing_archetype
import settings
import spawns

# The parts of a map a clear takes that the Build acts on (private/plans/done/modular-clear-plan.md, section 2), the
# project's `cleared` keys: its pieces and ground (with what belonged to them), its lights, its effects and sounds, its
# triggers and sight points, and (schema 13, KB-39) Long War's patch levels, which the records then stream none of
# (drop_patches; nothing of the map's own goes). The spawn points and the landing zones a clear takes are records of
# their own.
CLEAR_PARTS = ('pieces', 'lights', 'effects', 'triggers', 'patches')
# the parts `cleared: true` of schema 1 to 8 meant, before the patch levels were a part of their own
LEGACY_PARTS = ('pieces', 'lights', 'effects', 'triggers')

# a project's larger tile grid (stage): most of the game's own maps are under 100 tiles a side, but not all
# (TempleShip is 45 by 203, AlienBase01 63 by 168); the editor makes up to 256 (16 November 2026; 128
# before), and a map past it keeps its own as its limit (stage_max)
STAGE_GRID_MAX = 256
# levels: the game's own maps go to 18 (1,152 units, the tallest of its 96: prefab plan 5.6b; prefab_bounds.PLAYED_LEVELS,
# the test stage's least height); the editor makes up to 30 (1,920 units; 14 November 2026)
STAGE_LEVELS_MAX = 30
# a unit's body as a hold area touches it (XComUnitPawn's collision cylinder: 14 round, from its floor to 128 over it;
# F-362), stream_records.js PAWN_RADIUS and PAWN_HEIGHT
PAWN_RADIUS, PAWN_HEIGHT = 14, 128
# how far a hold area's capture point's place may stand outside its box: the place is a corner of its mesh, a few units
# off it, and the editor keeps the mesh inside (exalt_models.js footprint)
CAPTURE_SLACK = 16


def stage_max(own):
    """The most a project's grid may be on each axis for a map whose own grid is `own` [nx, ny, nz]: STAGE_GRID_MAX
    tiles across and deep and STAGE_LEVELS_MAX levels, or the map's own where that is more, so a map is never past
    the limit at its own size and can still be made larger (project.js stageMax is the twin)."""
    return [max(limit, int(own[k]) if own and len(own) > k else 0)
            for k, limit in enumerate((STAGE_GRID_MAX, STAGE_GRID_MAX, STAGE_LEVELS_MAX))]


def startup_advice(grid):
    """One advisory (code, message) for an effective grid, or None. The page mirrors it in project.js.

    The smaller observed LWR failure (EXP-160, EXP-220) had 86 × 80 × 21 cells. Neither this volume
    nor 21 levels is a known engine limit. Keep the original tall-grid code when both apply.
    """
    if not grid or len(grid) < 3:
        return None
    x, y, z = grid[:3]
    if z < 21 and x * y * z < 144_480:
        return None
    code = 'stage-levels-tall' if z >= 21 else 'stage-grid-volume'
    return code, (f'{x} × {y} × {z} may need too much memory. Large grids can crash before the first turn '
                  'in LWR. Remove unused levels, leave room above the highest roof and play a Quick Build.')


# LWR's pod mutator keeps only map sections this many tiles from the squad's middle (F-90): stage-small
POD_DISTANCE = 29


def tidy_zone(z):
    """A landing zone as the spec carries it: the keys it has, the place to four decimals (web/project.js
    tidyLandingZone)."""
    out = dict(id=z['id'], location=[tidy(float(v)) for v in z['location']], direction=z['direction'],
               kind=z.get('kind') or 'normal')
    for k in ('missionType', 'councilType'):
        if z.get(k):
            out[k] = z[k]
    if z.get('alternate'):
        out['alternate'] = dict(location=[tidy(float(v)) for v in z['alternate']['location']],
                                direction=z['alternate']['direction'])
    if z.get('lwr') is False:
        out['lwr'] = False
    if z.get('ew') is True:
        out['ew'] = True
    if z.get('other'):
        out['other'] = z['other']
    if z.get('mission'):
        out['mission'] = spawns.zone_levels(z)
    if z.get('flight'):
        out['flight'] = z['flight']
    return out


def plural(n, word):
    """'1 voice line', '3 voice lines'."""
    return '%d %s%s' % (n, word, '' if n == 1 else 's')


def numbers(ns):
    """1, 2 and 5 / 3 to 7: a list of numbers in words."""
    ns = sorted(ns)
    if len(ns) > 2 and ns == list(range(ns[0], ns[-1] + 1)):
        return '%d to %d' % (ns[0], ns[-1])
    return ', '.join(str(n) for n in ns[:-1]) + (' and ' if len(ns) > 1 else '') + str(ns[-1])


def zone_words(ns):
    return 'landing zone%s %s' % ('' if len(ns) == 1 else 's', numbers(ns))


def scripted_users(record):
    """The scripted actions that drop units at a spawn point (export 33's `uses`: a SeqAct_SpawnAlien naming it, or
    an object list holding it that feeds such actions), as web/spawn_rules.js scriptedUsers reads them."""
    out = []
    for u in record.get('uses') or []:
        if not isinstance(u, dict):
            continue
        if u.get('how') == 'direct' and u.get('byClass') == 'SeqAct_SpawnAlien':
            out.append(u.get('by'))
        elif u.get('how') == 'indirect':
            out += list(u.get('then') or [u.get('by')])
    return list(dict.fromkeys(a for a in out if a))


class MissionEdits:
    def __init__(self, compiler):
        self.c = compiler
        # what run()'s stages work out, in its order (review finding 23): cleared_mark the clear; spawn_rules_mark the
        # drop-in rule; stage the larger grid; landing_zones the zones and the map's own landings. Each keeps these
        # values when the stage doesn't run (a document that stops earlier).
        self.parts = {}             # the parts the project cleared, {part: whether it keeps the outside} (cleared_mark)
        self.pieces_cleared = self.triggers_cleared = False
        self.cues = {}
        self.drop_patches = False   # the records stream none of LWR's patch levels (cleared_mark: its pieces or they cleared)
        self.spawn_rules = None
        self.map_info = None        # what Long War Rebalance is told of the map (map_info_mark)
        self.identity = None        # validated campaign names, before Build substitutes its stream copies
        self.stage_grid = None
        self.zones, self.own_landings_found, self.own_count = None, None, None
        # the map's landings no zone holds, which the Build takes out (landing_zones: spawns.unheld_actors' prefabs),
        # and their actors' paths as overrides() asks before landing_zones() has run (unheld_paths)
        self.taken_out, self._unheld = [], None
        # the missions the project keeps (missions_kept), made the first time they are asked for, then kept
        self._missions_kept = None
        # the missions' levels a clear of the triggers takes what only speaks from (talk_check)
        self.stream_clears = []
        # the map's own pieces that stand where a soldier would land (map_blockers), worked out the first time
        self._map_blockers = None

    def cue_override(self, record, where):
        """Validate a base-level script cue. The Build also compares the actual objects and links."""
        import base_cues
        try:
            move = base_cues.wish(record, self.c.doc.get('source') or {})
        except ValueError as error:
            self.c.error('base-cue', str(error), **where)
            return
        name = move['actor']
        if self.triggers_cleared or self.c.doc.get('blankBase'):
            self.c.error('base-cue', 'Keep the original map and its triggers to move %s.' % name, **where)
        elif name in self.cues or any(m['export'] == move['export'] for m in self.cues.values()):
            self.c.error('base-cue', 'Only one translation can name %s or its export.' % name, **where)
        else:
            self.cues[name] = move
            self.c.note('base-cue', 'Translate %s in place and check its script links in the package.' % name, **where)

    def stage(self):
        """The project's `stage` (optional): `grid` [nx, ny] or [nx, ny, nz], the map's tile grid made that many tiles
        from its own corner (prefab plan 5.11; the Build's shell stage resizes it) and, with nz, that many levels from
        its own bottom (5.6b), `ground` (false: lay no ground over the new area), `lines` (true: the ground drawn as a
        grid, its planes hidden and a white line on every tile edge; 5.11) and `hideGround` (true: the planes hidden, no
        lines). A stock map can only grow. A New map project or a project with its pieces cleared can also
        shrink on any axis, down to 1 tile or level. Each is at most STAGE_GRID_MAX tiles or STAGE_LEVELS_MAX levels, or the map's
        own where that is more (stage_max). A size this compiler can't build is left out (record `stage`: the map
        keeps its size, and the Build reads nothing of `stage`); an export with no tile grid is an error.
        Sets self.stage_grid to [nx, ny, nz] when the grid differs from the map's, else None (stage_asked, whose
        problem it reports)."""
        self.stage_grid = None
        stage = self.c.doc.get('stage')
        grid, own, problem = self.stage_asked()
        original = own or (self.c.scene.get('tileGrid') or {}).get('dimensions')
        effective = grid or original
        advice = startup_advice(effective)
        if advice:
            self.c.warn(*advice, grid=effective[:3], own=original[:3])
        if stage is None:
            return
        if problem:
            kind, code, words, more = problem
            if kind == 'error':
                self.c.error(code, words)
            else:
                self.c.leave_out(code, words, record='stage', **more)
            return
        bare = self.c.map in STAGE_MAPS
        grows_only = not (self.pieces_cleared or self.c.doc.get('blankBase'))
        if not bare and any(stage.get(k) is not None for k in ('lines', 'hideGround')):
            self.c.note('stage-ground', '"lines" and "hideGround" are the blank map\'s; on %s they do nothing' % self.c.map)
        if self.pieces_cleared and stage.get('ground') is not None:
            self.c.note('stage-ground', '"ground" does nothing on a cleared map: it lays no ground')
        if grid != list(own[:3]):
            self.stage_grid = grid
            if grows_only and not bare:
                words = []
                if grid[:2] != list(own[:2]):
                    words.append('the Build lays more of the map\'s ground over the new area only where it is laid as '
                                 'planes, and makes the map\'s own low scenery there (ground, pavements) walkable; '
                                 'elsewhere lay floors')
                if grid[2] > own[2]:
                    words.append('the cursor reaches the new levels by storeys the Build adds over the whole grid, above '
                                 'the map\'s own cursor volumes')
                self.c.note('stage-grown-map', '%s made larger as it is: %s' % (self.c.map, '; '.join(words)),
                          grid=grid, own=own[:3])

    def stage_asked(self):
        """The grid the project's `stage` asks for, checked as stage() checks it but saying nothing: (grid [nx, ny, nz],
        the map's own dimensions, problem), problem being None or (kind 'error' or 'leave-out', code, words, fields) for
        stage() to report, grid None with one. Needs cleared_mark (a cleared map's grid may be smaller). The flags
        read it before stage() has run (stage_grid_now), for the Build's floor for low scenery on a grown grid."""
        stage = self.c.doc.get('stage')
        if stage is None:
            return None, None, None
        grid = stage.get('grid') if isinstance(stage, dict) else None
        if not (isinstance(grid, list) and len(grid) in (2, 3) and all(isinstance(v, int) and not isinstance(v, bool) for v in grid)) \
                or any(stage.get(k) not in (None, True, False) for k in ('ground', 'lines', 'hideGround')):
            return None, None, ('leave-out', 'stage-shape', 'the project\'s map size must be {"grid": [tiles across, tiles '
                                'deep]} or {"grid": [tiles across, tiles deep, levels]}, with an optional "ground", '
                                '"lines" and "hideGround", each true or false: it is left out, and the map keeps its own '
                                'size', {})
        bare = self.c.map in STAGE_MAPS
        grows_only = not (self.pieces_cleared or self.c.doc.get('blankBase'))
        own = (self.c.scene.get('tileGrid') or {}).get('dimensions')
        if not own:
            return None, None, ('error', 'stage-grid', 'the export of %s has no tile grid to resize' % self.c.map, {})
        grid = list(grid[:2]) + [grid[2] if len(grid) == 3 else own[2]]
        if grows_only and (grid[0] < own[0] or grid[1] < own[1]):
            return None, own, ('leave-out', 'stage-grid', '%s can be made larger, not smaller, until it is cleared: %d by %d '
                               'tiles against its own %d by %d; the size is left out, and the map keeps its own'
                               % ('the blank map' if bare else self.c.map, grid[0], grid[1], own[0], own[1]),
                               dict(grid=grid, own=own[:2]))
        most = stage_max(own)
        if not (1 <= grid[0] <= most[0] and 1 <= grid[1] <= most[1]):
            return None, own, ('leave-out', 'stage-grid', 'the map can be from 1 to %d tiles across and 1 to %d deep (asked: '
                               '%d by %d); the size is left out, and the map keeps its own'
                               % (most[0], most[1], grid[0], grid[1]), dict(grid=grid, own=own[:3]))
        lowest = own[2] if grows_only else 1
        if not lowest <= grid[2] <= most[2]:
            return None, own, ('leave-out', 'stage-grid', 'the map can be from %d up to %d levels high (asked: %d); the size '
                               'is left out, and the map keeps its own' % (lowest, most[2], grid[2]),
                               dict(grid=grid, own=own[:3]))
        return grid, own, None

    def stage_grid_now(self):
        """stage_grid, before stage() has set it too: the grid as the project has it, [nx, ny, nz] where it differs
        from the map's, else None."""
        grid, own, problem = self.stage_asked()
        return grid if grid and not problem and grid != list(own[:3]) else None

    def spawn_rules_mark(self):
        """The project's `spawnRules` (schema 4; spawns plan, SP8): left out or null, scripted drop-ins play as the
        install plays them; {"dropIns": "placed"}, Long War's scripted drop-ins land where placed: the Build adds the
        variant to its drop-in mutator's ExcludeMaps list (DefaultRandomSpawns.ini). Anything else (a newer editor's
        rule this one can't build) is left out (spawn-rules): the drop-ins play as the install plays them."""
        self.spawn_rules = None
        rules = self.c.doc.get('spawnRules')
        if rules is None:
            return
        if rules != {'dropIns': 'placed'}:
            self.c.leave_out('spawn-rules', 'the project\'s spawn rules must be {"dropIns": "placed"} or left out; it has '
                           '%s, which this editor can\'t build: the rule is left out, and scripted drop-ins play as the '
                           'install plays them' % json.dumps(rules)[:160], record='spawnRules')
            return
        self.spawn_rules = dict(dropIns='placed')

    def map_info_mark(self):
        """The project's `lwrMapInfo` (schema 6; Map settings' Long War Rebalance section): what LWR 3.00.00 beta 17
        and later is told of the map, {"alienDensity"?: Light, Moderate, Heavy or Swarming (the largest abduction the
        map suits), "holdTheLine"?: No or Yes} (missions.MAP_INFO). The Build writes a MapInfo line for each into the
        manifest's config.mapInfo, and a map pack's ini carries them; the map itself is not changed. Left out, null
        or empty: no line, so LWR takes the map as any other. Anything else (a newer editor's key or value) is left
        out whole (lwr-map-info)."""
        self.map_info = None
        info = self.c.doc.get('lwrMapInfo')
        if info is None or info == {}:
            return
        if not missions.valid_map_info(info):
            self.c.leave_out('lwr-map-info', 'the project\'s Long War Rebalance map info must be {%s}, each left out or one '
                             'of its values; it has %s, which this editor can\'t build: it is left out, and LWR takes the '
                             'map as any other' % (', '.join('"%s": %s' % (k, ' | '.join(values)) for k, (_, values) in missions.MAP_INFO.items()),
                                                    json.dumps(info)[:160]), record='lwrMapInfo')
            return
        self.map_info = {k: info[k] for k in missions.MAP_INFO if k in info}
        self.c.note('lwr-map-info-set', '%s reads the map\'s info from its map pack (%s): a pack exported from Manage projects '
                    'carries it in its XComLWRMapPacks.ini' % (missions.MAP_INFO_SINCE, missions.map_info_words(self.map_info)))

    def spawn_rules_notes(self):
        """Notes on the spawn rule (spawns plan, SP8): dropins-placed says what it covers, the scripted actions that
        drop aliens in at points of the map and of the streams of the missions the variant keeps (export 33's `uses`),
        and that wave systems are never moved by Long War; dropins-base-excluded, with no rule, that the install's
        ExcludeMaps names the base map (the Chryssalid Hive) but not the variant, which has a name of its own."""
        variant = self.c.out['shipAs']
        if self.spawn_rules:
            actions = set()
            for r in self.c.scene.get('spawns') or []:
                if isinstance(r, dict) and r.get('kind') == 'dropIn':
                    actions.update(('the map', a) for a in scripted_users(r))
            for _, _, stream, objects in self.kept_streams():
                for o in objects:
                    if o.get('kind') == 'dropIn':
                        actions.update((stream, a) for a in scripted_users(o))
            labels = [m.get('label') or 'mission %d' % (i + 1) for i, m in self.kept_missions()]
            labels += ['%s (added)' % missions.label(k) for k in sorted(self.c.added_kinds())]
            places = sorted({where for where, _ in actions})
            covers = ('%d scripted %s in %s' % (len(actions), 'action' if len(actions) == 1 else 'actions', ', '.join(places))
                      if actions else 'every scripted drop-in (the export finds no scripted action dropping aliens in)')
            self.c.note('dropins-placed', 'Scripted drop-ins land where placed: the Build adds %s to Long War\'s ExcludeMaps list '
                      '(DefaultRandomSpawns.ini), for %s of %s (%s), and Long War\'s drop-in mutator gives them neither its '
                      'overwatch nor its reveal; wave systems\' drop-ins are never moved by Long War. Plain Enemy Within '
                      'plays them where placed already, and the Build writes nothing there'
                      % (variant, covers, 'the one mission' if len(labels) == 1 else 'every mission', ', '.join(labels)),
                      actions=len(actions), missions=labels)
            return
        game = getattr(self.c.library, 'game', None)
        if not isinstance(game, (str, Path)) or not game:
            return
        import spawnrules
        try:
            found = spawnrules.rules(game)
        except (OSError, ValueError):
            return
        if found.get('dropIns') == 'active' and spawnrules.excluded(found, self.c.map) and not spawnrules.excluded(found, variant):
            self.c.note('dropins-base-excluded', 'Long War\'s ExcludeMaps names %s, so its drop-in mutator leaves the map\'s '
                      'scripted drop-ins where placed; %s has a name of its own, and Long War moves them near the squad '
                      'there unless the project leaves them where placed (the Spawns view\'s flyout)' % (self.c.map, variant))

    def cleared_mark(self):
        """The project's `cleared` (schema 9; private/plans/done/modular-clear-plan.md, section 4): the parts of the map
        the project cleared, {part: {"keepOutside"?: true}}, each one of CLEAR_PARTS, `keepOutside` saying that part's
        clear left what stands wholly outside the play area. The Build's clear_level takes out of each part what the
        editor never showed (the pieces, the lights it edits, the spawn points and landing zones go by their own
        records); the Pieces part also lets the grid shrink, lays no ground and puts one rebuild volume over the grid.
        The patch levels' part (schema 13) takes nothing out of the map: the records stream none of Long War's patch
        levels, as with the pieces cleared, and its `keepOutside` means nothing (a level goes whole).
        `true` (schema 1 to 8) is the first four parts, `clearKeepsOutside` on each and the triggers left out with
        `clearKeepsTriggers` (F-159), so an old project builds as it did. A shape it can't read is left out
        (cleared-shape): that part, or the whole mark, is not cleared.
        Sets self.parts ({part: whether it keeps the outside}), self.pieces_cleared and self.triggers_cleared, and
        self.drop_patches."""
        doc = self.c.doc
        cleared, parts = doc.get('cleared', False), {}
        if cleared is True:
            # (schema 1 to 8) `clearKeepsOutside` and `clearKeepsTriggers`, read only with `cleared: true`
            keeps = {}
            for key, without in (('clearKeepsOutside', 'the clear takes out what lies outside the play area too'),
                                 ('clearKeepsTriggers', 'the clear takes out the map\'s triggers')):
                value = doc.get(key, False)
                if not isinstance(value, bool):
                    self.c.leave_out('cleared-shape', '"%s" must be true or false: it is left out, and %s' % (key, without),
                                     record=key)
                    value = False
                keeps[key] = value
            parts = {k: keeps['clearKeepsOutside'] for k in LEGACY_PARTS
                     if not (k == 'triggers' and keeps['clearKeepsTriggers'])}
        elif isinstance(cleared, dict):
            for k, v in cleared.items():
                if k not in CLEAR_PARTS or not isinstance(v, dict) or set(v) - {'keepOutside'} \
                        or v.get('keepOutside', False) not in (True, False):
                    self.c.leave_out('cleared-shape', 'the clear\'s part %s must be one of %s, each {} or {"keepOutside": '
                                     'true}: it is left out, and the map is built with that part not cleared'
                                     % (json.dumps(k), ', '.join(CLEAR_PARTS)), record='cleared', part=str(k))
                    continue
                parts[k] = v.get('keepOutside') is True and k != 'patches'
        elif cleared is not False:
            self.c.leave_out('cleared-shape', '"cleared" must be the parts the project cleared ({"pieces": {}, ...}) or '
                             'true or false: it is left out, and the map is built as not cleared (its pieces go by their '
                             'own delete records)', record='cleared')
        self.parts = {k: parts[k] for k in CLEAR_PARTS if k in parts}
        self.pieces_cleared = 'pieces' in self.parts
        self.triggers_cleared = 'triggers' in self.parts
        if self.pieces_cleared and not (self.c.scene.get('tileGrid') or {}).get('dimensions'):
            self.c.error('cleared-grid', 'the export of %s has no tile grid, which a cleared map\'s Build covers with its '
                       'cursor and rebuild volumes' % self.c.map)
        # LWR's patch levels for the map (patch_*): with its pieces cleared, the map's records stream none of them (the
        # Build's config_lines, `dropPatches`), their pieces, lights, rebuild volumes and load scripts all made for the
        # map that is gone (KNOWN-BUGS.md KB-23, F-163); the no-spawn volumes and meld points some carry go with them.
        # The mission's own streamed levels are left. (Before, a cleared map streamed copies with the pieces out.)
        # Their own part (schema 13) drops them from a map whose pieces stay: the hidden cover blocks they stand in
        # place of the map's own pieces go with them, which a delete of those pieces leaves giving cover (KB-39, F-265).
        self.drop_patches = self.pieces_cleared or 'patches' in self.parts
        if 'patches' in self.parts and not self.pieces_cleared:
            names = [s for _, m in self.kept_missions() for s in m.get('streams') or [] if mapsini.is_patch(s)]
            self.c.note('patches-dropped', 'The variant streams none of Long War\'s patch levels (%s): the map\'s own pieces '
                        'stand as the original made them, without the patches\' cover blocks, ladders, lights and the '
                        'scripts that change them as the map loads' % (', '.join(dict.fromkeys(names)) or 'its missions stream none'),
                        streams=list(dict.fromkeys(names)))

    def outside_box(self):
        """What a clear that keeps the scenery outside the play area counts as the play area, across: [x0, y0, x1, y1],
        the map's level volume (playableBounds, in the viewer's basis [x, up, y]) and the grid as the project has it
        together. A piece or an actor wholly outside it stays."""
        b, g = self.c.scene.get('playableBounds') or {}, self.grid_box()
        boxes = ([[b['min'][0], b['min'][2], b['max'][0], b['max'][2]]] if b.get('min') and b.get('max') else []) \
            + ([[g[0], g[1], g[3], g[4]]] if g else [])
        if not boxes:
            return None
        return [float(min(v[0] for v in boxes)), float(min(v[1] for v in boxes)),
                float(max(v[2] for v in boxes)), float(max(v[3] for v in boxes))]

    def grid_box(self):
        """The tile grid as the project has it: [x0, y0, z0, x1, y1, z1], or None without one."""
        grid = self.c.scene.get('tileGrid') or {}
        if not grid.get('origin') or not grid.get('dimensions'):
            return None
        o, size = grid['origin'], grid.get('size') or [TILE, TILE, STOREY]
        dims = self.stage_grid or grid['dimensions']
        return [float(o[0]), float(o[1]), float(o[2]), float(o[0]) + dims[0] * size[0], float(o[1]) + dims[1] * size[1],
                float(o[2]) + dims[2] * size[2]]

    def stage_outside(self):
        """The warning for the project's pieces and cover blocks wholly outside a grid the project sized
        (stage-outside): counted, the first few named. A piece is outside when the middle of its box's floor is
        outside the grid's sides, or its box reaches no level of the grid (a piece sunk into the ground, or reaching
        over its top, still stands in it). Lights and building floors are left out: a light lights anything, and a
        floor box beyond the grid only covers a place with no tiles (14 November 2026: warnings only for
        what can cause a problem in the game)."""
        if not self.stage_grid:
            return
        g = self.grid_box()

        def outside(b):
            x, y = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
            return not (g[0] <= x <= g[3] and g[1] <= y <= g[4]) or b[5] < g[2] or b[4] > g[5]
        out = []
        for c in self.c.copies:
            if outside(c['box']):
                out.append(c['label'].split(':', 1)[-1])
        for c in self.c.covers:
            if c.get('box') and outside(c['box']):
                out.append(c['name'])
        if out:
            self.c.warn('stage-outside', '%d of the project\'s pieces stand outside the %d by %d by %d '
                      'grid: there are no tiles there to stand on or take cover by (%s%s)'
                      % (len(out), self.stage_grid[0], self.stage_grid[1], self.stage_grid[2], ', '.join(out[:5]),
                         ', ...' if len(out) > 5 else ''), count=len(out), names=out[:12])

    # ---------------------------------------------------------------- landing zones (Clear map plan, section 4)
    def landing_zones(self):
        """The project's landing zones (`landingZones`, optional): checked for shape, then warned of: a soldier point
        over no floor (landing-floor), a piece standing on one (landing-blocked: the project's or the map's own), a zone outside the grid
        (landing-outside), more zones than the map has landings of its own (landing-lwr-only), a zone that plays
        nowhere (landing-unused), none (landing-none). A zone this compiler can't read, or whose id an earlier one has,
        is left out (landing-shape) and the rest are the variant's; a list that is no list, or whose zones are all left
        out, is as no list: the base map's lines are copied. Without the list, the map's own landings are checked the
        same way on a cleared or resized project. Sets self.zones (the list, tidied, or None) and self.own_count."""
        self.zones = None
        own = spawns.own_landings(self.c.scene)
        self.own_landings_found = own
        self.own_count = len(own)
        raw = self.c.doc.get('landingZones')
        if raw is not None and not isinstance(raw, list):
            self.c.leave_out('landing-shape', '"landingZones" must be a list of landing zones: it is left out, and the '
                           'variant lands as %s does' % self.c.map, record='landingZones')
            raw = None
        kept, ids, levels = [], set(), []
        for k, z in enumerate(raw or []):
            where = dict(record='landingZones[%d]' % k)
            if not spawns.valid_zone(z):
                self.c.leave_out('landing-shape', 'landing zone %d is not {id, location: [x, y, z], direction, kind, ...}: '
                               'it is left out' % (k + 1), **where)
            elif z['id'] in ids:
                self.c.leave_out('landing-shape', 'landing zone %d has the id of an earlier one (%s): it is left out'
                               % (k + 1, z['id']), **where)
            else:
                ids.add(z['id'])
                # (the mission levels ticked on it land there too: the stream family's, the Skyranger place plan's E1;
                # a zone saved before schema 18 that stood for one level's landing alone reads as that tick alone)
                z = spawns.ticked(z)
                kept.append(z)
                if spawns.zone_levels(z):
                    levels.append((len(kept) - 1, k, z))
        mine = [z for z in kept if not spawns.mission_only(z)]
        self.map_zones(raw, kept if mine else [], levels)
        self.c.stream_edits.mission_zones(levels, checked=self.zones is not None)
        self.c.stream_edits.evac_follow()
        self.c.stream_edits.landing_check()

    def map_zones(self, raw, kept, levels):
        """landing_zones' part for the map's own landings: `kept` its valid zones (none when every one is there for
        missions' landings alone: spawns.mission_only), `levels` those that tick a mission level."""
        own = self.own_landings_found
        if raw and not kept and not levels:
            # every zone left out: the variant lands as the map does, not at none
            self.c.note('landing-own', 'every landing zone of the project is left out: the variant lands as %s does' % self.c.map)
            raw = None
        elif raw and not kept:
            # (only zones for missions' landings alone: the map's landings are as the map has them)
            raw = None
        if raw is None:
            if self.pieces_cleared or self.stage_grid:
                self.check_zones([dict(o['zone'], id='own%d' % (k + 1)) for k, o in enumerate(own)], own=True)
            return
        self.zones = [tidy_zone(z) for z in kept]
        if not self.zones:
            self.c.warn('landing-none', 'the project has no landing zone: LWR gets no line for the map, and a plain '
                      'install plays the map\'s own landing where it stands')
            return
        slots = spawns.own_slots(self.zones, self.own_count)
        lwr_only = [k + 1 for k in range(len(self.zones)) if k not in slots and self.zones[k].get('lwr', True) is not False]
        # (a zone missions land at is played by them: the Skyranger place plan, E1)
        nowhere = [k + 1 for k in range(len(self.zones)) if k not in slots and self.zones[k].get('lwr', True) is False
                   and not spawns.zone_levels(self.zones[k])]
        if lwr_only:
            self.c.warn('landing-lwr-only', '%s %s under Long War only: a plain install plays the map\'s %d landing%s of '
                      'its own, at the zones marked Plain EW' % (zone_words(lwr_only), 'plays' if len(lwr_only) == 1 else 'play',
                                                                self.own_count, '' if self.own_count == 1 else 's'),
                      zones=lwr_only)
        marked = [k + 1 for k, z in enumerate(self.zones) if z.get('ew') is True]
        if spawns.explicit(self.zones) and len(marked) > self.own_count:
            self.c.warn('landing-ew-extra', '%d zones are marked Plain EW, and the map has %d landing%s of its own: %s '
                      'play%s under Long War only' % (len(marked), self.own_count, '' if self.own_count == 1 else 's',
                                                      zone_words(marked[self.own_count:]),
                                                      's' if len(marked) - self.own_count == 1 else ''),
                      zones=marked[self.own_count:])
        # the landings no zone holds go, each with its grounded Skyranger (KB-38, F-264): the last groups, so the
        # groups kept keep their numbers (an export before 22 names no landing's prefab: those stay)
        gone = spawns.unheld(self.zones, self.own_count)
        self.taken_out = spawns.unheld_actors(own, self.zones)['prefabs'] if gone else []
        if gone and self.taken_out:
            self.c.note('landing-own-out', "the map's own landing%s %s (%s) %s taken out of the map with %s grounded "
                        "Skyranger%s: no zone is marked Plain EW for %s" % (
                            '' if len(gone) == 1 else 's', numbers([k + 1 for k in gone]),
                            ', '.join(str(own[k].get('group') or '?') for k in gone), 'is' if len(gone) == 1 else 'are',
                            'its' if len(gone) == 1 else 'their', '' if len(gone) == 1 else 's',
                            'it' if len(gone) == 1 else 'them'),
                        landings=[k + 1 for k in gone], prefabs=self.taken_out)
        elif len(slots) < self.own_count:
            self.c.warn('landing-ew-fewer', 'a plain install also lands at %d of the map\'s own landing%s where the map has '
                        '%s: only %d zone%s %s marked Plain EW' % (
                            self.own_count - len(slots), '' if self.own_count - len(slots) == 1 else 's',
                            'it' if self.own_count - len(slots) == 1 else 'them', len(slots), '' if len(slots) == 1 else 's',
                            'is' if len(slots) == 1 else 'are'),
                        missing=self.own_count - len(slots))
        if nowhere:
            self.c.warn('landing-unused', '%s %s no line for Long War and %s none of the map\'s own landings, so %s '
                      'never played' % (zone_words(nowhere), 'has' if len(nowhere) == 1 else 'have',
                                        'is' if len(nowhere) == 1 else 'are', 'it is' if len(nowhere) == 1 else 'they are'),
                      zones=nowhere)
        self.check_zones(self.zones)

    def unheld_paths(self):
        """The actors (paths) of the map's landings no zone of the project holds (spawns.unheld_actors), which the
        Build takes out whole. Read from the project's list as landing_zones keeps it (its valid zones, ids unique),
        so that overrides(), which runs first, can ask; worked out once."""
        if self._unheld is None:
            raw = self.c.doc.get('landingZones')
            kept, ids = [], set()
            for z in raw if isinstance(raw, list) else []:
                if spawns.valid_zone(z) and z['id'] not in ids:
                    ids.add(z['id'])
                    kept.append(z)
            self._unheld = spawns.unheld_actors(spawns.own_landings(self.c.scene), kept)['actors'] if kept else set()
        return self._unheld

    def identity_mark(self):
        """A changed mission name must be safe for every selected record. Do not fall back to all
        missions or a different family when this particular selection cannot be built."""
        doc = self.c.doc
        blank = 'blankBase' in doc
        area = doc.get('loadoutArea')
        if not blank and 'mapIdentity' not in doc and 'loadoutArea' not in doc:
            return
        if why := map_identity.document_problem(doc):
            return self.c.error('blank-base' if blank else 'map-identity', why)
        library = self.c.library
        game = getattr(library, 'game', None)
        if not game:
            return self.c.error('map-identity', 'Checking mission names needs the game records. Compile with the game and cache.')
        records = map_sources.records_of(game, getattr(library, 'imported', None), self.c.map)
        # The export stores each mission's label but not its family, ship or rotation. Confirm that the
        # record indices still refer to those same missions before trusting the install's richer data.
        exported = [m for m in self.c.scene.get('missions') or [] if isinstance(m, dict)]
        if records and (len(records) != len(exported) or any(
                m.get('kind') != missions.kind_key(line) or m.get('display') != mapsini.field(line, 'DisplayName')
                for m, line in zip(exported, sorted(records, key=mapsini.bare_map)))):
            return self.c.error('map-identity', 'The mission records differ from this export. Prepare the map again and check Missions.')
        if self.missions_kept()[1]:
            return self.c.error('map-identity', 'Check Missions. A selected mission would be omitted.')
        plan = map_identity.preview(records, self.c.out['shipAs'], doc.get('mapIdentity'), doc.get('missions'),
                                    lwr=settings.game_kind(game) == 'lwr', blank=blank, loadout_area=area, game=game)
        if 'mapIdentity' in doc:
            self.identity = plan
        if not plan['ok']:
            self.c.error('map-identity' if self.identity else 'loadout-area', ' '.join(plan['errors']))
        elif blank and 'Special/Bomb' in self.c.added_kinds():
            self.bomb_source(game)

    def bomb_source(self, game):
        """The LWR mission needs the installed donor even when none of its objects move.
        Its copied actors are addressed by name, so the prepared layout must describe the same groups."""
        kind, stream = 'Special/Bomb', missions.BOMB_STREAM
        path = map_sources.stream_file(game, None, self.c.map, stream)
        source = mission_metadata.donor_objects(path).get(kind)
        saved = (self.c.scene.get('donors') or {}).get(kind)
        if not source:
            return self.c.error('mission-bomb-source', f'Council bomb needs {stream}.upk. Check the LWR install '
                                'and prepare the map again.', stream=stream)

        def groups(info):
            members = {}
            for obj in info.get('missionObjects') or []:
                group = obj.get('group')
                if group == 'bomb' or str(group).startswith('node:'):
                    members.setdefault(group, {})[obj['actor']] = (obj.get('role'), obj.get('location'))
            return members

        actual = groups(source)
        roles = {group: {role for role, _ in members.values()} for group, members in actual.items()}
        if (not {'bomb', 'button', 'point', 'visible', 'waypoint', 'rebuild', 'effect'} <= roles.get('bomb', set())
                or len(roles) < 2 or any(not {'node', 'button', 'rebuild', 'effect'} <= parts
                                         for name, parts in roles.items() if name != 'bomb')):
            return self.c.error('mission-bomb-source', f'{stream} lacks the bomb, power nodes or their helpers. '
                                'Check the LWR install.', stream=stream)
        if not isinstance(saved, dict) or saved.get('stream') != stream or groups(saved) != actual:
            self.c.error('mission-bomb-source', 'The bomb and its helpers differ from the installed mission. '
                         'Prepare the map again before building.', stream=stream)

    def missions_kept(self):
        """The project's `missions` as the Build writes them (mission types plan, D1): (its entries the Build can
        write, in order, or None for every record of the base map; [(where, why) of each part left out]). An entry the
        Build can't write is left out, and so is the whole value when it is no list or empty, or when none of its
        entries can be written: the variant then serves every record of the base map, as with no list. build.py
        writes the records of this list (the report's `missions`)."""
        if self._missions_kept is None:
            listed, dropped = self.c.doc.get('missions'), []
            records = len([m for m in self.c.scene.get('missions') or [] if isinstance(m, dict)])
            if listed is not None and (not isinstance(listed, list) or not listed):
                dropped.append((dict(record='missions'), 'the project\'s missions must be a list of at least one'))
                listed = None
            council = self.c.scene.get('councilMissions') or {}
            requested = council_pairs.selected(listed)
            if requested and (len(set(requested)) != len(requested) or any(
                    kind not in council or kind not in council_pairs.pair(self.c.map)[1] for kind in requested)
                    or any(isinstance(e, dict) and e.get('kind') in requested and set(e) != {'kind'} for e in listed)):
                self.c.error('mission-council', 'This Council selection is unavailable. Prepare the original layout '
                             'again and select each compatible mission once in Missions.')
            kept = [e for e in listed if missions.valid_entry(e, records, council)] if listed is not None else None
            for k, e in enumerate(listed or []):
                if not missions.valid_entry(e, records, council):
                    dropped.append((dict(record='missions[%d]' % k), 'mission %d of the project\'s list is neither one of the '
                                    'base map\'s %d records nor a kind a record alone gives a map (%s)'
                                    % (k + 1, records, ', '.join(missions.ADDED_KINDS))))
            self._missions_kept = (kept or None, dropped)
        return self._missions_kept

    def kept_missions(self):
        """The base map's missions the variant keeps (mission types plan, D1): [(index, the export's mission)]: the
        entries of the project's `missions` (missions_kept) that name a record ({record: i}), else every mission of
        the export."""
        found = [m for m in self.c.scene.get('missions') or [] if isinstance(m, dict)]
        listed = self.missions_kept()[0]
        if not isinstance(listed, list):
            return list(enumerate(found))
        council = self.c.scene.get('councilMissions') or {}
        return [(e['record'], found[e['record']]) for e in listed if 'record' in e] + [
            (kind, council[kind]) for kind in council_pairs.selected(listed)]

    def kept_streams(self):
        """Each stream of the missions the variant keeps with its objects (export 24): [(label, index or kind, stream,
        objects)], the kept records' streams, then an added kind's donor stream (export 33: the added bomb's
        Slaughterhouse stream) where no kept record streams it already."""
        streams = self.c.scene.get('streams') or {}
        out, named = [], set()
        for index, mission in self.kept_missions():
            label = mission.get('label') or 'mission %d' % (index + 1)
            for name in mission.get('streams') or []:
                named.add(name)
                objects = (streams.get(name) or {}).get('missionObjects') or []
                if objects:
                    out.append((label, index, name, objects))
        for kind in sorted(self.c.added_kinds()):
            donor = (self.c.scene.get('donors') or {}).get(kind)
            if isinstance(donor, dict) and donor.get('stream') and donor['stream'] not in named and donor.get('missionObjects'):
                out.append(('%s (added)' % missions.label(kind), kind, donor['stream'], donor['missionObjects']))
        return out

    def missions_check(self):
        """What an edit means for the map's missions (private/plans/done/mission-types-plan.md): a note for a map the
        game knows by its whole name (missions.NAMED_MAPS: the Build's records can't keep it, plan Part B), and, for
        each mission the variant keeps, its stream's objects (export 24) against the edit (C3): mission_objects."""
        why = missions.named_map(self.c.map) or (missions.named_map(self.c.package) if self.c.package != self.c.map else None)
        if why:
            self.c.note('named-map', '%s is known by its name in the game\'s script, which a variant can\'t keep: %s.'
                      % (self.c.map, why))
        self.mission_list()
        self.mission_objects()
        self.spawn_places()
        self.spawn_rules_notes()
        self.talk_check()

    def mission_list(self):
        """The project's `missions` (D1, optional): what of it is left out (missions_kept: an entry the Build can't
        write; the whole list, when it is no list, is empty or keeps nothing, so the variant serves every record of the
        base map); a warning for a UFO mission on a map with no UFO building (mission-ufo: Long War puts the
        commander's pod in the UFO's building volume, O-5), a note for a bomb mission added (mission-bomb: Long War's
        mutator places it; plain Enemy Within plays Slaughterhouse's places)."""
        listed, dropped = self.missions_kept()
        for kind in council_pairs.selected(listed):
            mission = self.c.scene['councilMissions'][kind]
            if self.pieces_cleared:
                self.c.error('mission-council', 'Restore the original layout before adding its paired Council mission.')
            if kind == council_pairs.RESCUE:
                self.c.note('mission-council-exit', 'The landing zone moves the rescue squad. The scripted exit stays in place.')
            if not mission['landing'] and self.zones:
                if kind == council_pairs.EXTRACTION:
                    self.c.note('mission-council-exit', 'The extraction objective stays at the original scripted exit. '
                                'Check the route from the squad start.')
                elif kind == council_pairs.ASSAULT:
                    self.c.note('mission-council-flight', 'The fast-rope intro follows the Truck Stop squad start.')
            self.c.note('mission-council', f"{mission['label']} uses {mission['stream']} from {mission['source']}. "
                        "Install or export as Replace. Check the squad start and objectives.", missionKind=kind)
        for where, why in dropped:
            self.c.leave_out('missions', '%s: %s left out' % (why, 'it is' if where['record'] == 'missions' else 'that entry is'),
                           **where)
        if dropped and listed is None:
            self.c.note('missions-all', 'the project\'s missions list keeps no mission the Build can write: the variant '
                      'serves every mission of %s' % self.c.map)
        if listed is None:
            return
        kinds = {e['kind'] for e in listed if 'kind' in e}
        if kinds & {'Crash', 'LandedUFO'}:
            gone = {e['actor'] for e in self.c.building_edits.edits if e.get('deleted')}
            ufo = any(b.get('kind') == 'ufo' for b in self.c.building_edits.new_buildings) or any(
                e.get('isUfo') and e.get('name', e.get('actor')) not in gone and e.get('actor') not in gone
                for e in self.c.scene.get('buildings') or [])
            if self.c.doc.get('blankBase'):
                # The generated source has no ship. Check the actual compiled volumes after edits and resizing.
                grid = self.grid_box()
                if not grid or not any(all(box[i] < grid[i + 3] and box[i + 3] > grid[i] for i in range(3))
                                       for b in self.c.building_edits.new_buildings if b['kind'] == 'ufo'
                                       for floor in b['floors'] for box in floor['boxes']):
                    self.c.error('mission-ufo', 'Place a UFO building inside the tile grid for the UFO mission. '
                                 'Long War uses its volume for the commander’s pod.')
            elif not ufo:
                self.c.warn('mission-ufo', 'the project is for a UFO mission and the map has no UFO building: Long War puts '
                          'the commander\'s pod in the UFO, so place a UFO prefab')
        if 'Special/Bomb' in kinds:
            if self.c.doc.get('blankBase'):
                stream = missions.BOMB_STREAM
                hidden = self.c.stream_hides.get(stream, set())
                for obj in self.c.scene['donors']['Special/Bomb']['missionObjects']:
                    if obj.get('group') and obj['actor'].rsplit('.', 1)[-1] in hidden:
                        self.c.error('mission-bomb-helper', 'Keep the bomb and power nodes with all their helpers. '
                                     'Restore the deleted mission object.', stream=stream, actor=obj['actor'])
            self.c.note('mission-bomb', 'the bomb mission streams %s: Long War\'s bomb mutator places its bomb and power '
                      'nodes on the map; plain Enemy Within would play them where Slaughterhouse has them'
                      % missions.BOMB_STREAM)

    def template_mission(self):
        """The export's mission an added kind's record is made from (build.template_record, mapsini.slot_record):
        the map's abduction, else its first that is no council mission, else its first; None for a map with none."""
        found = [m for m in self.c.scene.get('missions') or [] if isinstance(m, dict)]
        council = lambda m: str(m.get('kind') or '').startswith('Special/')  # noqa: E731
        return next((m for m in found if m.get('kind') == 'Abduction'), next((m for m in found if not council(m)),
                                                                             found[0] if found else None))

    def talk_check(self):
        """What of the missions' scripts only speaks (the fixes batch plan, Part C; export 51's `talk` and `talkOnly`,
        kismet_talk.py). An added kind's record leaves out a level of its template that holds nothing but talk (the
        Build's config_lines): a note (talk-cleared) says so. With the triggers cleared, every mission's level the
        variant streams (its kept records', an added kind's template's that stay, the added bomb's donor) in which the
        clear takes something is listed for the Build to copy with it taken (self.stream_clears), each with a note of
        what goes (talk-cleared) and of the voice lines left in the mission's script (talk-left); and a note of the map's
        own voice lines the clear switches off (talk-cleared). Notes, not warnings: nothing of a mission changes."""
        streams = self.c.scene.get('streams') or {}
        kinds = sorted(self.c.added_kinds())
        template = self.template_mission() if kinds else None
        left_out = []
        if template:
            left_out = [s for s in template.get('streams') or [] if (streams.get(s) or {}).get('talkOnly') is True]
            for s in left_out:
                talk = (streams.get(s) or {}).get('talk') or {}
                what = ('only the voice lines of %s\'s %s' % (self.c.map, template.get('label') or 'first mission')
                        if talk.get('voiceLines') or talk.get('sight') else 'nothing the battle needs')
                self.c.note('talk-cleared', 'the added %s stream%s none of %s: it holds %s'
                            % (', '.join(missions.label(k) for k in kinds), 's' if len(kinds) == 1 else '', s, what), stream=s)
        self.stream_clears = []
        if not self.triggers_cleared:
            return
        own = (self.c.scene.get('triggerCounts') or {}).get('talk')
        if own:
            self.c.note('talk-cleared', 'the clear switches off %d voice line%s the map\'s script plays at a moment of the '
                        'battle' % (own, '' if own == 1 else 's'))
        named = {}
        for index, mission in self.kept_missions():
            for s in mission.get('streams') or []:
                named.setdefault(s, mission.get('label') or 'mission %d' % (index + 1))
        if template:
            for s in template.get('streams') or []:
                if s not in left_out:
                    named.setdefault(s, '%s (added)' % ', '.join(missions.label(k) for k in kinds))
        for kind in kinds:
            donor = (self.c.scene.get('donors') or {}).get(kind)
            if isinstance(donor, dict) and donor.get('stream'):
                named.setdefault(donor['stream'], '%s (added)' % missions.label(kind))
        for s, label in sorted(named.items()):
            info = streams.get(s) if isinstance(streams.get(s), dict) else next(
                (d for d in (self.c.scene.get('donors') or {}).values() if isinstance(d, dict) and d.get('stream') == s), {})
            talk = info.get('talk') if isinstance(info, dict) else None
            if mapsini.is_patch(s) or not isinstance(talk, dict):
                continue
            taken = [(talk.get('voiceLines') or 0, 'voice line'), (talk.get('sight') or 0, 'sight point'),
                     (talk.get('volumes') or 0, 'touch trigger')]
            if talk.get('events') or talk.get('sight') or talk.get('volumes'):
                self.stream_clears.append(s)
                words = [plural(n, w) for n, w in taken if n]
                self.c.note('talk-cleared', 'in %s (%s) the clear takes what only speaks: %s; the mission\'s own script '
                            'stays' % (s, label, ', '.join(words) or 'its silent events'), stream=s)
            if talk.get('left'):
                self.c.note('talk-left', '%s of %s (%s) stay%s: the mission\'s script runs through them'
                            % (plural(talk['left'], 'voice line'), s, label, 's' if talk['left'] == 1 else ''), stream=s)

    # a mission's objects that a soldier, the operative or a VIP must reach, or that stand for an objective: a warning
    # when the edit leaves one over no floor or inside a piece (C3); drop-in points and pods only get a note (Long War
    # places most of its drop-ins and pods itself)
    MISSION_REACHED = {'capturePoint', 'radar', 'bomb', 'powerNode', 'use', 'soldier', 'landing', 'operative', 'vip'}
    MISSION_SPAWNS = {'dropIn', 'pod'}
    # an added kind's objects warned of while they stand where the donor's map has them (mission-donor-place): the
    # bomb's objectives (an added EXALT mission's parts are placed or the Build refuses, its arrays and reinforcement
    # points left unplaced go out of its copy: stream_edits.exalt_needs, the EXALT stages plan)
    DONOR_PLACED = {'bomb', 'powerNode'}

    def mission_objects(self):
        """C3, for each mission the variant keeps (kept_missions) and each stream of it that has objects: a warning
        (mission-object) for an objective, a landing's or soldier's point, the operative's or a VIP's point that had
        floor under it before the edit and has none now (the map's saved floor tiles that stay, and the floor the
        project's flat copies give), or that a copy of the project stands on; a warning (mission-capture) for a capture
        volume with none of its floor tiles left; a note (mission-spawns) for the drop-in points and pods that lose
        their floor; on a cleared map, a note (mission-cleared) that the stream's objects stand where the original map
        had them. Warnings only: the Build goes on. Each names its mission (mission, missionIndex) and the object's
        stream and actor, for the build window's list by mission."""
        grid = self.c.scene.get('tileGrid') or {}
        origin = grid.get('origin')
        kept = self.kept_streams()
        if not origin or not kept:
            return
        size = grid.get('size') or [TILE, TILE, STOREY]
        exported = (self.c.scene.get('tactical') or {}).get('floorTiles') or []
        before = {tuple(f['tile']) for f in exported}
        known = {tuple(f['tile']): f['location'][2] for f in exported if f.get('location')}
        heights = {}
        added, _ = self.c.floor_edits.added_floors(heights)
        kept_floor = self.c.floor_edits.floor_now()
        now = kept_floor | set(added)
        for t in kept_floor:
            # A fresh strip of starter ground lies on the bottom of the grid.
            z = known.get(t) if t in before else origin[2]
            if z is not None:
                heights[t] = max(heights.get(t, z), z)
        corner = tile_corner(grid)      # an object's tile as the game counts it
        tile = lambda p, dz=0: (int(math.floor((p[0] - corner[0]) / size[0])), int(math.floor((p[1] - corner[1]) / size[1])),  # noqa: E731
                                int(math.floor((p[2] - corner[2]) / size[2])) + dz)
        under = lambda p, floors: tile(p) in floors or tile(p, -1) in floors  # noqa: E731
        solid = self.point_blockers()
        seen = set()
        g = self.grid_box()
        for label, index, name, objects in kept:
            where = dict(mission=label, missionIndex=index) if isinstance(index, int) else dict(mission=label, missionKind=index)
            donor = not isinstance(index, int) and index not in council_pairs.KINDS
            unmoved = [o for o in objects if self.c.moved_object(name, o)[1] is None]
            if self.pieces_cleared and unmoved and not donor:
                self.c.note('mission-cleared', '%s: %s of %s stand where the original map had them, on a cleared map: '
                          'place them, or drop the mission' % (label, '%d objects' % len(unmoved) if len(unmoved) != len(objects)
                                                              else 'the %d objects' % len(objects), name), stream=name, **where)
            lost, strays = [], []
            for o in objects:
                p, offset = self.c.moved_object(name, o)
                key = (index, name, o.get('actor'))
                if key in seen:
                    continue
                seen.add(key)
                short = str(o.get('actor') or '').rsplit('.', 1)[-1]
                what = missions.object_words(o)
                if (name, short) in self.c.stream_edits.zone_moved and o.get('group') != 'evac':
                    continue        # (a level's landing a zone moves: the zone checks say what stands on it)
                if o.get('actorClass') == 'XComCapturePointVolume' and o.get('box'):
                    # its box as the project leaves it: moved with its group, or sized (the EXALT missions plan, Part C)
                    b = self.c.stream_edits.moved_box(name, o)
                    sized = any(m.get('box') for m in self.c.stream_moves.get(name) or [] if m['actor'] == short)
                    if donor and offset is None and not sized:
                        continue        # (a donor's hold area where the donor's map has it: its actor is warned of)
                    # Match stream_records.holdTiles. A legacy row without its exact height could be
                    # anywhere in its level, so warn only if the whole level misses the volume.
                    def inside(t, tops):
                        x, y = (origin[k] + (t[k] + 0.5) * size[k] for k in (0, 1))
                        z = tops.get(t)
                        low, high = b['min'][2] - PAWN_HEIGHT, b['max'][2]
                        if z is None:
                            z = origin[2] + t[2] * size[2]
                            low -= size[2]
                        return (b['min'][0] - PAWN_RADIUS <= x <= b['max'][0] + PAWN_RADIUS
                                and b['min'][1] - PAWN_RADIUS <= y <= b['max'][1] + PAWN_RADIUS
                                and low < z < high)
                    had = [t for t in before if inside(t, known)] if offset is None and not sized else [None]
                    if had and not any(inside(t, heights) for t in now):
                        # (EXALT takes a hold area by standing in it with no XCOM there; the squad blocks it so:
                        # F-334, seen in EXP-55)
                        self.c.warn('mission-capture', ("%s: %s (%s) has none of its %d floor tiles left: no unit can "
                                                        "stand in it, so EXALT can't take it and the squad can't block it"
                                                        % (label, what, short, len(had))) if had != [None] else
                                    ("%s: %s (%s) takes in no floor tile: no unit can stand in it, so EXALT can't take it "
                                     "and the squad can't block it" % (label, what, short)),
                                    stream=name, actor=o.get('actor'), **where)
                    # the actor it captures, across its box: the game captures by who stands in the volume, and the
                    # objective's marker and the hack stand at the actor (mission-capture-outside). Its place is a corner
                    # of its mesh, a few units off it (the encoder's 6, the transmitter's 2): the editor keeps the mesh in
                    # the box, so its place may stand that far out (CAPTURE_SLACK, 8 December 2026)
                    target = next((x for x in objects if x.get('group') == o.get('group') and x.get('role') == 'captured'), None)
                    if target is not None:
                        at, s = self.c.moved_object(name, target)[0], CAPTURE_SLACK
                        if not (b['min'][0] - s <= at[0] <= b['max'][0] + s and b['min'][1] - s <= at[1] <= b['max'][1] + s):
                            self.c.warn('mission-capture-outside', '%s: %s (%s) stands outside its hold area\'s box: the '
                                        'area is held by standing in its box, away from what the objective marks' % (
                                            label, missions.object_words(target), str(target.get('actor') or '').rsplit('.', 1)[-1]),
                                        stream=name, actor=o.get('actor'), **where)
                    continue
                kind = o.get('kind')
                if kind not in self.MISSION_REACHED and kind not in self.MISSION_SPAWNS:
                    continue
                if o.get('role') in ('effect', 'rebuild', 'visible', 'waypoint', 'volume', 'point'):
                    continue
                if donor and offset is None:
                    # an added kind's object stands where its own map has it until placed, checked on this map as it
                    # is: the bomb's is its fallback place (Long War plays it there when it finds no place of its
                    # own); an EXALT kind's is placed or the Build refuses, or goes out of its copy (exalt_needs), but
                    # its pods, which are counted
                    if index in ('CaptureAndHold', 'CovertOpsExtraction') and kind != 'pod':
                        continue
                    out_grid = g is not None and not (g[0] <= p[0] <= g[3] and g[1] <= p[1] <= g[4])
                    inside = next((c for c in solid if self.stands_in(c, p)), None)
                    why = ('off the map\'s grid' if out_grid else 'over no floor' if not under(p, now)
                           else 'inside %s' % inside['label'].split(':', 1)[-1] if inside else None)
                    if kind in self.MISSION_SPAWNS:
                        if why:
                            strays.append(o)
                    elif why and kind in self.DONOR_PLACED:
                        self.c.warn('mission-donor-place', '%s: %s (%s) still stands where %s has it, which here is %s: %s' % (
                            label, what, short, name, why, 'Long War plays it there when it finds no place of its own; '
                            'place it on the map' if kind in ('bomb', 'powerNode') else 'the mission plays it there; '
                            'place it on the map'), stream=name, actor=o.get('actor'), **where)
                    continue
                # (moved, it needs floor where it stands now, whatever the map had there)
                bare = (under(p, before) or offset is not None) and not under(p, now)
                on = next((c for c in solid if self.stands_in(c, p)), None)
                if kind in self.MISSION_SPAWNS:
                    if bare or on: lost.append(o)
                    continue
                if bare:
                    self.c.warn('mission-object', '%s: %s (%s) has no floor under it now: %s' % (
                        label, what, short, missions.object_risk(o)), stream=name, actor=o.get('actor'), **where)
                if on:
                    self.c.warn('mission-object', '%s: %s (%s) is inside %s now: %s' % (
                        label, what, short, on['label'].split(':', 1)[-1], missions.object_risk(o)),
                        stream=name, actor=o.get('actor'), **where)
            if strays:
                self.c.note('mission-donor-points', '%s: %d of %s\'s pods still stand where its map has them, off the grid, '
                            'over no floor or inside a piece: Long War places its pods itself; plain Enemy Within plays '
                            'them there' % (label, len(strays), name), stream=name, points=len(strays), **where)
            if lost:
                count = {}
                for o in lost: count[o['kind']] = count.get(o['kind'], 0) + 1
                words = ', '.join('%d %s' % (n, missions.object_words(dict(kind=k), plural=n != 1)) for k, n in sorted(count.items()))
                self.c.note('mission-spawns', '%s: %s of %s stand over no floor or inside a piece now (Long War places '
                          'most drop-ins and pods itself; plain Enemy Within uses them where they stand)'
                          % (label, words, name), stream=name, **where)

    def point_blockers(self):
        """Project pieces that could obstruct a mission, pod, Meld or soldier point.

        Models and shells can explicitly have no collision. Ordinary map props can still
        occupy tiles through their walking flags (F-270). Preserve unknown legacy estimates.
        """
        result = []
        for c in self.c.copies:
            b = c.get('box')
            if not b or c.get('actorClass') == 'XComLadder' or b[5] - b[4] <= FLOOR_THICK:
                continue
            if (c.get('generated') or {}).get('kind') in ('model', 'shell') and c.get('collidesAfter') is False:
                continue
            result.append(c)
        return result

    def stands_in(self, c, p):
        """Whether the place `p` (a pod's, a Meld point's, a mission object's) counts as inside the copy `c`: in its
        box, a storey over the place and 24 under it. A piece of the map that the project moved or sized takes a place
        only when the place was not in its box where the map has the piece: the map plays the place there, so the box
        is wider than the piece (a ship's earth collar is a ring whose box holds the whole ship), and an unmoved piece
        of the map is never asked."""
        held = lambda b: b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] and b[4] < p[2] + STOREY and b[5] > p[2] - 24  # noqa: E731
        was = self.c.moved_from.get(c.get('label'))
        return held(c['box']) and not (was is not None and held(was))

    def projected_spawns(self):
        """The base map's spawn points as the variant will have them (export 33: scene.json's `spawns`): [(record,
        location)], a point a delete record takes out left out. Spawns plan, SP5; the base point edits (SP6, SP7) move,
        copy and delete them here."""
        gone = {e['target'] for e in self.c.entities if e['kind'] == 'delete' or (e['kind'] == 'spawn' and e['op'] == 'delete')}
        moved = {e['target']: e['location'] for e in self.c.entities if e['kind'] == 'spawn' and e['op'] == 'move'}
        valued = {e['target']: e['spawn'] for e in self.c.entities if e['kind'] == 'spawn' and e['op'] == 'values'}
        with_values = lambda r, values: dict(r, values=dict(r.get('values') or {}, **{  # noqa: E731
            k: {'value': v, 'from': 'project'} for k, v in (values or {}).items()})) if values else r
        out = [(with_values(r, valued.get(r['actor'])), moved.get(r['actor'], r['location'])) for r in self.c.scene.get('spawns') or []
               if isinstance(r, dict) and isinstance(r.get('location'), list) and r.get('actor') not in gone]
        # (a copy: its template's record under its own name, with its values; never one the map had)
        for e in self.c.entities:
            if e['kind'] == 'spawn' and e['op'] == 'add':
                t = self.c.spawn_edits.actors.get(e['template'])
                if t:
                    out.append((with_values(dict(t, actor=e['entity'], copied=True), e.get('spawn')), e['location']))
        return out

    def spawn_places(self):
        """The base map's pods and Meld points against the edit (spawns plan, SP5): a pod or Meld point's place is usable
        when it is in the grid, over floor (the map's that stays, or the project's own) and in no solid piece of the
        project. Warnings: spawn-pod-places when fewer pod places are usable than the map had (plain Enemy Within, and
        the missions Long War's pod mutator leaves alone, put a pod at each: fewer places than pods can lose one);
        spawn-meld-group when a Meld spawn group loses every usable hard point, or every point, it had. A note,
        spawn-outside, counts the points a resized grid leaves outside. Each names the variant's mission (its one, or
        every one) and the first point it is about, for the build window's "show"."""
        grid = self.c.scene.get('tileGrid') or {}
        records = self.projected_spawns()
        if not grid.get('origin') or not grid.get('dimensions') or not records:
            return
        size = grid.get('size') or [TILE, TILE, STOREY]
        corner = tile_corner(grid)
        tile = lambda p, dz=0: (int(math.floor((p[0] - corner[0]) / size[0])), int(math.floor((p[1] - corner[1]) / size[1])),  # noqa: E731
                                int(math.floor((p[2] - corner[2]) / size[2])) + dz)
        before = {tuple(f['tile']) for f in ((self.c.scene.get('tactical') or {}).get('floorTiles') or [])}
        added, _ = self.c.floor_edits.added_floors()
        now = self.c.floor_edits.floor_now() | set(added)
        o, dims = grid['origin'], grid['dimensions']
        box_before = [o[0], o[1], o[0] + dims[0] * size[0], o[1] + dims[1] * size[1]]
        g = self.grid_box()
        box_now = [g[0], g[1], g[3], g[4]]
        solid = self.point_blockers()
        inside_box = lambda p, b: b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]  # noqa: E731
        in_piece = lambda p: any(self.stands_in(c, p) for c in solid)  # noqa: E731
        under = lambda p, floors: tile(p) in floors or tile(p, -1) in floors  # noqa: E731
        was = lambda r: not r.get('copied') and inside_box(r['location'], box_before) and under(r['location'], before)  # noqa: E731
        usable = lambda p: inside_box(p, box_now) and under(p, now) and not in_piece(p)  # noqa: E731
        labels = [m.get('label') or 'mission %d' % (i + 1) for i, m in self.kept_missions()]
        labels += ['%s (added)' % missions.label(k) for k in sorted(self.c.added_kinds())]
        where = dict(mission=labels[0] if len(labels) == 1 else 'Every mission of the variant')
        name = lambda r: str(r.get('actor') or '').rsplit('.', 1)[-1]  # noqa: E731

        pods = [(r, p) for r, p in records if r.get('kind') == 'pod']
        had = [r for r, _ in pods if was(r)]
        has = [r for r, p in pods if usable(p)]
        if len(has) < len(had):
            lost = next((r for r, p in pods if was(r) and not usable(p)), None) or had[0]
            self.c.warn('spawn-pod-places', '%s: %d of the map\'s pod places are usable now, where %d were (in the grid, over '
                      'floor, clear of solid pieces), %s among those lost: plain Enemy Within, and the missions Long '
                      'War\'s pod mutator leaves alone, put a pod at each place, and with fewer places than pods it can '
                      'lose one' % (where['mission'], len(has), len(had), name(lost)), actor=lost.get('actor'),
                      before=len(had), now=len(has), **where)

        groups = {}
        for r, p in records:
            if r.get('kind') == 'meld':
                group = ((r.get('values') or {}).get('spawnGroup') or {}).get('value', 0)
                groups.setdefault(group if isinstance(group, int) else 0, []).append((r, p))
        for group, points in sorted(groups.items()):
            hard = lambda r: str(((r.get('values') or {}).get('difficulty') or {}).get('value', '')).endswith('Hard')  # noqa: E731
            had_any = [r for r, _ in points if was(r)]
            has_any = [r for r, p in points if usable(p)]
            had_hard = [r for r in had_any if hard(r)]
            has_hard = [r for r in has_any if hard(r)]
            if had_any and not has_any:
                self.c.warn('spawn-meld-group', '%s: Meld spawn group %d has none of its %d usable points left (in the grid, '
                          'over floor, clear of solid pieces): when the mission picks this group it places no '
                          'canister' % (where['mission'], group, len(had_any)), actor=had_any[0].get('actor'),
                          group=group, **where)
            elif had_hard and not has_hard:
                self.c.warn('spawn-meld-group', '%s: Meld spawn group %d has none of its %d usable hard points left (in the '
                          'grid, over floor, clear of solid pieces): the mission places a hard canister of the group '
                          'first, and without one it places fewer' % (where['mission'], group, len(had_hard)),
                          actor=had_hard[0].get('actor'), group=group, **where)

        if self.stage_grid:
            out = [r for r, p in records if r.get('kind') in ('pod', 'meld') and not r.get('copied') and inside_box(r['location'], box_before)
                   and not inside_box(p, box_now)]
            if out:
                count = {}
                for r in out: count[r['kind']] = count.get(r['kind'], 0) + 1
                words = ' and '.join('%d %s' % (n, ('pod' if k == 'pod' else 'Meld point') + ('s' if n != 1 else ''))
                                     for k, n in sorted(count.items(), key=lambda kv: kv[0] != 'pod'))
                self.c.note('spawn-outside', '%s of the map stand outside the grid as the project sizes it, %s among them'
                          % (words, name(out[0])), actor=out[0].get('actor'), count=len(out), **where)

    # the map's own pieces a soldier point can stand on: those the game counts for walking (piece_flags' roles), of the
    # map's own levels (not a mission's stream), drawn, standing on the ground: a piece whose box starts more than a
    # quarter storey under the point's ground is the ground (a terrain mesh's box reaches far under it and over its
    # hollows), which the floor check reads by its tiles
    BLOCKING_WALKING = ('on', 'partial')
    BLOCKING_SUNK = STOREY / 4

    def map_blockers(self):
        """The map's own pieces the project leaves standing where a soldier point may fall (KB-53, F-291): [(world box
        [x0, x1, y0, y1, z0, z1], its short name, whether it is the map's)], a box for each component with a mesh, of the
        pieces the game counts for walking (their piece flags, a stationary flags edit of the project's taken as it
        leaves them), not hidden, not the landing's own, and not deleted or moved by the project (a moved one is a copy,
        checked as copies are; a cleared map's pieces go by their delete records). Worked out once."""
        if self._map_blockers is not None:
            return self._map_blockers
        # (a landing's own pieces, its frame and grounded Skyranger, go with their zone)
        gone = {e['target'] for e in self.c.entities if e['kind'] in ('delete', 'move')}
        walking = {e['target']: (e.get('after') or {}).get('walking') for e in self.c.entities if e['kind'] == 'flags'}
        out = []
        for o in self.c.scene.get('objects') or []:
            actor = o.get('actor')
            if (actor in gone or o.get('layer') == 'stream' or o.get('hidden') or o.get('mesh') not in self.c.meshes
                    or o.get('location') is None or o.get('rotation') is None or landing_archetype(str(o.get('archetype') or ''))):
                continue
            role = walking.get(actor) or ((o.get('pieceFlags') or {}).get('roles') or {}).get('walking')
            if role not in self.BLOCKING_WALKING:
                continue
            out.append(([float(v) for v in world_box(o, self.c.meshes, o['location'], o['rotation'])],
                        str(actor).rsplit('.', 1)[-1], True))
        self._map_blockers = out
        return out

    def check_zones(self, zones, own=False, labels=None):
        """Warnings for zones' places: outside the grid, over no floor, a piece on a soldier point (the project's copies
        and the map's own pieces it leaves standing: map_blockers), and a grid too small for LWR's pods (stage-small,
        F-90). `labels`: each zone's words, for zones that stand for a mission level's landing (their landings have
        frames: their soldiers stand where the zone lays them)."""
        g = self.grid_box()
        if g is None:
            return
        grid = self.c.scene['tileGrid']
        # a soldier's spot's tile as the game counts it (tile_corner)
        corner, size = tile_corner(grid), grid.get('size') or [TILE, TILE, STOREY]
        label = (lambda k: "the map's landing %d" % (k + 1)) if own else (lambda k: 'landing zone %d' % (k + 1))
        if labels:
            label = lambda k: labels[k]  # noqa: E731
        floors = self.c.floor_edits.floor_now()
        added, _ = self.c.floor_edits.added_floors()
        scenery = self.c.floor_edits.scenery_floor()
        # each zone's own landing, where it is one (a landing with no frame keeps its own points until its zone moves)
        found = self.own_landings_found or []
        mine = {} if labels else {k: found[k] for k in range(min(len(zones), len(found)))} if own else \
            {k: found[j] for j, k in enumerate(spawns.own_slots(zones, len(found)))}
        far = []
        blockers = [(c['box'], c['label'].split(':', 1)[-1], False) for c in self.point_blockers()] + self.map_blockers()
        for k, z in enumerate(zones):
            at = spawns.place(z)
            points = [p for p, _ in spawns.soldier_spots(z, mine.get(k))]
            ground = spawns.ground(z)
            # (a ground up to a unit under the grid's bottom is in it, as below: a map's grid can start a hair over
            # the height its own landing stands at)
            if any(not (g[0] <= p[0] <= g[3] and g[1] <= p[1] <= g[4] and g[2] - 1 <= p[2] <= g[5]) for p in points + [at['frame'][0]]):
                self.c.warn('landing-outside', '%s is outside the tile grid: its soldiers would stand where there are no '
                          'tiles' % label(k), zone=z['id'])
                continue
            if self.stage_grid and self.c.doc.get('blankBase'):
                box = spawns.evac_box(z)
                if any(box[i] < g[i] - 1 or box[i + 3] > g[i + 3] + 1 for i in range(3)):
                    self.c.warn('landing-outside', '%s has part of its evacuation area outside the grid. Move the '
                                'landing or enlarge the grid.' % label(k), zone=z['id'])
            bare, blocked = [], []
            for n, p in enumerate(points):
                # (its ground's level: a ground up to a unit under a level's start is in it, as the maps' floors are
                # a unit over the game's corner; 2 over the level volume's, as before)
                tile = (int(math.floor((p[0] - corner[0]) / size[0])), int(math.floor((p[1] - corner[1]) / size[1])),
                        int(math.floor((ground + 1.0 - corner[2]) / size[2])))
                if (tile not in floors and tile not in added
                        and not any(b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] and abs(b[5] - ground) <= 20.0
                                    for b in scenery)):
                    bare.append(n + 1)
                # what stands on the point: the project's copies, then the map's own pieces it leaves (KB-53, F-291)
                for b, who, own_piece in blockers:
                    if b[5] - b[4] <= FLOOR_THICK or own_piece and b[4] < ground - self.BLOCKING_SUNK:
                        continue
                    if b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] and b[4] < ground + HEADROOM and b[5] > ground + 8:
                        blocked.append((n + 1, who))
                        break
            if bare:
                self.c.warn('landing-floor', '%s: soldier point%s %s %s over no floor of the map or the project: lay floor '
                          'there, or the squad lands on nothing (F-46)'
                          % (label(k), '' if len(bare) == 1 else 's', numbers(bare), 'is' if len(bare) == 1 else 'are'),
                          zone=z['id'], points=bare)
            if blocked:
                who = sorted({b for _, b in blocked})
                # (the game puts the soldier on top of a piece it can stand on, a car's roof; else it leaves them in
                # the air where the landing intro set them down, at the intro's Skyranger: F-352)
                zone_name = label(k)
                self.c.warn('landing-blocked', '%s has an obstruction. %s block%s soldier point%s %s. '
                          'Move the piece or the landing so soldiers do not start on top of a piece or in midair.'
                          % (zone_name[:1].upper() + zone_name[1:], ', '.join(who),
                             's' if len(who) == 1 else '', '' if len(blocked) == 1 else 's',
                             numbers([n for n, _ in blocked])), zone=z['id'])
            # LWR's pod mutator keeps only map sections at least POD_DISTANCE tiles from the squad's middle (F-90)
            mx, my = sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)
            reach = max(math.hypot(x - mx, y - my) for x in (g[0], g[3]) for y in (g[1], g[4]))
            if reach < POD_DISTANCE * size[0]:
                far.append(k)
        if far and (self.pieces_cleared or self.stage_grid):
            self.c.warn('stage-small', 'no part of the grid is %d tiles from %s: LWR places no pods or Meld there for a '
                      'squad landing at %s (F-90)' % (POD_DISTANCE, ', '.join(label(k) for k in far),
                                                      'it' if len(far) == 1 else 'them'), zones=[zones[k]['id'] for k in far])
