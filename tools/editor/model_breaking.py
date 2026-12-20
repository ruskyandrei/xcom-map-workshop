"""The compiler's placed models that break in battle (the asset library plan, 32.3, 32.4 and 32.8; stage B1): the
Build's request (model_breaks.check's) made from the model's asset's record (`breaks`: tools/viewer/asset_breaks.py)
and the placement's own `durability`, its wreck taken from the build's capture (asset_pins: the capture follows the
asset's reference to its wreck), and what its presets play gathered into the native edit's `breakAssets`. One of the
compiler's families (tools/repo/structure.json): ModelEdits (model_edits.py) asks it for each placement.

    ModelBreaks(edits)              one compile's: `edits` the ModelEdits it serves (its compiler `c` and captured
                                    assets)
    .request(rec, out, record, scale, cuts, where, pose)
                                    (first, others): the request of the placement's first cut and of its others (each
                                    a breaking actor; the first leaves the wreck and plays the presets, the others
                                    hide), or (None, None) for a model whose asset stays whole, a durability on which
                                    is ignored with a warning
    .built_broken(rec, out, where)  a placement built broken (its `state`, stage B3, D30): dict(whole, record, wreck,
                                    revision, offset) of the wreck it is built as (ModelEdits builds that asset in its
                                    place, under the offset), or None: nothing is built, said (`model-built-broken`
                                    where its asset leaves nothing or its wreck can't be had, a warning for the latter),
                                    or it is left out with an error (`model-state`: a state but 'destroyed', or an
                                    asset that stays whole)
    .words(out)                     what the compile note says of it: how it breaks and what it leaves
    .report(out)                    the report's row of it: {health, invincible, wreck, effect, blast, burnsFirst, cuts,
                                    bakedShadow}
    .assets()                       the native edit's `breakAssets` ([{path, donor: {package}}]): every effect and
                                    sound a breaking model plays, each with a map that holds it (break_presets.DONORS);
                                    the Build brings the ones the map being built lacks (transplant.stage_edit)

A blast's warning (`model-blast`) says its reach on this placement: the whole model's collision box at its scale
(footprint) gives how far beyond its sides it reaches, and a blast counted from them (the small one) its place and
radius, which the request carries (`footprint`).

A preset a game run has not shown (break_presets.offered) is left out with a note naming it, never silently; a wreck the
capture lacks, that breaks itself or is made as more than one mesh at the placement's scale is left out with a
warning, and the model breaks and leaves nothing.
"""
import asset_breaks
import break_presets
import made_model
import model_breaks
import model_wrecks
from compiler_tables import short


class ModelBreaks:
    def __init__(self, edits):
        self.e = edits
        self.c = edits.c
        self.plays = []             # the paths the breaking models play, in order
        self.said = {}              # placement actor -> words for its compile note
        self.wrecks = {}            # placement actor -> dict(asset, digest, offset?) of the wreck it leaves
        self.rows = {}              # placement actor -> the report's row

    def request(self, rec, out, record, scale, cuts, where, pose=None):
        b = record.get('breaks')
        durability = rec.get('durability')
        if not isinstance(b, dict):
            if durability is not None:
                self.c.warn('durability-model-whole', '%s: its durability (%s) is ignored, because its model %s stays whole '
                            'in battle: its asset says nothing of breaking. Set how the model breaks on its asset '
                            '(mapmaker asset set %s --breaks nothing or --breaks wreck=<id>), or clear the durability'
                            % (short(out), durability, record['id'], record['id']), **where)
            return None, None
        health, invincible = asset_breaks.hit_points(record, durability)
        first = dict(version=model_breaks.VERSION, health=health, presets=break_presets.VERSION,
                     light=model_breaks.wreck_light(), **({'invincible': True} if invincible else {}))
        # (no baked shadow: every cut's component casts none into the bake, stage B2)
        shadow = asset_breaks.baked_shadow(record)
        if shadow == 'none':
            first['shadow'] = 'none'
        others = dict(first)
        words = []
        wreck = self.wreck(rec, out, record, scale, where, pose)
        if wreck:
            first['wreck'] = wreck
            self.wrecks[short(out)] = wreck
            words.append('leaves its wreck %s' % wreck['asset'])
        else:
            words.append('leaves nothing')
        for kind in ('effect', 'blast'):
            name = b.get(kind)
            if not name:
                continue
            if not break_presets.known(kind, name):
                self.c.note('break-preset-unknown', '%s: its %s preset %s is none this editor knows, so it breaks without '
                            'it' % (short(out), kind, name), **where)
                continue
            if not break_presets.offered(kind, name):
                self.c.note('break-preset-waits', '%s: its %s preset %s is %s, so it breaks without it' % (
                    short(out), kind, name, break_presets.STATUS_WORDS.get(break_presets.status(kind, name)[0],
                                                                           'not offered yet')), **where)
                continue
            first[kind] = name
            words.append('plays %s %s' % (name, kind))
        if 'blast' in first:
            if 'burnsFirst' in b:
                first['burnsFirst'] = bool(b['burnsFirst'])
            # (the whole model's collision box at its scale: the blast's reach beyond its sides, and where one is
            # counted from them, its place and radius, carried to the Build: break_presets.placed_blasts, F-729)
            f = self.footprint(record, scale)
            if f is not None and break_presets.BLASTS[first['blast']].get('edge') is not None:
                first['footprint'] = f
            far, damage = break_presets.reach(first['blast'], f)
            if not invincible and health > 1 and break_presets.burns(first['blast'], first.get('burnsFirst')):
                self.c.warn('model-burn-replay', '%s: %s' % (short(out), break_presets.BURN_REPLAY), **where)
            self.c.warn('model-blast', '%s blasts when it breaks: %s. It hurts units and breaks what stands in reach: '
                        'keep it away from the squad\'s start and the objectives' % (
                            short(out), break_presets.words('blast', first['blast'], f)), reach=round(far, 1),
                        damage=damage, **({'beyond': list(break_presets.beyond(first['blast'], f))} if f else {}),
                        **where)
        for path in break_presets.assets_of(first.get('effect'), first.get('blast'), first.get('burnsFirst')):
            if path not in self.plays:
                self.plays.append(path)
        if shadow == 'none':
            words.append('casts no baked shadow')
        if cuts > 1:
            words.append('as %d actors that break as one' % cuts)
        self.rows[short(out)] = dict(health=health, invincible=invincible, wreck=(wreck or {}).get('asset'),
                                     effect=first.get('effect'), blast=first.get('blast'),
                                     burnsFirst=break_presets.burns(first['blast'], first.get('burnsFirst'))
                                     if 'blast' in first else None, cuts=cuts, bakedShadow=shadow)
        self.said[short(out)] = '%s hit points%s, and %s' % (
            f'{health:,}', ' (indestructible)' if invincible else '', ', '.join(words))
        return first, others

    def built_broken(self, rec, out, where):
        """The wreck a placement built broken is built as, or None (the module's notes)."""
        aid = rec['generated']['model']['asset']
        if rec['state'] != 'destroyed':
            self.e.refuse(rec, where, 'model-state', 'its state is %r, and a model is built whole or broken '
                          '(destroyed): it has no damaged look' % (rec['state'],))
            return None
        got = self.e.asset(aid, rec, where)
        if got is None:
            return None
        record = got[1]['record']
        b = record.get('breaks')
        if not isinstance(b, dict):
            self.e.refuse(rec, where, 'model-state', 'it is built broken, and its model %s stays whole in battle (its '
                          'asset says nothing of breaking). Set how the model breaks (mapmaker asset set %s --breaks '
                          'nothing or --breaks wreck=<id>), or build it whole' % (aid, aid))
            return None
        if rec.get('durability') is not None:
            self.c.note('durability-built-broken', '%s: its durability (%s) is ignored: built broken, it takes no '
                        'damage' % (short(out), rec['durability']), **where)
        wid = asset_breaks.wreck_of(record)

        def nothing(words, warn=False):
            (self.c.warn if warn else self.c.note)(
                'model-built-broken', '%s is built broken: %s, so nothing is built where it stands' % (short(out), words),
                model=aid, **where)
            self.e.uses.setdefault(aid, []).append(rec.get('id') if isinstance(rec.get('id'), str) else short(out))
            return None
        if not wid:
            return nothing('its model %s leaves nothing when it breaks' % aid)
        assets = self.e.assets
        row = assets.row('model', wid)
        if row is None or row['state'] != 'ok':
            return nothing('its wreck %s %s (restore it in the asset library, or name another, and build again)' % (
                wid, {None: 'was not captured for this build', 'missing': 'is not in the asset library',
                      'newer': 'was saved by a newer editor', 'unreadable': 'can\'t be read',
                      'damaged': 'has files damaged on disk'}.get(row and row['state'])), warn=True)
        try:
            wrecord = assets.model(wid)['record']
        except ValueError as error:
            return nothing('its wreck %s could not be read from what was captured (%s)' % (wid, error), warn=True)
        if isinstance(wrecord.get('breaks'), dict):
            return nothing('its wreck %s breaks itself (a wreck breaks no further)' % wid, warn=True)
        self.c.note('model-built-broken', '%s is built broken: as its model %s\'s wreck %s alone, where the model leaves '
                    'it, with no destructible actor, effect or blast' % (short(out), aid, wid), model=aid, wreck=wid,
                    **where)
        return dict(whole=aid, record=record, wreck=wid, revision=row['revision'],
                    offset=model_wrecks.offset_of(b))

    def footprint(self, record, scale):
        """The whole model's collision box at the placement's signed scale in its mesh's frame (model_breaks.footprint),
        or None where its geometry was not read."""
        geo = self.e.geometry.get(record['id'])
        if geo is None:
            return None
        collision = record.get('collision') or {}
        return model_breaks.footprint(geo, scale, collision.get('mode', 'none'), collision.get('cell'))

    def wreck(self, rec, out, record, scale, where, pose=None):
        """The request's `wreck` of a placement, or None with a warning naming why it leaves nothing; with its pose and
        the map's grid, the tiles its wreck forecasts after the break said in a note (model_tiles: its top a floor)."""
        aid = asset_breaks.wreck_of(record)
        if not aid:
            return None

        def leaves_nothing(why):
            self.c.warn('model-wreck-missing', '%s: its wreck %s %s, so it breaks and leaves nothing. Restore it in the '
                        'asset library, or name another, and build again' % (short(out), aid, why), wreck=aid, **where)
            return None
        assets = self.e.assets
        row = assets.row('model', aid) if assets is not None else None
        if row is None or row['state'] != 'ok':
            return leaves_nothing({None: 'was not captured for this build', 'missing': 'is not in the asset library',
                                   'newer': 'was saved by a newer editor', 'unreadable': 'can\'t be read',
                                   'damaged': 'has files damaged on disk'}.get(row and row['state']))
        try:
            m = assets.model(aid)
            geo = assets.geometry(aid)
        except ValueError as error:
            return leaves_nothing('could not be read from what was captured (%s)' % error)
        wrecord = m['record']
        if isinstance(wrecord.get('breaks'), dict):
            return leaves_nothing('breaks itself (a wreck breaks no further)')
        offset = model_wrecks.offset_of(record['breaks'])
        mode, density = wrecord['collision']['mode'], float(wrecord['light']['density'])
        key = made_model.variant_key(model_wrecks.offset_digest(row['digest'], offset), scale, mode, density)
        try:
            placed = model_wrecks.placed(geo, offset, wrecord)
            if (placed.get('collision') or {}).get('error'):
                return leaves_nothing('has a collision that can\'t be made (%s)' % placed['collision']['error']['message'])
            lay = made_model.layout(placed, scale, density, key, wrecord['light'].get('charts', 'auto'))
        except made_model.ModelBuildError as error:
            return leaves_nothing('can\'t be made (%s)' % error)
        if len(lay['cuts']) != 1:
            return leaves_nothing('is made as %d meshes at this placement\'s scale, and a wreck is one mesh (give it '
                                  'fewer corners, or a lower light density)' % len(lay['cuts']))
        from model_edits import bound_slots, slot_plans
        # (its slots bound to a material made from pictures built from it, as the whole model's are)
        bound = bound_slots(wrecord, assets, lambda code, words: self.c.warn(
            code, '%s, its wreck %s, %s' % (short(out), aid, words), wreck=aid, **where))
        plans = slot_plans(geo, bound)
        if pose and self.c.grid_origin is not None and mode != 'none':
            self.tiles(rec, out, record, wrecord, geo, scale, pose, where)
        return dict(asset=aid, digest=row['digest'], **({'offset': offset} if offset else {}),
                    **({'slots': plans} if plans else {}))

    def tiles(self, rec, out, record, wrecord, geo, scale, pose, where):
        """The wreck's forecast at the placement (model_tiles.forecast over flat ground at the whole's foot: the lowest
        corner of the whole model's box at its scale and pose, where the model stood), noted."""
        import itertools
        import model_tiles
        try:
            elements = model_tiles.wreck_solids(record, wrecord, geo, scale)
        except made_model.ModelBuildError:
            return
        whole = self.e.geometry.get(record['id'])
        if not elements or whole is None:
            return
        loc, rot, _ = pose
        b = whole['box']
        corners = [[b[3 * k + j] * float(scale[j]) for j, k in enumerate(pick)] for pick in itertools.product((0, 1), repeat=3)]
        foot = float(model_tiles._turned(corners, loc, rot)[:, 2].min())
        own = rec.get('flags') if isinstance(rec.get('flags'), dict) else None
        from model_edits import game_tiles
        try:
            f = model_tiles.forecast(elements, loc, rot, game_tiles(self.c.scene), foot, model_tiles.wreck_roles(record, own))
        except model_tiles.ForecastLimit as error:
            # (KB-163: a wreck too large to forecast, refused before any tile is made)
            self.c.note(error.code, '%s, after it breaks, its wreck: %s' % (short(out), error), **where)
            return
        self.e.forecasts[short(out) + '#wreck'] = f
        self.c.note('model-wreck-tiles', '%s, after it breaks, its wreck: %s' % (short(out), model_tiles.words(f)),
                    **where)

    def words(self, out):
        return self.said.get(short(out))

    def report(self, out):
        return self.rows.get(short(out))

    def assets(self):
        return [dict(path=path, donor=dict(package=break_presets.DONORS[path])) for path in self.plays]


__all__ = ['ModelBreaks']
