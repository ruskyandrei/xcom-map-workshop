"""The pieces a map copies from, resolved and measured (the agent map making plan, section 5.2).

A generator names what it wants; this finds one placing of it in the game's maps to copy from (a *source*) and
measures the box a copy of it takes:

    crate = sources.name('CrateA')                              # a piece of the library, by its name
    truck = sources.name('TruckA', prefer='URB_Trainyard')      # ... from that map where it has one
    door = sources.actor('URB_Bar', 'XComLevelActor_158')       # one exact placing
    kerb = sources.mesh('URB_Trainyard', '1_Curb')              # a placing of a mesh in a map
    stack = sources.set('PalletStack', [('URB_Bar', 'XComLevelActor_3'), ...])   # several placings kept together
    brick = sources.look('wall', 'warehouse brick')             # a look for a made wall, floor or ground

A source's `box` is [x0, x1, y0, y1, z0, z1] about its first part's pivot, standing upright and unturned, measured by
the editor's own prefab measure from the meshes the page draws (not from a mesh's rough bounds). Each source is kept
in the map's sources.json with the package's SHA-256, the exporter's version and this tool's: an entry made from
another package or by another version is resolved again. A piece that can't be found or measured is an error that
names it; a similarly named one is never taken in its place.

A source found by its library name (`name`) keeps what the lookup read (`lookup`): the name asked for, the map it
preferred and that map's prepared scene (its map, package SHA-256 and exporter version, or none when it was not
prepared here; not read when the library has an entry of that map, which is taken), and a digest of the library's
entries of that name. When any of these is no longer so (the map
prepared, exported again or gone, the library read anew), the source is looked up again, so a kept source is what a
lookup now gives: the same donor, box and warning. A lookup that comes to the same donor, its package unchanged,
keeps the measured box (nothing is asked or measured again); one that comes to another donor, or to a changed
package, is measured anew, and a lighter placing kept for the old donor goes with it (`dropped`, said in the answer)
unless another kept source still copies that placing. A source kept before lookups were kept is looked up once, when
a server is at hand.

Resolution asks the workspace's server (its library exports a piece the first time it is asked for), so a generator
can name any piece of any map of the install without preparing that map whole.
"""
import hashlib
import json
import math
import uuid

import paths
paths.use('viewer')

from command_results import FAILED, UNAVAILABLE, USAGE, Result, Stop, progress
from editor_client import EditorError
import game_scene
import map_runs
import workspace
import workspace_server

VERSION = 1             # raised when what a source records, or how it is measured, changes
P = 'TheWorld.PersistentLevel.'
LOOK_KINDS = {'wall': 'walls', 'slab': 'slabs', 'ground': 'ground'}


# Cover recipe 2. A floor has no authored heights.
COVER_HEIGHTS = {'low': [-12.0, 84.0], 'high': [-12.0, 96.0], 'block': [-12.0, 96.0]}


def turned_box(box, x, y, z, deg):
    """A box [x0, x1, y0, y1, z0, z1] about a pivot, turned `deg` about the vertical and moved to (x, y, z)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    xs, ys = [], []
    for a in box[0:2]:
        for b in box[2:4]:
            xs.append(x + a * c - b * s)
            ys.append(y + a * s + b * c)
    return [min(xs), max(xs), min(ys), max(ys), z + box[4], z + box[5]]


def local_box(box, deg):
    b = turned_box(box, 0, 0, 0, deg)
    return [b[0], b[2], b[4]], [b[1], b[3], b[5]]


def yaw(deg):
    """Degrees as the game's turn units (65536 to the full turn), to the nearest unit."""
    return int(round(deg * 65536 / 360))


def part_of(o, package):
    """What a copy needs of one placed object of a library record."""
    return dict(actor=o['actor'], component=o['component'], cls=o.get('actorClass'), loc=list(o['location']),
                rot=list(o['rotation']), scale=list(o.get('scale') or [1, 1, 1]), package=package,
                prefab=o.get('prefab'), partner=o.get('partner'))


def durability_field(value, part=None):
    """Shared by map and prefab generators. A made wall or slab always qualifies. A copy needs a supported actor."""
    if value is None or value == 'default':
        return {}
    from piece_durability import supports_durability_class, valid_durability
    if not valid_durability(value):
        raise ValueError('Use "default", "indestructible" or an integer from 1 to 2147483647 HP for durability.')
    if part is not None and not supports_durability_class(part.get('cls')):
        raise ValueError('Only destructible props, doors and fracturing pieces can have durability. Check %s.' % part['actor'])
    return {'durability': value}


def zoned(generated, materials, tag='piece'):
    """Shared by map and prefab generators: a made piece's request with the game materials `materials` names on its
    zones ({zone: material}), by the record's one rule (tools/viewer/made_materials.py set_zone, which the compiler
    reads). A zone is 'A.surface', 'A.band', 'B.surface' or 'B.band' ('A' and 'B' abbreviate a surface, 'both' sets both),
    'trim' or 'inside' (a wall: its crown, the faces a break shows), 'top' or 'underside' (a floor or roof), 'top' (a
    ground shape: its sides too); a material is its path ('Package.Group.Name', mapmaker looks material --on
    wall|floor|ground finds one), a dict {game: path, mapping?}, a material made from pictures {asset: id, revision: n,
    mapping?} (mapmaker looks material --mine lists them), or a zone {material: {game} | {asset, revision}, mapping?},
    or None to name none. ValueError naming the zone where the rule refuses it; a material the install or the library
    lacks, or the Build does not offer there, is the compile's warning, not this."""
    import made_materials
    if not materials:
        return generated
    if not isinstance(materials, dict):
        raise ValueError('%s: materials is {zone: material path} (its zones: %s)' % (
            tag, ', '.join(made_materials.zone_keys(generated.get('kind')))))
    if 'both' in materials and materials.keys() & {'A', 'B', 'A.surface', 'B.surface'}:
        raise ValueError('%s: choose both or individual wall faces in one materials record' % tag)
    out = generated
    for zone, value in materials.items():
        key = '%s.surface' % zone if zone in ('A', 'B') else zone
        if isinstance(value, dict) and 'game' in value and set(value) <= {'game', 'mapping'}:
            entry = made_materials.game_zone(value['game'], value.get('mapping'))
        elif isinstance(value, dict) and 'asset' in value and set(value) <= {'asset', 'revision', 'mapping'}:
            if not isinstance(value.get('revision'), int) or isinstance(value.get('revision'), bool):
                raise ValueError('%s: its %s names the material %s without its revision: {asset, revision} '
                                 '(mapmaker asset show %s --type material gives it)' % (tag, key, value['asset'],
                                                                                        value['asset']))
            entry = made_materials.asset_zone(value['asset'], value['revision'], value.get('mapping'))
        else:
            entry = value
        try:
            for part in (('A.surface', 'B.surface') if key == 'both' and out['kind'] == 'fracWall' else (key,)):
                if isinstance(value, str):
                    # As in zone_rows.js withZoneMaterial, each face keeps its own explicit mapping
                    # when choosing another game material. Picture materials have their own repeat.
                    previous = made_materials.zone_of(out, part) or {}
                    entry = made_materials.game_zone(value, previous.get('mapping'))
                out = made_materials.set_zone(out, part, entry)
        except made_materials.ZoneError as error:
            raise ValueError('%s: its %s: %s' % (tag, key, error)) from None
    return out


def slab_record(look, box, holes, serial, mapping, materials, tag):
    """The slab numbers common to both documents, before the owner adds its damage settings."""
    x0, x1, y0, y1, z0, z1 = box
    slab = dict(x0=x0, x1=x1, y0=y0, y1=y1, holes=[dict(h) for h in holes], seed=200000 + serial + 1,
                free=1, z0=z0, z1=z1, look=dict(mesh=look['mesh'], measure=1))
    if mapping:
        slab['mapping'] = mapping
    return zoned(dict(kind='fracSlab', version=4, slab=slab), materials, tag)


def ground_record(look, box, shape, mapping, extra, materials, tag):
    """A made ground piece in its local frame. Shape overrides take precedence over the defaults."""
    x0, x1, y0, y1, z0, z1 = box
    ground = dict(shape=shape, x0=x0, x1=x1, y0=y0, y1=y1, free=1, z0=z0, z1=z1,
                  look=dict(mesh=look['mesh'], material=look.get('material'), measure=1))
    if mapping:
        ground['mapping'] = mapping
    if extra:
        ground.update(extra)
    return zoned(dict(kind='ground', version=5, ground=ground), materials, tag)


def bodied(generated, trims=None, fragments=None, tag='wall', cap=None):
    """Shared by map and prefab generators: a made wall's request with each face's trims apart from what it shows and
    the pieces a break makes (stage M3b), by the record's one rule (tools/viewer/made_materials.py set_trims; the
    Build's tools/bake/wall_fragments.py). `trims` {face: value}, a face 'A' or 'B' (A toward +y of a wall drawn
    toward +x): 'none' (no trims: the face flat from its foot to its top on its plane), 'A' or 'B' (a side of the wall's
    own look), {'look': a look (sources.look's) or its mesh, 'side': 'A' or 'B'} (a side of another look, whose map the
    Build brings), or None (those of what the face shows). `fragments`: 'smaller' or 'larger' (about twice or half its
    look's pieces), or None (its look's). ValueError naming the face or the field where the rule refuses it."""
    import made_materials
    out = generated
    for X, value in (trims or {}).items():
        if isinstance(value, dict) and 'look' in value:
            look = value['look']
            mesh = look if isinstance(look, str) else (look or {}).get('mesh')
            own = (out['wall'].get('look') or {}).get('mesh')
            value = value.get('side') if mesh == own else {'look': {'mesh': mesh, 'measure': 1}, 'side': value.get('side')}
        try:
            out = made_materials.set_trims(out, X, value)
        except made_materials.ZoneError as error:
            raise ValueError('%s: face %s\'s trims: %s' % (tag, X, error)) from None
    if fragments is not None:
        paths.use('bake')
        import wall_fragments
        try:
            wall_fragments.check(fragments)
        except ValueError as error:
            raise ValueError('%s: %s' % (tag, error)) from None
        out = dict(out, wall=dict(out['wall'], fragments=fragments))
    if cap is not None:
        import wall_cap
        wall_cap.check(cap)
        out = dict(out, wall=dict(out['wall'], cap=dict(cap)))
    return out


def capped_box(box, cap):
    """The authored bounds of a wall including its optional cap."""
    if not cap:
        return box
    x0, x1, y0, y1, z0, z1 = box
    overhang = cap.get('overhang', 0)
    return [x0 - cap.get('start', 0), x1 + cap.get('end', 0), y0 - overhang, y1 + overhang, z0, z1 + cap['height']]


def copy_records(parts, x, y, z, deg, name, pitch=0, roll=0, durability=None):
    """The added-piece records of one copy of a source: each part where it stands about the first part's pivot,
    turned `deg` about the vertical. `name(base)` gives each record's actor name. The one rule a project's pieces and
    a source's measure are both made by."""
    import math
    first = parts[0]
    strength = durability_field(durability, first)
    r = math.radians(deg - first['rot'][1] * 360 / 65536)
    records, names = [], {}
    for s in parts:
        dx, dy, dz = (s['loc'][i] - first['loc'][i] for i in range(3))
        ox, oy = dx * math.cos(r) - dy * math.sin(r), dx * math.sin(r) + dy * math.cos(r)
        actor = name(s['actor'])
        records.append((s, {'actor': actor,
                            'from': {'package': s['package'], 'level': 'base', 'actor': s['actor']},
                            'components': [s['component']],
                            'location': [round(x + ox, 4), round(y + oy, 4), round(z + dz, 4)],
                            'rotation': [yaw(pitch), yaw(deg) + (s['rot'][1] - first['rot'][1]), yaw(roll)],
                            'prefab': None, 'partner': None}))
        names[s['actor']] = actor
    for s, record in records:                    # (a car's body names its glass)
        if s.get('partner') in names: record['partner'] = names[s['partner']]
    copies = [record for _, record in records]
    copies[0].update(strength)
    return copies


class Sources:
    """A map's sources: kept in its sources.json, resolved through the workspace's server when not there."""

    def __init__(self, path, client=None):
        self.path, self.client = path, client
        self.kept = {'version': VERSION, 'sources': {}, 'lighter': {}}
        self.donors = self.entries = self.looks = None
        self.used = set()
        self.fallbacks = {}     # a piece of another map than the one preferred: {key: words} (name)
        self.dropped = {}       # lighter placings that went with a donor no source copies now: {key: words}
        self.scenes = {}        # the prepared scenes read, by map (None: not prepared here)
        if path is not None and path.is_file():
            kept = map_runs.read_json(path)
            if kept.get('version') == VERSION: self.kept = kept

    def save(self):
        if self.path is not None: map_runs.write_json(self.path, self.kept)

    # ---- the server's library --------------------------------------------------------------------------------------
    def _server(self):
        if self.client is None:
            raise Stop(UNAVAILABLE, 'a piece is not resolved yet and no server is at hand to resolve it', code='no-server')
        return self.client

    def _index(self):
        if self.entries is None:
            index = game_scene.library_index(self._server())
            self.entries = index['entries']
            self.donors = {d['package'].lower(): d for d in index['donors']}
        return self.entries

    def _current(self, source):
        """Whether a kept source is still good: made by this tool's version, from the package as the install has it."""
        if source.get('tool') != VERSION: return False
        if self.client is None: return True         # (offline: taken as kept; a build checks the packages again)
        self._index()
        return all((self.donors.get(package.lower()) or {}).get('sha256') == digest for package, digest in source['packages'].items())

    # ---- resolving -------------------------------------------------------------------------------------------------
    def _record(self, package, actor):
        try:
            return self._server().get('/library/piece.json', query={'package': package, 'level': 'base', 'actor': game_scene.short(actor)}, timeout=600)
        except EditorError as error:
            if error.unanswered: raise
            raise Stop(FAILED, 'the piece %s:%s can\'t be read from the game\'s maps: %s' % (package, actor, error.message), code='no-piece')

    def _made(self, name, kind, members, extra=None):
        """A source from [(package, actor)]: every object of the first member's record (an assembly keeps its parts),
        then the one object of each further member."""
        parts, packages = [], {}
        for k, (package, actor) in enumerate(members):
            record = self._record(package, actor)
            packages[record['source']['package']] = record['source']['sha256']
            objects = record['objects'] if k == 0 and len(members) == 1 else [
                o for o in record['objects'] if game_scene.short(o['actor']) == game_scene.short(actor)][:1]
            if not objects:
                raise Stop(FAILED, 'the piece %s:%s has no placed object in its record' % (package, actor), code='no-piece')
            parts += [part_of(o, record['source']['package']) for o in objects]
        source = dict(name=name, kind=kind, parts=parts, packages=packages, tool=VERSION, **(extra or {}))
        source['box'] = self.measure(source)
        source['size'] = [round(source['box'][1] - source['box'][0], 1), round(source['box'][3] - source['box'][2], 1),
                          round(source['box'][5] - source['box'][4], 1)]
        self.kept['sources'][name] = source
        return source

    def _get(self, name, make):
        self.used.add(name)
        kept = self.kept['sources'].get(name)
        if kept and self._current(kept): return kept
        return make()

    def name(self, name, prefer=None):
        """A library piece by its exact name: the map `prefer`'s own placing where it has one (the library's entry
        when it is from that map, else the placing the map's prepared scene has of the entry's mesh: the library
        keeps one placing a piece, in the map that places it most), else the one the game places most. A piece
        `prefer` does not have is taken from another map, and that is said: a progress line, and a note in
        `fallbacks` ({key: words}) that the generate command's answer lists."""
        key = name if prefer is None else '%s@%s' % (name, prefer)
        self.used.add(key)
        kept = self.kept['sources'].get(key)
        lookup = self._lookup(name, prefer)
        if kept is not None and self._current(kept) and self._stands(kept.get('lookup'), lookup):
            source = kept
        else:
            source = self._looked_up(key, name, prefer, kept, lookup)
        if prefer is not None and not any(p.lower() == str(prefer).lower() for p in source.get('packages') or {}) \
                and key not in self.fallbacks:
            # (said from what the lookup read: the map prepared without the piece, or not prepared here)
            scene = (source['lookup'] or {}).get('scene') if 'lookup' in source else self._scene(prefer)
            why = 'places none' if scene is not None else \
                'is not prepared here (mapmaker prepare %s, for its own placing)' % prefer
            words = '%s: %s %s, so it is %s\'s %s (the map that places it most)' % (
                name, prefer, why, ', '.join(sorted(source.get('packages') or {})) or '?', game_scene.short(source['parts'][0]['actor']))
            self.fallbacks[key] = words
            progress('a piece from another map than the one preferred: %s' % words)
        return source

    def _lookup(self, name, prefer):
        """What a lookup by name reads now: the name, the map preferred and its prepared scene's identity (None when it
        is not prepared here), and, with a server at hand, a digest of the library's entries of that name and whether
        one of them is the preferred map's own (`own`: then that entry is taken and the scene is neither read nor
        compared)."""
        lookup = dict(asked=name, prefer=prefer, scene=None)
        if self.client is not None:
            entries = sorted((e for e in self._index() if e.get('name') == name), key=lambda e: str(e.get('key')))
            lookup['entries'] = hashlib.sha256(json.dumps(entries, sort_keys=True).encode('utf-8')).hexdigest()
            lookup['own'] = prefer is not None and any(e.get('placeable') and e.get('mesh') and
                                                       e['source']['package'].lower() == str(prefer).lower() for e in entries)
        if prefer is not None and not lookup.get('own'):
            scene = self._scene(prefer)
            lookup['scene'] = None if scene is None else dict(map=scene.map, sha256=scene.sha256, exporter=scene.exporter)
        return lookup

    def _stands(self, kept, now):
        """Whether a kept lookup reads what a lookup now would. A source kept before lookups were kept stands offline
        (nothing to look it up with) and is looked up once with a server; offline the library's entries are not
        read, so the scene alone is compared (unless the preferred map's own entry was taken)."""
        if not isinstance(kept, dict):
            return self.client is None
        keys = ('asked', 'prefer') + (() if kept.get('own') else ('scene',))
        same = all(kept.get(k) == now.get(k) for k in keys)
        return same and ('entries' not in now or kept.get('entries') == now['entries'])

    def _choose(self, name, prefer):
        """(the map, the actor, the library entry) a lookup by name gives now: the map `prefer`'s own placing where
        it has one, else the placing the game places most."""
        found = [e for e in self._index() if e['name'] == name and e.get('placeable') and e.get('mesh')]
        if not found:
            near = sorted({e['name'] for e in game_scene.search({'entries': self._index()}, name)})[:8]
            raise Stop(FAILED, 'the library has no placeable piece called %r%s' % (name, ' (near it: %s)' % ', '.join(near) if near else ''),
                       code='no-piece', next='mapmaker library %s' % name)
        if prefer is not None:
            mine = [e for e in found if e['source']['package'].lower() == prefer.lower()]
            if not mine:
                best = max(found, key=lambda e: (e['placed']['count'], e['key']))
                placed = self._placed_in(prefer, game_scene.short(best['mesh']))
                if placed is not None:
                    return placed[0], placed[1], best
            found = mine or found
        entry = max(found, key=lambda e: (e['placed']['count'], e['key']))
        return entry['source']['package'], entry['source']['actor'], entry

    def _looked_up(self, key, name, prefer, kept, lookup):
        """The source a lookup by name gives now, kept with what the lookup read. The same donor as the kept source's,
        its package unchanged, keeps that source's parts and box; another is read and measured anew, and the lighter
        placings of the old donor that no other source copies go."""
        package, actor, entry = self._choose(name, prefer)
        donor = [package, game_scene.short(actor)]
        extra = dict(library=dict(key=entry['key'], name=entry['name'], kind=entry.get('kind')), donor=donor, lookup=lookup)
        if kept is not None and self._current(kept) and donor_of(kept) == (package.lower(), donor[1]):
            source = dict(kept, **extra)
            self.kept['sources'][key] = source
            return source
        source = self._made(key, 'piece', [(package, actor)], extra)
        if kept is not None:
            self._drop_lighter(key, kept, source)
        return source

    def _drop_lighter(self, key, old, new):
        """The lighter placings kept for the parts of a source's old donor, dropped unless another kept source that
        is still good copies that placing: they were weighed for a piece this source no longer copies (or a package
        that changed since)."""
        keep = set()
        for name, other in self.kept['sources'].items():
            if name != key and other.get('parts') and self._current(other):
                keep |= {part_key(p) for p in other['parts']}
        for part in old.get('parts') or []:
            k = part_key(part)
            if k in keep or k not in self.kept['lighter']:
                continue
            self.kept['lighter'].pop(k)
            self.dropped[k] = ('the lighter placing kept for %s went with it: %s now copies %s:%s; mapmaker sources lightest %s '
                               'weighs again' % (k, key, new['parts'][0]['package'], game_scene.short(new['parts'][0]['actor']),
                                                 self.path.parent.name if self.path is not None else '<key>'))
            progress(self.dropped[k])

    def _placed_in(self, package, mesh):
        """(the map, the actor) of a map's own placing of a mesh, read from its prepared scene; None when the map is
        not prepared here or places none."""
        scene = self._scene(package)
        placed = scene.first(mesh) if scene is not None else None
        return (scene.map, placed['actor']) if placed else None

    def _scene(self, package):
        """A map's prepared scene, or None when it is not prepared in this workspace (read once a Sources)."""
        if self.path is None:
            return None
        if str(package).lower() not in self.scenes:
            try:
                self.scenes[str(package).lower()] = game_scene.open_scene(workspace_of(self), package)
            except Stop:
                self.scenes[str(package).lower()] = None
        return self.scenes[str(package).lower()]

    def actor(self, package, actor):
        """One exact placing: the map and the actor's short name (XComLevelActor_158)."""
        key = '%s:%s' % (package, game_scene.short(actor))
        return self._get(key, lambda: self._made(key, 'piece', [(package, actor)]))

    def mesh(self, package, mesh, cls=None):
        """A placing of a mesh in a map that is prepared here (game_scene.Scene.first chooses which)."""
        key = '%s/%s%s' % (package, mesh, '' if cls is None else '/' + cls)

        self.used.add(key)
        kept = self.kept['sources'].get(key)
        if kept and self.client is None:
            return kept
        scene = game_scene.open_scene(workspace_of(self), package) if self.path is not None else None
        placed = scene.first(mesh, cls) if scene else None
        if placed is None:
            raise Stop(FAILED, 'the map %s places no mesh called %r' % (package, mesh), code='no-piece',
                       next='mapmaker scene pieces %s' % package)
        lookup = dict(package=package, mesh=mesh, cls=cls, sha256=scene.sha256, exporter=scene.exporter,
                      actor=placed['actor'])
        if kept and kept.get('meshLookup') == lookup and self._current(kept):
            return kept
        source = self._made(key, 'piece', [(scene.map, placed['actor'])], dict(meshLookup=lookup))
        if kept:
            self._drop_lighter(key, kept, source)
        return source

    def set(self, name, members):
        """Several placings kept as they stand to one another, about the first one's pivot: [(map, actor), ...]."""
        key = 'set:%s' % name
        members = [(m[0], game_scene.short(m[1])) for m in members]
        kept = self.kept['sources'].get(key)
        if kept and kept.get('members') != [list(m) for m in members]: self.kept['sources'].pop(key)
        return self._get(key, lambda: self._made(key, 'set', members, dict(members=[list(m) for m in members])))

    def get(self, ref):
        """A source from what a generator passes: a source itself, 'Map:Actor', or a library name."""
        if isinstance(ref, dict) and ref.get('parts'): return ref
        if not isinstance(ref, str):
            raise Stop(USAGE, 'not a piece: %r (a library name, "Map:Actor", or a source)' % (ref,))
        kept = self.kept['sources'].get(ref)
        if isinstance(kept, dict) and kept.get('meshLookup'):
            query = kept['meshLookup']
            return self.mesh(query['package'], query['mesh'], query.get('cls'))
        if isinstance(kept, dict) and (kept.get('lookup') or kept.get('library')):
            # (a source found by its library name stands only while its lookup does: asked as name() asks it)
            asked, _, prefer = ref.partition('@')
            lookup = kept.get('lookup') or {}
            return self.name(lookup.get('asked', asked), prefer=lookup.get('prefer', prefer or None))
        if ref in self.kept['sources'] and self._current(self.kept['sources'][ref]):
            self.used.add(ref)
            return self.kept['sources'][ref]
        if ':' in ref and not ref.startswith('set:'):
            return self.actor(*ref.split(':', 1))
        return self.name(ref)

    def lighter(self, part):
        """The placing to copy in place of a part, where `sources lightest` found one that copies lighter."""
        return self.kept['lighter'].get(part_key(part))

    # ---- measuring -------------------------------------------------------------------------------------------------
    def measure(self, source):
        """The source's box about its pivot, upright and unturned: [x0, x1, y0, y1, z0, z1]. The editor's own prefab
        measure, of a prefab holding one copy at the origin."""
        serial = iter(range(1, 10 ** 6))
        records = copy_records(source['parts'], 0, 0, 0, 0, lambda base: '%s%s_copy%d' % (P, game_scene.short(base), next(serial)))
        import prefabs
        document = {'schema': 'xcom-map-workshop/prefab', 'schemaVersion': prefabs.SCHEMA_VERSION, 'id': str(uuid.uuid4()),
                    'name': 'measure', 'floor': {'tiles': [1, 1]}, 'pieces': records, 'groups': [], 'buildings': [],
                    'donors': [{'package': p, 'sha256': d} for p, d in sorted(source['packages'].items())], 'mission': None}
        try:
            size = self._server().post('/prefabs/size', {'document': document}, timeout=600)
        except EditorError as error:
            if error.unanswered: raise
            raise Stop(FAILED, 'the piece %s can\'t be measured: %s' % (source['name'], error.message), code='no-measure')
        if size.get('unknown'):
            raise Stop(FAILED, 'the piece %s can\'t be measured: its mesh is not at hand (%s)' % (source['name'], ', '.join(size['unknown'])),
                       code='no-measure')
        b = size['bounds']
        return [round(b[0], 2), round(b[3], 2), round(b[1], 2), round(b[4], 2), round(b[2], 2), round(b[5], 2)]

    # ---- looks for made pieces -------------------------------------------------------------------------------------
    def look(self, kind, words):
        """A look for a made wall ('wall'), floor or roof ('slab') or ground ('ground'): the one catalogue entry whose
        name holds every word of `words` (or whose mesh is exactly `words`). For ground give the full material
        path to distinguish duplicate names, e.g. 'GroundForest.Materials.GroundForest_Dirt' for a paintable
        patch. Gives {kind, name, donor, mesh, material}:
        `donor` is the source a made piece of the look is cloned from."""
        if kind not in LOOK_KINDS:
            raise Stop(USAGE, 'a look is of a wall, a slab or ground, not %r' % (kind,))
        key = 'look:%s:%s' % (kind, words)
        kept = self.kept['sources'].get(key)
        if kept and self._current(kept):
            self.used.add(key)
            return kept
        if self.looks is None: self.looks = {}
        if kind not in self.looks:
            self.looks[kind] = self._server().get('/looks/%s.json' % LOOK_KINDS[kind])['looks']
        by_material = [e for e in self.looks[kind] if kind == 'ground' and ground_material(e) == words]
        found = by_material or [e for e in self.looks[kind] if e.get('mesh') == words] or \
                [e for e in self.looks[kind] if game_scene.matches(words, e.get('name') or '')]
        exact = [e for e in found if (e.get('name') or '').lower() == words.lower()]
        found = exact or found
        if len(found) != 1:
            raise Stop(FAILED, ('no %s look matches %r' % (kind, words)) if not found else
                       ('%d %s looks match %r: %s' % (len(found), kind, words, ', '.join(sorted(e['name'] for e in found)[:10]))),
                       code='no-look', next='mapmaker looks %s %s' % (kind, words))
        entry = found[0]
        donor = self.actor(entry['map'], entry['actor'])
        look = dict(name=key, kind='look', of=kind, look=entry['name'], donor=donor['name'], mesh=entry['mesh'],
                    material=ground_material(entry) if kind == 'ground' else (entry.get('facts') or {}).get('material'),
                    parts=donor['parts'], packages=donor['packages'],
                    tool=VERSION, box=donor['box'], size=donor['size'])
        self.kept['sources'][key] = look
        self.used.add(key)
        return look


def workspace_of(sources):
    """The workspace a map's sources.json lies in (maps/<key>/sources.json)."""
    return workspace.Workspace(sources.path.parents[2])


def part_key(part):
    """The key a lighter placing is kept under: the part's map and actor (Sources.lighter)."""
    return '%s:%s' % (part['package'], game_scene.short(part['actor']))


def donor_of(source):
    """(the map in lower case, the actor) a source was read from: its `donor`, or its first part's for a source kept
    before donors were."""
    package, actor = source.get('donor') or (source['parts'][0]['package'], source['parts'][0]['actor'])
    return package.lower(), game_scene.short(actor)


# ---- commands ------------------------------------------------------------------------------------------------------

def source_line(source):
    b = source['box']
    return '%-44s %6.0f x %6.0f x %5.0f   x %.0f..%.0f  y %.0f..%.0f  z %.0f..%.0f  (%d part%s, %s)' % (
        source['name'][:44], *source['size'], *b, len(source['parts']), '' if len(source['parts']) == 1 else 's',
        ', '.join(sorted(source['packages'])))


def run_resolve(args):
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    result = Result('sources resolve', args.key)
    resolved = {}
    with workspace_server.session(ws, timeout=600) as client:
        sources = Sources(folder.sources_file, client)
        for ref in args.piece:
            try:
                # (a library name with --prefer: that map's placing where it has one, as ctx.sources.name(ref, prefer=...))
                plain = args.prefer and ':' not in ref and not ref.startswith('set:') and not ref.startswith('look:')
                source = resolved[ref] = sources.name(ref, prefer=args.prefer) if plain else sources.get(ref)
                result.note('resolved', source_line(source), ref)
            except Stop as stop:
                result.error(stop.code or 'no-piece', stop.message, ref)
        for words in sources.fallbacks.values():
            result.warn('other-map', words)
        for words in sources.dropped.values():
            result.warn('lighter-dropped', words)
        if not args.piece:
            for name, source in sorted(sources.kept['sources'].items()):
                lookup = source.get('lookup')
                if not sources._current(source):
                    result.warn('stale', '%s was resolved from another version of its map: it is resolved again when next used' % name, name)
                elif isinstance(lookup, dict) and not sources._stands(lookup, sources._lookup(lookup.get('asked'), lookup.get('prefer'))):
                    result.warn('stale', '%s was looked up before %s was prepared, exported again or read anew: it is looked up '
                                'again when next used' % (name, lookup.get('prefer') or 'the library'), name)
                else:
                    result.note('kept', source_line(source), name)
        sources.save()
    result.data['sources'] = resolved
    result.summary = 'Each box is about the piece\'s pivot, upright and unturned, in game units (a tile is 96, a level 64).'
    return result


MATERIAL_SCAN_SECONDS = 1800       # the longest a material index scan is followed (a cold one takes about a minute)
MATERIAL_ONLY = ('setting', 'tiles', 'on', 'scan', 'mine')


def ground_material(entry):
    return entry.get('material') or (entry.get('facts') or {}).get('material')


def run_looks(args):
    if args.kind == 'material':
        return run_materials(args)
    given = [f for f in MATERIAL_ONLY if getattr(args, f, None)]
    if given:
        raise Stop(USAGE, '--%s is for mapmaker looks material only' % given[0],
                   next='mapmaker looks %s %s' % (args.kind, ' '.join(args.words)))
    ws = workspace.current(args)
    result = Result('looks', args.kind)
    with workspace_server.session(ws) as client:
        looks = client.get('/looks/%s.json' % LOOK_KINDS[args.kind])['looks']
    if args.kind in ('ground', 'slab'):
        import paint_ops

    def floor(e):
        can = paint_ops.floor_support(e.get('mesh'))
        if can['supported'] and (can['package'] != e.get('map') or can['actor'] != game_scene.short(e.get('actor') or '')):
            return dict(supported=False, reason='This donor has no verified floor wear recipe.')
        return can

    def words(e):
        material = ground_material(e) if args.kind == 'ground' else ''
        tags = ''
        if material:
            can = paint_ops.support(material, e.get('mesh') or '')
            if can['supported']:
                tags = 'paint texture baked ' + ' '.join(can['layers'] + can['modes'])
        if args.kind == 'slab' and floor(e)['supported']:
            tags = 'paint wear ' + floor(e)['layers'][0]
        return '%s %s %s %s' % (e.get('name') or '', e.get('setting') or '', material or '', tags)

    found = [e for e in looks if game_scene.matches(' '.join(args.words), words(e))]
    lines, rows = [], []
    for e in sorted(found, key=lambda e: (e.get('setting') or '', e.get('name') or ''))[:args.limit]:
        row = {k: e.get(k) for k in ('name', 'setting', 'mesh', 'map', 'lwrOnly')}
        rows.append(row)
        size = (e.get('facts') or {}).get('size')
        size = ('%.0f long, %.0f high, %.0f thick' % (size['length'], size['height'], size['thickness']) if isinstance(size, dict)
                else ' x '.join('%.0f' % v for v in size) if size else '')
        lines.append('%-46s %-26s %s%s' % ((e.get('name') or '')[:46], (e.get('setting') or '')[:26], size, '  LWR only' if e.get('lwrOnly') else ''))
        if args.kind == 'ground':
            material = ground_material(e)
            can = paint_ops.support(material, e.get('mesh') or '')
            row.update(material=material, surfacePaint=can)
            lines[-1] += '  %s' % (material or '')
            if can['supported']:
                can['textureBrush'] = True
                lines[-1] += '  Paint top (texture brush)'
                if 'earth' in can['layers']:
                    lines[-1] += '  earth, grass, leaves · ' + ', '.join(can['modes'])
        if args.kind == 'slab':
            row['surfacePaint'] = can = floor(e)
            if can['supported']:
                lines[-1] += '  Paint top (%s)' % can['layers'][0]
    if len(found) > args.limit: lines.append('... and %d more (add a word, or --limit)' % (len(found) - args.limit))
    result.data['looks'] = rows
    result.summary = '\n'.join(lines) if lines else 'No look matches.'
    return result


def ensure_materials(client, scan=False, wait=MATERIAL_SCAN_SECONDS):
    """The state of the index of the game's materials (GET /materials.json); with `scan`, made or brought up to date
    first (POST /materials/scan, followed). Stop when the server has no such index or it is not made."""
    try:
        status = client.get('/materials.json')
    except EditorError as error:
        if error.missing:
            raise Stop(UNAVAILABLE, 'this editor has no index of the game\'s materials', code='no-material-index',
                       next='update the editor: this one is older than its index of the game\'s materials')
        raise
    if scan and (not status.get('ready') or status.get('stale') or status['scan'].get('state') == 'running'):
        progress('reading the materials of every map of the install (about a minute, once; then only what changes)')
        if status['scan'].get('state') != 'running':
            client.post('/materials/scan')

        def done(answer):
            if answer.get('state') == 'failed':
                raise Stop(FAILED, 'the material index could not be made: %s' % (answer.get('error') or 'the scan failed'),
                           code='material-scan-failed')
            return answer.get('state') != 'running'
        said = []

        def step(answer):
            line = '  %(what)s %(done)d/%(total)d' % answer['progress'] if answer.get('progress') else None
            if line and line not in said[-1:]:
                said.append(line)
                progress(line)
        try:
            client.follow('/materials/scan.json', done, wait, every=3, progress=step)
        except TimeoutError as error:
            raise Stop(FAILED, str(error), next='mapmaker looks material --scan again: the reading goes on in the server')
        status = client.get('/materials.json')
        if status['scan'].get('state') == 'cancelled':
            raise Stop(FAILED, 'the scan of the game\'s materials was cancelled; what it read is kept',
                       next='mapmaker looks material --scan')
    if not status.get('ready'):
        raise Stop(UNAVAILABLE, 'the index of the game\'s materials has not been built in this workspace\'s cache',
                   code='materials-not-scanned', next='mapmaker looks material --scan (it reads every map of the install '
                   'once, about a minute; then only what changes)')
    return status


def material_line(e):
    repeat = e.get('repeat') or {}
    tiling = e['tiling']['kind'] + (' %.0fx%.0f' % (repeat['u'], repeat['v']) if repeat.get('u') and repeat.get('v') else '')
    fit = e.get('fitness')
    # (with --on wall|floor|ground: offered there, and on what it rests: played, measured or inferred; its break)
    use = ('offered (%s)%s' % (fit['evidence'], ', breaks to its twin' if fit.get('destroyed') else '')) if fit else None
    return '%-58s %-17s %s %s%s' % (
        e['path'][:58], tiling[:17], use or 'plain %-9s frac %-9s' % (e['support']['plain'], e['support']['fracturing']),
        ', '.join(e['tags'][:2])[:40], '  (imported maps only)' if e.get('imported') else '')


def _paint_list(client, args):
    """Use the same selection as the editor, including individual layers of a game blend."""
    answer = client.post('/materials/offer.json', dict(on='paint'))
    rows = []
    for row in answer['rows']:
        if row['status'] != 'offered' or args.tiles and row.get('tiling') != 'tiles':
            continue
        tags = ' '.join(row.get('tags', []))
        if args.setting and args.setting.lower() not in tags.lower():
            continue
        if game_scene.matches(' '.join(args.words), ' '.join([row['path'], row['name'], row['kind'], tags])):
            rows.append(dict(row, brush=dict(game=row['path'])))
    return dict(entries=rows[:max(1, args.limit)], total=len(rows), stale=answer.get('stale'), summary=answer.get('summary'))


def run_materials(args):
    """mapmaker looks material: the game's materials by name, from the server's index of them (with --mine, the
    workspace's own materials made from pictures: material_commands.run_mine)."""
    if getattr(args, 'mine', False):
        import material_commands
        return material_commands.run_mine(args)
    ws = workspace.current(args)
    result = Result('looks', 'material')
    with workspace_server.session(ws) as client:
        status = ensure_materials(client, scan=args.scan)
        found = (_paint_list(client, args) if args.on == 'paint' else
                 client.post('/materials/search.json', dict(words=' '.join(args.words), setting=args.setting,
                                                             tiles=bool(args.tiles), on=args.on, limit=args.limit)))
    stale = found.get('stale') or status.get('stale')
    if stale:
        changed = len(stale.get('changed') or []) + len(stale.get('missing') or []) + len(stale.get('gone') or [])
        result.warn('materials-stale', 'the install changed since the index was made (%d map%s%s): what it says of '
                    'those may be out of date' % (changed, '' if changed == 1 else 's',
                                                  ', ' + ', '.join(stale['inputs']) if stale.get('inputs') else ''),
                    next='mapmaker looks material --scan')
    import paint_ops
    if args.on == 'paint':
        rows = found['entries']
        result.data.update(materials=rows, total=found['total'], index=found.get('summary'))
        lines = [r['path'] + ('  picture' if r.get('picture') else '  ' + r['name']) for r in rows]
        if found['total'] > len(rows):
            lines.append('... and %d more (add a word, or --limit)' % (found['total'] - len(rows)))
        result.summary = ('\n'.join(lines) if lines else 'No brush material matches.') + (
            '\nUse the brush field as stroke.source on one ground top. Paint uses the opaque picture '
            'without animation, transparency or glow. For Workshop materials use --mine.')
        return result
    # Keep each index entry, including its own paint colour, intact.
    paint = {e['path']: paint_ops.support(e['path']) for e in found['entries']}
    result.data['surfacePaint'] = paint
    lines = [material_line(e) + ('  Paint on the original ground look (earth, grass, leaves)' if paint[e['path']]['supported'] else '')
             for e in found['entries']]
    if found['total'] > len(found['entries']):
        lines.append('... and %d more (add a word, or --limit)' % (found['total'] - len(found['entries'])))
    result.data.update(materials=found['entries'], total=found['total'], index=found.get('summary'))
    result.summary = ('\n'.join(lines) if lines else 'No material matches.') + (
        ('\nEach is offered on a made %s by the rule the Build keeps: name one on a zone of the piece (a generator\'s '
         'materials=, or a change list\'s material operation); a tiling one runs on across joins at its repeat.' % args.on)
        if args.on in ('wall', 'floor', 'ground') else
        '\nA material is named by its path; support says whether the game draws it on a plain or a fracturing piece '
        '(played, measured, untested, incompatible or unknown). --on wall, floor or ground lists those a made piece of that '
        'kind takes on its zones (a generator\'s materials=, a change list\'s material operation). '
        'Use --on paint for available brush sources.')
    return result


def add_commands(commands):
    commands.group('sources', 'The pieces a map copies from: resolved and measured')
    p = commands.leaf('resolve', run_resolve, 'Resolve pieces for a map and print each one\'s measured box', group='sources',
                      description='Find a placing to copy for each named piece and measure the box a copy takes, keeping both in '
                      'maps/<key>/sources.json. A piece is a library name (as mapmaker library prints it) or Map:Actor. With no '
                      'piece, list what the map has resolved. A generator resolves what it names by itself; this is for '
                      'reading sizes while laying a map out.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('piece', nargs='*', help='library names, or Map:Actor')
    p.add_argument('--prefer', metavar='<map>', help='take each library name\'s placing in this map where it has one (as a '
                   'generator\'s ctx.sources.name(name, prefer=map)); a name it does not place is taken from another map, '
                   'and that is said')
    p = commands.leaf('looks', run_looks, 'List the looks a made wall, floor or ground can take, or the game\'s materials',
                      description='List the catalogue of looks for pieces made from numbers: each one\'s name (what a generator '
                      'asks for), its setting and its size. Ground results include the material path and paint '
                      'support. Use mapmaker looks ground paint for terrain or mapmaker looks slab paint for floor wear. '
                      'With material, search every material of the game\'s maps by '
                      'its path, root, tags or tiling, from an index the server makes once (--scan): its tiling and '
                      'repeat, and whether the game draws it on a plain or a fracturing piece; --on wall, floor or ground '
                      'lists those the Build puts on a zone of a made piece of that kind (its look\'s own stays where '
                      'none is named).')
    p.add_argument('kind', choices=sorted(LOOK_KINDS) + ['material'],
                   help='wall, slab (floors and roofs), ground, or material (the game\'s materials by name)')
    p.add_argument('words', nargs='*', help='words the name or setting (for material: the path, root or tags) must hold (any case)')
    p.add_argument('--limit', type=int, default=60)
    p.add_argument('--setting', metavar='<words>', help='material: only those with a tag holding these words (brick, '
                   'industrial, floor: tiles)')
    p.add_argument('--tiles', action='store_true', help='material: only those that tile (a repeat its uses agree on)')
    p.add_argument('--on', choices=('plain', 'fracturing', 'wall', 'floor', 'ground', 'paint'),
                   help='material: plain or fracturing, those the game draws on that kind of piece (played or measured); '
                   'wall, floor (and roof) or ground, those a made piece of that kind takes on its zones. '
                   'Use paint for game pictures to use as stroke.source on any ground patch, block or ramp.')
    p.add_argument('--scan', action='store_true', help='material: make the index first, or bring it up to date (reads '
                   'every map of the install once, about a minute; then only what changed)')
    p.add_argument('--mine', action='store_true', help='material: the workspace\'s own materials made from pictures '
                   '(mapmaker asset new material), each with its revision, repeat and the uses it is built for, named '
                   'on a zone as {asset, revision}')
