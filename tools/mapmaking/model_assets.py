"""The workspace's models as the map maker's generators, change lists and checks read them (the asset library plan,
22.3 and 22.5): a placed model's request made and checked by the compiler's own rule (asset_refs.model_problem), its
asset found in the workspace's store (`mapmaker asset list` lists the same), and its box from the asset's geometry.

    assets = Assets.of(ws)                       # the workspace's assets folder and cache, as its server reads them
    g = assets.request('market-stall', [1, 1, 1])  # a model's `generated`, at the asset's current revision
    assets.box(g)                                # [x0, x1, y0, y1, z0, z1] about its pivot, at its scale, or None
    assets.hint(scene)                           # (from, component): the copy a record names as its donor's hint

The donor is the compiler's choice at each compile (model_donor.choose on the map being built); a record's `from` is
only a hint, so the hint here is the same rule's choice on the map the generator runs on. Nothing here writes.
"""
from pathlib import Path

import paths
paths.use('viewer', 'bake', 'editor')

import asset_refs  # noqa: E402
import game_scene  # noqa: E402


class Assets:
    """The models of one assets folder (`root`), their geometry kept under `cache` (the workspace's)."""

    def __init__(self, root, cache=None):
        self.root, self.cache = root, cache
        self._store = None
        self._models = {}       # asset id -> dict(record, digest, facts, geometry) or the ValueError it gave

    @classmethod
    def of(cls, ws):
        settings = ws.settings()
        return cls(settings['assets'], settings.get('cache'))

    @property
    def store(self):
        if self._store is None:
            import asset_store
            self._store = asset_store.AssetStore(self.root)
        return self._store

    def ids(self):
        """The ids of the models the folder holds in a state a Build takes."""
        try:
            return [r['id'] for r in self.store.list('model') if r.get('state') == 'ok']
        except OSError:
            return []

    def model(self, asset_id):
        """dict(record, digest, facts (asset_model.facts: its box, size, tiles, triangles, slots), geometry) of the
        folder's model, read once, all four of one capture (the store's: one revision's record and bytes, read under
        its lock, and their digest); ValueError naming the ids the folder holds where it has no such model or can't
        read it."""
        if asset_id not in self._models:
            self._models[asset_id] = self._read(asset_id)
        got = self._models[asset_id]
        if isinstance(got, ValueError):
            raise got
        return got

    def _read(self, asset_id):
        from projects import ProjectError
        import asset_model
        problem = asset_refs.id_problem(asset_id)
        if problem:
            return ValueError(problem[1])
        try:
            record, files, digest = self.store.capture('model', asset_id)
            geo, _ = asset_model.cached(self.cache, digest, record, files['model.glb'])
        except ProjectError as error:
            if error.extra.get('code') == 'missing':
                held = self.ids()
                return ValueError('the workspace has no model %s (%s): mapmaker asset import <file.glb> brings one in' % (
                    asset_id, 'its models: %s' % ', '.join(held) if held else 'it has no model yet'))
            return ValueError('the workspace\'s model %s can\'t be read: %s' % (asset_id, error.message))
        except (OSError, KeyError, ValueError) as error:
            return ValueError('the workspace\'s model %s can\'t be read: %s' % (asset_id, error))
        return dict(record=record, digest=digest, facts=asset_model.facts(geo), geometry=geo)

    def look(self, asset_id):
        """A saved look of the folder (mapmaker asset list --type look; mapmaker asset new look keeps one) for a
        generator's d.wall and p.wall: the wall is made in its base look, then given the look (its size, place, gaps
        and break pattern its own; what does not fit said by mapmaker generate). ValueError naming the folder's looks
        where it has no such look."""
        import look_commands
        return look_commands.saved(self.store, asset_id)

    def geometry(self, asset_id):
        """The folder's model's geometry (asset_model.cached, its collision with it), or ValueError as model's: made
        with its record from the same capture (a second capture could be a revision saved since, and the cache would
        keep this record's geometry under that revision's digest)."""
        return self.model(asset_id)['geometry']

    def request(self, asset_id, scale=None, revision=None):
        """A placed model's `generated` naming the asset at `revision` (default: its current one), checked by the
        compiler's rule and against the folder: ValueError with the reason."""
        g = {'kind': 'model', 'version': 1, 'model': {'asset': asset_id, 'revision': revision}}
        if scale is not None:
            g['scale'] = [float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v for v in scale] \
                if isinstance(scale, (list, tuple)) else scale
        if revision is None:
            problem = asset_refs.id_problem(asset_id)
            if problem:
                raise ValueError(problem[1])
            g['model']['revision'] = self.model(asset_id)['record']['revision']
        problem = asset_refs.model_problem(g)
        if problem:
            raise ValueError(problem[1])
        self.model(asset_id)
        return g

    def built_broken(self, generated):
        """What a placement of the model `generated` names is built as when built broken (its `state` 'destroyed',
        stage B3): dict(wreck: its wreck's id or None (it leaves nothing), offset: model_wrecks.offset_of's or None), or
        ValueError where it can't be (its asset stays whole, or can't be read)."""
        import model_wrecks
        record = self.model(generated['model']['asset'])['record']
        b = record.get('breaks')
        if not isinstance(b, dict):
            raise ValueError('its model %s stays whole in battle, so it has no broken state to start in: set how it '
                             'breaks first (mapmaker asset set %s --breaks nothing or --breaks wreck=<id>)'
                             % (record.get('id') or generated['model']['asset'], generated['model']['asset']))
        w = (b.get('wreck') or {}).get('asset')
        return dict(wreck=w, offset=model_wrecks.offset_of(b))

    def box(self, generated):
        """The model's box about its pivot at its request's scale, [x0, x1, y0, y1, z0, z1] (the map maker's order), or
        None where the folder can't give it."""
        if asset_refs.model_problem(generated):
            return None
        try:
            b = self.model(generated['model']['asset'])['facts']['box']
        except ValueError:
            return None
        s = asset_refs.scale_of(generated)
        out = []
        for k in range(3):
            a, c = b[k] * s[k], b[k + 3] * s[k]
            out += [min(a, c), max(a, c)]
        return out

    @staticmethod
    def hint(scene):
        """(the record's `from`, its component) of the piece the compiler would copy a model on in `scene`'s map
        (model_donor.choose), or ValueError saying what the map lacks."""
        import model_donor
        objects = [dict(o, sourcePackage=o.get('sourcePackage', scene.map), layer=o.get('layer', 'base'))
                   for o in scene.s.get('objects') or []]
        donor = model_donor.choose(objects, scene.map)
        if donor is None:
            raise ValueError(model_donor.none_words(scene.map))
        return donor['from'], donor.get('component') or game_scene.short(donor['actor'])


def compile_with(ws, document, folder, compile):
    """`compile(assets)` given the models `document` names captured from the workspace's assets into `folder`, as a
    Build captures them (asset_pins.capture), so the map maker's compile reads the workspace's models; None when it
    names none. `folder` None: a scratch folder of the workspace's, gone after."""
    import asset_pins
    if not asset_pins.references(document):
        return compile(None)
    assets = Assets.of(ws)
    if folder is not None:
        pins = asset_pins.capture(assets.store, document, folder)
        pins.cache = assets.cache
        return compile(pins)
    import tempfile
    ws.state.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ws.state, prefix='compile-assets-') as scratch:
        pins = asset_pins.capture(assets.store, document, Path(scratch) / 'assets')
        pins.cache = assets.cache
        return compile(pins)


__all__ = ['Assets', 'compile_with']


def broken_problem(assets, generated):
    """Why a placement of `generated` can't be built broken (a model whose asset stays whole, or that can't be read),
    or None."""
    if assets is None:
        return 'a model built broken is checked against the workspace\'s assets, and none are at hand'
    try:
        assets.built_broken(generated)
    except ValueError as error:
        return str(error)
    return None
