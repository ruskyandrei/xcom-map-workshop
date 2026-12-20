"""Which revision of each of the user's assets a Build uses (the asset library plan, 4.4): the assets a project or a
prefab names, captured once per build attempt into a folder of their own beside the project's snapshot, so no later
stage opens the live assets folder, and the table of what was captured, which the manifest keeps and which says, later,
whether the build still matches the store.

    capture(store, document, dest)      every asset `document` names (its added pieces' and a prefab's pieces' models:
                                        references) read whole under one hold of the store's lock (AssetStore.capture),
                                        so no save can come between two of them, and written to `dest`:
                                          dest/pins.json                   the table (PINS_SCHEMA, PINS_VERSION)
                                          dest/models/<id>/asset.json      the record as it was read
                                          dest/models/<id>/<file>          its files, as they were read
                                        An asset the store lacks, of a newer editor, unreadable or damaged is a row of
                                        its state and why: the compiler leaves its pieces out with that reason, and the
                                        project keeps its reference. A store busy with another program's write is waited
                                        for TRIES times, then the capture fails (nothing is ever mixed across revisions).
                                        `store` None: no assets folder is set, and every asset named is `missing`.
                                        `edit(kind, id, record)`: the record as captured, changed before it is written
                                        and digested (Bake preview's draft with its unsaved edits: bake_preview.py); the
                                        files stay as read
                                        The capture follows a model's reference to its wreck (asset_breaks.py): the
                                        wreck is captured with it, under the same hold, its row's `wreckOf` naming
                                        the models that leave it (and `named` the revisions the document names of it
                                        itself, none for a wreck only), so a build goes stale when the wreck changes;
                                        and a capture with a model that breaks keeps the break presets' version
                                        (`breakPresets`), so a build of another table of presets is stale too.
    Pins(folder)                        a captured folder read back: `rows`, `row(kind, id)`, `model(id)` (the record,
                                        the .glb's bytes and the content digest, each file's SHA-256 checked again),
                                        `geometry(id, cache)` (asset_model.cached), `table()` (what the manifest keeps),
                                        `digest()` (a SHA-256 over the canonical table: what the captured digest adds)
    pinned_folder(path)                 whether a folder is a capture (holds pins.json) rather than a store
    changes(table, store)               the one judgement of a build against the store: every asset whose content
                                        (asset_store.content_digest) or state differs now from the build's table, each
                                        with the words that name it; [] while the build is current. Tactical Preview's
                                        source check, the baked light's "as built" test, Play's and the queue's identity
                                        checks and install and pack updates all ask it.
    stale_words(found)                  one sentence naming the changed assets

A row: {kind, id, state: ok | missing | newer | unreadable | damaged, named: [the revisions the document names],
revision, digest, files: {name: SHA-256}} (revision, digest and files only when ok), `reason` when not ok, and
`wreckOf` [model ids] for a model captured as another's wreck.

The folder is the build's own: written once, read by the compiler, the copy tool and the manifest, removed with the
build's snapshot or work folder.
"""
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
import asset_breaks  # noqa: E402
import asset_refs  # noqa: E402
import atomic_files  # noqa: E402
from projects import ProjectError  # noqa: E402

paths.use('bake')

PINS = 'pins.json'
PINS_SCHEMA = 'xcom-map-workshop/asset-pins'
PINS_VERSION = 1
KINDS = ('model', 'material')
FOLDERS = dict(model='models', material='materials')
TRIES, WAIT = 3, 2.0
STATES = ('ok', 'missing', 'newer', 'unreadable', 'damaged')


class PinError(ValueError):
    """A captured folder that can't be read, or an asset in it that is not as its row names: `code`, words."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def references(document):
    """{(kind, id): sorted revisions named} of every model a project (`added`) or a prefab (`pieces`) names, by a
    request asset_refs.model_problem takes, and every material from pictures its made pieces' zones name
    (made_materials: {asset, revision}). A malformed request is the compiler's to leave out; it names nothing. The
    materials the captured models' slots name are captured with them (capture)."""
    import made_materials
    out = {}
    for rec in list(document.get('added') or []) + list(document.get('pieces') or []):
        for ref in made_materials.paint_sources(rec):
            out.setdefault(('material', ref['asset']), set()).add(ref['revision'])
        g = rec.get('generated') if isinstance(rec, dict) else None
        if not isinstance(g, dict):
            continue
        if g.get('kind') in made_materials.KINDS and not made_materials.problem(g):
            for _, entry in made_materials.named(g):
                ref = made_materials.asset_of(entry)
                if ref:
                    out.setdefault(('material', ref['asset']), set()).add(ref['revision'])
        if g.get('kind') != 'model' or asset_refs.model_problem(g):
            continue
        out.setdefault(('model', g['model']['asset']), set()).add(g['model']['revision'])
    return {k: sorted(v) for k, v in sorted(out.items())}


def _slot_materials(record):
    """{(material, id): revisions} the slots of a model's record name ({asset, revision})."""
    out = {}
    for slot in record.get('slots') or []:
        ref = slot.get('material') if isinstance(slot, dict) else None
        if isinstance(ref, dict) and 'asset' in ref and not asset_refs.reference_problem(ref, 'material'):
            out.setdefault(('material', ref['asset']), set()).add(ref['revision'])
    return out


def _state_of(error):
    code = error.extra.get('code')
    if error.status == 404 or code == 'missing':
        return 'missing'
    if code in ('newer', 'damaged'):
        return code
    return 'unreadable'


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def capture(store, document, dest, tries=TRIES, wait=WAIT, edit=None):
    """The assets `document` names, captured into `dest` (the module's notes): a Pins of it."""
    refs = references(document)
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    rows, kept, presets = [], {}, None
    for attempt in range(max(1, tries)):
        rows, kept, presets = [], {}, None
        try:
            if store is None:
                for (kind, aid), named in refs.items():
                    rows.append(dict(kind=kind, id=aid, state='missing', named=named,
                                     reason='no assets folder is set for this editor (its settings name none)'))
                break
            # (one hold of the lock over every asset: the store's lock is reentrant within a thread, so each
            # capture inside it reads under the same hold, and no save of another program comes between two)
            with store.locked(reading=True):
                queue, wrecks = list(refs.items()), {}
                at = 0
                while at < len(queue):
                    (kind, aid), named = queue[at]
                    at += 1
                    try:
                        record, files, digest = store.capture(kind, aid)
                        if edit is not None:
                            from asset_store import content_digest
                            record = edit(kind, aid, record)
                            digest = content_digest(kind, record, {n: _sha(b) for n, b in files.items()})
                    except ProjectError as error:
                        if error.extra.get('code') == 'busy':
                            raise
                        rows.append(dict(kind=kind, id=aid, state=_state_of(error), named=named, reason=error.message))
                        continue
                    rows.append(dict(kind=kind, id=aid, state='ok', named=named, revision=record['revision'],
                                     digest=digest, files={n: _sha(b) for n, b in sorted(files.items())}))
                    kept[(kind, aid)] = (record, files)
                    # (the materials a model's slots name, a wreck's too, captured with it under the same hold)
                    for key, revisions in (_slot_materials(record) if kind == 'model' else {}).items():
                        _enqueue(queue, at, key, revisions)
                    if isinstance(record.get('breaks'), dict):
                        # (a model that breaks: its wreck captured with it, once however many models leave it)
                        presets = _presets_version()
                        w = asset_breaks.wreck_of(record)
                        if w:
                            wrecks.setdefault(w, []).append(aid)
                            _enqueue(queue, at, ('model', w), ())
                for r in rows:
                    if r['kind'] == 'model' and r['id'] in wrecks:
                        r['wreckOf'] = sorted(wrecks[r['id']])
                rows.sort(key=lambda r: (r['kind'], r['id']))
            break
        except ProjectError as error:
            if error.extra.get('code') != 'busy' or attempt + 1 >= tries:
                raise
            time.sleep(wait)
    for (kind, aid), (record, files) in kept.items():
        folder = dest / FOLDERS[kind] / aid
        folder.mkdir(parents=True, exist_ok=True)
        atomic_files.write_text(folder / 'asset.json', json.dumps(record, indent=1, sort_keys=True) + '\n')
        for name, data in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)       # (a model's source/ files)
            atomic_files.write_bytes(folder / name, data)
    table = dict(schema=PINS_SCHEMA, version=PINS_VERSION, rows=rows, **({'breakPresets': presets} if presets else {}))
    atomic_files.write_text(dest / PINS, json.dumps(table, indent=1, sort_keys=True) + '\n')
    return Pins(dest)


def _enqueue(queue, at, key, revisions):
    """Queue the asset `key` that a captured one brings with it (a slot's material, a wreck) unless it is captured
    already (before `at`); one still to come takes these revisions among those it is named at."""
    for k in range(len(queue)):
        if queue[k][0] == key:
            if k >= at and revisions:
                queue[k] = (key, sorted(set(queue[k][1]) | set(revisions)))
            return
    queue.append((key, sorted(revisions)))


def _presets_version():
    import break_presets
    return break_presets.VERSION


def pinned_folder(path):
    """Whether `path` is a capture (it holds pins.json), not an assets folder."""
    return path is not None and (Path(path) / PINS).is_file()


def empty_table():
    return dict(schema=PINS_SCHEMA, version=PINS_VERSION, rows=[])


def canonical(rows):
    """The rows as the digest reads them: sorted, without `named` (the revisions a document names say nothing of the
    content built), `wreckOf` (which models leave a wreck is their content's) and `reason` (words)."""
    keep = [{k: v for k, v in r.items() if k not in ('named', 'reason', 'wreckOf')} for r in rows]
    return json.dumps(sorted(keep, key=lambda r: (r['kind'], r['id'])), sort_keys=True, separators=(',', ':'))


def table_digest(rows):
    return hashlib.sha256(b'xcom-map-workshop asset pins 1\0' + canonical(rows).encode('utf-8')).hexdigest()


class Pins:
    """A captured folder (capture's), read back; every file read is checked against its row."""

    def __init__(self, folder, cache=None):
        self.folder = Path(folder) if folder is not None else None
        self.cache = cache          # the viewer cache, where asset_model keeps geometry (None: made each time)
        self._kept = {}
        self.break_presets = None   # the break presets' version a capture with a model that breaks keeps
        if self.folder is None:
            self.rows = []
            return
        try:
            table = json.loads((self.folder / PINS).read_text(encoding='utf-8'))
        except (OSError, ValueError) as error:
            raise PinError('pins', 'the build\'s captured assets can\'t be read (%s)' % error) from None
        if not isinstance(table, dict) or table.get('schema') != PINS_SCHEMA or table.get('version') != PINS_VERSION \
                or not isinstance(table.get('rows'), list):
            raise PinError('pins', 'the build\'s captured assets are not a table this editor reads')
        for r in table['rows']:
            if not isinstance(r, dict) or r.get('kind') not in KINDS or asset_refs.id_problem(r.get('id')) \
                    or r.get('state') not in STATES:
                raise PinError('pins', 'the build\'s captured assets hold a row this editor can\'t read')
        self.rows = table['rows']
        self.break_presets = table.get('breakPresets')


    def row(self, kind, aid):
        return next((r for r in self.rows if r['kind'] == kind and r['id'] == aid), None)

    def table(self):
        """What the manifest keeps: the rows, the digest over them and the tools whose versions shape what is built."""
        import asset_model
        return dict(version=PINS_VERSION, digest=table_digest(self.rows), rows=[dict(r) for r in self.rows],
                    tools=dict(assetModel=asset_model.ASSET_MODEL_VERSION,
                               **({'breakPresets': self.break_presets} if self.break_presets else {})))

    def digest(self):
        return table_digest(self.rows)

    def model(self, aid):
        """dict(record, data, digest, row) of the captured model `aid`; PinError where it was not captured (its row's
        state and reason) or its files are not those its row names."""
        if aid in self._kept:
            return self._kept[aid]
        row = self.row('model', aid)
        if row is None:
            raise PinError('missing', 'the asset %s was not captured for this build' % aid)
        if row['state'] != 'ok':
            raise PinError(row['state'], row.get('reason') or 'the asset %s is %s' % (aid, row['state']))
        folder = self.folder / FOLDERS['model'] / aid
        try:
            record = json.loads((folder / 'asset.json').read_text(encoding='utf-8'))
            files = {name: (folder / name).read_bytes() for name in row['files']}
        except (OSError, ValueError) as error:
            raise PinError('damaged', 'the captured asset %s can\'t be read (%s)' % (aid, error)) from None
        for name, data in files.items():
            if _sha(data) != row['files'][name]:
                raise PinError('damaged', 'the captured asset %s\'s %s is not the file it was captured as' % (aid, name))
        import asset_store
        if asset_store.content_digest('model', record, {n: _sha(b) for n, b in files.items()}) != row['digest']:
            raise PinError('damaged', 'the captured asset %s is not the content it was captured as' % aid)
        out = dict(record=record, data=files.get('model.glb'), digest=row['digest'], row=row)
        self._kept[aid] = out
        return out

    def material(self, aid):
        """dict(record, files {name: bytes}, digest, row) of the captured material `aid` (a material from pictures),
        each file checked against its row; PinError as model's."""
        key = ('material', aid)
        if key in self._kept:
            return self._kept[key]
        row = self.row('material', aid)
        if row is None:
            raise PinError('missing', 'the material %s was not captured for this build' % aid)
        if row['state'] != 'ok':
            raise PinError(row['state'], row.get('reason') or 'the material %s is %s' % (aid, row['state']))
        folder = self.folder / FOLDERS['material'] / aid
        try:
            record = json.loads((folder / 'asset.json').read_text(encoding='utf-8'))
            files = {name: (folder / name).read_bytes() for name in row['files']}
        except (OSError, ValueError) as error:
            raise PinError('damaged', 'the captured material %s can\'t be read (%s)' % (aid, error)) from None
        import asset_store
        if any(_sha(b) != row['files'][n] for n, b in files.items()) or asset_store.content_digest(
                'material', record, {n: _sha(b) for n, b in files.items()}) != row['digest']:
            raise PinError('damaged', 'the captured material %s is not the content it was captured as' % aid)
        out = dict(record=record, files=files, digest=row['digest'], row=row)
        self._kept[key] = out
        return out

    def geometry(self, aid):
        """The captured model's geometry (asset_model.cached under the cache, or made where there is none)."""
        import asset_model
        m = self.model(aid)
        return asset_model.cached(self.cache, m['digest'], m['record'], m['data'])[0]


def changes(table, store):
    """[dict(kind, id, built, now, words)] for every asset of `table` (a manifest's `assets`, or its rows) whose state
    or content differs in `store` (an AssetStore, or None for none set) from when the build captured it: an edit, a
    delete, a restore, a newer editor's save. The store's records are read (their files' SHA-256 as named), not their
    files: a file damaged on disk is the next build's to refuse."""
    import asset_store
    rows = table.get('rows') if isinstance(table, dict) else table
    out = []
    built_presets = ((table.get('tools') or {}).get('breakPresets') if isinstance(table, dict) else None)
    if built_presets is not None and built_presets != _presets_version():
        # (a build with a model that breaks, made under another table of break presets: break_presets.VERSION)
        out.append(dict(kind='tool', id='break-presets', built=dict(version=built_presets),
                        now=dict(version=_presets_version()),
                        words='the presets of models that break changed since the build (version %s then, %s now)'
                              % (built_presets, _presets_version())))
    for r in rows or []:
        if not isinstance(r, dict) or r.get('kind') not in KINDS:
            continue
        built = dict(state=r.get('state'), revision=r.get('revision'), digest=r.get('digest'))
        if store is None:
            now = dict(state='missing', revision=None, digest=None)
        else:
            try:
                record = store.load(r['kind'], r['id'])
                digest = asset_store.content_digest(r['kind'], record, {n: e['sha256'] for n, e in (record.get('files') or {}).items()})
                now = dict(state='ok', revision=record.get('revision'), digest=digest)
            except ProjectError as error:
                now = dict(state=_state_of(error), revision=None, digest=None)
        if (built['state'], built['digest']) == (now['state'], now['digest']):
            continue
        if built['state'] == 'ok' and now['state'] == 'ok':
            words = '%s %s changed since the build (revision %s then, %s now)' % (r['kind'], r['id'], built['revision'], now['revision'])
        elif built['state'] == 'ok':
            words = '%s %s is %s now (the build had revision %s)' % (r['kind'], r['id'], now['state'], built['revision'])
        elif now['state'] == 'ok':
            words = '%s %s is in the library again (revision %s); the build left it out' % (r['kind'], r['id'], now['revision'])
        else:
            words = '%s %s is %s now (it was %s when built)' % (r['kind'], r['id'], now['state'], built['state'])
        out.append(dict(kind=r['kind'], id=r['id'], built=built, now=now, words=words))
    return out


def store_at(root):
    """The AssetStore of the folder `root`, or None for none set."""
    if not root:
        return None
    from asset_store import AssetStore
    return AssetStore(root)


def settings_root():
    """The settings' assets folder (settings.py: beside the projects unless set), or None where they can't be read."""
    try:
        import settings
        return settings.load_settings().get('assets')
    except (OSError, ValueError):
        return None


SETTINGS = object()     # build_changes' root: the settings' assets folder, read only where a build names assets


def build_changes(manifest, root=SETTINGS, game=SETTINGS):
    """changes() of a build's manifest (its `assets` table; a build of no asset has none) against the assets folder
    `root` (None: none set), and material_changes() against the game setting `game` (a setting's folder; SETTINGS: the
    settings'): the one call the editor's checks of a build against the project make. Usable from the map maker too
    (its proof of a build reads the same manifest)."""
    table = (manifest or {}).get('assets') if isinstance(manifest, dict) else None
    named = material_changes(manifest, game)
    if not table:
        return named
    return changes(table, store_at(settings_root() if root is SETTINGS else root)) + named


INSTALL = '<install>'        # the scrubbed manifest's name for the game install it was built from (folder_scrub)


def material_changes(manifest, game=SETTINGS):
    """[dict(kind 'material', id, built, now, words)] of the game materials a build brought by name onto its made
    pieces' zones (its manifest's `namedMaterials`, tools/editor/build_materials.py) whose map is no longer the file it
    was taken from (the install was updated or changed): the build is stale (`material-source`) and is built again. A
    package's manifest names the install by its placeholder: its files are read in the install the game setting
    `game` names (SETTINGS: the settings'); with none set, they are not judged."""
    from library_donors import digest_of
    named = (manifest or {}).get('namedMaterials') if isinstance(manifest, dict) else None
    install = None
    out = []
    for m in (named or {}).get('materials') or [] if isinstance(named, dict) else []:
        if not isinstance(m, dict) or m.get('how') not in ('holder', 'pinned') or not m.get('file'):
            continue
        file = m['file']
        if file.startswith(INSTALL):
            if install is None:
                install = _install(game) or False
            if not install:
                continue
            file = str(Path(install) / file[len(INSTALL):].lstrip('\\/'))
        try:
            now = digest_of(file)
        except OSError:
            now = None
        if now != m.get('sha256'):
            out.append(dict(kind='material', game=True, id=m.get('path'), built=m.get('sha256'), now=now,
                            words='game material %s came from %s, which %s since the build' % (
                                m.get('path'), m.get('package'), 'is gone' if now is None else 'changed')))
    return out


def _install(game):
    """The game install a game setting names (settings.resolve_game), None where there is none."""
    import settings
    try:
        folder = settings.load_settings().get('game') if game is SETTINGS else game
        return settings.resolve_game(folder)[0] if folder else None
    except (OSError, ValueError, TypeError):
        return None


def stale_words(found):
    """One sentence for changes(): '' for none."""
    if not found:
        return ''
    if all(f.get('game') for f in found):
        return 'Built with game materials from maps that changed since: %s.' % '; '.join(f['words'] for f in found)
    return 'Built with other assets than the library holds now: %s.' % '; '.join(f['words'] for f in found)


__all__ = ['PINS', 'PINS_SCHEMA', 'PINS_VERSION', 'PinError', 'Pins', 'build_changes', 'capture', 'changes', 'canonical',
           'material_changes',
           'empty_table', 'store_at',
           'pinned_folder', 'references', 'stale_words', 'table_digest']
