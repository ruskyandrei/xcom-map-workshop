"""The change list's operations on what a mission plays on (a mixin of change_ops.Edit): the base map's spawn points
and the project's copies of them, no-spawn volumes, landing zones and the missions the map serves. Each writes the
document's own record as the editor's Spawns and Missions views write it (spawns_view.js copyRecord, the override of a
spawn point, tidyLandingZone), held to the rules the editor shares between its page and Python: spawns.valid_zone
(the page's validLandingZone, both held to tests/zone_cases.json), missions.valid_entry (what the Build can write) and
the compiler's own spawn value rule (spawn_edits.SpawnEdits.spawn_values). A spawn point is kept per tile by the game:
it is placed and moved by whole tiles; a no-spawn volume is placed by its box, freely, as the editor places it.
"""
import copy
import math

import paths
paths.use('editor', 'viewer')
import missions  # noqa: E402
import spawns  # noqa: E402
from spawn_edits import SPAWN_VALUE_KEYS, SpawnEdits  # noqa: E402

from patch_ops import LEVEL as PL, PatchError, short

TILE, LEVEL_UP, TURN = 96, 64, 65536
COPY_KINDS = ('pod', 'meld')
VOLUME_VALUES = {'aliens': {'value': True, 'from': 'class'}, 'civilians': {'value': True, 'from': 'class'}}


class _Said:
    """What the compiler's rule says, collected (SpawnEdits takes a compiler's error, warn and note)."""

    def __init__(self):
        self.errors = []

    def error(self, code, message, **where):
        self.errors.append(message)

    def warn(self, code, message, **where):
        pass

    note = warn


def spawn_value_problem(values, record, name):
    """Why spawn values are not ones the compiler builds for this point (its kind's keys and values), or None. Values
    the map has already are dropped: (values kept, problem)."""
    said = _Said()
    kept, ok = SpawnEdits(said).spawn_values(dict(spawn=values), record, name, {})
    unknown = sorted(k for k in values if k not in {key for keys in SPAWN_VALUE_KEYS.values() for key in keys})
    if unknown:
        return kept, '%s: %s is no spawn value (a pod\'s are %s; a Meld point\'s %s; a no-spawn volume\'s %s)' % (
            name, ', '.join(unknown), ', '.join(SPAWN_VALUE_KEYS['pod']), ', '.join(SPAWN_VALUE_KEYS['meld']),
            ', '.join(SPAWN_VALUE_KEYS['noSpawn']))
    return kept, (None if ok else '; '.join(said.errors))


def box_of(value):
    """A no-spawn volume's box as the editor keeps one: six finite numbers, each far side past the near one."""
    if not (isinstance(value, list) and len(value) == 6 and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                                                and math.isfinite(v) for v in value)
            and value[3] > value[0] and value[4] > value[1] and value[5] > value[2]):
        raise PatchError('a no-spawn volume\'s box is [x0, y0, z0, x1, y1, z1], six numbers, each far side past the near one',
                         'bad-box')
    return list(value)


def copy_template_why(o):
    """Why one of the map's spawn points can't be copied, as the page's spawns_view.js copyTemplateWhy says, or None."""
    if o.get('kind') not in COPY_KINDS + ('noSpawn',):
        return 'drop-in points are moved, not copied' if o.get('kind') == 'dropIn' else 'only pods, Meld points and no-spawn volumes are copied'
    if o.get('listed') is False:
        return 'it is not in the level\'s list'
    if o.get('unread'):
        return 'its values could not be read'
    if o['kind'] == 'noSpawn':
        return None if o.get('box') else 'the export could not read its box'
    if o['kind'] != 'pod':
        return None
    v = lambda k: ((o.get('values') or {}).get(k) or {}).get('value')  # noqa: E731
    why = [w for w, bad in (('the commander\'s place', v('commander')), ('a secondary pod', v('secondary')),
                            ('of a forced alien type', v('forceType')),
                            ('linked to %s' % ', '.join(short(lk.get('actor')) for lk in o.get('links') or []), o.get('links')))
           if bad]
    return 'it is %s: a copy is made only from a plain pod' % ' and '.join(why) if why else None


class MissionChanges:
    """Spawn points, no-spawn volumes, landing zones and the missions list (a mixin of change_ops.Edit)."""

    # ---- spawn points -----------------------------------------------------------------------------------------------
    def spawn_template(self, text):
        """The map's spawn point a copy is made from (a copy's own template for an added copy), its export record."""
        entry = self.target(text)
        if self.scene is None:
            raise PatchError('a spawn point is copied from the map\'s export: the map is not prepared in this workspace', 'no-export')
        actor = entry.actor if entry.part == 'base' else short(((entry.record or {}).get('from') or {}).get('actor') or '')
        o = next((sp for sp in self.scene.s.get('spawns') or [] if short(sp.get('actor')) == actor), None)
        if o is None:
            raise PatchError('%s is no spawn point of the map or a copy of one' % entry.target, 'not-spawn')
        if entry.part == 'base' and entry.status == 'deleted':
            raise PatchError('%s is deleted by the project' % entry.target, 'deleted')
        return entry, o

    def op_spawn(self, c):
        """A copy of one of the map's pods or Meld points, as the Spawns view copies one: on the tile asked, by whole
        tiles from its template, at the template's height above its own floor."""
        entry, o = self.spawn_template(c['from'])
        if o.get('kind') not in COPY_KINDS:
            raise PatchError('%s is %s: a copy is made of a pod or a Meld point (a no-spawn volume by volume)' % (
                entry.target, o.get('kind')), 'not-copyable')
        why = copy_template_why(o)
        if why:
            raise PatchError('%s can\'t be copied: %s' % (entry.target, why), 'not-copyable')
        origin = self.scene.origin
        at = list(entry.location) if entry.location else list(o['location'])
        i0, j0 = int((at[0] - origin[0]) // TILE), int((at[1] - origin[1]) // TILE)
        level0 = int((at[2] - origin[2]) // LEVEL_UP)
        tile = c['tile']
        if not all(float(v).is_integer() for v in tile):
            raise PatchError('a spawn point is kept per tile by the game: tile is whole numbers, not %s' % tile, 'per-tile')
        di, dj = int(tile[0]) - i0, int(tile[1]) - j0
        dl = int(tile[2]) - level0 if len(tile) > 2 else 0
        location = [at[0] + TILE * di, at[1] + TILE * dj, at[2] + LEVEL_UP * dl]
        rotation = [int(round(v)) for v in (o.get('rotation') or [0, 0, 0])]
        if 'deg' in c:
            rotation[1] = int(round(c['deg'] * TURN / 360.0))
        values = {}
        if c.get('spawn'):
            kept, problem = spawn_value_problem(c['spawn'], o, short(o['actor']))
            if problem:
                raise PatchError(problem, 'bad-spawn-values')
            values = dict(c['spawn'])
        record = dict(id=self.new_id(), kind=o['kind'], actor=self.copy_actor(o['actor']),
                      **{'from': dict(package=self.scene.map, level='base', actor=o['actor'])}, location=location, rotation=rotation)
        if values:
            record['spawn'] = values
        self.insert_added(record)
        self.made_one(c, 'added:%s' % record['id'], 'a copy of %s on tile (%d, %d) level %d' % (
            short(o['actor']), int(tile[0]), int(tile[1]), level0 + dl))

    def op_volume(self, c):
        """A no-spawn volume over a box: a copy of one of the map's (`from`) or a new one, placed freely."""
        box = box_of(c['box'])
        template = dict(kind='noSpawn', values=VOLUME_VALUES)
        source = None
        if c.get('from'):
            entry, template = self.spawn_template(c['from'])
            if template.get('kind') != 'noSpawn':
                raise PatchError('%s is no no-spawn volume' % entry.target, 'not-copyable')
            why = copy_template_why(template)
            if why:
                raise PatchError('%s can\'t be copied: %s' % (entry.target, why), 'not-copyable')
            source = template['actor']
        if c.get('spawn'):
            _, problem = spawn_value_problem(c['spawn'], template, 'the volume')
            if problem:
                raise PatchError(problem, 'bad-spawn-values')
        record = dict(id=self.new_id(), kind='noSpawn', actor=self.copy_actor(source or PL + 'XComNoSpawnVolume'))
        if source:
            record['from'] = dict(package=self.scene.map, level='base', actor=source)
        record['box'] = box
        if c.get('spawn'):
            record['spawn'] = dict(c['spawn'])
        self.insert_added(record)
        self.made_one(c, 'added:%s' % record['id'], 'a no-spawn volume over (%s)' % ', '.join('%g' % v for v in box))

    def op_box(self, c):
        """A no-spawn volume's box set: the project's own, or one of the map's (its override's box)."""
        entry = self.target(c['target'], c.get('was'))
        box = box_of(c['box'])
        if entry.part == 'added' and (entry.record or {}).get('kind') == 'noSpawn':
            entry.record['box'] = box
        elif entry.part == 'base' and (entry.export or {}).get('kind') == 'noSpawn':
            self.set_override_field(entry.key, 'box', box)
        else:
            raise PatchError('%s is a %s: only a no-spawn volume has a box' % (entry.target, entry.kind), 'not-volume')
        self.say('%s box (%s)' % (entry.target, ', '.join('%g' % v for v in box)))

    def spawn_values(self, entry, values):
        """A spawn point's values (`values` on a pod, Meld point or no-spawn volume), as the Spawns view sets them."""
        if entry.part == 'added':
            o = None
            source = ((entry.record or {}).get('from') or {}).get('actor')
            if source and self.scene is not None:
                o = next((sp for sp in self.scene.s.get('spawns') or [] if sp.get('actor') == source), None)
            o = o or dict(kind=entry.record.get('kind'), values=VOLUME_VALUES if entry.record.get('kind') == 'noSpawn' else {})
            held = dict(entry.record.get('spawn') or {})
        else:
            o = entry.export or {}
            held = dict((entry.record or {}).get('spawn') or {})
        for k, v in values.items():
            if v is None: held.pop(k, None)
            else: held[k] = copy.deepcopy(v)
        kept, problem = spawn_value_problem(held, o, short(entry.actor or ''))
        if problem:
            raise PatchError(problem, 'bad-spawn-values')
        if entry.part == 'added':
            if held: entry.record['spawn'] = held
            else: entry.record.pop('spawn', None)
        else:
            # (a value the map has already is no override's, as the editor keeps it)
            self.set_override_field(entry.key, 'spawn', kept or None)

    def base_volume(self, target):
        """The map's no-spawn volume a base target names (its export record), or None."""
        if self.scene is None or target.get('level', 'base') != 'base':
            return None
        return next((sp for sp in self.scene.s.get('spawns') or [] if sp.get('kind') == 'noSpawn'
                     and short(sp.get('actor')) == short(target.get('actor'))), None)

    def shift_volume(self, target, o, delta):
        """One of the map's no-spawn volumes moved, as the editor moves one: by its override's box."""
        record = self.view().base_override(target)
        if record is not None and record.get('deleted'):
            raise PatchError('%s is deleted by the project: nothing of it moves' % short(target['actor']), 'deleted')
        box = (record or {}).get('box') or (list((o.get('box') or {}).get('min') or []) + list((o.get('box') or {}).get('max') or []))
        if len(box) != 6:
            raise PatchError('%s: the export could not read its box' % short(target['actor']), 'no-place')
        self.set_override_field(target, 'box', [round(v + delta[k % 3], 4) + 0 for k, v in enumerate(box)])

    def copy_actor(self, base):
        """A copy's name as the editor makes it: <its template's actor>_copy<the project's next serial>."""
        taken = {r.get('actor') for r in self.doc.get('added') or []}
        serial = max([self.doc.get('nextSerial') or 0] + [int(a.rsplit('_copy', 1)[1]) for a in taken
                                                          if isinstance(a, str) and a.rsplit('_copy', 1)[-1].isdigit() and '_copy' in a])
        while True:
            serial += 1
            name = '%s_copy%d' % (base, serial)
            if name not in taken:
                self.doc['nextSerial'] = serial
                return name

    def insert_added(self, record):
        added = self.doc.setdefault('added', [])
        k = next((k for k, o in enumerate(added) if str(o.get('actor')) > record['actor']), len(added))
        added.insert(k, record)

    # ---- landing zones -----------------------------------------------------------------------------------------------
    ZONE_FIELDS = ('direction', 'kind', 'missionType', 'councilType', 'mission', 'flight', 'alternate', 'other', 'lwr', 'ew')

    def op_intro(self, c):
        """Switch the landing intro without changing the Skyranger or zone flight settings."""
        if c['kind'] not in ('rope', 'default'):
            raise PatchError('The landing intro must be rope or default.', 'bad-intro')
        sky = self.doc.get('skyranger')
        if sky is not None and not spawns.valid_skyranger(sky):
            raise PatchError('Check the existing skyranger settings before changing the intro.', 'bad-skyranger')
        sky = dict(sky or {})
        if c['kind'] == 'rope':
            sky['rope'] = True
        else:
            sky.pop('rope', None)
        if sky:
            self.doc['skyranger'] = sky
        else:
            self.doc.pop('skyranger', None)
        self.say('Landing intro for all zones set to %s' % c['kind'])

    def zone_record(self, z, where):
        tidy = {k: z[k] for k in ('id', 'location', 'direction', 'kind') if k in z}
        tidy.update({k: copy.deepcopy(z[k]) for k in self.ZONE_FIELDS if k in z and k not in tidy})
        if not spawns.valid_zone(tidy):
            raise PatchError('%s is no landing zone the editor saves: a place, a direction (north, east, south or west), a kind '
                             '(normal, inside, alternate, noEvac or default), mission levels ticked only on a normal or inside '
                             'zone without an alternate place, a flight 01 to 08' % where, 'bad-zone')
        return tidy

    def op_zone(self, c):
        zones = self.doc.get('landingZones')
        zones = list(zones) if isinstance(zones, list) else []
        z = dict(id=self.new_id(), location=list(c['at']), direction=c.get('direction', 'north'), kind=c.get('kind', 'normal'))
        z.update({k: c[k] for k in self.ZONE_FIELDS if k in c and k not in ('direction', 'kind')})
        if any(isinstance(o, dict) and o.get('id') == z['id'] for o in zones):
            raise PatchError('the project has a landing zone %s already' % z['id'], 'zone-twice')
        z = self.zone_record(z, 'the new zone')
        self.check_ticks(zones + [z])
        self.doc['landingZones'] = zones + [z]
        self.made_one(c, 'zone:%s' % z['id'], 'a landing zone facing %s at (%s)' % (z['direction'], ', '.join('%g' % v for v in z['location'])))

    def op_zone_set(self, c):
        entry = self.target(c['target'], c.get('was'))
        if entry.part != 'zone':
            raise PatchError('%s is no landing zone' % entry.target, 'not-zone')
        z = dict(entry.record)
        for k, v in c['set'].items():
            if k not in self.ZONE_FIELDS:
                raise PatchError('%s is not a landing zone\'s to set (they are %s; move and rotate place it)' % (k, ', '.join(self.ZONE_FIELDS)),
                                 'bad-zone')
            if v is None: z.pop(k, None)
            else: z[k] = copy.deepcopy(v)
        z = self.zone_record(z, entry.target)
        zones = self.doc['landingZones']
        zones[entry.key] = z
        self.check_ticks(zones)
        self.say('%s set: %s' % (entry.target, ', '.join(sorted(c['set']))))

    def check_ticks(self, zones):
        """A mission level lands at one zone at most (the page's rule for the zones' mission ticks)."""
        seen = {}
        for z in zones:
            for level in spawns.zone_levels(z) if isinstance(z, dict) else []:
                if level in seen:
                    raise PatchError('the mission level %s would land at two zones (%s and %s): a level is ticked on one zone'
                                     % (level, seen[level], z.get('id')), 'zone-ticks')
                seen[level] = z.get('id')

    def zone_turn(self, z, degrees):
        """A zone turned by quarter turns: its direction (the game's StartDir, a quarter turn apart)."""
        if abs(degrees / 90 - round(degrees / 90)) > 1e-9:
            raise PatchError('a landing zone faces north, east, south or west: it turns by quarter turns only, not %g degrees' % degrees,
                             'zone-turn')
        k = spawns.DIRECTIONS.index(z['direction'])
        z['direction'] = spawns.DIRECTIONS[(k + int(round(degrees / 90))) % 4]

    # ---- missions ----------------------------------------------------------------------------------------------------
    def op_missions(self, c):
        """The missions the map serves (the Missions window's list): every one of the base map's (null), or a list of
        the base map's records ({record: n}) and added kinds ({kind, ship?}); `add` and `drop` change the list as it is."""
        if ('set' in c) == bool({'add', 'drop'} & set(c)):
            raise PatchError('missions takes set, or add and drop', 'usage')
        records = len(self.scene.s.get('missions') or []) if self.scene is not None else None
        now = self.doc.get('missions')
        if 'set' in c:
            listed = copy.deepcopy(c['set'])
        else:
            listed = copy.deepcopy(now) if isinstance(now, list) else (
                [dict(record=k) for k in range(records)] if records is not None else None)
            if listed is None:
                raise PatchError('the project serves every mission of its base map, and the map is not prepared here to list them: '
                                 'give the whole list (set)', 'no-export')
            for k in sorted(set(c.get('drop') or []), reverse=True):
                if not (isinstance(k, int) and 0 <= k < len(listed)):
                    raise PatchError('the missions list has %d entries: %s is none of them' % (len(listed), k), 'no-target')
                listed.pop(k)
            listed += copy.deepcopy(c.get('add') or [])
        if listed is not None:
            if records is None:
                raise PatchError('a mission entry names one of the base map\'s missions: the map is not prepared here to read them', 'no-export')
            council = self.scene.s.get('councilMissions') or {}
            wrong = [e for e in listed if not missions.valid_entry(e, records, council)]
            if wrong:
                raise PatchError('%s %s no entry the Build can write (one of the base map\'s %d missions as {record: n}, or an added '
                                 'kind as {kind} with a ship for a UFO kind: %s)' % (
                                     ', '.join(map(str, wrong[:3])), 'is' if len(wrong) == 1 else 'are', records,
                                     ', '.join(sorted([*missions.ADDED_KINDS, *council]))), 'bad-mission')
            keys = [repr(sorted(e.items())) for e in listed]
            if len(set(keys)) != len(keys):
                raise PatchError('a mission is listed twice', 'mission-twice')
        if listed is None: self.doc.pop('missions', None)        # (no list: every one of the base map's)
        else: self.doc['missions'] = listed
        self.say('missions: %s' % ('every one of the base map\'s' if listed is None else '%d entries' % len(listed)))
