"""The compiler's placed models (the asset library plan, 7.1 and 7.4): an added piece whose `generated` is {kind
'model'}, a model of the user's assets (tools/viewer/asset_store.py), made on a copy of a plain piece of the map being
built. One of the compiler's families (tools/repo/structure.json): it takes its tables and helpers from compiler_tables
and the viewer's modules, never the compiler.

    ModelEdits(c, assets)   `c` the Compiler; `assets` the build's captured assets (tools/viewer/asset_pins.py Pins), or
                            None: the compile was given none, and every model is left out saying so
    .model_add(rec, where)  the record placed, or left out with its reason (Compiler.error with its record, so it goes to
                            the report's leftOut and the project keeps it): a model whose asset the capture lacks
                            (missing, of a newer editor, unreadable or damaged), one the map has no donor for
                            (model_donor.none_words), a refused field (durability, state, blasts, partner, a tint), a
                            model the Build can't make (made_model.ModelBuildError: a chart past the lightmap's limit)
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
import made_model
import model_donor
import piece_flags
from compiler_tables import short, tidy

REFUSED = (('durability', 'a model has no hit points: it is a plain piece and does not break (the asset library plan, 6.6)'),
           ('state', 'a model is built as it is drawn: it has no broken state'),
           ('blasts', 'a model does not break, so it is built with no blasts'),
           ('breaksFurther', 'a model does not break'),
           ('partner', 'a model is a piece of its own, of no assembly'),
           ('tinted', 'a model is built in its own textures'))


class ModelEdits:
    def __init__(self, c, assets=None):
        self.c = c
        self.assets = assets
        self.placed = []            # the report's rows, one a placement
        self.uses = {}              # asset id -> [placement ids]
        self.layouts = {}           # variant key -> (geometry, layout)
        self.geometry = {}          # asset id -> geometry (asset_model's, of the captured revision)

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
                self.refuse(rec, where, 'durability-kind' if field == 'durability' else 'model-field',
                            '%s is not set on a model: %s' % (field, why))
                return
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
        key = made_model.variant_key(row['digest'], scale, mode, density)
        geo = self.geometry[aid]
        try:
            lay = made_model.layout(geo, scale, density, key)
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
        roles = piece_flags.model_roles(record)
        for k in range(n):
            lo, hi = lay['boxes'][k] if n > 1 else lay['box']
            gen = dict(g, build=dict(digest=row['digest'], cut=[k, n], placement=placement, roles=roles,
                                     collides=piece_flags.model_collides(record),
                                     box=[float(v) for j in range(3) for v in (lo[j], hi[j])]))
            name = out if n == 1 else '%s_part%d' % (out, k + 1)
            actors.append(short(name))
            extra = dict(piece=k + 1, member='added|' + out, whole=short(out)) if n > 1 else None
            self.c.add(dict(base, actor=name, generated=gen), where, parts, pose, extra=extra)
        made = self.c.copies[first:]
        if not made:
            return
        if n > 1:
            loc, rot, rounding = pose
            self.c.note('made-model-cut', '%s is made as %d meshes, each its own actor (one mesh holds at most %d vertices '
                        'and a lightmap %d texels a side)' % (short(out), n, made_model.MAX_VERTICES,
                                                              made_model.MAX_TEXELS), **where)
            self.c.entities.append(dict(kind='add', entity=out, id=rec.get('id'), template=donor['from']['actor'],
                                        actorClass=parts[0]['actorClass'], location=loc, rotation=rot,
                                        rotationRounding=tidy(rounding, 6), pieces=len(made)))
        slots = len(record['slots'])
        self.c.note('generated-model', "%s is the model %s (revision %d, %d triangles, %d material%s), made on a copy of "
                    "%s; it doesn't break, its collision %s, and the editor predicts nothing of its tiles: the cover "
                    'beside it is read off the built map' % (
                        short(out), aid, row['revision'], lay['counts']['triangles'], slots, '' if slots == 1 else 's',
                        short(donor['actor']), 'a hull round each of its parts' if mode != 'none' else 'none'), **where)
        if not any(w['code'] == 'model-quick-light' for w in self.c.notes):
            self.c.note('model-quick-light', 'a quick build lights each made piece evenly (a model too: KB-41); a baked '
                        'build gives it its own light and shadows')
        self.uses.setdefault(aid, []).append(placement)
        self.placed.append(dict(placement=placement, actor=short(out), asset=aid, named=g['model']['revision'],
                                revision=row['revision'], digest=row['digest'], scale=[tidy(v, 6) for v in scale],
                                key=made_model.key_digest(key)[:16], cuts=actors, donor=short(donor['actor']),
                                hint=donor['hint'], slots=slots, sections=slots,
                                mirrored=made_model.mirrors(scale), collision=mode))

    def box(self, generated):
        """The box a model's copy (the compiler's request, with its `build`) stands in, in its mesh's frame."""
        record = self.assets.model(generated['model']['asset'])['record']
        scale = asset_refs.scale_of(generated)
        key = made_model.variant_key(generated['build']['digest'], scale, record['collision']['mode'],
                                     float(record['light']['density']))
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


__all__ = ['ModelEdits', 'REFUSED']
