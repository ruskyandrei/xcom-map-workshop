"""A model and its wreck imported from one file (the asset library plan, 32.5's decision D26; stage B3): a .glb (or a
.gltf, made one by model_bundle) whose top-level objects named `<name>_wreck` or `<name>_destroyed` stand beside others
is imported as a pair, the whole model from the others and its wreck from those, the whole model's `breaks.wreck`
naming the wreck; or as one model, as any file is. The rule of which objects are the wreck is model_pair.py's, on the
one checked reader's scene; this module makes the store's records and writes. The page's import window
(asset_writes.check and import_upload, asset_exchange's reimport) and `mapmaker asset import --pair / --as-one` call it.

    check_pair(store, data, file_name, found_of)
                                    what the import's check says of a pair, or None: dict(default 'pair', objects
                                    {whole, wreck: [top-level names]}, ids {whole, wreck}, names, whole, wreck: each
                                    half's found rows (asset_writes.found_of))
    import_pair(store, data, name=None, tags=(), licence=None, credits=None, asset_id=None, wreck_id=None,
                file_name=None, extra=None, preview=False)
                                    the two models written together (AssetStore.commit_many: both or neither), the
                                    wreck first; the whole model breaks at DEFAULT_HIT_POINTS and leaves the wreck at
                                    its first revision, offset where its pivot or size differs (offset_between: none
                                    at the import, both taking the file's origin and size 1). A file that holds no
                                    pair is refused (422 code no-pair). Answers dict(kind, id, revision, digest,
                                    record, facts, pair: dict(wreck {id, name, revision, record, facts}, objects));
                                    `preview`: the same with nothing written.
    reimport_check(store, cache, aid, data, file_name, weigh)
                                    what a reimport of the model `aid` from a file holding a pair could update, or
                                    None (the model leaves no wreck of the library, or the file holds no pair):
                                    dict(default 'both', objects, wreck {id, name, revision, users}, whole: the
                                    preview of the whole half over `aid`, wreckPreview: the wreck half's over its
                                    wreck), each as asset_reimport.preview_of's
    reimport_both(store, aid, data, expected, file_name, wreck_expected=None, extra=None)
                                    both models' next revisions written together: `aid` from the whole half, keeping
                                    what was set on it and pointing at its wreck's new revision, and its wreck from
                                    the wreck half (asset_reimport.plan each), the wreck's revision held to
                                    `wreck_expected` where given. Answers dict(the whole's save answer, changes,
                                    wreck {id, revision, changes})
    offset_between(whole, wreck)    the wreckOffset that stands the wreck where the file puts it against the whole
                                    model, from their records' sizes and pivots; None where none is needed

What the user set on the whole model (its size, pivot, collision, light, flags, slots) is what a reimport keeps, as
for any model; the wreck keeps its own. A wreck that is the wreck of other models too is updated for them as well: the
preview names them.
"""
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_breaks  # noqa: E402
from projects import ProjectError, os_reason  # noqa: E402

paths.use('bake')
import model_file  # noqa: E402
import model_pair  # noqa: E402

CHOICES = ('pair', 'one')           # an import's: a model and its wreck, or one model of the whole file
REIMPORT_CHOICES = ('both', 'one')  # a reimport's: the model and its wreck, or this model alone from the whole file
WRECK_NAME = '%s wreck'             # the wreck's name, made from the whole model's


def _refused(error, what='This model can\'t be imported'):
    return ProjectError(422, '%s: %s' % (what, error), code=error.code, where=error.where, **error.numbers)


def split(data):
    """(model_pair.split's halves, or None; the reader's model of each half) of the file's bytes, the reader's refusal
    a ProjectError (422)."""
    try:
        halves = model_pair.split(data)
        if halves is None:
            return None, None
        models = {}
        for side in ('whole', 'wreck'):
            models[side] = model_file.read(halves[side])
            model_file.verify_pictures(models[side])
    except model_file.ModelError as error:
        raise _refused(error) from None
    return halves, models


def offset_between(whole, wreck):
    """The wreck offset (asset_breaks' wreckOffset) that puts a point of the file where the whole model has it, from
    each record's `size` and `pivot` (asset_model: game = file * 64 * size - pivot * size); None for none."""
    s_whole, s_wreck = float(whole.get('size', 1)), float(wreck.get('size', 1))
    p_whole = [float(v) for v in whole.get('pivot') or (0, 0, 0)]
    p_wreck = [float(v) for v in wreck.get('pivot') or (0, 0, 0)]
    move = [s_whole * (p_wreck[i] - p_whole[i]) for i in range(3)]
    size = s_whole / s_wreck
    out = {}
    if any(abs(v) > 1e-6 for v in move):
        out['move'] = [round(v, 4) for v in move]
    if abs(size - 1.0) > 1e-9:
        out['size'] = size
    return out or None


def _wreck_id(store, whole_id, name, wreck_id):
    if wreck_id is not None:
        return wreck_id
    if whole_id is not None:
        return '%s-wreck' % whole_id[:58]
    return store.new_id('model', WRECK_NAME % name)


def import_pair(store, data, name=None, tags=(), licence=None, credits=None, asset_id=None, wreck_id=None,
                file_name=None, extra=None, preview=False):
    """The whole model and its wreck from the file `data` (the module's notes)."""
    try:
        data = model_file.file_bytes(data)
    except model_file.ModelError as error:
        raise _refused(error) from None
    except OSError as error:
        raise ProjectError(404, f'The file can\'t be read: {os_reason(error)}.', code='missing') from None
    halves, models = split(data)
    if halves is None:
        raise ProjectError(422, 'This file holds no wreck beside its model: no top-level object named as one '
                           '(<name>_wreck or <name>_destroyed) beside others. Import it as one model.', code='no-pair')
    original = file_name or 'model.glb'
    whole = store.import_model(halves['whole'], name=name, tags=tags, licence=licence, credits=credits,
                               asset_id=asset_id, preview=True, file_name=original, model=models['whole'], extra=extra)
    wid = _wreck_id(store, asset_id, whole['record']['name'], wreck_id)
    if wid == whole['id']:
        raise ProjectError(400, 'The model and its wreck need two ids.', code='usage')
    wreck = store.import_model(halves['wreck'], name=(WRECK_NAME % whole['record']['name'])[:120], tags=tags,
                               licence=licence, credits=credits, asset_id=wid, preview=True, file_name=original,
                               model=models['wreck'])
    breaks = dict(hitPoints=asset_breaks.DEFAULT_HIT_POINTS, wreck=dict(asset=wid, revision=1))
    offset = offset_between(whole['record'], wreck['record'])
    if offset:
        breaks['wreckOffset'] = offset
    record = dict(whole['record'], breaks=breaks)
    pair = dict(objects=halves['objects'], wreck=dict(id=wid, name=wreck['record']['name'], record=wreck['record'],
                                                      facts=wreck['facts'], exists=wreck['exists']))
    if preview:
        return dict(kind='model', id=whole['id'], preview=True, exists=whole['exists'], record=record,
                    facts=whole['facts'], bytes=len(data), pair=pair)
    files = {'model.glb': halves['whole'], **((extra or {}).get('files') or {})}
    answer = store.commit_many([
        dict(kind='model', id=wid, record=wreck['record'], files={'model.glb': halves['wreck']}, expected=0,
             read=models['wreck']),
        dict(kind='model', id=whole['id'], record=record, files=files, expected=0, read=models['whole'])])
    saved_wreck, saved = answer['assets']
    pair['wreck'].update(revision=saved_wreck['revision'], record=store.load('model', wid))
    return dict(saved, record=store.load('model', whole['id']), facts=whole['facts'], pair=pair)


def check_pair(store, data, file_name, found_of):
    """What an import's check says of a pair (the module's notes), or None. `found_of(model, data, record)`: the found
    rows of a half (asset_writes.found_of)."""
    try:
        made = import_pair(store, data, file_name=file_name, preview=True)
    except ProjectError as error:
        if error.extra.get('code') == 'no-pair':
            return None
        return dict(default='one', refused=dict(code=error.extra.get('code'), message=error.message))
    halves, models = split(data)
    wreck = made['pair']['wreck']
    return dict(default='pair', objects=made['pair']['objects'], ids=dict(whole=made['id'], wreck=wreck['id']),
                names=dict(whole=made['record']['name'], wreck=wreck['name']),
                exists=dict(whole=made['exists'], wreck=wreck['exists']),
                whole=found_of(models['whole'], halves['whole'], made['record']),
                wreck=found_of(models['wreck'], halves['wreck'], wreck['record']))


def _wreck_here(store, aid):
    """(the model's record, its wreck's id, the wreck's record) where `aid` leaves a wreck the library holds; else
    (record, wreck id or None, None)."""
    record = store.load('model', aid)
    wid = asset_breaks.wreck_of(record)
    if not wid:
        return record, None, None
    try:
        return record, wid, store.load('model', wid)
    except ProjectError:
        return record, wid, None


def reimport_check(store, cache, aid, data, file_name=None, weigh=None):
    """What a reimport from a file holding a pair could update (the module's notes), or None."""
    import asset_reimport
    record, wid, wreck = _wreck_here(store, aid)
    if wreck is None:
        return None
    halves, models = split(data)
    if halves is None:
        return None
    users = [u['id'] for u in asset_breaks.wreck_users(store, wid) if u['id'] != aid]
    return dict(default='both', objects=halves['objects'],
                wreck=dict(id=wid, name=wreck.get('name'), revision=wreck['revision'], users=users),
                whole=asset_reimport.preview_of(store, cache, aid, halves['whole'], weigh, file_name=file_name,
                                                model=models['whole']),
                wreckPreview=asset_reimport.preview_of(store, cache, wid, halves['wreck'], weigh, file_name=file_name,
                                                       model=models['wreck']))


def reimport_both(store, aid, data, expected, file_name=None, wreck_expected=None, extra=None):
    """The model `aid` and its wreck taken again from the halves of `data` (the module's notes)."""
    import asset_reimport
    try:
        data = model_file.file_bytes(data)
    except model_file.ModelError as error:
        raise _refused(error) from None
    halves, models = split(data)
    if halves is None:
        raise ProjectError(422, 'This file holds no wreck beside its model: reimport it as one model.', code='no-pair')
    record, files, _ = store.capture('model', aid)
    if record['revision'] != expected:
        raise ProjectError(409, f'This model was saved elsewhere since (revision {record["revision"]}).',
                           revision=record['revision'], code='conflict')
    wid = asset_breaks.wreck_of(record)
    if not wid:
        raise ProjectError(422, 'This model leaves no wreck: reimport it as one model, or import the file as a model '
                           'and its wreck.', code='no-wreck')
    try:
        wrec, wfiles, _ = store.capture('model', wid)
    except ProjectError:
        raise ProjectError(422, f'Its wreck {wid} is not in the library: reimport it as one model, or import the file '
                           'as a model and its wreck.', code='wreck-missing', wreck=wid) from None
    if wreck_expected is not None and wrec['revision'] != wreck_expected:
        raise ProjectError(409, f'Its wreck {wid} was saved elsewhere since (revision {wrec["revision"]}).',
                           revision=wrec['revision'], code='conflict', wreck=wid)
    original = ''.join(c for c in str(file_name or 'model.glb') if ord(c) >= 32)[:255] or 'model.glb'

    def old(f):
        try:
            return model_file.read(f['model.glb'])
        except model_file.ModelError:
            return None
    saved_wreck, said_wreck = asset_reimport.plan(wrec, old(wfiles), models['wreck'], original, None)
    saved, said = asset_reimport.plan(record, old(files), models['whole'], original, (extra or {}).get('sources'))
    saved['breaks'] = dict(saved['breaks'], wreck=dict(asset=wid, revision=wrec['revision'] + 1))
    answer = store.commit_many([
        dict(kind='model', id=wid, record=saved_wreck, files={'model.glb': halves['wreck']},
             expected=wrec['revision'], read=models['wreck']),
        dict(kind='model', id=aid, record=saved, files={'model.glb': halves['whole'], **((extra or {}).get('files') or {})},
             expected=expected, read=models['whole'])])
    done_wreck, done = answer['assets']
    return dict(done, changes=said, wreck=dict(id=wid, revision=done_wreck['revision'], changes=said_wreck),
                objects=halves['objects'])


__all__ = ['CHOICES', 'REIMPORT_CHOICES', 'WRECK_NAME', 'check_pair', 'import_pair', 'offset_between', 'reimport_both',
           'reimport_check', 'split']
