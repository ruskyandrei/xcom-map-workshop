"""The change list's operations on lights, effects and sounds, cover blocks, pieces made from numbers, buildings and
pasted prefabs (a mixin of change_ops.Edit). New records are made by the generator's own document helpers
(map_doc.Doc, through change_ops.EditDoc) and held to the compiler's own rules where it has one (light_edits' values,
ranges and verdicts, the compiler's cover recipes as map_doc.cover_problem reads them, made_edits' free form,
building_edits' shape), so an edit and a creation obey the same rules.

A prefab is pasted by the editor's page, which computes what a paste makes (its pieces' names and links, its groups,
its buildings): the Edit's `paste_of` (project_edits.scratch_paste) has the page paste it into a disposable copy of the
candidate and gives back the copy after the paste, and what it added is checked (every piece placed, the prefab's
buildings and group there, nothing else changed) before it is taken into the candidate.
"""
import contextlib
import copy
import math

import paths
paths.use('editor', 'viewer')
from building_edits import BUILDING_SHAPE, building_well_formed  # noqa: E402
from compiler import COVER_RECIPES  # noqa: E402
from light_edits import CONE_KEYS, LIGHT_KEYS, LIGHT_RECIPES, RECIPE_ACTOR, RECIPE_ROTATION, light_rule, light_value_problem, light_values  # noqa: E402
import made_edits  # noqa: E402
import made_materials  # noqa: E402

from command_results import UNAVAILABLE, Stop
import map_doc
from patch_ops import LEVEL as PL, PatchError, member_key, short
import project_view

# An effect's and a sound's values (the page's project.js EFFECT_VALUE_KEYS; follow is none or auto)
EFFECT_VALUE_KEYS = {'effect': ('scale', 'startsOn', 'parameters', 'follow'),
                     'sound': ('radiusMin', 'radiusMax', 'volume', 'pitch', 'startsOn')}
MADE_KINDS = {'fracWall': 'wall', 'fracSlab': 'slab', 'ground': 'ground'}
MADE_NUMBERS = ('x0', 'x1', 'y0', 'y1', 'z0', 'z1', 'tall', 'openings', 'holes', 'sides', 'mapping', 'shape', 'look', 'points', 'seed',
                'materials', 'fragments')


def made_problem(g):
    """Why a made piece's request is not one the compiler takes ('' where it is): its zones' materials by the record's
    rule (made_materials.py), then its numbers, as the compiler reads them (its faces' bases, no zones), by the free
    form's (made_edits.free_valid)."""
    zones = made_materials.problem(g)
    if zones:
        return 'its materials: %s' % zones[1]
    n = made_materials.stripped(g)[MADE_KINDS[g['kind']]]
    if not made_edits.free_valid(g['kind'], n, finite):
        return 'its numbers are not ones the compiler takes (some size each way, openings or holes inside it, a known look)'
    if 'fragments' in n:
        # (a wall's pieces against its look's: tools/bake/wall_fragments.py, which the compiler holds it to)
        import wall_fragments
        if g['kind'] != 'fracWall':
            return "fragments are a made wall's"
        try:
            wall_fragments.check(n['fragments'])
        except ValueError as error:
            return str(error)
    return ''
TURN = 65536
QUARTER = TURN // 4
COVER_LATEST = max(COVER_RECIPES)       # the recipe a new block is made from (a later version only adds kinds)


def finite(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def material_request(g):
    """Keep the piece's look and dimensions on its first material assignment. Match made_free.js freeRequest
    for tile-drawn pieces, using the compiler's extents and leaving the saved look unresolved."""
    import compiler_tables
    import frac_slab
    import ground
    import looks
    kind = g['kind']
    key, version = MADE_KINDS[kind], made_edits.FREE_VERSION[kind]
    n = dict(g[key])
    if g.get('version') != version:
        if (type(g.get('version')) is not int or g['version'] not in made_edits.GENERATED_VERSIONS[kind]
                or {'free', 'z0', 'z1'} & n.keys()):
            raise ValueError('Unrecognised made piece version or dimensions.')
        resolved = looks.resolved(g)[key]
        if kind == 'fracWall':
            storeys = n.get('storeys', 1)
            if type(storeys) is not int or not 1 <= storeys <= made_edits.MADE_MAX_STOREYS:
                raise ValueError('Invalid wall storey count.')
            z0, z1 = compiler_tables.stacked_heights(n)
            half = compiler_tables.wall_heights(n)[3]
            n.update(y0=-half, y1=half, tall='repeat')
        elif kind == 'fracSlab':
            recipe = frac_slab.look_of(resolved)
            z0, z1 = recipe['bottom'], recipe['top']
        elif n.get('shape') == 'patch':
            z1 = ground.PATCH_LIFT
            z0 = z1 - ground.look_of(resolved)['thickness']
        else:
            z0, z1 = 0, n.get('height')
        n.update(free=1, z0=z0, z1=z1)
        n.pop('storeys', None)
        n.pop('height', None)
    if n.get('plain') is True:
        del n['plain']
    return dict(g, version=version, **{key: n})


def material_change(piece, change):
    """A validated material operation on one saved map or prefab piece. Return the complete proposed request."""
    import piece_sources
    g = piece.get('generated') or {}
    key = MADE_KINDS.get(g.get('kind'))
    if not key or not isinstance(g.get(key), dict):
        raise ValueError('Choose a made wall, floor, roof or ground shape.')
    m, zone = change['material'], change['zone']
    if m is None and 'mapping' in change:
        raise ValueError('Clearing a material removes its mapping too.')
    if m is not None:
        g = material_request(g)
        if 'mapping' in change:
            m = dict(m if isinstance(m, dict) else {'game': m}, mapping=change['mapping'])
    out = piece_sources.zoned(g, {zone: m}, change['target'])
    problem = made_problem(out)
    if problem:
        raise ValueError(problem)
    return out


def light_problem(values, kind):
    """Why light values are not ones an edit may write, or None: the compiler's keys, value rules and ranges (a value
    out of range is refused here, where the Build would clamp it), cones a spot's only and the inner one inside the
    outer (the page's storableCone)."""
    for key in sorted(values):
        if key not in LIGHT_KEYS:
            return '%s is no light value (they are %s)' % (key, ', '.join(LIGHT_KEYS))
        if key in CONE_KEYS and kind != 'spot':
            return '%s is a spot light\'s; this is a %s light' % (key, kind)
        why = light_value_problem(key, values[key])
        if why:
            return why
    if kind == 'spot' and all(k in values for k in CONE_KEYS) and values['innerConeAngle'] > values['outerConeAngle']:
        return 'innerConeAngle is no more than outerConeAngle'
    return None


def yaw(degrees):
    return int(round(degrees * TURN / 360.0))


def whole(v):
    """A number as the page saves one: to 1/10,000, whole where it is whole."""
    v = round(float(v), 4) + 0.0
    return int(v) if v.is_integer() else v


def cover_version(version, kind):
    """The recipe version a block is saved with: its own while that version makes its kind (a blocker needs version 2),
    else the latest (the page's coverVersion)."""
    return version if version in COVER_RECIPES and kind in COVER_RECIPES[version]['heights'] else COVER_LATEST


def units_cover(cover, version):
    """A cover record in the units the editor writes ({type, size, heights}; a floor's {type, size}): a record in units
    as it is, one of whole tiles (or of the first form) in units, as the page writes it anew once it is sized; None
    when the compiler refuses it."""
    shape = project_view.cover_shape(cover, version)
    if shape is None:
        return None
    if 'size' in cover:
        return copy.deepcopy(cover)
    kind, size, heights = shape
    out = dict(type=kind, size=[whole(v) for v in size])
    if kind not in COVER_RECIPES[version]['flat']:
        out['heights'] = [whole(v) for v in heights]
    return out


class ThingChanges:
    """Lights, effects, sounds, made pieces, buildings and prefabs (a mixin of change_ops.Edit)."""

    # ---- lights -----------------------------------------------------------------------------------------------------
    def op_light(self, c):
        """A light from the editor's recipe, as the Add panel makes one where the map has none to copy."""
        kind = c.get('kind', 'point')
        if kind not in LIGHT_RECIPES:
            raise PatchError('a light made here is point or spot, not %r' % kind, 'bad-light')
        if kind == 'point' and ('pitch' in c or 'deg' in c):
            raise PatchError('a point light has no direction: pitch and deg are a spot\'s', 'bad-light')
        version = max(LIGHT_RECIPES[kind])
        values = dict(LIGHT_RECIPES[kind][version])
        values.update({k: copy.deepcopy(c[k]) for k in LIGHT_KEYS if k in c})
        problem = light_problem(values, kind)
        if problem:
            raise PatchError(problem, 'bad-light')
        d = self.editing_doc(sources=False)
        x, y, z = c['at']
        if kind == 'point':
            actor = d.light(x, y, z, values['color'], values['brightness'], values['radius'], values['falloffExponent'])
            record = d.keep([actor])[0]
            record['light'] = values
        else:
            rotation = list(RECIPE_ROTATION[kind])
            if 'pitch' in c or 'deg' in c:
                rotation = [yaw(c.get('pitch', -90)), yaw(c.get('deg', 0)), 0]
            actor = d._actor(PL + RECIPE_ACTOR[kind])
            d.added.append({'id': d._id(), 'actor': actor, 'template': {'kind': kind, 'version': version},
                            'location': [x, y, z], 'rotation': rotation, 'light': values})
            record = d.keep([actor])[0]
        self.made_one(c, 'added:%s' % record['id'], 'a %s light at (%s)' % (kind, ', '.join('%g' % v for v in c['at'])))

    def op_values(self, c):
        entry = self.target(c['target'], c.get('was'))
        values = c['values']
        if entry.kind == 'light':
            self.light_values(entry, values)
        elif entry.kind in ('effect', 'sound'):
            self.effect_values(entry, values)
        elif entry.kind.startswith('spawn'):
            self.spawn_values(entry, values)
        else:
            raise PatchError('%s is a %s: values are a light\'s, an effect\'s, a sound\'s or a spawn point\'s' % (entry.target, entry.kind),
                             'no-values')
        self.say('%s values %s' % (entry.target, ', '.join('%s %s' % (k, v) for k, v in sorted(values.items()))))

    def light_values(self, entry, values):
        if entry.part == 'added':
            kind = (entry.record.get('template') or {}).get('kind') or 'point'
            held = dict(entry.record.get('light') or {})
            own = {}
        elif entry.part == 'base':
            light = entry.export or {}
            why = light_rule(light)
            if why:
                raise PatchError('%s is view only in the editor: %s' % (entry.target, why), 'light-view-only')
            kind, own = light.get('kind'), light_values(light)
            held = dict((entry.record or {}).get('light') or {})
        else:
            raise PatchError('%s is no light of the project or the map' % entry.target, 'no-values')
        for k, v in values.items():
            if v is None:
                held.pop(k, None)
            elif entry.part == 'base' and own.get(k) == v:
                held.pop(k, None)       # (the map's own value: the editor keeps no override of it)
            else:
                held[k] = copy.deepcopy(v)
        problem = light_problem(dict(own, **held), kind)
        if problem:
            raise PatchError(problem, 'bad-light')
        if entry.part == 'added':
            if entry.record.get('template') and set(LIGHT_RECIPES.get(kind, {}).get(1, {})) - set(held):
                raise PatchError('a recipe light keeps every value of its recipe; give a value in place of null', 'bad-light')
            entry.record['light'] = held
        else:
            self.set_override_field(entry.key, 'light', held or None)

    def effect_values(self, entry, values):
        kind = entry.kind
        wrong = sorted(k for k in values if k not in EFFECT_VALUE_KEYS[kind])
        if wrong:
            raise PatchError('a %s\'s values are %s, not %s' % (kind, ', '.join(EFFECT_VALUE_KEYS[kind]), ', '.join(wrong)), 'bad-values')
        if values.get('follow') not in (None, 'none', 'auto'):
            raise PatchError('follow is none or auto', 'bad-values')
        if 'scale' in values and values['scale'] is not None and not (finite(values['scale']) and values['scale'] > 0):
            raise PatchError('scale is a number over 0', 'bad-values')
        if entry.part == 'added':
            held = dict(entry.record.get(kind) or {})
        elif entry.part == 'base':
            held = dict((entry.record or {}).get(kind) or {})
        else:
            raise PatchError('%s is no effect or sound of the project or the map' % entry.target, 'no-values')
        for k, v in values.items():
            if v is None: held.pop(k, None)
            else: held[k] = copy.deepcopy(v)
        if entry.part == 'added':
            if held: entry.record[kind] = held
            else: entry.record.pop(kind, None)
        else:
            self.set_override_field(entry.key, kind, held or None)

    # ---- effects, sounds ---------------------------------------------------------------------------------------------
    def op_effect(self, c):
        """A copy of one of a prepared map's effects or ambient sounds, made as a generator's d.effect makes it."""
        package, _, emitter = c['from'].partition(':')
        if not emitter:
            raise PatchError('from is <map>:<actor>, the effect or sound copied', 'usage')
        scene = self.scene if self.scene is not None and package.lower() == str(self.scene.map).lower() else \
            self.scenes(package) if self.scenes else None
        if scene is None:
            raise PatchError('the map %s is not prepared in this workspace: its effects and sounds can\'t be read' % package, 'no-export')
        found = [(kind, e) for key, kind in (('effects', 'effect'), ('sounds', 'sound'))
                 for e in scene.s.get(key) or [] if isinstance(e, dict) and short(e.get('actor')) == short(emitter)]
        if len(found) != 1:
            raise PatchError('%s has %s called %s' % (scene.map, 'no effect or sound' if not found else 'several things', short(emitter)),
                             'no-effect')
        kind, e = found[0]
        if 'scale' in c and kind != 'effect':
            raise PatchError('scale is an effect\'s; %s is a sound' % short(emitter), 'bad-values')
        if 'scale' in c and not (finite(c['scale']) and c['scale'] > 0):
            raise PatchError('scale is a number over 0', 'bad-values')
        d = self.editing_doc(sources=False)
        x, y, z = c['at']
        actor = d.effect(scene.map, short(e['actor']), x, y, z, deg=c.get('deg', 0), scale=c.get('scale'), kind=kind)
        record = d.keep([actor])[0]
        self.made_one(c, 'added:%s' % record['id'], 'a copy of %s\'s %s %s' % (scene.map, kind, short(e['actor'])))

    # ---- cover blocks -------------------------------------------------------------------------------------------------
    def op_cover(self, c):
        """A cover block, blocker or invisible floor made by the generator's d.cover, held to the compiler's rule."""
        kind, recipe = c['kind'], COVER_RECIPES[COVER_LATEST]
        if kind not in recipe['heights']:
            raise PatchError('a cover block\'s kind is %s, not %r' % (', '.join(sorted(recipe['heights'])), kind), 'bad-cover')
        if 'z' in c and 'tile' not in c:
            raise PatchError('z goes with tile: at gives its own height', 'usage')
        d = self.editing_doc(sources=False)
        if 'tile' in c:
            t = c['tile']
            x, y = d.x(t[0]), d.y(t[1])
            z = c['z'] if 'z' in c else d.z(t[2] if len(t) > 2 else 0)
        else:
            x, y, z = c['at']
        try:
            # (d.cover holds it to the compiler's rule: map_doc.cover_problem)
            actor = d.cover(kind, x, y, z, c['size'][0], c['size'][1], heights=c.get('heights'), deg=c.get('deg', 0),
                            tag=c.get('ref') or 'the block')
        except ValueError as error:
            raise PatchError(str(error), 'bad-cover')
        record = d.keep([actor])[0]
        self.made_one(c, 'added:%s' % record['id'], '%s, its corner at (%s)%s' % (
            project_view.cover_words(record['cover']), ', '.join('%g' % v for v in record['location']),
            ' turned %g degrees' % c['deg'] if c.get('deg') else ''))

    def op_cover_split(self, c):
        entry = self.target(c['target'], c.get('was'))
        r = entry.record if entry.part == 'added' and entry.kind == 'cover block' else None
        if not r or entry.outer or (r.get('cover') or {}).get('type') != 'block':
            raise PatchError('Select an ungrouped blocker to split.', 'not-blocker')
        version = r['template'].get('version')
        cover = units_cover(r['cover'], version)
        if not cover or c['axis'] not in ('x', 'y') or c.get('gap', 0) < 0:
            raise PatchError('Give a valid blocker, axis x or y and a nonnegative gap.', 'bad-cover')
        k = 'xy'.index(c['axis'])
        first = self.cover_side(0, c['at'], 'across', 'split')
        gap = self.cover_side(0, c.get('gap', 0), 'across', 'gap')
        second = copy.deepcopy(cover)
        second['size'][k] = cover['size'][k] - first - gap
        cover['size'][k] = first
        for segment in (cover, second):
            problem = map_doc.cover_problem(segment, version)
            if problem:
                raise PatchError(problem, 'bad-cover')
        pitch, turn, roll = r.get('rotation') or [0, 0, 0]
        if pitch or roll:
            raise PatchError('Only upright blockers can be split.', 'bad-cover')
        angle = turn * math.tau / TURN + k * math.pi / 2
        x, y, z = r['location']
        at = [x + (first + gap) * math.cos(angle), y + (first + gap) * math.sin(angle), z]
        other = dict(copy.deepcopy(r), id=self.new_id(), actor=self.copy_actor(r['actor'].rsplit('_copy', 1)[0]),
                     location=at, cover=second)
        r['cover'] = cover
        self.insert_added(other)
        self.made_one(c, 'added:' + other['id'], 'split from %s along %s' % (entry.target, c['axis']))

    def op_cover_set(self, c):
        """A cover block's numbers set as its handles and the piece panel set them (cover.js resizedCover, retyped):
        sizes across from its corner, heights about its floor, its kind, or its box in the world."""
        entry = self.target(c['target'], c.get('was'))
        r = entry.record if entry.part == 'added' else None
        if not (isinstance(r, dict) and entry.kind == 'cover block'):
            raise PatchError('%s is a %s: cover-set sets a cover block\'s numbers (inspect --kind cover lists them)' % (entry.target, entry.kind),
                             'not-cover')
        if not any(k in c for k in ('kind', 'size', 'heights', 'box')):
            raise PatchError('cover-set takes kind, size, heights or box', 'usage')
        if 'box' in c and ('size' in c or 'heights' in c):
            raise PatchError('box gives the block\'s size and heights: give it alone (with kind) or size and heights', 'usage')
        version = r['template'].get('version')
        if not (isinstance(version, int) and version in COVER_RECIPES):
            raise PatchError('%s is made from a cover recipe this editor doesn\'t know (version %r)' % (entry.target, version), 'cover-recipe')
        old = units_cover(r.get('cover'), version)
        if old is None:
            raise PatchError('%s holds cover numbers the compiler refuses: %s' % (entry.target, map_doc.cover_problem(r.get('cover'), version)),
                             'bad-cover')
        latest = COVER_RECIPES[COVER_LATEST]
        kind = c.get('kind', old['type'])
        if kind not in latest['heights']:
            raise PatchError('a cover block\'s kind is %s, not %r' % (', '.join(sorted(latest['heights'])), kind), 'bad-cover')
        flat = kind in latest['flat']
        if flat != (old['type'] in latest['flat']):
            raise PatchError('%s is %s: an invisible floor and a block are not made one from the other; delete it and add the '
                             'other (cover)' % (entry.target, project_view.cover_words(old)), 'bad-cover')
        if flat and 'heights' in c:
            raise PatchError('an invisible floor has no heights: its plate is the editor\'s, its top at its place', 'bad-cover')
        new = copy.deepcopy(old)
        new['type'] = kind
        if kind != old['type'] and not flat:
            # (a height on the old kind's tile steps moves to the new kind's: high's top 96 to low's 84; cover.js retyped)
            was, now, step = latest['heights'][old['type']], latest['heights'][kind], latest['heightStep']
            new['heights'] = [whole(v + now[k] - was[k]) if abs(math.fmod(v - was[k], step)) < 1e-6 else v
                              for k, v in enumerate(old['heights'])]
        location = list(r['location'])
        if 'box' in c:
            location = self.cover_box(entry, r, new, c['box'])
        else:
            if 'size' in c:
                new['size'] = [self.cover_side(new['size'][k], c['size'][k], 'across', '%s size %s' % (entry.target, 'xy'[k]))
                               for k in range(2)]
            if 'heights' in c:
                new['heights'] = [self.cover_side(new['heights'][k], c['heights'][k], 'up', '%s %s' % (entry.target, ('bottom', 'top')[k]))
                                  for k in range(2)]
        new_version = cover_version(version, kind)
        problem = map_doc.cover_problem(new, new_version)
        if problem:
            raise PatchError('%s would be %s: %s' % (entry.target, project_view.cover_words(new), problem), 'bad-cover')
        in_tiles = 'size' not in r['cover']
        r['cover'] = new
        if new_version != version:
            r['template'] = dict(r['template'], version=new_version)
        if location != list(r['location']):
            r['location'] = location
        self.say('%s now %s, its corner at (%s)%s' % (entry.target, project_view.cover_words(new), ', '.join('%g' % v for v in r['location']),
                                                     ' (written in units, as the editor writes a block it sized)' if in_tiles else ''))

    def cover_side(self, old, want, axis, what):
        """A side of a block moved from `old` toward `want` in the list's snap steps (across or up), as its handle is
        dragged; a value a step changed is said."""
        from change_ops import stepped
        step = self.changes.snap[axis]
        got = whole(old + stepped(want - old, step))
        if step and abs(got - want) > 1e-6:
            self.snapped.append('%s: %s %g in place of %g (snap %s)' % (self.where, what, got, want, self.changes.snap_name))
        return got

    def cover_box(self, entry, r, new, box):
        """A block's corner, size and heights from its box in the world (`new` takes the size and heights), for a block
        turned by whole quarter turns: each side moved in the snap steps from where it stood. Gives its corner."""
        from change_ops import tidy
        if not (len(box) == 6 and all(finite(v) for v in box) and all(box[k + 3] > box[k] for k in range(3))):
            raise PatchError('box is [x0, y0, z0, x1, y1, z1] in the world, each high side over its low one', 'bad-cover')
        rot = r.get('rotation') or [0, 0, 0]
        if rot[0] or rot[2] or abs(rot[1] / QUARTER - round(rot[1] / QUARTER)) > 1e-6:
            raise PatchError('%s is turned %g degrees: a box in the world is a block standing square to the grid; give its size (across '
                             'from its corner, in its own axes) and heights' % (entry.target, rot[1] * 360.0 / TURN), 'cover-turned')
        cos, sin = ((1, 0), (0, 1), (-1, 0), (0, -1))[int(round(rot[1] / QUARTER)) % 4]
        loc = r['location']
        us = [(x - loc[0]) * cos + (y - loc[1]) * sin for x in (box[0], box[3]) for y in (box[1], box[4])]
        vs = [-(x - loc[0]) * sin + (y - loc[1]) * cos for x in (box[0], box[3]) for y in (box[1], box[4])]
        words = ('x', 'y')
        lo = [self.cover_side(0, min(s), 'across', '%s low %s side' % (entry.target, words[k])) for k, s in enumerate((us, vs))]
        hi = [self.cover_side(new['size'][k], max(s), 'across', '%s high %s side' % (entry.target, words[k])) for k, s in enumerate((us, vs))]
        new['size'] = [whole(hi[k] - lo[k]) for k in range(2)]
        if 'heights' in new:
            new['heights'] = [self.cover_side(new['heights'][k], box[2 + 3 * k] - loc[2], 'up', '%s %s' % (entry.target, ('bottom', 'top')[k]))
                              for k in range(2)]
        else:
            plate = COVER_RECIPES[COVER_LATEST]['heights'][new['type']]
            if abs(box[2] - (loc[2] + plate[0])) > 1e-6 or abs(box[5] - (loc[2] + plate[1])) > 1e-6:
                raise PatchError('%s is an invisible floor: its plate is the editor\'s, from %g to %g; the box\'s heights are those (a move '
                                 'takes it up or down)' % (entry.target, loc[2] + plate[0], loc[2] + plate[1]), 'bad-cover')
        corner = [loc[0] + lo[0] * cos - lo[1] * sin, loc[1] + lo[0] * sin + lo[1] * cos]
        return [tidy(loc[0], corner[0]), tidy(loc[1], corner[1]), loc[2]]

    # ---- pieces made from numbers ----------------------------------------------------------------------------------
    def look_of(self, d, kind, words):
        try:
            return d.sources.look(kind, words)
        except Stop as stop:
            if stop.status == UNAVAILABLE:
                raise
            raise PatchError('the %s look %s: %s' % (kind, words, stop.message), stop.code or 'no-look')

    def op_wall(self, c):
        d = self.editing_doc()
        look = self.look_of(d, 'wall', c['look'])
        x, y, z = c['at']
        with self.made_refusal():
            actor = d.wall(look, x, y, z, c.get('deg', 0), c['length'], height=c.get('height', 256), openings=c.get('openings') or (),
                           thick=c.get('thick', 8), bottom=c.get('bottom', -16), sides=c.get('sides'), durability=c.get('durability'),
                           materials=self.zones_of(c), trims=c.get('trims'), fragments=c.get('fragments'))
        self.made_piece(c, d, actor)

    def op_slab(self, c):
        d = self.editing_doc()
        look = self.look_of(d, 'slab', c['look'])
        x, y, z = c['at']
        with self.made_refusal():
            actor = d.slab(look, x, y, z, c['size'][0], c['size'][1], holes=c.get('holes') or (), z0=c.get('z0', -2), z1=c.get('z1', 2),
                           durability=c.get('durability'), materials=self.zones_of(c))
        self.made_piece(c, d, actor)

    def op_ground(self, c):
        d = self.editing_doc()
        look = self.look_of(d, 'ground', c['look'])
        x, y, z = c['at']
        with self.made_refusal():
            actor = d.ground(look, c.get('shape', 'patch'), x, y, z, c['size'][0], c['size'][1], z0=c.get('z0', -5), z1=c.get('z1', 3),
                             deg=c.get('deg', 0), materials=self.zones_of(c))
        self.made_piece(c, d, actor)

    @staticmethod
    @contextlib.contextmanager
    def made_refusal():
        """A generator's refusal of a made piece's numbers or materials (a ValueError) as the list's."""
        try:
            yield
        except ValueError as error:
            raise PatchError(str(error), 'bad-made') from None

    @staticmethod
    def zones_of(c):
        """A made piece's `materials` field as the generators take it (piece_sources.zoned), its refusal a PatchError."""
        if c.get('materials') is not None and not isinstance(c['materials'], dict):
            raise PatchError('materials is {zone: a game material\'s path, or {asset, revision}}', 'bad-material')
        return c.get('materials')

    def op_shell(self, c):
        d = self.editing_doc()
        x, y, z = c['at']
        try:
            d.sources.get(c['donor'])          # (a donor the library can't give is said as the source's own refusal)
            actor = d.shell(c['donor'], copy.deepcopy(c['shell']), x, y, z, deg=c.get('deg', 0))
        except Stop as stop:
            if stop.status == UNAVAILABLE:
                raise
            raise PatchError('the donor %s: %s' % (c['donor'], stop.message), stop.code or 'no-piece')
        except ValueError as error:
            raise PatchError(str(error), 'shell-refused')
        self.made_piece(c, d, actor)

    def op_shell_collision(self, c):
        """Keep a made shape's drawing and identity. Check the complete shape as Doc.shell does on creation."""
        entry = self.target(c['target'], c.get('was'))
        g = entry.record.get('generated') if entry.part == 'added' else None
        if not isinstance(g, dict) or g.get('kind') != 'shell' or not isinstance(g.get('shell'), dict):
            raise PatchError('%s is not a made shape (shell)' % entry.target, 'not-shell')
        paths.use('shapes')
        import make
        candidate = dict(g, shell=dict(g['shell'], collision=copy.deepcopy(c['collision'])))
        report = make.check_record(dict(generated=candidate))
        if not report['ok']:
            raise PatchError('%s: %s' % (entry.target, '; '.join('%s: %s' % e for e in report['errors'])), 'shell-refused')
        entry.record['generated'] = candidate
        self.say('%s collision set (%d solids)' % (entry.target, report['solids']))

    def op_model(self, c):
        """A model of the workspace's assets, made and checked as a generator's d.model makes it."""
        d = self.editing_doc(sources=False)
        x, y, z = c['at']
        try:
            actor = d.model(c['asset'], x, y, z, deg=c.get('deg', 0), scale=c.get('scale'), flags=c.get('flags'),
                            durability=c.get('durability'), state=c.get('state'))
        except ValueError as error:
            raise PatchError(str(error), 'model-refused')
        record = d.keep([actor])[0]
        self.made_one(c, 'added:%s' % record['id'], 'the model %s' % c['asset'])

    def op_model_set(self, c):
        """A placed model's asset or scale, checked by the compiler's rule and against the workspace's assets."""
        entry = self.target(c['target'], c.get('was'))
        g = entry.record.get('generated') if entry.part == 'added' else None
        if not isinstance(g, dict) or g.get('kind') != 'model':
            raise PatchError('%s is a %s, not a placed model' % (entry.target, entry.kind), 'not-model')
        if 'asset' not in c and 'scale' not in c:
            raise PatchError('model-set changes the asset or the scale: give one', 'usage')
        if self.assets is None:
            raise PatchError('a model is checked against the workspace\'s assets, and none are at hand', 'no-assets')
        asset = c.get('asset', (g.get('model') or {}).get('asset'))
        scale = c['scale'] if 'scale' in c else g.get('scale')
        try:
            new = self.assets.request(asset, scale)
        except ValueError as error:
            raise PatchError('%s: the model is refused: %s' % (entry.target, error), 'model-refused')
        entry.record['generated'] = new
        words = []
        if 'asset' in c:
            words.append('the model %s (revision %d)' % (asset, new['model']['revision']))
        if 'scale' in c:
            words.append('scale %s' % (new.get('scale') or 'the asset\'s own'))
        self.say('%s: %s' % (entry.target, ', '.join(words)))

    def made_piece(self, c, d, actor):
        record = [r for r in d.added if r['actor'] == actor][0]
        g = record['generated']
        problem = made_problem(g) if g['kind'] in MADE_KINDS else ''
        if problem:
            raise PatchError('the made %s: %s' % (MADE_KINDS[g['kind']], problem), 'bad-made')
        record = d.keep([actor])[0]
        self.made_one(c, 'added:%s' % record['id'], 'a made %s' % (MADE_KINDS.get(g['kind']) or 'shape'))

    def made_numbers(self, entry):
        g = entry.record.get('generated') if entry.part == 'added' else None
        if not isinstance(g, dict) or g.get('kind') not in MADE_KINDS:
            raise PatchError('%s is a %s: made numbers are a made wall\'s, floor\'s or ground\'s%s' % (
                entry.target, entry.kind, ' (a model\'s asset and scale are set by model-set)' if (g or {}).get('kind') == 'model'
                else ''), 'not-made')
        numbers = g.get(MADE_KINDS[g['kind']])
        if not isinstance(numbers, dict) or numbers.get('free') != 1:
            raise PatchError('%s is a made %s of an older form, without free numbers: change its size once in the editor (the page '
                             'writes it anew in the free form), then change it here' % (entry.target, MADE_KINDS[g['kind']]), 'not-free')
        return g, numbers

    def op_made(self, c):
        entry = self.target(c['target'], c.get('was'))
        g, numbers = self.made_numbers(entry)
        changed = copy.deepcopy(numbers)
        for key, value in c['set'].items():
            if key not in MADE_NUMBERS:
                raise PatchError('%s is not a made piece\'s number (they are %s)' % (key, ', '.join(MADE_NUMBERS)), 'bad-made')
            if value is None: changed.pop(key, None)
            else: changed[key] = copy.deepcopy(value)
        part = None
        if g['kind'] == 'ground' and 'look' in c['set'] and changed.get('look'):
            changed.pop('plain', None)
            if isinstance(changed['look'], str) and changed['look'] not in made_edits.GROUND_LOOKS:
                d = self.editing_doc()
                look = self.look_of(d, 'ground', changed['look'])
                changed['look'] = dict(mesh=look['mesh'], material=look['material'], measure=1)
                part = look['parts'][0]
        self.set_made(entry, g, changed)
        if part is not None:
            entry.record['from'] = dict(package=part['package'], level='base', actor=part['actor'])
            entry.record['components'] = [part['component']]
        self.say('%s numbers %s set' % (entry.target, ', '.join(sorted(c['set']))))

    def set_made(self, entry, g, changed):
        problem = made_problem(dict(g, **{MADE_KINDS[g['kind']]: changed}))
        if problem:
            raise PatchError('%s: %s' % (entry.target, problem), 'bad-made')
        g[MADE_KINDS[g['kind']]] = changed

    def op_paint(self, c):
        """Resolve the same target and preconditions as other made edits before appending a local stroke."""
        import paint_ops
        target = c.get('target') or ', '.join(c['targets'])
        try:
            if 'palette' in c and ('targets' in c or target == 'starter:ground'):
                raise ValueError('Assign a palette on one added piece at a time.')
            if 'chart' in c and ('targets' in c or target == 'starter:ground'):
                raise ValueError('Choose one shell and its chart.')
            if 'targets' in c:
                entries = [self.target(t, c.get('was')) for t in c['targets']]
                if any(e.part != 'added' for e in entries) or 'assign' in c:
                    raise PatchError('Across a selection use added ground pieces only.', 'bad-paint')
                updates = paint_ops.apply_group([e.record for e in entries], c['stroke'], self.changes.snap_name)
                for entry, update in zip(entries, updates):
                    self.paint_update(entry.target, update)
                return
            if target == 'starter:ground':
                import starter_paint_ops
                if c.get('was'):
                    now = starter_paint_ops.inspect(self.doc, self.scene)
                    if any(now.get(k) != v for k, v in c['was'].items()):
                        raise PatchError('The starter ground changed since inspection.', 'target-changed')
                update = starter_paint_ops.apply(self.doc, self.scene, c['stroke'], self.changes.snap_name,
                                                 assign=c.get('assign', False))
            else:
                entry = self.target(target, c.get('was'))
                if entry.part != 'added' or 'assign' in c:
                    raise PatchError('Use an added patch for paint or starter:ground for assignment.', 'bad-paint')
                target = entry.target
                update = paint_ops.apply(entry.record, c['stroke'], self.changes.snap_name, chart=c.get('chart'),
                                         palette=c.get('palette'), assets=self.assets)
        except PatchError:
            raise
        except ValueError as error:
            raise PatchError('%s: %s' % (target, error), 'bad-paint') from None
        self.paint_update(target, update)

    def paint_update(self, target, update):
        self.paint.append(dict(target=target, **update))
        if update.get('skipped'):
            self.warn('%s skipped %d missing or inactive block(s). See data.paint for their locations and reasons.'
                      % (target, len(update['skipped'])))
        if update['upgrade']:
            self.say('%s keeps its dimensions in free-form ground version 5' % target)
        if update['snapped']:
            self.snapped.append('%s: %d values stepped (%s). See data.paint for the resolved stroke.'
                                % (self.where, update['snapped'], self.changes.snap_name))
        self.say('%s top %s, %s stroke(s), affected bounds %s' %
                 (target, update['op'], update['cost']['strokes'], update['bounds']))

    def op_material(self, c):
        """Set a material or restore the look's own on one zone or both wall faces."""
        entry = self.target(c['target'], c.get('was'))
        if entry.part != 'added':
            raise PatchError('%s is not an added piece' % entry.target, 'not-made')
        zone = '%s.surface' % c['zone'] if c['zone'] in ('A', 'B') else c['zone']
        m = c['material']
        try:
            entry.record['generated'] = material_change(entry.record, c)
        except ValueError as error:
            raise PatchError(str(error), 'bad-material') from None
        what = ('the material %s (revision %d)' % (m['asset'], m['revision']) if isinstance(m, dict) else m)
        self.say('%s %s %s' % (entry.target, zone, 'names %s' % what if m else 'names no material'))

    def op_apply_look(self, c):
        """A saved look given to made walls (look_commands.given: saved_looks.applied, the editor's one rule); a wall
        whose base look changes becomes a copy of the new base look's donor, as the editor makes it again."""
        import look_commands
        if self.assets is None:
            raise PatchError('a saved look is read from the workspace\'s assets, and none are at hand', 'no-assets')
        try:
            look = look_commands.saved(self.assets.store, c['look'])
        except ValueError as error:
            raise PatchError(str(error), 'no-look') from None
        d = self.editing_doc()
        base = self.look_of(d, 'wall', look['mesh'])
        part = d.sources.get(base['donor'])['parts'][0]
        for target in c['targets']:
            entry = self.target(target)
            g, _ = self.made_numbers(entry)
            if g['kind'] != 'fracWall':
                raise PatchError('%s is a made %s: a saved look is a wall\'s' % (entry.target, MADE_KINDS[g['kind']]), 'look-piece')
            notes = []
            try:
                out = look_commands.given(copy.deepcopy(g), look, entry.target, notes)
            except ValueError as error:
                raise PatchError(str(error), 'bad-look') from None
            self.set_made(entry, g, out['wall'])
            if (entry.record.get('from') or {}).get('actor') != part['actor']:
                entry.record['from'] = {'package': part['package'], 'level': 'base', 'actor': part['actor']}
                entry.record['components'] = [part['component']]
            for _, words in notes:
                self.say(words)
            self.say('%s now in the look %s (revision %d)' % (entry.target, look['id'], look['revision']))

    def op_trims(self, c):
        """What a made wall's face's trims are apart from what it shows (stage M3b; the record's rule:
        made_materials.set_trims): 'none', a side of its own look ('A', 'B'), {look, side} of another look (its mesh,
        or a look's name or words), or null (those of what the face shows)."""
        entry = self.target(c['target'], c.get('was'))
        g, numbers = self.made_numbers(entry)
        if g['kind'] != 'fracWall':
            raise PatchError('%s is no made wall: only a wall\'s faces have trims' % entry.target, 'not-wall')
        value = c.get('trims')
        if isinstance(value, dict) and 'look' in value:
            look = value['look']
            if not (isinstance(look, str) and '.' in look and ' ' not in look):
                look = self.look_of(self.editing_doc(), 'wall', look)['mesh']
            own = (numbers.get('look') or {}).get('mesh') if isinstance(numbers.get('look'), dict) else None
            value = value.get('side') if look == own else {'look': {'mesh': look, 'measure': 1}, 'side': value.get('side')}
        try:
            out = made_materials.set_trims(g, c['face'], value)
        except made_materials.ZoneError as error:
            raise PatchError('%s: face %s\'s trims: %s' % (entry.target, c['face'], error), 'bad-trims') from None
        self.set_made(entry, g, out['wall'])
        words = ('as its look\'s' if value is None else 'none' if value == 'none' else 'side %s of its own look' % value
                 if isinstance(value, str) else 'side %s of %s' % (value['side'], value['look']['mesh']))
        self.say('%s face %s\'s trims %s' % (entry.target, c['face'], words))

    def op_opening(self, c):
        """An opening of a made wall (along it, up) or a hole of a made floor (across it) moved, or its edges set."""
        entry = self.target(c['target'], c.get('was'))
        g, numbers = self.made_numbers(entry)
        field, axes = {'fracWall': ('openings', 'xz'), 'fracSlab': ('holes', 'xy')}.get(g['kind'], (None, None))
        if field is None:
            raise PatchError('%s is made ground: it has no openings' % entry.target, 'not-made')
        held = [dict(o) for o in numbers.get(field) or []]
        k = c['index']
        if not (isinstance(k, int) or (finite(k) and k == int(k))) or not 0 <= int(k) < len(held):
            raise PatchError('%s has %d %s: %s is none of them' % (entry.target, len(held), field, k), 'no-opening')
        k = int(k)
        a, b = axes
        edges = ['%s0' % a, '%s1' % a, '%s0' % b, '%s1' % b]
        if 'to' in c:
            if set(c['to']) != set(edges) or not all(finite(c['to'][e]) for e in edges):
                raise PatchError('to is {%s}' % ', '.join(edges), 'usage')
            held[k] = dict(held[k], **c['to'])
        else:
            what = '%s %s[%d]' % (entry.target, field, k)
            # (along a wall is a step across the grid and up one up; a hole moves across both ways)
            if field == 'openings':
                along, _, up = self.step_move([c['by'][0], 0, c['by'][1]], False, what)
            else:
                along, up, _ = self.step_move([c['by'][0], c['by'][1], 0], False, what)
            held[k] = dict(held[k], **{edges[0]: held[k][edges[0]] + along, edges[1]: held[k][edges[1]] + along,
                                       edges[2]: held[k][edges[2]] + up, edges[3]: held[k][edges[3]] + up})
        self.set_made(entry, g, dict(numbers, **{field: held}))
        self.say('%s %s[%d] now %s' % (entry.target, field, k, ', '.join('%s %g' % (e, held[k][e]) for e in edges)))

    # ---- buildings --------------------------------------------------------------------------------------------------
    def building_record(self, c, bid, keep=None):
        b = dict(keep or {}, id=bid, name=c.get('name', (keep or {}).get('name', 'Building')),
                 kind=c.get('kind', (keep or {}).get('kind', 'building')),
                 floors=[{'boxes': [list(box) for box in floor]} for floor in c['floors']])
        if 'cursorFloors' in c:
            b['cursorFloors'] = c['cursorFloors']
        if not all(isinstance(f, list) for f in c['floors']) or not building_well_formed(b):
            raise PatchError('a building is %s' % BUILDING_SHAPE, 'bad-building')
        return b

    def op_building(self, c):
        b = self.building_record(c, self.new_id())
        self.doc['buildings'] = (self.doc.get('buildings') or []) + [b]
        self.made_one(c, 'building:%s' % b['id'], 'building %r of %d floor(s)' % (b['name'], len(b['floors'])))

    def op_floors(self, c):
        entry = self.target(c['target'], c.get('was'))
        if entry.part != 'building':
            raise PatchError('%s is no building of the project' % entry.target, 'not-building')
        if entry.record.get('replaces'):
            raise PatchError('%s stands for one of the map\'s own buildings: its boxes are its volumes\', changed in the editor\'s '
                             'Buildings view' % entry.target, 'map-building')
        new = self.building_record(c, entry.record['id'], keep=entry.record)
        entry.record['floors'] = new['floors']
        self.say('%s floors: %s' % (entry.target, '; '.join('%d box(es)' % len(f['boxes']) for f in new['floors'])))

    def op_merge_buildings(self, c):
        """Two of the project's buildings made one, as `mapmaker patch merge-buildings` makes them (patch_ops)."""
        import patch_ops
        keep, fold = self.target(c['keep']), self.target(c['fold'])
        if keep.part != 'building' or fold.part != 'building':
            raise PatchError('merge-buildings takes two of the project\'s buildings', 'not-building')
        outcome = patch_ops.merge_buildings(self.doc, keep.key, fold.key, c.get('name'))
        self.doc = outcome.doc
        for line in outcome.done:
            self.say(line)

    # ---- prefabs ----------------------------------------------------------------------------------------------------
    def op_paste(self, c):
        if self.scene is None:
            raise PatchError('a paste places a prefab on the base map\'s grid: the map is not prepared in this workspace', 'no-export')
        if self.paste_of is None:
            raise PatchError('a paste is the page\'s: no page is at hand', 'no-server')
        origin = self.scene.origin
        if 'tile' in c:
            t = c['tile']
            target = [origin[0] + 96 * t[0], origin[1] + 96 * t[1],
                      c['z'] if 'z' in c else origin[2] + 64 * (t[2] if len(t) > 2 else 0)]
        else:
            target = list(c['at'])
        asked = dict(prefab=c['prefab'], target=target, deg=c.get('deg', 0), corner=c.get('corner', True), tag=c.get('ref') or c['prefab'])
        before = self.doc
        pasted = self.paste_of(before, asked)
        done, after, prefab = pasted['done'], pasted['document'], pasted['prefab']
        if done['pasted'] != done['of'] or done['of'] != prefab['pieces']:
            raise PatchError('the page placed %d of the %d pieces of %s: a paste is whole or not made' % (done['pasted'], prefab['pieces'], prefab['name']),
                             'paste-left-out')
        had = {r['actor'] for r in before.get('added') or []}
        made = [r for r in after.get('added') or [] if r['actor'] not in had]
        if sorted(r['actor'] for r in made) != sorted(done['actors']):
            raise PatchError('the copy after the paste holds other new pieces than the page made', 'paste-other-pieces')
        old_groups = {g.get('id') for g in before.get('groups') or []}
        old_buildings = {b.get('id') for b in before.get('buildings') or []}
        groups = [g for g in after.get('groups') or [] if g.get('id') not in old_groups]
        buildings = [b for b in after.get('buildings') or [] if b.get('id') not in old_buildings]
        if len(buildings) != prefab['buildings']:
            raise PatchError('the paste of %s brought %d building(s); the prefab has %d' % (prefab['name'], len(buildings), prefab['buildings']),
                             'paste-buildings')
        mine = [g for g in groups if (g.get('prefab') or {}).get('id') == prefab['id']]
        held = {member_key(m) for g in groups for m in g.get('members') or []}
        missing = [short(r['actor']) for r in made if 'added|' + r['actor'] not in held] + \
            ['building %s' % b['id'] for b in buildings if 'building|' + b['id'] not in held]
        if len(mine) != 1 or missing:
            raise PatchError('the paste of %s did not leave one group of the prefab holding all it made%s' % (
                prefab['name'], ' (%s outside it)' % ', '.join(missing[:4]) if missing else ''), 'paste-group')
        # (only what the paste made is taken: the page's save writes the copy's other records as it tidies them, which
        # the candidate keeps as they were; a record the page wrote otherwise is said, so a paste that touched one shows)
        was = {r['actor']: r for r in before.get('added') or []}
        rewritten = ['%s (%s)' % (short(r['actor']), ', '.join(sorted(k for k in set(r) | set(was[r['actor']]) if r.get(k) != was[r['actor']].get(k))))
                     for r in after.get('added') or [] if r['actor'] in was and r != was[r['actor']]]
        if len(after.get('added') or []) - len(made) != len(was):
            raise PatchError('the page\'s save after the paste lost records of the project', 'paste-other-pieces')
        if rewritten:
            self.warn('the page\'s save after the paste wrote %d of the project\'s records otherwise (%s%s): the candidate keeps them as '
                      'they were' % (len(rewritten), '; '.join(rewritten[:4]), '; ...' if len(rewritten) > 4 else ''))
        ids = {r.get('id') for r in before.get('added') or []} | old_groups
        if any(r.get('id') in ids for r in made):
            raise PatchError('the page gave a pasted piece an id the project has', 'id-twice')
        added = self.doc.setdefault('added', [])
        for r in made:
            k = next((k for k, o in enumerate(added) if str(o.get('actor')) > r['actor']), len(added))
            added.insert(k, r)
        self.doc['groups'] = (self.doc.get('groups') or []) + groups
        if buildings:
            self.doc['buildings'] = (self.doc.get('buildings') or []) + buildings
        self.doc['nextSerial'] = max(self.doc.get('nextSerial') or 0, after.get('nextSerial') or 0)
        self.made_one(c, 'group:%s' % mine[0]['id'], '%s (revision %s) pasted at (%s) turned %g: %d piece(s), %d building(s)' % (
            prefab['name'], prefab.get('revision'), ', '.join('%g' % v for v in target), asked['deg'], len(made), len(buildings)))

    # ---- shared -----------------------------------------------------------------------------------------------------
    def made_one(self, c, target, words):
        if c.get('ref'):
            self.refs[c['ref']] = target
        self.made.append(target)
        self.say('%s: %s' % (target, words))
