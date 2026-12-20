"""A project's working copy read as things an agent can name: what `mapmaker inspect` lists and what a change list's
targets resolve to (change_lists.py says the targets' forms).

Each thing is an Entry: its target, what part of the document holds it, its kind in a word or two, its names (an added
record's id and output name; one of the base map's own things by its actor's name and its map; a piece's mesh and
archetype, a copy's those of the piece it copies when its map is prepared here, else the library name the map's
sources.json found it by; the generator's tag where a generation of this workspace kept one), where it stands (its
place, turn and tile; a building's or a no-spawn volume's box), its box in the world where it is known (a base piece's
from its mesh's bounds in the export, a copy's from its donor's when that map is prepared here, a cover block's and a
made piece's from their numbers; where none is, why), its group (the one holding it and the outermost), its assembly
(a copied assembly's link, the base map's assembly it is in), its flags, state and size, and for the base map's things
whether the project keeps, moves or deletes them.

Nothing here writes, reads a file or asks a server: a View is made from the document and the base map's export
(game_scene.Scene, or None when the map is not prepared here: then the base map's own things are not listed, and a
target naming one can't be resolved), and, given, the exports of the maps the copies come from (`scenes`), what the
map's sources.json says of a copied piece (`known`) and the generator's tags (`tags`).
"""
import math

from patch_ops import LEVEL as PL, PatchError, actor_class, kind_of, member_key, short, target_key
import game_scene
import piece_durability

TILE, STOREY = game_scene.TILE, game_scene.LEVEL
UNIT = 360.0 / 65536          # degrees a native rotator unit turns
BASE_KINDS = (('effects', 'effect'), ('sounds', 'sound'), ('flares', 'flare'), ('lights', 'light'))


def degrees(rotation):
    """A rotator's yaw in degrees from +x toward +y, to 1/1000 of a degree."""
    return round(rotation[1] * UNIT, 3) if isinstance(rotation, list) and len(rotation) == 3 else None


def archetype_of(o):
    """A placed object's archetype as the export names it (its package, group and name), or None when it has none."""
    name = o.get('archetype') if isinstance(o, dict) else None
    return name if isinstance(name, str) and name and name != 'None' else None


def mesh_path(scene, o):
    """A placed object's mesh by its whole name in the export (package, group and name), or None."""
    mesh = (scene.s.get('meshes') or {}).get(o.get('mesh')) if isinstance(o, dict) else None
    return mesh.get('name') if isinstance(mesh, dict) and isinstance(mesh.get('name'), str) else None


def slot_materials(scene, o):
    """The materials a placed object's sections show, slot by slot, by their whole names in the export: [{slot,
    material}] (material None where the export names none); [] for an object with no materials. The page's eyedropper
    takes the same (the section clicked is a slot of its mesh: zone_rows_wiring.js sectionAt)."""
    table = (scene.s.get('materials') or {}) if scene is not None else {}
    out = []
    for slot, key in enumerate((o.get('materials') or []) if isinstance(o, dict) else []):
        m = table.get(key) if isinstance(key, str) else None
        out.append(dict(slot=slot, material=m.get('name') if isinstance(m, dict) and isinstance(m.get('name'), str) else None))
    return out


def cover_shape(cover, version):
    """A cover record of a recipe version as the compiler reads it: (kind, [x, y] units, [z0, z1] about its floor), or
    None when the compiler refuses it (compiler.cover_shape; the first records, {width, length, height: 'high' | 'low'},
    as Compiler.cover_add takes them)."""
    import compiler
    if isinstance(cover, dict) and set(cover) == {'width', 'length', 'height'} and isinstance(cover['height'], str):
        cover = dict(width=cover['width'], length=cover['length'], type=cover['height'], height=1)
    known = isinstance(version, int) and not isinstance(version, bool) and version in compiler.COVER_RECIPES
    return compiler.cover_shape(cover, compiler.COVER_RECIPES[version]) if known else None


def cover_words(cover):
    """A cover record in words, as the page names one: "blocker (no cover) 288 x 16 units, -12 to 96 about its floor",
    "low cover 1 x 2 tiles, ...", "invisible floor 2 x 2 tiles"."""
    if not isinstance(cover, dict):
        return 'cover block of no form the compiler reads'
    kind = cover.get('type') or cover.get('height')
    size = cover.get('size') if isinstance(cover.get('size'), list) else [cover.get('width', 0) * TILE, cover.get('length', 0) * TILE] \
        if all(isinstance(cover.get(k), (int, float)) for k in ('width', 'length')) else None
    words = [{'block': 'blocker (no cover)', 'floor': 'invisible floor'}.get(kind, '%s cover' % kind)]
    if isinstance(size, list) and len(size) == 2 and all(isinstance(v, (int, float)) for v in size):
        tiles = all(v % TILE == 0 for v in size)
        words.append(' %g x %g %s' % tuple([v / TILE if tiles else v for v in size] + ['tiles' if tiles else 'units']))
    heights = cover.get('heights')
    if isinstance(heights, list) and len(heights) == 2 and all(isinstance(v, (int, float)) for v in heights):
        words.append(', %g to %g about its floor' % tuple(heights))
    return ''.join(words)


def turned_box(box, location, rotation, scale=(1, 1, 1)):
    """A box [x0, x1, y0, y1, z0, z1] about a pivot turned by the rotator's yaw and put at `location`: the world box
    [x0, y0, z0, x1, y1, z1]."""
    yaw = math.radians((rotation or [0, 0, 0])[1] * UNIT)
    c, s = math.cos(yaw), math.sin(yaw)
    xs, ys = [], []
    for a in box[0:2]:
        for b in box[2:4]:
            a2, b2 = a * scale[0], b * scale[1]
            xs.append(location[0] + a2 * c - b2 * s)
            ys.append(location[1] + a2 * s + b2 * c)
    z0, z1 = sorted((box[4] * scale[2], box[5] * scale[2]))
    return [round(v, 2) for v in (min(xs), min(ys), location[2] + z0, max(xs), max(ys), location[2] + z1)]


def mission_levels(scene):
    """Levels with their own mission targets. Prefer an existing stream to a donor of the same name."""
    if scene is None:
        return {}
    levels = {d['stream']: d for d in (scene.s.get('donors') or {}).values()
              if d.get('stream') and d.get('missionObjects')}
    levels.update({name: d for name, d in (scene.s.get('streams') or {}).items() if d.get('missionObjects')})
    return levels


def mission_object(scene, level, actor):
    info = mission_levels(scene).get(level) or {}
    return next((o for o in info.get('missionObjects') or [] if short(o.get('actor')) == short(actor)), None)


def zone_paths(g):
    """{zone: game material path} a made piece names on its zones (a material from pictures said as asset:<id>), or None."""
    import paths
    paths.use('viewer')
    import made_materials
    if not isinstance(g, dict) or made_materials.problem(g):
        return None
    out = {}
    for zone, entry in made_materials.named(g):
        m = entry.get('material') or {}
        out[zone] = made_materials.path_of(entry) or 'asset:%s' % m.get('asset')
    return out or None


def wall_body(g):
    """A made wall's trims and body apart from its faces (stage M3b), or None: {trims: {face: 'none', a letter (a side of
    its own look) or {look, side}}, fragments: 'smaller' or 'larger'}, each where it names one."""
    import paths
    paths.use('viewer')
    import made_materials
    if not isinstance(g, dict) or g.get('kind') != 'fracWall' or made_materials.problem(g):
        return None
    out = {}
    trims = made_materials.trims_of((g.get('wall') or {}).get('sides'))
    if trims:
        out['trims'] = trims
    if (g.get('wall') or {}).get('fragments') is not None:
        out['fragments'] = g['wall']['fragments']
    return out or None


def trims_words(value):
    return ('none' if value == 'none' else 'side %s of its look' % value if isinstance(value, str)
            else 'side %s of %s' % (value.get('side'), str((value.get('look') or {}).get('mesh')).split('.')[-1]))


class Entry:
    """One thing of the project (see the module's notes). `record` is the document's own record of it (an added
    record, an override, a group, a building, a zone, a mission entry), None for a base thing the project leaves as the
    map has it."""

    def __init__(self, target, part, kind, **more):
        self.target, self.part, self.kind = target, part, kind
        self.id = self.actor = self.name = self.location = self.rotation = self.box = None
        self.group = self.outer = self.assembly = self.status = None
        self.flags = self.state = self.size = self.cover = None
        self.durability = self.default_durability = None
        self.model = None           # a placed model's {asset, name, revision, scale, hitPoints, breaks?}
        self.materials = None       # a made piece's game materials by zone, {zone: path} (made_materials.py)
        self.body = None            # a made wall's trims and fragments apart from its faces (wall_body)
        self.mesh = self.mesh_path = self.archetype = self.tag = self.box_why = self.unprepared = None
        self.record, self.key, self.members, self.export = None, None, None, None
        for k, v in more.items():
            setattr(self, k, v)

    def read_durability(self, piece):
        """Resolve the game's default independently of the saved override. Without a prepared donor we can
        recognise a copy's class by its source actor, but can't tell its HP."""
        record = self.record or {}
        generated = record.get('generated')
        if piece is None and not generated:
            source = record.get('from') or {}
            if not piece_durability.supports_durability_class(actor_class(source.get('actor'))):
                return
        elif not piece_durability.supports_durability(piece, generated):
            return
        self.durability = record.get('durability', 'default')
        self.default_durability = piece_durability.default_durability(piece, generated)

    def tile(self, origin):
        if not (origin and isinstance(self.location, list) and len(self.location) == 3):
            return None
        return [round((self.location[0] - origin[0]) / TILE, 3), round((self.location[1] - origin[1]) / TILE, 3),
                round((self.location[2] - origin[2]) / STOREY, 3)]

    def as_dict(self, origin=None):
        out = dict(target=self.target, part=self.part, kind=self.kind)
        for key in ('id', 'actor', 'name', 'mesh', 'archetype', 'tag', 'location', 'rotation', 'box', 'group', 'outer',
                    'assembly', 'status', 'flags', 'state', 'size', 'cover', 'members', 'model', 'materials', 'body'):
            value = getattr(self, key)
            if value is not None:
                out[key] = value
        if self.box is None and self.box_why:
            out['boxWhy'] = self.box_why
        if self.kind == 'piece' and (self.record or {}).get('hidesWithFloor') is True:
            out['hidesWithFloor'] = True
        if self.durability is not None:
            out.update(durability=self.durability, defaultDurability=self.default_durability,
                       effectiveDurability=self.default_durability if self.durability == 'default' else self.durability)
        if self.rotation is not None:
            out['deg'] = degrees(self.rotation)
        tile = self.tile(origin)
        if tile is not None:
            out['tile'] = tile
        return out

    def line(self, origin=None):
        """One line of words: the target, what it is, where it stands."""
        words = [self.target, self.kind]
        if self.cover is not None:
            words.append(cover_words(self.cover))
        if self.model is not None:
            m = self.model
            words.append('the model %s%s, revision %s, scale %s, %s%s' % (
                m['asset'], ' "%s"' % m['name'] if m.get('name') else '', m.get('revision'),
                '/'.join('%g' % v for v in m['scale']),
                'no hit points' if m.get('hitPoints') == 'none' else 'breaks at %s hit points, leaving %s' % (
                    f"{m['hitPoints']:,}", 'its wreck %s' % m['breaks']['wreck'] if (m.get('breaks') or {}).get('wreck')
                    else 'nothing'), ' (%s)' % m['missing'] if m.get('missing') else ''))
        if self.mesh and self.mesh != self.name:
            words.append(self.mesh)
        if self.name and self.name != self.actor:
            words.append(self.name)
        if self.materials:
            words.append('materials %s' % ', '.join('%s %s' % (zone, str(path).split('.')[-1]) for zone, path in self.materials.items()))
        if self.body:
            if self.body.get('trims'):
                words.append('trims %s' % ', '.join('%s %s' % (X, trims_words(v)) for X, v in sorted(self.body['trims'].items())))
            if self.body.get('fragments'):
                words.append('fragments %s' % self.body['fragments'])
        if self.tag:
            words.append('(%s)' % self.tag)
        if isinstance(self.location, list):
            words.append('at (%s)' % ', '.join('%g' % v for v in self.location))
            tile = self.tile(origin)
            if tile:
                words.append('tile %g,%g level %g' % tuple(tile))
        if self.rotation is not None and degrees(self.rotation):
            words.append('turned %g deg' % degrees(self.rotation))
        if self.status and self.status != 'kept':
            words.append(self.status)
        if self.outer:
            words.append('in group:%s' % self.outer)
        if self.assembly:
            words.append('assembly %s' % self.assembly)
        if self.members is not None:
            words.append('%d member(s)' % len(self.members))
        if self.durability is not None:
            def label(value):
                return '%d HP' % value if isinstance(value, int) else value or 'unknown'
            default = label(self.default_durability)
            words.append('durability default (%s)' % default if self.durability == 'default'
                         else 'durability %s (default %s)' % (label(self.durability), default))
        return ' '.join(str(w) for w in words)


class View:
    """The project's things, by target. `scene` is the base map's export (or None); `scenes(map)` gives another map's
    prepared export or None (a copy's box, mesh and archetype are its donor's); `known(map, actor)` the name the map's
    sources.json found a copied piece by, or None; `tags` {actor: the generator's tag}."""

    def __init__(self, document, scene=None, scenes=None, known=None, tags=None, assets=None):
        self.doc, self.scene, self.scenes = document, scene, scenes or (lambda name: None)
        self.assets = assets            # the workspace's models (model_assets.Assets): a placed model's name and box
        self.known, self.tags = known or (lambda package, actor: None), tags or {}
        self.map = str((document.get('source') or {}).get('map') or (scene.map if scene else ''))
        self.origin = list(scene.origin) if scene is not None else None
        added = document.get('added') if isinstance(document.get('added'), list) else []
        self.added = [r for r in added if isinstance(r, dict) and isinstance(r.get('actor'), str)]
        self.overrides = {}
        for o in document.get('overrides') or []:
            if isinstance(o, dict):
                self.overrides[target_key(o.get('target'))] = o
        groups = document.get('groups') if isinstance(document.get('groups'), list) else []
        self.groups = {g['id']: g for g in groups if isinstance(g, dict) and isinstance(g.get('id'), str) and isinstance(g.get('members'), list)}
        self.holder = {}            # a member's key -> the id of the group holding it
        for g in self.groups.values():
            for m in g['members']:
                self.holder.setdefault(member_key(m), g['id'])
        buildings = document.get('buildings') if isinstance(document.get('buildings'), list) else []
        self.buildings = [b for b in buildings if isinstance(b, dict)]
        self.assemblies = {}
        if scene is not None:
            import compiler
            objects = [dict(o, sourcePackage=o.get('sourcePackage', scene.map), layer=o.get('layer', 'base'))
                       for o in scene.s.get('objects') or []]
            self.assemblies = compiler.assemblies(dict(scene.s, objects=objects), scene.map)

    # ---- groups ---------------------------------------------------------------------------------------------------
    def outermost(self, key):
        """(the group holding the member `key`, the outermost group holding that one in turn), or (None, None)."""
        first = gid = self.holder.get(key)
        seen = set()
        while gid is not None and gid not in seen:
            seen.add(gid)
            parent = self.holder.get('group|' + gid)
            if parent is None:
                break
            gid = parent
        return first, gid

    def leaves(self, gid, seen=None):
        """The members of a group and of the groups it holds, as member records (the groups themselves left out)."""
        seen = seen if seen is not None else set()
        if gid in seen or gid not in self.groups:
            return []
        seen.add(gid)
        out = []
        for m in self.groups[gid]['members']:
            if isinstance(m, dict) and isinstance(m.get('group'), str):
                out += self.leaves(m['group'], seen)
            else:
                out.append(m)
        return out

    # ---- the base map's own things ----------------------------------------------------------------------------------
    def base_target(self, actor, package=None, level='base'):
        actor = actor if '.' in actor else PL + actor
        return dict(package=package or self.map, level=level, actor=actor)

    def base_override(self, target):
        """The project's override of a base thing (matched as the compiler matches it: the package in any case)."""
        hit = self.overrides.get(target_key(target))
        if hit is not None:
            return hit
        for o in self.overrides.values():
            t = o.get('target') or {}
            if (t.get('level', 'base') == target['level'] and short(t.get('actor')) == short(target['actor'])
                    and str(t.get('package', self.map)).lower() == str(target['package']).lower()):
                return o
        return None

    def base_things(self):
        """Every one of the base map's own things the export has: [(kind, export record)] (pieces, effects, sounds,
        flares, lights, spawn points)."""
        if self.scene is None:
            return []
        out = [('piece', o) for o in self.scene.s.get('objects') or [] if o.get('layer', 'base') == 'base'
               and o.get('sourcePackage', self.scene.map) == self.scene.map]
        for key, kind in BASE_KINDS:
            out += [(kind, e) for e in self.scene.s.get(key) or [] if isinstance(e, dict) and e.get('actor')]
        out += [('spawn', sp) for sp in self.scene.s.get('spawns') or [] if isinstance(sp, dict) and sp.get('actor')]
        return out

    def base_entry(self, kind, o):
        target = self.base_target(o['actor'])
        record = self.base_override(target)
        name = short(o['actor'])
        location = list(o.get('location') or []) or None
        rotation = list(o.get('rotation') or [0, 0, 0]) if kind != 'spawn' or o.get('rotation') else None
        status = 'kept'
        if record is not None:
            if record.get('deleted'):
                status = 'deleted'
            elif isinstance(record.get('location'), list):
                status = 'moved'
                location, rotation = list(record['location']), list(record.get('rotation') or rotation or [0, 0, 0])
            else:
                status = 'changed'
        e = Entry('base:%s' % name, 'base', kind if kind != 'spawn' else 'spawn (%s)' % o.get('kind'), actor=name,
                  location=location, rotation=rotation, status=status, record=record, key=target, export=o)
        if kind == 'piece':
            e.read_durability(o)
            e.name = self.scene.mesh(o) if 'mesh' in o else name
            e.mesh, e.mesh_path, e.archetype = (e.name if 'mesh' in o else None), mesh_path(self.scene, o), archetype_of(o)
            local = self.scene.local(o) if o.get('mesh') in (self.scene.s.get('meshes') or {}) else None
            if local is None:
                e.box_why = 'its mesh has no bounds in %s\'s export' % self.scene.map
            if local and location:
                # (the export's box is the mesh's at the piece's own turn; a turn the project made is applied to the box at
                # no turn)
                if status == 'moved':
                    unturned = self.scene.local(o, deg=0)
                    e.box = turned_box(unturned, location, rotation, (1, 1, 1)) if unturned else None
                else:
                    e.box = [round(v, 2) for v in (location[0] + local[0], location[1] + local[2], location[2] + local[4],
                                                   location[0] + local[1], location[1] + local[3], location[2] + local[5])]
            assembly = self.assemblies.get(o['actor'])
            if assembly:
                e.assembly = '%s of %s (%d parts)' % (assembly.get('family'), short(assembly.get('pivot')), len(assembly.get('members') or []))
        elif kind == 'spawn' and isinstance(o.get('box'), dict):
            e.box = [round(v, 2) for v in list(o['box']['min']) + list(o['box']['max'])]
        if record is not None:
            e.flags, e.state, e.size = record.get('flags'), record.get('state'), record.get('sizeBy')
        e.group, e.outer = self.outermost(member_key(target))
        return e

    # ---- the project's own records ----------------------------------------------------------------------------------
    def added_entry(self, r):
        e = Entry('added:%s' % (r.get('id') or short(r['actor'])), 'added', kind_of(r), id=r.get('id'), actor=short(r['actor']),
                  location=r.get('location'), rotation=r.get('rotation'), record=r, key=r['actor'],
                  flags=r.get('flags'), state=r.get('state'), size=r.get('sizeBy'))
        source = r.get('from') if isinstance(r.get('from'), dict) else None
        if source:
            e.name = '%s:%s' % (source.get('package'), short(source.get('actor')))
        if r.get('prefab') or r.get('partner'):
            e.assembly = ' '.join(w for w in (r.get('prefab') and 'link %s' % r['prefab'],
                                              r.get('partner') and 'partner %s' % short(r['partner'])) if w)
        e.box = self.added_box(r)
        e.group, e.outer = self.outermost('added|' + r['actor'])
        if r.get('kind') == 'noSpawn' and isinstance(r.get('box'), list):
            e.box = list(r['box'])
        if e.kind == 'cover block':
            e.cover = r.get('cover')
        e.tag = self.tags.get(r['actor'])
        e.materials = zone_paths(r.get('generated'))
        e.body = wall_body(r.get('generated'))
        if e.kind == 'made model':
            self.model_words(e, r['generated'])
            return e
        if source and e.kind in ('piece', 'made fracWall', 'made fracSlab'):
            # (a copy is known by the piece it copies: its mesh and archetype in that map's export, else the name its
            # map's sources.json found it by; with neither, the map it comes from is not prepared here)
            package = str(source.get('package'))
            scene = self.donor_scene(package)
            o = scene.by.get(short(source.get('actor'))) if scene is not None else None
            e.read_durability(o)
            if e.kind != 'piece':
                return e
            if o is not None:
                e.mesh, e.mesh_path, e.archetype = scene.mesh(o) if 'mesh' in o else None, mesh_path(scene, o), archetype_of(o)
            else:
                e.mesh = self.known(package, short(source.get('actor')))
                e.unprepared = package if scene is None else None
            if e.box is None:
                e.box_why = ('its donor map %s is not prepared here: mapmaker prepare %s gives its box' % (package, package)
                             if scene is None else 'the export of %s has no %s with a mesh\'s bounds' % (package, short(source.get('actor'))))
        return e

    def model_words(self, e, g):
        """A placed model said by its asset: its id and name, the revision it names, its scale, and its hit points
        where its asset breaks (`breaks` {wreck, effect, blast}; its durability then a prop's, the asset's hit points its
        default), or none (a plain piece that stays whole); its box is its asset's at its scale."""
        ref = g.get('model') if isinstance(g.get('model'), dict) else {}
        scale = g.get('scale') if isinstance(g.get('scale'), list) else [1, 1, 1]
        e.model = dict(asset=ref.get('asset'), revision=ref.get('revision'), scale=scale, hitPoints='none')
        e.name = ref.get('asset')
        if self.assets is not None:
            try:
                m = self.assets.model(ref.get('asset'))
                e.model.update(name=m['record'].get('name'), current=m['record'].get('revision'))
                e.name = '%s (%s)' % (m['record'].get('name'), ref.get('asset'))
                b = m['record'].get('breaks')
                if isinstance(b, dict):
                    import asset_breaks
                    e.model.update(hitPoints=b.get('hitPoints'), breaks=dict(
                        wreck=asset_breaks.wreck_of(m['record']), effect=b.get('effect'), blast=b.get('blast')))
                    e.durability = (e.record or {}).get('durability', 'default')
                    e.default_durability = b.get('hitPoints')
            except (ValueError, TypeError) as error:
                e.model['missing'] = str(error)
                e.box_why = 'its asset is not in the workspace: %s' % error

    def donor_scene(self, package):
        """The export of the map a copy comes from: the base map's, or another prepared here, else None."""
        return self.scene if self.scene is not None and package.lower() == str(self.scene.map).lower() else self.scenes(package)

    def added_box(self, r):
        """An added record's box in the world, where its numbers or its donor's export give one."""
        loc, rot = r.get('location'), r.get('rotation') or [0, 0, 0]
        if not (isinstance(loc, list) and len(loc) == 3):
            return None
        template = r.get('template') if isinstance(r.get('template'), dict) else {}
        if template.get('kind') == 'cover':
            shape = cover_shape(r.get('cover'), template.get('version'))
            if shape is None:
                return None
            _, (sx, sy), (lo, hi) = shape
            return turned_box([0, sx, 0, sy, lo, hi], loc, rot)
        generated = r.get('generated') if isinstance(r.get('generated'), dict) else None
        if generated and generated.get('kind') == 'model':
            local = self.assets.box(generated) if self.assets is not None else None
            return turned_box([local[0], local[1], local[2], local[3], local[4], local[5]], loc, rot) if local else None
        if generated:
            numbers = generated.get('wall') or generated.get('slab') or generated.get('ground')
            if isinstance(numbers, dict) and all(isinstance(numbers.get(k), (int, float)) for k in ('x0', 'x1', 'y0', 'y1', 'z0', 'z1')):
                return turned_box([numbers[k] for k in ('x0', 'x1', 'y0', 'y1', 'z0', 'z1')], loc, rot)
            return None
        source = r.get('from') if isinstance(r.get('from'), dict) else None
        if not source or r.get('kind'):
            return None
        scene = self.donor_scene(str(source.get('package')))
        o = scene.by.get(short(source.get('actor'))) if scene is not None else None
        if o is None or o.get('mesh') not in (scene.s.get('meshes') or {}):
            return None
        local = scene.local(o, deg=0)           # (the donor's mesh at its own scale, unturned)
        if not local:
            return None
        size = r.get('sizeBy') if isinstance(r.get('sizeBy'), list) else [1, 1, 1]
        return turned_box(local, loc, rot, size)

    def group_entry(self, g):
        members = ['group:%s' % m['group'] if isinstance(m, dict) and 'group' in m else self.member_target(m) for m in g['members']]
        e = Entry('group:%s' % g['id'], 'group', 'group', id=g['id'], record=g, key=g['id'], members=members)
        e.name = (g.get('prefab') or {}).get('name') if isinstance(g.get('prefab'), dict) else None
        e.status = 'breaks together' if g.get('breakTogether') else None
        e.group, e.outer = self.outermost('group|' + g['id'])
        first = self.first_place(g['id'])
        e.location = first
        return e

    def member_target(self, m):
        if not isinstance(m, dict):
            return str(m)
        if isinstance(m.get('added'), str):
            r = next((r for r in self.added if r['actor'] == m['added']), None)
            return 'added:%s' % (r.get('id') if r and r.get('id') else short(m['added']))
        if isinstance(m.get('building'), str):
            return 'building:%s' % m['building']
        if m.get('level') == 'stream':
            return 'stream:%s:%s' % (m.get('package'), short(m.get('actor')))
        return 'base:%s' % short(m.get('actor')) if str(m.get('package')).lower() == self.map.lower() else \
            'base:%s:%s' % (m.get('package'), short(m.get('actor')))

    def first_place(self, gid):
        """A group's place: its first member's (by the group's own order) that has one."""
        for m in self.leaves(gid):
            place = self.member_place(m)
            if place is not None:
                return place
        return None

    def member_place(self, m):
        if isinstance(m.get('added'), str):
            r = next((r for r in self.added if r['actor'] == m['added']), None)
            return list(r['location']) if r and isinstance(r.get('location'), list) else None
        if isinstance(m.get('building'), str):
            b = next((b for b in self.buildings if b.get('id') == m['building']), None)
            box = building_box(b) if b else None
            return box[:3] if box else None
        o = self.base_override(m) if isinstance(m.get('actor'), str) else None
        if o and isinstance(o.get('location'), list):
            return list(o['location'])
        if self.scene is not None and isinstance(m.get('actor'), str):
            thing = self.scene.by.get(short(m['actor']))
            return list(thing['location']) if thing else None
        return None

    def building_entry(self, b):
        e = Entry('building:%s' % b.get('id'), 'building', b.get('kind') or 'building', id=b.get('id'), name=b.get('name'),
                  record=b, key=b.get('id'))
        e.box = building_box(b)
        e.location = e.box[:3] if e.box else None
        e.status = '%d floor(s)' % len(b.get('floors') or [])
        e.group, e.outer = self.outermost('building|%s' % b.get('id'))
        return e

    def zone_entry(self, k, z):
        e = Entry('zone:%s' % (z.get('id') or k), 'zone', 'landing zone (%s)' % z.get('kind'), id=z.get('id'),
                  location=z.get('location'), record=z, key=k)
        e.name = z.get('direction')
        return e

    def mission_entries(self):
        missions = self.doc.get('missions')
        if not isinstance(missions, list):
            return []
        own = (self.scene.s.get('missions') or []) if self.scene is not None else []
        out = []
        for k, m in enumerate(missions):
            name = None
            if isinstance(m, dict) and isinstance(m.get('record'), int) and 0 <= m['record'] < len(own):
                name = own[m['record']].get('label') or own[m['record']].get('type')
            elif isinstance(m, dict):
                name = m.get('kind')
            out.append(Entry('mission:%d' % k, 'mission', 'mission', name=name, record=m, key=k))
        return out

    # ---- every thing ------------------------------------------------------------------------------------------------
    def entries(self, deleted=False):
        """Every thing of the project, the base map's own (those the project deletes with `deleted`) first."""
        out = []
        for kind, o in self.base_things():
            e = self.base_entry(kind, o)
            if e.status != 'deleted' or deleted:
                out.append(e)
        out += [self.added_entry(r) for r in self.added]
        out += [self.group_entry(g) for g in self.groups.values()]
        out += [self.building_entry(b) for b in self.buildings]
        zones = self.doc.get('landingZones') if isinstance(self.doc.get('landingZones'), list) else []
        out += [self.zone_entry(k, z) for k, z in enumerate(zones) if isinstance(z, dict)]
        out += self.mission_entries()
        return out

    # ---- a target -------------------------------------------------------------------------------------------------
    def resolve(self, text):
        """The one Entry a target names. PatchError: 'no-target' when it names none, 'ambiguous' when several,
        'no-export' when it names one of the base map's things and the map is not prepared here."""
        kind, _, name = text.partition(':')
        if not name:
            raise PatchError('%s is no target: <kind>:<name>' % text, 'usage')
        if kind == 'added':
            hits = [r for r in self.added if r.get('id') == name] or [r for r in self.added if r['actor'] == name] or \
                [r for r in self.added if short(r['actor']) == name]
            return self.added_entry(self.one(text, hits, lambda r: 'added:%s' % r.get('id')))
        if kind in ('base', 'stream'):
            parts = name.split(':')
            if kind == 'stream' and len(parts) != 2:
                raise PatchError('%s: a mission level\'s object is stream:<level>:<actor>' % text, 'usage')
            package, actor = (parts[0], parts[1]) if len(parts) == 2 else (None, parts[0])
            if kind == 'stream':
                return self.stream_entry(text, package, actor)
            if package is not None and package.lower() != self.map.lower():
                raise PatchError('%s names a thing of %s, which is not this project\'s base map (%s)' % (text, package, self.map), 'no-target')
            if self.scene is None:
                raise PatchError('%s is one of the base map\'s own: the map %s is not prepared in this workspace, so it can\'t '
                                 'be found' % (text, self.map), 'no-export')
            hits = [(k, o) for k, o in self.base_things() if short(o['actor']) == short(actor)]
            kind_, o = self.one(text, hits, lambda h: '%s %s' % (h[0], short(h[1]['actor'])))
            return self.base_entry(kind_, o)
        if kind == 'group':
            hits = [g for gid, g in self.groups.items() if gid == name] or [g for gid, g in self.groups.items() if len(name) >= 8 and gid.startswith(name)]
            return self.group_entry(self.one(text, hits, lambda g: 'group:%s' % g['id']))
        if kind == 'building':
            hits = [b for b in self.buildings if b.get('id') == name] or [b for b in self.buildings if b.get('name') == name]
            return self.building_entry(self.one(text, hits, lambda b: 'building:%s' % b.get('id')))
        if kind == 'zone':
            zones = self.doc.get('landingZones') if isinstance(self.doc.get('landingZones'), list) else []
            hits = [(k, z) for k, z in enumerate(zones) if isinstance(z, dict) and z.get('id') == name]
            k, z = self.one(text, hits, lambda h: 'zone:%s' % h[1].get('id'))
            return self.zone_entry(k, z)
        if kind == 'mission':
            found = [e for e in self.mission_entries() if e.target == text]
            return self.one(text, found, lambda e: e.target)
        raise PatchError('%s: no kind of target %r (added, base, stream, group, building, zone, mission, ref)' % (text, kind), 'usage')

    def stream_entries(self, deleted=False):
        for level, info in mission_levels(self.scene).items():
            landing = {a['path'] for z in info.get('landings') or [] for a in z.get('actors') or [] if a.get('path')}
            for obj in info['missionObjects']:
                actor = obj.get('actor')
                if not actor or actor in landing or obj.get('group') == 'evac':
                    continue
                entry = self.stream_entry('stream:%s:%s' % (level, short(actor)), level, actor)
                if deleted or entry.status != 'deleted':
                    yield entry

    def stream_entry(self, text, package, actor):
        target = self.base_target(actor, package, 'stream')
        record = self.base_override(target)
        o = mission_object(self.scene, package, actor) or {}
        if not o and record is None:
            raise PatchError('%s: the project has no record of it and the export lists no such object of %s' % (text, package), 'no-target')
        location = list((record or {}).get('location') or o.get('location') or []) or None
        rotation = list((record or {}).get('rotation') or o.get('rotation') or [0, 0, 0])
        status = 'deleted' if (record or {}).get('deleted') else 'moved' if (record or {}).get('location') else 'kept'
        return Entry(text, 'stream', 'mission object', actor=short(actor), name=o.get('kind'), location=location,
                     rotation=rotation, record=record, key=target, export=o or None, status=status)

    @staticmethod
    def one(text, hits, word):
        if not hits:
            raise PatchError('%s names nothing in the working copy (mapmaker inspect lists what it has)' % text, 'no-target')
        if len(hits) > 1:
            raise PatchError('%s names %d things: %s' % (text, len(hits), ', '.join(word(h) for h in hits[:8])), 'ambiguous')
        return hits[0]


def building_box(b):
    """The box round all of a building's floor boxes, [x0, y0, z0, x1, y1, z1], or None."""
    boxes = [x for f in (b or {}).get('floors') or [] if isinstance(f, dict) for x in f.get('boxes') or []
             if isinstance(x, list) and len(x) == 6]
    if not boxes:
        return None
    return [min(x[k] for x in boxes) for k in range(3)] + [max(x[k] for x in boxes) for k in range(3, 6)]


# ---- filters ------------------------------------------------------------------------------------------------------

KIND_WORDS = {
    'piece': lambda e: e.kind == 'piece',
    'cover': lambda e: e.kind == 'cover block',
    'light': lambda e: e.kind == 'light',
    'effect': lambda e: e.kind == 'effect',
    'sound': lambda e: e.kind == 'sound',
    'flare': lambda e: e.kind == 'flare',
    'made': lambda e: e.kind.startswith('made '),
    'ladder': lambda e: e.kind == 'invisible ladder',
    'spawn': lambda e: e.kind.startswith('spawn'),
    'group': lambda e: e.part == 'group',
    'building': lambda e: e.part == 'building',
    'zone': lambda e: e.part == 'zone',
    'mission': lambda e: e.part in ('mission', 'stream'),
    'base': lambda e: e.part == 'base',
    'added': lambda e: e.part == 'added',
}


ENDINGS = ('es', 's', 'e')       # what a word may end in that a mesh's name does not (fence: Urb_PG_FencingD)


def word_found(word, said):
    """Whether a word of --text is in `said` (lower case): as it is, or without a plural's or an e's ending where four
    letters or more are left, so "fence" and "fences" find FencingD and "crates" CrateA."""
    if word in said:
        return True
    stem = next((word[:-len(e)] for e in ENDINGS if word.endswith(e) and len(word) - len(e) >= 4), None)
    return stem is not None and stem in said


def overlaps(box, area):
    """Whether a world box [x0, y0, z0, x1, y1, z1] reaches into an area of the same form (touching its side is not);
    a point (a box of no size) is in it from its low sides up to, not on, its high ones."""
    return all((area[k] <= box[k] < area[k + 3]) if box[k] == box[k + 3] else (box[k] < area[k + 3] and box[k + 3] > area[k])
               for k in range(3))


def filtered(entries, kinds=(), text=None, area=None):
    """The entries of any of `kinds` (KIND_WORDS), whose words (target, kind, names, mesh and archetype, the generator's
    tag, assembly, status) hold every word of `text` (word_found), standing in or meeting `area` (a world box; an entry
    with no box by its place)."""
    out = []
    words = (text or '').lower().split()
    for e in entries:
        if kinds and not any(KIND_WORDS[k](e) for k in kinds):
            continue
        said = ' '.join(str(v) for v in (e.target, e.kind, e.name, e.mesh, e.mesh_path, e.archetype, e.tag, e.actor, e.id,
                                          e.assembly, e.status) if v).lower()
        if not all(word_found(w, said) for w in words):
            continue
        if area is not None:
            box = e.box or (list(e.location) * 2 if isinstance(e.location, list) and len(e.location) == 3 else None)
            if box is None or not overlaps(box, area):
                continue
        out.append(e)
    return out


def tile_area(origin, i0, j0, i1, j1, level=None):
    """The world box of tiles i0..i1, j0..j1 (whole tiles, both ends in), at one level or every height."""
    lo_z, hi_z = (origin[2] + STOREY * level, origin[2] + STOREY * (level + 1)) if level is not None else (-1e9, 1e9)
    return [origin[0] + TILE * min(i0, i1), origin[1] + TILE * min(j0, j1), lo_z,
            origin[0] + TILE * (max(i0, i1) + 1), origin[1] + TILE * (max(j0, j1) + 1), hi_z]
