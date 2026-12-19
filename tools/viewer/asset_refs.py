"""References to the user's assets and to the game's materials, and the two scales a model has (the asset library
plan, sections 3 and 7.1): the one rule the store, the compiler, the prefabs' check and the page hold them to.

A reference names a thing of the library in one of two forms, the field it sits in saying the kind:

    {"asset": "<id>", "revision": n}    one of the user's assets (a model, a material), at the revision last seen
                                        when the reference was saved: an id is a folder's name, so it is 1 to 64
                                        lower-case letters, digits and hyphens, starting and ending with a letter or
                                        a digit, and never a name Windows keeps for a device (con, nul, com1...)
    {"game": "Package.Group.Name"}      one of the game's own materials, by its path: two to four names joined by
                                        dots, the package's first, each of letters, digits, _ and - (the game's
                                        names hold hyphens: Brick_LightGrey-Dirty_BLEND, F-650)

A model's field (`generated.model`) takes the first form alone: a model is always the user's. A material's takes
either. Nothing else is in a reference: a client cannot hand the Build a resolved path, a package index or a file.

The scales, kept apart by name:

    size    the asset's (asset.json's `size`): one positive number, 0.01 to 100 (1 to start), for a model exported in
            the wrong unit; every placement follows it
    scale   a placement's (`generated.scale`): three finite numbers, each 0.01 to 100 in size, a negative one
            mirroring that axis; identity when absent

A placed model (a made piece of kind `model`, section 7.1) is the request

    {"kind": "model", "version": 1, "model": {"asset": "<id>", "revision": n}, "scale": [sx, sy, sz]}

`scale` optional (identity), and nothing else: where its asset's files are, the package it is written into and how
the compiler cuts it are the Build's own, never a client's (model_problem).

Each check gives None, or (code, words) with the words a user reads. The page's twin is web/asset_refs.js; the cases
both pass are tests/asset_ref_cases.json, and a model's request's tests/model_record_cases.json (which the compiler,
the prefabs' check and the Build's check read too).
"""
import math
import re

ASSET_ID = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?')
# Windows refuses these as a file's or a folder's name, whatever the case
DEVICES = frozenset(['con', 'prn', 'aux', 'nul', *('com%d' % k for k in range(10)), *('lpt%d' % k for k in range(10))])
GAME_PATH = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_\-]{0,79}(?:\.[A-Za-z0-9_][A-Za-z0-9_\-]{0,119}){1,3}')
REVISION_MAX = 10 ** 9
SCALE_LOW, SCALE_HIGH = 0.01, 100.0
FIELDS = ('model', 'material')


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def id_problem(value):
    """Whether `value` can be an asset's id: None, or (code, words)."""
    if not isinstance(value, str) or not ASSET_ID.fullmatch(value):
        return ('asset-id', 'an asset\'s id is 1 to 64 lower-case letters, digits and hyphens, starting and ending with '
                            'a letter or a digit')
    if value in DEVICES:
        return ('asset-id', 'an asset\'s id can\'t be %s, a name Windows keeps for a device' % value)
    return None


def reference_problem(value, field='material'):
    """Whether `value` is a reference a `field` ('model' or 'material') may hold: None, or (code, words)."""
    if field not in FIELDS:
        raise ValueError('no reference field %r' % (field,))
    if not isinstance(value, dict):
        return ('reference', 'a reference is {"asset": id, "revision": n}%s' % (
            '' if field == 'model' else ' or {"game": "Package.Group.Name"}'))
    if set(value) == {'asset', 'revision'}:
        problem = id_problem(value['asset'])
        if problem:
            return problem
        revision = value['revision']
        if not isinstance(revision, int) or isinstance(revision, bool) or not 1 <= revision <= REVISION_MAX:
            return ('asset-revision', 'an asset\'s revision is a whole number from 1 to %d' % REVISION_MAX)
        return None
    if set(value) == {'game'}:
        if field == 'model':
            return ('reference', 'a model is one of your assets: {"asset": id, "revision": n}')
        path = value['game']
        if not isinstance(path, str) or len(path) > 256 or not GAME_PATH.fullmatch(path):
            return ('game-path', 'a game material is named by its path, Package.Group.Name: two to four names of '
                                 'letters, digits, _ and -, joined by dots')
        return None
    return ('reference', 'a reference is {"asset": id, "revision": n}%s, and nothing else' % (
        '' if field == 'model' else ' or {"game": "Package.Group.Name"}'))


def size_problem(value):
    """Whether `value` is an asset's size: None, or (code, words)."""
    if not _number(value) or not SCALE_LOW <= value <= SCALE_HIGH:
        return ('size', 'an asset\'s size is one number from %g to %g' % (SCALE_LOW, SCALE_HIGH))
    return None


def scale_problem(value):
    """Whether `value` is a placement's scale: None, or (code, words)."""
    if not isinstance(value, list) or len(value) != 3 or not all(_number(v) for v in value):
        return ('scale', 'a placement\'s scale is three numbers')
    if not all(SCALE_LOW <= abs(v) <= SCALE_HIGH for v in value):
        return ('scale', 'each of a placement\'s scale factors is %g to %g in size (a negative one mirrors)'
                % (SCALE_LOW, SCALE_HIGH))
    return None


MODEL_VERSIONS = (1,)
MODEL_KEYS = ('kind', 'version', 'model', 'scale')


def model_problem(g):
    """Whether `g` is a placed model's request (a made piece's `generated` of kind `model`, the module's notes): None,
    or (code, words). The compiler, the prefabs' check, the Build's check and the page (asset_refs.js modelProblem)
    all ask this, on tests/model_record_cases.json."""
    if not isinstance(g, dict) or g.get('kind') != 'model':
        return ('model-record', 'a model\'s request is {"kind": "model", "version": 1, "model": {"asset": id, '
                                '"revision": n}, "scale"?: [x, y, z]}')
    version = g.get('version')
    if isinstance(version, bool) or not isinstance(version, int) or version not in MODEL_VERSIONS:
        return ('model-version', 'a model\'s request is version %s (it has %r): a newer editor made it'
                % (' or '.join(map(str, MODEL_VERSIONS)), version))
    extra = sorted(str(k) for k in set(g) - set(MODEL_KEYS))
    if extra:
        return ('model-field', 'a model\'s request holds its kind, version, model and scale only, not %s: where its '
                               'files are and how it is cut are the Build\'s own' % ', '.join(extra))
    if 'model' not in g:
        return ('reference', 'a model\'s request names its asset: {"asset": id, "revision": n}')
    problem = reference_problem(g['model'], 'model')
    if problem:
        return problem
    if 'scale' in g:
        return scale_problem(g['scale'])
    return None


def scale_of(g):
    """A model's request's scale as three floats (identity when it has none)."""
    return [float(v) for v in g.get('scale', [1.0, 1.0, 1.0])]


__all__ = ['ASSET_ID', 'DEVICES', 'GAME_PATH', 'REVISION_MAX', 'SCALE_LOW', 'SCALE_HIGH', 'MODEL_VERSIONS', 'MODEL_KEYS',
           'id_problem', 'reference_problem', 'size_problem', 'scale_problem', 'model_problem', 'scale_of']
