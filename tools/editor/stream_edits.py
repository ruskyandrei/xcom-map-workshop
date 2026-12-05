"""A mission level's objects sized, given values, deleted and added in a project (the EXALT missions plan,
private/plans/todo/exalt-missions-plan.md, Parts C and F), for the compiler.

The compiler's stream_override reads a mission object's move (mission types plan, Part E) and hands this family what
is new beside it:
- a volume's `box` ([x0, y0, z0, x1, y1, z1]): a hold area's capture volume or a trigger volume stretched over it in
  the variant's copy of the level (box_of; the move's `box`, tools/bake/stream_copy.py), as a no-spawn volume is; a
  trigger volume of the evac follows the landing (plan B1) and is not sized by hand;
- `values`: a hold area's turns to capture (1 to 9) and its place in the order (0 first, 1 second), and a covert
  extraction array's number (`array`: its events then Array<N>Hacked and Array<N>Proximity, so it calls set
  SpawnArray<N>Reinforcements) (values_of): the spec's `streamValues`;
- an array deleted: counted against what the kind needs (arrays_check); an array far from where its reinforcements
  arrive noted (array_reach, D-3);
- an array added (stream_add: an added record of kind `radar` copying one of the level's arrays): the spec's
  `streamAdds`, cloned in the level's copy with its components.

And, from the compiler's landing zones (Part B), a mission level's landing:
- a zone with `mission: <level>` stands for that level's own landing (export 54's streams[<level>].landings): it moves
  the landing's actors in the level's copy as stream moves (mission_zones, spawns.landing_move: the moves the Build
  makes of a map's own landing), checked as any zone is;
- the evac group (export 54: the marker, its points, its emitter and the level's trigger volumes) follows the landing
  the mission uses by the same rigid move (evac_follow): the level's own landing where it brings one, else the map's
  landing that the first zone marked Plain EW holds;
- a warning (landing-exalt, the plan's G9) where a data recovery or covert extraction lands where no zone says, and
  the spec's levelLandings, which the Build's fast-rope intro copy follows (a level's landing is flown to by
  CIN_FastropeIntros, F-328).

And for an added data recovery or covert extraction (Part E, donors): the donor level's rebuild volumes out of its copy,
the map's own landings tagged `deleteme` (the spec's `retag`) so that the donor's landing plays, and warnings while
the donor's landing has no zone or a kept EXALT mission would lose its landing.

A StreamEdits works for one Compiler: it reads the export and the document from it, and says what it finds through its
error, warn and note, so the report is the compiler's. What it shares with the compiler (ACTOR_NAME, finite, short) it
takes from compiler_tables, so it never imports the compiler.
"""
import re

# (compiler_tables puts tools/viewer on the path, for missions and spawns)
from compiler_tables import finite, short
import missions
import spawns

# the volumes a box sizes, and what each is in words
BOX_CLASSES = {'XComCapturePointVolume': 'a hold area', 'TriggerVolume': 'a trigger volume'}
TURNS_RANGE = (1, 9)        # a hold area's turns to capture the editor offers (2 by the class, 2 or 3 in the game's levels)
SEQUENCES = (0, 1)          # the two hold areas' order: the script names two (plan, section 12: a third is left out)
ARRAY_SET = re.compile(r'^SpawnArray(\d+)Reinforcements$')
# arrays a kind needs to play: a covert extraction switches some on as objectives at random and needs at least two
# (plan 3.3; the reads' A-R3 sets it); a data recovery switches all on, as jammers, and needs none
ARRAYS_NEEDED = {'CovertOpsExtraction': 2}
# D-3, D5: an array this many tiles across the floor from every point its reinforcements arrive at is noted (the game's
# own 40 stand within 21.18: F-329)
ARRAY_REACH = 22
TILE_ACROSS = 96.0
ARRAY_EVENT = re.compile(r'^Array(\d+)Hacked$')
# the two EXALT kinds, on which Long War's landing mutator stands aside (A-R7): the squad lands at a landing of the
# game's own pick, and leaves from the evac by it
EXALT_KINDS = ('CaptureAndHold', 'CovertOpsExtraction')
PL = 'TheWorld.PersistentLevel.'
# an added kind's landing this far (units, across) from the map's own landing 1 lands away from where the intro flies
INTRO_APART = 8 * 96.0


def array_sets(info):
    """The array numbers a level's wave sets answer (export 54's waveSets: SpawnArray<N>Reinforcements), sorted."""
    out = set()
    for s in (info or {}).get('waveSets') or []:
        m = ARRAY_SET.match(str(s.get('event') or ''))
        if m:
            out.add(int(m.group(1)))
    return sorted(out)


class StreamEdits:
    def __init__(self, compiler):
        self.c = compiler
        # {stream: {actor: {game value: value}}}: the spec's streamValues
        self.values = {}
        # {stream: [{name, source, location, rotation, values}]}: the spec's streamAdds
        self.adds = {}
        # {stream: [added array record]}, for the checks and the report
        self.added = {}
        # {level: dict(zone (its id), frame (landing_move's) or None)}: the mission levels whose own landing a zone
        # stands for (mission_zones)
        self.levels = {}
        # {(level, actor)}: the actors a zone or the evac's following moves, which the mission checks leave to the
        # zone checks
        self.zone_moved = set()
        # the map's actors tagged `deleteme` for an added EXALT kind's level to remove (donors): the spec's retag
        self.retag = []

    # ------------------------------------------------------------ an override's parts
    def box_of(self, rec, found, stream, name, where):
        """A volume's box from the override (BOX_CLASSES), checked: [x0, y0, z0, x1, y1, z1] as floats, or None with
        an error (False: the record is left out)."""
        box = rec.get('box')
        cls = found.get('actorClass')
        if cls not in BOX_CLASSES:
            self.c.error('malformed', '%s is %s, which has no box to size' % (name, missions.object_words(found)), stream=stream,
                         **where)
            return False
        if found.get('group') == 'evac':
            self.c.error('stream-evac', '%s is a trigger volume of the evac, which follows the landing the mission uses: '
                         'it is not sized by hand' % name, stream=stream, **where)
            return False
        if not (isinstance(box, list) and len(box) == 6 and finite(box, 6)):
            self.c.error('malformed', '%s: a box is six numbers [x0, y0, z0, x1, y1, z1]' % name, stream=stream, **where)
            return False
        box = [float(v) for v in box]
        if not (box[3] - box[0] >= 1 and box[4] - box[1] >= 1 and box[5] - box[2] >= 1):
            self.c.error('malformed', '%s: its box is empty or turned inside out (%s)' % (name, box), stream=stream, **where)
            return False
        return box

    def values_of(self, rec, found, stream, info, name, where):
        """An override's values, checked: {game value: value} for the Build (stream_copy.STREAM_VALUES), or False with
        an error. A hold area: turnsToCapture (TURNS_RANGE), sequence (SEQUENCES; written, with a warning where it
        changes the map's order: mission-hold-order); a covert extraction's array: array (a number its level's wave
        sets answer: array_sets)."""
        values = rec.get('values')
        cls = found.get('actorClass')
        if not isinstance(values, dict) or not values:
            self.c.error('malformed', '%s: values are {name: value}' % name, stream=stream, **where)
            return False
        out = {}
        if cls == 'XComCapturePointVolume':
            for key in sorted(values):
                v = values[key]
                if key == 'turnsToCapture' and isinstance(v, int) and not isinstance(v, bool) and TURNS_RANGE[0] <= v <= TURNS_RANGE[1]:
                    out['turnsToCapture'] = v
                elif key == 'sequence' and v in SEQUENCES and not isinstance(v, bool):
                    out['sequence'] = v
                else:
                    self.c.error('malformed', '%s: a hold area takes turnsToCapture (%d to %d) and sequence (0 first, 1 '
                                 'second), not %s=%r' % (name, TURNS_RANGE[0], TURNS_RANGE[1], key, v), stream=stream, **where)
                    return False
            own = ((found.get('values') or {}).get('sequence') or {}).get('value')
            if 'sequence' in out and out['sequence'] != own:
                # (the page no longer sets it: the level's script ties its events to each area, not to the order, so the
                # area opened first fires the second's when EXALT takes it: F-339, EXP-125)
                self.c.warn('mission-hold-order', "%s is set to open %s: the mission's script ties its events to each hold "
                            "area, not to the order, so when EXALT takes the area opened first the mission counts it as the "
                            "second and is lost. Put it back with As the map has it, and move the hold areas instead"
                            % (name, 'first' if out['sequence'] == 0 else 'second'), stream=stream, **where)
            return out
        if cls == 'XComRadarArrayActor':
            numbers = array_sets(info)
            v = values.get('array')
            if set(values) != {'array'} or not numbers or not isinstance(v, int) or isinstance(v, bool) or v not in numbers:
                self.c.error('malformed', '%s: an array takes `array`, the number of a reinforcement set of its level (%s), '
                             'not %s' % (name, ', '.join(map(str, numbers)) or 'this level has none: only a covert '
                                         'extraction\'s arrays call reinforcements', values), stream=stream, **where)
                return False
            return dict(hackedEvent='Array%dHacked' % v, nearbyEvent='Array%dProximity' % v)
        self.c.error('malformed', '%s is %s, which has no values a project sets' % (name, missions.object_words(found)),
                     stream=stream, **where)
        return False

    def keep_values(self, stream, name, values):
        self.values.setdefault(stream, {}).setdefault(name, {}).update(values)

    # ------------------------------------------------------------ an array added
    def stream_add(self, rec, where):
        """An added array (`kind: radar`, `from` one of a mission level's arrays: {package, level: "stream", actor}),
        cloned in the variant's copy of that level with its components, at its place (whole tiles: a mission's object),
        with its own number (`values.array`) or its template's."""
        out = rec['actor']
        name = short(out)
        for f in sorted(set(rec) - {'id', 'actor', 'kind', 'from', 'location', 'rotation', 'values'}):
            self.c.note('unknown-field', 'field %r is not part of an added array and is ignored' % f, **where)
        src = rec.get('from')
        if not (isinstance(src, dict) and src.get('level') == 'stream' and isinstance(src.get('package'), str)):
            self.c.error('malformed', '%s is an added array, so it copies one of a mission level\'s arrays: {package, '
                         'level: "stream", actor}' % name, **where)
            return
        stream = src['package']
        info, donor = self.c.stream_info(stream)
        if donor is not None and donor not in self.c.added_kinds():
            self.c.error('stream-donor', '%s copies an array of %s, the level an added %s takes its objects from: only a '
                         'project that adds that mission adds to it' % (name, stream, missions.label(donor).lower()), **where)
            return
        found = next((o for o in (info or {}).get('missionObjects') or [] if o.get('actor') == src.get('actor')), None) \
            if isinstance(info, dict) and info.get('kind') == 'mission' else None
        if found is None or found.get('kind') != 'radar':
            self.c.error('stream-actor', '%s copies %s, which is no array of %s in the export' % (
                name, short(str(src.get('actor'))), stream), stream=stream, **where)
            return
        if not isinstance(rec.get('id'), str) or not rec['id']:
            self.c.error('malformed', '%s has no id' % name, **where)
            return
        location, rotation = rec.get('location'), rec.get('rotation')
        if not (finite(location, 3) and isinstance(rotation, list) and len(rotation) == 3
                and all(isinstance(v, int) and not isinstance(v, bool) for v in rotation)):
            self.c.error('malformed', 'an added array needs a location of three numbers and a rotation of three whole '
                         'numbers', stream=stream, **where)
            return
        values = {}
        if 'values' in rec:
            values = self.values_of(rec, found, stream, info, name, where)
            if values is False:
                return
        add = dict(name=name, source=short(found['actor']), location=[float(v) for v in location],
                   rotation=[int(v) for v in rotation], **({'values': values} if values else {}))
        self.adds.setdefault(stream, []).append(add)
        self.added.setdefault(stream, []).append(dict(add, id=rec['id'], actor=out, template=found))
        self.c.entities.append(dict(kind='add', entity=out, id=rec['id'], op='stream', stream=stream,
                                    template=found['actor'], location=add['location'], rotation=add['rotation']))

    # ------------------------------------------------------------ checks
    def arrays_check(self):
        """A warning (mission-arrays) for a mission level of a kind that needs arrays (ARRAYS_NEEDED) left with fewer
        than it needs after the project's deletes and adds."""
        kinds = {}
        found = [m for m in self.c.scene.get('missions') or [] if isinstance(m, dict)]
        for label, index, name, _ in self.c.mission_edits.kept_streams():
            # (index: a kept record's place in the export's missions, or an added kind)
            kind = index if isinstance(index, str) else (
                found[index].get('kind') or found[index].get('type') if 0 <= index < len(found) else None)
            if kind in ARRAYS_NEEDED:
                kinds.setdefault(name, (kind, label))
        for stream, (kind, label) in sorted(kinds.items()):
            info = self.c.stream_info(stream)[0] or {}
            arrays = [o for o in info.get('missionObjects') or [] if o.get('kind') == 'radar']
            gone = self.c.stream_hides.get(stream) or set()
            left = sum(1 for o in arrays if short(o['actor']) not in gone) + len(self.adds.get(stream) or [])
            if left < ARRAYS_NEEDED[kind]:
                self.c.warn('mission-arrays', '%s: %d radar array%s left in %s, and the mission needs %d: it switches some '
                            'on as its objectives' % (label, left, '' if left == 1 else 's', stream, ARRAYS_NEEDED[kind]),
                            stream=stream, arrays=left)
            self.array_reach(stream, label, info, arrays, gone)

    def array_reach(self, stream, label, info, arrays, gone):
        """D-3: a note (mission-array-far) for each array of a covert extraction's level, as the project leaves it (moved,
        renumbered, added), more than ARRAY_REACH tiles across the floor from every point of its reinforcement set
        (SpawnArray<N>Reinforcements, the points as moved): the reinforcements arrive far from the array they answer."""
        objects = {short(o['actor']): o for o in info.get('missionObjects') or []}
        sets = {}
        for s in info.get('waveSets') or []:
            m = ARRAY_SET.match(str(s.get('event') or ''))
            if m:
                sets.setdefault(int(m.group(1)), set()).update(
                    short(p) for w in s.get('waves') or [] for g in w.get('groups') or [] for p in g.get('points') or [])
        rows = []
        for o in arrays:
            name = short(o['actor'])
            if name in gone:
                continue
            event = ((self.values.get(stream) or {}).get(name) or {}).get('hackedEvent')
            number = int(ARRAY_EVENT.match(event).group(1)) if event else o.get('array')
            rows.append((name, number, self.c.moved_object(stream, o)[0]))
        for add in self.adds.get(stream) or []:
            event = (add.get('values') or {}).get('hackedEvent')
            source = objects.get(add['source']) or {}
            rows.append((add['name'], int(ARRAY_EVENT.match(event).group(1)) if event else source.get('array'), add['location']))
        for name, number, at in rows:
            points = [self.c.moved_object(stream, objects[p])[0] for p in sorted(sets.get(number) or ()) if p in objects]
            if not points:
                continue
            near = min(((p[0] - at[0]) ** 2 + (p[1] - at[1]) ** 2) ** 0.5 for p in points) / TILE_ACROSS
            if near > ARRAY_REACH:
                self.c.note('mission-array-far', '%s: array %d (%s) stands %d tiles from the nearest point its '
                            'reinforcements (%s) arrive at: the game\'s own arrays stand within %d' % (
                                label, number, name, int(round(near)), missions.wave_set_words('SpawnArray%dReinforcements' % number).lower(),
                                ARRAY_REACH), stream=stream, actor=PL + name, tiles=round(near, 1))

    # ------------------------------------------------------------ a mission level's landing (Part B)
    def level_landings(self, name):
        """A mission level's own landings (export 54's streams[<level>].landings, or an added kind's donor's), or []."""
        return (self.c.stream_info(name)[0] or {}).get('landings') or []

    def mission_zones(self, zones):
        """The project's zones that stand for a mission level's own landing (`mission`), as landing_zones keeps them
        ([(k, zone)]: valid, ids unique, k its place in the list): each moves the landing of the level it names in the
        variant's copy of the level (a stream move for each of its actors: spawns.landing_move), and is checked as any
        zone is. A hand move of one of that landing's actors gives way to it (landing-mission). A zone naming a level
        the variant does not stream, or one that brings no landing, or a level an earlier zone names, is left out
        (landing-mission)."""
        streamed = {name for _, _, name, _ in self.c.mission_edits.kept_streams()}
        bottom = ((self.c.scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
        checked, labels = [], []
        for k, z in zones:
            where = dict(record='landingZones[%d]' % k)
            level = z['mission']
            landings = self.level_landings(level) if level in streamed else []
            if level in self.levels:
                self.c.leave_out('landing-mission', 'landing zone %d stands for the landing of %s, as an earlier zone does: '
                                 'it is left out' % (k + 1, level), **where)
                continue
            if not landings:
                self.c.leave_out('landing-mission', 'landing zone %d stands for the own landing of %s, %s: it is left out' % (
                    k + 1, level, 'which brings no landing of its own' if level in streamed else
                    'which the variant streams for none of its missions'), **where)
                continue
            m = spawns.landing_move(landings[0], z, bottom)
            self.levels[level] = dict(zone=z['id'], frame=m['frame'] if m else None)
            if m is None:
                if self.c.mission_edits.pieces_cleared or self.c.mission_edits.stage_grid:
                    checked.append(z)
                    labels.append("%s's landing" % level)
                continue
            objects = {short(o['actor']): o for o in (self.c.stream_info(level)[0] or {}).get('missionObjects') or []}
            names = [short(a['path']) for a in m['actors'] if a['path'].startswith(PL) and a['path'].count('.') == 2]
            self.give_way(level, names, 'its landing zone (landing zone %d) moves the landing' % (k + 1), where)
            for a in m['actors']:
                name = short(a['path'])
                if name not in names:
                    continue
                o = objects.get(name) or {}
                self.c.stream_moves.setdefault(level, []).append(dict(
                    actor=name, location=a['new'][0], rotation=[int(v) for v in a['new'][1]],
                    old=dict(location=list(a['old'][0]), rotation=list(a['old'][1])), kind=o.get('kind') or 'landing',
                    group=None, landing=z['id']))
                self.zone_moved.add((level, name))
                self.c.entities.append(dict(kind='move', target=a['path'], op='stream', stream=level, zone=z['id']))
            checked.append(z)
            labels.append("%s's landing" % level)
        if checked:
            self.c.mission_edits.check_zones(checked, labels=labels)

    def give_way(self, level, names, why, where):
        """The project's own moves of these actors of a level taken back: a zone or the evac's following moves them now
        (a note, landing-mission)."""
        mine = [m for m in self.c.stream_moves.get(level) or [] if m['actor'] in names]
        if not mine:
            return
        gone = {m['actor'] for m in mine}
        self.c.stream_moves[level] = [m for m in self.c.stream_moves[level] if m['actor'] not in gone]
        self.c.entities[:] = [e for e in self.c.entities if not (e.get('op') == 'stream' and e.get('stream') == level and
                                                                e['kind'] == 'move' and short(str(e.get('target'))) in gone)]
        self.c.note('landing-mission', '%s of %s %s moved by the project too: %s, so %s move%s with it' % (
            ', '.join(sorted(gone)), level, 'is' if len(gone) == 1 else 'are', why, 'it' if len(gone) == 1 else 'they',
            's' if len(gone) == 1 else ''), stream=level, **where)

    def landing_used(self, name):
        """The rigid move of the landing a mission level's evac stands by (landing_move's frame), or None where it does
        not move: the level's own landing where it brings one (its zone, mission_zones), else the map's landing the
        first zone that holds one holds (own_slots: the zone marked Plain EW; A-R2: no EXALT map has more than one
        landing it uses)."""
        if self.level_landings(name):
            return (self.levels.get(name) or {}).get('frame')
        me = self.c.mission_edits
        zones = me.zones
        if not zones:
            return None
        slots = spawns.own_slots(zones, me.own_count)
        found = me.own_landings_found or []
        landing = found[0].get('landing') if slots and found else None
        if not landing:
            return None
        bottom = ((self.c.scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
        m = spawns.landing_move(landing, zones[slots[0]], bottom)
        return m['frame'] if m else None

    def evac_follow(self):
        """Each kept mission level's evac group (B1) moved by the move of the landing it uses (landing_used): its
        marker, points, emitter and trigger volumes, each turned about the landing's frame as the frame turns (a trigger
        volume's brush turns with its Rotation, as the evac volume's does: F-98). A member the project deletes stays
        out; one the project moves itself gives way (landing-mission). A note (mission-evac) says it."""
        for label, index, name, objects in self.c.mission_edits.kept_streams():
            members = [o for o in objects if o.get('group') == 'evac']
            frame = self.landing_used(name) if members else None
            if frame is None:
                continue
            gone = self.c.stream_hides.get(name) or set()
            members = [o for o in members if short(o['actor']) not in gone and (name, short(o['actor'])) not in self.zone_moved]
            self.give_way(name, [short(o['actor']) for o in members], 'the evac follows the landing the mission uses',
                          dict(mission=label))
            for o in members:
                location, rotation = spawns.follow(frame, o.get('location') or [0, 0, 0], o.get('rotation') or [0, 0, 0])
                self.c.stream_moves.setdefault(name, []).append(dict(
                    actor=short(o['actor']), location=location, rotation=[int(v) for v in rotation],
                    old=dict(location=list(o.get('location') or [0, 0, 0]), rotation=list(o.get('rotation') or [0, 0, 0])),
                    kind=o.get('kind'), group='evac'))
                self.zone_moved.add((name, short(o['actor'])))
                self.c.entities.append(dict(kind='move', target=o['actor'], op='stream', stream=name, follows='landing'))
            if members:
                self.c.note('mission-evac', '%s: the evac (%d part%s of %s) follows %s to its new place' % (
                    label, len(members), '' if len(members) == 1 else 's', name,
                    "the level's own landing" if self.level_landings(name) else "the map's landing the zone marked Plain "
                    "EW holds"), stream=name, mission=label)

    def landing_check(self):
        """G9: a warning (landing-exalt) for each data recovery or covert extraction the variant keeps whose map's
        landings the project's zones leave none it can use: the level brings no landing of its own and no zone is
        marked Plain EW (Long War's landing mutator stands aside on these kinds, A-R7: they land at a landing of the
        game's own pick). A level that brings its own landing lands there whatever the map's zones do: a note
        (landing-exalt) while no zone stands for it."""
        me = self.c.mission_edits
        if me.zones is None:
            return
        found = [m for m in self.c.scene.get('missions') or [] if isinstance(m, dict)]
        seen = set()
        for label, index, name, _ in me.kept_streams():
            kind = index if isinstance(index, str) else (
                found[index].get('kind') or found[index].get('type') if 0 <= index < len(found) else None)
            if kind not in EXALT_KINDS or label in seen:
                continue
            if self.level_landings(name):
                seen.add(label)
                # (an added kind's donor landing with no zone: donors() warns, mission-donor-place)
                if name not in self.levels and isinstance(index, int):
                    self.c.note('landing-exalt', "%s: the squad lands at %s's own landing whatever the landing zones do: "
                                "move it in the Landing zones view" % (label, name), stream=name, mission=label)
                continue
            if isinstance(index, int) and any(self.level_landings(s) for s in found[index].get('streams') or []):
                continue
            seen.add(label)
            if spawns.own_slots(me.zones, me.own_count):
                continue
            self.c.warn('landing-exalt', '%s: %s' % (label, (
                'no landing zone is marked Plain EW, so the squad lands where %s has its own landing, and leaves from '
                "there: Long War's lines are not used on this mission" % self.c.map) if me.own_count else (
                "%s has no landing of its own, and Long War's lines are not used on this mission: the squad has "
                'nowhere to land' % self.c.map)), mission=label)

    # ------------------------------------------------------------ an added kind's donor that brings its landing (Part E)
    def donors(self):
        """For each added kind whose donor brings its own landing (missions.ADDED_KINDS' `landing`: the two EXALT kinds,
        D1): its level's rebuild volumes out of the variant's copy (E3: the Build seeds and rebuilds the tiles of what
        is placed, and a rebuild volume where the donor's map had it would rework the tiles under it, KB-22), but one
        the project moves; the map's own landings and their grounded Skyrangers tagged `deleteme` in the variant
        (self.retag, the spec's `retag`), which every EXALT level's script removes as it loads, so that the donor's
        landing is the one that plays (F-328: a note, mission-donor-landing); a warning (mission-donor-landing) for a
        kept EXALT mission whose level brings no landing, which would then have none; a warning (mission-donor-place)
        while no zone stands for the donor's landing."""
        kinds = sorted(k for k in self.c.added_kinds() if (missions.ADDED_KINDS.get(k) or {}).get('landing'))
        donors = self.c.scene.get('donors') or {}
        brought = []
        for kind in kinds:
            donor = donors.get(kind) or {}
            stream = donor.get('stream')
            if not stream:
                # (an export before 55 has the bomb's donor alone: nothing of the kind can be placed or checked)
                self.c.error('export-version', 'the export of %s has no %s to add (an export before 55): open the map '
                             'again, so the editor exports it anew' % (self.c.map, missions.label(kind).lower()),
                             missionKind=kind)
                continue
            label = '%s (added)' % missions.label(kind)
            moved = {m['actor'] for m in self.c.stream_moves.get(stream) or []}
            rebuild = {short(o['actor']) for o in donor.get('missionObjects') or [] if o.get('kind') == 'rebuild'} - moved
            if rebuild:
                self.c.stream_hides.setdefault(stream, set()).update(rebuild)
            if donor.get('landings'):
                brought.append((label, stream))
                if stream not in self.levels:
                    self.c.warn('mission-donor-place', "%s: the squad's landing still stands where %s has it: place it in "
                                "the Landing zones view (a zone for %s's landing)" % (label, stream, stream),
                                stream=stream, missionKind=kind)
                else:
                    self.intro_apart(label, stream, kind)
        if not brought:
            return
        me = self.c.mission_edits
        gone = me.unheld_paths()
        deleted = {e['target'] for e in self.c.entities if e['kind'] == 'delete' and e.get('op') != 'stream'}
        paths = []
        for o in me.own_landings_found or []:
            landing = o.get('landing') or {}
            for a in (landing.get('actors') or []) + ((landing.get('skyranger') or {}).get('actors') or []):
                if (a.get('tag') or '').lower() != 'deleteme' and a['path'] not in gone and a['path'] not in deleted \
                        and a['path'] not in paths:
                    paths.append(a['path'])
        self.retag = sorted(paths)
        if self.retag:
            self.c.note('mission-donor-landing', "%s: the map's own landings are tagged deleteme in the variant (%d actors), "
                        "so %s's landing is the one that plays: every EXALT level removes what is tagged so as it loads"
                        % (', '.join(l for l, _ in brought), len(self.retag), ' and '.join(s for _, s in brought)),
                        actors=len(self.retag))
        # a kept EXALT mission whose level brings no landing lands at the map's: tagged so, it would have none
        for index, mission in me.kept_missions():
            kind = mission.get('kind') or mission.get('type')
            if kind in EXALT_KINDS and not any(self.level_landings(s) for s in mission.get('streams') or []):
                self.c.warn('mission-donor-landing', "%s: its level brings no landing, and with %s added the map's own "
                            "landings are tagged for the EXALT levels to remove: this mission would have none to land at"
                            % (mission.get('label') or 'mission %d' % (index + 1), ' and '.join(l for l, _ in brought)),
                            missionIndex=index)

    def intro_apart(self, label, stream, kind):
        """A note (landing-exalt-intro) for an added kind whose landing's zone stands more than INTRO_APART from the map's
        own landing 1 as the project leaves it: the variant's records share one intro copy, whose flight for the map
        goes to that landing (intro_copy.py), so the dropship lands there and the squad starts at the donor's landing.
        The flight by the landing used is the Skyranger place plan's stage 2."""
        me = self.c.mission_edits
        found = me.own_landings_found or []
        landing = found[0].get('landing') if found else None
        level = (self.levels.get(stream) or {})
        mine = level.get('frame')
        if not landing or mine is None:
            return
        bottom = ((self.c.scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
        here = spawns.frame_of(landing, bottom)
        slots = spawns.own_slots(me.zones, me.own_count) if me.zones else []
        moved = spawns.landing_move(landing, me.zones[slots[0]], bottom) if slots else None
        flight = moved['frame']['new'][0] if moved else (here[0] if here else None)
        if flight is None:
            return
        apart = ((mine['new'][0][0] - flight[0]) ** 2 + (mine['new'][0][1] - flight[1]) ** 2) ** 0.5
        if apart > INTRO_APART:
            self.c.note('landing-exalt-intro', "%s: the intro's dropship lands at the map's own landing, %d tiles from %s's "
                        "landing where the squad starts: put that landing by the map's landing to keep the two together"
                        % (label, int(round(apart / 96.0)), stream), stream=stream, missionKind=kind, tiles=round(apart / 96.0, 1))

    def moved_box(self, stream, o):
        """A volume's box with the project's edits, {min, max}: its own box (the override's), else the export's moved by
        its move's offset; None for an object with no box."""
        m = next((x for x in self.c.stream_moves.get(stream) or [] if x['actor'] == short(str(o.get('actor')))), None)
        if m and m.get('box'):
            b = m['box']
            return dict(min=b[:3], max=b[3:])
        box = o.get('box')
        if not box:
            return None
        if not m:
            return box
        old = o.get('location') or [0, 0, 0]
        d = [m['location'][k] - old[k] for k in range(3)]
        return dict(min=[box['min'][k] + d[k] for k in range(3)], max=[box['max'][k] + d[k] for k in range(3)])

    def spec(self):
        """The spec's streamValues, streamAdds and levelLandings, where there are any. levelLandings: {level: dict(zone
        (the zone's id) or None, frame (its landing's move) or None)} for every level of a kept record that brings its own
        landing, which the Build's fast-rope intro copy follows in place of the map's landing (F-328); retag (donors)."""
        out = {}
        levels = {}
        # (a kept record's level: an added kind's donor lands on a map whose own fast-rope place, if any, is the
        # map's landing's)
        for _, index, name, _ in self.c.mission_edits.kept_streams():
            if isinstance(index, int) and self.level_landings(name) and name not in levels:
                levels[name] = dict(zone=(self.levels.get(name) or {}).get('zone'), frame=(self.levels.get(name) or {}).get('frame'))
        if levels:
            out['levelLandings'] = dict(sorted(levels.items()))
        if self.retag:
            out['retag'] = dict(tag='deleteme', actors=self.retag)
        if self.values:
            out['streamValues'] = {s: [dict(actor=a, values=dict(sorted(v.items()))) for a, v in sorted(vs.items())]
                                   for s, vs in sorted(self.values.items())}
        if self.adds:
            out['streamAdds'] = {s: sorted(v, key=lambda a: a['name']) for s, v in sorted(self.adds.items())}
        return out
