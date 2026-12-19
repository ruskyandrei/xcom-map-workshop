"""A model imported again from a new file (the asset library plan, 4.2 and 10.1): what would change, said before
anything is written, and the new revision that keeps what the user set on the asset.

    plan(record, old, new, file_name, sources=None)
        (the record the new revision is saved with, the preview) of the model `record` (as the store keeps it, every
        field it has carried, a newer tool's too) taken again from the model `new` (model_file.read's of the new file;
        `old` the one of its file now). `sources`: a .gltf's kept files ([{file, name}]), or None for a .glb.
    preview_of(store, cache, aid, data, weigh=None, sources=None, file_name=None, model=None)
        the preview for the page and the map maker: the plan's words with the model's size, tiles, triangles and
        collision before and after (asset_model's facts at the record's size and pivot), and one placement's weight
        before and after where `weigh` gives it. Nothing is written.

What the user set on the asset survives: its size, pivot, collision mode and cell, flags, light (density and charts),
detail level (where the new file still names it; else the finest it names, said), name, tags, licence, credits and any
field this editor does not know. Each slot is matched to one of the new file's materials by its name, then the slots
left by their order in the file: a slot matched keeps its glow strength, its bound material and every other field it
has, and takes the new file's name and binding; a slot the new file lacks is named, with what it had set; one the new
file adds starts as the file gives it. The file and the files it was made from are the new ones: none of the old file's
is carried. The origin says the new file's name and when it came.

A change that would surprise a map placing the model (its box much larger, or standing elsewhere about its pivot, a
collision of the file's own helpers that the new file no longer gives) is said as a warning; nothing is refused for it.
"""
import asset_store
from projects import now

GROWS = 1.5         # a side this many times longer (and a tile more) is "much larger"
MOVES = 24.0        # its box's foot moved this many units about the pivot is "standing elsewhere"
OVERRIDES = ('glow', 'material')    # what a slot may carry that the asset view or a tool set


def _slot_rows(record):
    return [dict(s) for s in record.get('slots') or [] if isinstance(s, dict)]


def match_slots(old_slots, new_slots):
    """Each new slot's match among the old ones: by name first, then the old slots left by their order in the file.
    Gives ([(new slot, old slot or None, how: 'name' | 'order' | None)], [old slots matched by none])."""
    taken = set()
    out = [None] * len(new_slots)
    for k, slot in enumerate(new_slots):
        hit = next((j for j, o in enumerate(old_slots) if j not in taken and o.get('name') == slot['name']), None)
        if hit is not None:
            taken.add(hit)
            out[k] = (slot, old_slots[hit], 'name')
    left = [j for j in range(len(old_slots)) if j not in taken]
    for k, slot in enumerate(new_slots):
        if out[k] is None:
            if left:
                j = left.pop(0)
                taken.add(j)
                out[k] = (slot, old_slots[j], 'order')
            else:
                out[k] = (slot, None, None)
    return out, [old_slots[j] for j in range(len(old_slots)) if j not in taken]


def _carried(old):
    """What a slot set on the asset carries over (every field but its name and its file binding)."""
    return {k: v for k, v in old.items() if k not in ('name', 'source')}


def plan(record, old, new, file_name, sources=None):
    """The record the reimport saves and what it changes (the module's notes)."""
    import model_detail
    new_slots = asset_store.model_slots(new)
    pairs, gone = match_slots(_slot_rows(record), new_slots)
    slots, rows = [], []
    for slot, was, how in pairs:
        made = dict(slot, **(_carried(was) if was else {}))
        slots.append(made)
        if was is None:
            rows.append(dict(state='added', name=slot['name']))
        elif how == 'order' and was.get('name') != slot['name']:
            rows.append(dict(state='renamed', name=slot['name'], was=was.get('name'), kept=sorted(_carried(was))))
        else:
            rows.append(dict(state='kept', name=slot['name'], kept=sorted(_carried(was))))
    for was in gone:
        rows.append(dict(state='removed', name=was.get('name'), lost=sorted(_carried(was))))
    out = {k: v for k, v in record.items() if k not in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt', 'created',
                                                        'files')}
    out['slots'] = slots
    origin = dict(record.get('origin') or {})
    origin.update(how='import', file=file_name or origin.get('file') or 'model.glb', at=now())
    origin.pop('sources', None)
    if sources:
        origin['sources'] = sources
    out['origin'] = origin
    notes = []
    level = (record.get('detail') or {}).get('level')
    levels = model_detail.groups(new)
    have = [r['level'] for r in (levels or {}).get('levels', [])]
    if level is not None and level not in have:
        if levels:
            out['detail'] = dict(level=levels['finest'])
            notes.append(dict(code='detail-level', warn=True, words='its detail level %d is none the new file names: '
                              'the new file\'s finest, %d, is built' % (level, levels['finest'])))
        else:
            out.pop('detail', None)
            notes.append(dict(code='detail-level', warn=True, words='the new file names no levels of detail: all of '
                              'it is built (it built level %d)' % level))
    elif level is None and levels:
        out['detail'] = dict(level=levels['finest'])
        notes.append(dict(code='detail-level', words='the new file names %d levels of detail: its finest, %d, is built'
                          % (len(have), levels['finest'])))
    helpers = lambda m: sum(1 for h in m.get('helpers') or [] if h.get('matched') and not h.get('degenerate'))  # noqa: E731
    given = dict(before=helpers(old) if old else None, after=helpers(new))
    mode = (record.get('collision') or {}).get('mode')
    if mode == 'given' and not given['after']:
        notes.append(dict(code='helpers-gone', warn=True, words='its collision is the file\'s own helpers, and the new '
                          'file gives none it can use: a placement would have no collision until Collision takes another '
                          'mode'))
    elif mode != 'given' and given['after'] and not given['before']:
        notes.append(dict(code='helpers-new', words='the new file gives %d collision helper(s) (UCX_, UBX_): Collision\'s '
                          'In the file uses them' % given['after']))
    for row in rows:
        if row['state'] == 'removed' and row['lost']:
            notes.append(dict(code='slot-gone', warn=True, words='its slot "%s" is gone from the new file, with its %s'
                              % (row['name'], ' and '.join(_override_words(row['lost'])))))
    return out, dict(slots=rows, helpers=given, notes=notes)


def _override_words(keys):
    return [dict(glow='glow strength', material='bound material').get(k, k) for k in keys]


def _box_words(before, after):
    """The warnings a map placing the model would meet: much larger, or standing elsewhere about its pivot."""
    out = []
    b, a = before['box'], after['box']
    grows = [i for i in range(3) if a[i + 3] - a[i] > GROWS * max(b[i + 3] - b[i], 1.0) and a[i + 3] - a[i] - (b[i + 3] - b[i]) >= 96]
    if grows:
        out.append(dict(code='larger', warn=True, words='it is much larger than it was (%s): its placements grow with it'
                        % ', '.join('%s %.1f to %.1f tiles' % ('xyz'[i], (b[i + 3] - b[i]) / 96, (a[i + 3] - a[i]) / 96)
                                    for i in grows)))
    # (the pivot's place in its box: where along each side it lies, 0 at the low end and 1 at the high; a model grown
    # from its corner keeps its pivot there, one drawn elsewhere in the new file stands elsewhere on its placements)
    was, now_ = pivot_place(b), pivot_place(a)
    shifted = [i for i in range(3) if abs(now_[i] - was[i]) > 0.25 and abs((a[i] - b[i]) + (a[i + 3] - b[i + 3])) / 2 > MOVES]
    if shifted:
        move = [((a[i] + a[i + 3]) - (b[i] + b[i + 3])) / 2 for i in range(3)]
        out.append(dict(code='moved', warn=True, words='it stands elsewhere about its pivot: its middle moves %.0f, %.0f '
                        'and %.0f units, and so does every placement of it (the pivot keeps its numbers: Size and pivot\'s '
                        'commands put it on the new box)' % tuple(move)))
    return out


def pivot_place(box):
    """Where the pivot (the frame's origin) lies along each side of `box`: 0 at its low end, 1 at its high end."""
    return [(0.0 - box[i]) / (box[i + 3] - box[i]) if box[i + 3] - box[i] > 1e-6 else 0.0 for i in range(3)]


def preview_of(store, cache, aid, data, weigh=None, sources=None, file_name=None, model=None):
    """The preview (the module's notes): {id, revision, file, record (what would be saved), before, after, slots,
    notes, helpers, weight?}. A file the reader refuses raises its ModelError; nothing is written."""
    import asset_model
    import hashlib
    import model_file
    record, files, digest = store.capture('model', aid)
    old = model_file.read(files['model.glb'])
    new = model_file.read(data) if model is None else model
    if model is None:
        model_file.verify_pictures(new)
    saved, said = plan(record, old, new, file_name, sources)
    old_geo, _ = asset_model.cached(cache, digest, record, files['model.glb'])
    sha = hashlib.sha256(data).hexdigest()
    new_record = dict(saved, schema=asset_store.SCHEMAS['model'], schemaVersion=asset_store.SCHEMA_VERSION['model'], id=aid,
                      files={'model.glb': dict(role='model', bytes=len(data), sha256=sha)})
    new_digest = asset_store.content_digest('model', new_record, {'model.glb': sha})
    new_geo, _ = asset_model.cached(cache, new_digest, new_record, data)
    before, after = asset_model.facts(old_geo), asset_model.facts(new_geo)
    notes = _box_words(before, after) + said['notes'] + [dict(code=n['code'], words=n['message']) for n in new['notes']]
    out = dict(id=aid, name=record['name'], revision=record['revision'], file=file_name, bytes=len(data),
               before=_short(before), after=_short(after), slots=said['slots'], helpers=said['helpers'], notes=notes,
               pivot=record['pivot'], size=record['size'], collision=record['collision'], digest=new_digest,
               pivotPlace=dict(before=_rounded(pivot_place(before['box'])), after=_rounded(pivot_place(after['box']))),
               same=new_digest == digest, record=saved)
    if weigh is not None:
        try:
            out['weight'] = dict(before=_weight(weigh(record, files, digest)),
                                 after=_weight(weigh(new_record, {'model.glb': data}, new_digest)))
        except Exception as error:      # noqa: BLE001 (a forecast that can't be made is said, the preview kept)
            out['weightError'] = str(error)
    return out


def _rounded(values):
    return [round(v, 3) for v in values]


def _weight(table):
    return dict(disk=table['disk'], memory=table['memory'])


def _short(facts):
    keep = ('box', 'size', 'tiles', 'levels', 'storeys', 'triangles', 'parts', 'slots', 'dropped')
    out = {k: facts.get(k) for k in keep}
    c = facts.get('collision') or {}
    out['collision'] = {k: c.get(k) for k in ('mode', 'cell', 'pieces', 'boxes', 'hulls')} if c else None
    return out


__all__ = ['match_slots', 'pivot_place', 'plan', 'preview_of']
