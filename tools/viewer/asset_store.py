"""The user's own assets on disk (the asset library plan, sections 3, 4.2 and 4.3): models, materials made from
pictures and saved looks, in the folder the `assets` setting names (by default Documents\\XCOM Map Workshop\\assets:
settings.assets_default).

    models/<id>/asset.json          xcom-map-workshop/model, schemaVersion 1: the record
    models/<id>/model.glb           the self-contained .glb the user imported, as it was
    materials/<id>/material.json    xcom-map-workshop/material, schemaVersion 1
    materials/<id>/<slot>.<ext>     its pictures, named by their slot and their kind (told by their bytes)
    looks/<id>.json                 xcom-map-workshop/look, schemaVersion 1: a saved look
    .workshop/                      what stays on this computer (hidden on Windows):
      store.lock                    the store's lock, held by whoever writes (publication.FileLock)
      journal/<kind>-<id>.json      a revision being swapped in (publication.swap_folder), settled before any read
      staging/<token>/              a revision written whole before it is swapped in
      previous/<kind>/<id>          the revision before the current one, kept whole (a look: <id>.json)
      deleted/<kind>/<when> <id>/   a deleted asset (its folder, a look's file, and its previous revision as .previous
                                    when it had one: a name no id can take), until it is restored
      uploads/<token>.glb           a file sent to be imported (asset_writes.py), until it is imported or let go
      favourites.json               the assets starred ({"starred": ["<kind>/<id>"]})

An id is the asset's folder (or a look's file) name, local to its kind: 1 to 64 lower-case letters, digits and
hyphens (asset_refs.id_problem), made from the asset's name when it is imported and kept by a rename. A file of an
asset is named by its role (`model.glb`) or slot and kind (`diffuse.png`), never by the file the user chose: the
original's name is kept as text in the record (`origin.file`), never used as a path.

A record keeps the id, the revision, the name, tags, when it was made and saved, where it came from (`origin`), the
licence and credits given with it, and each file's role, bytes and SHA-256 (`files`); a model adds its size and pivot,
its slots, collision, light and flags; a saved look, which keeps no file, its piece, setting and choices (a made wall's
look-bearing numbers: saved_looks.py) (`validate` says each one's form). Every save writes a whole revision: its files
written and hashed in a staging folder, its record checked, a model's file read through the one checked reader
(model_file.read), the revision it was based on checked (`expected`, 0 for a new asset; 409 with the revision when
another was saved since) with the conditions a tool's write names (`require`: projects.conditions, revision and
drafts) under the store's lock, and the folder swapped in at once with the one before kept whole. A save that stops
part way leaves the asset as it was, or as the new revision whole: the journal is settled before the store is read,
listed or written again (every hold of its lock settles it first). Import copies the chosen file in: nothing refers to the original afterwards, and moving or removing
it changes nothing. Deleting moves the asset to .workshop/deleted, from which `restore` puts it back.

What an older editor wrote is read as it is and never written on open: a record of a schema this editor reads is
checked whole (a file put in the folder by hand is trusted no more than an import); one of a newer schema is listed
as such (`state: newer`) and refused for any change, so it is never overwritten by an older format; one that can't be
read is listed with the reason. A change of format is written only when the user saves that asset.

content_digest(kind, record, file_digests) is the asset's content: a SHA-256 over its canonical record (all but its
bookkeeping: its id, revision, when it was saved and made, its name, tags, origin, licence and credits) and each file's
SHA-256 by name and role, so two machines' revision 3 are told apart by it, and a rename, or the same model imported
under another id, leaves it as it was. What is derived from it (tools/bake/asset_model.py) lives in the cache under
that digest.
"""
import contextlib
import hashlib
import json
import math
import os
import re
import shutil
import struct
import sys
import threading
import time
import uuid
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
import atomic_files  # noqa: E402
import asset_breaks  # noqa: E402
import asset_refs  # noqa: E402
import publication  # noqa: E402
from projects import SHA256, ProjectError, conditions, hide, now, os_reason, unmet  # noqa: E402

paths.use('bake')
import model_file  # noqa: E402

KINDS = ('model', 'material', 'look')
SCHEMAS = dict(model='xcom-map-workshop/model', material='xcom-map-workshop/material', look='xcom-map-workshop/look')
# The schema this editor writes, and every schema it reads (each kept readable for as long as a user's disk can hold
# one: a fixture of each is in tests/asset_fixtures).
SCHEMA_VERSION = dict(model=1, material=1, look=1)
READ_VERSIONS = dict(model=(1,), material=(1,), look=(1,))
FOLDERS = dict(model='models', material='materials', look='looks')
RECORD = dict(model='asset.json', material='material.json')     # a look is one file, looks/<id>.json
STATE = '.workshop'
FAVOURITES = 'favourites.json'      # .workshop/favourites.json: the assets starred on this computer
# a deleted asset's previous revision, beside it in its deleted entry: a name no asset id can take (an id is letters,
# digits and hyphens), so an asset of id `previous` keeps both (KB-182); an entry an earlier editor wrote names it
# `previous`, which restore still reads
DELETED_PREVIOUS = '.previous'
MANY = 'many-'              # .workshop/journal/many-<token>.json: several assets put in together (commit_many)
LOCK_WAIT = 30.0
# The tool can pin the reviewed content as well as the revision. Deleted ids can return at revision 1.
CONDITIONS = ('revision', 'drafts', 'digest')
# what the content digest leaves out: what names and describes an asset, not what it gives a map (a saved look's
# setting is the picker's filter, words alone)
BOOKKEEPING = ('id', 'revision', 'savedAt', 'created', 'name', 'tags', 'origin', 'licence', 'credits', 'setting')
COMMON = ('schema', 'schemaVersion', 'id', 'revision', 'name', 'tags', 'created', 'savedAt', 'origin', 'licence', 'credits')
MAX_TAGS, TAG = 32, re.compile(r'[^\x00-\x1f]{1,40}')
MAX_SLOTS = model_file.SLOTS
MAX_FILES = 64
FILE_NAME = re.compile(r'[a-z0-9][a-z0-9_-]{0,62}\.(?:glb|png|jpg|tga|dds)|source/[a-z0-9][a-z0-9_-]{0,62}\.(?:gltf|bin|png|jpg)')
SOURCE = 'source/'          # a model imported from a .gltf keeps the files it was made from here (role source)
COLLISION_MODES = ('hulls', 'boxes', 'given', 'own', 'none')   # model_collision.MODES
COLLISION_CELLS = (12, 24, 48)  # a filled box's cell (model_collision.CELLS); left out: 24
COLLISION_CELL = 24
# the user's own boxes (mode own, stage C1): each {centre, size, turn?} in the model's own frame, game units at size 1
# from the file's origin, a turn in degrees about the up axis; kept whatever the mode, as a cell is, read in mode own
OWN_BOXES = 256             # model_collision.OWN_BOXES
OWN_SIDE = (0.1, 100000.0)  # a box's side, units at size 1
OWN_TURN = 360.0
LIGHT_DENSITY = (0.001, 4.0)
DETAIL_LEVELS = 100         # a model's detail level, 0 to 99 (model_detail.LEVELS); left out: every part built
SLOT_GLOW = (0.0, 16.0)     # a slot's glow strength, the game's EmsValue (model_slots.GLOW_RANGE); left out: 1
# a slot's base where more than one serves it (material_bases.BASES' slot bases; left out: its kind's default) and
# whether its backs are built (a double-sided slot's; left out: no). Both optional, so a record without them reads,
# builds and stays as it was (stage L1d)
SLOT_BASES = ('PROP_Objects', 'PROP_DifOpc_Nrm', 'PROP_DifEms_Nrm', 'PROP_Glass')
MODEL_LIGHT = 0.2           # a model's lightmap texels a unit to start with (the plan's 6.4)
LIGHT_CHARTS = ('auto', 'second', 'first', 'split')     # how its light charts are laid (model_charts.METHODS); left out: auto
PIVOT_MAX = 1e6
PICTURE_KINDS = (('png', b'\x89PNG\r\n\x1a\n'), ('jpg', b'\xff\xd8\xff'), ('dds', b'DDS '))
SLOT_NAME = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}')
LOOK_VALUES = 4096          # a saved look's numbers and words in all, as data only
FLAG_ROLES = ('walking', 'cover', 'sight', 'floor', 'mouse')
ORIGINS = ('import', 'made')


def bad(message, status=422, **extra):
    return ProjectError(status, 'This asset can\'t be used: ' + message, **extra)


# ---------------------------------------------------------------- records

def _text(value, most, what, empty=False):
    if not isinstance(value, str) or len(value) > most or (not empty and not value.strip()) or any(ord(c) < 32 and c not in '\n\t' for c in value):
        raise bad(f'{what} is not a text of {"0" if empty else "1"} to {most} characters.')
    return value


def _number(value, low, high, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise bad(f'{what} is not a number from {low:g} to {high:g}.')
    return value


def _record(value, known, what, required=()):
    if not isinstance(value, dict):
        raise bad(f'{what} is not a record.')
    missing = [k for k in required if k not in value]
    if missing:
        raise bad(f'{what} lacks {", ".join(missing)}.')
    unknown = sorted(str(k) for k in set(value) - set(known))
    if unknown:
        raise bad(f'{what} has {", ".join(unknown[:4])}, which this editor doesn\'t know.')
    return value


def _data(value, what, budget, depth=0):
    """A saved look's numbers as data only: records with word keys, lists, finite numbers, true or false, null and
    short texts, at most 8 deep and LOOK_VALUES in all."""
    budget[0] -= 1
    if budget[0] < 0 or depth > 8:
        raise bad(f'{what} holds too much.')
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str) or not SLOT_NAME.fullmatch(k):
                raise bad(f'{what} has a field this editor can\'t take.')
            _data(v, what, budget, depth + 1)
    elif isinstance(value, list):
        for v in value:
            _data(v, what, budget, depth + 1)
    elif isinstance(value, str):
        _text(value, 200, what, empty=True)
    elif value is not None and not isinstance(value, bool):
        _number(value, -1e9, 1e9, what)


def _common(document, kind, asset_id):
    if document.get('id') != asset_id:
        raise bad('the record belongs to another asset (its id is not its folder\'s name).')
    _text(document.get('name'), 120, 'its name')
    tags = document.get('tags', [])
    if not isinstance(tags, list) or len(tags) > MAX_TAGS or not all(isinstance(t, str) and TAG.fullmatch(t) for t in tags):
        raise bad(f'its tags are not a list of up to {MAX_TAGS} words of up to 40 characters.')
    revision = document.get('revision')
    if isinstance(revision, bool) or not isinstance(revision, int) or not 1 <= revision <= asset_refs.REVISION_MAX:
        raise bad('its revision is not a whole number from 1.')
    for key in ('created', 'savedAt'):
        _text(document.get(key), 40, f'its {key}')
    origin = _record(document.get('origin'), ('how', 'file', 'at', 'sources'), 'its origin', ('how',))
    if origin['how'] not in ORIGINS:
        raise bad('its origin is not an import or made here.')
    if 'file' in origin:
        _text(origin['file'], 255, 'its origin\'s file name')
    if 'at' in origin:
        _text(origin['at'], 40, 'its origin\'s time')
    if 'sources' in origin:
        # (a model made from a .gltf and its files: each kept source/ file with the name it was given as, text only)
        sources = origin['sources']
        if not isinstance(sources, list) or len(sources) > MAX_FILES:
            raise bad(f'its origin\'s sources are not a list of up to {MAX_FILES}.')
        for k, row in enumerate(sources):
            _record(row, ('file', 'name'), f'its origin\'s source {k + 1}', ('file', 'name'))
            if row['file'] not in (document.get('files') or {}) or not row['file'].startswith(SOURCE):
                raise bad(f'its origin\'s source {k + 1} is none of its source/ files.')
            _text(row['name'], 1024, f'its origin\'s source {k + 1}\'s name')
    if document.get('licence') is not None:
        _text(document['licence'], 200, 'its licence')
    if document.get('credits') is not None:
        _text(document['credits'], 2000, 'its credits')


def _files(document, roles):
    """Its files: {name: {role, bytes, sha256}}, each name a plain file name, each role one `roles` allows."""
    files = document.get('files')
    if not isinstance(files, dict) or not 1 <= len(files) <= MAX_FILES:
        raise bad(f'its files are not a record of 1 to {MAX_FILES}.')
    for name, entry in files.items():
        if not isinstance(name, str) or not FILE_NAME.fullmatch(name):
            raise bad('it names a file this editor doesn\'t keep (%r).' % str(name)[:60])
        _record(entry, ('role', 'bytes', 'sha256'), f'its file {name}', ('role', 'bytes', 'sha256'))
        if entry['role'] not in roles or (entry['role'] == 'source') != name.startswith(SOURCE):
            raise bad(f'its file {name} has a role this editor doesn\'t know.')
        if isinstance(entry['bytes'], bool) or not isinstance(entry['bytes'], int) or not 0 < entry['bytes'] <= model_file.FILE_BYTES:
            raise bad(f'its file {name}\'s size is not a number of bytes.')
        if not isinstance(entry['sha256'], str) or not SHA256.fullmatch(entry['sha256']):
            raise bad(f'its file {name}\'s hash is not a SHA-256.')
    return files


def _validate_model(document):
    _record(document, COMMON + ('files', 'size', 'pivot', 'slots', 'collision', 'light', 'flags', 'detail', 'breaks'),
            'it', ('files', 'size', 'pivot', 'slots', 'collision', 'light'))
    files = _files(document, ('model', 'source'))
    if [n for n, e in files.items() if e['role'] == 'model'] != ['model.glb']:
        raise bad('it keeps its model as anything but one model.glb.')
    problem = asset_refs.size_problem(document['size'])
    if problem:
        raise bad(problem[1] + '.')
    pivot = document['pivot']
    if not isinstance(pivot, list) or len(pivot) != 3:
        raise bad('its pivot is not three numbers.')
    for v in pivot:
        _number(v, -PIVOT_MAX, PIVOT_MAX, 'its pivot')
    slots = document['slots']
    if not isinstance(slots, list) or not 1 <= len(slots) <= MAX_SLOTS:
        raise bad(f'its slots are not a list of 1 to {MAX_SLOTS}.')
    sources = set()
    for k, slot in enumerate(slots):
        _record(slot, ('name', 'source', 'glow', 'material', 'base', 'backs'), f'its slot {k + 1}', ('name', 'source'))
        _text(slot['name'], 120, f'its slot {k + 1}\'s name')
        if 'base' in slot and slot['base'] not in SLOT_BASES:
            raise bad(f'its slot {k + 1}\'s base is not one of {", ".join(SLOT_BASES)}.')
        if 'backs' in slot and not isinstance(slot['backs'], bool):
            raise bad(f'its slot {k + 1}\'s backs are not true or false.')
        if 'glow' in slot:
            _number(slot['glow'], *SLOT_GLOW, f'its slot {k + 1}\'s glow strength')
        if 'material' in slot:
            problem = asset_refs.reference_problem(slot['material'], 'material')
            if problem:
                raise bad(f'its slot {k + 1}\'s material is not one: {problem[1]}.')
        source = slot['source']
        if source is not None and (isinstance(source, bool) or not isinstance(source, int) or not 0 <= source < model_file.MAX_ITEMS):
            raise bad(f'its slot {k + 1}\'s source is not one of the file\'s materials.')
        if source in sources:
            raise bad('two of its slots take one material of the file.')
        sources.add(source)
    collision = _record(document['collision'], ('mode', 'cell', 'boxes'), 'its collision', ('mode',))
    if collision['mode'] not in COLLISION_MODES:
        raise bad(f'its collision is none of {", ".join(COLLISION_MODES)}.')
    if 'cell' in collision and (isinstance(collision['cell'], bool) or collision['cell'] not in COLLISION_CELLS):
        raise bad(f'its collision\'s cell is not {", ".join(map(str, COLLISION_CELLS))} units.')
    if 'boxes' in collision:
        own_boxes(collision['boxes'])
    light = _record(document['light'], ('density', 'charts'), 'its light', ('density',))
    _number(light['density'], *LIGHT_DENSITY, 'its light density')
    if 'charts' in light and light['charts'] not in LIGHT_CHARTS:
        raise bad(f'its light charts are none of {", ".join(LIGHT_CHARTS)}.')
    if 'detail' in document:
        detail = _record(document['detail'], ('level',), 'its detail', ('level',))
        level = detail['level']
        if isinstance(level, bool) or not isinstance(level, int) or not 0 <= level < DETAIL_LEVELS:
            raise bad(f'its detail level is not a whole number from 0 to {DETAIL_LEVELS - 1}.')
    if 'flags' in document:
        flags = document['flags']
        if not isinstance(flags, dict) or not flags or any(k not in FLAG_ROLES for k in flags) or \
                any(not isinstance(v, bool) for v in flags.values()):
            raise bad('its flags are not walking, cover, sight, floor and mouse, each true or false.')
    if 'breaks' in document:
        # (a model that breaks in battle, and what it leaves: asset_breaks.py; absent, it stays whole)
        asset_breaks.check(document)


def own_boxes(boxes):
    """A collision's own boxes (OWN_BOXES at most): each {centre: three numbers, size: three from OWN_SIDE, turn?: a
    number within OWN_TURN}, nothing else; the list back."""
    if not isinstance(boxes, list) or len(boxes) > OWN_BOXES:
        raise bad(f'its collision\'s boxes are not a list of up to {OWN_BOXES}.')
    for k, box in enumerate(boxes):
        what = f'its collision\'s box {k + 1}'
        _record(box, ('centre', 'size', 'turn'), what, ('centre', 'size'))
        for key, (low, high) in (('centre', (-PIVOT_MAX, PIVOT_MAX)), ('size', OWN_SIDE)):
            if not isinstance(box[key], list) or len(box[key]) != 3:
                raise bad(f'{what}\'s {key} is not three numbers.')
            for v in box[key]:
                _number(v, low, high, f'{what}\'s {key}')
        if 'turn' in box:
            _number(box['turn'], -OWN_TURN, OWN_TURN, f'{what}\'s turn')
    return boxes


def _validate_material(document):
    # (a material made from pictures: its record's rule and its pictures' reader are material_assets.py's, stage L4a)
    import material_assets
    material_assets.validate(document)


def _validate_look(document):
    # (a saved look: a made wall's look-bearing choices, taken by exclusion; its rule is saved_looks.py's, stage M6)
    _record(document, COMMON + ('piece', 'setting', 'choices'), 'it', ('piece', 'choices'))
    if not isinstance(document['choices'], dict):
        raise bad('its choices are not a record.')
    _data(document['choices'], 'its choices', [LOOK_VALUES])
    import saved_looks
    saved_looks.check(document)


VALIDATORS = dict(model=_validate_model, material=_validate_material, look=_validate_look)


def check_schema(document, kind, writing=False):
    """A record of `kind` of a schema this editor reads; `writing`: of the one it writes. A record of a newer schema
    is a 409 with `code` newer and its `schemaVersion`: listed as such, never changed."""
    if not isinstance(document, dict) or document.get('schema') != SCHEMAS[kind]:
        raise ProjectError(422, f'This is not an XCOM Map Workshop {kind}.', code='unreadable')
    version = document.get('schemaVersion')
    if isinstance(version, int) and not isinstance(version, bool) and version > SCHEMA_VERSION[kind]:
        raise ProjectError(409, f'This {kind} was saved by a newer editor ({kind} schema {version}; this editor reads '
                                f'{", ".join(map(str, READ_VERSIONS[kind]))}). It is left as it is: open it with the '
                                f'newer editor.', code='newer', schemaVersion=version)
    if version not in READ_VERSIONS[kind]:
        raise ProjectError(422, f'This {kind}\'s schema version {version!r} is not one this editor reads.', code='unreadable')
    if writing and version != SCHEMA_VERSION[kind]:
        raise ProjectError(409, f'A save writes {kind} schema {SCHEMA_VERSION[kind]}.', code='stale')


def validate(kind, document, asset_id, writing=False):
    """The whole record checked (the module's notes); a ProjectError that says why."""
    if kind not in KINDS:
        raise ProjectError(400, f'No asset kind {kind!r}: they are {", ".join(KINDS)}.')
    check_schema(document, kind, writing)
    _common(document, kind, asset_id)
    VALIDATORS[kind](document)


def content_digest(kind, record, file_digests):
    """The asset's content (the module's notes): a SHA-256 of its canonical record without its bookkeeping and of
    each file's SHA-256 (`file_digests`: {name: SHA-256 of the bytes as read}) by name and role."""
    kept = {k: v for k, v in record.items() if k not in BOOKKEEPING and k != 'files'}
    files = {name: dict(role=entry['role'], sha256=file_digests[name]) for name, entry in sorted((record.get('files') or {}).items())}
    canonical = json.dumps(dict(kept, files=files), sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(b'xcom-map-workshop asset content 1\0' + kind.encode() + b'\0' + canonical.encode('utf-8')).hexdigest()


def _asset_conditions(require):
    """Project write conditions with a content digest in place of a kept picture."""
    if not isinstance(require, dict) or 'digest' not in require:
        return conditions(require)
    digest = require['digest']
    if not isinstance(digest, str) or not SHA256.fullmatch(digest):
        raise ProjectError(400, 'require.digest is the SHA-256 of the reviewed asset.')
    return dict(conditions({k: v for k, v in require.items() if k != 'digest'}), digest=digest)


def picture_kind(data):
    """'png', 'jpg' or 'dds' by a picture's first bytes, or None."""
    return next((k for k, magic in PICTURE_KINDS if data.startswith(magic)), None)


def check_picture(name, data):
    """A material's picture: its kind told by its bytes, the one its name says, its sides from its header within the
    reader's limits (material_assets.check_picture, on tools/bake/picture_file.py). Nothing is decoded."""
    import material_assets
    material_assets.check_picture(name, data)


def slug(name, fallback='model'):
    """An asset id made from a name: lower-case letters and digits, everything else one hyphen, at most 48 long."""
    text = re.sub(r'[^a-z0-9]+', '-', str(name).lower()).strip('-')[:48].strip('-') or fallback
    return text + '-1' if text in asset_refs.DEVICES else text


# ---------------------------------------------------------------- the store

class AssetStore:
    """The assets folder (`root`): listed, read, saved, imported, deleted and restored (the module's notes)."""

    def __init__(self, root):
        self.root = Path(root)
        self.lock = threading.RLock()
        self._held, self._depth = None, 0
        self.recovered = []         # what the last recovery settled: [dict(journal, state, reason)]
        self._settled = []          # what holds of the lock settled since: recover() says it

    # ---- places
    def kind_folder(self, kind):
        if kind not in KINDS:
            raise ProjectError(400, f'No asset kind {kind!r}: they are {", ".join(KINDS)}.')
        return self.root / FOLDERS[kind]

    def place(self, kind, asset_id):
        """The asset's folder (a look's file)."""
        problem = asset_refs.id_problem(asset_id)
        if problem:
            raise ProjectError(404, f'No such {kind}: {problem[1]}.')
        folder = self.kind_folder(kind)
        return folder / (asset_id + '.json' if kind == 'look' else asset_id)

    def record_path(self, kind, asset_id):
        place = self.place(kind, asset_id)
        return place if kind == 'look' else place / RECORD[kind]

    def state(self, *parts):
        return self.root.joinpath(STATE, *parts)

    def _state_folder(self, *parts):
        top = self.state()
        if not top.is_dir():
            top.mkdir(parents=True, exist_ok=True)
            hide(top)
        folder = self.state(*parts)
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def journal(self, kind, asset_id):
        return self.state('journal', f'{kind}-{asset_id}.json')

    def previous(self, kind, asset_id):
        return self.state('previous', kind, asset_id + ('.json' if kind == 'look' else ''))

    # ---- the lock
    @contextlib.contextmanager
    def locked(self, wait=None, reading=False):
        """The store's lock, held by this process (one thread at a time) and against other programs
        (publication.FileLock on .workshop/store.lock). `reading`: a store that can't be written is read unlocked.
        Taken, it settles every interrupted save first (_settle), so no read or write under it sees an asset set aside
        or a bundle half put in (KB-177)."""
        with self.lock:
            if self._depth == 0:
                if reading and not self.state().is_dir():
                    lock = None                 # (nothing has been written: there is no journal to settle)
                else:
                    try:
                        self._state_folder()
                        lock = publication.FileLock(self.state('store.lock'))
                        got = lock.acquire(LOCK_WAIT if wait is None else wait)
                    except OSError as error:
                        if not reading:
                            raise ProjectError(500, f'The asset library can\'t be written: {os_reason(error)}.') from None
                        lock, got = None, True
                    if not got:
                        raise ProjectError(409, 'Another program is writing the asset library; try again in a moment.',
                                           code='busy')
                self._held = lock
            self._depth += 1
            try:
                if self._depth == 1 and self._held is not None:
                    self._settle()
                yield
            finally:
                self._depth -= 1
                if self._depth == 0:
                    if self._held is not None:
                        self._held.release()
                    self._held = None

    def _settle(self):
        """Every interrupted save's journal settled (publication.recover_folder; a bundle's import, commit_many's, by
        recover_many, whole), the lock held: the first thing a hold of it does. What each settled is kept for recover()
        to say (a journal that can't be settled is `blocked` and left, tried again at the next hold)."""
        folder = self.state('journal')
        try:
            journals = sorted(folder.glob('*.json')) if folder.is_dir() else []
        except OSError:
            return
        for journal in journals:
            if journal.name.startswith(MANY):
                result = publication.recover_many(journal, landed=_landed)
            else:
                result = publication.recover_folder(journal, self.root)
            if result:
                self._settled = [e for e in self._settled if e['journal'] != journal.name] + [dict(result, journal=journal.name)]

    def recover(self):
        """Every interrupted save settled (the lock's hold settles them: _settle) and staging folders no journal names
        removed, under the lock. Gives what was settled since the last recover() of this store, by it or by a read or
        write before it; a journal that can't be settled is listed `blocked` and left."""
        found = []
        with self.locked(reading=True):
            if self._held is None:
                return found
            found, self._settled = self._settled, []
            journals = sorted(self.state('journal').glob('*.json')) if self.state('journal').is_dir() else []
            live = set()
            for journal in journals:
                try:
                    kept = json.loads(journal.read_text(encoding='utf-8'))
                    for step in kept.get('steps') or [kept]:
                        live.add(Path(step['staging']).name)
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    pass
            staging = self.state('staging')
            if staging.is_dir():
                for folder in staging.iterdir():
                    if folder.name not in live:
                        shutil.rmtree(folder, ignore_errors=True)
        self.recovered = found
        return found

    # ---- reading
    def _read_record(self, path):
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as error:
            raise ProjectError(422, f'{path.name} could not be read: {error}', code='unreadable') from None

    def _summary(self, kind, asset_id, record):
        files = record.get('files') or {}
        out = dict(kind=kind, id=asset_id, name=record.get('name'), tags=record.get('tags', []),
                   revision=record.get('revision'), savedAt=record.get('savedAt'), schemaVersion=record.get('schemaVersion'),
                   state='ok', bytes=sum(e.get('bytes', 0) for e in files.values() if isinstance(e, dict)))
        if kind == 'model':
            out.update(size=record.get('size'), slots=len(record.get('slots') or []))
            if isinstance(record.get('breaks'), dict):
                out['breaks'] = dict(hitPoints=record['breaks'].get('hitPoints'), wreck=asset_breaks.wreck_of(record))
        if kind == 'look':
            out.update(piece=record.get('piece'), setting=record.get('setting'))
        return out

    def list(self, kind=None, words=()):
        """Every asset's summary (of `kind`, or all), by kind then name; one whose name or tags don't hold every word
        of `words` (any case) left out. An asset of a newer schema is listed with `state: newer`, one that can't be read
        with `state: unreadable` and its `error`. Interrupted saves are settled first."""
        self.recover()
        out = []
        with self.locked(reading=True):
            for k in ([kind] if kind else KINDS):
                folder = self.kind_folder(k)
                try:
                    entries = sorted(folder.iterdir(), key=lambda p: p.name.lower()) if folder.is_dir() else []
                except OSError:
                    entries = []
                for entry in entries:
                    if entry.name.startswith('.'):
                        continue
                    asset_id = entry.name[:-5] if k == 'look' and entry.name.endswith('.json') else entry.name
                    if (k == 'look') != entry.is_file():
                        continue
                    if asset_refs.id_problem(asset_id):
                        out.append(dict(kind=k, id=asset_id, name=entry.name, state='unreadable',
                                        error='Its name is not an asset id (lower-case letters, digits and hyphens).'))
                        continue
                    out.append(self._row(k, asset_id))
        words = [w.lower() for w in words]
        if words:
            out = [r for r in out if all(w in ' '.join([str(r.get('name') or ''), r['id'], *map(str, r.get('tags') or [])]).lower()
                                         for w in words)]
        return sorted(out, key=lambda r: (KINDS.index(r['kind']), str(r.get('name') or '').lower(), r['id']))

    def _row(self, kind, asset_id):
        try:
            record = self.load(kind, asset_id)
        except ProjectError as error:
            row = dict(kind=kind, id=asset_id, state='newer' if error.extra.get('code') == 'newer' else 'unreadable',
                       error=error.message)
            if error.extra.get('code') == 'newer':
                try:
                    raw = self._read_record(self.record_path(kind, asset_id)) or {}
                    row.update(name=raw.get('name'), revision=raw.get('revision'), schemaVersion=raw.get('schemaVersion'))
                except ProjectError:
                    pass
            return row
        return self._summary(kind, asset_id, record)

    def load(self, kind, asset_id):
        """The asset's record, checked whole; a 404 when there is none, a 409 (`code` newer) for a newer schema's."""
        path = self.record_path(kind, asset_id)
        with self.locked(reading=True):
            record = self._read_record(path)
        if record is None:
            raise ProjectError(404, f'No such {kind}: {asset_id}.', code='missing')
        validate(kind, record, asset_id)
        return record

    def read_file(self, kind, asset_id, name, record=None):
        """One of the asset's files, as kept: a 409 (`code` damaged) when its bytes are not the ones its record names."""
        record = record or self.load(kind, asset_id)
        entry = (record.get('files') or {}).get(name)
        if entry is None or not FILE_NAME.fullmatch(name):
            raise ProjectError(404, f'The {kind} {asset_id} keeps no file {name}.', code='missing')
        try:
            data = (self.place(kind, asset_id) / name).read_bytes()
        except OSError as error:
            raise ProjectError(409, f'The {kind} {asset_id}\'s {name} can\'t be read: {os_reason(error)}.', code='damaged') from None
        if len(data) != entry['bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise ProjectError(409, f'The {kind} {asset_id}\'s {name} is not the file its record names (changed or '
                                    f'damaged on disk).', code='damaged')
        return data

    def capture(self, kind, asset_id):
        """(record, {name: bytes}, content digest) of the asset's current revision, read whole under the lock so a save
        can't replace it mid-read, every file checked against its record."""
        with self.locked(reading=True):
            record = self.load(kind, asset_id)
            files = {name: self.read_file(kind, asset_id, name, record) for name in sorted(record.get('files') or {})}
        return record, files, content_digest(kind, record, {n: hashlib.sha256(b).hexdigest() for n, b in files.items()})

    def drafts(self, kind, asset_id):
        """The drafts a page keeps of an asset ([file]): none in this stage, whose page has none; the folder they will
        be kept in is the one `require`'s drafts condition reads."""
        folder = self.state('drafts', kind, asset_id)
        try:
            return sorted(p for p in folder.iterdir() if p.name.startswith('recovery') and p.suffix == '.json')
        except OSError:
            return []

    def require(self, kind, asset_id, require, current):
        """A tool's conditional write (projects.conditions: the revision, no drafts; an asset keeps no picture), checked
        against the saved record `current` (or None) in the lock: what was checked, or a 409 naming what failed."""
        wanted = _asset_conditions(require)
        if 'picture' in wanted:
            raise ProjectError(400, f'An asset keeps no picture of its own to require: this server checks '
                                    f'{", ".join(CONDITIONS)} of an asset.')
        found = {}
        if 'revision' in wanted:
            found['revision'] = current.get('revision', 0) if isinstance(current, dict) else 0
        if 'drafts' in wanted:
            found['drafts'] = len(self.drafts(kind, asset_id))
        if 'digest' in wanted:
            found['digest'] = content_digest(kind, current, {n: e['sha256'] for n, e in
                                                             (current.get('files') or {}).items()}) if current else None
            if found['digest'] != wanted['digest']:
                raise ProjectError(409, f'The {kind} {asset_id} changed since the review. Review the new content first.',
                                   failed=['digest'], found=found, code='conflict')
        return unmet(kind, wanted, found)

    # ---- writing
    def new_id(self, kind, name):
        """A free id made from `name` (slug), with -2, -3... when it is taken here. (A deleted asset's id may be
        taken again: restoring it then waits until that id is free.)"""
        base = slug(name, kind)
        taken = {p.name.lower()[:-5] if kind == 'look' else p.name.lower()
                 for p in (self.kind_folder(kind).iterdir() if self.kind_folder(kind).is_dir() else [])}
        for n in range(1, 10000):
            candidate = base if n == 1 else f'{base[:60]}-{n}'
            if candidate not in taken:
                return candidate
        raise ProjectError(409, f'No free id for {name!r}.')

    def save(self, kind, asset_id, record, files=None, expected=0, require=None, boundary=None, read=None, keep=None):
        """Write the asset's next revision whole (the module's notes) if `expected` is its revision now (0: there is
        none). `record`: its fields (the store sets schema, schemaVersion, id, revision, savedAt, created and files);
        `files`: {name: bytes}, those the new revision takes anew (the others it keeps are the current revision's,
        read and checked here; `keep`, when given, names the only current files it may keep: a reimport keeps none).
        `read`: the model a caller has read from `files`' model.glb already (import_model), not read again. Answers
        {kind, id, revision, savedAt, digest, files}."""
        if kind not in KINDS:
            raise ProjectError(400, f'No asset kind {kind!r}: they are {", ".join(KINDS)}.')
        self.place(kind, asset_id)
        if isinstance(expected, bool) or not isinstance(expected, int) or expected < 0:
            raise ProjectError(400, 'expectedRevision must be a whole number.')
        if require is not None:
            _asset_conditions(require)
        if not isinstance(record, dict):
            raise bad('the record is not a record.')
        files = dict(files or {})
        for name, data in files.items():
            if not isinstance(name, str) or not FILE_NAME.fullmatch(name) or not isinstance(data, (bytes, bytearray)):
                raise bad('it names a file this editor doesn\'t keep (%r).' % str(name)[:60])
        if kind == 'look' and files:
            raise bad('a saved look keeps no files.')
        if kind == 'material':
            for name, data in files.items():
                check_picture(name, bytes(data))
        if kind == 'model' and 'model.glb' in files:
            # the one checked reader, before anything is written (it is the expensive part: outside the lock)
            model = read
            if model is None:
                try:
                    model = model_file.read(bytes(files['model.glb']))
                    model_file.verify_pictures(model)
                except model_file.ModelError as error:
                    raise ProjectError(422, 'This model can\'t be imported: ' + str(error), code=error.code,
                                       where=error.where, **error.numbers) from None
            _same_slots(record, [s if s >= 0 else None for s in model['slots']])
            _same_detail(record, model)
        self.recover()
        with self.locked():
            current = self._current(kind, asset_id)
            revision = current.get('revision', 0) if current else 0
            if expected != revision:
                raise ProjectError(409, f'This {kind} was saved elsewhere since (revision {revision}).', revision=revision,
                                   code='conflict')
            notes = []
            if kind == 'model':
                # (the rules across assets, in the lock: a save of another model between this check and this write
                # can't make the two each other's wreck, KB-181)
                self._slot_materials(record)
                # (its wreck and whether it is one: asset_breaks.references, refused with the remedy, or said)
                notes = asset_breaks.references(self, asset_id, record)
            required = self.require(kind, asset_id, require, current) if require is not None else None
            stamp = now()
            document = {k: v for k, v in record.items() if k not in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt',
                                                                      'created', 'files')}
            document = dict(schema=SCHEMAS[kind], schemaVersion=SCHEMA_VERSION[kind], id=asset_id, revision=revision + 1,
                            **document, created=(current or {}).get('created') or stamp, savedAt=stamp)
            if kind == 'look':
                answer = self._save_look(asset_id, document, current)
            else:
                answer = self._save_folder(kind, asset_id, document, files, current, boundary, keep)
            if required is not None:
                answer['required'] = required
            if notes:
                answer['notes'] = notes
            return answer

    def _slot_materials(self, record, also=(), notes=None):
        """Each slot's library material (`material` {asset, revision}) one this store holds, at that revision or an
        earlier one (a later revision is the next Build's to take): refused with the slot and the ids it has, else.
        `also`: the materials written in the same change (commit_many), which count as held. `notes` (a bundle's
        import, commit_many): a material the store lacks is said there instead (code slot-material-missing: the slot
        is drawn in its file's own material until it is imported, as the import's preview says), not refused."""
        for k, slot in enumerate(record.get('slots') or []):
            ref = slot.get('material') if isinstance(slot, dict) else None
            if not isinstance(ref, dict) or 'asset' not in ref or asset_refs.reference_problem(ref, 'material'):
                continue            # (none, a game material's, or one the record's check refuses as it is)
            if ref['asset'] in also:
                continue
            try:
                have = self._read_record(self.record_path('material', ref['asset']))
            except ProjectError:
                have = None
            if have is None and notes is not None:
                notes.append(dict(code='slot-material-missing', slot=k + 1, material=ref['asset'], words=(
                    f'its slot {k + 1} names the material {ref["asset"]}, which the assets do not hold: a Build draws '
                    f'the slot in its file\'s own material until a material {ref["asset"]} is imported')))
                continue
            if have is None:
                raise ProjectError(422, f'Its slot {k + 1} names the material {ref["asset"]}, which the assets do not '
                                   f'hold: import it, or name one of theirs.', code='slot-material',
                                   slot=k + 1, material=ref['asset'])
            if isinstance(have.get('revision'), int) and ref['revision'] > have['revision']:
                raise ProjectError(422, f'Its slot {k + 1} names revision {ref["revision"]} of the material '
                                   f'{ref["asset"]}, which is at revision {have["revision"]}.', code='slot-material',
                                   slot=k + 1, material=ref['asset'])

    def _current(self, kind, asset_id):
        """The saved record (None when there is none), checked: a newer schema's or an unreadable one is never written
        over."""
        record = self._read_record(self.record_path(kind, asset_id))
        if record is None:
            if self.place(kind, asset_id).exists():
                raise ProjectError(409, f'The {kind} {asset_id}\'s folder holds no record: move it away first.', code='unreadable')
            return None
        validate(kind, record, asset_id)
        return record

    def _save_folder(self, kind, asset_id, document, files, current, boundary, keep=None):
        staging, text = self._stage(kind, asset_id, document, files, current, keep)
        try:
            self._state_folder('previous', kind)
            self._state_folder('journal')
            self.kind_folder(kind).mkdir(parents=True, exist_ok=True)
            warnings = publication.swap_folder(
                self.journal(kind, asset_id), self.place(kind, asset_id), staging, self.previous(kind, asset_id),
                (RECORD[kind], hashlib.sha256(text.encode('utf-8')).hexdigest()), self.root, boundary)
        except publication.PublishError as error:
            shutil.rmtree(staging, ignore_errors=True)
            raise ProjectError(409 if isinstance(error, publication.Blocked) else 500, str(error), code='swap') from None
        except OSError as error:
            shutil.rmtree(staging, ignore_errors=True)
            raise ProjectError(500, f'Nothing was saved in {self.root}: {os_reason(error)}.') from None
        except BaseException:
            if not self.journal(kind, asset_id).is_file():
                shutil.rmtree(staging, ignore_errors=True)
            raise
        digest = content_digest(kind, document, {n: e['sha256'] for n, e in document['files'].items()})
        out = dict(kind=kind, id=asset_id, revision=document['revision'], savedAt=document['savedAt'], digest=digest,
                   files=document['files'])
        if warnings:
            out['notes'] = warnings
        return out

    def _stage(self, kind, asset_id, document, files, current, keep=None):
        """The revision `document` written whole into a staging folder of its own, every file flushed and read back
        against its hash, its record checked whole (it sets document['files']): (the staging folder, the record's
        text). The current revision's files the new one does not give anew are carried (read and checked); `keep`,
        when given, names the only ones that may be (a reimport carries none of the old file's)."""
        kept = {}
        # a material's pictures that no slot names any more go with the revision before; the rest are kept
        named = set((document.get('pictures') or {}).values()) if kind == 'material' else None
        if current is not None:
            for name in current.get('files') or {}:
                if name not in files and (named is None or name in named) and (keep is None or name in keep):
                    kept[name] = self.read_file(kind, asset_id, name, current)
        if kind == 'model' and 'model.glb' in kept:
            # (the file kept as it was: the slots are still its, as the current record names them; a detail level
            # set anew is held to the file's levels, which takes reading it)
            _same_slots(document, [s.get('source') for s in current.get('slots') or []])
            if document.get('detail') and document.get('detail') != current.get('detail'):
                _same_detail(document, model_file.read(kept['model.glb']))
        wanted = {**kept, **files}
        document['files'] = {name: dict(role='source' if name.startswith(SOURCE) else 'model' if kind == 'model' else
                                        'picture', bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
                             for name, data in sorted(wanted.items())}
        validate(kind, document, asset_id, writing=True)
        token = uuid.uuid4().hex
        staging = self._state_folder('staging') / token
        try:
            staging.mkdir()
            for name, data in wanted.items():
                (staging / name).parent.mkdir(parents=True, exist_ok=True)       # (a model's source/ files)
                with open(staging / name, 'wb') as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
            text = json.dumps(document, indent=1, ensure_ascii=False) + '\n'
            with open(staging / RECORD[kind], 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            # every file read back from the staging folder and held to its hash before the swap
            for name, entry in document['files'].items():
                if hashlib.sha256((staging / name).read_bytes()).hexdigest() != entry['sha256']:
                    raise ProjectError(500, f'{name} did not read back as it was written; nothing was saved.')
        except OSError as error:
            shutil.rmtree(staging, ignore_errors=True)
            raise ProjectError(500, f'Nothing was saved in {self.root}: {os_reason(error)}.') from None
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
        return staging, text

    def commit_many(self, items, prefab=None, boundary=None, look=None):
        """Several assets written as their next revisions together, all of them or none (a bundle's import: the asset
        library plan, section 5). `items`: [dict(kind, id, record, files, expected, read?, digest?)], each as save's (a
        model's file read through the one checked reader unless `read` gives it, the record checked whole, `expected`
        its revision now, 0 for none, `digest` the content digest it must have now: a replace's, reviewed over),
        every one staged whole first; `prefab`: dict(store (a prefabs.PrefabStore), id, document, expected, digest?)
        saved by its own store once every asset is in, as the last write. A failure at any step
        (another save meanwhile, a staging or a swap refused, the prefab refused) leaves every asset as it was; a stop
        part way (the program ended) is settled whole by the next recovery (publication.swap_many). Answers
        dict(assets=[the save answers, each with its `notes` as save's: a wreck or a slot's material the store lacks,
        said, never refused], prefab=the prefab's save answer or None). `look` (a bundle's saved look, stage
        M6: dict(id, record, expected, digest?)) is the last write instead of a prefab, after the materials it names."""
        if look is not None and prefab is not None:
            raise ProjectError(400, 'A change writes a prefab or a look last, not both.')
        if look is not None:
            self.place('look', look['id'])
            validate('look', dict(look['record'], schema=SCHEMAS['look'], schemaVersion=SCHEMA_VERSION['look'],
                                  id=look['id'], revision=max(1, look.get('expected', 0) + 1)), look['id'])
        prepared = []
        for item in items:
            kind, asset_id = item['kind'], item['id']
            if kind not in ('model', 'material'):
                raise ProjectError(400, f'Only models and materials are written together, not a {kind}.')
            self.place(kind, asset_id)
            record, files = item['record'], {n: bytes(d) for n, d in (item.get('files') or {}).items()}
            for name in files:
                if not isinstance(name, str) or not FILE_NAME.fullmatch(name):
                    raise bad('it names a file this editor doesn\'t keep (%r).' % str(name)[:60])
            if kind == 'model' and 'model.glb' in files:
                model = item.get('read')
                if model is None:
                    try:
                        model = model_file.read(files['model.glb'])
                        model_file.verify_pictures(model)
                    except model_file.ModelError as error:
                        raise ProjectError(422, f'The model {asset_id} can\'t be imported: {error}', code=error.code,
                                           where=error.where, **error.numbers) from None
                _same_slots(record, [s if s >= 0 else None for s in model['slots']])
                _same_detail(record, model)
            prepared.append((kind, asset_id, record, files, item.get('expected', 0), item.get('digest')))
        ids = [(k, a) for k, a, *_ in prepared]
        if len(set(ids)) != len(ids):
            raise ProjectError(400, 'An asset is named twice in one change.')
        self.recover()
        lock = prefab['store'].lock if prefab else contextlib.nullcontext()
        with lock, self.locked():
            stagings, steps, out = [], [], []
            try:
                if look is not None:
                    have = self._current('look', look['id'])
                    revision = have.get('revision', 0) if have else 0
                    if revision != look.get('expected', 0) or (look.get('digest') and content_digest(
                            'look', have, {}) != look['digest']):
                        raise ProjectError(409, f'The look {look["id"]} was saved since (revision {revision}).',
                                           code='conflict', kind='look', id=look['id'], revision=revision)
                if prefab is not None:
                    path = prefab['store']._find(prefab['id'])
                    here = prefab['store']._read(path) if path else None
                    revision = here.get('revision', 0) if isinstance(here, dict) else 0
                    if revision != prefab['expected'] or (prefab.get('digest') and prefab_digest(here) != prefab['digest']):
                        raise ProjectError(409, f'The prefab was saved since (revision {revision}).', code='conflict',
                                           kind='prefab', id=prefab['id'], revision=revision)
                for kind, asset_id, record, files, expected, digest in prepared:
                    current = self._current(kind, asset_id)
                    revision = current.get('revision', 0) if current else 0
                    # (a replace holds to the content it was reviewed over, not its revision alone: one deleted and made
                    # again since stands at the same revision, KB-178)
                    if expected != revision or (digest and content_digest(kind, current, {
                            n: e['sha256'] for n, e in current['files'].items()}) != digest):
                        raise ProjectError(409, f'The {kind} {asset_id} was saved since (revision {revision}).',
                                           code='conflict', kind=kind, id=asset_id, revision=revision)
                    said = []
                    if kind == 'model':
                        self._slot_materials(record, also={a for k, a, *_ in prepared if k == 'material'}, notes=said)
                        said += asset_breaks.references(self, asset_id, record,
                                                        also={a: r for k, a, r, *_ in prepared if k == 'model'})
                    stamp = now()
                    document = {k: v for k, v in record.items() if k not in ('schema', 'schemaVersion', 'id', 'revision',
                                                                              'savedAt', 'created', 'files')}
                    document = dict(schema=SCHEMAS[kind], schemaVersion=SCHEMA_VERSION[kind], id=asset_id,
                                    revision=revision + 1, **document, created=(current or {}).get('created') or stamp,
                                    savedAt=stamp)
                    staging, text = self._stage(kind, asset_id, document, files, current, keep=())
                    stagings.append(staging)
                    steps.append(dict(final=self.place(kind, asset_id), staging=staging,
                                      previous=self.previous(kind, asset_id),
                                      check=(RECORD[kind], hashlib.sha256(text.encode('utf-8')).hexdigest())))
                    self._state_folder('previous', kind)
                    self.kind_folder(kind).mkdir(parents=True, exist_ok=True)
                    out.append(dict(kind=kind, id=asset_id, revision=document['revision'], savedAt=document['savedAt'],
                                    digest=content_digest(kind, document, {n: e['sha256'] for n, e in document['files'].items()}),
                                    files=document['files'], **({'notes': said} if said else {})))
                saved = {}
                after, then, roots = None, None, [self.root]
                if look is not None:
                    have, stamp = self._current('look', look['id']), now()
                    fields = {k: v for k, v in look['record'].items() if k not in ('schema', 'schemaVersion', 'id', 'revision',
                                                                                   'savedAt', 'created', 'files')}
                    lookdoc = dict(schema=SCHEMAS['look'], schemaVersion=SCHEMA_VERSION['look'], id=look['id'],
                                   revision=look.get('expected', 0) + 1, **fields,
                                   created=(have or {}).get('created') or stamp, savedAt=stamp)
                    after = dict(kind='look', root=str(self.root), id=look['id'], revision=lookdoc['revision'],
                                 digest=content_digest('look', lookdoc, {}))

                    def then():
                        saved['look'] = self._save_look(look['id'], lookdoc, have)
                if prefab is not None:
                    doc = prefab['document']
                    after = dict(kind='prefab', root=str(prefab['store'].root), id=prefab['id'],
                                 revision=prefab['expected'] + 1, digest=prefab_digest(doc))

                    def then():
                        saved['prefab'] = prefab['store'].save(prefab['id'], doc, prefab['expected'])
                self._state_folder('journal')
                journal = self.state('journal', f'{MANY}{uuid.uuid4().hex}.json')
                warnings = publication.swap_many(journal, steps, roots, boundary, after, then)
            except publication.PublishError as error:
                for s in stagings:
                    shutil.rmtree(s, ignore_errors=True)
                raise ProjectError(409 if isinstance(error, publication.Blocked) else 500, str(error), code='swap') from None
            except OSError as error:
                for s in stagings:
                    shutil.rmtree(s, ignore_errors=True)
                raise ProjectError(500, f'Nothing was saved in {self.root}: {os_reason(error)}.') from None
            except Exception:
                for s in stagings:
                    shutil.rmtree(s, ignore_errors=True)
                raise
            # (a BaseException, the program ending, leaves the journal for the next recovery to settle)
        answer = dict(assets=out, prefab=saved.get('prefab'))
        if look is not None:
            answer['look'] = saved.get('look')
        if warnings:
            answer['notes'] = warnings
        return answer

    def _save_look(self, asset_id, document, current):
        validate('look', document, asset_id, writing=True)
        path = self.place('look', asset_id)
        try:
            self.kind_folder('look').mkdir(parents=True, exist_ok=True)
            if current is not None:
                previous = self.previous('look', asset_id)
                self._state_folder('previous', 'look')
                shutil.copyfile(path, previous.with_name(previous.name + '.tmp'))
                atomic_files.replace(previous.with_name(previous.name + '.tmp'), previous)
            atomic_files.write_text(path, json.dumps(document, indent=1, ensure_ascii=False) + '\n', sync=True,
                                    temp=path.with_name(f'.{uuid.uuid4().hex}.tmp'))
        except OSError as error:
            raise ProjectError(500, f'Nothing was saved in {self.root}: {os_reason(error)}.') from None
        return dict(kind='look', id=asset_id, revision=document['revision'], savedAt=document['savedAt'],
                    digest=content_digest('look', document, {}), files={})

    def import_gltf(self, gltf, sizes, read, **options):
        """A model from a .gltf and its files (model_bundle: `gltf` its name among `sizes` {name: size}, the files
        given, read by `read(name)`), made into one self-contained .glb that is imported as import_model imports one,
        the .gltf and the files it names kept under source/ (their given names as text, origin.sources)."""
        import model_bundle
        try:
            made = model_bundle.bundle(gltf, sizes, read)
        except model_file.ModelError as error:
            raise ProjectError(422, 'This model can\'t be imported: ' + str(error), code=error.code, where=error.where,
                               **error.numbers) from None
        except OSError as error:
            raise ProjectError(404, f'A file can\'t be read: {os_reason(error)}.', code='missing') from None
        stored = model_bundle.stored_names(made['sources'])
        extra = dict(files={stored[s['name']]: s['data'] for s in made['sources']},
                     sources=[dict(file=stored[s['name']], name=s['name']) for s in made['sources']], notes=made['notes'])
        return self.import_model(made['glb'], file_name=Path(gltf).name, extra=extra, **options)

    def import_model(self, source, name=None, tags=(), licence=None, credits=None, asset_id=None, preview=False,
                     file_name=None, model=None, extra=None):
        """A model from a self-contained .glb (a path, or its bytes with `file_name`): read through the one checked
        reader first, then copied in as a new asset (`asset_id`, else one made from its name). `preview`: what would be
        written, nothing written; `model`, with `preview`: the reader's model of these bytes, read already (an upload's
        check), not read again. `extra` (import_gltf's): the source files kept beside it, their given names and the
        bundle's notes. Answers {kind, id, record, facts, ...the save's answer}."""
        try:
            data = model_file.file_bytes(source)
            if model is None or not preview:
                model = model_file.read(data)
                model_file.verify_pictures(model)
        except model_file.ModelError as error:
            raise ProjectError(422, 'This model can\'t be imported: ' + str(error), code=error.code, where=error.where,
                               **error.numbers) from None
        except OSError as error:
            raise ProjectError(404, f'The file can\'t be read: {os_reason(error)}.', code='missing') from None
        original = file_name or (Path(source).name if not isinstance(source, (bytes, bytearray)) else 'model.glb')
        original = ''.join(c for c in str(original) if ord(c) >= 32)[:255] or 'model.glb'
        name = (name or Path(original).stem or 'Model').strip()[:120] or 'Model'
        if asset_id is not None:
            problem = asset_refs.id_problem(asset_id)
            if problem:
                raise ProjectError(400, problem[1] + '.')
        stamp = now()
        origin = dict(how='import', file=original, at=stamp)
        if extra:
            origin['sources'] = extra['sources']
        record = dict(name=name, tags=list(tags), origin=origin,
                      licence=licence, credits=credits, size=1, pivot=[0, 0, 0],
                      slots=model_slots(model), collision=import_collision(model), light=dict(density=MODEL_LIGHT))
        import model_detail
        levels = model_detail.groups(model)
        if levels:
            # (a file of several levels of detail builds its finest; the others are listed, never dropped unsaid)
            record['detail'] = dict(level=levels['finest'])
        facts = model_file.facts(model)
        facts['detail'] = levels
        if extra:
            facts['notes'] = list(extra['notes']) + facts['notes']
            facts['sources'] = [dict(row, bytes=len(extra['files'][row['file']])) for row in extra['sources']]
        import model_slots as conversion
        # (what each slot's conversion changes or leaves out: a cut-out, glass or a double-sided slot drawn opaque and
        # one-sided, its occlusion, its glow's colour; said at the import, never passed over)
        facts['slots'] = conversion.rows(model, record['slots'])
        if preview:
            chosen = asset_id or self.new_id('model', name)
            exists = self.record_path('model', chosen).exists()
            return dict(kind='model', id=chosen, preview=True, exists=exists, record=record, facts=facts, bytes=len(data),
                        sha256=hashlib.sha256(data).hexdigest())
        with self.locked():
            chosen = asset_id or self.new_id('model', name)
            if self.place('model', chosen).exists():
                raise ProjectError(409, f'There is a model {chosen} already: import this one with another id.',
                                   code='taken', id=chosen)
            answer = self.save('model', chosen, record, {'model.glb': data, **((extra or {}).get('files') or {})},
                               expected=0, read=model)
        return dict(answer, record=self.load('model', chosen), facts=facts)

    def reimport(self, asset_id, source, expected, file_name=None, extra=None, boundary=None, model=None):
        """The model `asset_id` taken again from a new file (a path, or its bytes with `file_name`), saved as its next
        revision if `expected` is its revision now (asset_reimport.plan: its size, pivot, collision, flags, light and each
        slot's settings kept where the slot is still there; the file and the files it was made from the new ones). The
        new file is read through the one checked reader first: one it refuses leaves the asset as it was. `extra`
        (import_gltf's): a .gltf's kept files and their given names. `model`: the reader's model of these bytes, read
        already. Answers the save's answer with the plan's words (`changes`)."""
        import asset_reimport
        try:
            data = model_file.file_bytes(source)
            if model is None:
                model = model_file.read(data)
                model_file.verify_pictures(model)
        except model_file.ModelError as error:
            raise ProjectError(422, 'This model can\'t be imported: ' + str(error), code=error.code, where=error.where,
                               **error.numbers) from None
        except OSError as error:
            raise ProjectError(404, f'The file can\'t be read: {os_reason(error)}.', code='missing') from None
        original = file_name or (Path(source).name if not isinstance(source, (bytes, bytearray)) else 'model.glb')
        original = ''.join(c for c in str(original) if ord(c) >= 32)[:255] or 'model.glb'
        record, files, _ = self.capture('model', asset_id)
        if record['revision'] != expected:
            raise ProjectError(409, f'This model was saved elsewhere since (revision {record["revision"]}).',
                               revision=record['revision'], code='conflict')
        try:
            old = model_file.read(files['model.glb'])
        except model_file.ModelError:
            old = None          # (an old file this reader no longer takes is replaced all the same)
        saved, said = asset_reimport.plan(record, old, model, original, (extra or {}).get('sources'))
        answer = self.save('model', asset_id, saved, {'model.glb': data, **((extra or {}).get('files') or {})},
                           expected=expected, read=model, keep=(), boundary=boundary)
        return dict(answer, changes=said)

    def adopt(self, kind, asset_id, record, files, expected=0):
        """A revision as another library holds it, put here whole under `asset_id` (a map maker's copy of one of the
        user's assets: tools/mapmaking/asset_transfers.py): its revision, its dates, its origin and every other field
        kept as they are, written, checked and swapped in as a save is (the model read through the one checked
        reader, the record by the validator), only while this store's revision of `asset_id` is `expected` (0:
        none). `files` ({name: bytes}) are every file the record names, each held to its SHA-256, and the revision
        written holds those alone. Answers as save."""
        if kind not in ('model', 'material'):
            raise ProjectError(400, f'Only a model or a material is copied whole, not a {kind}.')
        self.place(kind, asset_id)
        if not isinstance(record, dict) or not isinstance(record.get('files'), dict):
            raise bad('the record is not a record of its files.')
        files = {name: bytes(data) for name, data in (files or {}).items()}
        if sorted(files) != sorted(record['files']):
            raise bad('its files are not the ones its record names.')
        for name, data in files.items():
            entry = record['files'][name]
            if not isinstance(entry, dict) or len(data) != entry.get('bytes') or hashlib.sha256(data).hexdigest() != entry.get('sha256'):
                raise ProjectError(409, f'Its file {name} is not the one its record names.', code='damaged')
        if kind == 'model':
            try:
                model = model_file.read(files['model.glb'])
                model_file.verify_pictures(model)
            except model_file.ModelError as error:
                raise ProjectError(422, 'This model can\'t be read: ' + str(error), code=error.code, where=error.where,
                                   **error.numbers) from None
            _same_slots(record, [s if s >= 0 else None for s in model['slots']])
            _same_detail(record, model)
        document = {k: v for k, v in record.items() if k != 'files'}
        document['id'] = asset_id
        validate(kind, dict(document, files=record['files']), asset_id, writing=True)
        self.recover()
        with self.locked():
            current = self._current(kind, asset_id)
            revision = current.get('revision', 0) if current else 0
            if expected != revision:
                raise ProjectError(409, f'This {kind} was saved here since (revision {revision}).', revision=revision,
                                   code='conflict')
            notes = asset_breaks.references(self, asset_id, document) if kind == 'model' else []     # (in the lock)
            # (the revision is its own files alone: none of this store's revision before carried over, KB-185)
            answer = self._save_folder(kind, asset_id, document, files, current, None, keep=())
            return dict(answer, notes=notes) if notes else answer

    # ---- deleting and restoring
    def delete(self, kind, asset_id, expected=None):
        """The asset moved to .workshop/deleted (its previous revision with it), not erased: answers {kept, entry}. A
        newer schema's asset is left untouched (409). `expected`, when given, must be its revision now."""
        self.recover()
        with self.locked():
            current = self._current(kind, asset_id)
            if current is None:
                raise ProjectError(404, f'No such {kind}: {asset_id}.', code='missing')
            if expected is not None and current.get('revision') != expected:
                raise ProjectError(409, f'This {kind} was saved elsewhere since (revision {current.get("revision")}).',
                                   revision=current.get('revision'), code='conflict')
            # (a model that is another's wreck is deleted all the same, restorable: the models it serves are named)
            users = asset_breaks.wreck_users(self, asset_id) if kind == 'model' else []
            entry = f'{time.strftime("%Y%m%d-%H%M%S")} {asset_id}'
            folder = self._state_folder('deleted', kind)
            for n in range(2, 1000):
                if not (folder / entry).exists():
                    break
                entry = f'{time.strftime("%Y%m%d-%H%M%S")}-{n} {asset_id}'
            target = folder / entry
            place, previous = self.place(kind, asset_id), self.previous(kind, asset_id)
            moved = []
            try:
                target.mkdir()
                publication.move_folder(place, target / place.name)
                moved.append((place, target / place.name))
                if previous.exists():
                    publication.move_folder(previous, target / (DELETED_PREVIOUS + previous.suffix))
                    moved.append((previous, target / (DELETED_PREVIOUS + previous.suffix)))
            except OSError as error:
                # (a delete finishes whole or not at all: what had moved is put back, KB-182)
                for source, kept in reversed(moved):
                    try:
                        publication.move_folder(kept, source)
                    except OSError as again:
                        raise ProjectError(500, f'The {kind} could not be moved to the deleted assets ({os_reason(error)}), '
                                                f'nor put back ({os_reason(again)}): it is kept in {kept}; restore it '
                                                f'from the deleted assets.', code='delete') from None
                shutil.rmtree(target, ignore_errors=True)
                raise ProjectError(500, f'The {kind} could not be moved to the deleted assets: {os_reason(error)}. It is '
                                        f'as it was.', code='delete') from None
            out = dict(ok=True, kind=kind, id=asset_id, entry=entry, kept=target.relative_to(self.root).as_posix())
            if users:
                out['wreckOf'] = users
                out['notes'] = [dict(code='wreck-deleted', words='it was the wreck of %s: until it is restored, or they '
                                     'name another, they break and leave nothing' % ', '.join(u['id'] for u in users))]
            return out

    def deleted(self, kind=None):
        """The deleted assets kept: [{kind, id, entry, name, revision}], newest first."""
        out = []
        for k in ([kind] if kind else KINDS):
            folder = self.state('deleted', k)
            for entry in sorted(folder.iterdir(), reverse=True) if folder.is_dir() else []:
                asset_id = entry.name.split(' ', 1)[-1]
                path = entry / (asset_id + '.json' if k == 'look' else asset_id)
                try:
                    record = self._read_record(path if k == 'look' else path / RECORD[k]) or {}
                except ProjectError:
                    record = {}
                out.append(dict(kind=k, id=asset_id, entry=entry.name, name=record.get('name'), revision=record.get('revision')))
        return out

    def restore(self, kind, entry):
        """A deleted asset put back under its id, which must be free: answers {kind, id, revision}."""
        folder = self.state('deleted', kind)
        if not isinstance(entry, str) or entry not in [p.name for p in (folder.iterdir() if folder.is_dir() else [])]:
            raise ProjectError(404, f'No such deleted {kind}.', code='missing')
        asset_id = entry.split(' ', 1)[-1]
        place = self.place(kind, asset_id)
        with self.locked():
            if place.exists():
                raise ProjectError(409, f'Another {kind} has the id {asset_id} now: delete or rename it first.', code='taken')
            source = folder / entry / place.name
            self.kind_folder(kind).mkdir(parents=True, exist_ok=True)
            try:
                publication.move_folder(source, place)
                suffix = '.json' if kind == 'look' else ''
                previous = folder / entry / (DELETED_PREVIOUS + suffix)
                if not previous.exists() and 'previous' + suffix != place.name:
                    previous = folder / entry / ('previous' + suffix)       # (an entry an earlier editor wrote)
                if previous.exists() and not self.previous(kind, asset_id).exists():
                    self._state_folder('previous', kind)
                    publication.move_folder(previous, self.previous(kind, asset_id))
                shutil.rmtree(folder / entry, ignore_errors=True)
            except OSError as error:
                raise ProjectError(500, f'The {kind} could not be put back: {os_reason(error)}.') from None
            record = self.load(kind, asset_id)
        return dict(ok=True, kind=kind, id=asset_id, revision=record.get('revision'))

    # ---- favourites
    def favourites(self):
        """The assets starred ([`<kind>/<id>`]), kept in .workshop/favourites.json: this computer's, never a record's
        (a star is no revision of the asset). One that can't be read is none."""
        try:
            kept = json.loads(self.state(FAVOURITES).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return []
        return [k for k in kept.get('starred', []) if isinstance(k, str)] if isinstance(kept, dict) else []

    def star(self, kind, asset_id, on):
        """The asset starred (`on`) or not, under the lock: answers the favourites."""
        if kind not in KINDS:
            raise ProjectError(400, f'No asset kind {kind!r}: they are {", ".join(KINDS)}.')
        self.place(kind, asset_id)
        key = f'{kind}/{asset_id}'
        with self.locked():
            starred = [k for k in self.favourites() if k != key] + ([key] if on else [])
            try:
                atomic_files.write_text(self.state(FAVOURITES), json.dumps(dict(starred=starred)) + '\n',
                                        temp=self.state(f'.{uuid.uuid4().hex}.tmp'))
            except OSError as error:
                raise ProjectError(500, f'The favourites can\'t be written: {os_reason(error)}.') from None
        return starred


def model_slots(model):
    """A model's slots as its record keeps them: [{name, source}], one for each material its triangles take (in the
    order they first come; `source` None for the neutral slot of triangles with none). A slot may add its `glow`
    strength (the game's EmsValue, 1 left out), a `material` it is drawn with instead of the file's own ({asset,
    revision} or {game}), its `base` (SLOT_BASES) and its `backs` (true: a double-sided slot drawn from behind too);
    `reset_slot` takes them away again."""
    return [dict(name=model['materials'][s]['name'] if s >= 0 else 'No material', source=s if s >= 0 else None)
            for s in model['slots']]


def reset_slot(slot):
    """The slot as the file gives it: its name and its source binding, its glow, material, base and backs taken
    away."""
    return dict(name=slot['name'], source=slot.get('source'))


def import_collision(model):
    """A new model's collision (the asset library plan, D15): the file's helpers where it gives any for the parts it
    draws (UCX_ or UBX_ nodes), else filled boxes of COLLISION_CELL; either is changed on the asset, never by the
    editor itself."""
    usable = [h for h in model.get('helpers') or [] if h.get('matched') and not h.get('degenerate')]
    return dict(mode='given') if usable else dict(mode='boxes', cell=COLLISION_CELL)


def _same_detail(record, model):
    """A model's record's detail level is one its file names (model_detail.groups), or refused (422 detail-level)."""
    level = (record.get('detail') or {}).get('level')
    if level is None:
        return
    import model_detail
    levels = model_detail.groups(model)
    have = [r['level'] for r in (levels or {}).get('levels', [])]
    if level not in have:
        named = ', '.join(map(str, have)) or 'it names no levels'
        raise ProjectError(422, f'Its detail level {level} is none its file names ({named}).', code='detail-level',
                           level=level, levels=have)


PREFAB_STAMPS = ('revision', 'savedAt', 'created')


def prefab_digest(document):
    """A prefab's content as a change that saves it is judged by (commit_many's last write): a SHA-256 of its canonical
    JSON without what its store stamps as it saves it (its revision and dates)."""
    kept = {k: v for k, v in document.items() if k not in PREFAB_STAMPS}
    return hashlib.sha256(json.dumps(kept, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


def _landed(after):
    """Whether the last write of a change cut short (commit_many's prefab, or its saved look) was written: its store
    holds it at the revision the change gave it, with the content it wrote."""
    if isinstance(after, dict) and after.get('kind') == 'look':
        # (its file read as it is: the recovery holds the store's lock)
        try:
            path = AssetStore(after['root']).place('look', after['id'])
            record = json.loads(path.read_text(encoding='utf-8'))
        except (ProjectError, OSError, ValueError, KeyError):
            return False
        return isinstance(record, dict) and record.get('revision') == after.get('revision') \
            and content_digest('look', record, {}) == after.get('digest')
    if not isinstance(after, dict) or after.get('kind') != 'prefab':
        return False
    from prefabs import PrefabStore
    try:
        document = PrefabStore(after['root']).load(after['id'])
    except (ProjectError, OSError, ValueError, KeyError):
        return False
    return document.get('revision') == after.get('revision') and prefab_digest(document) == after.get('digest')


def _same_slots(record, have):
    """A model's record names the slots its file has (`have`: their sources), each once."""
    want = [s.get('source') for s in record.get('slots') or [] if isinstance(s, dict)]
    if sorted(map(str, want)) != sorted(map(str, have)):
        raise bad('its slots are not the materials its file\'s triangles take (%d in the file).' % len(have))


__all__ = ['AssetStore', 'DELETED_PREVIOUS', 'KINDS', 'SCHEMAS', 'SCHEMA_VERSION', 'READ_VERSIONS', 'content_digest',
           'validate', 'model_slots', 'reset_slot', 'slug']
