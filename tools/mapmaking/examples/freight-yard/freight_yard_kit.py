"""Helpers of the freight yard's generator (freight_yard.py), kept apart so the generator reads as a plan of the map.

- `lift`: a copy of one of a game map's pieces standing as its map has it, moved by whole tiles.
- `Plan`: the tile map of what is taken, and the spacing report the skill asks for before the first build.
- `workshop_prefab`: the yard's workshop, a prefab made by the generator from a game building (the Progress Pier's
  site office), its floor put on the prefab's own ground.
- `move_base`: one of the base map's own records (an alien pod, a Meld point) moved to a new place instead of deleted.
"""
TILE, LEVEL = 96, 64


def turn_of(o):
    """A placed object's turn (pitch, yaw, roll) in degrees."""
    return [v * 360.0 / 65536 for v in o['rotation']]


def lift(ctx, actor, di=0, dj=0, dz=0.0, scene=None, tag=None):
    """A copy of `actor` of a game map (the base map unless `scene` says another) standing as that map has it: its own
    place, turn and tilt, moved by whole tiles (di, dj) and `dz` up. Whole tiles keep a grid piece (a door, a ladder,
    a fracturing wall) on the grid, and keep pieces that stand together (a forklift and its pallets) together."""
    scene = scene or ctx.scene
    o = scene.by[actor]
    x, y, z = o['location']
    pitch, yaw, roll = turn_of(o)
    return ctx.doc.piece('%s:%s' % (scene.map, actor), x + di * TILE, y + dj * TILE, z + dz, deg=yaw,
                         pitch=pitch, roll=roll, tag=tag)


class Plan:
    """What stands on each tile while generating: the skill's "tile map of what is taken". `take` refuses a tile
    twice, so two things never land in one place; `keep_free` reserves tiles nothing may take (door and window
    approaches, the landing's soldiers, the alien spawn points)."""

    def __init__(self, width, height):
        self.width, self.height = width, height
        self.taken = {}         # (i, j) -> what
        self.cover = []         # (what, i, j, tall) for the spacing report

    def keep_free(self, tiles, why):
        for t in tiles:
            self.taken[tuple(t)] = 'kept free: ' + why

    def take(self, what, i0, j0, i1=None, j1=None, cover=None, indoors=False):
        """Tiles i0..i1 by j0..j1 (ends included) for `what`; `cover` 'low' or 'high' counts it for the report
        (`indoors`: furniture of a room, left out of the open-ground spacing lists)."""
        i1 = i0 if i1 is None else i1
        j1 = j0 if j1 is None else j1
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                if (i, j) in self.taken:
                    raise ValueError('%s: tile (%d, %d) is taken by %s' % (what, i, j, self.taken[(i, j)]))
                self.taken[(i, j)] = what
        if cover:
            self.cover.append((what, (i0 + i1) / 2, (j0 + j1) / 2, cover == 'high', indoors))

    def report(self):
        """The three lists the skill asks for before the first build: tall pieces within 4 tiles of another, cover on
        one row or column within six tiles (lined up; pieces a tile or less apart are one group), and cover in the
        grid's outer two tiles. Printed to the generator's log; nothing here stops the run."""
        tall = [c for c in self.cover if c[3]]
        lines = ['cover pieces: %d (%d high)' % (len(self.cover), len(tall))]
        outdoors = [c for c in self.cover if not c[4]]
        for k, a in enumerate([c for c in outdoors if c[3]]):
            for b in [c for c in outdoors if c[3]][k + 1:]:
                if max(abs(a[1] - b[1]), abs(a[2] - b[2])) < 4:
                    lines.append('  tall pieces within 4 tiles: %s and %s' % (a[0], b[0]))
        for k, a in enumerate(outdoors):
            for b in outdoors[k + 1:]:
                apart = max(abs(a[1] - b[1]), abs(a[2] - b[2]))
                if 1.5 < apart <= 6 and (a[1] == b[1] or a[2] == b[2]):
                    lines.append('  on one line within six tiles: %s and %s' % (a[0], b[0]))
        for c in self.cover:
            if c[1] < 2 or c[2] < 2 or c[1] > self.width - 3 or c[2] > self.height - 3:
                lines.append('  cover in the outer two tiles: %s' % c[0])
        print('\n'.join(lines))
        return lines


# The Progress Pier's site office (URB_PierA, building XComBuildingVolume_1): 8 by 9 tiles, a flat roof with a
# ladder, a door on each long side and an office room inside. A copy of every piece standing in its floor boxes (a
# little wider, to take its wall lamps, its roof ladder and the portable toilets beside it), as the pier has them.
PIER, OFFICE = 'URB_PierA', 'XComBuildingVolume_1'
LEFT_OUT = {'CivFlatA', 'CivFlatC', 'CountryRoadRubble_A'}       # bodies and rubble of the pier's own story
WARM = (255, 214, 170)


def workshop_prefab(ctx, name='Yard Workshop'):
    """The workshop as a prefab of the workspace: 10 by 11 tiles, the building one tile in from its corner.

    `mapmaker prefab from-building URB_PierA XComBuildingVolume_1 ...` saves the same pieces, but a prefab's height 0
    is its map's grid bottom, and the pier's grid starts a level under its deck: the office would stand 64 over any
    ground it is pasted on. Here every piece is copied about the office's own floor instead (`like`), whole tiles and
    whole levels from the pier, so its doors and walls stay on the grid and its floor is the prefab's ground."""
    pier = ctx.scene_of(PIER)
    building = next(b for b in pier.s['buildings'] if b['actor'] == OFFICE)
    boxes = [box for floor in building['floors'] for box in floor['boxes']]
    lo = [min(b['min'][k] for b in boxes) for k in range(3)]
    hi = [max(b['max'][k] for b in boxes) for k in range(3)]
    # the prefab's corner: one tile before the office's own corner (room for the ladder and the lamps), at the level
    # the office's floor stands on (the pier's deck, one level over its grid's bottom)
    corner_i = int((lo[0] - pier.origin[0]) // TILE) - 1
    corner_j = int((lo[1] - pier.origin[1]) // TILE) - 1
    level = int((lo[2] - pier.origin[2]) // LEVEL)
    anchor = pier.place(corner_i, corner_j, level)
    p = ctx.prefab(name, (10, 11))
    done = set()
    for o in pier.objs:
        x, y, z = o['location']
        inside = (lo[0] - 60 <= x <= hi[0] + 60 and lo[1] - 60 <= y <= hi[1] + 60 and lo[2] - 70 <= z <= hi[2] + 10)
        short = o['actor'].split('.')[-1]
        if not inside or short in done or pier.mesh(o) in LEFT_OUT or o['actorClass'] == 'KAsset':
            continue
        source = ctx.sources.get('%s:%s' % (PIER, short))
        done.update(part['actor'].split('.')[-1] for part in source['parts'])    # (a door's leaf comes with its frame)
        p.like(source, anchor, (0, 0, 0))
    # the building: the office's own floor boxes, moved as the pieces were; cursor=True gives it its own storeys
    p.building(name, [[[b['min'][0] - anchor[0], b['min'][1] - anchor[1], b['min'][2] - anchor[2],
                        b['max'][0] - anchor[0], b['max'][1] - anchor[1], b['max'][2] - anchor[2]] for b in floor['boxes']]
                      for floor in building['floors']], cursor=True)
    # lights a paste does not bring from a game map: one at each wall lamp (FloodLightA), 70 out from the wall, and
    # one under each ceiling fitting (CeilingLight)
    middle = [(lo[k] + hi[k]) / 2 - anchor[k] for k in range(2)]
    for o in pier.objs:
        mesh = pier.mesh(o)
        if mesh not in ('FloodLightA', 'CeilingLight') or o['actor'].split('.')[-1] not in done:
            continue
        x, y, z = (o['location'][k] - anchor[k] for k in range(3))
        if mesh == 'FloodLightA':
            # (out from the wall it hangs on: away from the office's middle, along the nearer axis)
            dx, dy = x - middle[0], y - middle[1]
            out = (70 if dx > 0 else -70, 0) if abs(dx) / (hi[0] - lo[0]) > abs(dy) / (hi[1] - lo[1]) else (0, 70 if dy > 0 else -70)
            p.point(x + out[0], y + out[1], z - 20, WARM, 1.6, 520)
        else:
            p.point(x, y, z - 40, (226, 236, 255), 1.0, 420)
    saved = p.save()
    for problem in saved['problems']:
        print('workshop prefab: %s' % problem)
    return saved


def move_base(d, actor, x, y, z):
    """One of the base map's records that the clear deleted (an alien pod, a Meld point) kept and moved to (x, y, z):
    its deletion in the project's overrides becomes a move."""
    overrides = d.d['overrides']
    found = [o for o in overrides if o['target']['actor'].endswith('.' + actor)]
    if len(found) != 1:
        raise ValueError('the base has no single override of %s' % actor)
    found[0].pop('deleted', None)
    found[0]['location'] = [x, y, z]
