"""A project written as a document: what a generator builds a map with (the agent map making plan, section 5.2).

A generator starts from the cleared base (`mapmaker new`) and adds records in the shapes the editor itself saves
(research/editor-contracts.md): copies of the game's pieces, walls, floors and ground made from numbers, cover
blocks, lights, effects, groups. Places are game units (x, y across, z up; a tile is 96 by 96, a level 64); `d.x(i)`,
`d.y(j)` and `d.z(level)` give a tile's low corner from the map's own grid origin, and nothing is rounded: a place
between tiles stays where the generator put it.

    d = ctx.doc
    crate = ctx.sources.name('AlienCrate')
    d.at_tile(crate, 12, 7, deg=90, tag='crate')                 # its box's middle on the tile's middle, on the ground
    d.piece('URB_Bar:XComLevelActor_158', d.x(4), d.y(9), 0)     # its pivot at a place
    d.like('URB_Trainyard:XComLevelActor_187', dy=32 * 96)      # as its map has it, moved 32 tiles
    d.move_base('XComAlienPod_Abduction_0', d.x(15) + 47, d.y(3) + 47, 28)      # the base's own pod moved, not deleted
    d.delete_base('XComDestructibleActor_80')                    # a piece the clear kept (past the grid) deleted
    brick = ctx.sources.look('wall', 'Core 256 Facade')
    d.wall(brick, d.x(4), d.y(4), 0, 0, 8 * 96, height=256, openings=[dict(x0=96, x1=192, z0=0, z1=200)])
    d.cover('low', d.x(12), d.y(8), 0, 96, 96, on=crates)        # a cover block that breaks with its crates

Everything a document needs to stay the same from run to run is kept on it: its ids come from the project's id and
the order the records were made in, its actor names from the project's own counter, so the same generator on the
same base writes the same document, and two documents made in one process cannot change each other.
"""
import copy
import json
import math
import uuid

from piece_sources import (COVER_HEIGHTS, P, bodied, copy_records, durability_field, ground_record, local_box,
                           slab_record, turned_box, yaw, zoned)
import game_scene

TILE, LEVEL = game_scene.TILE, game_scene.LEVEL
NAMESPACE = uuid.UUID('6f1d2c1e-0000-4000-8000-00000000fa20')
SERVER_KEYS = ('revision', 'savedAt', 'created', 'file')     # what the server writes of a saved project
COVER_VERSION = 2       # the editor's cover recipe a new block is made from (compiler.COVER_RECIPES; 2 adds the blocker)


def cover_problem(cover, version=COVER_VERSION):
    """Why a cover record ({type, size, heights}; a floor's {type, size}) is not one the compiler takes from a recipe
    version (compiler.cover_shape: its kinds, a size across up to its tiles each way, heights within its reach of the
    floor and at most its span apart, the top over the bottom), or None. The one rule a block made and a block changed
    are held to."""
    import compiler
    recipe = compiler.COVER_RECIPES.get(version) if isinstance(version, int) and not isinstance(version, bool) else None
    if recipe is None:
        return 'no cover recipe of version %r (they are %s)' % (version, ', '.join(str(v) for v in sorted(compiler.COVER_RECIPES)))
    shape = compiler.cover_shape(cover, recipe)
    if shape is not None:
        if min(shape[1]) < 8:
            return 'cover must be at least 8 units across each way, as in the editor'
        if cover.get('heights') and shape[2][1] - shape[2][0] < 8:
            return 'cover must be at least 8 units high, as in the editor'
        return None
    return ('a cover block is %s, up to %d units across each way (an invisible floor %d), its heights below and above its '
            'floor each within %d units of it and at most %d apart, the top over the bottom (an invisible floor: a size '
            'alone)' % (', '.join(sorted(recipe['heights'])), recipe['maxTiles'] * TILE, recipe['flatMaxTiles'] * TILE,
                        recipe['heightReach'], compiler.cover_span(recipe)))


class Doc:
    def __init__(self, base, scene, sources, assets=None):
        """`base`: the cleared base document; `scene`: its map's export (game_scene.Scene); `sources`: the map's
        piece_sources.Sources; `assets`: the workspace's models (model_assets.Assets), which `model` places."""
        self.d = {k: copy.deepcopy(v) for k, v in base.items() if k not in SERVER_KEYS}
        self.scene, self.sources, self.assets = scene, sources, assets
        self.origin = list(scene.origin)
        self.dimensions = self._dimensions(self.d.get('stage'))
        self.namespace = uuid.uuid5(NAMESPACE, str(self.d['id']))
        self.serial = self.d.get('nextSerial', 0)
        self.n = 0
        self.added = list(self.d.get('added') or [])
        self.groups = list(self.d.get('groups') or [])
        self.pairs = []         # a cover block with the breakable pieces it stands for: groups of their own
        self.tags = {}          # actor -> what it is, for the checks
        self.boxes = {}         # actor -> its box in the world, where the document knows it
        self.notes = []         # (code, words): what a saved look given to a wall could not give (look_commands.given)

    # ---- the grid --------------------------------------------------------------------------------------------------
    def x(self, i):
        """The game's x of tile i's low side: the grid's origin plus 96 a tile (fractions of a tile kept)."""
        return self.origin[0] + TILE * i

    def y(self, j):
        """The game's y of tile j's low side: the grid's origin plus 96 a tile (fractions of a tile kept)."""
        return self.origin[1] + TILE * j

    def z(self, level):
        """The game's height of a level's bottom: the grid's bottom plus 64 a level (not 0 at level 0 on every map)."""
        return self.origin[2] + LEVEL * level

    def tile(self, x, y):
        """A place's tile coordinates, fractions kept."""
        return (x - self.origin[0]) / TILE, (y - self.origin[1]) / TILE

    def landing_location(self, i, j, ground):
        """Return [x, y, z] for a landing zone centred on game tile (i, j), 64 units above the ground.
        Use whole tile indices and the floor surface height in game units. This matches Add and Paste
        with Tile snap. Use the result as the zone's location in landingZones. For a free placement
        supply your own coordinates instead."""
        from compiler_tables import tile_corner
        from spawns import GROUND
        if any(isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v) for v in (i, j, ground)):
            raise ValueError('A landing needs two tile indices and a ground height in game units.')
        if i % 1 or j % 1:
            raise ValueError('Use whole tile indices for a centred landing.')
        x, y, _ = tile_corner(self.scene.s['tileGrid'])
        return [x + (i + 0.5) * TILE, y + (j + 0.5) * TILE, ground + GROUND]

    # ---- names ------------------------------------------------------------------------------------------------------
    def _id(self):
        self.n += 1
        return str(uuid.uuid5(self.namespace, str(self.n)))

    def _actor(self, base):
        self.serial += 1
        return '%s_copy%d' % (base, self.serial)

    # ---- copies of the game's pieces ---------------------------------------------------------------------------------
    def piece(self, source, x, y, z=0, deg=0, tag=None, flags=None, state=None, pitch=0, roll=0, extra=None, durability=None):
        """A copy of a piece, its pivot at (x, y, z) in the game's own units (z is not counted from the grid: on a map
        whose grid starts at another height, give `d.z(level)`). `deg` is the piece's own turn about the vertical, in
        degrees from +x toward +y (clockwise on the overhead pictures, where +y is down): 0 stands its mesh unturned,
        whatever turn its map gives the placing it is copied from (`like` keeps that turn); `pitch` and `roll` tip it.
        `source`: a source of ctx.sources, a library name or 'Map:Actor'. An assembly's parts (a car's doors and
        glass, a set's members) keep their places and turns about the first part, which takes (x, y, z) and `deg`.
        `tag` names it for the checks (default: its source's name). `flags` ({walking, cover, sight, floor, mouse:
        True or False}; flags={'cover': False} for a piece meant to give no cover, such as a thin lamp post), `state`
        ('damaged' or 'destroyed': a prop built already broken) and `extra` (more fields, as given) go on each record.
        `durability` on the first piece is 'default', 'indestructible' or 1 to 2147483647 HP. Gives the actors made."""
        source = self.sources.get(source)
        parts = source['parts']
        if len(parts) == 1:
            lighter = self.sources.lighter(parts[0])
            if lighter: parts = [lighter]
        link = [None]
        made = []
        records = copy_records(parts, x, y, z, deg, self._actor, pitch, roll, durability)
        if len(parts) > 1 and source.get('kind') != 'set':
            # (as the editor tags a copied assembly: its map prefab's name where it has one, a car's)
            link[0] = 'copy%d:%s' % (self.serial, parts[0].get('prefab') or game_scene.short(parts[-1]['actor']))
        box = turned_box(source['box'], x, y, z, deg) if source.get('box') else None
        for record in records:
            record = {'id': self._id(), **record, 'prefab': link[0]}
            if flags: record['flags'] = dict(flags)
            if state: record['state'] = state
            if extra: record.update(copy.deepcopy(extra))
            self.added.append(record)
            made.append(record['actor'])
            self.tags[record['actor']] = tag or source['name']
            if box: self.boxes[record['actor']] = box
        return made

    def like(self, source, dx=0, dy=0, dz=0, tag=None, **more):
        """A copy standing as its map has it: its own place, turn and tilt, moved (dx, dy, dz) game units, any amount
        (whole tiles, 96 across, keep a door, a ladder or a fracturing wall on the grid, and pieces that stand together
        in the map together; nothing is rounded). `source`: 'Map:Actor' or a source. An assembly's parts keep their
        places about the first part, as `piece` keeps them. `more`: the keywords of `piece` that are not about the
        place, `durability`, `flags`, `state` and `extra` (as `piece` takes them). Gives the actors made."""
        source = self.sources.get(source)
        first = source['parts'][0]
        x, y, z = first['loc']
        unit = 360.0 / 65536
        return self.piece(source, x + dx, y + dy, z + dz, deg=first['rot'][1] * unit, pitch=first['rot'][0] * unit,
                          roll=first['rot'][2] * unit, tag=tag, **more)

    def local_box(self, source, deg=0):
        """The source's measured box about its pivot at a turn: ([x0, y0, z0], [x1, y1, z1])."""
        return local_box(self.sources.get(source)['box'], deg)

    def at_tile(self, source, i, j, z=None, deg=0, **more):
        """A copy with the middle of its box (at this turn) on the middle of tile (i, j), and the bottom of its box at
        height `z` in game units, not a level (left out: the grid's own bottom, `d.z(0)`, which is not 0 on every map;
        on ground that stands over the grid's bottom give the ground's top, such as d.z(0) + 1.4 on asphalt 1.4 over
        it, or d.z(2) on ground two levels up). Halves and other fractions of a tile say where between tiles. `deg`
        turns it as `piece` does (its box is measured at that turn); `more`: `piece`'s tag, flags, state, durability, pitch, roll
        and extra. Gives the actors made."""
        lo, hi = self.local_box(source, deg)
        if z is None: z = self.z(0)
        return self.piece(source, self.x(i) + TILE / 2 - (lo[0] + hi[0]) / 2, self.y(j) + TILE / 2 - (lo[1] + hi[1]) / 2,
                          z - lo[2], deg, **more)

    # ---- pieces made from numbers ------------------------------------------------------------------------------------
    def _made(self, look, generated, x, y, z, deg, tag, flags=None, blasts=None, further=None, pitch=0, roll=0, box=None,
              durability=None, hides=False):
        strength = durability_field(durability)
        part = self.sources.get(look['donor'] if isinstance(look, dict) and look.get('donor') else look)['parts'][0]
        actor = self._actor(part['actor'])
        record = {'id': self._id(), 'actor': actor, 'from': {'package': part['package'], 'level': 'base', 'actor': part['actor']},
                  'components': [part['component']], 'location': [x, y, z], 'rotation': [yaw(pitch), yaw(deg), yaw(roll)],
                  'prefab': None, 'partner': None, 'generated': generated, **strength}
        if flags: record['flags'] = dict(flags)
        if hides: record['hidesWithFloor'] = True
        if blasts: generated['blasts'] = blasts         # (a made piece's blasts are part of what it is made from)
        if further is not None and blasts: generated['breaksFurther'] = further
        self.added.append(record)
        self.tags[actor] = tag
        if box: self.boxes[actor] = turned_box(box, x, y, z, deg)
        return actor

    def wall(self, look, x, y, z, deg, length, height=256, openings=(), blasts=None, tag='wall', thick=8, x0=0, bottom=-16,
             tall='repeat', sides=None, durability=None, materials=None, trims=None, fragments=None, cap=None):
        """A wall made from numbers in a wall look, drawn from (x, y, z) toward `deg` for `length`, `thick` to each
        side of that line, from `bottom` to `height` about z. `openings`: [{x0, x1, z0, z1}] along it. `sides`: what
        each face shows ({'A': ..., 'B': ...}); face A is the one toward +y of a wall drawn toward +x.
        The wall keeps stripes aligned across its fragments and corner posts, including scaled brick textures.
        `cap` adds a coping that breaks with the wall. Give height and optional overhang on each face,
        start and end extensions in game units, for example {'height': 12, 'overhang': 5, 'end': 6}.
        `durability` is 'default', 'indestructible' or 1 to 2147483647 HP per fragment. `materials`: game materials
        on its zones by path, {'A': path, 'B.band': path, 'A.trim': path, 'trim': path, 'inside': path}.
        Use {'both': path} or {'both': {'asset': id, 'revision': n}} for both faces. Named bands and trims stay
        (piece_sources.zoned: a face's surface and band, a face's trims alone, the wall's top and the trims no face
        names, the faces a break shows; the look's own stays where none is named). `trims`: each face's trims apart
        from what it shows, {'A': 'none'} (none: the face flat from foot to top), a side of its own look ('A', 'B') or
        {'look': a look, 'side': 'A'}; `fragments`: 'smaller' or 'larger' pieces than its look's (piece_sources.bodied). A
        saved look (ctx.assets.look(<id>)) makes the wall in its base look and gives it the look (its size, place, gaps
        and break pattern its own); `sides`, `materials`, `trims` and `fragments` then go over it."""
        import look_commands
        look, saved = look_commands.wall_look(self.sources, look)
        g = {'kind': 'fracWall', 'version': 5,
             'wall': {'x0': x0, 'x1': length, 'openings': [dict(o) for o in openings], 'seed': 100000 + self.serial + 1, 'free': 1,
                      'y0': -thick, 'y1': thick, 'z0': bottom, 'z1': height, 'tall': tall, 'look': {'mesh': look['mesh'], 'measure': 1}}}
        if saved: g = look_commands.given(g, saved, tag, self.notes)
        if sides: g['wall']['sides'] = dict(sides)
        from piece_sources import capped_box
        g = bodied(zoned(g, materials, tag), trims, fragments, tag, cap)
        box = capped_box([x0, length, -thick, thick, bottom, height], cap)
        return self._made(look, g, x, y, z, deg, tag, blasts=blasts, box=box, durability=durability)

    def slab(self, look, x, y, z, sx, sy, holes=(), blasts=None, tag='slab', z0=-2, z1=2, further=None, mapping=None, durability=None,
             materials=None):
        """A floor or roof made from numbers in a slab look: sx by sy from its corner (x, y), from z + z0 to z + z1.
        `holes`: [{x0, x1, y0, y1}] in it. `durability` is 'default', 'indestructible' or 1 to 2147483647 HP
        per fragment. Custom HP lets a held slab break in battle. Use `materials` on 'top' (with its edges)
        or 'underside' with a game path or {'asset': id, 'revision': n} (piece_sources.zoned).
        Restaurant wood starts clean even on a
        single large slab. Copy an original piece with `piece` to keep its painted scorch marks."""
        box = [0, sx, 0, sy, z0, z1]
        generated = slab_record(look, box, holes, self.serial, mapping, materials, tag)
        return self._made(look, generated, x, y, z, 0, tag, blasts=blasts, further=further, box=box,
                          durability=durability)

    def ground(self, look, shape, x, y, z, sx, sy, z0=-5, z1=3, tag='ground', mapping=None, deg=0, extra=None, flags=None,
               materials=None):
        """Ground made from numbers in a ground look: a `shape` ('patch' is a flat one) sx by sy from its corner.
        Use `materials` on 'top' (including sides) with a game path or {'asset': id, 'revision': n}."""
        box = [0, sx, 0, sy, z0, z1]
        generated = ground_record(look, box, shape, mapping, extra, materials, tag)
        return self._made(look, generated, x, y, z, deg, tag, flags=flags, box=box)

    def starter_ground(self, *, remove=False):
        """Find the New map's editable starter patch actor, or None on other projects.

        Pass the actor to d.paint for local picture strokes. Use remove=True before adding a replacement
        floor. This returns the removed actor, or None if no starter patch is present. A legacy starter's
        original plates are still base pieces, which d.delete_base takes by their original actor names.
        """
        import new_map_ground
        patch = new_map_ground.find(dict(self.d, added=self.added))
        if patch is None:
            return None
        if remove:
            self._apply_change(dict(op='delete', target='added:%s' % patch['id']))
        return patch['actor']

    def paint(self, actor, stroke, *, snap='off', dry_run=False, assign=False, chart=None, palette=None):
        """Paint over the selected texture on one ground patch, block or ramp.
        Use {'op':'paint','source':{'asset':'sand','revision':1},'paths':[[[120,96]]]} for a Workshop picture.
        Use source={'game':'Package.Group.Name'} for a game picture. Find brush references with
        mapmaker looks material --on paint or --mine. Optional mapping={'mode':'size','u':192,'v':192,'turn':0}.
        New sources add layers. Reuse a saved layer id from paint inspect. Erase reveals the original base.
        A brush takes the opaque picture. Animation, transparency and glow are omitted.
        On a New map use d.starter_ground() to find the editable patch for a local picture stroke.
        On a legacy LWR map use d.paint('starter', {'op':'assign'}) to give the original plates a grass base.
        Alternatively give the first stroke assign=True. All original planes share this field.
        Reset keeps the assigned base. Use {'op':'reset', 'restore':True} for the stock ground.
        For joined original GroundForest_Dirt tops pass [first, second, ...] with matching world size mapping.
        Use local XY of the first piece
        or, on slopes under 60 degrees, X from x0 by distance uphill and local Y.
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
        if actor in ('starter', 'starter:ground'):
            if chart is not None or palette is not None:
                raise ValueError('Starter ground has its own shared palette and chart.')
            import starter_paint_ops
            candidate = dict(self.d, added=self.added, groups=self.groups)
            update = starter_paint_ops.apply(candidate, self.scene, stroke, snap, assign=assign, dry_run=dry_run)
            if update['changed'] and not dry_run:
                if 'starterSurface' in candidate:
                    self.d['starterSurface'] = candidate['starterSurface']
                else:
                    self.d.pop('starterSurface', None)
            return update
        if assign is not False:
            raise ValueError('Only New map starter ground takes an assignment.')
        return paint_ops.draw(self.added, actor, stroke, snap, dry_run, chart, palette, self.assets)

    def shell(self, donor, shell, x, y, z, deg=0, tag='shell', flags=None, check=True, hides=False):
        """A made shape: its numbers `shell` (tools/shapes/make.py's shell(...)) cloned from `donor`, a plain piece of
        a map, its frame at (x, y, z) turned `deg`. Checked first by the compiler's own rule, as the Build builds it:
        ValueError with its reasons where it is refused, unless check is False. Use hides=True for a structure
        without collision that should hide with its building floor. A ground shape always stays visible."""
        g = {'kind': 'shell', 'version': 1, 'shell': shell}
        box = None
        if check:
            import paths
            paths.use('shapes')
            import make
            report = make.check_record({'generated': g})
            if not report['ok']:
                raise ValueError('%s: the made shape is refused: %s' % (tag, '; '.join('%s: %s' % e for e in report['errors'])))
            box = report.get('box')
        return self._made(donor, g, x, y, z, deg, tag, flags=flags, box=box, hides=hides)

    def model(self, asset, x, y, z, deg=0, scale=None, tag=None, flags=None, durability=None, state=None, hides=False):
        """A model of the workspace's assets (`mapmaker asset list`; `mapmaker asset import <file.glb>` brings one in):
        the asset of id `asset`, its pivot at (x, y, z), turned `deg` about the vertical as `piece` turns. `scale`
        [sx, sy, sz] is the placement's own on the asset's size, each 0.01 to 100 across, a negative one mirroring that
        axis (left out: the asset's size alone). `flags` as `piece` takes them, over the asset's own roles. A model
        standing in a building floor hides with it where it collides; `hides=True` (the record's hidesWithFloor)
        lists one that collides with nothing too, by its own box. Checked
        first by the compiler's own rule and against the workspace's assets: ValueError with the reason (an unknown id
        names the ids the workspace has). The record names the asset's current revision; the copy it is built on is the
        compiler's choice at each compile (its `from` is only a hint). It breaks in battle as its asset says (`mapmaker
        asset show`: its hit points, what it leaves, its presets; `mapmaker asset set --breaks` sets them), or stays
        whole where its asset does; `durability` ('default', 'indestructible' or 1 to 2147483647 HP) goes over the
        asset's hit points (on a model whose asset stays whole the compiler and mapmaker check warn that it does
        nothing). `state='destroyed'` builds it broken: its asset's wreck alone where the model leaves it (no blast,
        effect or sound; its tiles and cover the wreck's), or nothing where its asset leaves nothing; a model whose
        asset stays whole is refused (ValueError). Gives the actor made."""
        if self.assets is None:
            raise ValueError('%s: a model is placed from the workspace\'s assets, and this document was given none' % (tag or asset))
        try:
            g = self.assets.request(asset, scale)
            hint, component = self.assets.hint(self.scene)
        except ValueError as error:
            raise ValueError('%s: the model is refused: %s' % (tag or asset, error))
        actor = self._actor(hint['actor'] if '.' in hint['actor'] else P + hint['actor'])
        record = {'id': self._id(), 'actor': actor, 'from': hint, 'components': [component], 'location': [x, y, z],
                  'rotation': [0, yaw(deg), 0], 'prefab': None, 'partner': None, 'generated': g}
        if state is not None:
            if state != 'destroyed':
                raise ValueError('%s: a model is built whole or broken (state destroyed): it has no %s look' % (tag or asset, state))
            import model_assets
            problem = model_assets.broken_problem(self.assets, g)
            if problem:
                raise ValueError('%s: %s' % (tag or asset, problem))
            record['state'] = state
        if flags: record['flags'] = dict(flags)
        if hides: record['hidesWithFloor'] = True
        record.update(durability_field(durability))
        self.added.append(record)
        self.tags[record['actor']] = tag or asset
        box = self.assets.box(g)
        if box: self.boxes[record['actor']] = turned_box(box, x, y, z, deg)
        return record['actor']

    # ---- pieces from recipes -----------------------------------------------------------------------------------------
    def cover(self, kind, x, y, z, sx, sy, heights=None, tag='cover', on=None, deg=0):
        """A cover block ('low', 'high'), a blocker ('block': blocks movement, gives no cover) or an invisible floor
        ('floor': a thin plate to walk on, its top at z), its low corner at (x, y, z), sx by sy; `deg` turns it about
        that corner (a blocker along a turned fence). `heights` is [its bottom, its top] about its floor (default:
        the editor's own, COVER_HEIGHTS: a low block [-12, 84]); a floor takes none. `on`: the breakable pieces it
        gives cover for (a crate, a hedge): a block is invisible and stays when its piece is shot away, so the block
        and those pieces become a group of their own that breaks together. Keep them out of every other group.
        ValueError for a block the compiler would refuse (cover_problem: a size up to 128 tiles each way, an
        invisible floor's 16, heights within 16 tiles of its floor)."""
        flat = kind == 'floor'
        if flat and heights is not None: raise ValueError('an invisible floor takes no heights: its plate is the editor\'s')
        if not flat and kind not in COVER_HEIGHTS:
            raise ValueError('a cover block is low, high, block or floor, not %r' % (kind,))
        heights = [-2.0, 0.0] if flat else list(heights if heights is not None else COVER_HEIGHTS[kind])
        cover = {'type': kind, 'size': [sx, sy]} if flat else {'type': kind, 'size': [sx, sy], 'heights': heights}
        problem = cover_problem(cover)
        if problem: raise ValueError('%s: %s' % (tag, problem))
        actor = self._actor(P + {'block': 'Blocker', 'floor': 'InvisibleFloor'}.get(kind, 'CoverBlock'))
        if on: self.pairs.append([actor] + [a for a in on if isinstance(a, str)])
        self.added.append({'id': self._id(), 'actor': actor, 'template': {'kind': 'cover', 'version': COVER_VERSION}, 'cover': cover,
                           'location': [x, y, z], 'rotation': [0, yaw(deg), 0]})
        self.tags[actor] = tag
        self.boxes[actor] = turned_box([0, sx, 0, sy, heights[0], heights[1]], x, y, z, deg)
        return actor

    def ladder(self, x, y, z, height, deg=0, kind='ladder', tag='ladder'):
        """An invisible ladder: a climb with no ladder to see, from the floor at (x, y, z) up `height` units, the
        soldier facing `deg` while climbing (toward the top). `kind` is the climb's animation: 'ladder', 'pipe' or
        'lift'. Both ends need floor: the foot tile, and the top tile or the one under it."""
        if kind not in ('ladder', 'pipe', 'lift'): raise ValueError('a ladder\'s kind is ladder, pipe or lift, not %r' % (kind,))
        actor = self._actor(P + 'InvisibleLadder')
        self.added.append({'id': self._id(), 'actor': actor, 'template': {'kind': 'ladder', 'version': 1},
                           'ladder': {'type': kind, 'height': height}, 'location': [x, y, z], 'rotation': [0, yaw(deg), 0]})
        self.tags[actor] = tag
        return actor

    def light(self, x, y, z, color, brightness, radius, falloff=2, tag='light'):
        """A point light."""
        actor = self._actor(P + 'PointLight')
        self.added.append({'id': self._id(), 'actor': actor, 'template': {'kind': 'point', 'version': 1},
                           'location': [x, y, z], 'rotation': [0, 0, 0],
                           'light': {'color': list(color), 'brightness': brightness, 'radius': radius, 'falloffExponent': falloff,
                                     'enabled': True}})
        self.tags[actor] = tag
        return actor

    def effect(self, package, emitter, x, y, z, deg=0, scale=None, tag='effect', kind='effect'):
        """A copy of a map's effect ('effect') or ambient sound ('sound'): `emitter` is its actor's short name."""
        actor = self._actor(P + emitter)
        record = {'id': self._id(), 'actor': actor, 'kind': kind, 'from': {'package': package, 'level': 'base', 'actor': P + emitter},
                  'location': [x, y, z], 'rotation': [0, yaw(deg), 0]}
        if scale and kind == 'effect': record['effect'] = {'scale': scale}
        self.added.append(record)
        self.tags[actor] = tag
        return actor

    def group(self, actors, locked=True, together=False, extra=()):
        """Group only what must move or break as one. With together=True, linked props share damage.
        One breakable prop can switch off the group's lights, emitters and ambient sounds on destruction.
        They must start on. Check groups[].breakEffects and group-effect-skipped in the compile report.
        Quick and full builds trace shadows for switchable lamps. See lights.liveShadows in the build stages.
        A cover block or Blocker needs a breakable prop directly in this group to remove it.
        A drawn wall alone leaves the block in place. Check compile for group-block-no-parent."""
        members = sorted([{'added': a} for a in actors] + list(extra), key=lambda m: json.dumps(m, sort_keys=True))
        group = {'id': self._id(), 'locked': locked, 'breakTogether': together, 'members': members}
        self.groups.append(group)
        return group['id']

    # ---- the base map's own things --------------------------------------------------------------------------------------
    def spawns(self, kinds=None):
        """The base map's spawn points as this document has them (base_spawns): its alien pods ('pod'), alien points
        ('point'), Meld points ('meld'), drop-ins, no-spawn volumes and the landing's places, each with where the map has
        it, its state ('kept', 'deleted' by the clear, or 'moved') and where it stands now. `kinds`: a kind or kinds."""
        return base_spawns(self.scene, self.d, self.origin, kinds)

    def base_floor_box(self, volume, box=None):
        """Read or set one base building's floor box in game units, keeping the other boxes and their volume names.
        Find the short volume name with mapmaker scene buildings <map> --boxes. Omit box to read the current
        [x0, y0, z0, x1, y1, z1] or supply all six coordinates to move or resize it. Each span must be at
        least one unit. Returns a copy. Stretching a notched volume makes it rectangular. A van, a building
        missing a floor volume or a box deleted from this project cannot be changed here."""
        from building_edits import building_well_formed, fixed_building
        from compiler_tables import map_building_id

        if not isinstance(volume, str) or not volume:
            raise ValueError('a floor volume needs its name from mapmaker scene buildings <map> --boxes')
        name = game_scene.short(volume)
        matches = [b for b in self.scene.s.get('buildings') or [] if any(
            game_scene.short(v) == name for f in b['floors'] for v in f.get('volumes') or [])]
        if len(matches) != 1:
            raise ValueError('expected one base building for %r, found %d' % (volume, len(matches)))
        b = matches[0]
        why = fixed_building(b)
        if why or (self.scene.s.get('exporterVersion') or 0) < 21:
            raise ValueError('%s stays fixed because %s' % (b['actor'], why or 'the map needs preparing again'))
        records = self.d.get('buildings') or []
        mine = [r for r in records if same_target(r.get('replaces'), b['name'], self.scene.map)]
        if len(mine) > 1 or (mine and mine[0].get('deleted')):
            raise ValueError('%s has a deleted or duplicate building record' % b['actor'])
        record = mine[0] if mine else dict(
            id=map_building_id(b), name=b['actor'], kind='ufo' if b.get('isUfo') else 'building',
            replaces=dict(package=self.scene.map, level='base', actor=b['name']),
            floors=[dict(boxes=[x['min'] + x['max'] for x in f['boxes']],
                         volumes=[game_scene.short(v) for v in f['volumes']]) for f in b['floors']])
        if not building_well_formed(record):
            raise ValueError('%s has an invalid building record' % b['actor'])
        places = [(f, k) for f in record['floors'] for k, v in enumerate(f['volumes']) if v == name]
        if len(places) != 1:
            raise ValueError('%s is missing or repeated in the edited building' % name)
        floor, index = places[0]
        if box is not None:
            if not isinstance(box, (list, tuple)) or not building_well_formed(dict(id='box', floors=[dict(boxes=[list(box)])])):
                raise ValueError('expected six finite coordinates with at least one unit along each axis')
            if not mine:
                if any(r['id'] == record['id'] for r in records):
                    raise ValueError('the project already uses building id %s' % record['id'])
                self.d['buildings'] = records + [record]
            floor['boxes'][index] = list(box)
        return list(floor['boxes'][index])

    def move_cue(self, cue, x, y, z):
        """Move an original script trigger, sight point or PointInSpace by translation alone.

        Pass one complete row of data.cues from mapmaker cues <key> --json and an absolute destination
        in game units. Keep the base triggers. The cue keeps its original name, turn, volume and links.
        Move its props, effects and other members separately by the same offset. Preview the saved moves
        with mapmaker cues and verify the packaged map with mapmaker cues <key> --built.
        """
        import base_cues
        rec = base_cues.cue_record(cue, [x, y, z], self.d['source'])
        overrides = self.d.setdefault('overrides', [])
        mine = [i for i, item in enumerate(overrides) if item.get('target') == rec['target']]
        if len(mine) > 1 or (mine and overrides[mine[0]].get('cue') != rec['cue']):
            raise ValueError('A conflicting edit already names %s.' % cue['actor'])
        if mine:
            base_cues.wish(overrides[mine[0]], self.d['source'])
            overrides[mine[0]] = rec
        else:
            overrides.append(rec)
        return rec

    def move_base(self, actor, x, y, z, deg=None):
        """One of the base map's own things (an alien pod, a Meld point, a drop-in point, a piece, an effect) moved to
        (x, y, z) in game units, keeping its turn (or turned to `deg` about the vertical), instead of deleted or left
        where it is: the record the editor's own move writes, {target, location, rotation} (a spawn point's values
        kept), in place of the one the project had, the clear's deletion among them. `actor`: its short name. Gives the
        record. A no-spawn volume moves by its box, which this does not write."""
        thing = base_thing(self.scene, actor)
        if thing['kind'] == 'noSpawn':
            raise ValueError('%s is a no-spawn volume: it moves by its box, not by a place' % actor)
        overrides = self.d.setdefault('overrides', [])
        mine = [k for k, o in enumerate(overrides) if same_target(o.get('target'), thing['actor'], self.scene.map)]
        if len(mine) > 1:
            raise ValueError('the project has %d records of %s: one is the editor\'s rule' % (len(mine), actor))
        old = overrides[mine[0]] if mine else {}
        turn = [int(round(v)) for v in (thing['rotation'] or [0, 0, 0])]
        if deg is not None:
            # (a turn within half a turn of the map's own, as the page keeps a spawn point's)
            turn[1] = turn[1] + ((yaw(deg) - turn[1] + 32768) % 65536 - 32768)
        spawn = thing['kind'] not in ('piece', 'effect', 'sound', 'light')
        target = copy.deepcopy(old.get('target')) or {'package': self.scene.map, 'level': 'base', 'actor': thing['actor']}
        record = {'target': target, 'location': [round(float(v), 3) for v in (x, y, z)], 'rotation': turn}
        for key, value in old.items():
            # (a spawn point's record holds its values beside its pose and nothing else, as the page reads it)
            if key not in ('target', 'location', 'rotation', 'deleted') and (not spawn or key == 'spawn'):
                record[key] = copy.deepcopy(value)
        if mine:
            overrides[mine[0]] = record
        else:
            overrides.append(record)
        return record

    def restore_base(self, actor):
        """Restore one deleted base piece at its original pose. Pass a short actor name, for example a
        ground panel from mapmaker scene pieces. Restoring an assembly core restores its deleted members.
        Existing moves and other overrides survive. Returns the removed deletion records."""
        thing = base_thing(self.scene, actor)
        names = {thing['actor']}
        if thing['kind'] == 'piece':
            import compiler
            assembly = compiler.assemblies(self.scene.s, self.scene.map).get(thing['actor'])
            if assembly and thing['actor'] in (assembly.get('core') or [assembly['pivot']]):
                names.update(assembly['members'])
        rows = self.d.get('overrides') or []
        removed = [r for r in rows if r.get('deleted') is True and
                   any(same_target(r.get('target'), name, self.scene.map) for name in names)]
        for row in removed:
            rows.remove(row)
        return removed

    def delete_base(self, actor):
        """One of the base map's own things deleted, as the editor's Delete and its Clear map write it: the record
        {target, deleted: true} alone, in place of the one the project had (a move of it is undone). `actor`: its short
        name, as `mapmaker scene left <key>` and `mapmaker scene pieces <map> --each` give it: a piece, an effect, a
        sound, a light or a spawn point, on the grid or past it. A piece of the core of one of the map's assemblies (a
        car's body or its glass, a door's leaf) goes with every part of the assembly, as the editor deletes a car whole;
        another part (a car's door) goes alone. ValueError for a name the base map does not have. Gives the records
        written."""
        thing = base_thing(self.scene, actor)
        names = [thing['actor']]
        if thing['kind'] == 'piece':
            import compiler
            assembly = compiler.assemblies(self.scene.s, self.scene.map).get(thing['actor'])
            if assembly and thing['actor'] in (assembly.get('core') or [assembly['pivot']]):
                names = list(assembly['members'])
        overrides = self.d.setdefault('overrides', [])
        out = []
        for name in names:
            mine = [k for k, o in enumerate(overrides) if same_target(o.get('target'), name, self.scene.map)]
            if len(mine) > 1:
                raise ValueError('the project has %d records of %s: one is the editor\'s rule' % (len(mine), game_scene.short(name)))
            old = overrides[mine[0]] if mine else {}
            target = copy.deepcopy(old.get('target')) or {'package': self.scene.map, 'level': 'base', 'actor': name}
            record = {'target': target, 'deleted': True}
            if mine:
                overrides[mine[0]] = record
            else:
                overrides.append(record)
            out.append(record)
        return out

    # ---- the document's own fields -----------------------------------------------------------------------------------
    def feature(self, op, **fields):
        """Apply one diagonal, exalt, exalt-copy, exalt-clear, exalt-cleanup, patch-level, patch-part, durability or damage operation.
        Use the fields in mapmaker patch apply --help. Find pieces with mapmaker inspect <key> and mission targets
        with mapmaker features <key> --json. For durability, value is 'default', 'indestructible' or an integer HP.
        Tile choices are explicit. World values use Snap off. Returns the change descriptions."""
        if op not in ('diagonal', 'exalt', 'exalt-copy', 'exalt-clear', 'exalt-cleanup', 'patch-level', 'patch-part', 'durability', 'damage'):
            raise ValueError('Unknown feature operation %r' % op)
        return self._apply_change(dict(fields, op=op))

    def _apply_change(self, item):
        import change_lists
        import change_ops
        import patch_ops
        from types import SimpleNamespace
        try:
            change_lists.check_change('feature', item)
            options = SimpleNamespace(changes=[item], operation='generator-feature', snap_name='off', snap=change_lists.SNAP_STEPS['off'])
            edit = change_ops.Edit(dict(self.d, added=self.added, groups=self.groups, nextSerial=self.serial), options, self.scene).run()
        except patch_ops.PatchError as error:
            raise ValueError(str(error)) from error
        self.d.update({k: v for k, v in edit.doc.items() if k in ('overrides', 'diagonalCover', 'patches', 'exaltCleanup')})
        self.serial = edit.doc['nextSerial']
        self.added[:] = edit.doc['added']
        self.groups[:] = edit.doc['groups']
        return edit.done

    def _dimensions(self, stage):
        grid = (stage or {}).get('grid') or []
        return list(grid) + list(self.scene.dimensions[len(grid):])

    def set(self, key, value):
        """A top-level project field such as landingZones, missions, stage, mapIdentity, loadoutArea, sun, atmosphere or rain.
        On a New map set rain to True for continuous rain with sound, thunder and lightning flashes in game
        (experimental), False to turn it off.
        Setting stage with a grid of [width, depth, levels] also updates dimensions for further placements.
        The New map's starter patch keeps its authored size. Lay ground in the new area yourself.
        Use stage ground=False when you replace the patch with your own ground.
        mapIdentity takes a complete independent setting, or None for an ordinary map's variant.
        Leave it unset to keep the starter's choice. Only New map creates a blankBase recipe.
        loadoutArea takes an LWR description number 0 to 9 or None for each mission's default.
        Zero selects Commercial District. See settings identity --help for the choices in order."""
        if key == 'blankBase':
            raise ValueError('Start a New map to choose another starting layout.')
        if key == 'starterSurface':
            raise ValueError('Use d.paint on starter ground to assign, paint or restore it.')
        if key == 'rain':
            if value is False:
                self.d.pop(key, None)
                return
            import projects
            if issue := projects.rain_problem(dict(self.d, rain=value)):
                raise ValueError(issue)
        if key == 'stage':
            import new_map_ground
            value = new_map_ground.stage_for(dict(self.d, added=self.added), value)
            self.dimensions = self._dimensions(value)
        if key == 'loadoutArea':
            import map_identity
            if value is None:
                self.d.pop(key, None)
                return
            if not map_identity.valid_loadout_area(value):
                raise ValueError('Use an LWR loadout area from 0 to 9 or None for the mission default.')
        if key == 'mapIdentity':
            import map_identity
            if issue := map_identity.problem(value, blank='blankBase' in self.d):
                raise ValueError(issue)
            if value is None:
                self.d.pop(key, None)
                return
        self.d[key] = copy.deepcopy(value)

    def fog(self, **members):
        """The map's height fog as the project changes it: members by the game's own names, written over what the
        document has (FogDensity, about 0.012 for a thin haze to 0.05 for a thick one; FogHeight and FogHeightFalloff;
        FogMaxOpacity from 0 to 1; StartDistance, how far from the camera it starts; LightInscatteringColor and
        OppositeLightColor as [r, g, b, 1] from 0 to 1, OppositeLightBrightness). `mapmaker settings show <key>` lists
        the values the base map has. Use positive falloff for haze, e.g. d.fog(FogHeightFalloff=0.5).
        At zero the preview stays clear and the game may render incorrectly. Use d.fog(bEnabled=False) to turn it off.
        A member given as None restores the map's own value. Gives the fog record."""
        return self._atmosphere('fog', members)

    def colour(self, **members):
        """The map's colour grade as the project changes it, as `fog` does the fog: post-process members by the
        game's names (Scene_Desaturation from 0 to 1, Bloom_Scale, Scene_Colorize and Scene_Shadows as [r, g, b])."""
        return self._atmosphere('postProcess', members)

    def _atmosphere(self, section, members):
        record = copy.deepcopy(self.d.get('atmosphere')) if isinstance(self.d.get('atmosphere'), dict) else {}
        part = dict(record.get(section) or {})
        for name, value in members.items():
            if value is None:
                part.pop(name, None)
            else:
                part[name] = copy.deepcopy(value)
        if part:
            record[section] = part
        else:
            record.pop(section, None)
        if record:
            self.d['atmosphere'] = record
        else:
            self.d.pop('atmosphere', None)
        return part

    def look_at(self, i, j, distance=4200, height=3000):
        """The view the project opens with: from the south-west above, looking at tile (i, j)."""
        tx, ty = self.x(i), self.y(j)
        self.d['view'] = {'camera': [tx - distance * 0.6, height, ty - distance * 0.8], 'target': [tx, 0, ty]}

    # ---- out ---------------------------------------------------------------------------------------------------------
    def document(self):
        """The project document as the editor saves it, records in a fixed order."""
        d = self.d
        grouped = {m.get('added') for g in self.groups for m in g['members']}
        merged = []                 # blocks that stand for the same piece break with it as one group: a piece in two
        for pair in self.pairs:     # groups breaks with one of them only, and the other block would stay
            pair = set(pair)
            for other in [m for m in merged if m & pair]:
                merged.remove(other)
                pair |= other
            merged.append(pair)
        for pair in sorted(sorted(m) for m in merged):      # last, so no other record's id moves
            if grouped & set(pair):
                raise ValueError('a cover block or its piece is in another group: %s' % (pair,))
            self.group(pair, locked=True, together=True)
        self.pairs = []
        d['added'] = sorted(self.added, key=lambda a: a['actor'])
        d['groups'] = sorted(self.groups, key=lambda g: g['id'])
        d['nextSerial'] = self.serial
        return d


# ---- the base map's own things, in a document ------------------------------------------------------------------------

def same_target(target, actor, package):
    """Whether an override's target is this base map's actor (`actor` its whole name)."""
    target = target or {}
    return (target.get('level', 'base') == 'base' and game_scene.short(target.get('actor')) == game_scene.short(actor)
            and str(target.get('package', package)).lower() == str(package).lower())


def base_thing(scene, actor):
    """One of a map's own things by its short name: {actor (its whole name), kind (a spawn point's kind, or 'piece',
    'effect', 'sound', 'light'), location, rotation}. ValueError when the map has none of that name."""
    name = game_scene.short(actor)
    for sp in scene.s.get('spawns') or []:
        if game_scene.short(sp.get('actor')) == name:
            return dict(actor=sp['actor'], kind=sp.get('kind'), location=sp.get('location'), rotation=sp.get('rotation'))
    o = scene.by.get(name)
    if o is not None:
        return dict(actor=o['actor'], kind='piece', location=o['location'], rotation=o.get('rotation'))
    for key, kind in (('effects', 'effect'), ('sounds', 'sound'), ('lights', 'light')):
        for e in scene.s.get(key) or []:
            if game_scene.short(e.get('actor')) == name:
                return dict(actor=e['actor'], kind=kind, location=e.get('location'), rotation=e.get('rotation'))
    raise ValueError('the base map %s has no %r (mapmaker scene left lists what its clear kept and deleted)' % (scene.map, actor))


def base_spawns(scene, document, origin, kinds=None):
    """The base map's spawn points as a project has them: [{actor (short name), kind, at (where the map has it), state
    ('kept', 'deleted' or 'moved'), now (where it stands now; None when deleted), tile ([i, j] of `now`, else of `at`,
    on the grid from `origin`)}], by kind and name. A no-spawn volume's place is its box's middle."""
    if isinstance(kinds, str):
        kinds = (kinds,)
    package = str((document.get('source') or {}).get('map') or scene.map)
    records = {}
    for o in document.get('overrides') or []:
        t = o.get('target') or {}
        if t.get('level', 'base') == 'base' and str(t.get('package', package)).lower() in (package.lower(), str(scene.map).lower()):
            records[game_scene.short(t.get('actor'))] = o
    out = []
    for sp in scene.s.get('spawns') or []:
        if sp.get('listed') is False or (kinds is not None and sp.get('kind') not in kinds):
            continue
        name = game_scene.short(sp.get('actor'))
        box = sp.get('box')
        at = [(box['min'][k] + box['max'][k]) / 2 for k in range(3)] if isinstance(box, dict) else list(sp.get('location') or [0, 0, 0])
        o = records.get(name) or {}
        if o.get('deleted'):
            state, now = 'deleted', None
        elif isinstance(o.get('location'), list) or isinstance(o.get('box'), list):
            state = 'moved'
            now = list(o['location']) if isinstance(o.get('location'), list) else [(o['box'][k] + o['box'][k + 3]) / 2 for k in range(3)]
        else:
            state, now = 'kept', list(at)
        where = now or at
        out.append(dict(actor=name, kind=sp.get('kind'), at=[round(v, 1) for v in at], state=state,
                        now=[round(v, 1) for v in now] if now else None,
                        tile=[round((where[0] - origin[0]) / TILE, 2), round((where[1] - origin[1]) / TILE, 2)]))
    return sorted(out, key=lambda r: (str(r['kind']), r['actor']))
