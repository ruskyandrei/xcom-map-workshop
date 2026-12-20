"""A prefab written as a document: what a generator builds a prefab of its own with (the agent map making plan,
sections 4 and 5.2), as map_doc.py builds a project.

    p = ctx.prefab('Yard Workshop', (8, 6))                         # map_generator's hook: make(ctx, name, tiles)
    p.copy('AlienCrate', 2 * 96 + 48, 96 + 48, 0, deg=90)           # a piece's pivot at a place, turned
    p.like('URB_Bar:XComLevelActor_158', anchor=(1210, -340, 0), target=(96, 0, 0))   # as its map has it about a point
    brick = ctx.sources.look('wall', 'Core 256 Facade')
    p.wall(brick, 0, 0, 0, 0, 8 * 96, height=256, openings=[dict(x0=96, x1=192, z0=0, z1=200)])
    p.cover('low', 96, 192, 0, 96, 96)
    p.point(384, 288, 220, (255, 214, 170), 1.2, 512)
    p.building('Workshop', [[[0, 0, -10, 768, 576, 204]], [[0, 0, 204, 768, 576, 460]]])
    p.save()                                                         # then ctx.paste('Yard Workshop', ...) places it

Prefab space is the editor's (research/editor-contracts.md, "Prefab builder documents"): x and y across, z up, in game
units, its origin a tile corner at the prefab's ground, its footprint `tiles` (whole tiles) from there. The editor's
own saves put the footprint's lowest tile corner at the origin, so a prefab is laid out from (0, 0) toward +x and +y.
Nothing is rounded: a place between tiles stays where the generator put it, and a turn is any number of degrees.

Pieces are resolved through the map's `piece_sources.Sources` (a library name, 'Map:Actor', a source, or a look for
a piece made from numbers) and written by the same rule a project's copies are (`copy_records`). Everything that must
stay the same from run to run is kept on the object: the prefab's id (the library's prefab of that name, or one made
from the name), its actors' names from its own counter, its groups' and buildings' ids from its id and the order they
were made in. So the same generator writes the same prefab, and two prefabs made in one process cannot change each
other.

`save()` sends the whole document to the workspace's server (PUT /prefabs/<id>/prefab.json), which checks it as the
editor's own save is checked and answers the size it measured; the document is first checked here by the same rule
(tools/viewer/prefabs.py `validate`), so a bad number is named before anything is sent. It saves with the revision
the prefab had when this object was made (0 for a new one): a prefab saved by hand in the meantime is a conflict, not
overwritten.
"""
import copy
import json
import math
import uuid

import paths
paths.use('viewer', 'editor')

from command_results import CONFLICT, FAILED, UNAVAILABLE, Stop
from editor_client import EditorError
import game_scene
from piece_sources import P, bodied, copy_records, durability_field, yaw, zoned

TILE, LEVEL = game_scene.TILE, game_scene.LEVEL
NAMESPACE = uuid.UUID('6f1d2c1e-0000-4000-8000-00000000fab0')
SERVER_KEYS = ('revision', 'savedAt', 'file')       # what the server writes of a saved prefab (`created` is kept)
# a cover block's [bottom, top] about its floor, as the editor's cover recipe has them (map_doc.py's); an invisible
# floor ('floor') has none
COVER_HEIGHTS = {'low': [-12.0, 84.0], 'high': [-12.0, 96.0], 'block': [-12.0, 96.0]}
COVER_ACTORS = {'low': 'CoverBlock', 'high': 'CoverBlock', 'block': 'Blocker', 'floor': 'InvisibleFloor'}
BUILDING_KINDS = ('building', 'ufo')


def turned_box(box, x, y, z, deg):
    """A box [x0, x1, y0, y1, z0, z1] about a pivot, turned `deg` about the vertical and moved to (x, y, z)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    xs, ys = [], []
    for a in box[0:2]:
        for b in box[2:4]:
            xs.append(x + a * c - b * s)
            ys.append(y + a * s + b * c)
    return [min(xs), max(xs), min(ys), max(ys), z + box[4], z + box[5]]


def prefab_path(prefab_id):
    return '/prefabs/%s/prefab.json' % prefab_id


def library(client):
    """The workspace's prefab library as its server lists it: [{id, name, revision, tiles, pieces, ...}]."""
    return client.get('/prefabs.json').get('prefabs') or []


class Prefab:
    def __init__(self, name, tiles, sources, client=None, prefab_id=None, keep=None, scene=None, assets=None):
        """`name`: the prefab's name in the library; `tiles`: its footprint (x, y) in whole tiles from the origin;
        `sources`: the map's piece_sources.Sources; `client`: the workspace's server (an EditorClient), needed to
        save; `prefab_id`: an id to save under (default: the library's prefab of that name, else one made from the
        name); `keep`: a folder where the saved prefab this one replaces is kept first (a generator's run folder);
        `scene`: the map's export and `assets`: the workspace's models (model_assets.Assets), which `model` places."""
        if not isinstance(name, str) or not name.strip() or len(name) > 120 or any(ord(c) < 32 for c in name):
            raise ValueError('a prefab\'s name is 1 to 120 characters, with no control characters: %r' % (name,))
        tiles = list(tiles)
        if len(tiles) != 2 or not all(isinstance(t, int) and not isinstance(t, bool) and t >= 1 for t in tiles):
            raise ValueError('a prefab\'s footprint is two whole numbers of tiles, each 1 or more: %r' % (tiles,))
        self.name, self.tiles, self.sources, self.client, self.keep = name, tiles, sources, client, keep
        self.scene, self.assets = scene, assets
        # (who the prefab is, and the revision this edit starts from: read once, here, so a save made by hand while
        # the generator runs is a conflict at save())
        self.id, self.base_revision, self.created = self._identity(prefab_id)
        self.namespace = uuid.uuid5(NAMESPACE, self.id)
        self.serial = 0         # the actors' counter: each piece's name is its source's with _copy<serial>
        self.n = 0              # the groups' and buildings' counter: their ids come from it and the prefab's id
        self.pieces, self.groups, self.buildings = [], [], []
        self.packages = {}      # each map a piece is copied from: its SHA-256 where known, else None
        self.pairs = []         # a cover block with the breakable pieces it stands for: groups of their own
        self.tags = {}          # actor -> what it is, for the checks
        self.boxes = {}         # actor -> its box in prefab space, where the document knows it
        self.notes = []         # (code, words): what a saved look given to a wall could not give (look_commands.given)
        self.saved = None       # what the last save() answered

    # ---- who it is ------------------------------------------------------------------------------------------------
    def _identity(self, given):
        """(id, revision to save over or None when not known yet, created) of the prefab this one writes."""
        made = str(uuid.uuid5(NAMESPACE, 'prefab:' + self.name))
        if self.client is None:
            return given or made, None, None
        if given is None:
            same = [p for p in library(self.client) if p.get('name') == self.name]
            if len(same) > 1:
                raise Stop(CONFLICT, 'the workspace\'s prefab library has %d prefabs called %r (%s): say which by its id'
                           % (len(same), self.name, ', '.join(p['id'] for p in same)), code='prefab-name')
            given = same[0]['id'] if same else made
        current = self._current(given)
        return given, (current or {}).get('revision', 0), (current or {}).get('created')

    def _current(self, prefab_id):
        """The saved prefab of that id, or None when the server says it has none."""
        try:
            return self.client.get(prefab_path(prefab_id))
        except EditorError as error:
            if error.missing: return None
            raise

    # ---- names ------------------------------------------------------------------------------------------------------
    def _id(self):
        self.n += 1
        return str(uuid.uuid5(self.namespace, str(self.n)))

    def _actor(self, base):
        self.serial += 1
        return '%s_copy%d' % (base if '.' in base else P + base, self.serial)

    def _donors(self, packages):
        for package, digest in packages.items():
            if digest or package not in self.packages:
                self.packages[package] = digest

    # ---- copies of the game's pieces ---------------------------------------------------------------------------------
    def copy(self, source, x, y, z=0, deg=0, tag=None, flags=None, state=None, pitch=0, roll=0, hides=False, durability=None):
        """A copy of a piece, its pivot at (x, y, z), turned `deg` about the vertical. `source`: a source of the
        map's sources, a library name or 'Map:Actor'. An assembly's parts keep their places about the first part.
        `flags` (walking, cover, sight, floor, mouse: true or false) and `state` ('damaged' or 'destroyed') go on each
        record as given; `hides`: listed with its building's floor though it collides with nothing.
        `durability` on the first piece is 'default', 'indestructible' or 1 to 2147483647 HP. Gives the actors made."""
        source = self.sources.get(source)
        parts = source['parts']
        if len(parts) == 1:
            lighter = self.sources.lighter(parts[0])
            if lighter: parts = [lighter]
        link = None
        records = copy_records(parts, x, y, z, deg, self._actor, pitch, roll, durability)
        if len(parts) > 1 and source.get('kind') != 'set':
            # (as the editor tags a copied assembly: its map prefab's name where it has one, a car's)
            link = 'copy%d:%s' % (self.serial, parts[0].get('prefab') or game_scene.short(parts[-1]['actor']))
        self._donors(source.get('packages') or {})
        for part in parts:
            self._donors({part['package']: (source.get('packages') or {}).get(part['package'])})
        box = turned_box(source['box'], x, y, z, deg) if source.get('box') else None
        made = []
        for record in records:
            record['prefab'] = link
            if flags: record['flags'] = dict(flags)
            if state: record['state'] = state
            if hides: record['hidesWithFloor'] = True
            self.pieces.append(record)
            made.append(record['actor'])
            self.tags[record['actor']] = tag or source['name']
            if box: self.boxes[record['actor']] = box
        return made

    def like(self, source, anchor, target, deg=0, **more):
        """A copy standing as its map has it about `anchor` (a place in that map, game units), put about `target` (a
        place in the prefab) and turned `deg` about the vertical there: a piece and its neighbours of a map copied
        together, by one anchor. Its own tilt is kept. Gives the actors made."""
        source = self.sources.get(source)
        first = source['parts'][0]
        dx, dy, dz = (first['loc'][k] - anchor[k] for k in range(3))
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        unit = 360 / 65536
        return self.copy(source, target[0] + dx * c - dy * s, target[1] + dx * s + dy * c, target[2] + dz,
                         first['rot'][1] * unit + deg, pitch=first['rot'][0] * unit, roll=first['rot'][2] * unit, **more)

    def local_box(self, source, deg=0):
        """The source's measured box about its pivot at a turn: ([x0, y0, z0], [x1, y1, z1])."""
        b = turned_box(self.sources.get(source)['box'], 0, 0, 0, deg)
        return [b[0], b[2], b[4]], [b[1], b[3], b[5]]

    def durability(self, actor, value):
        """Set one prefab piece's durability, including any member returned by p.copy.
        Use 'default' to restore the original, 'indestructible' or an integer from 1 to 2147483647 HP.
        For a map piece use d.feature('durability', target='added:' + actor, value=value)."""
        from project_view import View
        entry = View(dict(added=self.pieces)).resolve('added:' + actor)
        if entry.durability is None:
            raise ValueError('Choose a destructible prop, door, fracturing piece, made wall or slab.')
        field = durability_field(value)
        if field:
            entry.record.update(field)
        else:
            entry.record.pop('durability', None)

    # ---- pieces made from numbers ------------------------------------------------------------------------------------
    def _made(self, look, generated, x, y, z, deg, tag, flags=None, blasts=None, further=None, pitch=0, roll=0, box=None,
              hides=False, durability=None):
        strength = durability_field(durability)
        # (a look carries its donor's parts as resolved with it: taken as they are, not looked up again by name)
        donor = self.sources.get(look if isinstance(look, dict) and look.get('parts') else
                                 look['donor'] if isinstance(look, dict) and look.get('donor') else look)
        part = donor['parts'][0]
        actor = self._actor(part['actor'])
        if blasts: generated['blasts'] = blasts         # (a made piece's blasts are part of what it is made from)
        if further is not None and blasts: generated['breaksFurther'] = further
        record = {'actor': actor, 'from': {'package': part['package'], 'level': 'base', 'actor': part['actor']},
                  'components': [part['component']], 'location': [x, y, z], 'rotation': [yaw(pitch), yaw(deg), yaw(roll)],
                  'prefab': None, 'partner': None, 'generated': generated, **strength}
        if flags: record['flags'] = dict(flags)
        if hides: record['hidesWithFloor'] = True
        self._donors({part['package']: (donor.get('packages') or {}).get(part['package'])})
        self.pieces.append(record)
        self.tags[actor] = tag
        if box: self.boxes[actor] = turned_box(box, x, y, z, deg)
        return actor

    def wall(self, look, x, y, z, deg, length, height=256, openings=(), blasts=None, tag='wall', thick=8, x0=0, bottom=-16,
             tall='repeat', sides=None, across=None, flags=None, durability=None, materials=None, trims=None, fragments=None, cap=None):
        """A wall made from numbers in a wall look (sources.look('wall', ...)), drawn from (x, y, z) toward `deg` for
        `length`, `thick` to each side of that line (or `across`: [y0, y1] about it), from `bottom` to `height` about
        z. `openings`: [{x0, x1, z0, z1}] (or (x0, x1, z0, z1)) along it. `sides`: what each face shows; face A is the
        one toward +y of a wall drawn toward +x.
        The wall keeps stripes aligned across its fragments and corner posts, including scaled brick textures.
        `cap` adds a coping that breaks with the wall. Give height and optional overhang on each face,
        start and end extensions in game units, for example {'height': 12, 'overhang': 5, 'end': 6}.
        `durability` is 'default', 'indestructible' or 1 to 2147483647 HP per fragment. `materials`: game materials
        on its zones by path, {'A': path, 'B.band': path, 'A.trim': path, 'trim': path, 'inside': path}
        (piece_sources.zoned). `trims`: each face's trims apart from what it shows ({'A': 'none'}, a side of its own look
        or {'look': a look, 'side': 'A'}); `fragments`: 'smaller' or 'larger' pieces than its look's (piece_sources.bodied). A
        saved look (ctx.assets.look(<id>)) makes it in its base look and gives it the look, as d.wall does."""
        import look_commands
        look, saved = look_commands.wall_look(self.sources, look)
        y0, y1 = across if across is not None else (-thick, thick)
        holes = [dict(o) if isinstance(o, dict) else dict(zip(('x0', 'x1', 'z0', 'z1'), o)) for o in openings]
        g = {'kind': 'fracWall', 'version': 5,
             'wall': {'x0': x0, 'x1': length, 'openings': holes, 'seed': 100000 + self.serial + 1, 'free': 1,
                      'y0': y0, 'y1': y1, 'z0': bottom, 'z1': height, 'tall': tall, 'look': {'mesh': look['mesh'], 'measure': 1}}}
        if saved: g = look_commands.given(g, saved, tag, self.notes)
        if sides: g['wall']['sides'] = dict(sides)
        from piece_sources import capped_box
        g = bodied(zoned(g, materials, tag), trims, fragments, tag, cap)
        box = capped_box([x0, length, y0, y1, bottom, height], cap)
        return self._made(look, g, x, y, z, deg, tag, flags=flags, blasts=blasts, box=box,
                          durability=durability)

    def slab(self, look, x, y, z, sx, sy, holes=(), blasts=None, tag='slab', z0=-2, z1=2, further=None, mapping=None, deg=0,
             durability=None, materials=None):
        """A floor or roof made from numbers in a slab look (sources.look('slab', ...)): sx by sy from its corner
        (x, y), from z + z0 to z + z1. `holes`: [{x0, x1, y0, y1}] in it.
        `durability` is 'default', 'indestructible' or 1 to 2147483647 HP per fragment.
        Custom HP lets a held slab break in battle. `materials`: game materials on its 'top' and 'underside' by path
        (piece_sources.zoned).
        Restaurant wood starts clean even on a single large slab.
        Copy an original piece with `copy` to keep its painted scorch marks."""
        s = {'x0': 0, 'x1': sx, 'y0': 0, 'y1': sy, 'holes': [dict(h) for h in holes], 'seed': 200000 + self.serial + 1, 'free': 1,
             'z0': z0, 'z1': z1, 'look': {'mesh': look['mesh'], 'measure': 1}}
        if mapping: s['mapping'] = mapping
        return self._made(look, zoned({'kind': 'fracSlab', 'version': 4, 'slab': s}, materials, tag), x, y, z, deg, tag, blasts=blasts,
                          further=further, box=[0, sx, 0, sy, z0, z1], durability=durability)

    def ground(self, look, x, y, z, sx, sy, shape='patch', z0=-5, z1=3, tag='ground', mapping=None, deg=0, extra=None, flags=None,
               materials=None):
        """Ground made from numbers in a ground look (sources.look('ground', ...)): a `shape` ('patch' is a flat one)
        sx by sy from its corner (x, y), from z + z0 to z + z1. `materials`: a game material on its 'top' (its sides
        too) by path (piece_sources.zoned)."""
        g = {'shape': shape, 'x0': 0, 'x1': sx, 'y0': 0, 'y1': sy, 'free': 1, 'z0': z0, 'z1': z1,
             'look': {'mesh': look['mesh'], 'material': look.get('material'), 'measure': 1}}
        if mapping: g['mapping'] = mapping
        if extra: g.update(extra)
        return self._made(look, zoned({'kind': 'ground', 'version': 5, 'ground': g}, materials, tag), x, y, z, deg, tag, flags=flags,
                          box=[0, sx, 0, sy, z0, z1])

    def paint(self, actor, stroke, *, snap='off', dry_run=False, chart=None, palette=None):
        """Paint over the selected texture on one ground patch, block or ramp.
        Use {'op':'paint','source':{'asset':'sand','revision':1},'paths':[[[120,96]]]} for a Workshop picture.
        Use source={'game':'Package.Group.Name'} for a game picture. Find brush references with
        mapmaker looks material --on paint or --mine. Optional mapping={'mode':'size','u':192,'v':192,'turn':0}.
        New sources add layers. Reuse a saved layer id from paint inspect. Erase reveals the original base.
        A brush takes the opaque picture. Animation, transparency and glow are omitted.
        For joined original GroundForest_Dirt tops pass [first, second, ...] with matching world size mapping.
        Use local XY of the first piece or, on slopes under 60 degrees, X from x0 by distance uphill and local Y.
        On original Balcony Low floors use layer char. On Pier AWH Floor Sub use clean. Neither takes smooth.
        On ground shells choose chart='part:0:skin:0:top' from paint inspect. Use local XY after the part transform.
        Set palette={'mode':'tiled','layers':[{'id':'earth','source':{'asset':'gravel','revision':1}}]}
        on Rock Plateaus. Or use baked mode on flat GroundForest with layers grass, earth, optionally leaves.
        Use {'op':'palette'} with a replacement palette to change pictures while keeping existing strokes.
        On a painted native or tiled piece use {'op':'detail','detail':'fine'} for coarse, standard or fine output.
        Example stroke {'op':'paint', 'layer':'earth', 'paths':[[[48,96],[600,384]]], 'size':[192,192]}.
        Each path holds [x,y] points. One point is a dab. Defaults are ellipse, full diameters [192,192],
        turn 0 degrees, strength 1 and hardness 0.5. Or use shape 'rectangle'. Native layers are earth, grass and leaves.
        Optional variation={'amount':0.4,'size':48}, scatter={'spacing':96,'jitter':0.2}, seed=7 inside stroke.
        Omit layer for erase or smooth. Smooth one top at a time without scatter (spacing defaults to 12).
        Fill takes op and source or layer. Reset is {'op':'reset'}. Snap off keeps fractions. Fine and tile step
        both diameters, turns and offsets from the first hit. Returns the resolved stroke, affected bounds
        and estimated mesh cost. dry_run=True changes nothing."""
        import paint_ops
        return paint_ops.draw(self.pieces, actor, stroke, snap, dry_run, chart, palette, self.assets)

    def shell(self, donor, shell, x, y, z, deg=0, tag='shell', flags=None, hides=False, check=True):
        """A made shape: its numbers `shell` (tools/shapes/make.py's shell(...)) cloned from `donor`, a plain piece of
        a map, its frame at (x, y, z) turned `deg`. Checked first by the compiler's own rule, as the Build builds it:
        ValueError with its reasons where it is refused, unless check is False."""
        g = {'kind': 'shell', 'version': 1, 'shell': shell}
        box = None
        if check:
            paths.use('shapes')
            import make
            report = make.check_record({'generated': g})
            if not report['ok']:
                raise ValueError('%s: the made shape is refused: %s' % (tag, '; '.join('%s: %s' % e for e in report['errors'])))
            box = report.get('box')
        return self._made(donor, g, x, y, z, deg, tag, flags=flags, box=box, hides=hides)

    def model(self, asset, x, y, z, deg=0, scale=None, tag=None, flags=None, hides=False, durability=None):
        """A model of the workspace's assets (`mapmaker asset list`), its pivot at (x, y, z) in prefab space, turned
        `deg`, `scale` [sx, sy, sz] its placement's own (a negative one mirrors), as map_doc's Doc.model places one:
        checked by the compiler's rule and against the workspace's assets (ValueError with the reason). The copy it is
        built on is the compiler's choice in the map it is pasted on; nothing of the hint's map is listed among the
        prefab's donors, so a prefab never asks for a map because of a model. It breaks as its asset says;
        `durability` goes over the asset's hit points, as Doc.model's. Gives the actor made."""
        if self.assets is None or self.scene is None:
            raise ValueError('%s: a model is placed from the workspace\'s assets on a map\'s piece, and this prefab was '
                             'given %s' % (tag or asset, 'no assets' if self.assets is None else 'no map'))
        try:
            g = self.assets.request(asset, scale)
            hint, component = self.assets.hint(self.scene)
        except ValueError as error:
            raise ValueError('%s: the model is refused: %s' % (tag or asset, error))
        actor = self._actor(hint['actor'])
        record = {'actor': actor, 'from': hint, 'components': [component], 'location': [x, y, z],
                  'rotation': [0, yaw(deg), 0], 'prefab': None, 'partner': None, 'generated': g}
        if flags: record['flags'] = dict(flags)
        if hides: record['hidesWithFloor'] = True
        record.update(durability_field(durability))
        self.pieces.append(record)
        self.tags[actor] = tag or asset
        box = self.assets.box(g)
        if box: self.boxes[actor] = turned_box(box, x, y, z, deg)
        return actor

    # ---- lights, effects, sounds, cover ------------------------------------------------------------------------------
    def point(self, x, y, z, color, brightness, radius, falloff=2, tag='light'):
        """A point light: `color` three whole numbers 0 to 255."""
        actor = self._actor('PointLight')
        self.pieces.append({'actor': actor, 'template': {'kind': 'point', 'version': 1},
                            'light': {'color': list(color), 'brightness': brightness, 'radius': radius,
                                      'falloffExponent': falloff, 'enabled': True},
                            'location': [x, y, z], 'rotation': [0, 0, 0]})
        self.tags[actor] = tag
        return actor

    def spot(self, x, y, z, color, brightness, radius, outer, inner=0, falloff=2, pitch=-90, deg=0, tag='light'):
        """A spot light shining `pitch` degrees from level (-90: straight down) toward `deg`, its cone `outer`
        degrees (and `inner`) from its axis."""
        actor = self._actor('SpotLight')
        self.pieces.append({'actor': actor, 'template': {'kind': 'spot', 'version': 1},
                            'light': {'color': list(color), 'brightness': brightness, 'radius': radius, 'falloffExponent': falloff,
                                      'innerConeAngle': inner, 'outerConeAngle': outer, 'enabled': True},
                            'location': [x, y, z], 'rotation': [yaw(pitch), yaw(deg), 0]})
        self.tags[actor] = tag
        return actor

    def effect(self, package, emitter, x, y, z, deg=0, kind='effect', values=None, tag=None):
        """A copy of a map's effect ('effect'), ambient sound ('sound') or lens flare ('flare'): `emitter` is its
        actor's short name in `package`. `values`: an effect's {scale, startsOn, ...} or a sound's {radiusMin,
        radiusMax, volume, ...}, as a project's record has them."""
        if kind not in ('effect', 'sound', 'flare'):
            raise ValueError('an effect is of the kind effect, sound or flare, not %r' % (kind,))
        actor = self._actor(emitter)
        record = {'actor': actor, 'kind': kind, 'from': {'package': package, 'level': 'base', 'actor': P + game_scene.short(emitter)},
                  'location': [x, y, z], 'rotation': [0, yaw(deg), 0]}
        if values and kind != 'flare': record[kind] = dict(values)
        self._donors({package: None})
        self.pieces.append(record)
        self.tags[actor] = tag or kind
        return actor

    def cover(self, kind, x, y, z, sx, sy, heights=None, tag='cover', on=None):
        """A cover block ('low', 'high' or 'block') or an invisible floor ('floor'), its low corner at (x, y, z), sx by
        sy. `heights`: [its bottom, its top] about its floor (default: the editor's own). `on`: the breakable pieces it
        gives cover for: the block and those pieces become a group of their own that breaks together (keep them out of
        every other group)."""
        if kind not in COVER_ACTORS:
            raise ValueError('a cover block is low, high, block or floor, not %r' % (kind,))
        import map_doc
        if kind == 'floor' and heights is not None:
            raise ValueError('An invisible floor takes no heights.')
        cover = {'type': kind, 'size': [sx, sy]}
        if kind != 'floor':
            cover['heights'] = list(heights if heights is not None else COVER_HEIGHTS[kind])
        problem = map_doc.cover_problem(cover, 2)
        if problem:
            raise ValueError(problem)
        actor = self._actor(COVER_ACTORS[kind])
        self.pieces.append({'actor': actor, 'template': {'kind': 'cover', 'version': 2}, 'cover': cover,
                            'location': [x, y, z], 'rotation': [0, 0, 0]})
        if on: self.pairs.append([actor] + [a for a in on if isinstance(a, str)])
        self.tags[actor] = tag
        low, high = cover.get('heights', [0, 0])
        self.boxes[actor] = [x, x + sx, y, y + sy, z + low, z + high]
        return actor

    # ---- buildings and groups ----------------------------------------------------------------------------------------
    def building(self, name, floors, kind='building', cursor=False):
        """A building: its floors from the bottom, each a list of boxes [x0, y0, z0, x1, y1, z1] in prefab space (the
        cutaway hides a floor's pieces above the cursor's floor). Gives its id, for a group."""
        if kind not in BUILDING_KINDS:
            raise ValueError('a building is of the kind building or ufo, not %r' % (kind,))
        record = {'id': self._id(), 'name': name, 'kind': kind, 'floors': [{'boxes': [list(b) for b in floor]} for floor in floors]}
        if cursor: record['cursorFloors'] = True
        self.buildings.append(record)
        return record['id']

    def group(self, actors=(), together=False, buildings=(), groups=(), locked=None):
        """A group of the prefab's pieces, buildings and groups (two members at least). `together`: they break
        together. Group only what must break together or move as one thing. Gives its id."""
        members = [{'added': a} for a in actors] + [{'building': b} for b in buildings] + [{'group': g} for g in groups]
        if len(members) < 2:
            raise ValueError('a group holds two members at least: %r' % (members,))
        record = {'id': self._id(), 'breakTogether': bool(together), 'members': members}
        if locked is not None: record['locked'] = bool(locked)
        self.groups.append(record)
        return record['id']

    # ---- out ---------------------------------------------------------------------------------------------------------
    def document(self):
        """The prefab as the editor saves it, in the schema it writes now, checked whole by the server's own rule
        (ValueError naming what is wrong)."""
        import prefabs
        from projects import ProjectError
        held = {m.get('added') for g in self.groups for m in g['members']}
        for pair in self.pairs:     # last, so no other record's id moves
            if held & set(pair):
                raise ValueError('a cover block or its piece is in another group: %s' % (pair,))
            self.group(pair, together=True, locked=True)
        self.pairs = []
        document = {'schema': prefabs.SCHEMA, 'schemaVersion': prefabs.SCHEMA_VERSION, 'id': self.id, 'name': self.name,
                    'floor': {'tiles': list(self.tiles)}, 'pieces': copy.deepcopy(self.pieces),
                    'groups': copy.deepcopy(self.groups), 'buildings': copy.deepcopy(self.buildings),
                    'donors': [dict(package=p, **({'sha256': d} if d else {})) for p, d in sorted(self.packages.items(), key=lambda kv: kv[0].lower())],
                    'mission': None}
        if self.created: document['created'] = self.created
        try:
            prefabs.validate(document, self.id)
        except ProjectError as error:
            raise ValueError('the prefab %r can\'t be saved: %s' % (self.name, error.message))
        if not document['pieces'] and not document['buildings']:
            raise ValueError('the prefab %r is empty' % self.name)
        return document

    def save(self):
        """The document saved on the workspace's server with the revision this edit started from. Gives what the server
        answered: {id, name, revision, tiles, bounds, unknown, outside, warnings, recipes, problems}; `problems` say what
        a paste or a test would meet (pieces that can't be measured, a footprint other than the one declared)."""
        if self.client is None:
            raise Stop(UNAVAILABLE, 'the prefab %r is saved through the workspace\'s server, and none was given' % self.name,
                       code='no-server')
        document = self.document()
        if self.base_revision is None:      # (made without a server: the edit starts from what is saved now)
            current = self._current(self.id)
            self.base_revision, self.created = (current or {}).get('revision', 0), (current or {}).get('created')
            if self.created: document['created'] = self.created
        if self.base_revision and self.keep is not None:
            current = self._current(self.id)
            if current is not None:
                import map_runs
                map_runs.write_json(self.keep / ('prefab-%s-before.json' % self.id), current)
        body = {'expectedRevision': self.base_revision, 'document': document}
        try:
            answer = self.client.put(prefab_path(self.id), body)
        except EditorError as error:
            if error.conflict:
                raise Stop(CONFLICT, 'the prefab %r was saved since this edit began from revision %s (%s): not overwritten'
                           % (self.name, self.base_revision, error.message), code='prefab-moved',
                           next='look at it in the builder, then run the generator again')
            if not error.unanswered:
                raise Stop(FAILED, 'the server refused the prefab %r: %s' % (self.name, error.message), code='prefab-refused')
            answer = self._reconcile(document, error)
        self.base_revision = answer['revision']
        self.saved = self._said(answer)
        return self.saved

    def _reconcile(self, document, error):
        """A save whose answer was lost: what the server holds now decides. The next revision holding this document's
        pieces is this save; anything else is said, and nothing is sent again."""
        current = self._current(self.id)
        if current is not None and current.get('revision') == self.base_revision + 1 and same_pieces(current, document):
            return dict(revision=current['revision'], size=None, recipes={}, reconciled=True)
        raise Stop(FAILED, 'the answer to the save of %r was lost (%s), and the server holds %s' % (
            self.name, error.message, 'no such prefab' if current is None else 'revision %s, not this save' % current.get('revision')),
            code='lost-answer', next='run the generator again')

    def _said(self, answer):
        size = answer.get('size') or {}
        out = dict(id=self.id, name=self.name, revision=answer.get('revision'), tiles=size.get('tiles'),
                   bounds=size.get('bounds'), unknown=list(size.get('unknown') or []), outside=list(size.get('outside') or []),
                   warnings=list(size.get('warnings') or []), recipes=len(answer.get('recipes') or {}), problems=[])
        if answer.get('reconciled'):
            out['problems'].append('the save\'s answer was lost; the server holds it, unmeasured here')
        if out['unknown']:
            out['problems'].append('%d piece(s) can\'t be measured (their meshes are not at hand): the page pastes no prefab '
                                   'with such a piece (%s)' % (len(out['unknown']), ', '.join(game_scene.short(a) for a in out['unknown'][:4])))
        mine = self.extent()
        if mine and (mine[0] < -0.5 or mine[2] < -0.5 or mine[1] > self.tiles[0] * TILE + 0.5 or mine[3] > self.tiles[1] * TILE + 0.5):
            out['problems'].append('its pieces reach from (%.1f, %.1f) to (%.1f, %.1f), outside the %s by %s tiles declared from '
                                   '(0, 0)' % (mine[0], mine[2], mine[1], mine[3], *self.tiles))
        if out['tiles'] and list(out['tiles']) != list(self.tiles):
            out['problems'].append('the server measures it %s by %s tiles (bounds %s), not the %s by %s declared: a paste turned '
                                   'a quarter puts its corner by the server\'s measure' % (
                                       *out['tiles'], [round(v, 1) for v in out['bounds'] or []], *self.tiles))
        return out

    def extent(self):
        """[x0, x1, y0, y1] of the boxes the document knows (copies by their measured boxes, made pieces by their
        numbers, cover blocks), or None."""
        boxes = list(self.boxes.values())
        if not boxes: return None
        return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


def same_pieces(saved, document):
    """A lost answer must not identify another edit at the same pose as this paint save."""
    def key(d):
        return sorted(json.dumps([p['actor'], p['location'], p['rotation'], p.get('surfacePaint')], sort_keys=True)
                      for p in d.get('pieces') or [])
    return saved.get('name') == document['name'] and key(saved) == key(document)


def make(ctx, name, tiles, prefab_id=None):
    """A generator's prefab (map_generator's `ctx.prefab(name, tiles)`): resolved through the map's sources, saved
    through the workspace's server the generator runs against, the prefab it replaces kept in the run's folder."""
    return Prefab(name, tiles, ctx.sources, client=ctx.sources.client, prefab_id=prefab_id, keep=ctx.out,
                  scene=getattr(ctx, 'scene', None), assets=getattr(ctx, 'assets', None))
