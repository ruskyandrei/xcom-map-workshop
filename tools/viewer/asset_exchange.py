"""Passing the user's assets on (the asset library plan, section 5 and 4.2): a model reimported from a new file, a model
or a prefab with its models exported as a bundle (asset_bundles.py), and a bundle imported, every one of its assets
judged against the library first and the whole written together or not at all (AssetStore.commit_many). viewer.py
handle_assets asks this module first for its addresses; a write is behind the server's same-origin check.

    GET  /assets/models/<id>/reimport.json?upload=<token>
                                    what a new file (an upload, asset_writes.receive's) would change of the model
                                    (asset_reimport.preview_of); a file the reader refuses: {ok: false, refused}, the
                                    upload let go. Nothing is written. A model that leaves a wreck, from a file holding
                                    a wreck beside its model, adds `pair` (asset_pairs.reimport_check: both halves'
                                    previews, the wreck's other users)
    POST /assets/models/<id>/reimport {upload, expectedRevision, both?, wreckRevision?}
                                    the model's next revision from the new file (AssetStore.reimport); with `both`, the
                                    model from the file's whole half and its wreck from its wreck half, together
                                    (asset_pairs.reimport_both); the upload let go
    POST /assets/packs/preview {selected}  saved assets and all dependencies, ZIP bytes and review stamp
    POST /assets/packs/export {selected, stamp, name}  the reviewed pack, or a 409 if its bytes changed
    GET  /assets/bundles/model/<id>.json, /assets/bundles/material/<id>.json, /assets/bundles/look/<id>.json,
         /assets/bundles/prefab/<id>.json?models=0|1
                                    what an export would hold (asset_bundles.summary), and what it leaves out (a model's
                                    carries the materials from pictures its slots are bound to, a prefab's those its zones
                                    and its models' slots name, a saved look's those its zones name)
    GET  /assets/bundles/model/<id>.zip, /assets/bundles/material/<id>.zip, /assets/bundles/look/<id>.zip,
         /assets/bundles/prefab/<id>.zip?models=0|1
                                    the bundle (application/zip)
    GET  /assets/bundles/<upload>.json
                                    a bundle sent (POST /assets/uploads?bundle=import) checked whole and judged against the
                                    library (`plan`); a refused one: {ok: false, refused}, the upload let go
    POST /assets/bundles/<upload>/import {choices, seen}
                                    the bundle written as it was judged: each model and the prefab as the check said, a
                                    conflict as `choices` answers it (keep: both, the incoming one under a new id and every
                                    reference to it in the bundle's prefab remapped; replace: its next revision), all
                                    together or none; the upload let go once it is written. `seen` (seen_of) holds each
                                    row's state and the revision and content digest of the asset it was judged against:
                                    a library that differs from it now, or that changes between this plan and the
                                    write, is a 409 `changed` with the plan as it is

A bundle's model is added (its id is free here), the same (this library holds it, by content digest: nothing written),
reused (this library holds the same content under another id: the prefab's references are pointed there, nothing
written) or in conflict (its id holds another model here). Nothing is ever replaced because a revision number is larger.
A material made from pictures is judged the same way (the plan's `materials`), and written first: the slots of the
bundle's models (wrecks too) bound to it and the zones of its prefab that name it are pointed where it ends up (its
new id on keep both, its next revision on replace, the library's own where it is the same or reused).

A model's content is judged with each slot's material from pictures read as that material's content (the bundle's
where it carries it, else the library's), as the library's own models are: one bound here to a material of other
pictures is not the same, nor reused, whatever ids and revisions the two libraries give the material (KB-164). And an
import never relies on an asset it may change: a library asset whose id comes in with other content (a choice may
replace it), one naming a material from pictures that may be replaced so, and one leaving such a model as its wreck, is
never taken as the same or reused (KB-165): the incoming asset is then added, or a conflict of its own.

A saved look is judged the same way, by its content with the materials it names read as their content. All the looks
are written together with those materials (commit_many's `look`). Their zones point where each material ends up.
Nothing names a look, so one the library holds under another id is reused and nothing is written.

A model that breaks and leaves another as its wreck (asset_breaks.py) is judged with its wreck beside it: the wreck a
row of its own, judged as any model, and the model judged by its own content with its wreck reference read as the
wreck's content (asset_breaks.judged_digest), so it is the same as a model here only where both are; written, its
reference points at where the wreck ends up (the same id, the one reused, or the new id it is kept as). A wreck the
bundle names without carrying it is a `missing` row: one this library holds of that id is taken at its revision, else
the model breaks leaving nothing until it is imported.
"""
import contextlib
import copy
import sys
import time
import uuid
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_bundles  # noqa: E402
import asset_pins  # noqa: E402
import asset_store  # noqa: E402
import asset_writes  # noqa: E402
import editor_log  # noqa: E402
from projects import ProjectError  # noqa: E402

paths.use('bake')
import model_file  # noqa: E402

IMPORT_BYTES = asset_writes.IMPORT_BYTES     # a bundle sent to be imported (POST /assets/uploads?bundle=import)
CHOICES = ('keep', 'replace')


class Zip:
    """A route's answer that is a bundle's bytes, with the name it is saved as."""

    def __init__(self, data, name):
        self.data, self.name = data, name


def _log(do, kind, aid, **fields):
    editor_log.write('asset', do=do, assetKind=kind, id=aid, **{k: v for k, v in fields.items() if v is not None})


def _upload_data(store, token):
    path, meta = asset_writes._staged(store, token)
    return path, meta


# ---------------------------------------------------------------- reimport

def reimport_preview(store, cache, aid, token, weigh=None):
    """What the upload `token` would change of the model `aid` (the module's notes)."""
    path, meta = _upload_data(store, token)
    began = time.perf_counter()
    try:
        data = path.read_bytes()
        model = model_file.read(data)
        model_file.verify_pictures(model)
    except model_file.ModelError as error:
        asset_writes.discard(store, token, why=None)
        editor_log.write('job', job='asset reimport', state='failed', upload=token, code=error.code,
                         seconds=round(time.perf_counter() - began, 2))
        return dict(upload=token, id=aid, fileName=meta.get('fileName'), ok=False, refused=asset_writes._refusal(error))
    import asset_pairs
    import asset_reimport
    out = asset_reimport.preview_of(store, cache, aid, data, weigh, file_name=meta.get('fileName'), model=model)
    pair = asset_pairs.reimport_check(store, cache, aid, data, meta.get('fileName'), weigh)     # (stage B3)
    if pair:
        out['pair'] = pair
    editor_log.write('job', job='asset reimport', state='checked', upload=token, id=aid,
                     seconds=round(time.perf_counter() - began, 2))
    return dict(out, upload=token, fileName=meta.get('fileName'), ok=True)


def reimport(store, aid, body):
    """The model `aid` taken again from the upload the body names, at the revision the preview showed."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {upload, expectedRevision}.')
    expected = body.get('expectedRevision')
    if isinstance(expected, bool) or not isinstance(expected, int) or expected < 1:
        raise ProjectError(400, 'Send expectedRevision: the revision the preview was made over.')
    both = body.get('both', False)
    wreck_expected = body.get('wreckRevision')
    if not isinstance(both, bool) or (wreck_expected is not None and (isinstance(wreck_expected, bool)
                                                                      or not isinstance(wreck_expected, int))):
        raise ProjectError(400, 'both is true or false, and wreckRevision a revision.')
    path, meta = _upload_data(store, body.get('upload'))
    try:
        if both:
            import asset_pairs
            answer = asset_pairs.reimport_both(store, aid, path.read_bytes(), expected, file_name=meta.get('fileName'),
                                               wreck_expected=wreck_expected)
        else:
            answer = store.reimport(aid, path.read_bytes(), expected, file_name=meta.get('fileName'))
    except OSError as error:
        raise ProjectError(500, 'The file waiting to be imported can\'t be read: %s.' % error) from None
    finally:
        asset_writes.discard(store, body.get('upload'), why=None)
    if both:
        _log('reimport', 'model', answer['wreck']['id'], revision=answer['wreck']['revision'], wreckOf=aid,
             file=meta.get('fileName'))
    _log('reimport', 'model', aid, revision=answer['revision'], file=meta.get('fileName'), bytes=meta.get('bytes'))
    return dict(answer, kind='model', id=aid)


# ---------------------------------------------------------------- export

def _export(store, prefab_store, parts, query):
    kind, name = parts[1], parts[2]
    with_models = (query.get('models') or ['1'])[0] != '0'
    if kind in ('model', 'material', 'look') and name.endswith(('.json', '.zip')):
        aid = name[:-4] if name.endswith('.zip') else name[:-5]
        data, manifest = {'model': asset_bundles.of_model, 'material': asset_bundles.of_material,
                          'look': asset_bundles.of_look}[kind](store, aid)
        label = next(r['name'] for r in manifest['contents'] if (r['kind'], r['id']) == (kind, aid))
    elif kind == 'prefab' and name.endswith(('.json', '.zip')) and prefab_store is not None:
        pid = name[:-4] if name.endswith('.zip') else name[:-5]
        prefab_store.check_id(pid)
        data, manifest = asset_bundles.of_prefab(prefab_store, store, pid, with_models)
        label = manifest['contents'][-1]['name']
    else:
        raise ProjectError(404, 'No such bundle address.')
    if name.endswith('.zip'):
        _log('export', kind, name[:-4], bytes=len(data), models=sum(1 for c in manifest['contents'] if c['kind'] == 'model'),
             missing=len(manifest['missing']) or None)
        return Zip(data, '%s.zip' % file_word(label))
    return dict(asset_bundles.summary(manifest), kind=kind, id=name[:-5], name=label, file='%s.zip' % file_word(label),
                zipBytes=len(data), withModels=with_models)


def file_word(name):
    """A bundle's file name made from what it carries: letters, digits, spaces, hyphens and underscores."""
    text = ''.join(c if c.isalnum() or c in ' -_' else ' ' for c in str(name)).strip()
    return ' '.join(text.split())[:80] or 'bundle'


# ---------------------------------------------------------------- what a library holds

def _library(store, kind='model', materials=None):
    """{id: dict(state, revision, name, digest, judged, ...)} of the library's models (materials, looks), and {judged
    digest: [ids]} of those that read, in id order. What an import judges an asset by (`judged`): a material its
    content digest; a model its content with each slot's material from pictures read as that material's content
    (`materials`, the library's material rows) and its wreck's reference as the wreck's (_model_judged); a look its
    content with each material it names read the same way. A model's row adds `drawn` (its own judged content, its
    wreck's reference read as the wreck's bare content: what a model leaving it as its wreck is judged by), `named` (the
    materials from pictures its slots name) and `wreck`; a look's, `named`."""
    import asset_breaks
    import saved_looks
    here, records = {}, {}
    for row in store.list(kind):
        aid = row['id']
        if row.get('state') != 'ok':
            here[aid] = dict(state=row.get('state'), revision=row.get('revision'), name=row.get('name'))
            continue
        try:
            record = store.load(kind, aid)
        except ProjectError as error:
            here[aid] = dict(state='unreadable', name=row.get('name'), error=error.message)
            continue
        digest = asset_store.content_digest(kind, record, _file_digests(record))
        here[aid] = dict(state='ok', revision=record['revision'], name=record['name'], digest=digest)
        records[aid] = record
    held = _held(materials or {})
    for aid, record in records.items():
        if kind == 'model':
            w = asset_breaks.wreck_of(record)
            here[aid].update(named=_named_by_slots(record), wreck=w,
                             drawn=_model_judged(record, _file_digests(record), held, (here.get(w) or {}).get('digest')))
        elif kind == 'look':
            here[aid].update(named=set(saved_looks.assets_of(record.get('choices'))), judged=_look_judged(record, held))
        else:
            here[aid]['judged'] = here[aid]['digest']
    for aid, record in records.items():
        if kind == 'model':
            w = here[aid]['wreck']
            here[aid]['judged'] = _model_judged(record, _file_digests(record), held, (here.get(w) or {}).get('drawn')) \
                if w else here[aid]['drawn']
    by_digest = {}
    for aid in sorted(records):
        by_digest.setdefault(here[aid]['judged'], []).append(aid)
    return here, by_digest


def _file_digests(record):
    return {n: e['sha256'] for n, e in (record.get('files') or {}).items()}


def _held(rows):
    """The content digest of a material of the library's `rows` by its id, or None where it holds none that reads."""
    return lambda aid: (rows.get(aid) or {}).get('digest') if (rows.get(aid) or {}).get('state') == 'ok' else None


def _named_by_slots(record):
    """The materials from pictures a model record's slots name, by id."""
    return {s['material']['asset'] for s in record.get('slots') or []
            if isinstance(s, dict) and isinstance(s.get('material'), dict) and 'asset' in s['material']}


def _material_identity(ref, material_of):
    """An unresolved binding follows its own id when the missing pictures are eventually imported."""
    digest = material_of(ref['asset'])
    return dict(content=digest) if digest else dict(missing=ref['asset'])


def _model_judged(record, file_digests, material_of, wreck_digest=None):
    """The digest an import judges a model by: its content (asset_store.content_digest) with each slot's material
    from pictures read as that material's content (`material_of(id)`: its content digest, None where none is held)
    and its wreck's reference as the wreck's (asset_breaks.judged_digest, `wreck_digest`), so it is the same as a model
    here only if it is drawn with the same pictures and leaves the same wreck, whatever ids and revisions each library
    gives them (KB-164). A model bound to no such material and leaving none: its content digest."""
    import asset_breaks
    judged = dict(record, slots=[
        dict(s, material=_material_identity(s['material'], material_of))
        if isinstance(s, dict) and isinstance(s.get('material'), dict) and 'asset' in s['material'] else s
        for s in record.get('slots') or []])
    return asset_breaks.judged_digest(judged, file_digests, wreck_digest)


def _look_judged(record, material_of):
    """A saved look's digest as an import judges it: each material from pictures its choices name read as that
    material's content (`material_of` as _model_judged's)."""
    judged = _with_materials(record, lambda ref: _material_identity(ref, material_of))
    return asset_store.content_digest('look', judged, {})


def _with_materials(record, change):
    """A copy of a look's record with each material from pictures its choices name ({material: {asset, revision}})
    given as `change(ref)` makes it."""
    out = copy.deepcopy(record)

    def walk(value):
        if isinstance(value, dict):
            m = value.get('material')
            if isinstance(m, dict) and 'asset' in m:
                value['material'] = change(m)
            for v in value.values():
                walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)
    walk(out.get('choices'))
    return out


def _bundle_digests(m):
    return {n: asset_bundles._sha(b) for n, b in m['files'].items()}


def _incoming_materials(checked, materials_here):
    """material_of for a bundle's assets: a material from pictures it carries read as the bundle's content, one it
    names without carrying it as the library's (which it takes), else None."""
    carried = {m['id']: m['digest'] for m in checked.get('materials') or []}
    held = _held(materials_here)
    return lambda aid: carried[aid] if aid in carried else held(aid)


def _risky_materials(checked, materials_here):
    """The library's materials from pictures whose id a bundle brings with other content: a choice may replace each."""
    return {m['id'] for m in checked.get('materials') or []
            if m['id'] in materials_here and materials_here[m['id']].get('digest') != m['digest']}


def _relied_on(judged, by_digest, risky):
    """The first asset of the library holding `judged` content (by_digest's ids) that the import can't change, or
    None."""
    return next((aid for aid in by_digest.get(judged, ()) if aid not in risky), None)


def _risky(here, incoming, risky_materials=frozenset()):
    """The ids of the library's assets (`here`, _library's rows) an import of `incoming` ({id: judged digest}) may
    change, which it never relies on as the same or reused (KB-165): one whose id comes in with other content (its
    choice may replace it), one naming a material from pictures that may change so (`risky_materials`), and one
    leaving such a model as its wreck."""
    out = {aid for aid, judged in incoming.items() if aid in here and here[aid].get('judged') != judged}
    out |= {aid for aid, row in here.items() if row.get('named', set()) & set(risky_materials)}
    grown = True
    while grown:
        more = {aid for aid, row in here.items() if aid not in out and row.get('wreck') in out}
        out |= more
        grown = bool(more)
    return out


def uses_of(ids, prefab_store=None, project_store=None, kind='model', store=None):
    """{id: dict(prefabs: [{id, name, placements}], projects: [{id, name, placements}])} of the saved prefabs and
    projects (maps) that use each of the models `ids` (or, kind 'material', the materials from pictures `ids`):
    what a replace of one changes beyond what is open. `placements` counts the pieces using it, each once: a placement
    of the model, or of a model leaving it as its wreck; for a material, a made piece whose zones name it and a
    placement of a model whose slots, or whose wreck's slots, are bound to it (KB-180). The models' records are the
    library's (`store`; None: placements of the model itself and zones only). A material's `models` gives the same
    set of model ids to the page for the open document, including wrecks it has never needed to draw (KB-207)."""
    out = {i: dict(prefabs=[], projects=[]) for i in ids}
    if not ids:
        return out
    through = _users_of(ids, kind, store)
    if kind == 'material':
        for aid in ids:
            out[aid]['models'] = sorted(through[aid])
    for documents, key in ((prefab_store, 'prefabs'), (project_store, 'projects')):
        if documents is None:
            continue
        try:
            rows = documents.list()
        except (ProjectError, OSError):
            continue
        for row in rows:
            if row.get('error') or not row.get('id'):
                continue
            try:
                document = documents.load(row['id'])
            except (ProjectError, OSError, ValueError):
                continue
            records = list(document.get('pieces') or []) + list(document.get('added') or [])
            for aid in ids:
                n = sum(1 for r in records if _model_of(r) in through[aid] or (kind == 'material' and aid in _materials_of(r)))
                if n:
                    out[aid][key].append(dict(id=row['id'], name=document.get('name'), placements=n))
    return out


def _users_of(ids, kind, store):
    """users_among of the library's model records (`store`'s, those it can read)."""
    records = {}
    if store is not None:
        for row in store.list('model'):
            if row.get('state') == 'ok':
                try:
                    records[row['id']] = store.load('model', row['id'])
                except ProjectError:
                    pass
    return users_among(ids, kind, records)


def users_among(ids, kind, records):
    """{id: the models whose placement uses it} among `records` ({model id: record}): a model itself and the models
    leaving it as their wreck; a material, the models whose slots, or whose wreck's slots, are bound to it. The page
    counts what is open by the same rule for a model (asset_breaks_rules.js usesOf: break_cases.json `uses`)."""
    import asset_breaks
    out = {}
    for aid in ids:
        if kind == 'material':
            bound = {m for m, r in records.items() if aid in _named_by_slots(r)}
            out[aid] = bound | {m for m, r in records.items() if asset_breaks.wreck_of(r) in bound}
        else:
            out[aid] = {aid} | {m for m, r in records.items() if asset_breaks.wreck_of(r) == aid}
    return out


def _model_of(record):
    g = record.get('generated') if isinstance(record, dict) else None
    if isinstance(g, dict) and g.get('kind') == 'model' and isinstance(g.get('model'), dict):
        return g['model'].get('asset')
    return None


def _materials_of(record):
    """The picture materials a made piece's zones and paint layers name, by id."""
    import made_materials
    return set(made_materials.document_assets(dict(added=[record])))


def _remap_zones(record, final):
    """A made piece's zones naming a material of `final` ({id: (id, revision)}) pointed at where it is now."""
    import made_materials
    g = record.get('generated')
    if not _materials_of(record) & set(final):
        return
    for ref in made_materials.paint_sources(record):
        if ref['asset'] in final:
            ref['asset'], ref['revision'] = final[ref['asset']]
    for zone, entry in made_materials.named(g):
        ref = made_materials.asset_of(entry)
        if ref and ref['asset'] in final:
            aid, revision = final[ref['asset']]
            g = made_materials.set_zone(g, zone, dict(entry, material=dict(asset=aid, revision=revision)))
    record['generated'] = g


def _remap_slots(record, final):
    """A model record's slots bound to a material of `final` pointed at where it is now (a copy)."""
    out = copy.deepcopy(record)
    for slot in out.get('slots') or []:
        ref = slot.get('material') if isinstance(slot, dict) else None
        if isinstance(ref, dict) and ref.get('asset') in final:
            slot['material'] = dict(asset=final[ref['asset']][0], revision=final[ref['asset']][1])
    return out


# ---------------------------------------------------------------- the plan of an import

def _free_id(base, taken):
    for n in range(2, 10000):
        candidate = '%s-%d' % (base[:60], n)
        if candidate not in taken:
            return candidate
    raise ProjectError(409, 'No free id for %r.' % base)


def plan(checked, store, prefab_store=None, project_store=None):
    """How each asset of a checked bundle (asset_bundles.read's) meets the library (the module's notes):
    dict(models: [row], prefab: row or None, missing: [row], writes (how many assets a commit would write at most))."""
    import asset_breaks
    materials_here = _library(store, 'material')[0]
    here, by_digest = _library(store, 'model', materials_here)
    incoming = {m['id'] for m in checked['models']}
    carried = {m['id']: m for m in checked['models']}
    taken = set(here) | incoming
    # Keep both must leave an unbundled reference free for its own model. Otherwise a copy can become its own wreck.
    taken.update(w for m in checked['models'] if (w := asset_breaks.wreck_of(m['record'])))
    if checked.get('prefab'):
        taken.update(asset_bundles.model_ids(checked['prefab']['document']))
    # (each incoming model judged as the library's are: its slots' materials read as the bundle's where it carries
    # them, else the library's, its wreck as the bundle's or the library's; then what the import may change here)
    material_of = _incoming_materials(checked, materials_here)
    drawn, judged_of = {}, {}
    for m in checked['models']:
        w = asset_breaks.wreck_of(m['record'])
        bare_wreck = carried[w]['digest'] if w in carried else (here.get(w) or {}).get('digest')
        drawn[m['id']] = _model_judged(m['record'], _bundle_digests(m), material_of, bare_wreck)
    for m in checked['models']:
        w = asset_breaks.wreck_of(m['record'])
        judged_of[m['id']] = _model_judged(m['record'], _bundle_digests(m), material_of,
                                           drawn.get(w) if w in carried else (here.get(w) or {}).get('drawn')) \
            if w else drawn[m['id']]
    risky = _risky(here, judged_of, _risky_materials(checked, materials_here))
    rows = []
    for m in checked['models']:
        aid, record = m['id'], m['record']
        mine = here.get(aid)
        judged = judged_of[aid]
        row = dict(kind='model', id=aid, key='model/%s' % aid, name=record['name'], revision=record['revision'],
                   digest=m['digest'], licence=record.get('licence'), credits=record.get('credits'),
                   bytes=sum(len(b) for b in m['files'].values()), triangles=len(m['model']['positions']),
                   slots=len(record['slots']), collision=record['collision'].get('mode'), here=None)
        wid = asset_breaks.wreck_of(record)
        if wid:
            row['wreck'] = wid
        if mine:
            row['here'] = {k: mine.get(k) for k in ('state', 'revision', 'name', 'digest')}
        target = _relied_on(judged, by_digest, risky)
        if mine and mine.get('judged') == judged and aid not in risky:
            row['state'] = 'same'
        elif target:
            row.update(state='reuse', reuse=target, reuseRevision=here[target]['revision'])
        elif mine is None:
            row['state'] = 'add'
        else:
            keep = _free_id(aid, taken)
            taken.add(keep)
            row.update(state='conflict', keepAs=keep, choices=['keep', 'replace'] if mine.get('state') == 'ok' else ['keep'])
        rows.append(row)
    conflicts = [r['id'] for r in rows if r['state'] == 'conflict']
    if conflicts:
        uses = uses_of(conflicts, prefab_store, project_store, store=store)
        for r in rows:
            if r['state'] == 'conflict':
                r['uses'] = uses[r['id']]
    materials = _judge_materials(checked, store, prefab_store, project_store)
    looks = _judge_looks(checked, store, materials_here)
    prefab = None
    if checked['prefab'] is not None:
        doc, pid = checked['prefab']['document'], checked['prefab']['id']
        prefab = dict(kind='prefab', id=pid, key='prefab/%s' % pid, name=doc.get('name'), revision=doc.get('revision'),
                      uses=asset_bundles.model_ids(doc), pieces=len(doc.get('pieces') or []), here=None)
        mine = None
        if prefab_store is not None:
            path = prefab_store._find(pid)
            mine = prefab_store._read(path) if path else None
        if not isinstance(mine, dict):
            prefab['state'] = 'add'
        else:
            prefab['here'] = dict(revision=mine.get('revision'), name=mine.get('name'), digest=asset_store.prefab_digest(mine))
            # (the same only if its models and materials are too: one that places another model of an id here is
            # another prefab)
            states = {r['id']: r for r in rows}
            alike = all(states[i]['state'] == 'same' or states[i].get('reuse') == i for i in prefab['uses'] if i in states)
            kinds = {r['id']: r for r in materials}
            alike = alike and all(kinds[i]['state'] == 'same' or kinds[i].get('reuse') == i
                                  for i in asset_bundles.material_ids(doc) if i in kinds)
            same = alike and _plain(mine) == _plain(doc)
            prefab['state'] = 'same' if same else 'conflict'
            if not same:
                prefab['choices'] = ['keep', 'replace']
    missing = []
    carried = {m['id'] for m in checked['models']}
    for aid in (asset_bundles.model_ids(checked['prefab']['document']) if checked['prefab'] else []):
        if aid in carried:
            continue
        mine = here.get(aid)
        missing.append(dict(kind='model', id=aid, here=None if mine is None else {k: mine.get(k) for k in ('state', 'revision', 'name')},
                            words='the bundle names it without carrying it: %s' % (
                                'your library has a model %s (revision %s), which its placements take' % (aid, mine.get('revision'))
                                if mine and mine.get('state') == 'ok' else 'its placements are drawn as missing boxes and left '
                                'out of a Build until a model %s is imported' % aid)))
    for m in checked['models']:
        wid = asset_breaks.wreck_of(m['record'])
        if wid and wid not in carried:
            mine = here.get(wid)
            missing.append(dict(kind='model', id=wid, by=m['id'], wreckOf=m['id'],
                                here=None if mine is None else {k: mine.get(k) for k in ('state', 'revision', 'name')},
                                words='the bundle names it as %s\'s wreck without carrying it: %s' % (m['id'], (
                                    'your library has a model %s (revision %s), which it leaves when it breaks'
                                    % (wid, mine.get('revision'))) if mine and mine.get('state') == 'ok' else
                                    'it breaks and leaves nothing until a model %s is imported' % wid)))
    # (a material from pictures a model's slot (a wreck's too) or the prefab's zones name that the bundle does not
    # carry)
    carried = {m['id'] for m in checked.get('materials') or []}
    mine_here = materials_here
    named = [(m['id'], 'its model %s\'s slot %d names' % (m['id'], k + 1), slot['material']['asset'])
             for m in checked['models'] for k, slot in enumerate(m['record']['slots'])
             if isinstance(slot.get('material'), dict) and 'asset' in slot['material']]
    painted = set()
    if checked['prefab']:
        import made_materials
        doc = checked['prefab']['document']
        painted = {ref['asset'] for piece in doc.get('pieces') or [] for ref in made_materials.paint_sources(piece)}
        named += [(checked['prefab']['id'], 'its paint layers name' if aid in painted else 'its prefab\'s zones name', aid)
                  for aid in asset_bundles.material_ids(doc)]
    import saved_looks
    for look in checked.get('looks') or []:
        named += [(look['id'], 'its look %s names' % look['id'], aid) for aid in saved_looks.assets_of(look['record'].get('choices'))]
    for by, where, aid in named:
        if aid in carried:
            continue
        mine = mine_here.get(aid)
        if aid in painted and (not mine or mine.get('state') != 'ok'):
            missing.append(dict(kind='material', id=aid, by=by,
                                words='The prefab needs the paint material %s. Import it or replace the source before '
                                      'building the painted surface.' % aid))
            continue
        missing.append(dict(kind='material', id=aid, by=by, words='%s the material %s, which the bundle does not carry: %s'
                            % (where, aid, 'your library has one (revision %s), which they take' % mine.get('revision')
                               if mine and mine.get('state') == 'ok' else 'a Build draws a zone naming it in its look\'s own '
                               'material and a slot in its file\'s own until a material %s is imported' % aid)))
    writes = sum(1 for r in rows + materials + looks if r['state'] in ('add', 'conflict')) + (
        1 if prefab and prefab['state'] != 'same' else 0)
    judged = dict(models=rows, materials=materials, looks=looks, prefab=prefab, missing=missing, writes=writes)
    selected = checked.get('manifest', {}).get('selected')
    if selected:
        import asset_packs
        games = asset_packs.review_import(checked, store, rows + materials + looks)
        judged.update(selected=selected, gameAssets=games)
    return judged


def _remap_look(record, final):
    """A look's record with every material from pictures its choices name pointed where it ends up (`final`
    {id: (id, revision)}), a copy."""
    return _with_materials(record, lambda m: dict(asset=final[m['asset']][0], revision=final[m['asset']][1])
                           if m.get('asset') in final else m)


def _judge_looks(checked, store, materials_here):
    """How a checked bundle's saved look meets the library: by its content, each material from pictures it names read
    as that material's content (the bundle's where it carries it, else the library's), as the library's looks are
    (_library's; materials_here its material rows), a look of the library that may change in this import never relied
    on."""
    incoming = checked.get('looks') or []
    if not incoming:
        return []
    here, by_digest = _library(store, 'look', materials_here)
    material_of = _incoming_materials(checked, materials_here)
    judged_of = {m['id']: _look_judged(m['record'], material_of) for m in incoming}
    risky = _risky(here, judged_of, _risky_materials(checked, materials_here))
    taken = set(here) | {m['id'] for m in incoming}
    rows = []
    for m in incoming:
        aid, record = m['id'], m['record']
        judged = judged_of[aid]
        mine = here.get(aid)
        row = dict(kind='look', id=aid, key='look/%s' % aid, name=record['name'], revision=record['revision'],
                   digest=m['digest'], licence=record.get('licence'), credits=record.get('credits'), here=None,
                   setting=record.get('setting'))
        if mine:
            row['here'] = {k: mine.get(k) for k in ('state', 'revision', 'name', 'digest')}
        target = _relied_on(judged, by_digest, risky)
        if mine and mine.get('judged') == judged and aid not in risky:
            row['state'] = 'same'
        elif target:
            row.update(state='reuse', reuse=target, reuseRevision=here[target]['revision'])
        elif mine is None:
            row['state'] = 'add'
        else:
            keep = _free_id(aid, taken)
            taken.add(keep)
            row.update(state='conflict', keepAs=keep, choices=['keep', 'replace'] if mine.get('state') == 'ok' else ['keep'])
        rows.append(row)
    return rows


def _judge_materials(checked, store, prefab_store, project_store):
    """How each material from pictures of a checked bundle meets the library: a model's rows (plan's), by content."""
    here, by_digest = _library(store, 'material')
    incoming = checked.get('materials') or []
    risky = _risky(here, {m['id']: m['digest'] for m in incoming})
    taken = set(here) | {m['id'] for m in incoming} | _named_materials(checked)
    rows = []
    for m in incoming:
        aid, record = m['id'], m['record']
        mine = here.get(aid)
        row = dict(kind='material', id=aid, key='material/%s' % aid, name=record['name'], revision=record['revision'],
                   digest=m['digest'], licence=record.get('licence'), credits=record.get('credits'),
                   bytes=sum(len(b) for b in m['files'].values()), pictures=sorted(record.get('pictures') or {}),
                   here=None)
        if mine:
            row['here'] = {k: mine.get(k) for k in ('state', 'revision', 'name', 'digest')}
        target = _relied_on(m['digest'], by_digest, risky)
        if mine and mine.get('digest') == m['digest']:
            row['state'] = 'same'
        elif target:
            row.update(state='reuse', reuse=target, reuseRevision=here[target]['revision'])
        elif mine is None:
            row['state'] = 'add'
        else:
            keep = _free_id(aid, taken)
            taken.add(keep)
            row.update(state='conflict', keepAs=keep, choices=['keep', 'replace'] if mine.get('state') == 'ok' else ['keep'])
        rows.append(row)
    conflicts = [r['id'] for r in rows if r['state'] == 'conflict']
    if conflicts:
        uses = uses_of(conflicts, prefab_store, project_store, kind='material', store=store)
        for r in rows:
            if r['state'] == 'conflict':
                r['uses'] = uses[r['id']]
    return rows


def _plain(document):
    """A prefab as its content: without what its store stamps, its schema's number, nor its models' revisions (each
    library numbers its own)."""
    doc = {k: v for k, v in document.items() if k not in ('revision', 'savedAt', 'created', 'schemaVersion')}
    doc = copy.deepcopy(doc)
    for piece in doc.get('pieces') or []:
        if _model_of(piece):
            piece['generated']['model'].pop('revision', None)
        if _materials_of(piece):
            _drop_revisions(piece['generated'])     # (its materials' revisions too)
            import made_materials
            for ref in made_materials.paint_sources(piece):
                ref.pop('revision')
    return asset_store.prefab_digest(doc)


def _drop_revisions(value):
    """Every material from pictures named in a made piece's request without its revision (in place)."""
    if isinstance(value, dict):
        m = value.get('material')
        if isinstance(m, dict) and 'asset' in m:
            m.pop('revision', None)
        for v in value.values():
            _drop_revisions(v)
    elif isinstance(value, list):
        for v in value:
            _drop_revisions(v)


SEEN = ('state', 'revision', 'digest', 'reuse')


def _rows(judged):
    return judged['models'] + (judged.get('materials') or []) + (judged.get('looks') or []) + (
        [judged['prefab']] if judged['prefab'] else [])


def _seen(row):
    """What an import holds a row of its plan to (SEEN): its state, the revision and the content digest of the asset of
    its id here, and the asset it reuses."""
    here = row.get('here') or {}
    return dict(state=row['state'], revision=here.get('revision'), digest=here.get('digest'), reuse=row.get('reuse'))


def seen_of(judged):
    """{key: {state, revision, digest, reuse}} of a plan's rows: what an import's `seen` sends back of the plan that was
    shown (the Import window's seenOf sends the same), so the write goes ahead only on the very assets reviewed."""
    return {r['key']: _seen(r) for r in _rows(judged)}


def _seen_matches(row, seen):
    was = seen.get(row['key']) if isinstance(seen, dict) else None
    if not isinstance(was, dict):
        return False
    now = _seen(row)
    return all(was.get(k) == now[k] for k in SEEN)


def resolve(checked, judged, store, prefab_store, choices, seen):
    """The writes of an import (items, prefab, outcomes, look or list of looks) as `choices` answers each conflict, after the plan
    `judged` (made again now) is the one the page saw (`seen`, seen_of's: each row's state, and the revision and content
    of the asset it was judged against): a 409 `changed` with the plan now where it is not (an asset deleted and made
    again at the same revision is another review, KB-178), a 400 `choice` naming each conflict left unanswered. A
    replace's write holds the content digest it was reviewed over (commit_many checks it in its lock)."""
    choices = choices if isinstance(choices, dict) else {}
    rows = _rows(judged)
    moved = [r['key'] for r in rows if not _seen_matches(r, seen)]
    if moved:
        raise ProjectError(409, 'Your library changed since the bundle was checked (%s): look at it again.' % ', '.join(moved),
                           code='changed', plan=judged)
    unanswered = [r['key'] for r in rows if r['state'] == 'conflict' and choices.get(r['key']) not in r.get('choices', ())]
    if unanswered:
        raise ProjectError(400, 'Say for each asset whose id your library holds already whether to keep both or replace it: '
                                '%s.' % ', '.join(unanswered), code='choice', conflicts=unanswered)
    import asset_breaks
    final, items, outcome = {}, [], []
    # (materials from pictures first: a model's slot (a wreck's too) and the prefab's zones are pointed where each
    # ends up)
    by_material = {m['id']: m for m in checked.get('materials') or []}
    # (one the bundle names without carrying it: the library's own where it holds one, at its revision, which the plan's
    # `missing` says they take; one it lacks stays named, drawn in the slot's file's own material until it is imported)
    named = _named_materials(checked) - set(by_material)
    final_material = {aid: (aid, row['revision']) for aid, row in _held_rows(store, 'material').items() if aid in named}
    for r in judged.get('materials') or []:
        m = by_material[r['id']]
        final_material[r['id']] = _settle(r, choices.get(r['key']), items, outcome,
                                          lambda target, expected, m=m: dict(kind='material', id=target, record=m['record'],
                                                                              files=m['files'], expected=expected))
    # Only writes go in this list. A later unchanged look must not discard an earlier addition.
    writes = []
    by_look = {m['id']: m for m in checked.get('looks') or []}
    for r in judged.get('looks') or []:
        m = by_look[r['id']]
        _settle(r, choices.get(r['key']), writes, outcome,
                lambda target, expected, m=m: dict(id=target, record=_remap_look(m['record'], final_material), expected=expected))
    look = writes[0] if len(writes) == 1 else writes or None
    by_id = {m['id']: m for m in checked['models']}
    here_now = {row['id']: row for row in store.list('model') if row.get('state') == 'ok'}
    models_out = []
    # (then the wrecks, which break no further: a breaking model written after them points at where each ends up)
    for r in sorted(judged['models'], key=lambda r: bool(asset_breaks.wreck_of(by_id[r['id']]['record']))):
        m = by_id[r['id']]
        record = m['record']
        wid = asset_breaks.wreck_of(record)
        if wid and r['state'] not in ('same', 'reuse'):
            to = final.get(wid) or ((wid, here_now[wid]['revision']) if wid in here_now else None)
            if to is not None:
                record = copy.deepcopy(record)
                record['breaks']['wreck'] = dict(asset=to[0], revision=to[1])
        final[r['id']] = _settle(r, choices.get(r['key']), items, models_out,
                                 lambda target, expected, m=m, record=record: dict(
                                     kind='model', id=target, expected=expected, read=m['model'],
                                     record=_remap_slots(record, final_material), files=m['files']))
    order = {r['id']: k for k, r in enumerate(judged['models'])}
    outcome += sorted(models_out, key=lambda o: order[o['source']])
    prefab = None
    p = judged['prefab']
    if p is not None and p['state'] != 'same':
        import prefabs
        doc = copy.deepcopy(checked['prefab']['document'])
        for piece in doc.get('pieces') or []:
            aid = _model_of(piece)
            if aid in final:
                piece['generated']['model'] = dict(piece['generated']['model'], asset=final[aid][0], revision=final[aid][1])
            _remap_zones(piece, final_material)
        doc['schemaVersion'] = prefabs.SCHEMA_VERSION
        for k in ('revision', 'savedAt'):
            doc.pop(k, None)
        pid, expected, digest = p['id'], 0, None
        if p['state'] == 'conflict' and choices.get(p['key']) == 'keep':
            pid = str(uuid.uuid4())
            names = {str(x.get('name')).lower() for x in prefab_store.list()}
            name = base = (str(doc.get('name'))[:110] + ' (imported)')
            for n in range(2, 1000):
                if name.lower() not in names:
                    break
                name = '%s %d' % (base, n)
            doc.update(id=pid, name=name)
            doc.pop('created', None)
        elif p['state'] == 'conflict':
            expected = p['here']['revision']
            digest = p['here'].get('digest')
        try:
            prefabs.validate(doc, pid)
        except ProjectError as error:
            raise ProjectError(422, 'The bundle\'s prefab, its models remapped, is not one this editor takes: %s'
                               % error.message, code='remapped') from None
        written = {i['id'] for i in items}
        here_ids = {r['id'] for r in store.list('model') if r.get('state') == 'ok'}
        for aid in asset_bundles.model_ids(doc):
            if aid not in written and aid not in here_ids and aid in by_id:
                raise ProjectError(500, 'The remapped prefab names %s, which the import would not hold.' % aid)
        prefab = dict(store=prefab_store, id=pid, document=doc, expected=expected, digest=digest)
        outcome.append(dict(kind='prefab', id=pid, source=p['id'], name=doc.get('name'),
                            action='kept both' if pid != p['id'] else 'replaced' if expected else 'add'))
    elif p is not None:
        outcome.append(dict(kind='prefab', id=p['id'], source=p['id'], name=p['name'], action='same'))
    return items, prefab, outcome, look


def _named_materials(checked):
    """The materials from pictures a checked bundle's models' slots (wrecks' too), its prefab's zones and its looks
    name, by id."""
    import saved_looks
    out = set()
    for m in checked['models']:
        out |= _named_by_slots(m['record'])
    if checked.get('prefab'):
        out |= set(asset_bundles.material_ids(checked['prefab']['document']))
    for look in checked.get('looks') or []:
        out |= set(saved_looks.assets_of(look['record'].get('choices')))
    return out


def _held_rows(store, kind):
    """{id: listing row} of the store's assets of `kind` that read."""
    return {r['id']: r for r in store.list(kind) if r.get('state') == 'ok'}


def _settle(r, choice, items, outcome, item):
    """(id, revision) an incoming asset of a judged row `r` ends up as, its write (item(target, expected)) put in
    `items` where one is made, its outcome in `outcome`."""
    if r['state'] == 'same':
        final = (r['id'], r['here']['revision'])
    elif r['state'] == 'reuse':
        final = (r['reuse'], r['reuseRevision'])
    elif r['state'] == 'add' or choice == 'keep':
        final = (r['id'] if r['state'] == 'add' else r['keepAs'], 1)
        items.append(item(final[0], 0))
    else:
        final = (r['id'], r['here']['revision'] + 1)
        items.append(dict(item(r['id'], r['here']['revision']), digest=r['here'].get('digest')))
    outcome.append(dict(kind=r['kind'], id=final[0], source=r['id'], revision=final[1],
                        action='kept both' if choice == 'keep' and r['state'] == 'conflict' else
                        'replaced' if choice == 'replace' and r['state'] == 'conflict' else r['state']))
    return final


def check_bundle(store, cache, prefab_store, project_store, token):
    """The bundle sent as `token` checked whole and judged (the module's notes). A refused one is let go."""
    path, meta = _upload_data(store, token)
    began = time.perf_counter()
    head = dict(upload=token, fileName=meta.get('fileName'), bytes=meta.get('bytes'))
    try:
        checked = asset_bundles.read(path, IMPORT_BYTES)
    except asset_bundles.BundleRefused as error:
        asset_writes.discard(store, token, why=None)
        editor_log.write('job', job='bundle import', state='failed', upload=token, code=error.extra.get('code'),
                         seconds=round(time.perf_counter() - began, 2))
        return dict(head, ok=False, refused=dict(code=error.extra.get('code'), message=error.message,
                                                 where=error.extra.get('where'), remedy=error.extra.get('remedy')))
    judged = plan(checked, store, prefab_store, project_store)
    _facts(judged, checked, cache)
    editor_log.write('job', job='bundle import', state='checked', upload=token, models=len(checked['models']),
                     materials=len(checked.get('materials') or []) or None, looks=len(checked.get('looks') or []) or None,
                     prefab=checked['prefab'] is not None,
                     seconds=round(time.perf_counter() - began, 2))
    m = checked['manifest']
    return dict(head, ok=True, editor=m.get('editor'), plan=judged)


def _facts(judged, checked, cache):
    """Each incoming model's size in tiles and storeys (asset_model.facts), for the window's rows."""
    import asset_model
    by_id = {m['id']: m for m in checked['models']}
    for row in judged['models']:
        m = by_id[row['id']]
        try:
            geo, _ = asset_model.cached(cache, m['digest'], dict(m['record'], id=m['id']), m['files']['model.glb'])
            f = asset_model.facts(geo)
            row['facts'] = {k: f[k] for k in ('box', 'tiles', 'levels', 'storeys', 'triangles', 'parts')}
        except (model_file.ModelError, ValueError, KeyError, OSError):
            pass


def commit_import(checked, store, prefab_store, project_store, choices, seen, boundary=None):
    """Keep reused files stable between the final pack check and the write, including on workspace imports.

    A pack never contains a prefab. Its final check needs only the asset store. Read the usage
    counts for a changed review outside this lock, preserving the prefab-before-assets lock order.
    """
    pack = 'selected' in checked['manifest']
    try:
        with store.locked() if pack else contextlib.nullcontext():
            judged = plan(checked, store) if pack else plan(checked, store, prefab_store, project_store)
            items, prefab, outcome, look = resolve(checked, judged, store, prefab_store, choices, seen)
            answer = store.commit_many(items, prefab, boundary, look=look) if items or prefab or look else dict(assets=[], prefab=None)
            if answer.get('prefab'):
                answer['prefab'] = dict(answer['prefab'], id=prefab['id'])
            return judged, outcome, answer
    except ProjectError as error:
        if pack and error.extra.get('code') == 'changed':
            error.extra['plan'] = plan(checked, store, prefab_store, project_store)
        if error.status != 409 or error.extra.get('code') != 'conflict':
            raise
        # (an asset saved or made again between this plan and the write, which held to it: reviewed again)
        raise ProjectError(409, 'Your library changed since the bundle was checked (%s %s): look at it again.' % (
            error.extra.get('kind') or 'an asset', error.extra.get('id') or ''), code='changed',
            plan=plan(checked, store, prefab_store, project_store)) from None


def import_bundle(store, prefab_store, project_store, token, body, boundary=None):
    """The bundle sent as `token` written as judged (the module's notes): dict(imported: [rows], notes?)."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {choices, seen}.')
    path, meta = _upload_data(store, token)
    began = time.perf_counter()
    checked = asset_bundles.read(path, IMPORT_BYTES)
    judged, outcome, answer = commit_import(checked, store, prefab_store, project_store,
                                             body.get('choices'), body.get('seen'), boundary)
    asset_writes.discard(store, token, why=None)
    for row in outcome:
        if row['action'] in ('add', 'kept both', 'replaced'):
            _log('bundle import', row['kind'], row['id'], source=row['source'], action=row['action'],
                 revision=row.get('revision'))
    written = sum(row['action'] in ('add', 'kept both', 'replaced') for row in outcome)
    editor_log.write('job', job='bundle import', state='done', upload=token, written=written,
                     seconds=round(time.perf_counter() - began, 2))
    out = dict(imported=outcome, written=written, missing=judged['missing'])
    if 'selected' in judged:
        out['selected'] = judged['selected']
    # (what each write said: a slot's material or a wreck the library lacks, drawn in the file's own or leaving nothing
    # until it is imported)
    said = {(a['kind'], a['id']): a['notes'] for a in answer.get('assets') or [] if a.get('notes')}
    for row in outcome:
        if (row['kind'], row['id']) in said and row['action'] in ('add', 'kept both', 'replaced'):
            row['notes'] = said[(row['kind'], row['id'])]
    if answer.get('prefab'):
        out['prefab'] = answer['prefab']
    if answer.get('notes'):
        out['notes'] = answer['notes']
    return out


def missing_models(document, assets):
    """The models a prefab or a project places that the assets folder `assets` lacks, by id ([] with none set: what an
    import of a prefab's file alone reports)."""
    if not isinstance(document, dict):
        return []
    ids = asset_bundles.model_ids(document)
    if not ids or not assets:
        return ids if ids and not assets else []
    store = asset_store.AssetStore(assets)
    have = {r['id'] for r in store.list('model') if r.get('state') in ('ok', 'newer')}
    return [i for i in ids if i not in have]


# ---------------------------------------------------------------- the routes

def answer(method, parts, query, store, cache, prefab_store, project_store, json_body, weigh=None):
    """(status, body) of a request under /assets/ this module answers (`parts` after `assets`), a Zip to send as a
    file, or None for one it does not."""
    if len(parts) == 3 and parts[0] == 'models' and parts[2] in ('reimport.json', 'reimport'):
        if store is None:
            raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
        if method == 'GET' and parts[2] == 'reimport.json':
            return 200, reimport_preview(store, cache, parts[1], (query.get('upload') or [''])[0], weigh)
        if method == 'POST' and parts[2] == 'reimport':
            return 200, reimport(store, parts[1], json_body())
        raise ProjectError(405, 'Not allowed.')
    if not parts or parts[0] not in ('bundles', 'packs'):
        return None
    if store is None:
        raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
    if parts[0] == 'packs':
        import asset_packs
        if len(parts) != 2 or parts[1] not in ('preview', 'export'):
            raise ProjectError(404, 'No such asset pack address.')
        if method != 'POST':
            raise ProjectError(405, 'Use POST to review or export an asset pack.')
        request = json_body()
        if not isinstance(request, dict):
            raise ProjectError(400, 'Send an asset selection.')
        download = parts[1] == 'export'
        if download and (not isinstance(request.get('name'), str) or not request['name'].strip()):
            raise ProjectError(400, 'Give the ZIP a file name.')
        data, preview = asset_packs.prepare(store, request.get('selected'))
        if not download:
            return 200, preview
        asset_packs.check_stamp(preview, request.get('stamp'))
        name = request['name'].strip()
        return Zip(data, file_word(name[:-4] if name.lower().endswith('.zip') else name) + '.zip')
    if method == 'GET' and len(parts) == 3 and parts[1] in ('model', 'material', 'look', 'prefab'):
        out = _export(store, prefab_store, parts, query)
        return out if isinstance(out, Zip) else (200, out)
    if method == 'GET' and len(parts) == 2 and parts[1].endswith('.json'):
        return 200, check_bundle(store, cache, prefab_store, project_store, parts[1][:-5])
    if method == 'POST' and len(parts) == 3 and parts[2] == 'import':
        return 201, import_bundle(store, prefab_store, project_store, parts[1], json_body())
    raise ProjectError(405 if method != 'GET' else 404, 'Not allowed.')


__all__ = ['CHOICES', 'IMPORT_BYTES', 'SEEN', 'Zip', 'answer', 'check_bundle', 'commit_import', 'file_word', 'import_bundle', 'missing_models',
           'plan', 'reimport', 'reimport_preview', 'resolve', 'seen_of', 'uses_of']
