"""What the asset view's Breaking fold asks of the server (the asset library plan, 32.1 and 32.8; mock design 7A; stage
B2): what it offers a model (the wrecks it may take, each refusal the store would make said with its remedy, the
presets with what each is and adds to a map, the hit points' range), and a draft's `breaks` checked by the store's own
rules before any save, with its wreck's tiles where it is asked for. Reads only: nothing here writes the library. The
rules are asset_breaks.py's and the presets break_presets.py's; the page keeps no second copy of either.

    GET  /assets/presets.json                   presets(): the presets alone (a placed model's panel and ring)
    GET  /assets/models/<id>/breaks.json        choices(store, aid)
    POST /assets/models/<id>/breaks.json        draft(store, cache, aid, body): body {breaks: the draft's record or null
                                                (it stays whole), tiles?: true (its wreck's forecast), turn?: 0..3}

choices' answer:

    {version, id, refusal: null or {code: 'wreck-breaks', words, users: [id]} (it is another model's wreck: it may not
     break, said before the save), wrecks: {id: {ok, code?, short?, words?}} for every model of the library (ok: it may
     be this one's wreck; else the store's refusal: 'wreck-self' this model itself, 'wreck-breaks' one that breaks,
     'unreadable'; models only: a material or any other kind of asset is never a wreck, and is not listed), effects: [preset row], blasts: [preset row], hitPoints: {default, most}, shadows: {kept, none},
     bring: {path: {disk, bytes}} (each effect and sound a preset plays, what it adds to a map that lacks it: the page
     counts each once)}

A preset row: {name, label, words, offered (break_presets.offered: the page lists only the offered ones, and names one
that is not only where the record already names it, as left out by the Build), plays [paths], disk, bytes (what bringing them
into a map that lacks them adds, once a map: break_presets.BRING_DISK, BRING_BYTES)}; an effect's `systems` (its
particle systems, which the page draws where the open map's export has them) and `lasting`; a blast's `blasts`
[{radius, damage, offset}] (offsets in the actor's frame from its pivot, units), `reach` (the farthest a blast reaches
from its middle), `damage`, `radius`, `burns` (its own default), the burning turn's `burnPlays`, `burnDisk`,
`burnBytes`, and the particle systems the page plays for it (`system`, and the fire's `burnSystem`).

draft's answer: {id, ok, problem: null or {code, words, wreck?, users?} (check's or references' ProjectError, as a save
would meet it), notes [{code, words}] (a wreck the library lacks), words (describe's lines as the editor says them:
what the Build makes, a preset it does not offer left out), wreck?: {id, name, users:
[{id, name}]} (the models that would leave it, this one counted), tiles?: asset_page's wreck tiles of the draft}.
"""
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_breaks  # noqa: E402
from piece_durability import MAX_DURABILITY  # noqa: E402
from projects import ProjectError  # noqa: E402

paths.use('bake')
import break_presets  # noqa: E402

VERSION = 1
SHORT = {'wreck-self': 'this model', 'wreck-breaks': 'breaks itself', 'wreck-revision': 'a later revision',
         'unreadable': 'can\'t be read'}


def _sizes(paths_):
    disk = sum(break_presets.bring_disk(p) or 0 for p in paths_)
    memory = sum(break_presets.bring_bytes(p) or 0 for p in paths_)
    return disk, memory


def preset_rows(kind):
    """The presets of `kind` ('effect' or 'blast') as the fold lists them (the module's notes)."""
    out = []
    for name in break_presets.names(kind):
        offered = break_presets.offered(kind, name)
        plays = break_presets.assets_of(name if kind == 'effect' else None, name if kind == 'blast' else None, False)
        disk, memory = _sizes(plays)
        # (the label a preset is shown by: dust's is Rubble, break_presets.label)
        row = dict(name=name, label=break_presets.label(kind, name), words=break_presets.words(kind, name), offered=offered,
                   plays=plays, disk=disk, bytes=memory)
        if kind == 'effect':
            spec = break_presets.EFFECTS[name]
            row.update(systems=[s for s, _, _ in spec['effects']], lasting=bool(spec.get('lasting')))
        else:
            spec = break_presets.BLASTS[name]
            far, damage = break_presets.reach(name)
            burn = [p for p in break_presets.assets_of(None, name, True) if p not in plays]
            bdisk, bmemory = _sizes(burn)
            row.update(blasts=[dict(radius=r, damage=a, offset=list(o)) for r, a, o in spec['blasts']], reach=far,
                       damage=damage, radius=spec['blasts'][0][0], burns=bool(spec['burns']), burnPlays=burn,
                       burnDisk=bdisk, burnBytes=bmemory, system=spec['system'], burnSystem=break_presets.FIRE['system'])
        out.append(row)
    return out


def _verdict(store, aid, record, row):
    """Whether the listing's model `row` may be the wreck of `aid` (its record `record`), by the store's rules."""
    wid = row['id']
    if wid == aid:
        return dict(ok=False, code='wreck-self', short=SHORT['wreck-self'],
                    words='A model is not its own wreck: the wreck is what is left, another model of the library.')
    if row.get('state') != 'ok':
        return dict(ok=False, code='unreadable', short=SHORT['unreadable'],
                    words=row.get('error') or 'It can\'t be read: it can\'t be a wreck until it can.')
    draft = dict(record, breaks=dict(hitPoints=asset_breaks.DEFAULT_HIT_POINTS,
                                     wreck=dict(asset=wid, revision=int(row.get('revision') or 1))))
    error, _ = asset_breaks.wreck_refusal(store, aid, draft)
    if error is None:
        return dict(ok=True)
    code = error.extra.get('code', 'breaks')
    return dict(ok=False, code=code, short=SHORT.get(code, 'not a wreck'), words=error.message)


def choices(store, aid):
    """What the fold offers the model `aid` (the module's notes)."""
    if store is None:
        raise ProjectError(404, 'No assets folder is set.', code='missing', id=aid)
    record = store.load('model', aid)
    refusal = asset_breaks.users_refusal(store, aid)
    wrecks = {row['id']: _verdict(store, aid, record, row) for row in store.list('model')}
    return dict(version=VERSION, id=aid,
                refusal=dict(code=refusal.extra.get('code'), words=refusal.message, users=refusal.extra.get('users', []))
                if refusal else None,
                wrecks=wrecks, effects=preset_rows('effect'), blasts=preset_rows('blast'),
                hitPoints=dict(default=asset_breaks.DEFAULT_HIT_POINTS, most=MAX_DURABILITY),
                shadows=dict(asset_breaks.SHADOW_WORDS), bring=bring_table())


def bring_table():
    """{path: {disk, bytes}} of every effect and sound a preset plays, as much as it adds to a map that lacks it."""
    out = {}
    for kind in ('effect', 'blast'):
        for name in break_presets.names(kind):
            for burns in (False, True):
                for path in break_presets.assets_of(name if kind == 'effect' else None, name if kind == 'blast' else None,
                                                    burns):
                    out[path] = dict(disk=break_presets.bring_disk(path) or 0, bytes=break_presets.bring_bytes(path) or 0)
    return out


def draft(store, cache, aid, body):
    """A draft's `breaks` checked as a save would check it, said (the module's notes)."""
    if store is None:
        raise ProjectError(404, 'No assets folder is set.', code='missing', id=aid)
    if not isinstance(body, dict) or 'breaks' not in body:
        raise ProjectError(400, 'Send {breaks: the draft\'s breaks, or null, tiles?, turn?}.')
    saved = store.load('model', aid)
    record = {k: v for k, v in saved.items() if k != 'breaks'}
    if body['breaks'] is not None:
        record['breaks'] = body['breaks']
    problem, notes = None, []
    try:
        if body['breaks'] is not None:
            asset_breaks.check(dict(record, id=aid))
        notes = asset_breaks.references(store, aid, record)
    except ProjectError as error:
        problem = dict(code=error.extra.get('code', 'breaks'), words=error.message,
                       **{k: error.extra[k] for k in ('wreck', 'users') if k in error.extra})
    names, out = {}, dict(id=aid, ok=problem is None, problem=problem, notes=notes)
    wid = asset_breaks.wreck_of(record) if problem is None or problem.get('code') != 'breaks' else None
    if wid and wid != aid:
        try:
            names[wid] = store.load('model', wid).get('name')
        except ProjectError:
            pass
        users = [u for u in asset_breaks.wreck_users(store, wid) if u['id'] != aid]
        out['wreck'] = dict(id=wid, name=names.get(wid), users=users + [dict(id=aid, name=saved.get('name'))])
    out['words'] = asset_breaks.describe(record, names, page=True) if problem is None else []
    if body.get('tiles') and problem is None and wid:
        import asset_page
        turn = body.get('turn', 0)
        if isinstance(turn, bool) or not isinstance(turn, int):
            raise ProjectError(400, 'turn is 0, 1, 2 or 3 quarter turns.')
        out['tiles'] = asset_page._wreck_tiles(store, cache, aid, saved, turn, draft=record)
    return out


def presets():
    """GET /assets/presets.json: the presets alone, for a placed model's Model section and its ring (model_wreck.js):
    {version, effects, blasts, bring}."""
    return dict(version=VERSION, effects=preset_rows('effect'), blasts=preset_rows('blast'), bring=bring_table())


def answer(method, parts, store, cache, json_body):
    """(status, body) of the routes (`parts` after `assets`), or None for another address."""
    if method == 'GET' and parts == ['presets.json']:
        return 200, presets()
    if len(parts) != 3 or parts[0] != 'models' or parts[2] != 'breaks.json':
        return None
    if method == 'GET':
        return 200, choices(store, parts[1])
    if method == 'POST':
        return 200, draft(store, cache, parts[1], json_body())
    return None


__all__ = ['SHORT', 'VERSION', 'answer', 'bring_table', 'choices', 'draft', 'preset_rows', 'presets']
