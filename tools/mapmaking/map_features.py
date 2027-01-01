"""Inspect and change map-specific mission objects, marks and patch levels on a candidate."""
import math

from command_results import Result
from compiler_tables import tile_corner
from diagonal_edits import CORNERS
import game_scene
import map_runs
import map_ownership
import patch_ops
from patch_ops import PatchError, short
import projects
import workspace

HOLD = 'XComCapturePointVolume'
ACTORS = ('operative', 'dropIn', 'radar')
EXALT = ('CaptureAndHold', 'CovertOpsExtraction')


def exalt_levels(scene):
    levels = {d['stream']: d for kind, d in (scene.s.get('donors') or {}).items()
              if kind in EXALT and d.get('stream')}
    for name, info in (scene.s.get('streams') or {}).items():
        if info.get('kind') == 'mission' and any(o.get('kind') in ('operative', 'radar') or o.get('actorClass') == HOLD
                                              for o in info.get('missionObjects') or []):
            levels[name] = info
    return levels


def exalt_layout(scene, doc, level):
    """A kept EXALT stream takes priority over an added mission's donor (mission_edits.kept_streams)."""
    listed = doc.get('missions')
    for i, mission in enumerate(scene.s.get('missions') or []):
        if listed is not None and dict(record=i) not in listed:
            continue
        if (mission.get('kind') or mission.get('type')) in EXALT and level in (mission.get('streams') or []):
            return 'kept'
    for kind, donor in (scene.s.get('donors') or {}).items():
        if kind in EXALT and donor.get('stream') == level and dict(kind=kind) in (listed or []):
            return 'added'
    return None


def exalt_copies(doc, level):
    for obj in doc.get('added') or []:
        source = obj.get('from') or {}
        if obj.get('kind') in ('dropIn', 'radar') and source.get('level') == 'stream' and source.get('package') == level:
            yield obj


def patches(scene):
    return {name: info for name, info in (scene.s.get('streams') or {}).items() if info.get('kind') == 'lwr'}


def exalt_objects(info):
    landing = {a.get('path') for zone in info.get('landings') or [] for a in zone.get('actors') or []}
    return [o for o in info.get('missionObjects') or [] if o.get('group') != 'evac' and o.get('actor') not in landing]


def parts(info, patch):
    if patch:
        for obj in info.get('objects') or []:
            yield obj['actor'], 'ladder' if obj.get('actorClass') == 'XComLadder' else 'piece', obj
        for obj in info.get('rebuildSpheres') or []:
            yield obj['actor'], 'area', obj
    else:
        for obj in exalt_objects(info):
            if obj.get('actorClass') == HOLD and obj.get('box'):
                yield obj['actor'], 'hold', obj
            elif obj.get('kind') in ACTORS:
                yield obj['actor'], obj['kind'], obj


def targets(scene, patch):
    levels = patches(scene) if patch else exalt_levels(scene)
    for level, info in levels.items():
        seen = set()
        for actor, kind, obj in parts(info, patch):
            if actor in seen:
                continue
            seen.add(actor)
            yield 'stream:%s:%s' % (level, short(actor)), level, kind, obj


def features(args):
    import project_view
    import project_edits
    from stream_edits import array_sets
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    owner = map_ownership.classify(folder)
    doc, _, digest = map_ownership.saved_file(ws, folder.record()['id'])
    scene = game_scene.scene_of(ws, doc)
    view = project_view.View(doc, scene)
    r = Result('features', args.key)
    r.revision = doc['revision']
    r.data.update(copy=project_edits.copy_record(folder, owner, doc, digest), grid=scene.s['tileGrid'])
    if args.kind in (None, 'council'):
        r.data['council'] = {}
        for kind, mission in (scene.s.get('councilMissions') or {}).items():
            checked = dict(kind=kind) in (doc.get('missions') or [])
            r.data['council'][kind] = dict(mission, selected=checked, mode='replace')
            r.note('council', f"{mission['label']} from {mission['source']} ({kind}, "
                   f"{'selected' if checked else 'available'}). Install or export as Replace.")
        if args.kind == 'council' and not r.data['council']:
            r.note('council', 'No paired Council missions on this prepared layout.')
    if args.kind in (None, 'diagonal'):
        r.data['diagonal'] = dict(original=(scene.s.get('tactical') or {}).get('diagonalCover') or [],
                                  project=doc.get('diagonalCover'), corners=CORNERS)
        r.note('diagonal', '%d original marks, %d authored marks' % (len(r.data['diagonal']['original']),
                                                                     len((doc.get('diagonalCover') or {}).get('marks') or [])))
    for name, levels in [('patches', patches(scene)), ('exalt', exalt_levels(scene))]:
        if args.kind not in (None, name):
            continue
        patch = name == 'patches'
        rows = r.data[name] = {}
        for level, info in levels.items():
            # Donors can appear even when no base mission streams them. Keep the record index for duplicate labels.
            uses = [dict(record=i, label=m.get('label') or m.get('type'))
                    for i, m in enumerate(scene.s.get('missions') or []) if level in (m.get('streams') or [])]
            if patch:
                script = info.get('script') or {}
                rows[level] = dict(parts=[], switches=(doc.get('patches') or {}).get(level), whole=script.get('whole'),
                                   baseMissions=uses,
                                   changes=[dict(id=c.get('id'), action=c.get('action')) for c in script.get('changes') or []])
            else:
                copies = [dict(target='added:' + o['id'], record=o) for o in exalt_copies(doc, level)]
                rows[level] = dict(parts=[], baseMissions=uses, layout=exalt_layout(scene, doc, level), copies=copies,
                                   waves=info.get('waveSets'), arrays=sorted(array_sets(info)), landing=bool(info.get('landings')))
        for target, level, kind, obj in targets(scene, patch):
            key = view.base_target(obj['actor'], level, 'stream')
            rows[level]['parts'].append(dict(target=target, kind=kind, original={k: obj[k] for k in
                ('location', 'rotation', 'box', 'group', 'values', 'centre', 'radius') if k in obj}, edit=view.base_override(key)))
            r.note(kind, target)
        if not patch:
            r.data.update(cleanup=doc.get('exaltCleanup'), missions=doc.get('missions'), zones=doc.get('landingZones'))
    r.summary = 'The project and its base map. Use --json for all targets, values, switches and wave sets.'
    r.next = 'mapmaker patch apply --help'
    return r


def require(test, words):
    if not test:
        raise PatchError(words, 'feature')


def whole(values):
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and int(x) == x for x in values)


def corners(values):
    require(all(isinstance(v, list) and whole(v) and tuple(v) in CORNERS for v in values),
            'Each corner is a pair of signs, -1 or 1.')
    return sorted(set(tuple(v) for v in values))


class FeatureChanges:
    def feature_tile(self, c):
        import map_doc
        if self.scene is None:
            raise PatchError('Prepare the base map first.', 'no-export')
        tile = list(c['tile'])
        if len(tile) == 2:
            tile.append(0)
        dims = map_doc.Doc(self.doc, self.scene, None).dimensions
        require(whole(tile) and all(0 <= v < dims[k] for k, v in enumerate(tile)),
                'This feature needs a whole tile and level inside the grid.')
        return tuple(int(v) for v in tile)

    def op_diagonal(self, c):
        tile = self.feature_tile(c)
        corner = tile_corner(self.scene.s['tileGrid'])
        size = (96, 96, 64)
        at = [x + (k + .5) * step for x, k, step in zip(corner, tile, size)]

        def cell(point):
            return tuple(math.floor((v-x) / step) for x, v, step in zip(corner, point, size))

        action = c.get('action', 'set')
        require(action in ('remove', 'restore') or 'toward' in c, 'Use toward to set, or remove or restore.')
        require(action == 'set' or 'low' not in c, 'low needs toward.')
        rec = self.doc.get('diagonalCover') or {}
        kept, removed = [], [p for p in rec.get('removed', []) if cell(p) != tile]
        for mark in rec.get('marks', []):
            if cell(mark.get('at') or mark.get('from') or []) != tile:
                kept.append(mark)
            elif mark.get('from') and cell(mark['from']) != tile:
                removed.append(mark['from'])
        if action == 'set':
            toward, low = corners(c['toward']), corners(c.get('low', []))
            require(set(low) <= set(toward), 'A low corner must also be listed in toward.')
            kept.append(dict(at=at, toward=[list(v) for v in toward], low=[list(v) for v in low]))
        elif action == 'remove' and any(tuple(row['tile']) == tile for row in
                                        (self.scene.s.get('tactical') or {}).get('diagonalCover') or []):
            removed.append(at)
        self.doc['diagonalCover'] = dict(rec, marks=kept, removed=removed)
        self.say('Diagonal cover %s at %s' % (action, tile))

    def level_target(self, c, patch=False):
        if self.scene is None:
            raise PatchError('Prepare the base map first.', 'no-export')
        hits = [r for r in targets(self.scene, patch) if r[0] == c['target']]
        require(len(hits) == 1, 'Choose one target from mapmaker features for this type of edit.')
        _, level, kind, obj = hits[0]
        return level, kind, obj

    def edit_record(self, level, obj):
        view = self.view()
        key = view.base_target(obj['actor'], level, 'stream')
        return view.base_override(key) or dict(target=key)

    def store_record(self, record, **fields):
        rows = self.doc.setdefault('overrides', [])
        if record in rows:
            rows.remove(record)
        if fields:
            rows.append(dict(target=record['target'], **fields))
        patch_ops.sort_records(self.doc)

    def op_patch_level(self, c):
        if self.scene is None:
            raise PatchError('Prepare the base map first.', 'no-export')
        level = c['level']
        info = patches(self.scene).get(level)
        require(info is not None, 'Unknown Long War level. See mapmaker features <key> patches.')
        require(set(c) & {'enabled', 'script', 'skip'}, 'Give enabled, script or skip.')
        levels = self.doc.get('patches') or {}
        edit = dict(levels.get(level) or {})
        for field, key, value in [('enabled', 'off', True), ('script', 'script', False)]:
            if field in c:
                if c[field]:
                    edit.pop(key, None)
                else:
                    edit[key] = value
        if 'skip' in c:
            script = info.get('script') or {}
            known = {o['id'] for o in script.get('changes') or []}
            require(not c['skip'] or (not script.get('whole') and all(isinstance(v, str) and v in known for v in c['skip'])),
                    'Use listed change IDs. A whole script only supports switching the script.')
            if c['skip']:
                edit['skip'] = c['skip']
            else:
                edit.pop('skip', None)
        if edit:
            why = projects.patch_problem(level, edit)
            require(not why, why)
            levels[level] = edit
        else:
            levels.pop(level, None)
        self.doc['patches'] = levels
        self.say('Patch level %s now uses %s' % (level, edit or 'the original settings'))

    def op_patch_part(self, c):
        from change_ops import native, stepped
        level, kind, obj = self.level_target(c, True)
        record = self.edit_record(level, obj)
        if 'action' in c:
            require(c['action'] in ('delete', 'restore') and not set(c) & {'at', 'yaw', 'radius'},
                    'Use delete or restore alone.')
            self.store_record(record, **({'deleted': True} if c['action'] == 'delete' else {}))
        else:
            area = kind == 'area'
            require('at' in c or 'radius' in c or 'yaw' in c, 'Give a location, yaw or radius.')
            require(not ('yaw' in c if area else 'radius' in c), 'Only areas have a radius. Only pieces and ladders turn.')
            was = (record.get('area') or obj)['centre'] if area else record.get('location', obj['location'])
            delta = self.step_move([x-y for x, y in zip(c.get('at', was), was)], False, c['target'])
            to = [x+y for x, y in zip(was, delta)]
            if area:
                radius = (record.get('area') or obj)['radius']
                asked = c.get('radius', radius)
                reach = radius + stepped(asked-radius, self.changes.snap['across'])
                if abs(reach-asked) > 1e-6:
                    self.snapped.append('Area radius %g became %g' % (asked, reach))
                value = dict(centre=to, radius=reach)
                require(projects.valid_area(value), 'The area needs a positive reach up to %s.' % projects.AREA_RADIUS_MAX)
                self.store_record(record, area=value)
            else:
                turn = list(record.get('rotation') or obj.get('rotation') or [0, 0, 0])
                if 'yaw' in c:
                    turn[1] += native(self.step_turn(c['yaw'] - turn[1] * 360 / 65536, c['target']))
                self.store_record(record, location=to, rotation=turn)
        self.say('Edited ' + c['target'])

    def op_exalt_clear(self, c):
        if self.scene is None:
            raise PatchError('Prepare the base map first.', 'no-export')
        level = c['level']
        info = exalt_levels(self.scene).get(level)
        layout = exalt_layout(self.scene, self.doc, level)
        require(info and layout, 'Choose a selected EXALT level with layout kept or added in mapmaker features <key> exalt --json.')
        # A kept part needs a deletion. Unplacing a donor part or a hold's linked points takes out their edits.
        originals = list(parts(info, False))
        groups = {obj['group'] for _, kind, obj in originals if kind == 'hold' and obj.get('group')}
        actors = {actor for actor, _, _ in originals}
        affected = actors | {o['actor'] for o in exalt_objects(info) if o.get('group') in groups}
        view = self.view()
        targets = {a: view.base_target(a, level, 'stream') for a in affected}
        rows = self.doc.setdefault('overrides', [])
        for target in targets.values():
            record = view.base_override(target)
            if record is not None:
                rows.remove(record)
        if layout == 'kept':
            rows.extend(dict(target=targets[a], deleted=True) for a in actors)
        copies = list(exalt_copies(self.doc, level))
        for copy in copies:
            self.delete_item(('added', copy['actor']), False)
        patch_ops.sort_records(self.doc)
        self.say('Cleared the %s EXALT layout in %s and removed %d copies.' % (layout, level, len(copies)))

    def op_exalt_copy(self, c):
        from stream_edits import array_sets
        level, kind, obj = self.level_target(c)
        info = exalt_levels(self.scene)[level]
        require(kind in ('dropIn', 'radar'), 'Copy a reinforcement point or radar array from features.')
        tile = self.feature_tile(c)
        origin = self.scene.origin
        bottom = origin[2] + tile[2] * 64
        floor = c.get('floor', bottom)
        require(bottom <= floor < bottom + 64, 'The surface must be inside the chosen level.')
        at = [origin[k] + tile[k] * 96 + 48 for k in range(2)] + [floor + (48 if kind == 'dropIn' else 0)]
        if kind == 'dropIn':
            stage = c.get('stage') or {}
            require(set(stage) == {'system', 'set'} and type(stage['set']) is int and
                    any(all(w.get(k) == v for k, v in stage.items()) for w in info.get('waveSets') or []),
                    'Choose a listed wave system and set for this level.')
            fields = dict(stage=stage)
        else:
            require(type(c.get('array')) is int and c['array'] in array_sets(info),
                    'Choose a listed extraction array number for this level.')
            fields = dict(values=dict(array=c['array']))
        row = dict(id=self.new_id(), actor=self.copy_actor(obj['actor']), kind=kind, location=at,
                   rotation=[int(v) for v in obj.get('rotation') or [0, 0, 0]], **fields)
        row['from'] = dict(package=level, level='stream', actor=obj['actor'])
        self.insert_added(row)
        self.made_one(c, 'added:' + row['id'], 'Placed %s in %s' % (kind, level))

    def op_exalt(self, c):
        from stream_edits import TURNS_RANGE, array_sets
        level, kind, obj = self.level_target(c)
        info = exalt_levels(self.scene)[level]
        members = [o for o in exalt_objects(info) if o.get('group') == obj.get('group')] if obj.get('group') else [obj]
        if 'reset' in c:
            require(c['reset'] and not set(c) & {'size', 'floor', 'values'}, 'Use reset true alone.')
            for other in members:
                self.store_record(self.edit_record(level, other))
            self.say('Restored ' + c['target'])
            return
        tile = self.feature_tile(c)
        origin = self.scene.origin
        x, y = [origin[k] + tile[k] * 96 for k in range(2)]
        floor = c.get('floor', origin[2] + tile[2] * 64)
        require(origin[2] + tile[2]*64 <= floor < origin[2] + (tile[2]+1)*64,
                'The specified floor must lie on the requested level.')
        rec = self.edit_record(level, obj)
        values = c.get('values', {})
        if kind == 'hold':
            n = values.get('turnsToCapture', 2)
            require(set(values) <= {'turnsToCapture'} and type(n) is int and TURNS_RANGE[0] <= n <= TURNS_RANGE[1],
                    'Hold areas accept turnsToCapture from 1 to 9. Their sequence stays with the mission.')
        elif kind == 'radar':
            n = values.get('array')
            require(not values or (set(values) == {'array'} and type(n) is int and n in array_sets(info)),
                    'Use an array number from the extraction wave sets.')
        else:
            require(not values, 'Only hold areas and extraction arrays have editable values.')
        kept = dict(rec.get('values') or {}, **values)
        fields = dict(values=kept) if kept else {}
        if kind == 'hold':
            self.place_hold(c, level, obj, members, rec, tile, [x, y, floor], fields)
        else:
            require('size' not in c, 'Only a hold area takes a size.')
            to = [x+48, y+48, floor + (0 if kind == 'radar' else 48)]
            delta = [a-b for a, b in zip(to, obj['location'])]
            for other in members:
                item = self.edit_record(level, other)
                pose = [a+b for a, b in zip(other['location'], delta)]
                self.store_record(item, location=pose, rotation=item.get('rotation') or other.get('rotation') or [0, 0, 0],
                                  **(fields if other is obj else {}))
        self.say('Placed %s on tile %s' % (c['target'], tile))

    def place_hold(self, c, level, obj, members, rec, tile, lo, fields):
        import map_doc
        box = obj['box']
        width, depth = [round((b-a)/96) for a, b in zip(box['min'][:2], box['max'][:2])]
        size = c.get('size', [width, depth, 4])
        dims = map_doc.Doc(self.doc, self.scene, None).dimensions
        require(whole(size) and all(0 < v <= dims[k]-tile[k] for k, v in enumerate(size)),
                'A hold area occupies whole tiles and levels within the map.')
        high = [a+b*step for a, b, step in zip(lo, size, [96, 96, 64])]
        delta = [(lo[k]+high[k])/2 - round((box['min'][k]+box['max'][k])*2)/4 for k in range(2)]
        delta.append(lo[2] - round(box['min'][2]*2)/2)
        for other in members:
            if other is obj:
                continue
            pose = [a+b for a, b in zip(other['location'], delta)]
            if other.get('kind') == 'capturePoint':
                require(all(a-0.01 <= p <= b+0.01 for p, a, b in zip(pose, lo, high)),
                        'The new box would leave the capture point outside. Enlarge it.')
            self.store_record(self.edit_record(level, other), location=pose, rotation=other.get('rotation') or [0, 0, 0])
        self.store_record(rec, box=lo+high, **fields)

    def op_exalt_cleanup(self, c):
        record = self.doc.get('exaltCleanup') or dict(mode='game')
        if 'mode' in c:
            record['mode'] = c['mode']
        actors = record.setdefault('actors', {})
        for name, choice in c.get('actors', {}).items():
            if choice is None:
                actors.pop(name, None)
            else:
                actors[name] = choice
        require(projects.valid_cleanup(record), 'Use game or keep and full actor paths with keep or remove.')
        self.doc['exaltCleanup'] = record
        self.say('Updated EXALT cleanup')

    def op_durability(self, c):
        entry = self.target(c['target'], c.get('was'))
        if entry.kind == 'made model' and entry.durability is None:
            asset = (entry.model or {}).get('asset')
            require(False, 'The model %s stays whole in battle, as its asset says: set the asset to break first (mapmaker '
                    'asset set %s --breaks nothing, or --breaks wreck=<id>), then its durability.' % (asset, asset))
        require(entry.durability is not None, 'Choose a destructible prop, door, fracturing piece, made wall, slab or a '
                'model whose asset breaks.')
        value = c['value']
        if entry.part == 'base':
            self.set_override_field(entry.key, 'durability', None if value == 'default' else value)
        elif value == 'default':
            entry.record.pop('durability', None)
        else:
            entry.record['durability'] = value
        self.say('%s durability set to %s' % (entry.target, value))

    def op_damage(self, c):
        entry = self.target(c['target'], c.get('was'))
        state = c['state']
        require(state in ('damaged', 'destroyed', 'restore'), 'Use damaged, destroyed or restore.')
        if entry.part == 'added' and entry.kind == 'made model':
            # (a placed model built broken, stage B3: its wreck alone, or nothing, as its asset leaves it)
            require(state in ('destroyed', 'restore'), '%s is a placed model, built whole or broken: use destroyed or '
                    'restore (a model has no damaged look).' % entry.target)
            if state == 'destroyed':
                import model_assets
                problem = model_assets.broken_problem(self.assets, entry.record['generated'])
                require(problem is None, '%s: %s' % (entry.target, problem))
        else:
            require(entry.kind == 'piece' and entry.part in ('base', 'added'), 'Choose a base or added piece, or a placed model.')
        if entry.part == 'base':
            self.set_override_field(entry.key, 'state', None if state == 'restore' else state)
        elif state == 'restore':
            entry.record.pop('state', None)
        else:
            entry.record['state'] = state
        self.say('%s damage set to %s' % (entry.target, state))


def add_commands(commands):
    p = commands.leaf('features', features, 'Inspect paired Council missions, EXALT objectives and waves, diagonal cover and Long War patches',
                      description='Read one saved project and its prepared base. Use --json for original records, project edits, '
                      'zone assignments, wave sets and script change IDs. The council list gives each optional mission kind, '
                      'original map, level and selection. Use the missions operation and Replace. '
                      'Each EXALT and patch level lists the base map mission '
                      'records that use it (baseMissions), including records the project omits. Use these targets in patch apply. '
                      'EXALT layout is kept, added or null when unselected. Use exalt-clear on a selected level to start over.')
    p.add_argument('key')
    p.add_argument('kind', nargs='?', choices=('diagonal', 'patches', 'exalt', 'council'))
