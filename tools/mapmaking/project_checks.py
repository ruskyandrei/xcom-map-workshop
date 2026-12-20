"""The checks of a saved project's document, which need no build, and what every check of a map finds its inputs
by.

    mapmaker check project <key>

Each part is a function of the document and what it knows of the pieces (their boxes, classes and groups), adding
its findings to one Result:

    overlaps    two solid things in one place: copies, made walls, models (by what they collide with: a tree by its
                trunk) and the base map's pieces left standing; a model whose drawn parts alone reach into
                another thing is listed for a look (overlap-drawn)
    support     a thing with nothing under it, beside it or over it to hold it (it floats): what is under it holds it
                together (held_by: posts at its corners, a column under its middle, a wall along one side); one a
                paste made stands as its prefab has it, and is listed for a look
    doors       a solid thing standing in the way of a made wall's doorway, on either side
    grid        a piece that looks like cover standing off its tiles, turned off the grid or tipped (by its drawn box: a
                hint, the cover audit on a build is the verdict)
    blocks      a cover block off the tile lines (the game keeps cover per tile)
    breakables  a cover block over a breakable piece, not grouped with it to break together (it would outlive it)
    groups      every group by what it holds; one that is not what the skill's rule lets a group hold (a block with
                its piece, a pasted building, a post with its light, a ladder with what it climbs, a load on its
                pallet, a pod with its own site) is listed for a look
    faces       a made wall's face showing another material than the rest of its room or of the outside
    leftovers   the base map's own pieces left inside the grid of a cleared project
    models      a placed model whose collision fills a tile and leaves the tile beside it without cover (F-318: a side
                32 to 56 units into its tile), forecast from its asset's collision by the Build's tile rule (a forecast:
                the cover audit on a build is the verdict)

A piece's box comes from the map's sources (maps/<key>/sources.json: each source's measured box, turned and sized
as the record places it), from a made piece's own numbers, or from a prepared map's export (a mesh's rough bounds);
a piece with none of these is counted as not checked. Coverage counts are in the answer's data.
"""
import collections
import json
import math
import sys
import traceback

import paths
paths.use('viewer', 'editor', 'bake')

from command_results import CONFLICT, UNAVAILABLE, Result, Stop, progress
import game_scene
import made_materials
import map_doc
import map_runs
import model_break_checks
import workspace

TILE, LEVEL = game_scene.TILE, game_scene.LEVEL
P = 'TheWorld.PersistentLevel.'
BREAKABLE = ('XComDestructibleActor', 'XComCollectible')
FRACTURED = ('XComFracLevelActor', 'XComDecoFracLevelActor')
DOOR_CLASSES = ('XComInteractiveLevelActor',)
COVER_FAMILY = ('XComLevelActor', 'XComDestructibleActor', 'XComCollectible', 'XComFracLevelActor',
                'XComDecoFracLevelActor', 'XComOpacityFadeLevelActor')
# what the boxes are: measured from what the page draws, so things that stand against each other touch or reach a few
# units into each other; only more than this on every axis is one thing standing in another
OVERLAP_SLACK = 10.0
SAME_PLACE = 0.25           # an overlap's share of the smaller footprint from which two things stand in one place
FLAT = 14.0                 # lower than this a thing lies on the floor (a rug, a decal): no overlap is read for it
SOLID = 30.0                # lower than this an overlap is for a look only
SUPPORT_GAP = 8.0           # a bottom more than this over the nearest surface under it floats
TOUCH = 4.0                 # a thing within this of a wall, a slab or a piece beside or over it hangs from it
JUDGED_HEIGHT = 40.0        # the cover audit's: a piece lower than this gives no cover worth judging
GRID_TOL, TURN_TOL = 10.0, 3.0      # units off its tiles, degrees off the grid or tipped that count (the grid's hint)
BLOCK_TOL, BLOCK_TURN = 8.0, 0.5    # a cover block's sides this far off the tile lines, or turned this much
DOOR_LOW, DOOR_HIGH = 16.0, 150.0   # an opening from this near a wall's foot and this high is a doorway


def short(actor):
    return game_scene.short(actor)


def yaw_deg(rotation, k=1):
    return ((rotation or [0, 0, 0])[k] or 0) * 360.0 / 65536


def quarter_off(deg):
    """How far a turn is from the nearest quarter turn, in degrees (-45 to 45)."""
    return ((deg + 45.0) % 90.0) - 45.0


def tile_of(scene_origin, x, y):
    return (x - scene_origin[0]) / TILE, (y - scene_origin[1]) / TILE


def overlap(a, b):
    """How far two boxes [x0, x1, y0, y1, z0, z1] reach into each other on each axis (negative: apart)."""
    return [min(a[1], b[1]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[2], b[2]), min(a[5], b[5]) - max(a[4], b[4])]


def footprint(b):
    return max(b[1] - b[0], 0.0) * max(b[3] - b[2], 0.0)


# ---- what a check knows of each piece -----------------------------------------------------------------------------

def kind_of(record):
    """What an added record is: 'cover' (a cover block, a Blocker or an invisible floor), a template's kind (a light),
    a made piece's kind (fracWall, fracSlab, ground, shell, model), an effect's or mission record's kind, or 'copy'."""
    template = (record.get('template') or {}).get('kind')
    if template:
        return template
    made = (record.get('generated') or {}).get('kind')
    if made:
        return made
    if record.get('kind'):
        return record['kind']
    return 'copy' if record.get('from') else 'other'


def sized(box, size_by):
    """A box about a pivot sized by `size_by` in the piece's own axes (a negative size mirrors it)."""
    if not size_by:
        return list(box)
    out = []
    for k in range(3):
        a, b = box[2 * k] * size_by[k], box[2 * k + 1] * size_by[k]
        out += [min(a, b), max(a, b)]
    return out


class SourceBoxes:
    """The measured boxes of a map's sources (piece_sources' sources.json), by the placing a record copies: its first
    part, or a lighter placing kept for it. A source of several parts gives its box to its first part's copy."""

    def __init__(self, kept=None):
        self.by = {}
        kept = kept or {}
        for source in (kept.get('sources') or {}).values():
            parts = source.get('parts') or []
            if not parts or not source.get('box') or source.get('kind') == 'look':
                continue
            first = parts[0]
            self.by[(first['package'].lower(), short(first['actor']))] = dict(box=source['box'], cls=first.get('cls'), original=first,
                                                                               name=source.get('name'), parts=len(parts))
            for part in parts[1:]:
                key = (part['package'].lower(), short(part['actor']))
                self.by.setdefault(key, dict(box=None, cls=part.get('cls'), name=source.get('name'), parts=len(parts)))
        for key, part in (kept.get('lighter') or {}).items():
            package, actor = key.split(':', 1)
            found = self.by.get((package.lower(), short(actor)))
            if found:
                self.by[(part['package'].lower(), short(part['actor']))] = dict(found, cls=part.get('cls') or found['cls'])

    def get(self, record):
        f = record.get('from') or {}
        return self.by.get((str(f.get('package', '')).lower(), short(f.get('actor'))))


def original_offset(record, source):
    """The translation from an individual measured placing, or None if the original fit is unknown."""
    part = source.get('original')
    if not part or source['parts'] != 1 or record.get('sizeBy') or record.get('state') or not record.get('rotation'):
        return None
    donor = record['from']
    if (donor.get('package') != part['package'] or donor.get('actor') != part['actor']
            or donor.get('level') != 'base' or record.get('components') != [part.get('component')]
            or not part.get('loc') or not part.get('rot')
            or any((a - b) % 65536 for a, b in zip(record['rotation'], part['rot']))):
        return None
    return tuple(a - b for a, b in zip(record['location'], part['loc']))


def copied_together(a, b):
    """Distinct actors from one map, still in their original relative positions (copy_records keeps four decimals)."""
    x, y = a.get('offset'), b.get('offset')
    if x is None or y is None:
        return False
    left, right = a['record'], b['record']
    return (left['from']['package'] == right['from']['package'] and left['from']['actor'] != right['from']['actor']
            and left['location'] != right['location'] and all(abs(i - j) <= 0.00011 for i, j in zip(x, y)))


def made_box(record):
    """A made piece's box in the world from its own numbers (a shell's is not worked out here: None)."""
    g = record.get('generated') or {}
    x, y, z = record['location']
    deg = yaw_deg(record.get('rotation'))
    if g.get('kind') == 'fracWall':
        w = g['wall']
        return map_doc.turned_box([w.get('x0', 0), w['x1'], w.get('y0', -8), w.get('y1', 8), w.get('z0', -16), w.get('z1', 256)],
                                  x, y, z, deg)
    if g.get('kind') == 'fracSlab':
        s = g['slab']
        return map_doc.turned_box([s.get('x0', 0), s['x1'], s.get('y0', 0), s['y1'], s.get('z0', -2), s.get('z1', 2)], x, y, z, deg)
    if g.get('kind') == 'ground':
        s = g['ground']
        return map_doc.turned_box([s.get('x0', 0), s['x1'], s.get('y0', 0), s['y1'], s.get('z0', -5), s.get('z1', 3)], x, y, z, deg)
    return None


def model_box(record, assets):
    """(a placed model's box in the world: its asset's box at its scale, turned about its pivot; why it has none, or None).
    `assets`: the workspace's models (model_assets.Assets)."""
    import asset_refs
    g = record.get('generated') or {}
    problem = asset_refs.model_problem(g)
    if problem:
        return None, 'its record is not one the compiler takes (%s)' % problem[1]
    if assets is None:
        return None, 'the workspace\'s assets were not read'
    try:
        assets.model(g['model']['asset'])
    except ValueError as error:
        return None, str(error)
    local = assets.box(g)
    loc = record.get('location')
    if not local or not (isinstance(loc, list) and len(loc) == 3):
        return None, 'it has no place'
    return map_doc.turned_box(local, *loc, yaw_deg(record.get('rotation'))), None


def cover_box(record):
    """A cover block's box in the world (its footprint turned by its yaw about its corner)."""
    c = record['cover']
    x, y, z = record['location']
    sx, sy = c['size']
    h0, h1 = c.get('heights') or [0, 64]
    return map_doc.turned_box([0, sx, 0, sy, h0, h1], x, y, z, yaw_deg(record.get('rotation')))


def broken_box(assets, generated, record):
    """(the box in the world of a placement built broken, as its wreck stands: the wreck's geometry under its whole
    model's offset at the placement's scale, turned about its pivot; dict(wreck, offset, whole)), or (None, that dict)
    where it leaves nothing; ValueError where it can't be built broken."""
    import asset_refs
    import model_wrecks
    got = assets.built_broken(generated)
    said = dict(got, whole=generated['model']['asset'])
    if not got['wreck']:
        return None, said
    wreck = assets.model(got['wreck'])['record']
    geo = model_wrecks.placed(assets.geometry(got['wreck']), got['offset'], wreck)
    b, s = geo['box'], asset_refs.scale_of(generated)
    local = []
    for k in range(3):
        a, c = b[k] * s[k], b[k + 3] * s[k]
        local += [min(a, c), max(a, c)]
    return map_doc.turned_box(local, *record['location'], yaw_deg(record.get('rotation'))), said


class Pieces:
    """What the checks know of a project's pieces: one dict a record (actor, label, kind, cls, box, link, groups,
    record) and the base map's own pieces left standing (base True), and what could not be boxed (`unknown`)."""

    def _built_broken(self, item, record):
        """A placement built broken as the checks see it: its wreck's box, roles (its whole model's with its top a
        floor) and collision, `asset` its wreck and `wreckOf` the model; one that leaves nothing has no box."""
        import model_tiles
        import piece_flags
        try:
            box, said = broken_box(self.assets, record['generated'], record)
        except ValueError as error:
            item['builtBroken'] = dict(problem=str(error))     # (model_break_checks' model-state: the compile leaves it out)
            return
        item['builtBroken'] = said
        if box is None:
            item['how'] = 'built broken: nothing'
            return
        whole = self.assets.model(said['whole'])['record']
        wreck = self.assets.model(said['wreck'])['record']
        item.update(box=box, how='wreck', asset=said['wreck'], wreckOf=said['whole'], offset=said['offset'],
                    collides=piece_flags.model_collides(wreck), roles=model_tiles.wreck_roles(whole, record.get('flags')))

    def __init__(self, document, scene=None, sources=None, tags=None, boxes=None, donor=None, assets=None):
        self.document, self.scene, self.tags = document, scene, tags or {}
        self.assets = assets            # the workspace's models (model_assets.Assets): a placed model's box is its asset's
        self.models_missing = {}        # actor -> (asset id, why it has no box)
        self.sources = sources if isinstance(sources, SourceBoxes) else SourceBoxes(sources)
        self.donor = donor              # donor(package) -> game_scene.Scene or None (a prepared map's export)
        self.items, self.base, self.unknown = [], [], collections.Counter()
        self.group_of = collections.defaultdict(list)       # member key -> [group]
        for g in document.get('groups') or []:
            for m in g.get('members') or []:
                key = m.get('added') or (m.get('actor') and ('base', m['actor']))
                if key:
                    self.group_of[key].append(g)
        for record in document.get('added') or []:
            self.items.append(self._item(record, boxes or {}))
        if scene is not None:
            self.base = self._base(document, scene)

    def label(self, actor):
        tag = self.tags.get(actor)
        return '%s (%s)' % (short(actor), tag) if tag else short(actor)

    def _item(self, record, boxes):
        kind = kind_of(record)
        actor = record.get('actor', '?')
        item = dict(actor=actor, label=self.label(actor), kind=kind, cls=None, box=None, link=record.get('prefab'),
                    groups=self.group_of.get(actor, []), record=record, base=False, how=None)
        if kind == 'cover':
            item['box'], item['how'] = cover_box(record), 'record'
            item['cls'] = 'block'
        elif kind in ('fracWall', 'fracSlab', 'ground'):
            item['box'], item['how'] = made_box(record), 'record'
            item['cls'] = 'made'
        elif kind == 'shell':
            item['cls'] = 'made'
            if boxes.get(actor):
                item['box'], item['how'] = list(boxes[actor]), 'generator'
        elif kind == 'model':
            # (its asset's box at its scale, as the compiler stands its copy in it; its collision its asset's mode)
            item['cls'] = 'model'
            item['asset'] = ((record.get('generated') or {}).get('model') or {}).get('asset')
            box, why = model_box(record, self.assets)
            if box is not None and record.get('state') == 'destroyed':
                # (built broken, stage B3: its wreck alone where the model leaves it, or nothing, as the compiler builds it)
                self._built_broken(item, record)
            elif box is not None:
                item['box'], item['how'] = box, 'asset'
                import piece_flags
                asset = self.assets.model(item['asset'])['record']
                item['collides'] = piece_flags.model_collides(asset)
                # (its roles as the Build writes them: its asset's, the placement's flags over them)
                roles = piece_flags.model_roles(asset)
                roles.update({k: bool(v) for k, v in (record.get('flags') or {}).items() if k in roles and v is not None})
                item['roles'] = roles
            else:
                self.models_missing[actor] = (item['asset'], why)
        elif kind == 'copy':
            found = self.sources.get(record)
            if found:
                item['cls'] = found['cls']
                item['offset'] = original_offset(record, found)
                if found['box']:
                    local = sized(found['box'], record.get('sizeBy'))
                    x, y, z = record['location']
                    item['box'], item['how'] = map_doc.turned_box(local, x, y, z, yaw_deg(record.get('rotation'))), 'source'
                elif found['parts'] > 1:
                    item['how'] = 'part'        # (a further part of an assembly: its first part carries the box)
            if item['box'] is None and item['how'] != 'part':
                o, scene = self._donor_object(record)
                if o is not None:
                    item['cls'] = item['cls'] or o.get('actorClass')
                    q = dict(o, scale=[o['scale'][k] * ((record.get('sizeBy') or [1, 1, 1])[k]) for k in range(3)])
                    local = scene.local(q, yaw_deg(record.get('rotation')))
                    if local:
                        x, y, z = record['location']
                        item['box'], item['how'] = [x + local[0], x + local[1], y + local[2], y + local[3], z + local[4], z + local[5]], 'export'
            if item['box'] is None and item['how'] != 'part':
                self.unknown[(record.get('from') or {}).get('package', '?')] += 1
        return item

    def mesh_of(self, item):
        """The short name of the mesh a copy draws, from its donor map's export (that map's or one prepared in the
        workspace: `donor`), or None when neither is at hand. Read when asked: only a copy that shares its place with
        another piece needs it."""
        if 'mesh' not in item:
            o, scene = self._donor_object(item['record']) if item.get('kind') == 'copy' and item.get('record') else (None, None)
            item['mesh'] = short(scene.mesh(o)) if o is not None else None
        return item['mesh']

    def _donor_object(self, record):
        f = record.get('from') or {}
        scene = None
        if self.scene is not None and str(f.get('package', '')).lower() == str(self.scene.map).lower():
            scene = self.scene
        elif self.donor is not None:
            scene = self.donor(f.get('package'))
        if scene is None:
            return None, None
        o = scene.by.get(short(f.get('actor')))
        if o is None or o.get('mesh') is None:
            return None, None
        want = (record.get('components') or [None])[0]
        if want:
            o = next((q for q in scene.s['objects'] if q['actor'] == o['actor'] and q.get('component') == want), o)
        return o, scene

    def _base(self, document, scene):
        """The base map's own pieces that stay (not deleted by the project), at their place or the one an override
        moves them to."""
        gone, moved = set(), {}
        for o in document.get('overrides') or []:
            target = (o.get('target') or {}).get('actor')
            if o.get('deleted'):
                gone.add(target)
            elif 'location' in o or 'rotation' in o:
                moved[target] = o
        out = []
        for o in scene.objs:
            if o['actor'] in gone or o.get('mesh') is None:
                continue
            q = dict(o)
            if o['actor'] in moved:
                q['location'] = moved[o['actor']].get('location', o['location'])
                q['rotation'] = moved[o['actor']].get('rotation', o['rotation'])
            box = scene.box(q)
            if box is None:
                continue
            flags = o.get('pieceFlags') or {}
            out.append(dict(actor=o['actor'], label='the map\'s %s (%s)' % (short(o['actor']), scene.mesh(o)), kind='base',
                            cls=o.get('actorClass'), box=box, link=None, groups=self.group_of.get(('base', o['actor']), []),
                            record=None, base=True, how='export', collides=flags.get('collides'), role=o.get('sceneryRole'),
                            mesh=scene.mesh(o)))
        return out

    def boxed(self, kinds=None):
        return [p for p in self.items if p['box'] is not None and (kinds is None or p['kind'] in kinds)]


def same_set(a, b):
    """Whether two pieces belong together: parts of one assembly, or members of one group."""
    if a.get('link') and a.get('link') == b.get('link'):
        return True
    ga, gb = {g.get('id') for g in a['groups']}, {g.get('id') for g in b['groups']}
    return bool(ga & gb)


def grid_index(items, cell=4 * TILE):
    index = collections.defaultdict(list)
    for n, p in enumerate(items):
        b = p['box']
        for cx in range(int(math.floor(b[0] / cell)), int(math.floor(b[1] / cell)) + 1):
            for cy in range(int(math.floor(b[2] / cell)), int(math.floor(b[3] / cell)) + 1):
                index[(cx, cy)].append(n)
    return index, cell


def near(index, box):
    found, cell = set(), index[1]
    for cx in range(int(math.floor(box[0] / cell)), int(math.floor(box[1] / cell)) + 1):
        for cy in range(int(math.floor(box[2] / cell)), int(math.floor(box[3] / cell)) + 1):
            found.update(index[0].get((cx, cy), ()))
    return found


def where_of(origin, box, z_origin=0.0):
    """A box's middle as tile coordinates [i, j, level], to a tenth."""
    i, j = tile_of(origin, (box[0] + box[1]) / 2, (box[2] + box[3]) / 2)
    return [round(i, 1), round(j, 1), round((box[4] - z_origin) / LEVEL, 1)]


# ---- the parts ------------------------------------------------------------------------------------------------------

def model_solid_box(pieces, p):
    """The box in the world of what a placed model collides with: its asset's collision as its mode makes it at the
    placement's scale, turned and moved as the Build places it (a tree's trunk boxes, not its crown); None where it
    can't be made here. Kept on the item."""
    if 'solidBox' not in p:
        p['solidBox'] = None
        try:
            import asset_refs
            import export_math
            import made_model
            import model_collision
            import numpy as np
            asset = pieces.assets.model(p['asset'])['record']
            geo = pieces.assets.geometry(p['asset'])
            if p.get('wreckOf'):
                import model_wrecks
                geo = model_wrecks.placed(geo, p.get('offset'), asset)
            elements, _ = made_model.solids(geo, asset_refs.scale_of(p['record']['generated']), asset['collision']['mode'],
                                            asset['collision'].get('cell'))
            if elements:
                m = np.array(export_math.transform(p['record']['location'], p['record'].get('rotation') or [0, 0, 0],
                                                   [1.0, 1.0, 1.0]), np.float64)
                pts = np.concatenate([np.asarray(model_collision.corners_of(e), np.float64) for e in elements])
                pts = pts @ m[:3, :3].T + m[:3, 3]
                lo, hi = pts.min(0), pts.max(0)
                p['solidBox'] = [float(lo[0]), float(hi[0]), float(lo[1]), float(hi[1]), float(lo[2]), float(hi[2])]
        except (ValueError, KeyError, TypeError):
            p['solidBox'] = None
    return p['solidBox']


def check_overlaps(result, pieces, origin):
    """Two solid things standing in one place: copies and made walls among themselves and against the base map's
    pieces left standing. Parts of one assembly and members of one group are left to each other. A placed model is
    judged by what it collides with (model_solid_box: a tree by its trunk, not its crown); where only its drawn parts
    reach into another thing, it is one to judge by eye (`overlap-drawn`), as a crown over a wall is meant to."""
    solid = [p for p in pieces.boxed(('copy', 'fracWall', 'shell', 'model')) if p['box'][5] - p['box'][4] >= FLAT
             and p['cls'] not in DOOR_CLASSES and p.get('collides') is not False]
    drawn = {}          # id of a model's item judged by its collision -> its drawn box
    for n, p in enumerate(solid):
        if p['kind'] == 'model' and pieces.assets is not None and p.get('asset'):
            box = model_solid_box(pieces, p)
            if box is not None:
                solid[n] = dict(p, box=box)
                drawn[id(solid[n])] = p['box']
    reach = lambda p: drawn.get(id(p), p['box'])     # noqa: E731  (what it draws: a model's drawn box)
    walls = {id(p) for p in solid if p['kind'] in ('fracWall', 'shell')}
    base = [p for p in pieces.base if p['box'][5] - p['box'][4] >= FLAT and footprint(p['box']) < 1500 * 1500
            and p.get('collides') is not False and p.get('role') != 'backdrop']
    everything = solid + base
    index = grid_index([dict(p, box=reach(p)) for p in everything])
    pairs = 0
    for n, a in enumerate(solid):
        for k in sorted(near(index, reach(a))):
            b = everything[k]
            if k <= n and k < len(solid) or a is b or same_set(a, b) or (id(a) in walls and id(b) in walls):
                continue
            o = overlap(a['box'], b['box'])
            if min(o) <= OVERLAP_SLACK:
                seen = overlap(reach(a), reach(b))
                if (id(a) in drawn or id(b) in drawn) and min(seen) > OVERLAP_SLACK:
                    model, other = (a, b) if id(a) in drawn else (b, a)
                    result.judge('overlap-drawn', '%s reaches %.0f by %.0f by %.0f into %s with what it draws, not what it '
                                 'collides with: look whether it reads right (a crown over a wall) or passes through it'
                                 % (model['label'], *seen, other['label']), where_of(origin, reach(a), origin[2]),
                                 actors=[a['actor'], b['actor']])
                continue
            pairs += 1
            share = o[0] * o[1] / max(min(footprint(a['box']), footprint(b['box'])), 1.0)
            tall = min(a['box'][5] - a['box'][4], b['box'][5] - b['box'][4]) >= SOLID
            wall = a if id(a) in walls else b if id(b) in walls else None
            # (a thing in a wall: through its whole thickness, or twice the slack into a thick one)
            through = wall is not None and min(o[0], o[1]) >= min(min(wall['box'][1] - wall['box'][0], wall['box'][3] - wall['box'][2]),
                                                                  2 * OVERLAP_SLACK) - 1
            where = where_of(origin, a['box'], origin[2])
            if tall and share >= SAME_PLACE and copied_together(a, b):
                result.judge('overlap-source', '%s and %s overlap as in their source map. Check their fit in the pictures.'
                             % (a['label'], b['label']), where, actors=[a['actor'], b['actor']])
            elif tall and through and share < SAME_PLACE:
                thing = b if wall is a else a
                result.error('overlap', '%s stands in %s (%.0f by %.0f by %.0f of their boxes shared): move it out, against it'
                             % (thing['label'], wall['label'], *o), where, actors=[a['actor'], b['actor']])
            elif tall and share >= SAME_PLACE:
                result.error('overlap', '%s and %s stand in one place (%.0f by %.0f by %.0f of their boxes shared): move one'
                             % (a['label'], b['label'], *o), where, actors=[a['actor'], b['actor']])
            else:
                result.judge('overlap-small', '%s reaches %.0f by %.0f by %.0f into %s: look whether it stands in it or '
                             'against it' % (a['label'], *o, b['label']), where, actors=[a['actor'], b['actor']])
    return dict(solid=len(solid), base=len(base), overlapping=pairs)


def surfaces(pieces):
    """What a thing can stand on: made ground and floors, the tops of copies and made pieces, the base map's pieces
    left standing. [(box, label)]."""
    out = [(p['box'], p['label']) for p in pieces.boxed(('copy', 'fracWall', 'fracSlab', 'ground', 'shell', 'model'))
           if p.get('collides') is not False]
    out += [(p['box'], p['label']) for p in pieces.base if p.get('role') != 'backdrop']
    return out


def held_by(b, contacts):
    """Whether what touches a thing's bottom holds it up together (F-981): `contacts` [x0, x1, y0, y1] the parts of its
    footprint (box `b`) that the boxes whose tops are at its bottom meet. They hold it when they cover a fifth of its
    footprint between them, when the box round them holds its middle (posts at its corners, a column under its middle,
    legs at its two ends), or when they run along the whole of one of its sides, a side at least half its longer one
    (a wall along one edge, a ledge on posts at the two ends of one side). A post at one corner, or one off to a side,
    holds nothing up; nothing under it holds nothing."""
    if not contacts:
        return False
    if sum(footprint(c) for c in contacts) >= 0.2 * max(footprint(b), 1.0):
        return True
    x0, x1 = min(c[0] for c in contacts), max(c[1] for c in contacts)
    y0, y1 = min(c[2] for c in contacts), max(c[3] for c in contacts)
    mx, my = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
    if x0 - TOUCH <= mx <= x1 + TOUCH and y0 - TOUCH <= my <= y1 + TOUCH:
        return True
    longer = max(b[1] - b[0], b[3] - b[2])
    return ((x0 <= b[0] + TOUCH and x1 >= b[1] - TOUCH and b[1] - b[0] >= longer / 2)
            or (y0 <= b[2] + TOUCH and y1 >= b[3] - TOUCH and b[3] - b[2] >= longer / 2))


def check_support(result, pieces, origin, floors=(), pasted=None):
    """A copy whose box's bottom stands more than SUPPORT_GAP over everything under it, with nothing beside or over it
    within TOUCH to hang from (a picture on a wall, a lamp under a ceiling hang), and nothing at its bottom that holds
    it up together (held_by: posts at its corners, a column under its middle, a wall along one side). `floors`: the
    base map's own floor heights kept [(x, y, z)] (its terrain, which is no piece), each standing for its tile.
    `pasted`: {actor: prefab} of the pieces pastes made: one of them that floats stands as its prefab has it (a game
    building's crates on a floor of the building's own, which no box here stands for), so it is to judge, not an error;
    its prefab's own test is the verdict."""
    pasted = pasted or {}
    things = [p for p in pieces.boxed(('copy', 'model')) if p['box'][5] - p['box'][4] >= 4.0 and p['cls'] not in DOOR_CLASSES]
    under = surfaces(pieces)
    originals = {id(p['box']): p for p in things if p.get('offset') is not None}
    index = grid_index([dict(box=b) for b, _ in under]) if under else None
    columns = collections.defaultdict(list)
    for x, y, z in floors:
        columns[(int(math.floor((x - origin[0]) / TILE)), int(math.floor((y - origin[1]) / TILE)))].append(z)
    floating = held_by_prefab = 0
    supported = set()
    # (what stands on a surface or on things that stand, lowest first: a thing holds another up only once it stands so
    # itself, never by hanging from what it holds)
    checked, grounded = {id(p['box']) for p in things}, set()
    for p in sorted(things, key=lambda p: p['box'][4]):
        b = p['box']
        thin = min(b[1] - b[0], b[3] - b[2]) <= 30.0       # (a picture, a sign, a wall lamp: what hangs on a wall)
        best, held, neighbour = None, False, None
        contacts, resting = [], []          # (where the boxes whose tops are at its bottom meet its footprint: held_by)
        for k in (near(index, [b[0] - TOUCH, b[1] + TOUCH, b[2] - TOUCH, b[3] + TOUCH]) if index else ()):
            box, label = under[k]
            if box is b:
                continue
            o = overlap(b, box)
            if (o[0] > 0 and o[1] > 0 and b[4] - SUPPORT_GAP <= box[5] <= b[4] + 30.0
                    and (id(box) not in checked or id(box) in grounded)):
                contacts.append([max(b[0], box[0]), min(b[1], box[1]), max(b[2], box[2]), min(b[3], box[3])])
                resting.append(label)
            # A narrow wall can support a much wider roof. Keep checking the lower part itself.
            if (id(box) in supported and box[4] < b[4] and min(o[:2]) >= -TOUCH and max(o[:2]) > 0
                    and (o[2] >= -TOUCH or (min(o[:2]) > 0 and 0 < b[4] - box[5] <= 12))
                    and copied_together(p, originals[id(box)])):
                neighbour = (label, max(0, b[4] - box[5]))
            if o[0] > 0 and o[1] > 0 and o[0] * o[1] >= 0.2 * max(footprint(b), 1.0) and box[5] <= b[4] + 30.0:
                best = box[5] if best is None else max(best, box[5])
            elif thin and o[2] > 0 and min(o[0], o[1]) > -TOUCH and (o[0] > 0 or o[1] > 0):
                held = True             # on a wall or a piece beside it
            elif o[0] > 0 and o[1] > 0 and -TOUCH <= box[4] - b[5] <= TOUCH:
                held = True             # under a ceiling or a piece over it
        i, j = int(math.floor(((b[0] + b[1]) / 2 - origin[0]) / TILE)), int(math.floor(((b[2] + b[3]) / 2 - origin[1]) / TILE))
        for z in columns.get((i, j), ()):
            if z <= b[4] + 30.0:
                best = z if best is None else max(best, z)
        gap = None if best is None else b[4] - best
        together = held_by(b, contacts)
        if together or (gap is not None and gap <= SUPPORT_GAP):
            grounded.add(id(b))
        # A suspended cluster cannot vouch for itself. Require a path down to a measured surface.
        if id(b) in originals and (neighbour or together or gap is not None and gap <= SUPPORT_GAP):
            supported.add(id(b))
        if held or together:
            continue
        if best is None or gap > SUPPORT_GAP:
            what = 'nothing under it' if best is None else 'nothing under it for %.0f units (the surface under it is at %.0f)' % (gap, best)
            if contacts:
                names = sorted(set(resting))
                what = ('nothing under its middle or along a whole side: only %s meet%s its bottom, at a corner or a side '
                        % (', '.join(names[:3]) + (' and %d more' % (len(names) - 3) if len(names) > 3 else ''),
                           's' if len(names) == 1 else '')
                        + 'of it, which holds nothing up')
            if p['actor'] in pasted:
                held_by_prefab += 1
                result.judge('floats-pasted', '%s has %s: it stands as its prefab %s has it (on a floor of its own no box '
                             'here stands for, as a game building\'s contents do): look at it in the pictures; '
                             'mapmaker check build --prefab "%s" and its test build are the verdict'
                             % (p['label'], what, pasted[p['actor']], pasted[p['actor']]),
                             where_of(origin, b, origin[2]), actor=p['actor'])
                continue
            if neighbour:
                label, separation = neighbour
                relation = 'stands %g units above' % separation if separation else 'touches'
                result.judge('support-source', '%s %s %s as in their source map. Check the support in the pictures.'
                             % (p['label'], relation, label), where_of(origin, b, origin[2]), actor=p['actor'])
                continue
            floating += 1
            result.error('floats', '%s has %s: its bottom is at %.0f' % (p['label'], what, b[4]), where_of(origin, b, origin[2]),
                         actor=p['actor'])
    return dict(standing=len(things), floating=floating, pastedFloating=held_by_prefab)


def door_openings(record):
    """A made wall's doorways: [(the opening, its box in the world from the wall's line out a tile each side)]."""
    w = (record.get('generated') or {}).get('wall') or {}
    x, y, z = record['location']
    deg = yaw_deg(record.get('rotation'))
    out = []
    for op in w.get('openings') or []:
        if op.get('z0', 0) - w.get('z0', -16) > DOOR_LOW + 16 or op.get('z1', 0) - op.get('z0', 0) < DOOR_HIGH:
            continue
        lo = max(op.get('z0', 0), 0.0)
        # (the doorway and the tile before it on each side: a tile from the wall's line each way)
        out.append((op, map_doc.turned_box([op['x0'] + 4, op['x1'] - 4, -TILE, TILE, lo + 24.0, op['z1'] - 4], x, y, z, deg)))
    return out


def check_doors(result, pieces, origin):
    """A solid thing standing in a made wall's doorway or in the tile before it on either side."""
    walls = pieces.boxed(('fracWall',))
    solid = [p for p in pieces.boxed(('copy', 'shell', 'model')) if p['box'][5] - p['box'][4] >= SOLID and p['cls'] not in DOOR_CLASSES
             and p.get('collides') is not False]
    solid += [p for p in pieces.base if p['box'][5] - p['box'][4] >= SOLID and p.get('collides') is not False
              and p['cls'] not in DOOR_CLASSES and p.get('role') != 'backdrop' and footprint(p['box']) < 1500 * 1500]
    index = grid_index(solid) if solid else None
    doors = blocked = 0
    for wall in walls:
        for op, way in door_openings(wall['record']):
            doors += 1
            for k in (near(index, way) if index else ()):
                p = solid[k]
                o = overlap(way, p['box'])
                if min(o) > TOUCH:
                    blocked += 1
                    result.error('door-blocked', '%s stands in the way of %s\'s doorway (%.0f to %.0f along it), within a tile '
                                 'of it: keep a free tile on both sides of every door' % (p['label'], wall['label'], op['x0'], op['x1']),
                                 where_of(origin, p['box'], origin[2]), actors=[p['actor'], wall['actor']])
    return dict(doorways=doors, blocked=blocked)


def judged_for_cover(p):
    """Whether a copy is one the grid hint judges as the cover audit would: of the cover family, 40 high or more, no
    door or window, not part of an assembly (the audit judges an assembly's parts together, on a build, and a car need
    not stand on the grid) or a pasted prefab, its cover not switched off."""
    if p['kind'] != 'copy' or p['box'] is None or p['cls'] not in COVER_FAMILY:
        return False
    if p['box'][5] - p['box'][4] < JUDGED_HEIGHT or p.get('link') or (p['record'].get('flags') or {}).get('cover') is False:
        return False
    return not any(g.get('prefab') for g in p['groups'])


def fits(size):
    """The numbers of tiles a piece `size` across stands on, centred, with its faces where the game's cover rule reads
    them: a face no more than 40 inside the tile line it looks across and no more than 28 past it (kept to 36 and
    24). 0 is a thin piece on a tile line."""
    return [n for n in range(0, int(size // TILE) + 3) if -24.0 <= (TILE * n - size) / 2 <= 36.0]


def off_grid(box, origin):
    """How far a box's middle is from the nearest place its tiles put it, on x and on y, and how many tiles it takes
    each way there."""
    out, tiles = [], []
    for lo, hi, o in ((box[0], box[1], origin[0]), (box[2], box[3], origin[1])):
        best = None
        for n in fits(hi - lo):
            want = TILE / 2 * (n % 2)                   # odd: a tile's middle; even (and thin): a tile line
            off = (((lo + hi) / 2 - o - want + TILE / 2) % TILE) - TILE / 2
            if best is None or abs(off) < abs(best[0]):
                best = (off, n)
        best = best or (0.0, 0)
        out.append(best[0])
        tiles.append(best[1])
    return out, tiles


def check_grid(result, pieces, origin, key=None):
    """Each piece that looks like cover against the tile grid: off its tiles, turned off a quarter turn, or tipped.
    By the drawn box, not the collision: a hint of where to look; the cover audit on a build is the verdict."""
    judged = [p for p in pieces.items if judged_for_cover(p)]
    off = 0
    for p in judged:
        r = p['record'].get('rotation') or [0, 0, 0]
        turn = quarter_off(yaw_deg(r))
        tilt = max(abs(((yaw_deg(r, k) + 180) % 360) - 180) for k in (0, 2))
        box = p['box']
        if abs(turn) > 0.01:            # judged as it would stand turned onto the grid
            square = (yaw_deg(r) - turn)
            local = sized(pieces.sources.get(p['record'])['box'], p['record'].get('sizeBy')) if p['how'] == 'source' else None
            if local:
                x, y, z = p['record']['location']
                box = map_doc.turned_box(local, x, y, z, square)
        (dx, dy), tiles = off_grid(box, origin)
        if abs(turn) > TURN_TOL or tilt > TURN_TOL or abs(dx) > GRID_TOL or abs(dy) > GRID_TOL:
            off += 1
            what = []
            if abs(dx) > GRID_TOL or abs(dy) > GRID_TOL:
                what.append('its box\'s middle is %+.0f, %+.0f off the place %d by %d tiles put it' % (dx, dy, tiles[0], tiles[1]))
            if abs(turn) > TURN_TOL:
                what.append('turned %+.1f degrees off a quarter turn' % turn)
            if tilt > TURN_TOL:
                what.append('tipped %.1f degrees' % tilt)
            result.judge('off-grid', '%s: %s; a side may give no cover (check cover on a build is the verdict; '
                         'mapmaker patch to-grid%s moves it onto its tiles if it should stand there)'
                         % (p['label'], '; '.join(what), ' %s' % key if key else ''), where_of(origin, p['box'], origin[2]),
                         actor=p['actor'], off=[round(dx, 1), round(dy, 1)], turn=round(turn, 2), tilt=round(tilt, 2))
    return dict(judged=len(judged), offGrid=off)


def blocks_of(document):
    return [a for a in document.get('added') or [] if (a.get('template') or {}).get('kind') == 'cover'
            and (a.get('cover') or {}).get('type') in ('high', 'low', 'block')]


def check_blocks(result, document, origin, labels=None):
    """Every cover block and Blocker against the tile lines: how far each side of its footprint lies from a line, how
    far it is turned. The game keeps cover and walking per tile: a block that reaches into a tile by more than its
    leeway marks it, or leaves its own tile's half empty (one 14 to 18 off lost a side of cover; 43 off, seven of
    eight)."""
    labels = labels or {}
    blocks = blocks_of(document)
    bad = 0
    off = lambda v, o: ((v - o + TILE / 2) % TILE) - TILE / 2     # noqa: E731 (signed distance to the nearest line)
    for a in blocks:
        c = a['cover']
        deg = yaw_deg(a.get('rotation'))
        turn = quarter_off(deg)
        b = cover_box(a)
        offs = (off(b[0], origin[0]), off(b[1], origin[0]), off(b[2], origin[1]), off(b[3], origin[1]))
        worst = max(abs(v) for v in offs)
        if worst > BLOCK_TOL or abs(turn) > BLOCK_TURN:
            bad += 1
            what = {'high': 'high cover block', 'low': 'low cover block', 'block': 'Blocker'}[c['type']]
            result.error('block-off-grid', 'the %s %s (%s) lies off the tile lines: its sides by x %+.1f %+.1f, y %+.1f %+.1f'
                         '%s. The game keeps cover per tile: move it (with the pieces it stands for, by the same step) so '
                         'its sides lie on the lines' % (
                             what, labels.get(a['actor'], short(a['actor'])), ' x '.join('%g' % v for v in c['size']), *offs,
                             ', turned %+.2f degrees' % turn if abs(turn) > BLOCK_TURN else ''),
                         where_of(origin, b, origin[2]), actor=a['actor'], off=[round(v, 1) for v in offs], turn=round(turn, 2))
    return dict(blocks=len(blocks), offLines=bad)


def check_breakables(result, pieces, origin):
    """Every cover block and Blocker against the pieces it stands over: a block over a breakable piece (a prop or a
    collectible) must be a group of its own with that piece, breaking together, or it outlives the piece as an
    invisible wall. The piece a block is for fills its box (more than half the joint footprint shared), or the block
    stands inside it on its middle (a one-tile block under a drift wider than a tile)."""
    blocks = [p for p in pieces.items if p['kind'] == 'cover' and (p['record'].get('cover') or {}).get('type') in ('high', 'low', 'block')]
    candidates = [p for p in pieces.items if p['kind'] == 'copy' and p['box'] is not None]
    candidates += [p for p in pieces.base if p['box'] is not None and footprint(p['box']) < 1500 * 1500]
    counts = collections.Counter()
    for b in blocks:
        bb = b['box']
        sx, sy = bb[1] - bb[0], bb[3] - bb[2]
        under, unknown = [], []
        for p in candidates:
            box = p['box']
            o = overlap(bb, box)
            if o[0] <= 8 or o[1] <= 8 or o[2] <= 4:
                continue
            area = footprint(box)
            if o[0] * o[1] < 0.2 * min(area, sx * sy):
                continue
            within = (o[0] * o[1] >= 0.9 * sx * sy and abs((box[0] + box[1]) / 2 - (bb[0] + bb[1]) / 2) <= 32
                      and abs((box[2] + box[3]) / 2 - (bb[2] + bb[3]) / 2) <= 32)
            share = 1.0 if within else o[0] * o[1] / (area + sx * sy - o[0] * o[1])
            if p['cls'] is None:
                unknown.append(p)
            under.append((p, share))
        breaking = [p for p, share in under if p['cls'] in BREAKABLE and share > 0.5]
        frac = [p for p, _ in under if p['cls'] in FRACTURED]
        own = [g for g in b['groups'] if g.get('breakTogether')]
        keys = {(p['actor'] if not p['base'] else ('base', p['actor'])) for p in breaking}

        def members(g):
            return {m.get('added') or ('base', m.get('actor')) for m in g.get('members') or []}
        where = where_of(origin, bb, origin[2])
        if unknown:
            counts['unknown'] += 1
            result.skip('block-piece-unknown', '%s stands over %s, whose class is not known here: whether it can break '
                        'was not checked' % (b['label'], ', '.join(p['label'] for p in unknown)), where, actor=b['actor'])
        if not breaking:
            counts['frac' if frac else 'free'] += 1
            if frac:
                result.judge('block-over-fractured', '%s stands over %s, which breaks by parts: no group can take the block '
                             'with the part under it; look whether the cover should stay when it breaks'
                             % (b['label'], ', '.join(p['label'] for p in frac)), where, actor=b['actor'])
            continue
        good = [g for g in own if members(g) == keys | {b['actor']}]
        if good:
            counts['grouped'] += 1
            continue
        counts['fault'] += 1
        why = ('its group that breaks together holds %d members, not just the block and its piece(s)' % len(own[0].get('members') or [])
               if own else 'it is in a group that does not break together' if b['groups'] else 'it is in no group')
        result.error('block-not-grouped', '%s stands over %s, which can break; %s, so the block would outlive it as an '
                     'invisible wall: make the block and the piece(s) a group of their own that breaks together'
                     % (b['label'], ', '.join(p['label'] for p in breaking), why), where, actor=b['actor'],
                     pieces=[p['actor'] for p in breaking])
    return dict(blocks=len(blocks), **{k: counts[k] for k in ('grouped', 'free', 'frac', 'fault', 'unknown')})


GROUP_KINDS = ('pair', 'prefab', 'light', 'ladder', 'load', 'site', 'other')
ONE_PLACE = 4 * TILE        # a group whose members all stand within this of its middle, across, stands at one place
LIGHTS, EFFECTS = ('point', 'spot'), ('effect', 'sound', 'flare')


def group_kind(g, by_actor):
    """What a group is, by the skill's rule of what a group may hold (its references/cover-audit.md, Groups: what
    must break together, or one thing): 'pair' (cover blocks with the breakable pieces they stand for, breaking
    together), 'prefab' (a pasted prefab or building), 'light' (a piece or two with their lights: a lamp post and its
    light), 'ladder' (an invisible ladder with what it climbs onto), 'load' (two or three pieces breaking together: a
    load on its pallet or its forks, a plant in its tub), 'site' (one place's pieces with their effects: a fog pod with
    its vapour, rubble and glow), or 'other' (anything else: a zone, a cover site, a row), which is listed for a look.
    The last four stand at one place (every member within ONE_PLACE of their middle, across)."""
    if g.get('prefab'):
        return 'prefab'
    members = g.get('members') or []
    if any('building' in m for m in members):
        return 'prefab'
    added = [by_actor.get(m.get('added')) for m in members if m.get('added')]
    blocks = [a for a in added if a and kind_of(a) == 'cover']
    if blocks and g.get('breakTogether') and len(blocks) < len(members):
        return 'pair'
    if len(added) != len(members) or not all(added):
        return 'other'      # (a group of the map's own pieces, or of groups: a look decides)
    kinds = collections.Counter('copy' if kind_of(a) == 'copy' else 'light' if kind_of(a) in LIGHTS
                                else 'effect' if kind_of(a) in EFFECTS else 'ladder' if kind_of(a) == 'ladder' else 'else'
                                for a in added)
    places = [a.get('location') for a in added if isinstance(a.get('location'), list) and len(a['location']) == 3]
    if len(places) != len(added) or kinds['else']:
        return 'other'
    mx, my = sum(p[0] for p in places) / len(places), sum(p[1] for p in places) / len(places)
    if any(math.hypot(p[0] - mx, p[1] - my) > ONE_PLACE for p in places):
        return 'other'
    if kinds['ladder'] and kinds['copy'] and not kinds['light'] and not kinds['effect']:
        return 'ladder'
    if kinds['copy'] and kinds['effect'] and not kinds['ladder']:
        return 'site'
    if kinds['light'] and 1 <= kinds['copy'] <= 2 and not kinds['ladder']:
        return 'light'
    if g.get('breakTogether') and 2 <= kinds['copy'] <= 3 and kinds['copy'] == len(added):
        return 'load'
    return 'other'


def check_groups(result, document, labels):
    """Every group by what it holds (group_kind). A group holds what must break together or is one thing: a block
    with its piece, a pasted prefab, a post with its light, a ladder with what it climbs, a load on its pallet, a pod
    with its own site; any other is listed for a look (a group by zone is dissolved)."""
    by_actor = {a.get('actor'): a for a in document.get('added') or []}
    kinds = collections.Counter()
    for g in document.get('groups') or []:
        k = group_kind(g, by_actor)
        kinds[k] += 1
        if k == 'other':
            what = collections.Counter()
            for m in g.get('members') or []:
                a = by_actor.get(m.get('added'))
                what[(labels.get(m['added'], short(m['added'])).split(' (')[-1].rstrip(')') if a and m['added'] in labels
                      else kind_of(a) if a else 'the map\'s piece' if m.get('actor') else 'a group' if m.get('group')
                      else 'a light' if m.get('light') else '?')] += 1
            result.judge('group', 'a group of %d (%s%s): group only what breaks together or is one thing; explain or dissolve it'
                         % (len(g.get('members') or []), ', '.join('%s x%d' % kv for kv in sorted(what.items())),
                            ', breaking together' if g.get('breakTogether') else ''), g.get('id'))
    return dict(groups=sum(kinds.values()), **{k: kinds[k] for k in GROUP_KINDS})


# ---- wall faces ----------------------------------------------------------------------------------------------------

FACE_CELL, FACE_OFF, FACE_MARGIN = 8.0, 14.0, TILE * 3


def side_materials(mesh, side, w):
    """The materials side `side` of the look `mesh` shows on a wall of this one's size, bottom to top (the look shaped
    as the Build shapes it; a storey-high wall shows only what lies under the look's first split)."""
    import looks
    import wall_profile
    e = looks.entry('wall', mesh)
    if not e or not e.get('recipe'):
        return ('?' + str(mesh).split('.')[-1],)
    R = wall_profile.free_shape(e['recipe'], float(w.get('y0', -8)), float(w.get('y1', 8)), float(w.get('z0', -16)), float(w.get('z1', 256)))
    names = {s['slot']: s['material'].split('.')[-1] for s in e['facts']['slots']}
    slots = list(R['slots'].get('side' + side) or [])
    edges = [float(w.get('z0', -16))] + [float(s) for s in R['splits'][side]] + [float(w.get('z1', 256))]
    out = []
    for k, slot in enumerate(slots):
        lo, hi = (edges[k], edges[k + 1]) if k + 1 < len(edges) else (edges[-1], edges[-1])
        if min(hi, float(w.get('z1', 256))) - max(lo, float(w.get('z0', -16))) > 4 and names.get(slot) not in out:
            out.append(names.get(slot, '?'))
    return tuple(out) or ('(trim only)',)


def picture_words(zone):
    """A zone's material from pictures in words, by its id (made_materials.asset_of: one naming limewash is
    'limewash (from pictures)'), so two of them on one face are told apart."""
    asset = made_materials.asset_of(zone)
    return '%s (from pictures)' % asset['asset'] if asset else 'a material from pictures'


class Wall:
    def __init__(self, record, materials):
        self.rec = record
        self.w = w = record['generated']['wall']
        self.x, self.y, self.z = record['location']
        a = math.radians(yaw_deg(record.get('rotation')))
        self.c, self.s = math.cos(a), math.sin(a)
        self.z0, self.z1 = self.z + w.get('z0', -16), self.z + w.get('z1', 256)
        self.faces, named = {}, {}
        for X in 'AB':
            entry = (w.get('sides') or {}).get(X, X)
            v = made_materials.face_base(entry, X)      # (what the face shows; a face entry's zones apart)
            self.faces[X] = (v['look']['mesh'], v['side']) if isinstance(v, dict) else ((w.get('look') or {}).get('mesh', 'default'), v)
            # (a face naming game materials shows them: its band's, then its surface's)
            zones = made_materials.face_zones(entry)
            named[X] = tuple(made_materials.path_of(zones[k]) or picture_words(zones[k]) for k in ('band', 'surface') if k in zones)
        self.mats = {X: named[X] or materials(*self.faces[X], w) for X in 'AB'}

    def world(self, lx, ly):
        return self.x + lx * self.c - ly * self.s, self.y + lx * self.s + ly * self.c

    def local(self, wx, wy):
        dx, dy = wx - self.x, wy - self.y
        return dx * self.c + dy * self.s, -dx * self.s + dy * self.c


def patches(here):
    """The free patches of a storey's plan with its made walls drawn on a fine grid: (label grid, solid grid, sizes,
    boxes, the grid's corner and size, the outside's label)."""
    pts = [w.world(lx, ly) for w in here for lx in (w.w.get('x0', 0), w.w['x1']) for ly in (w.w.get('y0', -8), w.w.get('y1', 8))]
    bx0, by0 = min(p[0] for p in pts) - FACE_MARGIN, min(p[1] for p in pts) - FACE_MARGIN
    nx = int((max(p[0] for p in pts) + FACE_MARGIN - bx0) / FACE_CELL) + 1
    ny = int((max(p[1] for p in pts) + FACE_MARGIN - by0) / FACE_CELL) + 1
    solid = [[False] * nx for _ in range(ny)]
    for w in here:
        x0, x1, y0, y1 = w.w.get('x0', 0) - 6, w.w['x1'] + 6, w.w.get('y0', -8) - 2, w.w.get('y1', 8) + 2
        cs = [w.world(lx, ly) for lx in (x0, x1) for ly in (y0, y1)]
        i0, i1 = int((min(p[0] for p in cs) - bx0) / FACE_CELL), int((max(p[0] for p in cs) - bx0) / FACE_CELL) + 1
        j0, j1 = int((min(p[1] for p in cs) - by0) / FACE_CELL), int((max(p[1] for p in cs) - by0) / FACE_CELL) + 1
        for j in range(max(j0, 0), min(j1 + 1, ny)):
            for i in range(max(i0, 0), min(i1 + 1, nx)):
                lx, ly = w.local(bx0 + (i + 0.5) * FACE_CELL, by0 + (j + 0.5) * FACE_CELL)
                if x0 <= lx <= x1 and y0 <= ly <= y1:
                    solid[j][i] = True
    label = [[-1] * nx for _ in range(ny)]
    sizes, boxes = [], []
    for sj in range(ny):
        for si in range(nx):
            if solid[sj][si] or label[sj][si] >= 0:
                continue
            k, n, box, stack = len(sizes), 0, [si, sj, si, sj], [(si, sj)]
            label[sj][si] = k
            while stack:
                i, j = stack.pop()
                n += 1
                box = [min(box[0], i), min(box[1], j), max(box[2], i), max(box[3], j)]
                for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if 0 <= a < nx and 0 <= b < ny and not solid[b][a] and label[b][a] < 0:
                        label[b][a] = k
                        stack.append((a, b))
            sizes.append(n)
            boxes.append(box)
    return label, solid, sizes, boxes, (bx0, by0, nx, ny), label[0][0]


def check_faces(result, document, origin, labels=None, materials=side_materials):
    """What each face of each made wall shows, by where it looks: the outside, or into which room (a patch the
    storey's made walls close, their openings closed). Each face that shows another material than its patch's
    commonest is listed for a look: one material round the outside of a building and one round each room, but for
    exceptions that are meant."""
    labels = labels or {}
    records = [r for r in document.get('added') or [] if (r.get('generated') or {}).get('kind') == 'fracWall']
    if not records:
        return dict(walls=0, faces=0, odd=0)
    walls = [Wall(r, materials) for r in records]
    odd = 0
    for level in sorted({round(w.z) for w in walls}):
        here = [w for w in walls if w.z0 <= level + 40 <= w.z1]       # (a wall counts in the storey it stands 40 into)
        if not here:
            continue
        label, solid, sizes, boxes, (bx0, by0, nx, ny), outside = patches(here)

        def name(k):
            if k == outside:
                return 'the outside'
            b = boxes[k]
            i0, j0 = tile_of(origin, bx0 + b[0] * FACE_CELL, by0 + b[1] * FACE_CELL)
            i1, j1 = tile_of(origin, bx0 + (b[2] + 1) * FACE_CELL, by0 + (b[3] + 1) * FACE_CELL)
            return 'the room at tiles %.1f, %.1f to %.1f, %.1f' % (i0, j0, i1, j1)
        on = collections.defaultdict(list)
        for w in here:
            for X in 'AB':
                ly = w.w.get('y1', 8) + FACE_OFF if X == 'A' else w.w.get('y0', -8) - FACE_OFF
                seen = collections.Counter()
                lx = w.w.get('x0', 0) + 8
                while lx < w.w['x1'] - 4:
                    wx, wy = w.world(lx, ly)
                    i, j = int((wx - bx0) / FACE_CELL), int((wy - by0) / FACE_CELL)
                    if 0 <= i < nx and 0 <= j < ny and not solid[j][i]:
                        seen[label[j][i]] += 8
                    lx += 8
                for k, n in seen.items():
                    if n >= 40:
                        on[k].append((w, X, n))
        for k, faces in on.items():
            tally = collections.Counter()
            for w, X, n in faces:
                tally[w.mats[X]] += n
            best = tally.most_common(1)[0][0]
            for w, X, n in faces:
                if w.mats[X] != best:
                    odd += 1
                    result.judge('wall-face', '%s face %s shows %s over %.0f units into %s, whose commonest is %s: one '
                                 'material round each room and round the outside, unless this one is meant'
                                 % (labels.get(w.rec['actor'], short(w.rec['actor'])), X, '+'.join(w.mats[X]), n, name(k), '+'.join(best)),
                                 w.rec['actor'], storey=level, face=X)
    return dict(walls=len(walls), faces=2 * len(walls), odd=odd)


# ---- what the base map leaves ---------------------------------------------------------------------------------------

def check_leftovers(result, document, scene, pieces, dims):
    """The base map's own pieces left inside the grid of a project whose pieces were cleared: what a clear should
    have taken (a landing's own actors are the landing's, and stay)."""
    cleared = document.get('cleared')
    if not (cleared is True or isinstance(cleared, dict) and cleared.get('pieces') is not None):
        result.skip('leftovers', 'the project\'s pieces were not cleared: the base map\'s pieces are its own, and none is a leftover')
        return dict(left=None)
    landing = {a.get('path') for l in scene.s.get('landings') or [] for a in l.get('actors') or []}
    o = scene.origin
    left = 0
    for p in pieces.base:
        b = p['box']
        x, y = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        if p['actor'] in landing or p.get('role') == 'backdrop':
            continue
        if not (o[0] <= x <= o[0] + TILE * dims[0] and o[1] <= y <= o[1] + TILE * dims[1]):
            continue
        left += 1
        result.warn('base-left', '%s stays inside the grid of a cleared map: delete it, or say why it stays' % p['label'],
                    where_of(o, b, o[2]), actor=p['actor'])
    return dict(left=left)


# ---- one run of every part ------------------------------------------------------------------------------------------

PARTS = ('overlaps', 'support', 'doors', 'grid', 'blocks', 'breakables', 'groups', 'faces', 'leftovers', 'models', 'materials')


def check_materials(result, document, labels, table, custom=None):
    """The game materials made pieces name on their zones, judged as the Build judges them (tools/editor/zone_edits.py
    lowered, on `table`: a function giving the capture of them from the workspace's cache and install): a material the
    Build does not offer on that kind of piece (`material-refused`), one the index can't judge (`material-unknown`), one
    no map of the install holds (`material-missing`), a zone not offered yet, a material from pictures the workspace
    lacks (`custom-material-missing`; `custom`: its capture by id, material_page.Live on the workspace's assets), one that
    goes on no slot or loses its slots to another zone: each warned, the zone keeping its look's own material in the
    build; a zone drawn in the same slots as another, noted. A cache with no index of the game's materials is warned
    once (what makes it said)."""
    import made_materials
    import zone_edits
    pieces = named = left = 0
    captured = []

    def once():
        if not captured:
            captured.append(table())
        return captured[0]
    for rec in document.get('added') or []:
        g = rec.get('generated') if isinstance(rec, dict) else None
        if not isinstance(g, dict) or g.get('kind') not in made_materials.KINDS or not made_materials.named(g):
            continue
        actor = rec.get('actor')
        label = labels.get(actor) or short(actor or '?')
        if made_materials.problem(g):
            result.warn('materials-malformed', '%s: its materials are not ones the editor reads (%s): the Build leaves it out'
                         % (label, made_materials.problem(g)[1]), actor=actor)
            continue
        pieces += 1
        n = made_materials.stripped(g)[made_materials.KINDS[g['kind']]]
        out = zone_edits.lowered(g['kind'], g, {k: v for k, v in n.items() if k not in ('plain', 'mappingOrigin')}, once,
                                 custom)
        for level, code, words, extra in out['messages']:
            if code == 'named-material' and not any(made_materials.asset_of(e) for _, e in made_materials.named(g)):
                continue
            (result.warn if level == 'warn' else result.note)(code, label + words, actor=actor, **(
                {'next': 'mapmaker looks material --on %s <words>' % {'fracWall': 'wall', 'fracSlab': 'floor', 'ground': 'ground'}[g['kind']]}
                if code.startswith('material-') else {'next': 'mapmaker looks material --scan'} if code == 'materials-not-scanned'
                else {'next': 'mapmaker looks material --mine'} if code.startswith('custom-material') else {}))
        named += sum(1 for r in out['rows'] if r['status'] == 'named')
        left += sum(1 for r in out['rows'] if r['status'] != 'named')
    return dict(pieces=pieces, named=named, leftOff=left)


def check_models(result, pieces, origin, corner=None):
    """Each placed model whose collision fills a tile and gives the tile beyond no cover (F-318), forecast before any
    build from its asset's collision at its place, turn and scale on the map's tile grid over flat ground at its foot
    (model_tiles.forecast, the Build's tile rule): `cover-gap`, as the compiler's for a sized copy; a built map's own
    tiles are mapmaker check cover's. A model whose cover is off, or that collides with nothing, has none to lose.
    `corner` the tile corner the game counts from (game_scene.Scene.tiles; a unit under `origin` where it is not
    given: KB-135)."""
    import asset_refs
    import made_model
    import model_tiles
    models = [p for p in pieces.items if p['kind'] == 'model' and p.get('roles') is not None]
    corner = list(corner) if corner else [float(v) - 1 for v in origin]
    gaps = forecast = 0
    for p in models:
        if not p['roles'].get('cover') or not p.get('collides'):
            continue
        g = p['record']['generated']
        try:
            asset = pieces.assets.model(p['asset'])['record']
            geo = pieces.assets.geometry(p['asset'])
            if p.get('wreckOf'):
                # (built broken: its wreck where its whole model leaves it, model_wrecks.placed)
                import model_wrecks
                geo = model_wrecks.placed(geo, p.get('offset'), asset)
            elements, _ = made_model.solids(geo, asset_refs.scale_of(g),
                                            asset['collision']['mode'], asset['collision'].get('cell'))
        except (ValueError, KeyError) as error:
            result.skip('model-forecast', '%s: its tiles can\'t be forecast (%s)' % (p['label'], error), actor=p['actor'])
            continue
        if not elements:
            continue
        rotation = p['record'].get('rotation') or [0, 0, 0]
        # (on the tiles the game counts, a unit under the level volume's grid, as the compiler's: KB-135)
        try:
            f = model_tiles.forecast(elements, p['record']['location'], rotation, corner[:2], p['box'][4], p['roles'])
        except model_tiles.ForecastLimit as error:      # (KB-163: refused before any tile is made)
            result.skip('model-forecast', '%s: %s' % (p['label'], error), actor=p['actor'])
            continue
        forecast += 1
        for gap in f['gaps']:
            gaps += 1
            result.warn('cover-gap', '%s fills the tile beside %.0f, %.0f with a side too far into it for that tile to have '
                        'cover from it (%s; F-318): no one stands in the filled tile, and this one gets none. A side within '
                        '32 units of a tile line, or 56 or more into the tile, keeps cover: move, turn or scale the model, '
                        'or set a finer collision (a forecast on its collision; mapmaker check cover reads a build)' % (
                            p['label'], gap['at'][0], gap['at'][1], ', '.join(gap['ways'])),
                        where_of(origin, [gap['at'][0] - 48, gap['at'][0] + 48, gap['at'][1] - 48, gap['at'][1] + 48,
                                          gap['at'][2], gap['at'][2]], origin[2]), actor=p['actor'], ways=gap['ways'])
    return dict(models=len(models), forecast=forecast, gaps=gaps)


def check_slot_materials(result, pieces):
    """Each placed model (and the wreck it leaves) whose slot is bound to a material from pictures the workspace lacks
    or can't read: `model-slot-material-missing`, as the compiler's (model_edits.bound_slots): the slot is built in its
    file's own material until the material is back. Once a model and slot, whatever its placements."""
    import asset_breaks
    from projects import ProjectError
    said, missing = set(), 0
    for p in pieces.items:
        if p['kind'] != 'model' or not p.get('asset'):
            continue
        try:
            record = pieces.assets.model(p['asset'])['record']
        except (ValueError, TypeError):
            continue        # (the model itself missing: model-missing says so)
        owners = [(p['asset'], record)]
        wid = asset_breaks.wreck_of(record)
        if wid:
            try:
                owners.append((wid, pieces.assets.model(wid)['record']))
            except (ValueError, TypeError):
                pass        # (model-wreck-missing says so)
        for aid, rec in owners:
            for slot in rec.get('slots') or []:
                ref = slot.get('material') if isinstance(slot, dict) else None
                if not isinstance(ref, dict) or 'asset' not in ref or (aid, slot.get('name')) in said:
                    continue
                try:
                    pieces.assets.store.load('material', ref['asset'])
                    continue
                except (ProjectError, OSError) as error:
                    why = getattr(error, 'message', None) or str(error)
                said.add((aid, slot.get('name')))
                missing += 1
                result.warn('model-slot-material-missing', '%s: the slot "%s" of %s names the material %s, which the workspace '
                            'lacks or can\'t read (%s): the Build builds that slot in its file\'s own material until it is '
                            'back' % (p['label'], slot.get('name'), aid, ref['asset'], why.rstrip('.')), actor=p['actor'],
                            material=ref['asset'], next='mapmaker asset list --type material (the workspace\'s); mapmaker '
                                                        'asset set %s --material "%s=<another id>"' % (aid, slot.get('name')))
    return dict(slotMaterialsMissing=missing)


def no_materials():
    return dict(indexed=False, entries={}, twins={}, notes=[dict(code='materials-not-scanned', words='no index of the game\'s '
                                                                 'materials was read for this check')])


def check_document(result, document, scene, sources=None, tags=None, boxes=None, donor=None, parts=PARTS, key=None,
                   floors=None, pasted=None, assets=None, materials=None, custom=None):
    """Every part over a document; each part's counts in result.data['coverage'][part]. A part that fails to run is an
    error of its own (`part-failed`), never a pass. `scene`: the base map's export (game_scene.Scene); `pasted`: the
    pieces pastes made, {actor: prefab} (pasted_pieces)."""
    origin = list(scene.origin)
    stage = (document.get('stage') or {}).get('grid')
    dims = (list(stage) + scene.dimensions[len(stage):]) if stage else list(scene.dimensions)
    pieces = Pieces(document, scene, sources, tags, boxes, donor, assets)
    labels = {p['actor']: p['label'] for p in pieces.items}
    for actor, (asset, why) in sorted(pieces.models_missing.items()):
        # (the compiler leaves such a model out of the build, model-missing, the project keeping it)
        result.warn('model-missing', '%s places the model %s, which has no box here: %s. The Build leaves it out (the project '
                    'keeps it), and the overlap, support and door parts leave it out' % (labels.get(actor, short(actor)), asset, why),
                    actor=actor, next='mapmaker asset list (the workspace\'s models); mapmaker asset import <file.glb> brings one in')
    if floors is None:
        floors = base_floors(document, scene)
    coverage = result.data.setdefault('coverage', {})
    added = pieces.items
    coverage['pieces'] = dict(added=len(added), boxed=sum(1 for p in added if p['box'] is not None),
                              notBoxed=dict(pieces.unknown), base=len(pieces.base),
                              byHow=dict(collections.Counter(p['how'] or 'none' for p in added)))
    if pieces.unknown:
        result.skip('no-box', '%d copied piece(s) have no measured box (their sources are not in maps/%s/sources.json and '
                    'their maps are not prepared): left out of the overlap, support, door and grid parts (%s)'
                    % (sum(pieces.unknown.values()), key or '<key>', ', '.join('%s: %d' % kv for kv in sorted(pieces.unknown.items()))),
                    next='mapmaker sources resolve %s <Map:Actor> ...' % (key or '<key>'))
    run = dict(overlaps=lambda: check_overlaps(result, pieces, origin),
               support=lambda: check_support(result, pieces, origin, floors, pasted),
               doors=lambda: check_doors(result, pieces, origin),
               grid=lambda: check_grid(result, pieces, origin, key),
               blocks=lambda: check_blocks(result, document, origin, labels),
               breakables=lambda: check_breakables(result, pieces, origin),
               groups=lambda: check_groups(result, document, labels),
               faces=lambda: check_faces(result, document, origin, labels),
               leftovers=lambda: check_leftovers(result, document, scene, pieces, dims),
               # (and its breaking models: their wrecks, a durability on a whole one, a blast near the squad or an
               # objective: model_break_checks.py)
               models=lambda: dict(check_models(result, pieces, origin, scene.tiles),
                                   **model_break_checks.check(result, pieces, document, scene, origin),
                                   **check_slot_materials(result, pieces)),
               materials=lambda: check_materials(result, document, labels, materials or no_materials, custom))
    for part in parts:
        try:
            coverage[part] = run[part]()
        except Exception as error:      # noqa: BLE001 (a part that could not run fails the check, said with its reason)
            traceback.print_exc(file=sys.stderr)
            coverage[part] = None
            result.error('part-failed', 'the %s part could not run (%s: %s): nothing it checks is known' % (part, type(error).__name__, error))
    return pieces


def base_floors(document, scene):
    """The base map's floor tiles that stay under a project: those whose floor is no piece of the export (terrain or
    the level's own geometry) or a piece the project does not delete. [(x, y, z)]."""
    gone = {(o.get('target') or {}).get('actor') for o in document.get('overrides') or [] if o.get('deleted')}
    return [tuple(f['location']) for f in (scene.s.get('tactical') or {}).get('floorTiles') or [] if f.get('actor') not in gone]


# ---- what a check of a map reads ------------------------------------------------------------------------------------

def pasted_pieces(folder, run, document):
    """The pieces pastes made that the document still has: {actor: the prefab's name}. From the groups the page marks
    with the prefab they were placed from, the pastes of the generation the run stands on (map_runs.generator_run) and
    each `prefab paste` since then, up to this run, not taken out (each records the actors it made)."""
    have = {a.get('actor') for a in document.get('added') or []}
    groups = {g.get('id'): g for g in document.get('groups') or []}
    out = {}

    def members(g, seen):
        for m in g.get('members') or []:
            if m.get('added'):
                yield m['added']
            elif m.get('group') in groups and m['group'] not in seen:
                seen.add(m['group'])
                yield from members(groups[m['group']], seen)
    for g in groups.values():
        if isinstance(g.get('prefab'), dict):
            for actor in members(g, {g.get('id')}):
                out.setdefault(actor, g['prefab'].get('name') or 'its prefab')
    generation = map_runs.generator_run(run)
    since, until = map_runs.run_order(generation.name) if generation else None, map_runs.run_order(run.name)
    for path in folder.runs.glob('*/run.json'):
        order = map_runs.run_order(path.parent.name)
        if order > until or (since is not None and order < since):
            continue
        try:
            record = map_runs.read_json(path)
        except (OSError, ValueError):
            continue
        if generation is not None and path.parent.name == generation.name:
            for p in record.get('pastes') or []:
                for actor in p.get('actors') or []:
                    out.setdefault(actor, p.get('prefab') or 'its prefab')
        paste = record.get('paste')
        if paste and not paste.get('unpasted'):
            for actor in paste.get('actors') or []:
                out.setdefault(actor, (paste.get('prefab') or {}).get('name') or 'its prefab')
    return {actor: name for actor, name in out.items() if actor in have}


def donor_scenes(ws):
    """A function giving a prepared map's export by its name, or None (read once each)."""
    kept = {}

    def donor(package):
        key = str(package or '').lower()
        if key not in kept:
            try:
                kept[key] = game_scene.open_scene(ws, package)
            except Stop:
                kept[key] = None
        return kept[key]
    return donor


class SavedProject:
    """The saved project a document check reads: its document (the workspace's saved file now, read as a build
    captures it: map_runs.saved_file), the run it is kept in, the base map's export, the map's sources and what the
    generator wrote beside the run."""

    def __init__(self, ws, key, client=None):
        self.ws, self.folder = ws, map_runs.map_of(ws, key)
        record = self.folder.record()
        self.document, data = map_runs.saved_file(ws, client, record['id'])
        self.sha256 = map_runs.sha256(data)
        self.run = map_runs.run_for(self.folder, self.document, data)
        self.scene = game_scene.scene_of(ws, self.document)
        self.sources = map_runs.read_json(self.folder.sources_file) if self.folder.sources_file.is_file() else None
        self.tags, self.tags_from = map_runs.generator_file(self.run, 'tags.json')
        self.boxes, _ = map_runs.generator_file(self.run, 'boxes.json')
        self.pasted = pasted_pieces(self.folder, self.run, self.document)


CHECKING = 'checking'       # (in the workspace's state folder: the copies of packages checks read, each gone as its check ends)
BUILD_RUN_HELP = ('a build attempt\'s run other than the newest (mapmaker runs <key> lists them): read only while its package '
                  'is still in the builds folder, and one of an earlier save as historical')
LEFT_OVER = 86400.0         # a copy older than this was left by a check that was stopped, and goes


class BuiltRun:
    """The build a check of a map reads, proven to be what it says as the check begins and again as it ends.

    By default the newest build attempt that ended built (one whose end was not seen is settled from its package
    first: map_runs.settle), and only when it is a build of the project as saved now: the workspace's saved file is
    read as a build captures it (map_runs.current_save) and its SHA-256 compared with the bytes the attempt built, so
    a save made in any way since (a settings command, a fetch, a put, the page) leaves no current check of an earlier
    build, whether or not a run records that save (a conflict, code `stale-save`). `run` names an attempt
    (--build-run): one of an earlier save is read only while its exact package still verifies, and is historical:
    its findings are said to be about that save and are noted apart from the current ones.

    Used as a context manager it copies the package under the variant's guard into a folder of the check's own and
    proves the copy (map_runs.copy_package; `package` and `upk` then name the copy), so a build that replaces the
    package meanwhile changes nothing the check reads; the copy goes when it ends. `finish` proves the save and the
    package once more as the check ends and keeps the report on the attempt's run: a change meanwhile leaves no pass
    (the check is noted stale and answers a conflict)."""

    def __init__(self, ws, key, run=None):
        self.ws, self.key, self.folder = ws, key, map_runs.map_of(ws, key)
        self.project_id = self.folder.record()['id']
        self.run = self.chosen(run)
        self.package, self.manifest = map_runs.package_of(self.run)
        self.build = self.run.record['build']
        self.sha256 = (self.run.record.get('project') or {}).get('sha256')
        current = map_runs.current_save(ws, self.project_id)
        self.current = current[0] if current else None
        self.historical = current is None or map_runs.sha256(current[1]) != self.sha256
        if self.historical and not run:
            raise Stop(CONFLICT, self.stale_words(), code='stale-save', next=self.again())
        self.document = self.run.project()
        self.input = self.run.input_run()
        self.scene = game_scene.scene_of(ws, self.document)
        self.sources = map_runs.read_json(self.folder.sources_file) if self.folder.sources_file.is_file() else None
        self.tags, self.tags_from = map_runs.generator_file(self.run, 'tags.json')
        self.boxes, _ = map_runs.generator_file(self.run, 'boxes.json')
        self.intent, self.intent_from = map_runs.generator_file(self.run, 'intent.json')
        self.pasted = pasted_pieces(self.folder, self.input, self.document)
        self.copy = None
        self.upk = self.map_package(self.package)

    def chosen(self, name):
        """The attempt a check reads: `name`'s, or the newest that ended built (an attempt whose end was not seen is
        settled from its package first)."""
        if name:
            run = self.folder.run(name)
            if not run.record.get('build'):
                raise Stop(UNAVAILABLE, 'the run %s has no build' % name, next='mapmaker runs %s lists the builds' % self.key)
            map_runs.settle(run)
            return run
        for run in self.folder.attempts():
            if run.record['build'].get('state') in map_runs.PENDING:
                map_runs.settle(run)
            if run.record['build'].get('state', 'built') == 'built':
                return run
        raise Stop(UNAVAILABLE, 'the map %r has no build yet' % self.key, next='mapmaker build %s --quick' % self.key)

    def map_package(self, folder):
        import settings as editor_settings
        upk = folder / editor_settings.COOKED / ('%s.upk' % self.build['variant'])
        if not upk.is_file():
            raise Stop(UNAVAILABLE, 'the build of run %s has no map package (%s)' % (self.run.name, upk), code='no-package',
                       next=self.again())
        return upk

    def again(self):
        return 'mapmaker build %s%s, then the checks again' % (self.key, ' --quick' if self.build.get('mode') == 'quick' else '')

    def stale_words(self, during=False):
        built = (self.run.record.get('project') or {}).get('revision')
        if self.current is None:
            return 'the workspace\'s store no longer holds the project%s: run %s\'s build of revision %s is no build of it' % (
                ' (it went while the check ran)' if during else '', self.run.name, built)
        return ('the project was saved again %s (revision %s now; run %s built revision %s, and their bytes differ): what a '
                'check of that build finds is not about the project as it is' % (
                    'while the check ran' if during else 'since run %s\'s build' % self.run.name, self.current.get('revision'),
                    self.run.name, built))

    # ---- the copy a check reads ------------------------------------------------------------------------------------
    def __enter__(self):
        import shutil
        import time
        import uuid
        root = self.ws.state / CHECKING
        for old in (root.iterdir() if root.is_dir() else ()):
            try:
                if time.time() - old.stat().st_mtime > LEFT_OVER:
                    shutil.rmtree(old, ignore_errors=True)
            except OSError:
                pass
        self.copy = root / uuid.uuid4().hex
        try:
            self.package, self.manifest = map_runs.copy_package(self.run, self.copy)
            self.upk = self.map_package(self.package)
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *exc):
        import shutil
        if self.copy is not None:
            shutil.rmtree(self.copy, ignore_errors=True)
            self.copy = None
        return False

    # ---- what the answer says it read, and its end -----------------------------------------------------------------
    def inspected(self):
        """What the check read: the attempt's run and its input, the attempt, quick or baked, the build's id, the variant,
        the project's revision and the SHA-256 of its bytes, the base map's digest, the package's files, whether it is
        the build of the project as saved now (else historical), and the inputs read beside it."""
        build, identity = self.build, self.build.get('identity') or {}
        sources = self.folder.sources_file
        return dict(run=self.run.name, input=self.input.name if self.run.is_attempt() else None, attempt=build.get('attempt'),
                    mode=build.get('mode'), buildId=build.get('buildId'), variant=build.get('variant'),
                    revision=self.document.get('revision'), sha256=self.sha256, sourceSha256=identity.get('sourceSha256'),
                    picture=identity.get('picture'), files=build.get('files'), current=not self.historical,
                    historical=self.historical, currentRevision=self.current.get('revision') if self.current else None,
                    generation=self.tags_from, intent=self.intent_from,
                    sources=map_runs.sha256(sources.read_bytes()) if sources.is_file() else None)

    def label(self, result):
        """The answer named for what it reads (its run and revision, data.inspected); a historical build said."""
        result.revision, result.run = self.document.get('revision'), self.run.name
        result.data['inspected'] = self.inspected()
        if self.historical:
            result.warn('historical-build', '%s; this check reads that build because it was named (--build-run), and what it '
                        'finds is about revision %s alone' % (self.stale_words(), self.document.get('revision')),
                        next=self.again())

    def recheck(self):
        """(code, why) when the package or the save changed since the check began, else None."""
        try:
            map_runs.package_of(self.run)
        except Stop as stop:
            return stop.code or 'stale-build', stop.message
        if not self.historical:
            current = map_runs.current_save(self.ws, self.project_id)
            if current is None or map_runs.sha256(current[1]) != self.sha256:
                self.current = current[0] if current else None
                return 'stale-save', self.stale_words(during=True)
        return None

    def finish(self, result, check=None, name=None, report=None, path=None):
        """The check's end: the save and the package proven again (a change meanwhile makes the answer a conflict, never
        a pass), then, for a `check` noted on the run, its report kept on the attempt's run as `name` (the answer, or the
        dict `report` with what was inspected added), or the file `path` the check wrote, and noted."""
        stale = self.recheck()
        ended(result, stale, self.again())
        if check is None:
            return result
        self.run.load()         # (a check noted on the run meanwhile stays)
        if name:
            body = result.as_dict() if report is None else dict(report, inspected=result.data.get('inspected'), status=result.outcome(),
                                                                **({'stale': stale[1]} if stale else {}))
            path = self.run.keep_json(name, body)
            result.keep(path, 'the %s check\'s report' % check)
        self.run.note_check(check, result, path, historical=self.historical, stale=bool(stale))
        return result


def ended(result, stale, next_step):
    """A check's answer as it ends: whether it covered all it was asked to (data.complete: nothing skipped; a check
    that ran with skips is no whole pass), and, when what it read changed while it ran (`stale`: (code, why)), a
    conflict, never a pass, its findings kept as what they were."""
    result.data['complete'] = not result.count('skipped')
    if stale:
        code, why = stale
        result.status, result.next = CONFLICT, next_step
        result.data['code'] = code
        result.summary = 'No pass: %s. What the check found is kept as stale.%s' % (why, '\n' + result.summary if result.summary else '')
    return result


def keep_report(run, name, result, check):
    """The check's report kept in its run and noted on it."""
    path = run.keep_json(name, result.as_dict())
    result.keep(path, 'the %s check\'s report' % check)
    run.note_check(check, result, path)
    return path


def summary_line(counts, result):
    head = ', '.join('%s %s' % (v, k) for k, v in counts if v is not None)
    return '%s: %d error(s), %d warning(s), %d to judge, %d skipped.' % (
        head, result.count('error'), result.count('warning'), result.count('judge'), result.count('skipped'))


# ---- the command ----------------------------------------------------------------------------------------------------

def workspace_materials(ws, document):
    """The capture of the game materials `document` names, from the workspace's cache and install, as a Build takes it
    (material_source.capture: no index, nothing read and the words say what makes it)."""
    import made_materials
    import material_source
    import settings as editor_settings
    game, note = editor_settings.game_install(ws.settings())
    if game is None:
        return dict(indexed=False, entries={}, twins={}, notes=[dict(code='no-game', words='the game install: %s' % note)])
    return material_source.capture(ws.cache, game, made_materials.document_paths(document), ws.imported)


def run_check_project(args):
    ws = workspace.current(args)
    saved = SavedProject(ws, args.key)
    result = Result('check project', args.key)
    result.revision, result.run = saved.document.get('revision'), saved.run.name
    result.data['inspected'] = dict(run=saved.run.name, revision=saved.document.get('revision'), sha256=saved.sha256, current=True)
    generation = saved.folder.record().get('generated') or {}
    if generation.get('complete') is False and generation.get('sha256') == saved.sha256:
        result.error('generation-incomplete', 'Generation %s stopped before all prefab pastes finished. '
                     'Correct the paste and run mapmaker generate %s again before handoff.' %
                     (generation.get('run'), args.key))
    if saved.sources is None:
        result.skip('no-sources', 'the map has no sources.json (a fetched project): pieces are boxed by prepared maps\' '
                    'exports only')
    if saved.tags is None:
        result.note('no-tags', 'no tags.json beside a run: pieces are named by their actors alone')
    elif saved.tags_from != saved.run.name:
        result.note('tags-older', 'the pieces\' names come from run %s\'s tags (the generation this save stands on)' % saved.tags_from)
    progress('checking the project\'s document (revision %s)' % saved.document.get('revision'))
    parts = PARTS if not args.only else tuple(p for p in PARTS if p in args.only)
    import model_assets
    import asset_store
    import material_page
    check_document(result, saved.document, saved.scene, saved.sources, saved.tags, saved.boxes if saved.boxes else None,
                   donor_scenes(ws), parts=parts, key=args.key, pasted=saved.pasted, assets=model_assets.Assets.of(ws),
                   materials=lambda: workspace_materials(ws, saved.document),
                   custom=material_page.Live(asset_store.AssetStore(ws.settings()['assets'])))
    c = result.data['coverage']
    result.summary = summary_line([
        ('pieces', c['pieces']['added']), ('boxed', c['pieces']['boxed']),
        ('cover blocks', (c.get('blocks') or {}).get('blocks')), ('groups', (c.get('groups') or {}).get('groups')),
        ('made walls', (c.get('faces') or {}).get('walls')), ('doorways', (c.get('doors') or {}).get('doorways')),
        ('judged for the grid', (c.get('grid') or {}).get('judged'))], result)
    keep_report(saved.run, 'project-check-report.json', result, 'project')
    if result.count('error'):
        result.next = 'fix the generator (or the project) and generate again, then mapmaker check project %s' % args.key
    else:
        result.next = 'mapmaker build %s --quick, then mapmaker check cover %s and mapmaker check play %s' % ((args.key,) * 3)
    return result


def add_commands(commands):
    commands.group('check', 'Check a map: its saved project, or its build')
    p = commands.leaf('project', run_check_project, 'Check the saved project\'s document: overlaps, support, doors, grid, '
                      'cover blocks, groups, wall faces, leftovers', group='check', description=(
                          'Check the project as it is saved on the workspace\'s server, without a build. A failed generation on this save is an error. Parts:\n'
                          '  overlaps    two solid things in one place (copies, made walls, the base map\'s pieces left;\n'
                          '              a model by what it collides with, a tree by its trunk: what only its drawn\n'
                          '              parts reach into is to judge, overlap-drawn)\n'
                          '  support     a thing with nothing under, beside or over it (it floats; one a paste made\n'
                          '              stands as its prefab has it: to judge). What is under it holds it together:\n'
                          '              posts at its corners, a column under its middle, a wall along one side\n'
                          '              Original overlaps and support by a lower neighbour copied with the same\n'
                          '              offset from one measured map need visual review.\n'
                          '  doors       a solid thing in a made wall\'s doorway or the tile before it, either side\n'
                          '  grid        a piece that looks like cover off its tiles, turned or tipped (to judge: by its\n'
                          '              drawn box; mapmaker check cover on a build is the verdict)\n'
                          '  blocks      a cover block or Blocker off the tile lines\n'
                          '  breakables  a cover block over a breakable piece and not grouped to break with it\n'
                          '  groups      a group that is not one thing (a block with its piece, a pasted prefab, a post\n'
                          '              with its light, a ladder with what it climbs, a load on its pallet, a pod\n'
                          '              with its own site): to judge\n'
                          '  faces       a made wall face in another material than its room\'s or the outside\'s (to judge)\n'
                          '  leftovers   the base map\'s pieces left in the grid of a cleared project\n'
                          '  materials   a game material a made piece names on a zone that the Build leaves off (not\n'
                          '              offered on that kind of piece, not judged, or no map holds it): the zone keeps\n'
                          '              its look\'s own\n'
                          'Boxes come from maps/<key>/sources.json (measured), made pieces\' numbers and prepared maps\' '
                          'exports; pieces with none are counted as not checked. Errors fail the command; things to '
                          'judge and skipped parts are listed apart. The report is kept in the run '
                          '(project-check-report.json). Takes seconds on a large map.'))
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--only', nargs='+', choices=PARTS, metavar='<part>', help='only these parts (%s)' % ', '.join(PARTS))
