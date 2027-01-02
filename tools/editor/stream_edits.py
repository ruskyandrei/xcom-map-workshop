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
and the map's own landings tagged with tags of the editor's own (landing_tag: the spec's `retag`), which the variant's
copy of the donor level removes as it loads (the spec's `streamRemoves`, tools/bake/landing_removals.py), so that the
donor's landing plays there and the map's own in every other mission (KNOWN-BUGS.md KB-72, F-383).

And the EXALT stages plan (private/plans/todo/exalt-stages-plan.md, Part C): a reinforcement point added to one of an
EXALT level's wave sets (stream_add: an added record of kind `dropIn` copying one of the level's drop-in points, with
its `stage`), and every EXALT mission the variant keeps or adds held to the minimum it needs to play (exalt_check: the
Build refuses below it, error mission-exalt-needs). An added mission's donor parts left unplaced go out of its level's
copy (its reinforcement points and arrays), and a stage whose points the project changes gets its lists written anew
(the spec's streamWaves: stream_copy.py --waves).

A StreamEdits works for one Compiler: it reads the export and the document from it, and says what it finds through its
error, warn and note, so the report is the compiler's. What it shares with the compiler (ACTOR_NAME, finite, short) it
takes from compiler_tables, so it never imports the compiler.
"""
import re

# (compiler_tables puts tools/viewer on the path, for missions and spawns, and tools/bake, for exalt_choices)
from compiler_tables import finite, short
import exalt_choices
import missions
import spawns

# the volumes a box sizes, and what each is in words
BOX_CLASSES = {'XComCapturePointVolume': 'a hold area', 'TriggerVolume': 'a trigger volume'}
TURNS_RANGE = (1, 9)        # a hold area's turns to capture the editor offers (2 by the class, 2 or 3 in the game's levels)
SEQUENCES = (0, 1)          # the two hold areas' order: the script names two (plan, section 12: a third is left out)
ARRAY_SET = re.compile(r'^SpawnArray(\d+)Reinforcements$')
# arrays a kind needs to play: a covert extraction switches some on as objectives at random, which needs at least two,
# and Long War switches three on (plan 3.3; the reads' A-R3); one Build plays under both, so three; a data recovery
# switches all on, as jammers, and needs none. Below it the Build refuses (the EXALT stages plan, D3)
ARRAYS_NEEDED = {'CovertOpsExtraction': 3}
# what a project adds to a mission's level: an array (the EXALT missions plan, F1) or a reinforcement point of one of
# its wave sets (the EXALT stages plan, A2), each copying one of the level's own of its kind
ADD_KINDS = {'radar': 'an array', 'dropIn': 'a reinforcement point'}
# D-3, D5: an array this many tiles across the floor from every point its reinforcements arrive at is noted (the game's
# own 40 stand within 21.18: F-329)
ARRAY_REACH = 22
TILE_ACROSS = 96.0
ARRAY_EVENT = re.compile(r'^Array(\d+)Hacked$')
# the two EXALT kinds, on which Long War's landing mutator stands aside (A-R7): the squad lands at a landing of the
# game's own pick, and leaves from the evac by it
EXALT_KINDS = ('CaptureAndHold', 'CovertOpsExtraction')
PL = 'TheWorld.PersistentLevel.'
# the tags every EXALT level's script removes as it loads (F-328: "Delete fogged bodies", "Delete more fogpod crap"), and
# the tag the Build gives the map's other actors so tagged where an EXALT kind is added, so they stand as the map has
# them (its terror dressing, its fog pods): F-343
DONOR_REMOVES = ('deleteme', 'FogPod')
KEPT_TAG = 'MapWorkshopKept'
# the tags the map's own landings and their grounded Skyrangers get where an EXALT kind is added (landing_tag), which
# the added kind's level removes as it loads and no level of the game does (KB-72, F-383)
LANDING_TAG = 'MapWorkshopLanding'
# The Rescue and Extraction scripts remove "deleteme" before placing their own pods.
# These two alternate layouts give their pods other tags, including one used for loot.
# Retag just their stock spawns. The mission must never remove everything with that tag.
COUNCIL_PODS = {
    'URB_CommercialAlley_Stream': ('XComAlienPod_Terror', 'XComAlienPod_Terror'),
    'URB_StreetHurricane_Stream': ('XComAlienPod_Abduction', 'XComAlienPod_Loot'),
}
COUNCIL_POD_TAG = 'MapWorkshopCouncilPod'
# the tags the game's mission levels remove as they load (F-383's census: every EXALT level deleteme or Portent's
# covert extraction EXT_deleteme, and FogPod; GasStation's data recovery XComAlienPod_Abduction; 20 others deleteme): a
# landing the map tags with one keeps it, so the game's levels take it as they did
GAME_REMOVES = ('deleteme', 'EXT_deleteme', 'FogPod', 'XComAlienPod_Abduction')
# an added kind's landing this far (units, across) from the map's own landing 1 lands away from where the intro flies
INTRO_APART = 8 * 96.0


def landing_tag(group):
    """The tag a landing of the map's gets where an EXALT kind is added, from `group`, its soldier points' tag (None:
    they save none, and the game keys them by their class's name): the group and LANDING_TAG after it, so the game
    still keys the landings apart and in the same order as before, among themselves and beside a landing a mission
    level brings (F-96: its groups are the points' tags sorted as text; a tag's end added changes no comparison of two
    tags of which neither begins the other). Keep a GAME_REMOVES group on the parts that already
    carry it. landing_tags handles the other parts of a mixed landing separately."""
    group = str(group) if group else 'XComSpawnPoint'
    own = next((t for t in GAME_REMOVES if t.lower() == group.lower()), None)
    return own or '%s_%s' % (group, LANDING_TAG)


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
        # the map's actors tagged for an added EXALT kind's level to remove (donors), {path: tag} (landing_tag): the
        # spec's retag; the tags each such level's copy removes ({level: [tag]}: the spec's streamRemoves); and its
        # landings' actors, which the Build leaves out when it tags the map's other actors that level would remove
        # (keep_skip; None where no EXALT kind is added)
        self.retag = {}
        self.removes = {}
        self.keep_skip = None
        # Keep dressing must not undo the Council level's removal of the map's pods.
        self.council_rope = None
        self.council_pod_skip = set()
        # {stream: [dict(name, stage: (system, set))]}: the reinforcement points added to a level's wave sets
        self.points = {}
        # {stream: [dict(system, set, points: [actor])]}: the stages whose lists the Build writes anew (exalt_check):
        # the spec's streamWaves
        self.waves = {}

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

    # ------------------------------------------------------------ an array or a reinforcement point added
    def stream_add(self, rec, where):
        """An added array or reinforcement point (`kind` radar or dropIn, ADD_KINDS; `from` one of a mission level's own
        of that kind: {package, level: "stream", actor}), cloned in the variant's copy of that level with its
        components, at its place (whole tiles: a mission's object). An array takes its own number (`values.array`) or
        its template's; a point takes the wave set it serves (`stage`: {system, set}, one of its level's: stage_of),
        whose lists the Build writes anew with it (exalt_check)."""
        out = rec['actor']
        name = short(out)
        kind = rec.get('kind')
        what = ADD_KINDS[kind]
        fields = {'id', 'actor', 'kind', 'from', 'location', 'rotation'} | ({'values'} if kind == 'radar' else {'stage'})
        for f in sorted(set(rec) - fields):
            self.c.note('unknown-field', 'field %r is not part of %s added and is ignored' % (f, what), **where)
        src = rec.get('from')
        if not (isinstance(src, dict) and src.get('level') == 'stream' and isinstance(src.get('package'), str)):
            self.c.error('malformed', '%s is %s added, so it copies one of a mission level\'s own: {package, level: '
                         '"stream", actor}' % (name, what), **where)
            return
        stream = src['package']
        info, donor = self.c.stream_info(stream)
        if donor is not None and donor not in self.c.added_kinds():
            # (the mission taken out of the project's list: its parts are kept, and used again when it is added back)
            self.c.leave_out('stream-donor', '%s copies one of %s, the level an added %s takes its objects from, and the '
                             'project no longer adds that mission: it is left out, and used again when the mission is '
                             'added back' % (name, stream, missions.label(donor).lower()), **where)
            return
        found = next((o for o in (info or {}).get('missionObjects') or [] if o.get('actor') == src.get('actor')), None) \
            if isinstance(info, dict) and info.get('kind') == 'mission' else None
        if found is None or found.get('kind') != kind:
            self.c.error('stream-actor', '%s copies %s, which is no %s of %s in the export' % (
                name, short(str(src.get('actor'))), 'array' if kind == 'radar' else 'reinforcement point', stream),
                stream=stream, **where)
            return
        if not isinstance(rec.get('id'), str) or not rec['id']:
            self.c.error('malformed', '%s has no id' % name, **where)
            return
        location, rotation = rec.get('location'), rec.get('rotation')
        if not (finite(location, 3) and isinstance(rotation, list) and len(rotation) == 3
                and all(isinstance(v, int) and not isinstance(v, bool) for v in rotation)):
            self.c.error('malformed', '%s added needs a location of three numbers and a rotation of three whole '
                         'numbers' % (what[0].upper() + what[1:]), stream=stream, **where)
            return
        values, stage = {}, None
        if kind == 'radar' and 'values' in rec:
            values = self.values_of(rec, found, stream, info, name, where)
            if values is False:
                return
        if kind == 'dropIn':
            stage = self.stage_of(rec.get('stage'), info)
            if stage is None:
                sets = ['%s set %d' % (s.get('system'), s.get('set')) for s in info.get('waveSets') or []]
                self.c.error('malformed', '%s: a reinforcement point added serves one of its level\'s wave sets, `stage`: '
                             '{system, set} (%s), not %s' % (name, ', '.join(sets) or 'this level has none',
                                                              rec.get('stage')), stream=stream, **where)
                return
        add = dict(name=name, source=short(found['actor']), location=[float(v) for v in location],
                   rotation=[int(v) for v in rotation], **({'values': values} if values else {}))
        self.adds.setdefault(stream, []).append(add)
        self.added.setdefault(stream, []).append(dict(add, id=rec['id'], actor=out, template=found,
                                                      **({'stage': stage} if stage else {})))
        if stage:
            self.points.setdefault(stream, []).append(dict(name=name, stage=stage))
        self.c.entities.append(dict(kind='add', entity=out, id=rec['id'], op='stream', stream=stream,
                                    template=found['actor'], location=add['location'], rotation=add['rotation'],
                                    **({'stage': list(stage)} if stage else {})))

    @staticmethod
    def stage_of(stage, info):
        """A point's `stage` ({system, set}) as (system, set) where its level has that wave set, else None."""
        if not isinstance(stage, dict) or set(stage) != {'system', 'set'}:
            return None
        system, number = stage.get('system'), stage.get('set')
        if not isinstance(system, str) or not isinstance(number, int) or isinstance(number, bool):
            return None
        found = any(s.get('system') == system and s.get('set') == number for s in (info or {}).get('waveSets') or [])
        return (system, number) if found else None

    # ------------------------------------------------------------ an EXALT mission's minimum (the EXALT stages plan)
    def exalt_check(self):
        """Each data recovery or covert extraction the variant keeps or adds, held to what it needs to play (the EXALT
        stages plan, section 2: exalt_needs), its unplaced donor parts hidden and its changed stages' lists written
        anew; then each covert extraction's arrays far from their reinforcements noted (array_reach). One check a
        level, under the first mission that streams it."""
        found = [m for m in self.c.scene.get('missions') or [] if isinstance(m, dict)]
        seen = set()
        for label, index, name, _ in self.c.mission_edits.kept_streams():
            # (index: a kept record's place in the export's missions, or an added kind)
            kind = index if isinstance(index, str) else (
                found[index].get('kind') or found[index].get('type') if 0 <= index < len(found) else None)
            if kind not in EXALT_KINDS or name in seen:
                continue
            seen.add(name)
            added = isinstance(index, str)
            where = dict(mission=label, missionKind=index) if added else dict(mission=label, missionIndex=index)
            info = self.c.stream_info(name)[0] or {}
            self.exalt_needs(label, kind, name, info, added, where)
            if kind in ARRAYS_NEEDED:
                arrays = [o for o in info.get('missionObjects') or [] if o.get('kind') == 'radar']
                self.array_reach(name, label, info, arrays, self.c.stream_hides.get(name) or set())

    def exalt_needs(self, label, kind, stream, info, added, where):
        """An EXALT level against its minimum (error mission-exalt-needs, one a part; the page's list says the same,
        exalt_list.js):
        - an added mission: a landing zone ticked for it (its donor's landing laid out there), each hold area of a data recovery
          placed (moved or sized), the operative's start placed; its donor's arrays and reinforcement points that are
          not placed go out of its level's copy (hides): nothing of the donor's stands where its own map has it (D2);
        - a kept mission: none of those deleted;
        - a covert extraction: at least ARRAYS_NEEDED arrays (its own placed or kept, and those added); a kept one only
          where the project's deletes leave fewer than it had;
        - each wave set of the level at least one point: its own points kept (an added mission's: placed) and those
          added to it (stream_add); a kept one's set only where it had a point.
        A stage gets its lists written anew (self.waves) where the project changes its points: every stage of an added
        mission, a kept mission's where a point is added to it or one of its own deleted. A kept mission's point deleted
        that is also where a walk-in group's units set out from (its origins, which the Build keeps as they are) stays
        in the copy for that (mission-origin-kept), out of the stages it lands units in."""
        objects = [o for o in info.get('missionObjects') or [] if isinstance(o, dict)]
        gone = set(self.c.stream_hides.get(stream) or ())
        if not added:
            origins = {short(p) for s in info.get('waveSets') or [] for w in s.get('waves') or [] for g in w.get('groups') or []
                       for p in g.get('origins') or []}
            held = sorted(origins & gone)
            if held:
                # (a hide empties the actor's slot: the group's origin would name an actor the game never spawns)
                self.c.stream_hides[stream].difference_update(held)
                one = len(held) == 1
                self.c.note('mission-origin-kept', '%s: %s %s in its copy of %s as where a walk-in stage\'s units set out '
                            'from (the Build keeps the stages\' origins as the level has them), and %s out of the stages '
                            '%s units in' % (label, ', '.join(held), 'stays' if one else 'stay', stream,
                                             'is taken' if one else 'are taken', 'it lands' if one else 'they land'),
                            stream=stream, actors=[PL + h for h in held], **where)
        moved = {m['actor'] for m in self.c.stream_moves.get(stream) or []} | {a for s, a in self.zone_moved if s == stream}
        name = lambda o: short(str(o.get('actor')))  # noqa: E731
        placed = lambda o: name(o) in moved and name(o) not in gone  # noqa: E731
        kept = lambda o: placed(o) if added else name(o) not in gone  # noqa: E731

        def need(part, why):
            self.c.error('mission-exalt-needs', '%s: %s' % (label, why), stream=stream, part=part, **where)

        if added and info.get('landings') and stream not in self.levels:
            need('landing', "no landing zone is ticked for it: tick one in the Landing zones view (Place in the EXALT "
                            "view's list ticks the zone of the map's landing 1)")
        if kind == 'CaptureAndHold':
            areas = sorted((o for o in objects if o.get('actorClass') == 'XComCapturePointVolume' and o.get('box')
                            and o.get('group') != 'evac'),
                           key=lambda o: (((o.get('values') or {}).get('sequence') or {}).get('value') or 0, name(o)))
            for k, o in enumerate(areas):
                if not kept(o):
                    need('hold:%d' % (k + 1), 'hold area %d is %s: a data recovery needs both its hold areas%s' % (
                        k + 1, 'deleted' if name(o) in gone else 'not placed',
                        '' if name(o) in gone else " (Place in the EXALT view's list puts it on the map)"))
        operatives = [o for o in objects if o.get('kind') == 'operative']
        if operatives and not any(kept(o) for o in operatives):
            need('operative', "the operative's start is %s: without it the game brings no operative%s" % (
                'deleted' if all(name(o) in gone for o in operatives) and not added else 'not placed',
                " (Place in the EXALT view's list puts it on the map)" if added else ''))
        arrays = [o for o in objects if o.get('kind') == 'radar']
        added_arrays = [a for a in self.added.get(stream) or [] if a['template'].get('kind') == 'radar']
        points = [o for o in objects if o.get('kind') == 'dropIn']
        if added:
            hide = [name(o) for o in arrays + points if not placed(o) and name(o) not in gone]
            if hide:
                self.c.stream_hides.setdefault(stream, set()).update(hide)
                self.c.note('mission-exalt-unplaced', "%s: %d of %s's arrays and reinforcement points that are not "
                            "placed are taken out of its copy: nothing of it stands where its own map has it" % (
                                label, len(hide), stream), stream=stream, parts=len(hide), **where)
        left = sum(1 for o in arrays if kept(o)) + len(added_arrays)
        if kind in ARRAYS_NEEDED and left < ARRAYS_NEEDED[kind] and (added or left < len(arrays)):
            need('arrays', '%d radar array%s, and a covert extraction needs %d: it switches some on as its objectives '
                           '(Long War three, plain Enemy Within two)' % (left, '' if left == 1 else 's', ARRAYS_NEEDED[kind]))
        mine = self.points.get(stream) or []
        rows = []
        for s in info.get('waveSets') or []:
            stage = (s.get('system'), s.get('set'))
            # in the level's own order: the game pairs a group's walk-in origins with its points by index, and the
            # Build keeps the origins as they are, so a kept stage keeps its pairs (a point added goes last)
            own = list(dict.fromkeys(short(p) for w in s.get('waves') or [] for g in w.get('groups') or [] for p in g.get('points') or []))
            by_name = {name(o): o for o in points}
            keep = [p for p in own if p in by_name and kept(by_name[p])] if added else [p for p in own if p not in gone]
            new = [a['name'] for a in mine if a['stage'] == stage]
            if not keep and not new and (added or own):
                need('stage:%s:%d' % stage, '%s has no reinforcement point: its waves would bring nobody, so place at '
                                            'least one (the + on its row in the EXALT view\'s list)' % missions.stage_words(s, info.get('waveSets')))
            if added or new or len(keep) < len(own):
                rows.append(dict(system=stage[0], set=stage[1], points=keep + new))
        if rows and not any(e.get('code') == 'mission-exalt-needs' and e.get('stream') == stream for e in self.c.errors):
            self.waves[stream] = rows

    def array_reach(self, stream, label, info, arrays, gone):
        """D-3: a note (mission-array-far) for each array of a covert extraction's level, as the project leaves it (moved,
        renumbered, added), more than ARRAY_REACH tiles across the floor from every point of its reinforcement set
        (SpawnArray<N>Reinforcements) as the project leaves them: its own as moved, less those deleted or not placed
        (`gone`), and those added to it: the reinforcements arrive far from the array they answer."""
        objects = {short(o['actor']): o for o in info.get('missionObjects') or []}
        sets = {}
        for s in info.get('waveSets') or []:
            m = ARRAY_SET.match(str(s.get('event') or ''))
            if m:
                own, stages = sets.setdefault(int(m.group(1)), (set(), set()))
                own.update(short(p) for w in s.get('waves') or [] for g in w.get('groups') or [] for p in g.get('points') or [])
                stages.add((s.get('system'), s.get('set')))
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
            own, stages = sets.get(number) or ((), ())
            points = [self.c.moved_object(stream, objects[p])[0] for p in sorted(own) if p in objects and p not in gone]
            points += [a['location'] for a in self.added.get(stream) or [] if a.get('stage') in stages]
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

    def unknown_exalt_landing(self):
        """Before export 54 a retained EXALT level could own the rope intro without reporting its landing (F-328)."""
        return self.c.scene['exporterVersion'] < 54 and any(
            isinstance(i, int) and (m.get('kind') or m.get('type')) in EXALT_KINDS
            for i, m in self.c.mission_edits.kept_missions())

    def mission_zones(self, zones, checked=False):
        """The project's zones that tick mission levels as landing at them (`mission`: the Skyranger place plan, E1), as
        landing_zones keeps them ([(n, k, zone)]: valid, ids unique, n its zone number less one, k its place in the
        document's list): each level's own landing is moved to its zone in the variant's copy of the level (a stream
        move for each of its actors: spawns.landing_move), its soldiers laid out at the zone's offsets as the map's own
        landing's are. A hand move of one of that landing's actors gives way to it (landing-mission). A level the
        variant does not stream, or one that brings no landing, or a level an earlier zone ticks, is left out of that
        zone's ticks (landing-mission). `checked`: the zones were checked as the map's (map_zones); else (every zone is
        there for missions' landings alone) they are checked here."""
        streamed = {name for _, _, name, _ in self.c.mission_edits.kept_streams()}
        bottom = ((self.c.scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
        check, labels = [], []
        for n, k, z in zones:
            where = dict(record='landingZones[%d]' % k)
            for level in spawns.zone_levels(z):
                landings = self.level_landings(level) if level in streamed else []
                if level in self.levels:
                    self.c.leave_out('landing-mission', 'landing zone %d ticks %s, as an earlier zone does: the mission '
                                     'lands at the earlier one' % (n + 1, level), **where)
                    continue
                if not landings:
                    self.c.leave_out('landing-mission', 'landing zone %d ticks %s, %s: the tick is left out' % (
                        n + 1, level, 'which brings no landing of its own' if level in streamed else
                        'which the variant streams for none of its missions'), **where)
                    continue
                m = spawns.landing_move(landings[0], z, bottom)
                # (`here`: the landing's frame as the zone lays it out, for intro_apart)
                self.levels[level] = dict(zone=z['id'], frame=m['frame'] if m else None, here=spawns.place(z)['frame'][0])
                if m is None:
                    if not checked and (self.c.mission_edits.pieces_cleared or self.c.mission_edits.stage_grid) \
                            and z not in check:
                        check.append(z)
                        labels.append('landing zone %d' % (n + 1))
                    continue
                objects = {short(o['actor']): o for o in (self.c.stream_info(level)[0] or {}).get('missionObjects') or []}
                names = [short(a['path']) for a in m['actors'] if a['path'].startswith(PL) and a['path'].count('.') == 2]
                self.give_way(level, names, 'its landing zone (landing zone %d) moves the landing' % (n + 1), where)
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
                if not checked and z not in check:
                    check.append(z)
                    labels.append('landing zone %d' % (n + 1))
        if check:
            self.c.mission_edits.check_zones(check, labels=labels)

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
                # (an added kind's donor landing with no zone: the minimum's error, exalt_needs)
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
        the project moves; the map's own landings and their grounded Skyrangers tagged in the variant with a tag of
        the editor's own for each landing (landing_tag; self.retag, the spec's `retag`), which the variant's copy of
        the donor level removes as it loads (self.removes, the spec's `streamRemoves`), so that the donor's landing is
        the one that plays there (F-328) and the map's own plays in the variant's other missions, which a tag the
        game's levels remove (`deleteme`, before) took from a council bomb's, an assault's and others too (KB-72,
        F-383). Before schema 20 the Build protected the map's other tagged dressing and copies (F-343, F-373). New
        projects and upgraded saves use cleanup() for those actors. (A donor's landing with no zone is short of the
        minimum: exalt_needs.)"""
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
                # (with no zone for it, the minimum's error says so: exalt_needs)
                if stream in self.levels:
                    self.intro_apart(label, stream, kind)
        kept = self.c.mission_edits.kept_missions()
        council = [m for key, m in kept if isinstance(key, str) and m.get('source')]
        paired = [(m['label'], m['stream']) for m in council if m.get('landing')]
        truck = any(m['stream'] == 'URB_Truckstop_Stream' for m in council)
        if brought or paired or truck:
            self.landing_tags(brought, paired, truck, kept)
        if council:
            self.council_pod_skip = {a['actor'] for a in self.c.spawn_edits.actors.values()
                                     if a.get('kind') == 'pod' and (a.get('tag') or '').lower() == 'deleteme'}
        for mission in council:
            if mission['stream'] in COUNCIL_PODS:
                self.council_pods(mission['stream'])

    def council_pods(self, stream):
        """Remove only the unedited stock pods in this Council level. Spawn copies
        are made before retagging and keep their own tags in every mission."""
        cls, old = COUNCIL_PODS[stream]
        edits = self.c.spawn_edits.ops
        changed = {r['name'] for lane in ('moves', 'values', 'deletes') for r in edits[lane]}
        pods = [a['actor'] for a in self.c.spawn_edits.actors.values() if a.get('kind') == 'pod'
                and a.get('actorClass') == cls and a.get('tag') == old and a.get('listed') is not False
                and short(a['actor']) not in changed]
        if pods:
            self.retag.update(dict.fromkeys(pods, COUNCIL_POD_TAG))
            self.removes.setdefault(stream, []).append(COUNCIL_POD_TAG)
            self.c.note('mission-council-pods', f'{stream} replaces {len(pods)} original pods with its own pods.',
                        stream=stream, actors=len(pods))

    def landing_tags(self, brought, paired, truck, kept):
        """Paired levels use their own starts and keep the matching grounded
        Skyranger on Pier and Commercial Alley. Truck Stop Assault instead needs
        the base start that its script would remove. Protect that whole prefab
        and let only Data Recovery and added EXALT levels remove it."""
        me = self.c.mission_edits
        gone = me.unheld_paths() | {e['target'] for e in self.c.entities
                                    if e['kind'] == 'delete' and e.get('op') != 'stream'}
        own = [o.get('landing') or {} for o in me.own_landings_found or []]
        if truck and (len(own) != 1 or not own[0].get('prefab') or
                      not any(a['role'].startswith('soldier') and a['path'] not in gone
                              for a in own[0].get('actors') or [])):
            self.c.error('mission-council', 'Keep the Truck Stop landing for Asset Recovery.')
            return
        landings, tags, sky_tags = set(), set(), set()

        def mark(actors, tag, removed):
            for a in actors:
                path = a['path']
                landings.add(path)
                old = (a.get('tag') or '').lower()
                if path in gone or (old == 'deleteme' and not truck):
                    continue
                if old == tag.lower():
                    removed.add(tag)
                else:
                    # Low Friends keeps its EVAC frame when the story removes the soldier points.
                    # Never extend a stock removal tag to another part of the landing or its ship.
                    target = tag + '_' + LANDING_TAG if tag in GAME_REMOVES else tag
                    removed.add(self.retag.setdefault(path, target))

        for landing in own:
            tag = landing_tag(landing.get('group'))
            actors = landing.get('actors') or []
            if truck:
                tag = 'deleteme_' + LANDING_TAG
                actors = actors + [dict(path=PL + landing['prefab'])]
            mark(actors, tag, tags)
            if brought:
                mark((landing.get('skyranger') or {}).get('actors') or [], tag + '_Sky' if paired else tag, sky_tags)
        # A mission's own Remove Actor already takes the original deleteme tag.
        tags.discard('deleteme')
        self.removes = {stream: sorted(tags) for _, stream in paired if tags}
        if truck:
            # Stock Truck Stop branches on Data Recovery inside its cinematic.
            # A custom Assault start must not move that other branch.
            if me.zones:
                self.council_rope = self.c.skyranger_edits.rope_plan(me.zones, me.own_landings_found)
            for _, m in kept:
                for stream in m.get('streams') or []:
                    if stream.lower() == 'urb_truckstop_cnh':
                        self.removes[stream] = sorted(tags)
            self.c.note('mission-council-landing', 'Asset Recovery uses the Truck Stop fast-rope landing.')
        exalt = (tags | sky_tags) - {'deleteme'}
        if exalt:
            self.removes.update({stream: sorted(exalt) for _, stream in brought})
        if brought:
            self.keep_skip = sorted(landings)
        if brought and self.legacy_keep():
            self.kept_note(brought)
        if self.retag and (brought or paired):
            labels = ', '.join(label for label, _ in brought + paired)
            self.c.note('mission-donor-landing', f'The squad starts at the mission landing for {labels}. '
                        'Other missions keep their usual starts.', actors=len(self.retag), tags=sorted(set(self.retag.values())))

    def legacy_keep(self):
        return self.c.doc.get('schemaVersion', 1) < 20 and self.c.doc.get('exaltCleanup') is None

    def kept_note(self, brought):
        self.c.note('mission-donor-kept', "%s: the map's other actors tagged %s (its terror dressing, its fog pods), "
                    "and the copies placed of them, are tagged %s in the variant, so they stand as the map has them and "
                    "as they are placed: every EXALT level removes what is tagged so as it loads, the effects placed "
                    "beside them apart" % (
                        ', '.join(l for l, _ in brought), ' or '.join(DONOR_REMOVES), KEPT_TAG))

    def intro_apart(self, label, stream, kind):
        """A note (landing-exalt-intro) for an added kind whose landing's zone stands more than INTRO_APART from where the
        intro's dropship lands: the variant's records share one intro copy, whose flight lands at the map's one Skyranger
        (skyranger_edits' place: set by hand, else beside landing 1 as the project leaves it), so the squad starts at the
        donor's landing away from it. On a map with no Skyranger place, the map's own landing 1 as the project leaves it.
        (A flight by the landing used, the Skyranger place plan's stage 2, can't be had: F-350.)"""
        me = self.c.mission_edits
        level = (self.levels.get(stream) or {})
        # (where the zone that ticks it lays the landing out, moved or where its level has it: the Codex review)
        here = level.get('here')
        if here is None or self.c.skyranger_edits.sky.get('rope'):
            return
        ship = self.c.skyranger_edits.place
        if ship:
            flight, where = ship['location'], 'at the Skyranger'
        else:
            found = me.own_landings_found or []
            landing = found[0].get('landing') if found else None
            if not landing:
                return
            bottom = ((self.c.scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
            own = spawns.frame_of(landing, bottom)
            slots = spawns.own_slots(me.zones, me.own_count) if me.zones else []
            moved = spawns.landing_move(landing, me.zones[slots[0]], bottom) if slots else None
            flight, where = moved['frame']['new'][0] if moved else (own[0] if own else None), "at the map's own landing"
            if flight is None:
                return
        apart = ((here[0] - flight[0]) ** 2 + (here[1] - flight[1]) ** 2) ** 0.5
        if apart > INTRO_APART:
            self.c.note('landing-exalt-intro', "%s: the intro's dropship lands %s, %d tiles from %s's landing where the squad "
                        "starts: put that landing by it, or the Skyranger by the landing, to keep the two together"
                        % (label, where, int(round(apart / 96.0)), stream), stream=stream, missionKind=kind,
                        tiles=round(apart / 96.0, 1))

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

    def cleanup(self):
        """Shared across the EXALT records. A legacy added mission keeps its dressing until switched."""
        choice = self.c.doc.get('exaltCleanup')
        kept = [m for _, m in self.c.mission_edits.kept_missions() if (m.get('kind') or m.get('type')) in EXALT_KINDS]
        if self.legacy_keep() or (self.keep_skip is None and not kept):
            return None
        protected = set(self.keep_skip or []) | self.council_pod_skip
        for o in self.c.mission_edits.own_landings_found or []:
            landing = o.get('landing') or {}
            for part in (landing, landing.get('skyranger') or {}):
                protected.update(a['path'] for a in part.get('actors') or [])
        names = {s.lower() for m in kept for s in m.get('streams') or []}
        tags = ['FogPod']
        if self.keep_skip is not None or any('portent' not in s for s in names if 'covext' in s or 'cnh' in s):
            tags.append('deleteme')
        if any('portent' in s for s in names):
            tags.append('EXT_deleteme')
        if 'urb_gasstation_cnh' in names:
            tags.append('XComAlienPod_Abduction')
        return dict(choice or {'mode': 'game'}, skip=sorted(protected), tags=tags)

    def cleanup_rows(self):
        """(rows, placed): the fog pods and alien vapour effects of the variant as the project leaves them, as rows of
        exalt_choices.choices, and the names of every piece and effect it places that a choice can name (a mesh piece of
        exalt_choices.PIECES or an Emitter): the compiler's twin of the Build's exalt_cleanup.targets, which reads them
        from the map it grows. The map's own where they stand or are moved to, those deleted left out; an effect a
        piece carries moved, copied or deleted with it (native_effects.carry: a carried copy has no name, as in the
        Build), one the clear of the effects takes left out (web/effects_rules.js survivesClear); the project's copies,
        which keep their source's tag. A pod is an XComLevelActor tagged FogPod, a vapour an Emitter of
        exalt_choices.VAPOUR."""
        c = self.c
        rows, placed = [], set()

        def row(name, cls, tag, location, template=None):
            if name and (cls in exalt_choices.PIECES or cls == 'Emitter'):
                placed.add(name)
            pod = cls == 'XComLevelActor' and (tag or '').lower() == 'fogpod'
            vapour = cls == 'Emitter' and (template or '').split('.')[-1] in exalt_choices.VAPOUR
            if pod or vapour:
                rows.append(dict(index=len(rows), name=name, tag=tag or cls, pod=pod, vapour=vapour,
                                 location=[float(v) for v in location], editable=bool(name)))

        def carried_to(move, at):
            return [sum(move[i][k] * at[k] for k in range(3)) + move[i][3] for i in range(3)]

        moved = {cp['label'][len('move:'):]: cp['location'] for cp in c.copies if cp['label'].startswith('move:')}
        seen = set()
        for o in c.scene.get('objects') or []:
            if o.get('layer') != 'base' or o['actor'] in seen or c.originals_gone.get(o['actor']) == 'deleted':
                continue
            seen.add(o['actor'])
            row(o['actor'], o['actorClass'], o.get('tag'), moved.get(short(o['actor']), o['location']))
        for cp in c.copies:
            if cp['order'][0] == 1:
                row(PL + cp['label'], cp['actorClass'], cp.get('tag'), cp['location'])
        ops = c.effect_edits.ops['effect']
        deleted = {d['name'] for d in ops['deletes']}
        own_moves = {d['name']: d['location'] for d in ops['moves']}
        edits = {}
        for kind, owner, _, move, _ in c.light_edits.owner_edits:
            edits.setdefault(owner, []).append((kind, move))
        # (a clear of the effects that keeps the outside leaves those wholly outside the play area)
        box = c.mission_edits.outside_box() if c.mission_edits.parts.get('effects') else None
        for e in c.scene.get('effects') or []:
            name = short(e['actor'])
            if e.get('layer') != 'base' or name in deleted:
                continue
            carrier = edits.get(e.get('carriedBy')) if e['actor'] not in c.effect_edits.own else None
            at, carried = own_moves.get(name, e['location']), False
            for kind, move in carrier or ():
                if kind == 'copy':
                    row(None, 'Emitter', e.get('tag'), carried_to(move, e['location']), e.get('template'))
                elif kind == 'move':
                    at, carried = carried_to(move, e['location']), True
            if any(kind == 'delete' for kind, _ in carrier or ()):
                continue
            outside = box and not (box[0] <= e['location'][0] <= box[2] and box[1] <= e['location'][1] <= box[3])
            if 'effects' in c.mission_edits.parts and not (e.get('landingActor') or e.get('landingRole') or name in own_moves
                                                           or carried or outside):
                continue
            row(e['actor'], 'Emitter', e.get('tag'), at, e.get('template'))
        for cp in ops['copies']:
            source = c.effect_edits.copied_from.get(cp['name']) or {}
            row(PL + cp['name'], 'Emitter', source.get('tag'), cp['location'], source.get('template'))
        return rows, placed

    def cleanup_note(self):
        """The note (mission-cleanup) for a variant whose EXALT cleanup changes tags in the Build (cleanup: a kept or
        added EXALT mission, schema 20, or an older project saved with a choice), so that a Build that differs from the
        game's own map says so: with Game rules (the default) the alien vapour effects within two tiles of a fog pod
        are tagged FogPod and go with it, which the game alone does not do; with Keep dressing the dressing stands; and
        the project's own choices, those that name no piece or effect the variant places (deleted, a copy the project
        no longer has, or another export's actor) said apart: the Build passes over them. How many effects follow
        their pods is exalt_choices.choices over cleanup_rows, as the Build decides. None where nothing changes (Game
        rules, no vapour by a pod, no choice)."""
        cleanup = self.cleanup()
        if not cleanup:
            return
        rows, placed = self.cleanup_rows()
        changes = exalt_choices.choices(rows, cleanup)
        actors = cleanup.get('actors') or {}
        idle = sorted(short(a) for a in actors if a not in placed)
        follow = sum(1 for r in rows if r['vapour'] and r['name'] not in actors and changes.get(r['index']) == 'FogPod')
        kept = sum(1 for a, v in actors.items() if a in placed and v == 'keep')
        removed = sum(1 for a, v in actors.items() if a in placed and v == 'remove')
        game = cleanup['mode'] == 'game'
        if game and not follow and not actors:
            return
        words = []
        if not game:
            words.append('the fog pods, bodies, webbing and stains the EXALT missions take out by their tags stand in '
                         'them, tagged %s' % exalt_choices.KEPT)
        if follow:
            one = follow == 1
            words.append('%d alien vapour effect%s within two tiles of a fog pod%s %s tagged FogPod, so %s with %s in the '
                         'EXALT missions (the game\'s own map leaves %s standing): to keep one, set In EXALT missions to '
                         'Keep on it in the Effects view%s' % (
                             follow, '' if one else 's', '' if game else ' set to Remove', 'is' if one else 'are',
                             'it goes' if one else 'they go', 'its pod' if one else 'their pods', 'it' if one else 'them',
                             '; to keep every pod with its vapour and the rest of the dressing, choose Keep dressing in '
                             'the EXALT view' if game else ''))
        if kept or removed:
            words.append("the project's own choices %s" % ' and '.join(
                w % n for w, n in (('keep %d', kept), ('remove %d', removed)) if n))
        if idle:
            words.append('%d choice%s name%s no piece or effect the variant places (%s%s), so %s nothing' % (
                len(idle), '' if len(idle) == 1 else 's', 's' if len(idle) == 1 else '', ', '.join(idle[:3]),
                ' and %d more' % (len(idle) - 3) if len(idle) > 3 else '', 'it changes' if len(idle) == 1 else 'they change'))
        self.c.note('mission-cleanup', 'EXALT cleanup (%s): %s' % ('Game rules' if game else 'Keep dressing', '; '.join(words)),
                    mode=cleanup['mode'], vapour=follow, kept=kept, removed=removed, idle=len(idle))

    def spec(self):
        """The spec's streamValues, streamAdds, streamWaves (exalt_needs) and levelLandings, where there are any. levelLandings: {level: dict(zone
        (the zone's id) or None, frame (its landing's move) or None)} for every level of a kept record that brings its own
        landing, which the Build's fast-rope intro copy follows in place of the map's landing (F-328); retag
        ({actors, tags: {path: tag}}) and streamRemoves ({level: [tag]}) (donors)."""
        out = {}
        levels = {}
        # (a kept record's level: an added kind's donor lands on a map whose own fast-rope place, if any, is the
        # map's landing's)
        for _, index, name, _ in self.c.mission_edits.kept_streams():
            # A paired Assault flies in its own intro. Moving its landing must
            # never move the base map's or Covert Extraction's flight.
            if index == 'Special/Assault' and self.level_landings(name) and name in self.levels:
                if frame := self.levels[name].get('frame'):
                    out['councilLanding'] = frame
            if isinstance(index, int) and self.level_landings(name) and name not in levels:
                levels[name] = dict(zone=(self.levels.get(name) or {}).get('zone'), frame=(self.levels.get(name) or {}).get('frame'))
        if levels:
            out['levelLandings'] = dict(sorted(levels.items()))
            if self.c.skyranger_edits.sky.get('rope'):
                self.c.note('rope-mission-landing', 'The existing fast-rope intro keeps its mission landing for '
                            'all missions sharing that intro. Only converted dropship intros follow the map zones.',
                            streams=sorted(levels))
        if self.council_rope:
            out['councilRope'] = self.council_rope
        cleanup = self.cleanup()
        if self.retag or self.keep_skip is not None or cleanup:
            out['retag'] = dict(actors=sorted(self.retag), tags=dict(sorted(self.retag.items())))
            if cleanup:
                out['retag']['cleanup'] = cleanup
            elif self.keep_skip is not None:
                out['retag']['keep'] = dict(tags=list(DONOR_REMOVES), tag=KEPT_TAG,
                                             skip=sorted(set(self.keep_skip) | self.council_pod_skip))
        if self.values:
            out['streamValues'] = {s: [dict(actor=a, values=dict(sorted(v.items()))) for a, v in sorted(vs.items())]
                                   for s, vs in sorted(self.values.items())}
        if self.adds:
            out['streamAdds'] = {s: sorted(v, key=lambda a: a['name']) for s, v in sorted(self.adds.items())}
        if self.waves:
            out['streamWaves'] = {s: v for s, v in sorted(self.waves.items())}
        if self.removes:
            out['streamRemoves'] = {s: list(v) for s, v in sorted(self.removes.items())}
        return out
