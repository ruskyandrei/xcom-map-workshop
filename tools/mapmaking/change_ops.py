"""A change list's operations made on a candidate of a project's working copy (change_lists.py says the list's form,
project_edits.py runs it): each change in turn on one copy of the document, so a list is applied whole or not at all.

A change acts on what its target names now, as project_view.View resolves it, and as the editor acts on it:

- a copied assembly moves, turns and goes as one (patch_ops.linked), and so does one of the base map's own (the
  compiler's `assemblies`); a piece in a group moves and turns with its group only (target the group, or ungroup);
- a deleted thing leaves its groups, which are then pruned as the page prunes them; a breakable piece a cover block
  stands for does not leave the block standing alone unless the list says so;
- a new piece is made by the generator's own document helpers (map_doc.Doc) from a source resolved as a generator's
  is (piece_sources.Sources), its id and name checked against the document's before it is kept;
- a value is kept as given (to the document's 1/10,000 of a unit, a turn's 1/1,000 of a native unit), or in the list's
  snap steps taken on the amount moved or turned, each changed value said; a thing the game keeps per tile moves by
  whole tiles and levels, and an amount that is not is refused.

What a change can't do is a PatchError naming the change and the reason; nothing of the list is kept then. Nothing here
reads a file, asks a server or opens a page: what needs one (a piece's source, a page's paste) comes through the
callables an Edit is given.
"""
import copy
import json
import math
import re
import uuid

import paths
paths.use('editor', 'viewer')
from compiler_tables import valid_size  # noqa: E402
import piece_flags  # noqa: E402

import change_lists
from change_missions import MissionChanges
from map_features import FeatureChanges
from change_things import ThingChanges
from command_results import UNAVAILABLE, Stop
import map_doc
import patch_ops
from patch_ops import LEVEL as PL, PatchError, member_key, short, target_key
import project_view

NAMESPACE = uuid.UUID('9b8f3f2e-6a51-4c7e-8e0d-5b7f4d2a1c30')     # the ids a change list makes
PRECISION = patch_ops.PRECISION
TURN = 65536.0
SPAWN_KINDS = ('pod', 'meld', 'dropIn')     # the spawn points the game keeps per tile (a no-spawn volume is placed by its box)
SLACK = 1e-6


def tidy(old, new):
    """A coordinate as the document keeps it: to 1/10,000 unit, whole where the old one was whole and the new one is."""
    value = round(new, PRECISION) + 0.0
    return int(value) if isinstance(old, int) and value.is_integer() else value


def tidy_turn(value):
    """A rotator's unit as the document keeps it: to 1/1,000, made whole when within 1/1,000 of a whole number."""
    whole = round(value)
    return int(whole) if abs(value - whole) < 1e-3 else round(value, 3)


def native(degrees):
    return degrees * TURN / 360.0


def same_value(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b) <= SLACK
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same_value(x, y) for x, y in zip(a, b))
    return a == b


def stepped(value, step):
    """An amount in whole steps, as the page's snap_steps.js `stepped` (Math.round: halves up); a step of 0 keeps it."""
    return math.floor(value / step + 0.5) * step + 0 if step else value


class Edit(ThingChanges, MissionChanges, FeatureChanges):
    """A change list made on a candidate: `doc` (the candidate), `done` (what each change did, in words), `warnings`,
    `snapped` (each value a snap step changed), `refs` ({ref: the target it names now}) and `made` (the targets the
    list made). `scene`: the base map's export (game_scene.Scene, or None); `sources()`: a piece_sources.Sources for the
    map (asked only by a change that adds a piece); `scenes(map)`: another prepared map's export or None."""

    def __init__(self, document, changes, scene=None, sources=None, scenes=None, paste=None, assets=None):
        self.before = document
        self.assets = assets            # the workspace's models (model_assets.Assets), which `model` places
        self.doc = copy.deepcopy(document)
        self.changes, self.scene = changes, scene
        self.sources_of, self.scenes, self.paste_of = sources, scenes, paste
        self.done, self.warnings, self.snapped, self.refs, self.made = [], [], [], {}, []
        self.paint = []
        self.keep_cover = set()
        self.counter = 0
        self.where = ''
        self.assemblies = project_view.View(document, scene).assemblies if scene is not None else {}
        self.paired = self.cover_pairs(document)

    # ---- running the list ---------------------------------------------------------------------------------------------
    def run(self):
        for k, change in enumerate(self.changes.changes):
            self.where = 'changes[%d] %s' % (k, change['op'])
            try:
                getattr(self, 'op_' + change['op'].replace('-', '_'))(change)
            except PatchError as error:
                raise PatchError('%s: %s' % (self.where, error), error.code)
        self.where = 'the list'
        self.finish()
        return self

    def say(self, words):
        self.done.append('%s: %s' % (self.where, words))

    def warn(self, words):
        self.warnings.append('%s: %s' % (self.where, words))

    def view(self):
        view = project_view.View(self.doc, None, self.scenes, assets=self.assets)
        view.scene, view.origin, view.assemblies = self.scene, list(self.scene.origin) if self.scene else None, self.assemblies
        return view

    def target(self, text, was=None):
        """The one thing `text` names now (a ref: what an earlier change made), checked against `was`."""
        if text.startswith('ref:'):
            if text[4:] not in self.refs:
                raise PatchError('%s names no earlier change\'s ref' % text, 'no-target')
            text = self.refs[text[4:]]
        entry = self.view().resolve(text)
        if was:
            self.check_was(entry, was)
        return entry

    def check_was(self, entry, was):
        now = entry.as_dict(self.scene.origin if self.scene else None)
        for field, value in was.items():
            if field not in now and value is None:
                continue
            if field not in now or not same_value(now[field], value):
                raise PatchError('%s has %s %s now, not %s as the list expects: it changed since the list was written'
                                 % (entry.target, field, json.dumps(now.get(field)), json.dumps(value)), 'target-changed')

    def new_id(self):
        taken = {r.get('id') for r in self.doc.get('added') or []} | {g.get('id') for g in self.doc.get('groups') or [] if isinstance(g, dict)}
        while True:
            self.counter += 1
            made = str(uuid.uuid5(NAMESPACE, '%s:%s:%d' % (self.doc.get('id'), self.changes.operation, self.counter)))
            if made not in taken:
                return made

    # ---- steps -----------------------------------------------------------------------------------------------------
    def step_move(self, delta, per_tile, what):
        """A move in the list's snap steps (from where the thing stood); a thing kept per tile in whole tiles and levels,
        refused when the amount is not whole."""
        if per_tile:
            steps = change_lists.TILE_STEPS
            whole = [stepped(delta[0], steps['across']), stepped(delta[1], steps['across']), stepped(delta[2], steps['up'])]
            if self.changes.snap['across'] == 0 and not same_value(whole, delta):
                raise PatchError('%s is kept per tile by the game: it moves by whole tiles (96) across and levels (64) up, and '
                                 '(%s) is not (the nearest is (%s))' % (what, ', '.join('%g' % v for v in delta),
                                                                        ', '.join('%g' % v for v in whole)), 'per-tile')
            result = whole
        else:
            steps = self.changes.snap
            result = [stepped(delta[0], steps['across']), stepped(delta[1], steps['across']), stepped(delta[2], steps['up'])]
        if not same_value(result, delta):
            self.snapped.append('%s: %s moved by (%s) in place of (%s) (snap %s%s)' % (
                self.where, what, ', '.join('%g' % v for v in result), ', '.join('%g' % v for v in delta), self.changes.snap_name,
                ', whole tiles for a thing kept per tile' if per_tile else ''))
        return result

    def step_turn(self, degrees, what):
        step = self.changes.snap['turn']
        result = stepped(degrees, step)
        if not same_value(result, degrees):
            self.snapped.append('%s: %s turned %g degrees in place of %g (snap %s)' % (self.where, what, result, degrees, self.changes.snap_name))
        return result

    # ---- what moves with what ------------------------------------------------------------------------------------------
    def added_record(self, actor):
        return next(r for r in self.doc['added'] if r['actor'] == actor)

    def unit(self, entry):
        """What moves and turns as one with `entry`: [('added', actor) | ('base', target) | ('building', id) |
        ('stream', target)], the entry's own first."""
        if entry.part == 'added':
            return [('added', r['actor']) for r in sorted(patch_ops.linked(self.doc, entry.record), key=lambda r: r['actor'] != entry.key)]
        if entry.part == 'base':
            assembly = self.assemblies.get(entry.key['actor']) if entry.kind == 'piece' else None
            members = [entry.key['actor']] + [m for m in (assembly or {}).get('members') or [] if m != entry.key['actor']]
            return [('base', dict(entry.key, actor=m)) for m in members]
        if entry.part == 'stream':
            return [('stream', entry.key)]
        if entry.part in ('building', 'zone'):
            return [(entry.part, entry.key)]
        if entry.part == 'group':
            out, seen = [], set()
            for m in self.view().leaves(entry.key):
                if isinstance(m.get('added'), str):
                    found = [r for r in self.doc['added'] if r['actor'] == m['added']]
                    items = self.unit(self.view().added_entry(found[0])) if found else []
                elif isinstance(m.get('building'), str):
                    items = [('building', m['building'])]
                elif m.get('level') == 'stream':
                    items = [('stream', dict(m))]
                else:
                    items = [('base', dict(package=m.get('package'), level=m.get('level', 'base'), actor=m.get('actor')))]
                    if self.scene is not None:
                        try:
                            items = self.unit(self.view().resolve('base:%s' % short(m.get('actor'))))
                        except PatchError:
                            pass
                for item in items:
                    key = json.dumps(item, sort_keys=True)
                    if key not in seen:
                        seen.add(key)
                        out.append(item)
            return out
        raise PatchError('%s is a %s: it has no place to move or turn' % (entry.target, entry.part), 'not-movable')

    def per_tile(self, items):
        for kind, key in items:
            if kind == 'stream' and (project_view.mission_object(self.scene, key['package'], key['actor']) or {}).get('kind') in SPAWN_KINDS:
                return True
            if kind == 'added' and self.added_record(key).get('kind') in SPAWN_KINDS:
                return True
            if kind == 'base' and self.scene is not None and any(
                    short(sp.get('actor')) == short(key['actor']) and sp.get('kind') in SPAWN_KINDS for sp in self.scene.s.get('spawns') or []):
                return True
        return False

    def base_pose(self, target):
        """(the override record or None, location, rotation) of one of the base map's things as the project has it."""
        view = self.view()
        record = view.base_override(target)
        if record is not None and record.get('deleted'):
            raise PatchError('%s is deleted by the project: nothing of it moves' % short(target['actor']), 'deleted')
        thing = None
        if self.scene is not None and target.get('level', 'base') == 'base':
            try:
                thing = map_doc.base_thing(self.scene, target['actor'])
            except ValueError:
                thing = None
        elif self.scene is not None:
            thing = project_view.mission_object(self.scene, target.get('package'), target['actor'])
        location = (record or {}).get('location') or (thing or {}).get('location')
        rotation = (record or {}).get('rotation') or (thing or {}).get('rotation') or [0, 0, 0]
        if not (isinstance(location, list) and len(location) == 3):
            raise PatchError('%s has no place the project or the export gives' % short(target['actor']), 'no-place')
        return record, list(location), [tidy_turn(v) for v in rotation]

    def set_base_pose(self, target, location, rotation):
        """The editor's move of one of the base map's things: {target, location, rotation} with its other values kept."""
        record, _, _ = self.base_pose(target)
        overrides = self.doc.setdefault('overrides', [])
        new = dict(record or {}, target=copy.deepcopy((record or {}).get('target') or target), location=location, rotation=rotation)
        if record is not None:
            overrides[overrides.index(record)] = new
        else:
            overrides.append(new)
        patch_ops.sort_records(self.doc)

    def shift(self, items, delta):
        for kind, key in items:
            if kind == 'added':
                r = self.added_record(key)
                if r.get('kind') == 'noSpawn' and isinstance(r.get('box'), list):
                    r['box'] = [tidy(v, v + delta[k % 3]) for k, v in enumerate(r['box'])]
                    continue
                if not (isinstance(r.get('location'), list) and len(r['location']) == 3):
                    raise PatchError('%s has no place to move' % short(key), 'malformed')
                r['location'] = [tidy(o, o + d) if d else o for o, d in zip(r['location'], delta)]
            elif kind in ('base', 'stream'):
                volume = self.base_volume(key) if kind == 'base' else None
                if volume is not None:
                    self.shift_volume(key, volume, delta)
                    continue
                _, location, rotation = self.base_pose(key)
                self.set_base_pose(key, [tidy(o, o + d) if d else o for o, d in zip(location, delta)], rotation)
            elif kind == 'building':
                b = next(b for b in self.doc['buildings'] if b.get('id') == key)
                for floor in b.get('floors') or []:
                    floor['boxes'] = [[tidy(v, v + delta[k % 3]) for k, v in enumerate(box)] for box in floor.get('boxes') or []]
            elif kind == 'zone':
                z = self.doc['landingZones'][key]
                z['location'] = [tidy(o, o + d) if d else o for o, d in zip(z['location'], delta)]

    # ---- 7a: pieces -----------------------------------------------------------------------------------------------------
    def no_lone_member(self, entry):
        if entry.part in ('added', 'base', 'stream', 'building') and entry.outer:
            raise PatchError('%s is in group:%s, which the editor moves and turns as one: target the group, or ungroup it first'
                             % (entry.target, entry.outer), 'in-group')

    def op_move(self, c):
        entry = self.target(c['target'], c.get('was'))
        self.no_lone_member(entry)
        items = self.unit(entry)
        if 'by' in c:
            delta = list(c['by'])
        else:
            if not isinstance(entry.location, list):
                raise PatchError('%s has no place to move from: give by' % entry.target, 'no-place')
            delta = [t - o for t, o in zip(c['to'], entry.location)]
        delta = self.step_move(delta, self.per_tile(items), entry.target)
        if not any(delta):
            self.say('%s stays where it is' % entry.target)
            return
        self.shift(items, delta)
        self.say('%s moved by (%s)%s' % (entry.target, ', '.join('%g' % round(v, PRECISION) for v in delta),
                                         ' with %d more of its %s' % (len(items) - 1, 'group' if entry.part == 'group' else 'assembly')
                                         if len(items) > 1 else ''))

    def op_rotate(self, c):
        entry = self.target(c['target'], c.get('was'))
        self.no_lone_member(entry)
        if entry.rotation is None and entry.part not in ('group', 'building', 'zone'):
            raise PatchError('%s has no turn of its own' % entry.target, 'no-turn')
        current = project_view.degrees(entry.rotation) if entry.rotation is not None else 0.0
        turn = c['by'] if 'by' in c else c['yaw'] - current
        turn = self.step_turn(turn, entry.target)
        if not turn:
            self.say('%s keeps its turn' % entry.target)
            return
        items = self.unit(entry)
        about = c.get('about') or (self.middle(items) if entry.part in ('group', 'building') else entry.location)
        self.turn(items, turn, about)
        self.say('%s turned %g degrees%s' % (entry.target, turn, ' about (%s)' % ', '.join('%g' % v for v in about[:2]) if len(items) > 1 else ''))

    def middle(self, items):
        places = []
        for kind, key in items:
            if kind == 'added':
                places.append(self.added_record(key).get('location'))
            elif kind in ('base', 'stream'):
                places.append(self.base_pose(key)[1])
            elif kind == 'building':
                box = project_view.building_box(next(b for b in self.doc['buildings'] if b.get('id') == key))
                if box:
                    places.append([(box[0] + box[3]) / 2, (box[1] + box[4]) / 2, box[2]])
        places = [p for p in places if isinstance(p, list) and len(p) == 3]
        if not places:
            raise PatchError('the group has no member with a place to turn about: give about', 'no-place')
        return [(min(p[k] for p in places) + max(p[k] for p in places)) / 2 for k in range(3)]

    def turn(self, items, degrees, about):
        units = native(degrees)
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))

        def about_point(p):
            dx, dy = p[0] - about[0], p[1] - about[1]
            return [about[0] + dx * c - dy * s, about[1] + dx * s + dy * c, p[2]]
        if any(kind == 'building' for kind, _ in items) and abs(degrees / 90 - round(degrees / 90)) > 1e-9:
            raise PatchError('a building turns by quarter turns only (its floor boxes stand square to the grid), not %g degrees' % degrees,
                             'building-turn')
        for kind, key in items:
            if kind == 'added':
                r = self.added_record(key)
                if r.get('kind') == 'noSpawn':
                    raise PatchError('%s is a no-spawn volume: it is placed by its box, which does not turn' % short(key), 'no-turn')
                if len(items) > 1:
                    r['location'] = [tidy(o, n) for o, n in zip(r['location'], about_point(r['location']))]
                rot = list(r.get('rotation') or [0, 0, 0])
                r['rotation'] = [rot[0], tidy_turn(rot[1] + units), rot[2]]
            elif kind in ('base', 'stream'):
                if kind == 'base' and self.base_volume(key) is not None:
                    raise PatchError('%s is a no-spawn volume: it is placed by its box, which does not turn' % short(key['actor']), 'no-turn')
                _, location, rotation = self.base_pose(key)
                if len(items) > 1:
                    location = [tidy(o, n) for o, n in zip(location, about_point(location))]
                self.set_base_pose(key, location, [rotation[0], tidy_turn(rotation[1] + units), rotation[2]])
            elif kind == 'zone':
                self.zone_turn(self.doc['landingZones'][key], degrees)
            elif kind == 'building':
                b = next(b for b in self.doc['buildings'] if b.get('id') == key)
                for floor in b.get('floors') or []:
                    boxes = []
                    for box in floor.get('boxes') or []:
                        corners = [about_point([x, y, box[2]]) for x in (box[0], box[3]) for y in (box[1], box[4])]
                        boxes.append([tidy(box[0], min(p[0] for p in corners)), tidy(box[1], min(p[1] for p in corners)), box[2],
                                      tidy(box[3], max(p[0] for p in corners)), tidy(box[4], max(p[1] for p in corners)), box[5]])
                    floor['boxes'] = boxes

    def op_resize(self, c):
        entry = self.target(c['target'], c.get('was'))
        size = c['sizeBy']
        if size is not None and not valid_size(size):
            raise PatchError('sizeBy is three numbers, none zero (a negative one mirrors)', 'bad-size')
        size = [round(v, 6) + 0 for v in size] if size is not None else None
        if entry.part == 'added':
            r = entry.record
            if entry.kind == 'cover block':
                raise PatchError('%s is a cover block: it is sized by cover-set (its size across, its heights or its box)' % entry.target,
                                 'not-sizable')
            if r.get('kind') or r.get('template') or r.get('generated') or r.get('light') or not isinstance(r.get('from'), dict):
                raise PatchError('%s is a %s: only a copy of a piece is sized this way (%s)' % (
                    entry.target, entry.kind, 'a model by its scale: model-set' if (r.get('generated') or {}).get('kind') == 'model'
                    else 'a made piece by its numbers'), 'not-sizable')
            if size is None: r.pop('sizeBy', None)
            else: r['sizeBy'] = size
        elif entry.part == 'base' and entry.kind == 'piece':
            self.set_override_field(entry.key, 'sizeBy', size)
        else:
            raise PatchError('%s is a %s: only pieces are sized' % (entry.target, entry.kind), 'not-sizable')
        self.say('%s sized %s' % (entry.target, 'as its own' if size is None else 'by (%s)' % ', '.join('%g' % v for v in size)))

    def set_override_field(self, target, field, value):
        """One field of a base thing's override set (None: taken out); an override left with its target alone goes."""
        view = self.view()
        record = view.base_override(target)
        if record is not None and record.get('deleted'):
            raise PatchError('%s is deleted by the project' % short(target['actor']), 'deleted')
        overrides = self.doc.setdefault('overrides', [])
        new = dict(record or {}, target=copy.deepcopy((record or {}).get('target') or target))
        if value is None: new.pop(field, None)
        else: new[field] = value
        if record is not None:
            overrides.remove(record)
        if set(new) != {'target'}:
            overrides.append(new)
        patch_ops.sort_records(self.doc)

    def set_floor_listing(self, entry, enabled):
        """The cutaway request lives beside flags in the project, and is absent for automatic listing."""
        paths.use('bake')
        import buildings
        source = (entry.record.get('from') or {}) if entry.part == 'added' else {}
        cls = (entry.export or {}).get('actorClass') or patch_ops.actor_class(source.get('actor'))
        if entry.kind != 'piece' or entry.part not in ('base', 'added') or cls not in buildings.LISTED:
            raise PatchError('%s cannot be listed with a building floor' % entry.target, 'not-flaggable')
        if entry.part == 'base':
            self.set_override_field(entry.key, 'hidesWithFloor', True if enabled else None)
        elif enabled:
            entry.record['hidesWithFloor'] = True
        else:
            entry.record.pop('hidesWithFloor', None)
        self.say('%s floor listing %s' % (entry.target, 'requested' if enabled else 'automatic'))

    def op_flags(self, c):
        entry = self.target(c['target'], c.get('was'))
        flags = dict(c['flags'])
        roles = (*piece_flags.ROLES, 'hidesWithFloor')
        wrong = [k for k, v in flags.items() if k not in roles or (v is not None and not isinstance(v, bool))]
        if wrong:
            raise PatchError('flags are %s, each true, false or null: not %s' % (', '.join(roles), ', '.join(wrong)), 'bad-flags')
        if 'hidesWithFloor' in flags:
            self.set_floor_listing(entry, flags.pop('hidesWithFloor'))
            if not flags:
                return
        current = dict(entry.flags or {})
        for k, v in flags.items():
            if v is None: current.pop(k, None)
            else: current[k] = v
        value = current or None
        if entry.part == 'added':
            r = entry.record
            if r.get('template') is not None or r.get('kind'):
                raise PatchError('%s is a %s: flags are a piece\'s' % (entry.target, entry.kind), 'not-flaggable')
            if value is None: r.pop('flags', None)
            else: r['flags'] = value
        elif entry.part == 'base' and entry.kind == 'piece':
            self.set_override_field(entry.key, 'flags', value)
        else:
            raise PatchError('%s is a %s: flags are a piece\'s' % (entry.target, entry.kind), 'not-flaggable')
        self.say('%s flags %s' % (entry.target, json.dumps(value, sort_keys=True)))

    # ---- delete ---------------------------------------------------------------------------------------------------------
    def op_delete(self, c):
        entry = self.target(c['target'], c.get('was'))
        self.delete(entry, c.get('keepCover', False))

    def delete(self, entry, keep_cover=False):
        if entry.part == 'group':
            for item in self.unit(entry):
                self.delete_item(item, keep_cover)
            self.doc['groups'] = [g for g in self.doc.get('groups') or [] if not (isinstance(g, dict) and g.get('id') == entry.key)]
            self.prune({'group|' + entry.key})
            self.say('%s deleted with its members' % entry.target)
            return
        if entry.part == 'added':
            items = self.unit(entry)
        elif entry.part == 'base':
            items = [('base', entry.key)]
            if entry.kind == 'piece':
                assembly = self.assemblies.get(entry.key['actor'])
                if assembly and entry.key['actor'] in (assembly.get('core') or [assembly['pivot']]):
                    items = [('base', dict(entry.key, actor=m)) for m in assembly['members']]
        elif entry.part in ('building', 'stream'):
            items = [(entry.part, entry.key)]
        elif entry.part == 'zone':
            self.doc['landingZones'] = [z for k, z in enumerate(self.doc['landingZones']) if k != entry.key]
            self.say('%s deleted' % entry.target)
            return
        else:
            raise PatchError('%s is a %s: delete takes pieces, lights, effects, sounds, spawn points, groups and buildings'
                             % (entry.target, entry.kind), 'not-deletable')
        for item in items:
            self.delete_item(item, keep_cover)
        self.say('%s deleted%s' % (entry.target, ' with %d more of its assembly' % (len(items) - 1) if len(items) > 1 else ''))

    def delete_item(self, item, keep_cover):
        kind, key = item
        if kind == 'added':
            if not any(r['actor'] == key for r in self.doc['added']):
                return
            self.doc['added'] = [r for r in self.doc['added'] if r['actor'] != key]
            for r in self.doc['added']:
                if r.get('partner') == key:
                    r['partner'] = None
            self.prune({'added|' + key})
            if keep_cover:
                self.keep_cover.add(key)
        elif kind in ('base', 'stream'):
            view = self.view()
            record = view.base_override(key)
            overrides = self.doc.setdefault('overrides', [])
            if record is not None and record.get('deleted'):
                return
            if record is not None:
                kept = sorted(k for k in record if k != 'target')
                if kept:
                    self.warn('%s had an override (%s): a deletion keeps none of it' % (short(key['actor']), ', '.join(kept)))
                overrides.remove(record)
            overrides.append(dict(target=copy.deepcopy((record or {}).get('target') or key), deleted=True))
            patch_ops.sort_records(self.doc)
            self.prune({'orig|' + target_key(key)})
            if keep_cover:
                self.keep_cover.add(target_key(key))
        elif kind == 'building':
            self.doc['buildings'] = [b for b in self.doc.get('buildings') or [] if b.get('id') != key]
            self.prune({'building|' + key})

    def prune(self, keys):
        for gid, was, now in patch_ops.drop_members(self.doc, keys):
            self.say('group:%s %d members -> %s' % (gid, was, now if now is not None else 'ended'))

    # ---- add --------------------------------------------------------------------------------------------------------------
    def editing_doc(self, sources=True):
        """The generator's document helpers on the candidate; `sources`: the change resolves a piece or a look."""
        if self.scene is None:
            raise PatchError('adding a piece places it on the base map\'s grid: the map %s is not prepared in this workspace'
                             % (self.doc.get('source') or {}).get('map'), 'no-export')
        found = self.sources_of() if sources and self.sources_of else None
        if sources and found is None:
            raise PatchError('adding a piece resolves it: no server is at hand', 'no-server')
        return EditDoc(self, found)

    def op_add(self, c):
        made = self.add(c)
        self.say('%s added: %s' % (made[0], ', '.join(made[1:]) if len(made) > 1 else 'one piece'))

    def add(self, c, place=None):
        d = self.editing_doc()
        more = {k: c[k] for k in ('flags', 'state') if k in c}
        if 'flags' in more:
            wrong = [k for k, v in more['flags'].items() if k not in piece_flags.ROLES or not isinstance(v, bool)]
            if wrong:
                raise PatchError('flags are %s, each true or false: not %s' % (', '.join(piece_flags.ROLES), ', '.join(wrong)), 'bad-flags')
        if 'state' in more and more['state'] not in ('damaged', 'destroyed'):
            raise PatchError('state is damaged or destroyed', 'bad-state')
        if c.get('sizeBy') is not None:
            if not valid_size(c['sizeBy']):
                raise PatchError('sizeBy is three numbers, none zero', 'bad-size')
            more['extra'] = dict(sizeBy=[round(v, 6) + 0 for v in c['sizeBy']])
        try:
            source = d.sources.name(c['piece'], prefer=c['prefer']) if c.get('prefer') and ':' not in c['piece'] else d.sources.get(c['piece'])
        except Stop as stop:
            if stop.status == UNAVAILABLE:
                raise
            raise PatchError('the piece %s: %s' % (c['piece'], stop.message), stop.code or 'no-piece')
        if 'tile' in c:
            tile = c['tile']
            z = c.get('z', d.z(tile[2]) if len(tile) > 2 else None)
            actors = d.at_tile(source, tile[0], tile[1], z=z, deg=c.get('deg', 0), **more)
        else:
            if 'as' in c:
                place = place or self.place_of(self.target(c['as']))
            location, rotation = place if place is not None else (c['at'], None)
            deg = c['deg'] if 'deg' in c else (project_view.degrees(rotation) if rotation else 0)
            pitch, roll = (rotation[0] * 360 / TURN, rotation[2] * 360 / TURN) if rotation else (0, 0)
            actors = d.piece(source, location[0], location[1], location[2], deg=deg, pitch=pitch, roll=roll, **more)
        records = d.keep(actors)
        target = 'added:%s' % records[0]['id']
        if 'durability' in c:
            self.op_durability(dict(target=target, value=c['durability']))
        if c.get('ref'):
            self.refs[c['ref']] = target
        self.made.append(target)
        return [target] + ['added:%s' % r['id'] for r in records[1:]]

    def place_of(self, entry):
        if not (isinstance(entry.location, list) and len(entry.location) == 3):
            raise PatchError('%s has no place to take' % entry.target, 'no-place')
        return list(entry.location), list(entry.rotation or [0, 0, 0])

    def op_replace(self, c):
        entries = [self.target(t) for t in c['targets']]
        places = {}
        for k, part in enumerate(c['with']):
            if 'as' in part:
                # (the place of a thing being replaced is taken before it goes)
                hit = next((e for t, e in zip(c['targets'], entries) if part['as'] in (t, e.target)), None)
                places[k] = self.place_of(hit if hit is not None else self.target(part['as']))
        for e in entries:
            try:
                now = self.view().resolve(e.target)
            except PatchError:
                continue            # (gone already with an earlier one's assembly)
            if now.part == 'base' and now.status == 'deleted':
                continue
            self.delete(now, c.get('keepCover', False))
        made = []
        for k, part in enumerate(c['with']):
            made += self.add({key: v for key, v in part.items() if key != 'op'}, place=places.get(k))
        self.say('%s replaced by %s' % (', '.join(c['targets']), ', '.join(made)))

    # ---- groups -----------------------------------------------------------------------------------------------------------
    def member_of(self, entry):
        if entry.part == 'added':
            return dict(added=entry.key)
        if entry.part in ('base', 'stream'):
            return dict((entry.record or {}).get('target') or entry.key)
        if entry.part == 'building':
            return dict(building=entry.key)
        if entry.part == 'group':
            return dict(group=entry.key)
        raise PatchError('%s is a %s: no group holds one' % (entry.target, entry.kind), 'not-groupable')

    def op_group(self, c):
        entries = [self.target(t) for t in c['members']]
        members = [self.member_of(e) for e in entries]
        keys = [member_key(m) for m in members]
        if len(set(keys)) != len(keys):
            raise PatchError('a member is named twice', 'twice')
        if len(members) < 2:
            raise PatchError('a group holds two or more things', 'too-few')
        for e in entries:
            if e.part == 'base' and e.status == 'deleted':
                raise PatchError('%s is deleted by the project' % e.target, 'deleted')
        self.prune(set(keys))
        gid = self.new_id()
        group = patch_ops.tidy_group(dict(id=gid, locked=True, breakTogether=bool(c.get('together')), members=members))
        self.doc['groups'] = sorted((self.doc.get('groups') or []) + [group], key=lambda g: str(g.get('id')))
        target = 'group:%s' % gid
        if c.get('ref'):
            self.refs[c['ref']] = target
        self.made.append(target)
        self.say('%s made of %s%s' % (target, ', '.join(e.target for e in entries), ', breaking together' if c.get('together') else ''))

    def op_ungroup(self, c):
        entry = self.target(c['target'], c.get('was'))
        if entry.part != 'group':
            raise PatchError('%s is no group' % entry.target, 'not-group')
        groups = self.doc['groups']
        group = next(g for g in groups if g.get('id') == entry.key)
        parent = next((g for g in groups if isinstance(g, dict) and any(member_key(m) == 'group|' + entry.key for m in g.get('members') or [])), None)
        if parent is not None:
            parent['members'] = sorted([m for m in parent['members'] if member_key(m) != 'group|' + entry.key] + group['members'], key=member_key)
        self.doc['groups'] = patch_ops.prune_groups([g for g in groups if g is not group])
        self.say('%s ended%s' % (entry.target, ': its members are in group:%s' % parent['id'] if parent else ''))

    def op_pair_cover(self, c):
        block = self.target(c['block'])
        if block.part != 'added':
            raise PatchError('%s is no added cover block' % block.target, 'not-cover')
        names = []
        for t in c['pieces']:
            e = self.target(t)
            names.append(e.key if e.part == 'added' else 'base:%s' % e.key['actor'] if e.part == 'base' else None)
            if names[-1] is None:
                raise PatchError('%s is a %s: a cover block stands for pieces' % (e.target, e.kind), 'not-breakable')
        outcome = patch_ops.pair_cover(self.doc, block.key, names)
        self.doc = outcome.doc
        for line in outcome.done:
            self.say(line)
        for line in outcome.warnings:
            self.warn(line)

    # ---- the end of the list ------------------------------------------------------------------------------------------
    @staticmethod
    def cover_pairs(document):
        """{cover block actor: the keys of the breakable members of its break-together group}."""
        added = {r.get('actor'): r for r in document.get('added') or [] if isinstance(r, dict)}
        out = {}
        for g in document.get('groups') or []:
            if not (isinstance(g, dict) and g.get('breakTogether') and isinstance(g.get('members'), list)):
                continue
            keys = [member_key(m) for m in g['members']]
            blocks = [k[6:] for k in keys if k.startswith('added|') and ((added.get(k[6:]) or {}).get('template') or {}).get('kind') == 'cover']
            for b in blocks:
                out[b] = [k for k in keys if k != 'added|' + b]
        return out

    def finish(self):
        """What the whole list must leave sound: no cover block left standing for pieces the list took away, groups
        that hold what is there, unique ids and names, a serial past every name made."""
        now = self.cover_pairs(self.doc)
        actors = {r['actor'] for r in self.doc.get('added') or []}
        for block, keys in self.paired.items():
            if block not in actors or block in now:
                continue        # (deleted with them, or still breaking with a piece: paired again, or a piece left)
            gone = [k for k in keys if k.split('|', 1)[1] not in self.keep_cover]
            if not gone:
                continue
            raise PatchError('the cover block %s stood for %s, which the list takes away: it would stay as invisible cover where they '
                             'stood. Delete it too, pair it with what replaces them (pair-cover), or say keepCover on the delete'
                             % (short(block), ', '.join(short(k.split('|', 1)[1]) for k in gone)), 'cover-left')
        names = [r['actor'] for r in self.doc.get('added') or []]
        if len(set(names)) != len(names):
            raise PatchError('two added records would have one output name', 'name-twice')
        ids = [r.get('id') for r in self.doc.get('added') or [] if r.get('id')]
        if len(set(ids)) != len(ids):
            raise PatchError('two added records would have one id', 'id-twice')
        serials = [int(m.group(1)) for m in (re.search(r'_copy(\d+)$', n) for n in names) if m]
        made_serials = [s for s, n in zip(serials, names) if n not in {r['actor'] for r in self.before.get('added') or []}]
        if made_serials and max(made_serials) > (self.doc.get('nextSerial') or 0):
            self.doc['nextSerial'] = max(made_serials)
        held = {}
        for g in self.doc.get('groups') or []:
            if not (isinstance(g, dict) and isinstance(g.get('members'), list)):
                continue
            for m in g['members']:
                held.setdefault(member_key(m), []).append(g['id'])
                if isinstance(m, dict) and isinstance(m.get('added'), str) and m['added'] not in actors:
                    raise PatchError('group:%s would hold %s, which is not in the project' % (g['id'], short(m['added'])), 'group-member')
        twice = [k for k, gids in held.items() if len(gids) > 1]
        new_twice = [k for k in twice if k not in self.held_twice(self.before)]
        if new_twice:
            raise PatchError('%s would be in two groups' % ', '.join(new_twice[:4]), 'group-twice')

    @staticmethod
    def held_twice(document):
        held = {}
        for g in document.get('groups') or []:
            if isinstance(g, dict) and isinstance(g.get('members'), list):
                for m in g['members']:
                    held.setdefault(member_key(m), []).append(g.get('id'))
        return {k for k, v in held.items() if len(v) > 1}


class EditDoc(map_doc.Doc):
    """The generator's document helpers on the candidate: new records made as a generator makes them, their ids from
    the change list's operation (never one the document has) and their names from the project's counter (never one it
    has, whatever its counter says)."""

    def __init__(self, edit, sources):
        super().__init__(edit.doc, edit.scene, sources, assets=edit.assets)
        self.edit = edit
        self.taken = {r['actor'] for r in edit.doc.get('added') or []}
        self.serial = max([self.serial or 0] + [int(m.group(1)) for m in (re.search(r'_copy(\d+)$', a) for a in self.taken) if m])

    def _id(self):
        return self.edit.new_id()

    def _actor(self, base):
        while True:
            self.serial += 1
            name = '%s_copy%d' % (base, self.serial)
            if name not in self.taken:
                self.taken.add(name)
                return name

    def keep(self, actors):
        """The records made for `actors` put into the candidate in the page's order (by output name), the serial kept."""
        records = [r for r in self.added if r['actor'] in set(actors)]
        added = self.edit.doc['added']
        for r in records:
            k = next((k for k, o in enumerate(added) if str(o.get('actor')) > r['actor']), len(added))
            added.insert(k, r)
        self.edit.doc['nextSerial'] = max(self.edit.doc.get('nextSerial') or 0, self.serial)
        return records
