"""The cover audit of a built map (a quick build is enough), and the cover plan and the reasons of one tile.

    mapmaker check cover <key>                      the three lists of the audit
    mapmaker cover map <key> [--level N ...]        each level's tiles as no cover, low or full cover
    mapmaker cover why <key> <i> <j> <level>        a tile's cover worked out, each way with what stopped it

The audit reads the built map, never the project's boxes: cover is what the game's rule finds between two tiles'
middles, against the pieces, cover blocks, flags and collision as the Build wrote them (tools/bake: tile_world's
traces, tile_build's passes, tile_rule's cover step). Its four lists:

1. the game's cover rule over the tiles beside every piece that looks like cover and every cover block (a piece's side
   tile is one its collision stands before: a doorway in a wall is none): each one with a side tile that reads none,
   and the step that stopped it (`no hit`: nothing the cover sweep meets stands
   between the tiles; `location outside the tile`: the face is too far and the hit lies in another tile; `facing`:
   the face is turned away), and each high block whose sides read low;
2. every cover block against the tile lines (project_checks.check_blocks);
3. every cover block against the breakable piece under it (project_checks.check_breakables);
4. corner leans (corner_leans.py): over every stored straight high-cover direction of the map, whatever gives it
   (copies, made walls, groups, the base map's pieces, a ship's hull), each side with no lean whose tile beside it is a
   floor and whose lane is open, the rule's reason for it, and a side held only by a corner catching the forward probe
   as an item to review, with what the lean would let the soldier see; its rows in data.leans.

With each audit the build's stored cover is kept beside its report (cover-words.json, a prefab test's
cover-words-<test>.json), and compared with the one kept for the build before it: what a fix gained and what it cost
elsewhere (data.coverChanges).

A piece is judged when it is a copy of the cover family's classes, 40 or more high by its collision in the build, not
a door or a window, not part of a pasted prefab, its cover not switched off (flags={'cover': False}: a piece meant to
give none), its collision not wholly past the grid (a fence or a post just past an edge marks the edge; the edge's
tiles are to have no cover from it). The parts of one copied assembly (a car, its doors and its glass) are judged as
one thing: their built collision together, labelled by the first part. A placed model is judged as one thing over its
built cuts' collision (its copy, or each <actor>_part<k>), its cover its asset's role with the placement's flags over it;
a side of that collision that ends 32 to 56 units into a tile is warned of (`cover-gap`, the compiler's rule for a sized
copy, F-318): the game fills that tile and the tile beyond is too far for cover.
Which built piece a record became is found by its place and turn in the build, and by its mesh where several built
pieces stand there (a game building's fractured walls and floors share one pivot); a copy that still can't be told
apart from another piece is listed once to judge, never audited as the pieces together. A copy that collides with
nothing the cover sweep meets is listed for a look (it gives no cover and stops nobody) unless a cover block stands over
it.
"""
import collections
import contextlib
import math
import sys
import traceback

import paths
paths.use('bake', 'upk', 'viewer', 'editor')

from command_results import UNAVAILABLE, USAGE, Result, Stop, progress
import corner_leans
import game_scene
import map_runs
import project_checks
from project_checks import COVER_FAMILY, DOOR_CLASSES, JUDGED_HEIGHT, overlap
from tile_rule import FLOOR
import workspace

TOWARD = {(-1, 0): 2, (1, 0): 3, (0, -1): 1, (0, 1): 0}     # the tile_rule.TABLE index of the way toward a neighbour
SAME = 0.6                  # a built piece within this of a record's place is that record's
SIDE_IN = 12.0              # a side tile counts where its middle lies this far inside the piece's side
APART = 'not told apart from another piece at its place, turn and mesh'
PASTED = 'pasted from a prefab (its own audit)'


class Built:
    """A built map as the checks read it: `ld` (diagonal_keep.Loaded: its tiles, floors and pieces), `p` its package
    (None for a map made up in a test), and each piece's place and turn (`poses`: {piece: (location, rotation)};
    read from the package when not given)."""

    def __init__(self, upk=None, loaded=None, poses=None, meshes=None, ws=None):
        if loaded is None:
            from package import Package
            import diagonal_keep
            import settings
            import tile_world
            # A checked package is copied to a private build folder. Its script defaults
            # must come from the game selected at workspace init, even on a portable install.
            scripts = None
            if ws is not None:
                game, why = settings.game_install(ws.settings())
                if game is None:
                    raise Stop(UNAVAILABLE, 'Cannot read the workspace game for this build. %s' % why)
                scripts = settings.game_cooked(game)
            package = Package(str(upk))
            loaded = diagonal_keep.Loaded(package, world=tile_world.World(package, scripts=scripts))
        self.ld = loaded
        self.p = getattr(loaded, 'p', None)
        self.world, self.corner, self.dims = loaded.world, tuple(loaded.corner), tuple(loaded.dims)
        self._poses = poses
        self._meshes = dict(meshes or {})      # {piece: the short names of the meshes it draws} (read from the package)
        self._index = None

    def poses(self):
        if self._poses is None:
            import native_copy
            self._poses = {}
            for pc in self.world.pieces:
                try:
                    self._poses[pc] = native_copy.placed_pose(self.p, pc.actor)
                except (ValueError, KeyError, IndexError):
                    continue
        return self._poses

    def index(self):
        if self._index is None:
            self._index = collections.defaultdict(list)
            for pc, (loc, rot) in self.poses().items():
                self._index[(int(math.floor(loc[0] / 32)), int(math.floor(loc[1] / 32)))].append(pc)
        return self._index

    def meshes_of(self, pc):
        """The short names of the meshes a built piece draws (each of its mesh components'); empty when unknown."""
        if pc not in self._meshes:
            self._meshes[pc] = mesh_names(self.p, pc.actor) if self.p is not None else frozenset()
        return self._meshes[pc]

    def pieces_of(self, record, mesh=None):
        """The built pieces a record became: those standing at its place (within SAME on each axis), those of its turn
        first, and of those the ones drawing `mesh` (when given and known): none when every piece there draws another
        mesh. `mesh` may be a function giving the mesh, asked only when a piece stands there."""
        found = self._at_place(record)
        if found and mesh is not None:
            name = mesh() if callable(mesh) else mesh
            if name:
                same = [pc for pc in found if name in self.meshes_of(pc)]
                if same:
                    return same
                if all(self.meshes_of(pc) for pc in found):
                    return []       # (each piece there draws another mesh: a door's frame is not its door)
        return found

    def _at_place(self, record):
        loc = record.get('location')
        if not loc:
            return []
        found = []
        cx, cy = int(math.floor(loc[0] / 32)), int(math.floor(loc[1] / 32))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for pc in self.index().get((cx + dx, cy + dy), ()):
                    at = self.poses()[pc][0]
                    if all(abs(at[k] - loc[k]) <= SAME for k in range(3)):
                        found.append(pc)
        turn = list(record.get('rotation') or [0, 0, 0]) + [0, 0, 0]

        def near(pc, axes):
            return all(abs(((self.poses()[pc][1][k] - turn[k]) + 32768) % 65536 - 32768) <= 2 for k in axes)
        # (its whole turn first: a piece and its copy flipped over share a place and a yaw)
        return [pc for pc in found if near(pc, (0, 1, 2))] or [pc for pc in found if near(pc, (1,))] or found

    def view(self):
        return self.ld.view()


def mesh_names(p, actor):
    """The short names of the static meshes an actor of package `p` draws: those of its mesh components."""
    out, stack = set(), list(p.children.get(actor, []))
    while stack:
        c = stack.pop()
        stack.extend(p.children.get(c, []))
        if 'MeshComponent' not in p.cls(c):
            continue
        mi = p.effective(c, 'StaticMesh', 0) or 0
        if mi:
            try:
                out.add(p.name(mi).split('.')[-1])
            except (KeyError, IndexError, ValueError):
                continue
    return frozenset(out)


def collision_box(pieces):
    """The box [x0, x1, y0, y1, z0, z1] of what the cover sweep meets of these built pieces, or None when nothing."""
    els = [el for pc in pieces for el in pc.box_solids]
    if not els:
        return None
    lo = [min(float(el.lo[k]) for el in els) for k in range(3)]
    hi = [max(float(el.hi[k]) for el in els) for k in range(3)]
    return [lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]]


def side_tiles(box, corner):
    """[(tile, the way from it toward the piece)] of the tiles against the four sides of a box: a tile whose middle
    lies SIDE_IN or more inside a side's reach along it, the first outside the box that way."""
    cx, cy, cz = corner
    level = int((box[4] + 24 - cz) // 64)
    i0, i1 = int((box[0] - cx) // 96), int((box[1] - cx) // 96)
    j0, j1 = int((box[2] - cy) // 96), int((box[3] - cy) // 96)
    mid = lambda k, c: c + 96 * k + 48      # noqa: E731
    out = []
    for j in range(j0, j1 + 1):
        if not box[2] + SIDE_IN <= mid(j, cy) <= box[3] - SIDE_IN:
            continue
        iw = max(i for i in range(i0 - 1, i1 + 2) if mid(i, cx) < box[0])
        ie = min(i for i in range(i0 - 1, i1 + 2) if mid(i, cx) > box[1])
        out += [((iw, j, level), (1, 0)), ((ie, j, level), (-1, 0))]
    for i in range(i0, i1 + 1):
        if not box[0] + SIDE_IN <= mid(i, cx) <= box[1] - SIDE_IN:
            continue
        js = max(j for j in range(j0 - 1, j1 + 2) if mid(j, cy) < box[2])
        jn = min(j for j in range(j0 - 1, j1 + 2) if mid(j, cy) > box[3])
        out += [((i, js, level), (0, 1)), ((i, jn, level), (0, -1))]
    return out


def stands_before(pieces, tile, way, corner):
    """Whether what the cover sweep meets of these built pieces stands before a side tile, the way toward them: an
    element of their collision across the middle of the tile's side (SIDE_IN in from each end), from the side's line to
    the next tile's far side, and up from the tile's floor into cover height. A doorway or a window in a wall has
    nothing there, and its tiles are no side tiles of the wall."""
    a = 0 if way[0] else 1
    b = 1 - a
    line = corner[a] + 96 * (tile[a] + (1 if way[a] > 0 else 0))
    lo_a, hi_a = (line - 16, line + 96) if way[a] > 0 else (line - 96, line + 16)
    mid = corner[b] + 96 * tile[b] + 48
    lo_b, hi_b = mid - (48 - SIDE_IN), mid + (48 - SIDE_IN)
    floor = corner[2] + 64 * tile[2]
    lo_z, hi_z = floor + 8, floor + JUDGED_HEIGHT
    for el in (el for pc in pieces for el in pc.box_solids):
        lo, hi = [float(v) for v in el.lo], [float(v) for v in el.hi]
        if lo[a] < hi_a and hi[a] > lo_a and lo[b] < hi_b and hi[b] > lo_b and lo[2] < hi_z and hi[2] > lo_z:
            return True
    return False


def judged(built, pieces, pasted=None):
    """The pieces the audit judges: [dict(item (project_checks' piece), built (its built pieces), box (their
    collision), block (a cover block's type or None))], with what was passed over: {why: [label]}. `pasted`: the
    pieces pastes made ({actor: prefab name}, project_checks.pasted_pieces), left to their prefab's own audit."""
    out, passed = [], collections.defaultdict(list)
    pasted = pasted or {}
    blocks = [p for p in pieces.items if p['kind'] == 'cover' and (p['record'].get('cover') or {}).get('type') in ('high', 'low')]
    block_boxes = [b['box'] for b in blocks]
    for p in blocks:
        mine = built.pieces_of(p['record'])
        out.append(dict(item=p, built=mine, box=collision_box(mine) or p['box'], block=p['record']['cover']['type']))
    # (the parts of one copied assembly, a car and its doors and glass, are judged as one thing: their collision
    # together; `link` is the assembly's key, which every part's record carries)
    assemblies = collections.OrderedDict()
    for p in pieces.items:
        if p['kind'] == 'copy' and p.get('link'):
            assemblies.setdefault(p['link'], []).append(p)
    for p in pieces.items:
        if p['kind'] != 'copy':
            continue
        if p.get('link'):
            if assemblies.get(p['link']) and assemblies[p['link']][0] is p:
                judge_assembly(built, pieces, assemblies[p['link']], pasted, block_boxes, out, passed)
            continue
        if p['actor'] in pasted or any(g.get('prefab') for g in p['groups']):
            passed[PASTED].append(p['label'])
            continue
        if (p['record'].get('flags') or {}).get('cover') is False:
            passed['its cover switched off'].append(p['label'])
            continue
        mine = built_of(built, pieces, p)
        if mine is None:
            passed[APART].append(p['label'])
            continue
        if not mine:
            passed['not found in the build'].append(p['label'])
            continue
        cls = mine[0].cls
        if cls not in COVER_FAMILY or cls in DOOR_CLASSES:
            passed['not of the cover family (%s)' % cls].append(p['label'])
            continue
        judge_box(built, p, mine, p['box'], block_boxes, out, passed)
    for p in pieces.items:
        if p['kind'] == 'model':
            judge_model(built, p, pasted, block_boxes, out, passed)
    return out, passed


def model_cuts(built, p):
    """The built pieces a placed model became: its copy, or each of its cuts (<actor>_part<k>: one mesh holds at most
    so many vertices, model_edits), by their names; by its place and turn where the names are not read."""
    name = game_scene.short(p['actor'])
    named = [pc for pc in built.poses() if pc.name == name or (pc.name.startswith(name + '_part') and pc.name[len(name) + 5:].isdigit())]
    return named or built.pieces_of(p['record'])


def judge_model(built, p, pasted, block_boxes, out, passed):
    """A placed model judged as one thing over its built cuts' collision (the asset library plan, 22.5), with the
    faces of that collision that end in a tile's cover gap (the compiler's cover_gaps, F-318): such a side fills its tile,
    and the tile beyond it is too far for cover."""
    if p['actor'] in pasted or any(g.get('prefab') for g in p['groups']):
        passed[PASTED].append(p['label'])
        return
    if p.get('roles') is None:
        passed['its asset is not in the workspace'].append(p['label'])
        return
    if not p['roles'].get('cover'):
        passed['its cover switched off'].append(p['label'])
        return
    mine = model_cuts(built, p)
    if not mine:
        passed['not found in the build'].append(p['label'])
        return
    before = len(out)
    judge_box(built, p, mine, p['box'], block_boxes, out, passed)
    if len(out) > before:
        import compiler
        out[-1]['gaps'] = compiler.cover_gaps(out[-1]['box'], built.corner[:2], built.corner[2])


def built_of(built, pieces, p):
    """The built pieces a copy became ([] when none), or None when several there can't be told apart."""
    mine = built.pieces_of(p['record'], lambda p=p: pieces.mesh_of(p))
    if len(mine) > 1:
        boxes = [collision_box([pc]) for pc in mine]
        if all(b is not None and boxes[0] is not None and max(abs(b[k] - boxes[0][k]) for k in range(6)) <= 1 for b in boxes):
            return mine[:1]         # (the same piece twice: either is this record's, and both give the same cover)
        # (a copy becomes one built piece: several at its place, turn and mesh are another piece's too)
        return None
    return mine


def judge_assembly(built, pieces, parts, pasted, block_boxes, out, passed):
    """One copied assembly (a car and its parts) judged as one thing: the union of its parts' built collision, those
    whose cover is not switched off, labelled by its first part."""
    first = parts[0]
    label = first['label'] + (' with its %d other part(s)' % (len(parts) - 1) if len(parts) > 1 else '')
    if any(p['actor'] in pasted or any(g.get('prefab') for g in p['groups']) for p in parts):
        passed[PASTED] += [p['label'] for p in parts]
        return
    giving = [p for p in parts if (p['record'].get('flags') or {}).get('cover') is not False]
    if not giving:
        passed['its cover switched off'].append(label)
        return
    mine = []
    for p in giving:
        found = built_of(built, pieces, p)
        if found is None:
            passed[APART].append(label)
            return
        mine += [pc for pc in found if pc not in mine]
    if not mine:
        passed['not found in the build'].append(label)
        return
    classes = sorted({pc.cls for pc in mine})
    if any(c in DOOR_CLASSES for c in classes):
        passed['a door\'s assembly'].append(label)
        return
    if not any(c in COVER_FAMILY for c in classes):
        passed['not of the cover family (%s)' % ', '.join(classes)].append(label)
        return
    drawn = [p['box'] for p in giving if p['box'] is not None]
    drawn = [min(b[0] for b in drawn), max(b[1] for b in drawn), min(b[2] for b in drawn), max(b[3] for b in drawn),
             min(b[4] for b in drawn), max(b[5] for b in drawn)] if drawn else None
    judge_box(built, dict(first, label=label), mine, drawn, block_boxes, out, passed)


def judge_box(built, p, mine, drawn, block_boxes, out, passed):
    """A copy (or an assembly as one) of the cover family judged by its built collision `mine`, or passed over: it
    collides with nothing, stands under JUDGED_HEIGHT or lies past the grid."""
    box = collision_box(mine)
    if box is None:
        if drawn is not None and past_the_grid(drawn, built):
            passed['past the grid'].append(p['label'])
        elif drawn is not None and drawn[5] - drawn[4] >= JUDGED_HEIGHT and not any(
                min(overlap(drawn, b)[:2]) > 8 for b in block_boxes):
            passed['collides with nothing'].append(p['label'])
        else:
            passed['collides with nothing, low or under a block'].append(p['label'])
    elif box[5] - box[4] < JUDGED_HEIGHT:
        passed['under %d high' % JUDGED_HEIGHT].append(p['label'])
    elif past_the_grid(box, built):
        passed['past the grid'].append(p['label'])
    else:
        out.append(dict(item=p, built=mine, box=box, block=None))


def past_the_grid(box, built):
    """Whether a box [x0, x1, y0, y1, z0, z1] lies wholly outside the built grid's tiles across or deep."""
    x0, y0 = built.corner[0], built.corner[1]
    x1, y1 = x0 + 96 * built.dims[0], y0 + 96 * built.dims[1]
    return box[1] <= x0 or box[0] >= x1 or box[3] <= y0 or box[2] >= y1


def prepare_tiles(built, tiles):
    """The tiles round `tiles` worked out as the battle's rebuild will (the tile build's first pass and its standing
    room, in its order) against the built pieces: a fresh view. The stored tiles of a build are not the game's last
    word."""
    import diagonal_keep
    import start_tiles
    import tile_build
    view = built.view()
    order = sorted(start_tiles.around(set(tiles), built.dims), key=diagonal_keep._order)
    for t in order:
        tile_build.first_pass(built.world, view, t)
    for t in order:
        tile_build.standing_room(view, t)
    return view


def audit(built, pieces, pasted=None):
    """The game's cover rule over the side tiles of every judged piece and cover block: [dict(label, actor, block,
    sides (counted side tiles), lacking [(tile, why)], low, high, size, at, box)], and what was passed over."""
    import tile_rule
    rows, passed = judged(built, pieces, pasted)
    for r in rows:
        r['sides_of'] = [(t, d) for t, d in side_tiles(r['box'], built.corner)
                         if r['block'] or not r['built'] or stands_before(r['built'], t, d, built.corner)]
    view = prepare_tiles(built, {t for r in rows for t, _ in r['sides_of']})
    out = []
    for r in rows:
        got, lacking, kinds = 0, [], []
        for t, d in r['sides_of']:
            if not view.inside(t) or not view.flag(t) & FLOOR or not tile_rule.candidate(view, t):
                continue
            why = []
            res = tile_rule.direction(built.world, view, t, TOWARD[d], False, why)
            if res:
                got += 1
                kinds.append('low' if res['low'] else 'high')
                if r['block'] == 'high' and res['low']:
                    lacking.append((list(t), 'low cover beside a high block (%s)' % res['hit']))
            else:
                lacking.append((list(t), why[0] if why else '?'))
        p, b = r['item'], r['box']
        out.append(dict(label=p['label'], actor=p['actor'], block=r['block'], model=p.get('kind') == 'model',
                        gaps=r.get('gaps') or [], sides=got + sum(1 for _, w in lacking if not w.startswith('low cover')),
                        lacking=lacking, low=kinds.count('low'), high=kinds.count('high'),
                        size=[round(b[1] - b[0]), round(b[3] - b[2]), round(b[5] - b[4])],
                        at=[round((b[0] + b[1]) / 2 - built.corner[0], 1), round((b[2] + b[3]) / 2 - built.corner[1], 1)],
                        tile=[int(((b[0] + b[1]) / 2 - built.corner[0]) // 96), int(((b[2] + b[3]) / 2 - built.corner[1]) // 96),
                              int((b[4] + 24 - built.corner[2]) // 64)]))
    return out, passed


def no_cover_call(model):
    """The call that places a piece with its cover off, in the words of the one that made it (F-982): a model's
    d.model or p.model, a copy's d.piece, d.like or d.at_tile, or p.copy, each with flags={'cover': False}."""
    if model:
        return "d.model(..., flags={'cover': False}) (p.model(..., flags={'cover': False}) in a prefab)"
    return ("d.piece(..., flags={'cover': False}), or the same flags on d.like or d.at_tile "
            "(p.copy(..., flags={'cover': False}) in a prefab)")


def report_audit(result, rows, passed):
    """The audit's rows as findings: a side tile that reads no cover (or low beside a high block) is an error; a copy
    that collides with nothing is to judge; what was passed over is counted."""
    for r in rows:
        if r.get('gaps'):
            # (the compiler's rule for a sized copy, cover_gaps, on a model's built collision: F-318)
            result.warn('cover-gap', '%s ends %s: the game fills that tile, so no one stands there, and the tile beyond is too '
                        'far from it for cover (a tile finds cover within 88 units of its middle). A face within 32 units of '
                        'a tile line, or 56 or more into the tile, keeps cover on that side: move or scale the model' % (
                            r['label'], ' and '.join('%d units into the tile past its %s side' % (d, side) for side, d in r['gaps'])),
                        r['tile'], actor=r['actor'], sides=[side for side, _ in r['gaps']])
        if not r['lacking']:
            continue
        what = 'the %s cover block %s' % (r['block'], r['label']) if r['block'] else r['label']
        result.error('side-no-cover', '%s: %d of %d side tile(s) read %s: %s%s' % (
            what, len(r['lacking']), r['sides'], 'no cover' if not r['block'] else 'no cover or low cover',
            '; '.join('%s %s' % (t, w) for t, w in r['lacking'][:6]),
            '' if r['block'] else '. A piece meant to give no cover (a thin lamp post, a sign) is placed with its cover '
            'off, %s: the Build then writes it to give none, and the audit passes it over' % no_cover_call(r.get('model'))),
            r['tile'], actor=r['actor'], lacking=r['lacking'])
    apart = passed.get(APART) or []
    if apart:
        result.judge('not-told-apart', '%d piece(s) stand where another built piece of their turn and mesh stands, so the '
                     'audit can\'t tell which is theirs and leaves them out: look at their cover in the pictures, or a tile '
                     'beside them with mapmaker cover why (%s%s)' % (len(apart), ', '.join(apart[:12]),
                                                                     ', ...' if len(apart) > 12 else ''))
    for label in passed.get('collides with nothing', []):
        result.judge('no-collision', '%s stands 40 or more high and collides with nothing the cover sweep meets: it gives no '
                     'cover and stops nobody; give it a cover block (grouped with it, breaking together, where it can break) '
                     'if it should' % label, label.split(' ')[0])
    return dict(judged=sum(1 for r in rows if not r['block']), blocks=sum(1 for r in rows if r['block']),
                sideTiles=sum(r['sides'] for r in rows), lacking=sum(1 for r in rows if r['lacking']),
                passedOver={why: len(v) for why, v in sorted(passed.items())})


def report_scale_losses(result, pieces, manifest):
    """Pass on the writer's scale warnings (F-319) for this map or prefab. Stored shields can survive
    the build even when the engine drops the collision in battle. A convex part can still work."""
    copies = {game_scene.short(p['actor']): p for p in pieces.items
              if p['kind'] == 'copy' and (p['record'].get('flags') or {}).get('cover') is not False}
    for stage in (manifest or {}).get('stages') or []:
        for loss in (stage.get('sizes') or {}).get('collisionLost') or []:
            p = copies.get(game_scene.short(loss['copy']))
            if p:
                result.warn('cover-scale', '%s is scaled unevenly. In battle the game can drop collision on %s '
                            'even where the built tiles show cover. Restore the original size or scale all axes '
                            'equally, then check the tile and its neighbours again.' % (
                                p['label'], ', '.join(loss['meshes'])), p['record'].get('location'),
                            actor=p['actor'], sizeBy=loss['sizeBy'], meshes=loss['meshes'])


def check_cover(result, built, document, scene, sources=None, tags=None, donor=None, pasted=None, identity=None, key=None,
                assets=None, manifest=None):
    """The four lists on a built map and the document it was built from; counts in result.data['coverage'], the corner
    leans' rows in result.data['leans'], each with the build's `identity` (its project, revision, package hash, run).
    `pasted`: the pieces pastes made ({actor: prefab name}), left out and named with the command that audits them.
    `key`: the map's, for the commands the answer names."""
    pieces = project_checks.Pieces(document, scene, sources, tags, None, donor, assets)
    report_scale_losses(result, pieces, manifest)
    labels = {p['actor']: p['label'] for p in pieces.items}
    coverage = result.data.setdefault('coverage', {})
    origin = list(scene.origin)

    def leans():
        rows, found = corner_leans.scan(built, built_names(built, pieces))
        return corner_leans.report(result, rows, found, identity, key)
    for part, run in (('rule', lambda: report_audit(result, *audit(built, pieces, pasted))),
                      ('blocks', lambda: project_checks.check_blocks(result, document, origin, labels)),
                      ('breakables', lambda: project_checks.check_breakables(result, pieces, origin)),
                      ('leans', leans)):
        try:
            coverage[part] = run()
        except Exception as error:      # noqa: BLE001 (a part that could not run fails the audit, said)
            traceback.print_exc(file=sys.stderr)
            coverage[part] = None
            result.error('part-failed', 'the %s part of the cover audit could not run (%s: %s): nothing it checks is known'
                         % (part, type(error).__name__, error))
    if pieces.unknown:
        result.skip('no-box', '%d copied piece(s) have no measured box: the block-over-piece list could not weigh them (%s)'
                    % (sum(pieces.unknown.values()), ', '.join('%s: %d' % kv for kv in sorted(pieces.unknown.items()))))
    prefabs = collections.Counter((pasted or {}).values())
    if prefabs:
        result.note('pasted-left-out', '%d piece(s) pasted from %s are left out of this audit: each prefab\'s own test build '
                    'audits them, %s' % (sum(prefabs.values()), ', '.join('%s (%d)' % kv for kv in sorted(prefabs.items())),
                                         '; '.join('mapmaker check cover --prefab %s' % quoted(name) for name in sorted(prefabs))))
    result.skip('not-audited', 'what the first list leaves out, checked elsewhere: a pasted prefab\'s members (its own test), '
                'doors and windows, made walls and shapes (the compile\'s notes, the shape checks), diagonal cover, pieces '
                'under %d high and pieces past the grid (the corner leans read every stored high cover, whatever gives it)'
                % JUDGED_HEIGHT)
    return pieces


def keep_words(result, built, path, earlier, since):
    """The build's stored cover kept at `path` (corner_leans.words_of), and what changed since the build whose words
    are at `earlier` (`since`: its run or test, as the answer names it), when one is kept."""
    words = corner_leans.words_of(built)
    map_runs.write_json(path, words)
    result.keep(path, 'the build\'s stored cover, for comparing a later build with it')
    if earlier is None:
        result.note('cover-changes', 'no earlier build keeps its stored cover, so nothing is compared')
        return
    try:
        before = map_runs.read_json(earlier)
    except (OSError, ValueError) as error:
        result.skip('cover-changes', 'the stored cover kept for %s could not be read (%s), so nothing is compared' % (since, error))
        return
    corner_leans.report_changes(result, corner_leans.changes(before, words), since)


def earlier_words(run):
    """The stored cover kept for the newest build attempt of the map before `run`'s (project_checks.BuiltRun): (its
    path, its run's name), or (None, None)."""
    order = map_runs.run_order(run.run.name)
    for other in run.folder.attempts():
        path = other.path(WORDS)
        if map_runs.run_order(other.name) < order and path.is_file():
            return path, other.name
    return None, None


def map_identity(run):
    """What a map's corner-lean rows say they were read from (project_checks.BuiltRun)."""
    build = run.build
    return dict(project=run.project_id, revision=run.document.get('revision'), projectSha256=run.sha256,
                packageSha256=(build.get('files') or {}).get(run.upk.name), buildRun=run.run.name,
                attempt=build.get('attempt'), mode=build.get('mode'), current=not run.historical)


WORDS = 'cover-words.json'


def quoted(name):
    return '"%s"' % name if ' ' in name else name


# ---- the cover plan ---------------------------------------------------------------------------------------------------

def tile_cover(built, view, tile):
    """A floor tile by the game's cover rule as the build stores it: 'H' (full cover on a side), 'l' (low on a side)
    or '.' (none)."""
    import tile_rule
    best = '.'
    for d in range(len(tile_rule.TABLE)):
        r = tile_rule.direction(built.world, view, tile, d, False, [])
        if r:
            best = 'H' if not r['low'] else ('l' if best == '.' else best)
        if best == 'H':
            break
    return best


def cover_plan(built, levels=None, box=None):
    """Each level's floor tiles by the game's cover rule as the build stores them: {level: {(i, j): '.' (no cover),
    'l' (low on a side), 'H' (full on a side), '#' (no floor)}}, over the grid or `box` (i0, j0, i1, j1)."""
    view = built.view()
    i0, j0, i1, j1 = box or (0, 0, built.dims[0] - 1, built.dims[1] - 1)
    floors = {t for t in view.floor if view.flag(t) & FLOOR}
    if levels is None:
        levels = sorted({t[2] for t in floors})
    out = {}
    for level in levels:
        plan = {}
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                t = (i, j, level)
                if t not in floors:
                    plan[(i, j)] = '#'
                    continue
                plan[(i, j)] = tile_cover(built, view, t)
        out[level] = plan
    return out


def far_from_cover(plan):
    """How far (in steps between floor tiles side by side or corner to corner) each open tile of a level's plan is from
    a tile with cover: {(i, j): steps}; a tile no covered one reaches is left out."""
    from collections import deque
    dist = {t: 0 for t, c in plan.items() if c in 'lH'}
    queue = deque(dist)
    while queue:
        i, j = queue.popleft()
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                n = (i + di, j + dj)
                if n in dist or plan.get(n) not in ('.',):
                    continue
                dist[n] = dist[(i, j)] + 1
                queue.append(n)
    return {t: d for t, d in dist.items() if plan[t] == '.'}


def plan_lines(plan, box):
    """A level's plan as lines of text: its i along the top, rows from j0 down the page (game_scene.PLAN_WAY)."""
    i0, j0, i1, j1 = box
    lines = ['      ' + ''.join(str(i % 10) for i in range(i0, i1 + 1))]
    for j in range(j0, j1 + 1):
        lines.append('%5d ' % j + ''.join(plan.get((i, j), ' ') for i in range(i0, i1 + 1)))
    return lines


# ---- one tile's reasons ---------------------------------------------------------------------------------------------

def why_tile(built, tile, hits=False, diagonal=False, names=None, data=None):
    """A tile's cover worked out against the built map: its stored flags and floor, each way's result or the step that
    stopped it, and for each straight way with cover both its sides (corner_leans.Leans.side: the lean, or what holds
    it, against the stored bits, with the lane it would open), what stands in it; with `hits`, every piece the main
    sweep of each way meets; with `diagonal`, the four diagonals. Lines of text; `data` (a list) gets the tile's
    machine-readable part."""
    import numpy as np
    import tile_rule
    names = names or {}
    name = lambda pc: '%s%s' % (pc.name, ' = %s' % names[pc] if pc in names else '')      # noqa: E731
    ld = built.ld
    view = built.view()
    t = tuple(tile)
    lines = []
    floor = view.floor.get(t)
    word = (getattr(ld, 'cover', {}) or {}).get(t, 0)
    lines.append('tile %s: flags %07x, cover %07x, floor %s' % (
        t, view.flag(t), word,
        'none' if not floor else 'at %.1f on %s' % (floor['loc'][2], name(floor['actor']) if hasattr(floor.get('actor'), 'name') else floor.get('actor'))))
    record = dict(tile=list(t), flags='0x%07x' % view.flag(t), cover='0x%07x' % word, floor=floor['loc'][2] if floor else None, ways=[])
    # The game's cover point can lie uphill of the floor sample, even off a small invisible floor.
    # Keep the stored coordinates distinct from the per-direction sweep and the pawn's final pose.
    point = getattr(ld, 'location', {}).get(t)
    record['floorPoint'] = list(floor['loc']) if floor else None
    record['coverPoint'] = list(point) if point is not None and word & 0xf else None
    if record['coverPoint'] and floor:
        lines.append('  stored floor point (%.2f, %.2f, %.2f), cover point (%.2f, %.2f, %.2f)' %
                     (*floor['loc'], *point))
    if data is not None:
        data.append(record)
    if not view.inside(t):
        return lines + ['  outside the grid (%d by %d by %d tiles)' % built.dims]
    if t not in view.floor or not view.flag(t) & FLOOR:
        inside = sorted({name(pc) for pc, _ in built.world.overlaps(view.position(t) + (0, 0, 28.0), (48.0, 48.0, 32.0), 'occupancy')})
        return lines + ['  no floor%s: no cover is worked out on it' % (' (filled by %s)' % ', '.join(inside) if inside else '')]
    leans = corner_leans.Leans(built, names)
    for diag in ((False, True) if diagonal else (False,)):
        for i, e in enumerate(tile_rule.TABLE):
            if diag:
                why = []
                r = tile_rule.direction(built.world, view, t, i, diag, why)
            else:
                r, step, _ = leans.rule(t, i)
                why = [step] if step else []
            way = '%s%s toward %s' % ('diagonal ' if diag else '', e['name'], tuple(e['dd'] if diag else e['d']))
            if r:
                hit = next((pc for pc in built.world.pieces if pc.name == r['hit']), None)
                lines.append('  %s: %s cover from %s (face at %s, facing %.2f)' % (
                    way, 'low' if r['low'] else 'full', name(hit) if hit else r['hit'], [round(v, 1) for v in r['wall']], r['facing']))
            else:
                lines.append('  %s: none (%s)' % (way, why[0] if why else '?'))
            if not diag:
                stored = corner_leans.stored_side(word, i)
                rule = None if r is None else ('low' if r['low'] else 'high')
                part = dict(face=e['name'], toward=list(e['d']), rule=rule, why=why[0] if why else None, stored=stored['cover'],
                            piece=r['hit'] if r else None, sides=[])
                record['ways'].append(part)
                if stored['cover'] != rule:
                    lines.append('    stored: %s cover this way, where the rule gives %s: the stored tiles differ' % (
                        {'high': 'full', 'low': 'low', None: 'no'}[stored['cover']], {'high': 'full', 'low': 'low', None: 'none'}[rule]))
                for side, _, _ in (tile_rule.SIDES if r else ()):
                    row = leans.side(t, i, side, word)
                    part['sides'].append(row)
                    lines.append('    %s, stepping %s to %s: %s; stored: %s' % (
                        side, corner_leans.way_words(row['sideToward']), tuple(row['leanTile']), corner_leans.side_words(row),
                        'lean' if row['stored']['lean'] else 'no lean'))
            if hits and not diag:
                start = np.array([view.position(t)[0], view.position(t)[1], floor['loc'][2] + tile_rule.UP])
                end = start + np.array(e['d'] + (0,), float) * tile_rule.LENGTH
                for kind in ('cover', 'pathing', 'engine'):
                    met = built.world.trace_all(start, end, tile_rule.EXTENT, kind)
                    lines.append('    the %s sweep meets %s' % (kind, ', '.join('%s at %.0f' % (name(h['piece']), float(h['time']) * tile_rule.LENGTH)
                                                                             for h in met[:5]) or 'nothing'))
    inside = [pc for pc, _ in built.world.overlaps(view.position(t) + (0, 0, 28.0), (48.0, 48.0, 32.0), 'occupancy')]
    lines.append('  in the tile: %s' % (', '.join(sorted({name(pc) for pc in inside})) or 'nothing that fills tiles'))
    return lines


def built_names(built, pieces):
    """{built piece: the project's label of the record it became}."""
    out = {}
    for p in pieces.items:
        for pc in built.pieces_of(p['record'], lambda p=p: pieces.mesh_of(p)):
            out[pc] = p['label']
    return out


# ---- the commands ---------------------------------------------------------------------------------------------------

@contextlib.contextmanager
def open_build(args):
    """(the workspace, the build the command reads (project_checks.BuiltRun, its package copied for the command), the
    built map read from that copy)."""
    ws = workspace.current(args)
    with project_checks.BuiltRun(ws, args.key, getattr(args, 'build_run', None)) as run:
        progress('reading the build of run %s (%s)' % (run.run.name, run.upk.name))
        yield ws, run, Built(run.upk, ws=ws)


def check_prefab_cover(ws, prefab):
    """The audit on a prefab's newest ready test build: the same four lists, the pieces under the prefab's own names
    and the tiles the test stage's; its stored cover compared with the newest earlier test's that keeps one."""
    import build_checks
    import prefab_commands
    build = build_checks.PrefabBuild(ws, prefab)
    if build.scene is None:
        raise Stop(UNAVAILABLE, 'the map the prefab\'s test stands on (%s) is not prepared in this workspace, so the '
                   'audit has no tile grid to count from' % ((build.document.get('source') or {}).get('map') or 'its stage'),
                   next='mapmaker prepare <that map>, then check again')
    progress('reading the test build %s of %s (%s)' % (build.test, build.name, build.upk.name))
    result = Result('check cover', build.name)
    build.label(result)
    # the prefab's own pieces, each labelled with its name in the prefab (the stage's own, its sky, are not audited);
    # they are copies of other maps' pieces: those maps' exports, where prepared, give their meshes
    document, tags = prefab_document(build)
    prefab_record = build.record.get('prefab') or {}
    identity = dict(project=prefab_record.get('id'), prefab=build.name, revision=prefab_record.get('revision'),
                    packageSha256=(build.record.get('files') or {}).get(build.upk.name), buildRun=build.test,
                    mode='quick' if build.record.get('quick') else 'full', translation=build.shift, stageTile=build.tile)
    built = Built(build.upk, ws=ws)
    import model_assets
    check_cover(result, built, document, build.scene, tags=tags, donor=project_checks.donor_scenes(ws), identity=identity,
                assets=model_assets.Assets.of(ws), manifest=build.manifest)
    result.data.update(translation=build.shift, tile=build.tile)
    result.note('stage', build.stage_words())
    earlier = next(((build.folder / ('cover-words-%s.json' % r['test']), r['test'])
                    for r in prefab_commands.test_records(ws, prefab_record.get('id'))
                    if r.get('test') and r['test'] != build.test and (r.get('at') or '') <= (build.record.get('at') or '')
                    and (build.folder / ('cover-words-%s.json' % r['test'])).is_file()), (None, None))
    build.folder.mkdir(parents=True, exist_ok=True)
    keep_words(result, built, build.folder / ('cover-words-%s.json' % build.test), *earlier)
    cover_summary(result)
    result.next = ('fix the prefab, then mapmaker prefab test %s --quick and check again' % quoted(prefab)
                   if result.count('error') else leans_next('--prefab %s' % quoted(prefab), result))
    build.finish(result)
    build.folder.mkdir(parents=True, exist_ok=True)
    result.keep(map_runs.write_json(build.folder / ('cover-check-%s.json' % build.test), result.as_dict()), 'the cover check\'s report')
    return result


def cover_summary(result):
    c = result.data['coverage']
    rule, blocks, breaks, leans = c.get('rule') or {}, c.get('blocks') or {}, c.get('breakables') or {}, c.get('leans') or {}
    result.summary = project_checks.summary_line([
        ('pieces judged', rule.get('judged')), ('cover blocks', rule.get('blocks')), ('side tiles read', rule.get('sideTiles')),
        ('with a side reading none', rule.get('lacking')), ('blocks off the lines', blocks.get('offLines')),
        ('blocks not grouped with their piece', breaks.get('fault')),
        ('high-cover directions read for leans', leans.get('highDirections')),
        ('corner leans to review', leans.get('candidates'))], result)


def leans_next(target, result, then=None):
    """The next step of an audit with no fault: each corner lean read with cover why, when it found any."""
    leans = sum(1 for f in result.findings if f['code'] in ('corner-lean', 'lean-stored-differs', 'cover-lost'))
    words = ('mapmaker cover why %s <i> <j> <level> explains both sides of each tile it lists (a corner meant to stay '
             'is said so in the report, never moved without the user\'s word)' % target) if leans else None
    return '; '.join(w for w in (words, then) if w) or None


def run_check_cover(args):
    if bool(args.key) == bool(args.prefab):
        raise Stop(USAGE, 'check cover takes a map\'s key, or --prefab with a prefab\'s name, not both')
    if args.prefab:
        return check_prefab_cover(workspace.current(args), args.prefab)
    with open_build(args) as (ws, run, built):
        result = Result('check cover', args.key)
        run.label(result)
        import model_assets
        check_cover(result, built, run.document, run.scene, run.sources, run.tags, project_checks.donor_scenes(ws), run.pasted,
                    identity=map_identity(run), key=args.key, assets=model_assets.Assets.of(ws), manifest=run.manifest)
        keep_words(result, built, run.run.path(WORDS), *earlier_words(run))
        cover_summary(result)
        result.next = ('read each fault\'s step: mapmaker cover why %s <i> <j> <level> --hits; fix, build again and check again'
                       % args.key if result.count('error') else leans_next(args.key, result, 'mapmaker check play %s' % args.key))
        return run.finish(result, 'cover', 'cover-check-report.json')


def run_cover_map(args):
    with open_build(args) as (ws, run, built):
        result = Result('cover map', args.key)
        run.label(result)
        box = tuple(args.tiles) if args.tiles else (0, 0, built.dims[0] - 1, built.dims[1] - 1)
        if args.tiles and not (0 <= box[0] <= box[2] < built.dims[0] and 0 <= box[1] <= box[3] < built.dims[1]):
            raise Stop(USAGE, 'the tiles %s are not a box of the grid (%d by %d tiles)' % (list(box), built.dims[0], built.dims[1]))
        plans = cover_plan(built, args.level, box)
        lines, levels = [], {}
        for level, plan in sorted(plans.items()):
            counts = collections.Counter(plan.values())
            far = far_from_cover(plan)
            worst = max(far.items(), key=lambda kv: kv[1]) if far else None
            levels[level] = dict(open=counts['.'], low=counts['l'], high=counts['H'], noFloor=counts['#'],
                                 farthest=dict(tile=[*worst[0], level], steps=worst[1]) if worst else None,
                                 unreachedByCover=sum(1 for t, c in plan.items() if c == '.' and t not in far))
            lines.append('level %d: %d open, %d low, %d full, %d no floor%s' % (
                level, counts['.'], counts['l'], counts['H'], counts['#'],
                '; the farthest open tile is %d steps from cover, at %s' % (worst[1], [*worst[0], level]) if worst else ''))
            lines += plan_lines(plan, box)
        head = ('Each level\'s floor tiles by the game\'s cover rule, as the build stores them: . no cover, l low, H full, # no '
                'floor.\n%s.' % game_scene.PLAN_WAY)
        path = run.run.path('cover-map.txt')
        path.write_text('\n'.join([head] + lines) + '\n', encoding='utf-8', newline='\n')
        result.keep(path, 'the cover plan')
        result.data.update(levels=levels, box=list(box), way=game_scene.PLAN_WAY)
        result.summary = head + '\n' + '\n'.join(lines)
        return run.finish(result, 'cover map', path=path)


def run_cover_why(args):
    if args.prefab:
        if args.key is not None and not str(args.key).lstrip('-').isdigit():
            raise Stop(USAGE, 'cover why takes a map\'s key, or --prefab with a prefab\'s name, not both')
        # (with --prefab the first number lands where a map's key would stand)
        return why_prefab(workspace.current(args), args.prefab, three_ints(([int(args.key)] if args.key is not None else []) + list(args.tile)), args)
    if args.key is None:
        raise Stop(USAGE, 'cover why takes a map\'s key, or --prefab with a prefab\'s name, then the tiles')
    three_ints(args.tile)
    with open_build(args) as (ws, run, built):
        result = Result('cover why', args.key)
        run.label(result)
        pieces = project_checks.Pieces(run.document, run.scene, run.sources, run.tags)
        why_lines(result, built, args.tile, built_names(built, pieces), args)
        return run.finish(result)


def why_lines(result, built, tiles, names, args):
    """cover why's answer: each tile's lines (why_tile) as its summary and data.lines, their parts in data.tiles."""
    lines, data = [], []
    for n in range(0, len(tiles), 3):
        lines += why_tile(built, tiles[n:n + 3], hits=args.hits, diagonal=args.diagonal, names=names, data=data)
    result.summary = '\n'.join(lines)
    result.data.update(lines=lines, tiles=data)
    return result


def prefab_document(build):
    """A prefab test's stage project with only the prefab's own pieces, and their names in the prefab ({actor: name}),
    or the whole stage and None when the test kept no names (build_checks.PrefabBuild)."""
    document, tags = build.document, None
    if build.names:
        document = dict(document, added=[a for a in document.get('added') or [] if project_checks.short(a.get('actor')) in build.names])
        tags = {a['actor']: build.names[project_checks.short(a['actor'])] for a in document['added']}
    return document, tags


def why_prefab(ws, prefab, tiles, args):
    """cover why on a prefab's newest ready test build: the stage's tiles, the prefab's pieces under its own names."""
    import build_checks
    build = build_checks.PrefabBuild(ws, prefab)
    progress('reading the test build %s of %s (%s)' % (build.test, build.name, build.upk.name))
    result = Result('cover why', build.name)
    build.label(result)
    built = Built(build.upk, ws=ws)
    names = {}
    if build.scene is not None:
        document, tags = prefab_document(build)
        names = built_names(built, project_checks.Pieces(document, build.scene, None, tags))
    why_lines(result, built, tiles, names, args)
    result.note('stage', build.stage_words())
    return build.finish(result)


def three_ints(values):
    if len(values) % 3:
        raise Stop(USAGE, 'tiles are given as i j level, three numbers each: %s' % ' '.join(map(str, values)))
    return values


def add_commands(commands):
    commands.group('check', 'Check a map: its saved project, or its build')
    commands.group('cover', 'The cover of a built map: its plan, and why a tile has the cover it has')
    p = commands.leaf('cover', run_check_cover, 'The cover audit on the newest build: each piece and cover block against '
                      'the game\'s cover rule, blocks against the tile lines and their pieces, corner leans', group='check', description=(
                          'The cover audit of the newest build (mapmaker build <key> --quick is enough): will each thing that '
                          'looks like cover give the cover a player expects, on every side?\n'
                          'A cover-scale warning flags unevenly sized copies that may lose collision in battle even when\n'
                          'their stored sides pass. Restore their original size or scale equally on all axes.\n'
                          'Four lists:\n'
                          '  1. the game\'s cover rule over the tiles beside every piece that looks like cover (a copy of the\n'
                          '     cover family, 40 or more high by its collision, no door, not in a pasted prefab, its cover\n'
                          '     not switched off by flags={\'cover\': False}; a copied car with its doors and glass is one\n'
                          '     thing, their collision together; the answer names each pasted prefab and its own audit,\n'
                          '     check cover --prefab <name>)\n'
                          '     and every cover block: each side tile that reads none, with the step that stopped it\n'
                          '     (no hit: nothing the sweep meets stands between the tiles; location outside the tile: the\n'
                          '     face is too far; facing: the face is turned), and a high block whose side reads low;\n'
                          '  2. every cover block against the tile lines;\n'
                          '  3. every cover block against the breakable piece under it (not grouped to break with it: a fault);\n'
                          '  4. corner leans: every full cover the build stores straight along a side (made walls, groups, the\n'
                          '     base map\'s pieces and a ship\'s hull too; low and diagonal cover are counted and left out),\n'
                          '     each side with no step-out whose tile beside it is a floor and whose lane ahead is open, worked\n'
                          '     out again by the game\'s rule with its reason: a lateral obstruction, a forward hit, missing\n'
                          '     ground, a floor the visiting order rejects, a height difference. A side held only by a corner\n'
                          '     catching the forward probe (68 to the side) is an item to review (corner-lean, never a fault:\n'
                          '     a corner can be meant), with where the probe first clears (up to 96: a measurement, never a\n'
                          '     move) and of the lane\'s open tiles (up to six) those the soldier sees now and with that lean,\n'
                          '     by the game\'s tile walk over the stored flags in memory; a side where the stored tiles and the\n'
                          '     rule differ is listed apart (lean-stored-differs). Each side is a row in data.leans: project,\n'
                          '     revision, projectSha256, packageSha256, buildRun, attempt, mode, current, tile, face, faceToward,\n'
                          '     side, sideToward, leanTile, eyeTile, stored (word, cover, lean), rule (cover, why, lean, reason,\n'
                          '     failed), blocker (piece, cls, record, at, distance, normal), probe, ground, lateral, clearAt,\n'
                          '     clearance, lane, laneTiles, seen (before, with, newly, of, method), kind (overrun, turned,\n'
                          '     wide, obstacle, lateral, floor, stored-differs), confidence and review; data.coverage.leans\n'
                          '     counts the directions read, the sides with and without a lean, and what was left out, by why.\n'
                          'A copy that collides with nothing is listed to judge. A build that a later one replaced is refused '
                          'as stale, and so is one of an earlier save. Nothing is written into a package or the project: the '
                          'report is kept in the run (cover-check-report.json), with the build\'s stored cover '
                          '(cover-words.json), compared with the one the build before it kept (data.coverChanges: cover, high '
                          'cover, leans and floors gained and lost; a loss is an item to review). Takes seconds to a minute on '
                          'a large map. mapmaker cover why <key> <i> <j> <level> --hits explains a tile, both sides of each '
                          'way.\n'
                          'With --prefab <name> it audits a prefab\'s newest ready test build instead (mapmaker prefab test '
                          '<name> --quick): the pieces under the prefab\'s own names, the tiles the test stage\'s, compared '
                          'with the prefab\'s test before it.'))
    p.epilog = 'Use mapmaker tactical --help for built tile, pair, route and area queries.'
    p.add_argument('key', nargs='?', help='the map\'s key')
    p.add_argument('--prefab', metavar='<name>', help='a prefab\'s newest ready test build instead of a map\'s')
    p.add_argument('--build-run', metavar='<run>', help=project_checks.BUILD_RUN_HELP)
    p = commands.leaf('map', run_cover_map, 'Each level\'s tiles of the newest build as no cover, low or full cover',
                      group='cover', description=(
                          'Draw each level of the newest build\'s floor tiles by the game\'s cover rule as the build stores '
                          'them: . a floor tile with no cover, l low cover on at least one side, H full cover on at least '
                          'one side, # no floor. Runs of . are open ground, nowhere to stop: each area (yard, lane, room, '
                          'roof) should have places to stop. Says for each level how far the farthest open tile is from '
                          'cover. The plan is kept in the run (cover-map.txt), drawn as mapmaker shots top and mapmaker '
                          'scene plan draw the map: i rises to the right, j down the page. A 60 by 60 map takes up to a '
                          'minute.'))
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--level', type=int, nargs='+', metavar='N', help='only these levels (default: every level with a floor)')
    p.add_argument('--tiles', type=int, nargs=4, metavar=('I0', 'J0', 'I1', 'J1'), help='only this box of tiles (ends included)')
    p.add_argument('--build-run', metavar='<run>', help=project_checks.BUILD_RUN_HELP)
    p = commands.leaf('why', run_cover_why, 'Why a tile of the newest build has the cover it has, each way and both its sides',
                      group='cover', description=(
                          'Work out the game\'s cover rule for tiles of the newest build: the tile\'s stored flags and floor, '
                          'each of the four ways with its cover (low or full, from which piece) or the step that stopped it, '
                          'and what fills the tile. For each straight way with cover, both its sides (left and right, the '
                          'tile each steps to): the lean, or what holds it (a lateral obstruction: what the line 96 or 60 '
                          'over the floor meets; a forward hit: what the probe 68 to the side meets and where it first '
                          'clears, up to 96; missing ground; a floor the visiting order rejects; a height difference), '
                          'against the lean the build stored, and for a side with none the lane ahead and how many of its '
                          'tiles the soldier sees now and with that lean (the game\'s tile walk over the stored flags, in '
                          'memory). The same rows as check cover\'s data.leans are in data.tiles (a side that has its '
                          'lean is kind lean). Pieces are named as the '
                          'project names them where the build\'s piece is one of its records. --hits lists what each way\'s '
                          'sweep meets; --diagonal adds the diagonals. With --prefab <name> it reads the prefab\'s newest '
                          'ready test build, tiles counted on the test stage (check cover --prefab lists them).'))
    p.epilog = ('On slopes compare floorPoint and coverPoint in data.tiles. A filled tile can retain a floor sample. '
                'The soldier can settle at a different '
                'height from these stored world coordinates. For raised floors, rebuild first and compare a tile '
                'inside the room with one over pavement. '
                'These results describe the stored build. Check the same positions after the battle rebuild. '
                'Use mapmaker tactical --help for built tile, pair, route and area queries.')
    p.add_argument('key', nargs='?', help='the map\'s key')
    p.add_argument('tile', type=int, nargs='+', metavar='i j level', help='a tile\'s numbers (several tiles: three numbers each)')
    p.add_argument('--prefab', metavar='<name>', help='a prefab\'s newest ready test build instead of a map\'s')
    p.add_argument('--hits', action='store_true', help='every piece each way\'s sweep meets')
    p.add_argument('--diagonal', action='store_true', help='the diagonals too')
    p.add_argument('--build-run', metavar='<run>', help=project_checks.BUILD_RUN_HELP)
