"""The compiler's placed models (the asset library plan, 7.1 and 7.4): an added piece whose `generated` is {kind
'model'}, a model of the user's assets (tools/viewer/asset_store.py), made on a copy of a plain piece of the map being
built. One of the compiler's families (tools/repo/structure.json): it takes its tables and helpers from compiler_tables
and the viewer's modules, never the compiler.

    ModelEdits(c, assets)   `c` the Compiler; `assets` the build's captured assets (tools/viewer/asset_pins.py Pins), or
                            None: the compile was given none, and every model is left out saying so
    .model_add(rec, where)  the record placed, or left out with its reason (Compiler.error with its record, so it goes to
                            the report's leftOut and the project keeps it): a model whose asset the capture lacks
                            (missing, of a newer editor, unreadable or damaged), one the map has no donor for
                            (model_donor.none_words), a refused field (blasts, partner, a tint), a
                            model the Build can't make (made_model.ModelBuildError: a chart past the lightmap's limit).
                            A placement built broken (`state` 'destroyed', stage B3, D30) is built as its wreck alone
                            (model_breaking.built_broken: the wreck asset at the placement's pose and scale under its
                            whole model's offset, `build.offset`, lit by the bake as any model, its tiles and cover the
                            wreck's with its top a floor), or as nothing where its asset leaves nothing; one whose asset
                            stays whole, or 'damaged', is left out saying why
                            A model whose asset breaks (`breaks`) carries the Build's request of it in each cut's
                            `build.breaks` (model_breaking.py), its `durability` over the asset's hit points; on one
                            that stays whole a durability is ignored with a warning
    .box(generated)         [x0, x1, y0, y1, z0, z1] a model's copy stands in, in its mesh's frame (made_model.local_box)
    .report()               the report's `models`: a row a placement (its id, actor, asset, revision named and taken,
                            content digest, scale, cuts and their actors, donor, slots, sections) and `assets`, a row an
                            asset the project names (asset_pins' state and what it was used for)

The Build's request of a model's copy is the record's own (asset_refs.model_problem's fields) with the compiler's
`build`: {digest: the captured content's, cut: [k, n], placement: the record's id or its actor, roles and collides: its
game settings and collision from its asset, box: the cut's box in its mesh's frame}. A client's record can
never hold it (model_problem refuses the field); the Build's check (frac_walls.check_model) holds a request to the
captured asset by its digest.

The donor (model_donor.choose) is chosen anew at each compile from the map being built, the record's `from` only a hint;
a copy's name stays the record's `actor` (its `<template>_copy<n>` naming the hint it was placed with), and a model cut
into n meshes is n copies `<actor>_part<k>`, as a made shape is (made_edits.split_shell).
"""
import asset_refs
import made_cursors
import model_breaking
import made_model
import model_collision
import model_donor
import model_wrecks
import piece_flags
from compiler_tables import short, tidy, tile_corner

REFUSED = (('blasts', 'a model breaks by its asset (its hit points, its wreck), never by blasts painted on it'),
           ('breaksFurther', 'a model breaks by its asset, not by blasts painted on it'),
           ('partner', 'a model is a piece of its own, of no assembly'),
           ('tinted', 'a model is built in its own textures'))


SLOT_WARNINGS = ('slot-opaque', 'slot-base-unavailable', 'slot-backs-unavailable')    # model_slots' and material_bases'


class ModelEdits:
    def __init__(self, c, assets=None):
        self.c = c
        self.assets = assets
        self.placed = []            # the report's rows, one a placement
        self.uses = {}              # asset id -> [placement ids]
        self.layouts = {}           # variant key -> (geometry, layout)
        self.geometry = {}          # asset id -> geometry (asset_model's, of the captured revision)
        self.forecasts = {}         # actor -> model_tiles.forecast of its placement (cover_gaps)
        self.breaking = model_breaking.ModelBreaks(self)    # (its asset's `breaks`: the Build's request of it)

    # ---------------------------------------------------------------- the records
    def refuse(self, rec, where, code, words):
        self.c.error(code, '%s: %s, so it is left out of the build; the project keeps it' % (short(rec['actor']), words),
                     **where)

    def asset(self, aid, rec, where):
        """(row, model) of the captured asset `aid`, or None with the record left out saying why."""
        if self.assets is None:
            self.refuse(rec, where, 'model-missing', 'the model %s was not captured for this compile (it was given no '
                        "assets): build it from the editor or with the Build's --assets" % aid)
            return None
        row = self.assets.row('model', aid)
        if row is None or row['state'] != 'ok':
            state = row['state'] if row else 'missing'
            words = {'missing': 'the model %s is not in the asset library' % aid,
                     'newer': 'the model %s was saved by a newer editor' % aid,
                     'unreadable': 'the model %s can\'t be read' % aid,
                     'damaged': 'the model %s\'s files are damaged on disk' % aid}[state]
            reason = (row or {}).get('reason')
            self.refuse(rec, where, 'model-missing', words + (' (%s)' % reason.rstrip('.') if reason else '')
                        + ': restore it in the asset library and build again, with no change to the project')
            return None
        try:
            model = self.assets.model(aid)
            if aid not in self.geometry:
                self.geometry[aid] = self.assets.geometry(aid)
        except ValueError as error:
            self.refuse(rec, where, 'model-missing', 'the model %s could not be read from what was captured (%s)'
                        % (aid, error))
            return None
        return row, model

    def model_add(self, rec, where):
        out = rec['actor']
        g = rec['generated']
        for field, why in REFUSED:
            # (a field set to nothing asks nothing: a prefab's pieces carry partner and prefab as null)
            if rec.get(field) not in (None, False):
                self.refuse(rec, where, 'model-field', '%s is not set on a model: %s' % (field, why))
                return
        broken = None
        if rec.get('state') not in (None, False):
            # (built broken: its wreck alone, or nothing; model_breaking.built_broken says why where it is neither)
            broken = self.breaking.built_broken(rec, out, where)
            if broken is None:
                return
            g = dict(g, model=dict(asset=broken['wreck'], revision=broken['revision']))
        aid = g['model']['asset']
        got = self.asset(aid, rec, where)
        if got is None:
            return
        row, model = got
        record = model['record']
        if row['revision'] != g['model']['revision']:
            self.c.note('model-revision', '%s names revision %d of the model %s; the Build takes revision %d, the one the '
                        'asset library holds' % (short(out), g['model']['revision'], aid, row['revision']), **where)
        scale = asset_refs.scale_of(g)
        density = float(record['light']['density'])
        mode = record['collision']['mode']
        offset = (broken or {}).get('offset')
        key = made_model.variant_key(model_wrecks.offset_digest(row['digest'], offset), scale, mode, density)
        geo = model_wrecks.placed(self.geometry[aid], offset, record) if offset else self.geometry[aid]
        coll = made_model.made_collision(geo, mode, (record['collision'] or {}).get('cell'))
        if coll.get('error'):
            self.refuse(rec, where, coll['error']['code'], coll['error']['message'])
            return
        try:
            lay = made_model.layout(geo, scale, density, key, record['light'].get('charts', 'auto'))
        except made_model.ModelBuildError as error:
            self.refuse(rec, where, error.code, str(error))
            return
        self.layouts[key] = (geo, lay)
        donor = model_donor.choose(self.c.scene.get('objects') or [], self.c.map, rec.get('from'))
        if donor is None:
            self.refuse(rec, where, 'model-donor', model_donor.none_words(self.c.map))
            return
        parts = self.c.piece(donor['from'], where)
        if not parts:
            return
        placement = rec.get('id') if isinstance(rec.get('id'), str) else short(out)
        base = dict(rec, **{'from': donor['from']}, components=[p['component'] for p in parts])
        pose = self.c.pose(base, where)
        if not pose:
            return
        n = len(lay['cuts'])
        first = len(self.c.copies)
        actors = []
        # (built broken: the roles its wreck stands with after a break, its whole model's with its top a floor, F-715)
        roles = piece_flags.model_roles(record) if broken is None else model_tiles_wreck_roles(broken['record'])
        bound = bound_slots(record, self.assets, lambda code, words: self.c.warn(code, '%s, %s' % (short(out), words),
                                                                                 **where))
        plans = slot_plans(geo, bound)
        # (a model whose asset breaks: the first cut leaves its wreck and plays its presets, the others hide; one that
        # stays whole has none, its request as before: model_breaking.py)
        leaves, hides = self.breaking.request(rec, out, record, scale, n, where, pose) if broken is None else (None, None)
        for k in range(n):
            lo, hi = lay['boxes'][k] if n > 1 else lay['box']
            breaks = leaves if k == 0 else hides
            gen = dict(g, build=dict(digest=row['digest'], cut=[k, n], placement=placement, roles=roles,
                                     collides=piece_flags.model_collides(record),
                                     box=[float(v) for j in range(3) for v in (lo[j], hi[j])],
                                     **({'slots': plans} if plans else {}), **({'breaks': breaks} if breaks else {}),
                                     **({'offset': offset} if offset else {})))
            name = out if n == 1 else '%s_part%d' % (out, k + 1)
            actors.append(short(name))
            extra = dict(piece=k + 1, member='added|' + out, whole=short(out)) if n > 1 else None
            self.c.add(dict(base, actor=name, generated=gen), where, parts, pose, extra=extra)
        made = self.c.copies[first:]
        if not made:
            return
        if made_cursors.is_deck(made[0]):
            self.deck_tops(rec, out, made[0], geo, scale, mode, record, pose, roles, where)
        if n > 1:
            loc, rot, rounding = pose
            self.c.note('made-model-cut', '%s is made as %d meshes, each its own actor (one mesh holds at most %d vertices '
                        'and a lightmap %d texels a side)' % (short(out), n, made_model.MAX_VERTICES,
                                                              made_model.MAX_TEXELS), **where)
            self.c.entities.append(dict(kind='add', entity=out, id=rec.get('id'), template=donor['from']['actor'],
                                        actorClass=parts[0]['actorClass'], location=loc, rotation=rot,
                                        rotationRounding=tidy(rounding, 6), pieces=len(made)))
        slots = len(record['slots'])
        breaking = self.breaking.words(out)
        self.c.note('generated-model', "%s is the model %s (revision %d, %d triangles, %d material%s), made on a copy of "
                    "%s; %s, and its collision is %s" % (
                        short(out), aid, row['revision'], lay['counts']['triangles'], slots, '' if slots == 1 else 's',
                        short(donor['actor']), 'it breaks in battle at %s' % breaking if breaking else
                        'built broken, the wreck of the model %s, as a model of its own: it breaks no further, plays '
                        'nothing and is lit by the bake' % broken['whole'] if broken else "it doesn't break",
                        collision_words(coll)), **where)
        for n in coll.get('notes') or []:
            if n['code'] in ('collision-leak', 'collision-closed', 'collision-none', 'collision-given-none',
                             'collision-own-closed'):
                self.c.note('model-' + n['code'], '%s: %s' % (short(out), n['words']), **where)
        for slot_row in (geo.get('materials') or []) if aid not in self.uses else []:     # (once an asset)
            for n in slot_row['notes']:
                # (a cut-out, glass or backs built otherwise than the file draws them, for want of a played base, is a
                # warning: the game shows it otherwise; the rest are notes)
                say = self.c.warn if n['code'] in SLOT_WARNINGS else self.c.note
                say('model-' + n['code'], '%s, its slot "%s": %s' % (short(out), slot_row['name'], n['words']), **where)
        self.cover_gaps(rec, out, geo, scale, mode, record, pose, roles, where, broken)
        if not any(w['code'] == 'model-quick-light' for w in self.c.notes):
            self.c.note('model-quick-light', 'a quick build lights each made piece evenly (a model too: KB-41); a baked '
                        'build gives it its own light and shadows')
        self.uses.setdefault(aid, []).append(placement)
        if broken:
            self.uses.setdefault(broken['whole'], []).append(placement)
        self.placed.append(dict(placement=placement, actor=short(out), asset=aid, named=g['model']['revision'],
                                revision=row['revision'], digest=row['digest'], scale=[tidy(v, 6) for v in scale],
                                key=made_model.key_digest(key)[:16], cuts=actors, donor=short(donor['actor']),
                                hint=donor['hint'], slots=slots, sections=slots,
                                mirrored=made_model.mirrors(scale), collision=mode,
                                **({'breaks': self.breaking.report(out)} if breaking else {}),
                                **({'builtBroken': dict(model=broken['whole'], wreck=aid,
                                                        **({'offset': offset} if offset else {}))} if broken else {})))

    def cover_gaps(self, rec, out, geo, scale, mode, record, pose, roles, where, broken=None):
        """A placed model whose collision fills a tile and gives the next none (F-318: a side 32 to 56 units into its
        tile), forecast from its solids at its place and turn on the map's tile grid over flat ground at its foot
        (model_tiles.forecast, the Build's tile emulation): a warning naming the tiles, as `cover-gap` is for a sized
        copy. One that gives no cover, or collides with nothing, has none to lose; the record's own flags go over its
        asset's roles."""
        own = rec.get('flags') if isinstance(rec.get('flags'), dict) else {}
        flags = dict(roles, **{k: bool(v) for k, v in own.items() if k in roles and isinstance(v, bool)})
        if mode == 'none' or not flags.get('cover') or self.c.grid_origin is None:
            return
        import model_tiles
        try:
            elements, _ = made_model.solids(geo, scale, mode, (record['collision'] or {}).get('cell'))
        except made_model.ModelBuildError:
            return
        if not elements:
            return
        loc, rot, _ = pose
        corners = [model_tiles._turned(model_collision.corners_of(e), loc, rot) for e in elements]
        foot = min(float(c[:, 2].min()) for c in corners)
        # (on the tiles the game counts, a unit under the level volume's grid: KB-135)
        try:
            f = model_tiles.forecast(elements, loc, rot, game_tiles(self.c.scene), foot, flags)
        except model_tiles.ForecastLimit as error:
            # (a collision too large to forecast, refused before any tile is made: KB-163; the Build places it as any)
            self.c.note(error.code, '%s: %s' % (short(out), error), **where)
            return
        self.forecasts[short(out)] = f
        if broken:
            # (its tiles as built: its wreck's, said as a breaking placement's wreck tiles are)
            self.c.note('model-wreck-tiles', '%s, built broken as its wreck: %s' % (short(out), model_tiles.words(f)), **where)
        if f['gaps']:
            sides = sorted({w for g in f['gaps'] for w in g['ways']})
            self.c.warn('cover-gap', '%s ends in %d tile%s past its side: the game fills each, so no one stands there, '
                        'and the tile beyond it (%s) is too far from the side for cover (a tile finds cover within 88 '
                        'units of its middle). A side within 32 units of a tile line, or 56 or more into the tile, keeps '
                        'cover: move, turn or scale the model, or set a finer collision' % (
                            short(out), len(f['gaps']), '' if len(f['gaps']) == 1 else 's',
                            ', '.join('at %.0f, %.0f' % (g['at'][0], g['at'][1]) for g in f['gaps'][:6])),
                        sides=sides, tiles=[g['at'] for g in f['gaps']], **where)

    def deck_tops(self, rec, out, copy, geo, scale, mode, record, pose, roles, where):
        """A placed model that is a deck (made_cursors.is_deck: it collides, its Floor on; KB-172): the tops a soldier
        stands on, forecast from its whole collision at its place and turn on the map's tile grid (model_tiles.tops),
        as the slabs the cursor's floors break under (made_cursors.deck_slabs; F-980), kept in its first mesh's request
        (`build.tops`). The Build's build_slabs reads them there, and this compile's cursor floors (made_slab_boxes)
        and the floor its ladders and flat pieces are checked against (floor_edits.added_floors) read the same. One
        with nothing to stand on brings none; one whose tiles are too many to forecast brings none, said."""
        if self.c.grid_origin is None:
            return
        import model_tiles
        own = rec.get('flags') if isinstance(rec.get('flags'), dict) else {}
        flags = dict(roles, **{k: bool(v) for k, v in own.items() if k in roles and isinstance(v, bool)})
        loc, rot, _ = pose
        try:
            elements, _ = made_model.solids(geo, scale, mode, (record['collision'] or {}).get('cell'))
            tops = model_tiles.tops(elements, loc, rot, game_tiles(self.c.scene), flags)
        except made_model.ModelBuildError as error:
            self.c.warn('model-deck-floors', "%s is a deck, but its tops are not forecast (%s): the cursor's floors over "
                        "it are the map's" % (short(out), error), **where)
            return
        slabs = made_cursors.deck_slabs(tops)
        copy['generated']['build']['tops'] = slabs
        if slabs:
            heights = sorted({b[5] for b in slabs})
            one = len(heights) == 1
            self.c.note('model-deck', "%s is a deck: the cursor stops on %s at %s over the %d tile%s it is a floor on, "
                        "the cursor's floors there breaking at %s, %g under the solid under %s, where that is more than "
                        "half a storey over the floor's bottom (a solid block's top, its solid down to the ground, "
                        "keeps the map's floors, as the game's maps keep theirs over a raised solid platform)" % (
                            short(out), 'its top' if one else 'its tops', ', '.join('%g' % h for h in heights),
                            len(tops), '' if len(tops) == 1 else 's',
                            ', '.join(sorted({'%g' % (b[2] - made_cursors.UNDER) for b in slabs}, key=float)),
                            made_cursors.UNDER, 'it' if one else 'each'),
                        tops=[list(b) for b in slabs], **where)
        else:
            self.c.note('model-deck', '%s has its Floor on, but nothing of it can be stood on (no top with standing room '
                        'over a tile\'s middle): it brings no cursor floors of its own' % short(out), **where)

    def box(self, generated):
        """The box a model's copy (the compiler's request, with its `build`) stands in, in its mesh's frame."""
        record = self.assets.model(generated['model']['asset'])['record']
        scale = asset_refs.scale_of(generated)
        digest = model_wrecks.offset_digest(generated['build']['digest'], generated['build'].get('offset'))
        key = made_model.variant_key(digest, scale, record['collision']['mode'], float(record['light']['density']))
        geo, lay = self.layouts[key]
        cut = tuple(generated['build']['cut'])
        lo, hi = lay['boxes'][cut[0]] if cut[1] > 1 else lay['box']
        return tuple(v for k in range(3) for v in (lo[k], hi[k]))

    @staticmethod
    def facts(generated):
        """What piece_flags.made takes of a model's copy (its `shell` argument for the kind): its collision and its
        role flags, as the compiler resolved them from its asset into the request's `build`."""
        b = generated['build']
        return dict(collision=dict(mode='hulls' if b['collides'] else 'none'), flags=dict(b['roles']))

    def floor(self, copy, where):
        """A model's copy (each of its meshes'), once its flags are planned: its floor is its roles' (a structure's is
        off, its asset's flags over it) with its record's flags over that (`floorAfter`); one with no collision is no
        floor. One whose floor is on is a deck (made_cursors.is_deck): it brings cursor floors over its box."""
        b = copy['generated']['build']
        if not b['collides']:
            copy['floorAfter'] = 'off'
        elif 'floorAfter' not in copy:
            copy['floorAfter'] = 'on' if b['roles']['floor'] else 'off'
        if made_cursors.is_deck(copy):
            self.c.made_edits.decks.append((copy, dict(where)))

    def report(self):
        rows = []
        for r in (self.assets.rows if self.assets else []):
            rows.append(dict(kind=r['kind'], id=r['id'], state=r['state'], revision=r.get('revision'),
                             digest=r.get('digest'), placements=sorted(self.uses.get(r['id'], [])),
                             **({'reason': r['reason']} if r.get('reason') else {})))
        return dict(models=sorted(self.placed, key=lambda r: r['placement']), assets=rows)


def game_tiles(scene):
    """[x, y] of the corner the game counts a map's tiles from (compiler_tables.tile_corner), which a model's tile
    forecast counts its tiles from as the game does (KB-135: a side a unit or two from a tile's middle line is met or
    missed by the cover sweep as the game's grid has it)."""
    return tile_corner(scene.get('tileGrid') or {})[:2]


def model_tiles_wreck_roles(record):
    import model_tiles
    return model_tiles.wreck_roles(record)


def slot_plans(geo, bound=None):
    """What each slot is built as, for the request's `build.slots` (model_writer.slot_plans reads it): its base, route,
    alpha mode as built, cutoff and backs, from the geometry's slot rows (material_bases.plan, under the bases' table
    as it stands); None where every slot is opaque on the control's copy with no backs, as every slot was before L1d
    (its request then as it was). `bound` {slot: dict(asset, revision, digest)}: the slots built from a library
    material (bound_slots), each opaque on its use's base (material_pictures.plan's 'slot') with its backs kept."""
    import material_pictures
    plans = [dict(base=r['base'], route=r['route'], built=r['built'], cutoff=r['cutoff'], backs=bool(r['backs']))
             for r in geo.get('materials') or []]
    for k, m in (bound or {}).items():
        if k < len(plans):
            base, route = material_pictures.USE_BASES['slot']
            plans[k] = dict(base=base, route=route, built='OPAQUE', cutoff=None, backs=plans[k]['backs'],
                            material=dict(m))
    if all(p['base'] == 'PROP_Objects' and p['route'] == 'copy' and p['built'] == 'OPAQUE' and not p['backs']
           for p in plans):
        return None
    return plans


def bound_slots(record, assets, warn):
    """{slot: dict(asset, revision, digest, phys)} of the model's slots bound to a library material the build captured
    (asset_pins: a model's slot materials are captured with it); a slot whose material was not captured is built with
    the file's own, `warn(code, words)` saying so with the remedy."""
    import material_pictures
    out = {}
    for k, slot in enumerate(record.get('slots') or []):
        ref = slot.get('material')
        if not isinstance(ref, dict) or 'asset' not in ref:
            continue
        row = assets.row('material', ref['asset']) if assets else None
        if row is None or row['state'] != 'ok':
            warn('model-slot-material-missing', 'its slot "%s" names the material %s, which %s: it is built with the '
                 "file's own material; restore it in the asset library and build again" % (
                     slot.get('name'), ref['asset'], 'is %s' % row['state'] if row else 'was not captured'))
            continue
        m = assets.material(ref['asset'])
        out[k] = dict(asset=ref['asset'], revision=row['revision'], digest=row['digest'],
                      phys=material_pictures.phys(m['record']))
    return out


def collision_words(made):
    """A model's collision in words: its mode and what it is made of (model_collision.make's)."""
    n = len(made.get('pieces') or [])
    mode = made['mode']
    if mode == 'none' or not n:
        return 'none (it is walked and seen through)'
    if mode == 'boxes':
        return '%d filled box%s of %g units' % (n, '' if n == 1 else 'es', made.get('cell', 24))
    if mode == 'given':
        return 'the %d solid%s its file gives' % (n, '' if n == 1 else 's')
    if mode == 'own':
        return 'the %d box%s of its own' % (n, '' if n == 1 else 'es')
    return 'a convex hull round each of its %d part%s' % (n, '' if n == 1 else 's')


__all__ = ['ModelEdits', 'REFUSED', 'collision_words', 'slot_plans']
