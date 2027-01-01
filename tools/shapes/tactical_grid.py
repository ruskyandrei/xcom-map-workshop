"""A read-only view of the published grid. BuildTiles owns the common standing and stop rules."""
import math

from build_tiles import BuildTiles
from play_checks import SOLDIER, LINK_NAMES, kind_of
import tile_links
import tile_rule
import tile_sight


def faces(word):
    diagonal = bool(word & tile_rule.DIAGONAL)
    return [dict(face=e['name'], direction=e['dd' if diagonal else 'd'],
                 height='low' if word & e['low'] else 'high',
                 left=bool(word & e['left']), right=bool(word & e['right']))
            for e in tile_rule.TABLE if word & e['cover']]


def link_rows(links, standing):
    for link in links:
        kind, to = kind_of(link), tuple(link['to'])
        if kind in SOLDIER and to in standing:
            cost = link.get('cost')
            if not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost < 0:
                raise ValueError('Invalid soldier link cost at %s.' % (to,))
            yield dict(to=to, action=LINK_NAMES[kind], cost=cost, via=link.get('pos', []))


def reachable(graph, starts):
    seen = set(starts)
    stack = list(seen)
    while stack:
        for t in graph.get(stack.pop(), ()):
            if t not in seen:
                seen.add(t)
                stack.append(t)
    return seen


class Grid(BuildTiles):
    def __init__(self, m):
        super().__init__(m.dims, m.corner, m.static, m.floor, None)
        if not self.standing or min(self.dims) <= 0 or math.prod(self.dims) > 8000000:
            raise ValueError('No usable floor grid in this package.')
        self.m, self.cover, self.locations = m, m.cover, m.coverloc
        self.world = None
        if (not all(math.isfinite(v) for v in self.corner)
                or any(not all(math.isfinite(v) for v in loc) for loc in self.locations.values())
                or any(type(f) is not int or not 0 <= f <= 0xffffffff for store in (self.flags, self.cover)
                       for f in store.values())):
            raise ValueError('Malformed grid, cover point or tile flags.')
        if any(not tile_sight.inside(self.dims, t) or
               not all(math.isfinite(v) for v in (*m.floor[t]['loc'], *m.floor[t]['normal'])) for t in self.standing):
            raise ValueError('Malformed floor record in the package.')
        # Edge chunks can carry floor flags in padding above the last level (Temple Ship).
        if any(f & tile_links.FLOOR and t not in self.standing and tile_sight.inside(self.dims, t)
               for t, f in self.flags.items()):
            raise ValueError('Missing floor record in the package.')
        self.links = {t: list(link_rows(self.floors[t]['links'], self.standing)) for t in self.standing}
        forward = {t: [l['to'] for l in row] for t, row in self.links.items()}
        back = {}
        for t, row in forward.items():
            for n in row:
                back.setdefault(n, []).append(t)
        self.through = reachable(forward, self.stops) & reachable(back, self.stops)

    @classmethod
    def read(cls, path):
        from package import Package
        return cls(tile_links.Map(Package(str(path))))

    def summary(self):
        levels = [0] * self.dims[2]
        for t in self.stops:
            levels[t[2]] += 1
        return dict(dims=self.dims, corner=self.corner, stops=len(self.stops), floors=len(self.standing),
                    levels=levels, floorLevels=sorted({t[2] for t in self.standing}),
                    links=sum(len(row['links']) for row in self.floors.values()),
                    rules=1, size=tile_links.TILE)

    def status(self, t):
        if not tile_sight.inside(self.dims, t):
            return 'outside-grid'
        if tile_links.full(self.flag(t)):
            return 'occupied'
        if t not in self.standing:
            return 'no-floor'
        if t in self.stops:
            return 'stop'
        return 'pass-through' if t in self.through else 'blocked'

    def row(self, t):
        f = self.floors.get(t) if t in self.standing else None
        word = self.cover.get(t, 0)
        return dict(tile=t, status=self.status(t), location=f['loc'] if f else None,
                    normal=f['normal'] if f else None, faces=faces(word), diagonal=bool(word & tile_rule.DIAGONAL))

    def level(self, n):
        if type(n) is not int or not 0 <= n < self.dims[2]:
            raise ValueError('Invalid grid level.')
        return [self.row(t) for t in sorted(self.standing) if t[2] == n]

    def tile(self, t, explain=False):
        row = self.row(t)
        actor = self.floors.get(t, {}).get('actor')
        row.update(flags=self.flag(t), cover=self.cover.get(t, 0), links=self.links.get(t, []),
                   floorActor=self.m.p.name(actor) if actor and self.m.p else None,
                   levels=[k for k in range(self.dims[2]) if (*t[:2], k) in self.standing])
        if explain and self.m.p and tile_sight.inside(self.dims, t):
            row.update(self.explain(t))
        return row

    def collision(self):
        if self.world is None:
            import tile_world
            self.world = tile_world.World(self.m.p)
        return self.world

    def predicted(self):
        if self.rebuilt is None:
            predictor = tile_links.Predictor(self.m, self.collision(), self.m.p)
            links = {t: predictor.tile(t) for t in sorted(self.standing)}
            # The ladder step replaces the first drop at the top of each ladder.
            predictor.ladders(links)
            self.rebuilt = {t: list(link_rows(row, self.standing)) for t, row in links.items()}
        return self.rebuilt

    def explain(self, t):
        world = self.collision()
        view = tile_rule.Tiles(self.corner, self.dims, self.flags, self.floors)
        blockers = sorted({pc.name for pc, _ in world.overlaps(view.position(t) + (0, 0, 28), (47, 47, 31), 'occupancy')})
        ways = []
        word = self.cover.get(t, 0)
        if t in self.standing:
            for i, e in enumerate(tile_rule.TABLE):
                why, sides = [], {}
                hit = tile_rule.direction(world, view, t, i, bool(word & tile_rule.DIAGONAL), why, sides)
                for notes in sides.values():
                    for probe in [*notes['lateral'], notes['forward'], notes['ground']]:
                        if probe:
                            probe['piece'] = probe['piece'].name
                stored = next((f['height'] for f in faces(word) if f['face'] == e['name']), None)
                rule = ('low' if hit['low'] else 'high') if hit else None
                ways.append(dict(face=e['name'], stored=stored, rule=rule, agrees=stored == rule,
                                 reason=why[0] if why else None, hit=hit, sides=sides))
        import native_copy
        names = {w['hit']['hit'] for w in ways if w['hit']} | set(blockers)
        actor = self.floors.get(t, {}).get('actor')
        poses = {}
        for pc in world.pieces:
            if pc.name not in names:
                continue
            if pc.name in poses:
                poses[pc.name] = None
                continue
            location, rotation = native_copy.placed_pose(self.m.p, pc.actor)
            poses[pc.name] = dict(location=location, rotation=rotation)
        # The floor store identifies an export by index. Its public name includes its outer,
        # whereas collision traces report a short name. Only the exact export owns the floor.
        if actor and actor > 0:
            location, rotation = native_copy.placed_pose(self.m.p, actor)
            poses[self.m.p.name(actor)] = dict(location=location, rotation=rotation)
        return dict(blockers=blockers if t not in self.stops else [], ways=ways, poses=poses,
                    predictedLinks=self.predicted().get(t, []))
