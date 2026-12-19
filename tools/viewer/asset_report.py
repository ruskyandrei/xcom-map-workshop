"""What a bug report says of the user's assets a project uses (the asset library plan, section 5's last item;
bug_report.py): a summary of each model the project places, as the library holds it now and as its last Build took it,
and the library's files of those models, offered to the report separately.

    summary(documents, store, manifest=None, cache=None)
        {schema, models: [{id, placements, named (the revisions the project names), library {state, revision, digest,
        bytes, files (how many), triangles, slots {count, names}, collision {mode, cell}}}], build: [{id, state,
        revision, digest, files (how many), sameAsLibrary}]}: ids, revisions, digests, sizes, triangles, slots and the
        collision mode, and no file's name (a record's origin and its kept source files are named by the user's
        computer, so neither is in it)
    originals(documents, store)
        [(name in the zip, the file's path, bytes)]: each placed model's files as the library keeps them
        (assets/<id>/model.glb, assets/<id>/source/<n>), smallest first; the report takes each whole or leaves it out
    scrubbed_manifest(data)
        a build's manifest.json with its assets table's file names put as their places (model.glb, source/1, ...)
"""
import json
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_pins  # noqa: E402
from projects import ProjectError  # noqa: E402

paths.use('bake')
SCHEMA = 'xcom-map-workshop/report-assets'


def _placed(documents):
    """{id: (placements, named revisions)} of the models `documents` place."""
    out = {}
    for document in documents:
        if not isinstance(document, dict):
            continue
        for (kind, aid), revisions in asset_pins.references(document).items():
            if kind != 'model':
                continue
            count = sum(1 for r in list(document.get('added') or []) + list(document.get('pieces') or [])
                        if isinstance(r, dict) and isinstance(r.get('generated'), dict)
                        and (r['generated'].get('model') or {}).get('asset') == aid)
            was = out.get(aid, (0, set()))
            out[aid] = (max(was[0], count), was[1] | set(revisions))
    return out


def _library_row(store, aid, cache):
    import asset_model
    import asset_store
    try:
        record = store.load('model', aid)
    except ProjectError as error:
        return dict(state=error.extra.get('code') or 'unreadable')
    files = record.get('files') or {}
    digest = asset_store.content_digest('model', record, {n: e['sha256'] for n, e in files.items()})
    row = dict(state='ok', revision=record.get('revision'), digest=digest, bytes=sum(e.get('bytes', 0) for e in files.values()),
               files=len(files), slots=dict(count=len(record.get('slots') or []), names=[s.get('name') for s in record.get('slots') or []]),
               collision={k: v for k, v in (record.get('collision') or {}).items() if k in ('mode', 'cell')})
    try:
        geo, _ = asset_model.cached(cache, digest, dict(record, id=aid), store.read_file('model', aid, 'model.glb', record))
        row['triangles'] = asset_model.facts(geo)['triangles']
    except Exception as error:      # noqa: BLE001 (a summary is made whatever a model does)
        row['triangles'] = None
        row['note'] = 'its file did not read: %s' % type(error).__name__
    return row


def summary(documents, store, manifest=None, cache=None):
    """The summary of the models `documents` place (the module's notes), or None where they place none."""
    placed = _placed(documents)
    table = (manifest or {}).get('assets') if isinstance(manifest, dict) else None
    if not placed and not table:
        return None
    models = []
    for aid in sorted(placed):
        count, named = placed[aid]
        models.append(dict(id=aid, placements=count, named=sorted(named),
                           library=_library_row(store, aid, cache) if store is not None else dict(state='no assets folder')))
    here = {m['id']: (m['library'] or {}).get('digest') for m in models}
    build = []
    for row in table or []:
        if not isinstance(row, dict):
            continue
        build.append(dict(id=row.get('id'), state=row.get('state'), revision=row.get('revision'), digest=row.get('digest'),
                          files=len(row.get('files') or {}), sameAsLibrary=bool(row.get('digest')) and row.get('digest') == here.get(row.get('id'))))
    return dict(schema=SCHEMA, models=models, **({'build': build} if table else {}))


def originals(documents, store):
    """The library's files of the models `documents` place, smallest first (the module's notes)."""
    if store is None:
        return []
    out = []
    for aid in sorted(_placed(documents)):
        try:
            record = store.load('model', aid)
        except ProjectError:
            continue
        sources = sorted(n for n in record.get('files') or {} if n != 'model.glb')
        for name in ['model.glb'] + sources:
            if name not in (record.get('files') or {}):
                continue
            arc = 'assets/%s/%s' % (aid, name if name == 'model.glb' else 'source/%d%s' % (
                sources.index(name) + 1, Path(name).suffix.lower()[:8]))
            out.append((arc, store.place('model', aid) / name, int(record['files'][name].get('bytes', 0))))
    return sorted(out, key=lambda e: (e[2], e[0]))


def scrubbed_manifest(data):
    """A build's manifest.json with its assets table's file names put as their places (the module's notes); other
    bytes as they were."""
    try:
        manifest = json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        return data
    table = manifest.get('assets') if isinstance(manifest, dict) else None
    if not isinstance(table, list):
        return data
    for row in table:
        files = row.get('files') if isinstance(row, dict) else None
        if isinstance(files, dict):
            sources = sorted(n for n in files if n != 'model.glb')
            row['files'] = {('model.glb' if n == 'model.glb' else 'source/%d' % (sources.index(n) + 1)): files[n] for n in files}
    return json.dumps(manifest, indent=1).encode('utf-8')


__all__ = ['SCHEMA', 'originals', 'scrubbed_manifest', 'summary']
