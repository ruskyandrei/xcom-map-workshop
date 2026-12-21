"""A bundle of the user's assets (the asset library plan, section 5 and decision D17): one file that carries what it
needs to another library. A model travels whole (its record, its .glb and the files it was made from); a prefab
travels with every model it places, once each. A bundle holds nothing of the game's, nothing derived (the cache's
geometry, textures and pictures are made again where it goes), nothing of a library's own bookkeeping (its previous
revisions, its deleted assets, its uploads, its favourites) and no folder of the computer it was made on.

The file is a zip whose entries are stored (not compressed), in the order of their names, every date 1 January 2026,
so the same content makes the same bytes (`stored_zip`, which an agent's offer sends too: tools/mapmaking's
asset_transfers.bundle_of):

    bundle.json                     the manifest (below)
    README.txt                      what it holds, with each asset's licence and credits as given, in words
    models/<id>/asset.json          a model's record as its library keeps it (asset_store's)
    models/<id>/model.glb           its file
    models/<id>/source/<file>       the files it was made from (a .gltf's), as its record names them
    materials/<id>/material.json    a material made from pictures' record, and its pictures beside it (stage L4a)
    looks/<id>/look.json            a saved look's record with its picture materials carried separately. Game
                                    materials travel by name. Looks and prefabs travel in separate bundles.
    prefabs/<id>.json               a prefab as its library keeps it (prefabs.py's)

    {"schema": "xcom-map-workshop/bundle", "bundleVersion": 1, "editor": "<the editor's version>",
     "readme": {"path": "README.txt", "bytes": n, "sha256": "..."},
     "contents": [{"kind": "model", "id", "revision", "name", "digest" (asset_store.content_digest), "licence",
                   "credits", "files": [{"path", "role": "record" | "model" | "source", "bytes", "sha256"}]},
                  {"kind": "prefab", "id", "revision", "name", "uses": [{"kind": "model", "id", "revision"}],
                   "files": [{"path", "role": "record", "bytes", "sha256"}]}],
     "missing": [{"kind", "id", "by", "words"}]}

An asset pack adds `selected`, the list of kind/id keys picked explicitly. The remaining rows are dependencies.
Version 2 allows several saved looks in one transaction. Keep writing version 1 for all earlier combinations.

`kind` is open (a material made from pictures came in stage L4a, a saved look in stage M6, each with its own folder):
an editor that meets a kind it does not take refuses the bundle and names the kind.

`read(path)` checks a bundle whole before anything is taken from it: the zip's own structure (a file cut short is no
zip), at most ENTRIES entries, every entry one the manifest declares (by a name of one of the forms above, never a path
the bundle chooses), none twice in any case, each file's size at most its kind's limit and the bundle's total at most
EXPANDED, each read in pieces and stopped past its declared size, each held to its SHA-256; then each model's record by
the store's own validator, its files to the record's, its .glb through the one checked reader (model_file.read), its
content digest to the manifest's, and the prefab by its own validator. Any failure refuses the whole bundle with what is
wrong, where, and what to do (`BundleRefused`, a ProjectError 422 with `code`, `where` and `remedy`).
"""
import hashlib
import io
import json
import re
import sys
import zipfile
import zlib
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_pins  # noqa: E402
import asset_refs  # noqa: E402
import asset_store  # noqa: E402
from projects import ID, ProjectError  # noqa: E402

paths.use('bake')
import model_file  # noqa: E402

SCHEMA = 'xcom-map-workshop/bundle'
BUNDLE_VERSION = 2
MANIFEST, README = 'bundle.json', 'README.txt'
KINDS = ('model', 'material', 'look', 'prefab')     # what this editor takes from a bundle; the format's kind is open to more
DATE = (2026, 1, 1, 0, 0, 0)
ENTRIES = 4096
CONTENTS = 256                      # assets a bundle may carry
EXPANDED = 1 << 30                  # the bytes its files come to (1 GiB)
RECORD_BYTES = 1 << 20              # a model's record, the manifest and the readme
PREFAB_BYTES = 16 << 20             # a prefab (as the Prefabs side's import takes one)
CHUNK = 1 << 20
MODEL_PATH = re.compile(r'models/([a-z0-9][a-z0-9-]{0,63})/(asset\.json|%s)' % asset_store.FILE_NAME.pattern)
PREFAB_PATH = re.compile(r'prefabs/(%s)\.json' % ID.pattern)
# (a material made from pictures, stage L4a: its record and its pictures, each under its role's name)
MATERIAL_PATH = re.compile(r'materials/([a-z0-9][a-z0-9-]{0,63})/(material\.json|%s)' % asset_store.FILE_NAME.pattern)
# (a saved look, stage M6: its record alone)
LOOK_PATH = re.compile(r'looks/([a-z0-9][a-z0-9-]{0,63})/(look\.json)')
SHA = re.compile(r'[0-9a-f]{64}')
WHERE = 'the bundle'
REMEDY = 'Export it again from the editor it came from (its Open window, Assets or Prefabs side, Export), and import the new file.'


class BundleRefused(ProjectError):
    """A bundle that can't be taken: what is wrong (code, message), where in it and what to do (remedy)."""

    def __init__(self, code, message, where=WHERE, remedy=REMEDY, **extra):
        super().__init__(422, 'This bundle can\'t be imported: %s.' % message, code=code, where=where, remedy=remedy,
                         **extra)


# ---------------------------------------------------------------- writing

def stored_zip(entries):
    """A zip of `entries` ([(name, bytes)]), each stored, in the order of their names, dated DATE: the same entries
    make the same bytes. The one writer of a bundle's zip (an agent's offer of one model sends one too)."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, data in sorted(entries, key=lambda e: e[0]):
            z.writestr(zipfile.ZipInfo(name, date_time=DATE), data)
    return out.getvalue()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def record_bytes(record):
    """A record's bytes as a library keeps it (the store's form: one space a level, the text as it is)."""
    return (json.dumps(record, indent=1, ensure_ascii=False) + '\n').encode('utf-8')


def model_content(store, aid):
    """A model of `store` as a bundle carries it: dict(kind, id, record, files {name: bytes}, digest), read whole
    under the store's lock (AssetStore.capture: every file held to its record)."""
    record, files, digest = store.capture('model', aid)
    return dict(kind='model', id=aid, record=record, files=files, digest=digest)


def material_content(store, aid):
    """A material made from pictures as a bundle carries it (model_content's form)."""
    record, files, digest = store.capture('material', aid)
    return dict(kind='material', id=aid, record=record, files=files, digest=digest)


def look_content(store, aid):
    """A saved look as a bundle carries it (model_content's form; it keeps no files)."""
    record = store.load('look', aid)
    return dict(kind='look', id=aid, record=record, files={}, digest=asset_store.content_digest('look', record, {}))


def material_ids(document, store=None):
    """The materials from pictures a prefab's or a project's zones name, and those the slots of the models it places
    are bound to (read from `store` where given), by id, in order."""
    out = [i for (k, i) in asset_pins.references(document) if k == 'material']
    for aid in model_ids(document) if store is not None else ():
        try:
            record = store.load('model', aid)
        except ProjectError:
            continue
        for ref in _slot_materials(record):
            if ref not in out:
                out.append(ref)
    return out


def _slot_materials(record):
    return [s['material']['asset'] for s in record.get('slots') or []
            if isinstance(s, dict) and isinstance(s.get('material'), dict) and 'asset' in s['material']]


def _entry_files(entries):
    return [dict(path=name, role=role, bytes=len(data), sha256=_sha(data)) for name, role, data in entries]


def write(contents, missing=(), *, selected=None):
    """(the bundle's bytes, its manifest) of `contents` ([model_content's, or dict(kind='prefab', id, document)]) and
    the dependencies left out (`missing`: [dict(kind, id, by, words)]). A pack passes the selected kind/id keys."""
    from version import VERSION
    rows, entries = [], []
    for c in contents:
        if c['kind'] in ('model', 'material', 'look'):
            record, aid = c['record'], c['id']
            folder, own = {'model': ('models', 'asset.json'), 'material': ('materials', 'material.json'),
                           'look': ('looks', 'look.json')}[c['kind']]
            files = [('%s/%s/%s' % (folder, aid, own), 'record', record_bytes(record))]
            files += [('%s/%s/%s' % (folder, aid, name), record['files'][name]['role'], c['files'][name])
                      for name in sorted(record.get('files') or {})]
            rows.append(dict(kind=c['kind'], id=aid, revision=record['revision'], name=record['name'], digest=c['digest'],
                             licence=record.get('licence'), credits=record.get('credits'), files=_entry_files(files)))
        elif c['kind'] == 'prefab':
            doc = c['document']
            files = [('prefabs/%s.json' % c['id'], 'record', record_bytes(doc))]
            uses = [dict(kind=k, id=i, revision=max(revs)) for (k, i), revs in asset_pins.references(doc).items()]
            rows.append(dict(kind='prefab', id=c['id'], revision=doc.get('revision'), name=doc.get('name'), uses=uses,
                             files=_entry_files(files)))
        else:
            raise ValueError('a bundle carries models, materials, looks and prefabs, not %r' % c['kind'])
        entries += [(name, data) for name, _, data in files]
    readme = _readme(rows, missing, VERSION).encode('utf-8')
    version = 2 if sum(r['kind'] == 'look' for r in rows) > 1 else 1
    manifest = dict(schema=SCHEMA, bundleVersion=version, editor=VERSION,
                    readme=dict(path=README, bytes=len(readme), sha256=_sha(readme)), contents=rows,
                    missing=[dict(m) for m in missing])
    if selected is not None:
        manifest['selected'] = list(selected)
    entries += [(README, readme), (MANIFEST, (json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8'))]
    return stored_zip(entries), manifest


def _readme(rows, missing, version):
    lines = ['XCOM Map Workshop bundle', '', 'Made by XCOM Map Workshop %s. Import it on the Open window\'s Assets or '
             'Prefabs side (Import..., or drop it on the window): it is checked whole before anything is kept.' % version, '',
             'What it holds:']
    for r in rows:
        if r['kind'] in ('model', 'material', 'look'):
            lines.append('  %s %s, "%s" (revision %s)' % (r['kind'], r['id'], r['name'], r['revision']))
            lines.append('    licence: %s' % (r.get('licence') or 'none given'))
            lines.append('    credits: %s' % (r.get('credits') or 'none given'))
        else:
            lines.append('  prefab "%s" (revision %s), placing %s' % (r['name'], r['revision'], ', '.join(
                u['id'] for u in r['uses']) or 'no models'))
    for m in missing:
        lines.append('  left out: %s %s (%s)' % (m['kind'], m['id'], m.get('words') or 'not in the library it came from'))
    lines += ['', 'Check that you may pass on what it holds: its licences and credits are as their makers gave them.', '']
    return '\r\n'.join(lines)


def model_ids(document):
    """The models a prefab or a project places, by id, in order."""
    return [i for (k, i) in asset_pins.references(document) if k == 'model']


def of_prefab(prefab_store, store, prefab_id, with_models=True):
    """(the bundle's bytes, its manifest) of a prefab of `prefab_store` with every model it places that `store` holds
    (each once); one it lacks is named in the manifest's `missing`. Without `with_models`, the prefab alone, its models
    named as missing."""
    document = prefab_store.load(prefab_id)
    contents, missing = [], []
    for aid in model_ids(document):
        placed = sum(1 for p in document.get('pieces') or [] if _model_of(p) == aid)
        if not with_models:
            missing.append(dict(kind='model', id=aid, by=prefab_id, words='left out: the prefab names it by id only'))
            continue
        try:
            contents.append(model_content(store, aid))
        except ProjectError as error:
            missing.append(dict(kind='model', id=aid, by=prefab_id, placements=placed,
                                words='the library it came from can\'t give it (%s)' % error.message))
    _with_wrecks(store, contents, missing)
    # (the materials from pictures its zones name and its models' slots are bound to, their wrecks' too, each once)
    ids = list(material_ids(document, store if with_models else None))
    for c in [c for c in contents if c['kind'] == 'model']:
        ids += [ref for ref in _slot_materials(c['record']) if ref not in ids]
    for aid in ids:
        if not with_models:
            missing.append(dict(kind='material', id=aid, by=prefab_id, words='left out: the prefab names it by id only'))
            continue
        _carry_material(store, aid, prefab_id, contents, missing)
    contents.append(dict(kind='prefab', id=prefab_id, document=document))
    return write(contents, missing)


def _carry_material(store, aid, by, contents, missing):
    if any(c['kind'] == 'material' and c['id'] == aid for c in contents):
        return
    try:
        contents.append(material_content(store, aid))
    except ProjectError as error:
        missing.append(dict(kind='material', id=aid, by=by,
                            words='the library it came from can\'t give it (%s)' % error.message))


def _model_of(piece):
    g = piece.get('generated') if isinstance(piece, dict) else None
    if isinstance(g, dict) and g.get('kind') == 'model' and isinstance(g.get('model'), dict):
        return g['model'].get('asset')
    return None


def of_model(store, aid):
    """(the bundle's bytes, its manifest) of one model, with the model it leaves as its wreck where it breaks and the
    materials from pictures its slots (its wreck's too) are bound to."""
    contents, missing = [model_content(store, aid)], []
    _with_wrecks(store, contents, missing)
    for c in [c for c in contents if c['kind'] == 'model']:
        for ref in _slot_materials(c['record']):
            _carry_material(store, ref, c['id'], contents, missing)
    return write(contents, missing)


def of_material(store, aid):
    """(the bundle's bytes, its manifest) of one material made from pictures."""
    return write([material_content(store, aid)])


def of_look(store, aid):
    """(the bundle's bytes, its manifest) of one saved look, with the materials from pictures it names before it (the
    game's go by name); one the library can't give named in `missing` (a wall given the look draws its look's own
    material there until it is imported)."""
    import saved_looks
    look = look_content(store, aid)
    contents, missing = [], []
    for mid in saved_looks.assets_of(look['record'].get('choices')):
        _carry_material(store, mid, aid, contents, missing)
    return write(contents + [look], missing)


def _with_wrecks(store, contents, missing):
    """The wreck of each breaking model of `contents` (asset_breaks.wreck_of) put before it, once; one the library
    can't give named in `missing` (the model then breaks leaving nothing where it is imported, until it is there)."""
    import asset_breaks
    held = {c['id'] for c in contents if c['kind'] == 'model'}
    for c in [c for c in contents if c['kind'] == 'model']:
        wid = asset_breaks.wreck_of(c['record'])
        if not wid or wid in held:
            continue
        held.add(wid)
        try:
            contents.insert(contents.index(c), model_content(store, wid))
        except ProjectError as error:
            missing.append(dict(kind='model', id=wid, by=c['id'], wreckOf=c['id'],
                                words='%s\'s wreck, which the library it came from can\'t give (%s): it breaks and leaves '
                                      'nothing until a model %s is there' % (c['id'], error.message.rstrip('.'), wid)))


def summary(manifest):
    """What an export holds, for the window that offers it: each asset's kind, id, name, revision and bytes; what is
    left out; the bundle's bytes counted from its files."""
    rows = [dict(kind=r['kind'], id=r['id'], name=r['name'], revision=r['revision'],
                 bytes=sum(f['bytes'] for f in r['files'])) for r in manifest['contents']]
    return dict(contents=rows, missing=manifest['missing'], bytes=sum(r['bytes'] for r in rows))


# ---------------------------------------------------------------- reading

def _read_entry(z, info, most):
    """Apply the same bounded read to every entry, including the manifest itself."""
    if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) or info.flag_bits & 1:
        raise BundleRefused('bundle-zip', '%s is packed in a way this editor does not read' % info.filename[:80],
                            where=info.filename[:80])
    out, n = bytearray(), 0
    try:
        with z.open(info) as f:
            while True:
                chunk = f.read(CHUNK)
                if not chunk:
                    break
                n += len(chunk)
                if n > most:
                    raise BundleRefused('bundle-size', '%s holds more than its manifest says (%d bytes)' % (info.filename, most),
                                        where=info.filename)
                out += chunk
    except (zipfile.BadZipFile, EOFError, OSError, ValueError, RuntimeError, zlib.error) as error:
        raise BundleRefused('bundle-zip', '%s could not be read whole (%s)' % (info.filename[:80], error),
                            where=info.filename[:80], remedy='Get a fresh copy of the ZIP and import it again.') from None
    return bytes(out)


def _json(data, what):
    try:
        value = json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        raise BundleRefused('bundle-json', '%s is not JSON (%s)' % (what, error), where=what)
    return value


def _manifest_of(z, names):
    info = names.get(MANIFEST.lower())
    if info is None:
        raise BundleRefused('bundle-manifest', 'it holds no %s: it is no XCOM Map Workshop bundle' % MANIFEST,
                            remedy='Export the asset or the prefab from the editor (Export on the Open window), and import '
                                   'that file; a model\'s own .glb is imported as it is.')
    if info.file_size > RECORD_BYTES:
        raise BundleRefused('bundle-size', 'its manifest is %d bytes, more than the %d a manifest may be'
                            % (info.file_size, RECORD_BYTES), where=MANIFEST)
    m = _json(_read_entry(z, info, RECORD_BYTES), MANIFEST)
    if not isinstance(m, dict) or m.get('schema') != SCHEMA:
        raise BundleRefused('bundle-manifest', 'its manifest is not an XCOM Map Workshop bundle\'s', where=MANIFEST)
    version = m.get('bundleVersion')
    if isinstance(version, int) and not isinstance(version, bool) and version > BUNDLE_VERSION:
        raise BundleRefused('bundle-newer', 'it was made by a newer editor (bundle version %d; this editor reads %d)'
                            % (version, BUNDLE_VERSION), where=MANIFEST,
                            remedy='Update XCOM Map Workshop to the version that made it (%s), then import it again.'
                            % str(m.get('editor'))[:20])
    if type(version) is not int or version not in (1, 2):
        raise BundleRefused('bundle-manifest', 'its manifest\'s version %r is not one this editor reads' % version,
                            where=MANIFEST)
    contents = m.get('contents')
    if not isinstance(contents, list) or not 1 <= len(contents) <= CONTENTS:
        raise BundleRefused('bundle-manifest', 'its manifest lists no contents, or more than %d' % CONTENTS, where=MANIFEST)
    return m


def _declared(m):
    """{entry name: (row or None for the readme, file)} of every file the manifest declares, each checked for form."""
    out = {}

    def add(row, f, what):
        if not isinstance(f, dict) or not isinstance(f.get('path'), str):
            raise BundleRefused('bundle-manifest', '%s names a file that is not a record of its path' % what, where=MANIFEST)
        size, sha = f.get('bytes'), f.get('sha256')
        if isinstance(size, bool) or not isinstance(size, int) or not 0 <= size <= model_file.FILE_BYTES \
                or not isinstance(sha, str) or not SHA.fullmatch(sha):
            raise BundleRefused('bundle-manifest', '%s gives %s no size or no SHA-256' % (what, f['path'][:80]), where=MANIFEST)
        key = f['path'].lower()
        if key in out or key == MANIFEST.lower():
            raise BundleRefused('bundle-twice', '%s is named twice' % f['path'][:80], where=f['path'][:80])
        out[key] = (row, f)

    readme = m.get('readme')
    if readme is not None:
        add(None, readme, 'its readme')
        if readme['path'] != README:
            raise BundleRefused('bundle-name', 'its readme is not %s' % README, where=MANIFEST)
    ids = set()
    for k, row in enumerate(m['contents']):
        what = 'its content %d' % (k + 1)
        if not isinstance(row, dict):
            raise BundleRefused('bundle-manifest', '%s is not a record' % what, where=MANIFEST)
        kind = row.get('kind')
        if kind not in KINDS:
            raise BundleRefused('bundle-kind', 'it holds %s %r, which this editor does not take (it takes %s)' % (
                'an asset of kind', str(kind)[:40], ' and '.join(KINDS)), where=MANIFEST,
                remedy='Update XCOM Map Workshop: a newer editor takes it. Its models and prefabs can be exported again '
                       'without it.')
        problem = asset_refs.id_problem(row.get('id')) if kind in ('model', 'material', 'look') else (
            None if isinstance(row.get('id'), str) and ID.fullmatch(row['id']) else (0, 'it is not a prefab\'s id'))
        if problem:
            raise BundleRefused('bundle-id', '%s\'s id %r can\'t be taken: %s' % (what, str(row.get('id'))[:80], problem[1]),
                                where=MANIFEST)
        key = (kind, row['id'])
        if key in ids:
            raise BundleRefused('bundle-twice', 'it lists %s %s twice' % key, where=MANIFEST)
        ids.add(key)
        files = row.get('files')
        if not isinstance(files, list) or not 1 <= len(files) <= asset_store.MAX_FILES + 1:
            raise BundleRefused('bundle-manifest', '%s lists no files, or too many' % what, where=MANIFEST)
        for f in files:
            add(row, f, what)
            path = f['path']
            form = {'model': MODEL_PATH, 'material': MATERIAL_PATH, 'look': LOOK_PATH}.get(kind, PREFAB_PATH).fullmatch(path)
            if not form or form.group(1) != row['id']:
                raise BundleRefused('bundle-name', 'it names a file %r that is not one of %s %s\'s' % (
                    path[:80], kind, row['id']), where=path[:80])
        if kind in asset_store.RECORD:
            record = '%s/%s/%s' % (asset_store.FOLDERS[kind], row['id'], asset_store.RECORD[kind])
            if not any(f['path'] == record for f in files):
                raise BundleRefused('bundle-lacks', 'it does not list %s' % record, where=MANIFEST)
    return out


def read(path, most_bytes=None):
    """The bundle at `path` checked whole (the module's notes): dict(manifest, models: [dict(id, row, record, files
    {name: bytes}, digest, model (model_file.read's), facts)], prefab: dict(id, row, document) or None, readme). Refuses
    the whole bundle (BundleRefused) at the first fault."""
    path = Path(path)
    try:
        size = path.stat().st_size
    except OSError as error:
        raise ProjectError(404, 'The bundle can\'t be read: %s.' % error, code='missing') from None
    if most_bytes is not None and size > most_bytes:
        raise BundleRefused('bundle-size', 'it is %d bytes, more than the %d a bundle may be' % (size, most_bytes))
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, EOFError, ValueError) as error:
        raise BundleRefused('bundle-zip', 'it is not a whole zip file (%s): it may have been cut short on the way' % error,
                            remedy='Copy or download the bundle again from where it came from, then import it.') from None
    with z:
        infos = z.infolist()
        if len(infos) > ENTRIES:
            raise BundleRefused('bundle-entries', 'it holds %d entries, more than the %d a bundle may' % (len(infos), ENTRIES),
                                limit=ENTRIES, found=len(infos))
        names = {}
        for info in infos:
            key = info.filename.lower()
            if key in names:
                raise BundleRefused('bundle-twice', 'it holds %s twice' % info.filename[:80], where=info.filename[:80])
            names[key] = info
        m = _manifest_of(z, names)
        declared = _declared(m)
        extra = sorted(info.filename for key, info in names.items() if key != MANIFEST.lower() and key not in declared)
        if extra:
            raise BundleRefused('bundle-undeclared', 'it holds %s, which its manifest does not name' % ', '.join(
                e[:80] for e in extra[:4]), where=extra[0][:80])
        lacking = sorted(f['path'] for key, (_, f) in declared.items() if key not in names)
        if lacking:
            raise BundleRefused('bundle-lacks', 'it lacks %s, which its manifest names' % ', '.join(l[:80] for l in lacking[:4]),
                                where=lacking[0][:80])
        total = sum(f['bytes'] for _, f in declared.values())
        if total > EXPANDED:
            raise BundleRefused('bundle-size', 'its files come to %d bytes, more than the %d a bundle may hold'
                                % (total, EXPANDED), limit=EXPANDED, found=total)
        data = {}
        for key, (row, f) in declared.items():
            info = names[key]
            most = RECORD_BYTES if f['path'].endswith(('asset.json', 'material.json', 'look.json', README)) else \
                PREFAB_BYTES if row is not None and row['kind'] == 'prefab' else model_file.FILE_BYTES
            if f['bytes'] > most:
                raise BundleRefused('bundle-size', '%s is %d bytes, more than the %d such a file may be' % (
                    f['path'][:80], f['bytes'], most), where=f['path'][:80], limit=most, found=f['bytes'])
            if info.file_size != f['bytes']:
                raise BundleRefused('bundle-size', '%s is %d bytes, not the %d its manifest says' % (
                    f['path'][:80], info.file_size, f['bytes']), where=f['path'][:80])
            got = _read_entry(z, info, f['bytes'])
            if len(got) != f['bytes'] or _sha(got) != f['sha256']:
                raise BundleRefused('bundle-digest', '%s is not the file its manifest names (its bytes or its SHA-256 '
                                    'differ)' % f['path'][:80], where=f['path'][:80])
            data[f['path']] = got
    models, materials, looks, prefab = [], [], [], None
    for row in m['contents']:
        if row['kind'] == 'model':
            models.append(_model(row, data))
        elif row['kind'] == 'material':
            materials.append(_material(row, data))
        elif row['kind'] == 'look':
            looks.append(_look(row, data))
        elif prefab is not None:
            raise BundleRefused('bundle-prefabs', 'it holds more than one prefab', where=MANIFEST)
        else:
            prefab = _prefab(row, data)
    missing = m.get('missing') or []
    if not isinstance(missing, list) or len(missing) > CONTENTS:
        raise BundleRefused('bundle-manifest', 'its list of what was left out is not a list', where=MANIFEST)
    if len(looks) > 1 and m['bundleVersion'] == 1:
        raise BundleRefused('bundle-looks', 'a version 1 bundle can only carry one saved look', where=MANIFEST,
                            remedy='Use Export pack… in Open → Assets to send several looks together.')
    if looks and prefab is not None:
        raise BundleRefused('bundle-looks', 'it holds both saved looks and a prefab', where=MANIFEST,
                            remedy='Export the prefab and the saved looks separately.')
    if 'selected' in m:
        import asset_packs
        if prefab is not None:
            raise BundleRefused('bundle-kind', 'an asset pack cannot include a prefab', where=MANIFEST)
        asset_packs.check_incoming(m, models + materials + looks)
    return dict(manifest=m, models=models, materials=materials, looks=looks, prefab=prefab, readme=data.get(README))


def _model(row, data):
    aid = row['id']
    where = 'its model %s' % aid
    record = _json(data['models/%s/asset.json' % aid], 'models/%s/asset.json' % aid)
    try:
        asset_store.validate('model', record, aid)
    except ProjectError as error:
        if error.extra.get('code') == 'newer':
            raise BundleRefused('bundle-newer', 'its model %s was saved by a newer editor (model schema %s)' % (
                aid, error.extra.get('schemaVersion')), where=where,
                remedy='Update XCOM Map Workshop to the version that made it, then import it again.') from None
        raise BundleRefused('bundle-record', 'its model %s\'s record is not one this editor takes: %s' % (aid, error.message),
                            where=where) from None
    files = {f['path'][len('models/%s/' % aid):]: f for f in row['files'] if not f['path'].endswith('/asset.json')}
    named = record.get('files') or {}
    if sorted(files) != sorted(named) or any(named[n]['bytes'] != f['bytes'] or named[n]['sha256'] != f['sha256']
                                             for n, f in files.items()):
        raise BundleRefused('bundle-record', 'its model %s carries other files than its record names' % aid, where=where)
    kept = {name: data['models/%s/%s' % (aid, name)] for name in files}
    try:
        model = model_file.read(kept['model.glb'])
        model_file.verify_pictures(model)
    except model_file.ModelError as error:
        raise BundleRefused(error.code, 'its model %s does not read: %s' % (aid, error.message), where='%s: %s' % (where, error.where),
                            remedy=error.remedy or REMEDY) from None
    try:
        asset_store._same_slots(record, [s if s >= 0 else None for s in model['slots']])
        asset_store._same_detail(record, model)
    except ProjectError as error:
        raise BundleRefused('bundle-record', 'its model %s\'s record does not fit its file: %s' % (aid, error.message),
                            where=where) from None
    digest = asset_store.content_digest('model', record, {n: _sha(b) for n, b in kept.items()})
    if row.get('digest') != digest:
        raise BundleRefused('bundle-digest', 'its model %s is not the model its manifest names (its content digest '
                            'differs)' % aid, where=where)
    return dict(id=aid, row=row, record=record, files=kept, digest=digest, model=model)


def _material(row, data):
    """A material made from pictures, checked as a model is: its record by the store's validator, its files the
    record's, each picture's kind and sides by the one reader (material_assets.check_picture), its content digest."""
    import material_assets
    aid = row['id']
    where = 'its material %s' % aid
    record = _json(data['materials/%s/material.json' % aid], 'materials/%s/material.json' % aid)
    try:
        asset_store.validate('material', record, aid)
    except ProjectError as error:
        if error.extra.get('code') == 'newer':
            raise BundleRefused('bundle-newer', 'its material %s was saved by a newer editor (material schema %s)' % (
                aid, error.extra.get('schemaVersion')), where=where,
                remedy='Update XCOM Map Workshop to the version that made it, then import it again.') from None
        raise BundleRefused('bundle-record', 'its material %s\'s record is not one this editor takes: %s' % (
            aid, error.message), where=where) from None
    files = {f['path'][len('materials/%s/' % aid):]: f for f in row['files'] if not f['path'].endswith('/material.json')}
    named = record.get('files') or {}
    if sorted(files) != sorted(named) or any(named[n]['bytes'] != f['bytes'] or named[n]['sha256'] != f['sha256']
                                             for n, f in files.items()):
        raise BundleRefused('bundle-record', 'its material %s carries other files than its record names' % aid, where=where)
    kept = {name: data['materials/%s/%s' % (aid, name)] for name in files}
    for name, picture in sorted(kept.items()):
        try:
            material_assets.check_picture(name, picture)
        except ProjectError as error:
            raise BundleRefused(error.extra.get('code') or 'bundle-record', 'its material %s\'s picture %s does not read: '
                                '%s' % (aid, name, error.message), where='%s: %s' % (where, name)) from None
    digest = asset_store.content_digest('material', record, {n: _sha(b) for n, b in kept.items()})
    if row.get('digest') != digest:
        raise BundleRefused('bundle-digest', 'its material %s is not the material its manifest names (its content digest '
                            'differs)' % aid, where=where)
    return dict(id=aid, row=row, record=record, files=kept, digest=digest)


def _look(row, data):
    """A saved look, checked as a material is: its record by the store's validator (saved_looks.py's rule), no file but
    its record, its content digest."""
    aid = row['id']
    where = 'its look %s' % aid
    record = _json(data['looks/%s/look.json' % aid], 'looks/%s/look.json' % aid)
    try:
        asset_store.validate('look', record, aid)
    except ProjectError as error:
        if error.extra.get('code') == 'newer':
            raise BundleRefused('bundle-newer', 'its look %s was saved by a newer editor (look schema %s)' % (
                aid, error.extra.get('schemaVersion')), where=where,
                remedy='Update XCOM Map Workshop to the version that made it, then import it again.') from None
        raise BundleRefused('bundle-record', 'its look %s\'s record is not one this editor takes: %s' % (aid, error.message),
                            where=where) from None
    if len(row['files']) != 1 or record.get('files'):
        raise BundleRefused('bundle-record', 'its look %s carries files: a look keeps none' % aid, where=where)
    digest = asset_store.content_digest('look', record, {})
    if row.get('digest') != digest:
        raise BundleRefused('bundle-digest', 'its look %s is not the look its manifest names (its content digest differs)'
                            % aid, where=where)
    return dict(id=aid, row=row, record=record, files={}, digest=digest)


def _prefab(row, data):
    import prefabs
    pid = row['id']
    document = _json(data['prefabs/%s.json' % pid], 'prefabs/%s.json' % pid)
    try:
        prefabs.validate(document, pid)
    except ProjectError as error:
        if error.extra.get('schemaVersion') is not None and not error.extra.get('stale'):
            raise BundleRefused('bundle-newer', 'its prefab was saved by a newer editor: %s' % error.message,
                                where='its prefab', remedy='Update XCOM Map Workshop to the version that made it, then '
                                                           'import it again.') from None
        raise BundleRefused('bundle-record', 'its prefab is not one this editor takes: %s' % error.message,
                            where='its prefab') from None
    if document.get('id') != pid:
        raise BundleRefused('bundle-record', 'its prefab\'s id is not its file\'s', where='its prefab')
    return dict(id=pid, row=row, document=document)


__all__ = ['BUNDLE_VERSION', 'BundleRefused', 'EXPANDED', 'KINDS', 'SCHEMA', 'look_content', 'material_content', 'material_ids',
           'model_content', 'model_ids', 'of_look', 'of_material', 'of_model', 'of_prefab', 'read', 'record_bytes',
           'stored_zip', 'summary', 'write']
