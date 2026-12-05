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
- an array deleted: counted against what the kind needs (arrays_check);
- an array added (stream_add: an added record of kind `radar` copying one of the level's arrays): the spec's
  `streamAdds`, cloned in the level's copy with its components.

A StreamEdits works for one Compiler: it reads the export and the document from it, and says what it finds through its
error, warn and note, so the report is the compiler's. What it shares with the compiler (ACTOR_NAME, finite, short) it
takes from compiler_tables, so it never imports the compiler.
"""
import re

# (compiler_tables puts tools/viewer on the path, for missions)
from compiler_tables import finite, short
import missions

# the volumes a box sizes, and what each is in words
BOX_CLASSES = {'XComCapturePointVolume': 'a hold area', 'TriggerVolume': 'a trigger volume'}
TURNS_RANGE = (1, 9)        # a hold area's turns to capture the editor offers (2 by the class, 2 or 3 in the game's levels)
SEQUENCES = (0, 1)          # the two hold areas' order: the script names two (plan, section 12: a third is left out)
ARRAY_SET = re.compile(r'^SpawnArray(\d+)Reinforcements$')
# arrays a kind needs to play: a covert extraction switches some on as objectives at random and needs at least two
# (plan 3.3; the reads' A-R3 sets it); a data recovery switches all on, as jammers, and needs none
ARRAYS_NEEDED = {'CovertOpsExtraction': 2}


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
        an error. A hold area: turnsToCapture (TURNS_RANGE), sequence (SEQUENCES); a covert extraction's array:
        array (a number its level's wave sets answer: array_sets)."""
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
            kind = index if isinstance(index, str) else (found[index].get('kind') if 0 <= index < len(found) else None)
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
        """The spec's streamValues and streamAdds, where there are any."""
        out = {}
        if self.values:
            out['streamValues'] = {s: [dict(actor=a, values=dict(sorted(v.items()))) for a, v in sorted(vs.items())]
                                   for s, vs in sorted(self.values.items())}
        if self.adds:
            out['streamAdds'] = {s: sorted(v, key=lambda a: a['name']) for s, v in sorted(self.adds.items())}
        return out
