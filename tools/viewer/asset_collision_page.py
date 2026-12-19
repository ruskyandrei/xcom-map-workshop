"""What the asset view's Collision section asks of the server for boxes of the user's own (mode own; the asset library's
stage C1): a draft's boxes checked as a save would check them, their solids and what they close (their notes), with
the tiles one placement fills and covers (the same forecast asset_page.tiles gives a saved model); and a start for
the boxes made from another mode's solids (Start from…: the filled boxes or the file's helpers), in the record's form.
Reads only: nothing here writes the library. The rules are asset_store.own_boxes' (the record), model_collision's (the
solids, as_own) and model_tiles' (the forecast); the page keeps no second copy of any.

    POST /assets/models/<id>/collision.json     draft(store, cache, aid, body): body {collision: {mode: own, boxes},
                                                tiles?: true, turn?: 0..3} or {start: given|boxes|hulls, cell?: 12|24|48}

A draft's answer: {id, mode, ok, problem: null or {code, words} (the store's refusal of the boxes), solids (asset_page's
form: each solid's triangles, game axes, at the saved size and pivot), notes [words], closed [{cells, box}],
tiles?: asset_page.tiles' answer for the draft}. A start's answer: {id, from, cell?, boxes [the record's form, the
model's own frame], said [what was taken round], count, most (asset_store.OWN_BOXES), over (more than it takes: none
taken)}.
"""
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
from projects import ProjectError  # noqa: E402

paths.use('bake')
STARTS = ('given', 'boxes', 'hulls')


def _geometry(store, cache, aid):
    import asset_model
    import asset_page
    record = store.load('model', aid)
    data = store.read_file('model', aid, 'model.glb', record)
    geo, _ = asset_model.cached(cache, asset_page._digest_of(record), record, data)
    return record, geo


def draft(store, cache, aid, body):
    """A draft's own boxes, or a start for them (the module's notes)."""
    import asset_store
    if store is None:
        raise ProjectError(404, 'No assets folder is set.', code='missing', id=aid)
    if not isinstance(body, dict) or ('collision' in body) == ('start' in body):
        raise ProjectError(400, 'Send {collision: {mode: own, boxes}, tiles?, turn?} or {start: given|boxes|hulls, cell?}.')
    if 'start' in body:
        return start(store, cache, aid, body['start'], body.get('cell'))
    asked = body['collision']
    if not isinstance(asked, dict) or asked.get('mode') != 'own':
        raise ProjectError(400, 'A draft\'s collision is {mode: own, boxes}: the other modes are read by GET.')
    record, geo = _geometry(store, cache, aid)
    out = dict(id=aid, mode='own', ok=True, problem=None)
    try:
        boxes = asset_store.own_boxes(asked.get('boxes') or [])
    except ProjectError as error:
        return dict(out, ok=False, problem=dict(code='boxes', words=error.message), solids=[], notes=[], closed=[])
    import asset_page
    collision = dict(record['collision'], mode='own', boxes=boxes)
    drafted = asset_page.own_mode(geo, record, 'own', collision)
    solids, notes = asset_page.solids_of(drafted, 'own')
    out.update(solids=solids, notes=[n['words'] for n in notes], closed=list(drafted['collision'].get('closed') or []))
    if body.get('tiles'):
        turn = body.get('turn', 0)
        if isinstance(turn, bool) or not isinstance(turn, int):
            raise ProjectError(400, 'turn is 0, 1, 2 or 3 quarter turns.')
        out['tiles'] = asset_page.tiles_of(aid, record, drafted, 'own', None, turn)
    return out


def start(store, cache, aid, start_from, cell=None):
    """The solids of the mode `start_from` (with `cell` for filled boxes, else the record's) as boxes of the user's own
    in the model's own frame (model_collision.as_own): what Start from… puts in the draft."""
    import asset_store
    import made_model
    import model_collision
    if start_from not in STARTS:
        raise ProjectError(400, f'Start from one of {", ".join(STARTS)}, not {start_from!r}.')
    if cell is not None and (isinstance(cell, bool) or cell not in asset_store.COLLISION_CELLS):
        raise ProjectError(400, f'No collision cell {cell!r}: they are {", ".join(map(str, asset_store.COLLISION_CELLS))} units.')
    record, geo = _geometry(store, cache, aid)
    if start_from == 'boxes' and cell is None:
        cell = record['collision'].get('cell') or asset_store.COLLISION_CELL
    made = made_model.made_collision(geo, start_from, cell if start_from == 'boxes' else None)
    if made.get('error'):
        raise ProjectError(422, made['error']['message'], code=made['error']['code'])
    boxes, said = model_collision.as_own(made, record.get('size', 1.0), record.get('pivot', [0, 0, 0]))
    over = len(boxes) > asset_store.OWN_BOXES
    out = dict(id=aid, **{'from': start_from}, boxes=[] if over else boxes, said=said, count=len(boxes),
               most=asset_store.OWN_BOXES, over=over)
    if start_from == 'boxes':
        out['cell'] = cell
    return out


def answer(method, parts, store, cache, json_body):
    """(status, body) of the route (`parts` after `assets`), or None for another address or method."""
    if method != 'POST' or len(parts) != 3 or parts[0] != 'models' or parts[2] != 'collision.json':
        return None
    return 200, draft(store, cache, parts[1], json_body())


__all__ = ['STARTS', 'answer', 'draft', 'start']
