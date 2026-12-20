"""A model that breaks in battle, as the user's assets keep it (the asset library plan, 32.3 and 32.8; stage B1): the
record's `breaks`, the rules one asset's reference to another as its wreck keeps, and the words the editor and the map
maker say of it. asset_store.py checks a record through `check` and a save through `references`; the compiler
(tools/editor/model_edits.py) makes the Build's request from it.

The record (a model's `asset.json`, asset schema 1: an optional field, absent for a model that stays whole, so a
record written before reads, builds and stays byte for byte):

    "breaks": {"hitPoints": 90,                 1 to 2^31 - 1: the hit points a placement starts with (its own
                                                `durability` goes over them: 'indestructible' or a number)
               "wreck": {"asset": "<id>", "revision": n},
                                                another model of the library drawn in its place when it breaks, at
                                                the placement's pose and signed scale, pivot on pivot; absent: it
                                                leaves nothing
               "wreckOffset": {"move": [x, y, z], "turn": degrees, "size": factor},
                                                where its wreck stands against it (game units at size 1 in the model's
                                                frame, a turn about the up axis, a factor of 0.01 to 100), each part
                                                optional; only with a wreck; the model's own, so lining a wreck up
                                                for one model moves it for no other (tools/bake/model_wrecks.py)
               "effect": "<preset>", "blast": "<preset>",
                                                a preset's name each (tools/bake/break_presets.py: what a name is made
                                                of lives in the Build); absent: none
               "burnsFirst": true,              with a blast: whether it burns a turn first, as a car does; absent:
                                                the blast preset's own
               "bakedShadow": "none"}           whether it casts a baked shadow (stage B2): 'none', it casts none into
                                                the bake (nothing of it on the ground's light before or after it
                                                breaks); absent or 'kept', it casts one, which stays on the ground after
                                                it breaks, as the game's props' do (F-710)

    check(document)                 the record's `breaks` checked (asset_store's validator calls it): a ProjectError
                                    saying what is wrong and what to do. A model may not be its own wreck.
    references(store, aid, record, also)
                                    the rules across assets, at a save: its wreck may not break itself, a model that
                                    is another's wreck may not break, and a wreck named at a revision later than the
                                    store holds is refused; [note] of what is allowed and said (a wreck the store
                                    lacks: the model builds as leaving nothing until it is there)
    wreck_refusal(store, aid, record), users_refusal(store, aid)
                                    references' two rules apart (its wreck's; another's wreck made to break), each the
                                    error a save would meet, or None: what the asset view says before a save
    wreck_users(store, aid)         [dict(id, name)] of the models whose wreck is `aid` (a delete names them)
    wreck_of(record)                the wreck's id, or None
    hit_points(record, durability)  what a placement's actor is built with: (health, invincible)
    baked_shadow(record)            'none' or 'kept': whether it casts a baked shadow
    describe(record, names)         the record's break in words, for `mapmaker asset show` and the page
"""
import math
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_refs  # noqa: E402
from piece_durability import MAX_DURABILITY  # noqa: E402
from projects import ProjectError  # noqa: E402

paths.use('bake')
import break_presets  # noqa: E402

FIELDS = ('hitPoints', 'wreck', 'wreckOffset', 'effect', 'blast', 'burnsFirst', 'bakedShadow')
BAKED_SHADOWS = ('kept', 'none')     # bakedShadow: kept is the default (absent), as the game's props keep theirs
OFFSET_FIELDS = ('move', 'turn', 'size')
MOVE_MOST = 1e6             # as a pivot's
TURN_MOST = 360.0
SIZE_LOW, SIZE_HIGH = asset_refs.SCALE_LOW, asset_refs.SCALE_HIGH
PRESET = 40                 # a preset's name: a word of up to this many letters (what one is, is the Build's)
DEFAULT_HIT_POINTS = 90     # what the editor and the map maker set when none is given: the game's METAL toughness


def bad(message, code='breaks'):
    return ProjectError(422, 'This asset can\'t be used: ' + message, code=code)


def _number(value, low, high):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) and low <= value <= high


def _word(value):
    return isinstance(value, str) and 0 < len(value) <= PRESET and value.replace('-', '').isalnum() and value.islower()


def check(document):
    """The record's `breaks` (the module's notes), or a ProjectError naming what is wrong."""
    b = document.get('breaks')
    if not isinstance(b, dict):
        raise bad('its breaks are not a record: {"hitPoints": n, "wreck"?, "wreckOffset"?, "effect"?, "blast"?, '
                  '"burnsFirst"?, "bakedShadow"?}.')
    unknown = sorted(str(k) for k in set(b) - set(FIELDS))
    if unknown:
        raise bad(f'its breaks have {", ".join(unknown[:4])}, which this editor doesn\'t know.')
    hp = b.get('hitPoints')
    if isinstance(hp, bool) or not isinstance(hp, int) or not 1 <= hp <= MAX_DURABILITY:
        raise bad(f'its hit points are not a whole number from 1 to {MAX_DURABILITY:,}.')
    if 'wreck' in b:
        problem = asset_refs.reference_problem(b['wreck'], 'model')
        if problem:
            raise bad(f'its wreck is not a model of the library: {problem[1]}.')
        if b['wreck']['asset'] == document.get('id'):
            raise bad('it is its own wreck: a wreck is what is left, another model of the library. Name another '
                      'model as its wreck, or leave nothing.', code='wreck-self')
    if 'wreckOffset' in b:
        if 'wreck' not in b:
            raise bad('it has a wreck offset and no wreck: the offset places a wreck. Name its wreck, or take the '
                      'offset away.')
        o = b['wreckOffset']
        if not isinstance(o, dict) or set(o) - set(OFFSET_FIELDS):
            raise bad('its wreck offset is not {"move": [x, y, z], "turn": degrees, "size": a factor}.')
        if 'move' in o and not (isinstance(o['move'], list) and len(o['move']) == 3
                                and all(_number(v, -MOVE_MOST, MOVE_MOST) for v in o['move'])):
            raise bad('its wreck offset\'s move is not three numbers of game units.')
        if 'turn' in o and not _number(o['turn'], -TURN_MOST, TURN_MOST):
            raise bad(f'its wreck offset\'s turn is not a number of degrees from -{TURN_MOST:g} to {TURN_MOST:g}.')
        if 'size' in o and not _number(o['size'], SIZE_LOW, SIZE_HIGH):
            raise bad(f'its wreck offset\'s size is not a factor from {SIZE_LOW:g} to {SIZE_HIGH:g}.')
    for kind in ('effect', 'blast'):
        if kind in b and not _word(b[kind]):
            raise bad(f'its {kind} is not a preset\'s name (a word of lower-case letters).')
    if 'burnsFirst' in b:
        if not isinstance(b['burnsFirst'], bool):
            raise bad('its burnsFirst is not true or false.')
        if 'blast' not in b:
            raise bad('it burns first with no blast: burning first is how a blast goes off a turn later, as a car\'s. '
                      'Name its blast, or take burnsFirst away.')
    if 'bakedShadow' in b and b['bakedShadow'] not in BAKED_SHADOWS:
        raise bad('its bakedShadow is not "kept" or "none".')


def wreck_of(record):
    b = (record or {}).get('breaks') if isinstance(record, dict) else None
    w = b.get('wreck') if isinstance(b, dict) else None
    return w.get('asset') if isinstance(w, dict) else None


def wreck_users(store, aid, skip=()):
    """[dict(id, name)] of the store's models whose record names `aid` as its wreck, but `skip`'s: each record read as
    it is on disk (no listing, which settles journals: this is asked inside a change that holds the lock), one that
    can't be read passed over."""
    if store is None:
        return []
    folder = store.kind_folder('model')
    out = []
    try:
        entries = sorted(folder.iterdir(), key=lambda e: e.name) if folder.is_dir() else []
    except OSError:
        return []
    for entry in entries:
        if entry.name.startswith('.') or entry.name in skip or entry.name == aid or not entry.is_dir():
            continue
        try:
            record = store._read_record(entry / 'asset.json')
        except ProjectError:
            continue
        if wreck_of(record) == aid:
            out.append(dict(id=entry.name, name=record.get('name')))
    return out


def references(store, aid, record, also=None):
    """The rules across assets at a save of the model `aid` as `record` (the module's notes): [note] of what is let
    through and said, or a ProjectError. `also` {id: record}: the models written in the same change, which count as
    held (a bundle's import, commit_many)."""
    also = also or {}
    error, notes = wreck_refusal(store, aid, record, also)
    if error:
        raise error
    if isinstance(record.get('breaks'), dict):
        error = users_refusal(store, aid, also)
        if error:
            raise error
    return notes


def wreck_refusal(store, aid, record, also=None):
    """(the ProjectError a save of `record` meets for its wreck alone, or None; [note]): a wreck that breaks itself
    (wreck-breaks) or of a revision later than the library holds (wreck-revision) refused, one the library lacks said
    (wreck-missing). references' first rule; the asset view's choice of a wreck asks it of each model
    (asset_break_page.py)."""
    also = also or {}
    notes = []
    w = wreck_of(record)
    if w == aid:
        w = None        # (its own wreck: the record's validator refuses it, code wreck-self)
    if not w:
        return None, notes
    wanted = record['breaks']['wreck']['revision']
    if w in also:
        have = also[w]
    else:
        try:
            have = store._read_record(store.record_path('model', w))
        except ProjectError:
            have = None
    if have is None:
        notes.append(dict(code='wreck-missing', words='its wreck %s is not in the library: until it is, it breaks '
                          'and leaves nothing' % w))
        return None, notes
    if isinstance(have.get('breaks'), dict):
        return ProjectError(422, f'Its wreck {w} breaks itself: a wreck is what is left, and breaks no further. '
                            f'Name another model as its wreck, or set {w} to stay whole first.',
                            code='wreck-breaks', wreck=w), notes
    if w not in also and isinstance(have.get('revision'), int) and wanted > have['revision']:
        return ProjectError(422, f'It names revision {wanted} of its wreck {w}, which is at revision '
                            f'{have["revision"]}.', code='wreck-revision', wreck=w), notes
    return None, notes


def users_refusal(store, aid, also=None):
    """The ProjectError a save that makes the model `aid` break meets where it is another model's wreck (wreck-breaks,
    naming them), or None: references' second rule; the asset view says it before any save (asset_break_page.py)."""
    also = also or {}
    users = wreck_users(store, aid, skip=set(also))
    users += [dict(id=i, name=r.get('name')) for i, r in also.items() if i != aid and wreck_of(r) == aid]
    if not users:
        return None
    names = ', '.join(u['id'] for u in users[:6]) + (' and others' if len(users) > 6 else '')
    return ProjectError(422, f'It is the wreck of {names}: a wreck is what is left, and breaks no further. '
                        f'Name another wreck for {"it" if len(users) == 1 else "them"} first, or keep this model '
                        f'whole.', code='wreck-breaks', users=[u['id'] for u in users])


def judged_digest(record, file_digests, wreck_digest=None):
    """The digest an import judges a model by (asset_exchange.plan): its content digest (asset_store.content_digest)
    with its wreck's reference read as that wreck's content (`wreck_digest`: its content digest where the library or
    the bundle holds it, None where neither does), so a model is the same as one here only if its wreck is the same
    content too, whatever id and revision each library gives the wreck. A model that leaves none: its content digest."""
    import asset_store
    w = (record.get('breaks') or {}).get('wreck') if isinstance(record.get('breaks'), dict) else None
    if not isinstance(w, dict):
        return asset_store.content_digest('model', record, file_digests)
    # A missing wreck can be supplied later by id. Two absent wrecks need not be the same model.
    identity = dict(content=wreck_digest) if wreck_digest else dict(missing=w['asset'])
    judged = dict(record, breaks=dict(record['breaks'], wreck=identity))
    return asset_store.content_digest('model', judged, file_digests)


def baked_shadow(record):
    """'none' where the breaking model `record` casts no baked shadow, else 'kept' (the default, and a model that stays
    whole)."""
    b = (record or {}).get('breaks') if isinstance(record, dict) else None
    return 'none' if isinstance(b, dict) and b.get('bakedShadow') == 'none' else 'kept'


SHADOW_WORDS = dict(kept='Its baked shadow stays on the ground after it breaks, as the game\'s own props\' do.',
                    none='It casts no baked shadow: none on the ground before it breaks or after.')


def hit_points(record, durability=None):
    """(health, invincible) of a placement of the breaking model `record` with its own `durability` (None: the
    asset's hit points)."""
    hp = int(record['breaks']['hitPoints'])
    if durability == 'indestructible':
        return hp, True
    if isinstance(durability, int) and not isinstance(durability, bool):
        return durability, False
    return hp, False


def tiles_words(n):
    return '%.1f tiles' % (n / break_presets.TILE)


def describe(record, names=None, page=False):
    """The record's break in words ([line]): how it breaks and what it leaves, its hit points, its presets with what
    each does and whether it is offered; `names` {id: name} the wreck's name where known. A model that stays whole
    is one line that says so. `page`: the editor's own words, which say what the Build makes: a preset it does not
    offer (or know) is left out of them, as the Build leaves it out (the asset view's Breaking section names it in its
    own row, stage B2); `mapmaker asset show` says which presets exist and which are offered."""
    b = record.get('breaks') if isinstance(record, dict) else None
    if not isinstance(b, dict):
        return ['It stays whole in battle: it has no hit points.']
    w = wreck_of(record)
    lines = ['It breaks in battle at %s hit points (a placement may set its own, or make it indestructible), and %s.' % (
        f'{b["hitPoints"]:,}', 'leaves its wreck %s%s' % (w, ' ("%s")' % names[w] if names and names.get(w) else '')
        if w else 'leaves nothing')]
    o = b.get('wreckOffset')
    if w and o:
        lines.append('Its wreck stands moved by (%s), turned %g degrees and sized %g against it, pivot on pivot.' % (
            ', '.join('%g' % v for v in o.get('move', [0, 0, 0])), o.get('turn', 0), o.get('size', 1)))
    for kind in ('effect', 'blast'):
        name = b.get(kind)
        if not name:
            continue
        if page and not break_presets.offered(kind, name):
            continue
        if not break_presets.known(kind, name):
            lines.append(f'Its {kind} {name} is no preset this editor knows: it is built without it.')
            continue
        # (by its label: dust is shown as Rubble, break_presets.label)
        said = break_presets.words(kind, name) if kind == 'blast' else '%s: %s' % (break_presets.label(kind, name),
                                                                                 break_presets.words(kind, name))
        if not break_presets.offered(kind, name):
            said += ' (%s: it is built without it until then)' % break_presets.STATUS_WORDS.get(
                break_presets.status(kind, name)[0], 'not offered yet')
        lines.append(said + '.')
    if b.get('blast') and break_presets.known('blast', b['blast']) and (not page or break_presets.offered('blast', b['blast'])):
        burns = break_presets.burns(b['blast'], b.get('burnsFirst'))
        lines.append('It burns a turn first, then explodes.' if burns else 'It explodes as it breaks, with no burning first.')
        if burns and break_presets.offered('blast', b['blast']):
            lines.append(break_presets.BURN_REPLAY)
        lines.append('Its blast hurts soldiers and aliens and breaks what stands in reach: keep it away from where the '
                     'squad starts and from objectives.')
    if b.get('bakedShadow') == 'none':
        lines.append(SHADOW_WORDS['none'])
    return lines


__all__ = ['BAKED_SHADOWS', 'DEFAULT_HIT_POINTS', 'FIELDS', 'SHADOW_WORDS', 'baked_shadow', 'check', 'describe', 'hit_points',
           'judged_digest', 'references', 'tiles_words', 'users_refusal', 'wreck_of', 'wreck_refusal', 'wreck_users']
