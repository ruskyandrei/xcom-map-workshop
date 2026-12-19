"""A model's own collision boxes through mapmaker (the asset library's stage C1): `mapmaker asset set <id> --solids
<file.json>` and `mapmaker asset import <file> --solids <file.json>` read boxes the way a modeller writes them down,
and `mapmaker asset show <id>` gives them back the same way (data.solids).

A solids file is JSON: a list of boxes, an object with `solids` holding that list, or an object keyed by a model's
name each holding one of those (a kit's file for several models; `--solids-for <name>` picks one, else the model's
name, its id or its file's name, any case). A box is `{"box": [min X, max X, min Y, max Y, min Z, max Z]}` in game
units from the model's pivot at size 1 (X and Y across, Z up), with `"turn": <degrees>` for one turned about the up
axis through its middle (+X toward +Y, as a placement's turn). Anything else in the file (a `mode` beside `solids`)
is passed over. The record keeps each box in the model's own frame (asset_store.own_boxes): its middle is the box's
middle plus the pivot, so the boxes stay on the mesh when the size or the pivot changes afterwards.
"""
import json
import re
from pathlib import Path

import paths
paths.use('viewer', 'bake')
import asset_store  # noqa: E402

from command_results import FAILED, UNAVAILABLE, USAGE, Stop


def _key(word):
    """A name as a solids file's key is matched: any case, spaces, dashes and underscores passed over."""
    return re.sub(r'[\s_\-]+', '', str(word)).lower()


def read(path, names, pivot):
    """The own boxes (record form) of the solids file `path` for the model known by `names` (its --solids-for, or its
    name, id and file's name), with its pivot `pivot`; ([boxes], the key taken or None). A Stop where the file can't
    be read, holds no entry for the model, or a box is malformed."""
    path = Path(path)
    if not path.is_file():
        raise Stop(UNAVAILABLE, '%s is not a file' % path, code='solids-missing', next='name the solids file (.json)')
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as error:
        raise Stop(FAILED, '%s is not a JSON file: %s' % (path, error), code='solids-json')
    taken = None
    if isinstance(data, dict) and 'solids' not in data:
        keys = {_key(k): k for k in data}
        found = [keys[_key(n)] for n in names if n and _key(n) in keys]
        if not found:
            raise Stop(USAGE, '%s holds the solids of %s, none of them this model (%s): name one with --solids-for' % (
                path, ', '.join(sorted(map(str, data))) or 'nothing', ', '.join(n for n in names if n)), code='solids-for')
        taken = found[0]
        data = data[taken]
    if isinstance(data, dict):
        data = data.get('solids')
    if not isinstance(data, list):
        raise Stop(USAGE, '%s: the solids are a list of {"box": [min X, max X, min Y, max Y, min Z, max Z]}' % path,
                   code='solids-form')
    boxes = [own_box(entry, k, pivot, path) for k, entry in enumerate(data)]
    if len(boxes) > asset_store.OWN_BOXES:
        raise Stop(USAGE, '%s gives %d boxes: a model keeps at most %d of its own' % (path, len(boxes), asset_store.OWN_BOXES),
                   code='solids-count')
    return boxes, taken


def own_box(entry, k, pivot, path='the solids'):
    """One entry of a solids file as a box of the record, its middle in the model's own frame (the box's from its pivot
    plus the pivot); a Stop naming it where it is malformed."""
    where = '%s, box %d' % (path, k + 1)
    if not isinstance(entry, dict) or set(entry) - {'box', 'turn'} or 'box' not in entry:
        raise Stop(USAGE, '%s: a box is {"box": [min X, max X, min Y, max Y, min Z, max Z]}, with "turn" for a turned one'
                   % where, code='solids-form')
    b, turn = entry['box'], entry.get('turn', 0)
    numbers = isinstance(b, list) and len(b) == 6 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in b)
    if not numbers or not isinstance(turn, (int, float)) or isinstance(turn, bool):
        raise Stop(USAGE, '%s: six numbers, min and max of X, Y and Z, and a turn in degrees' % where, code='solids-form')
    lo, hi = asset_store.OWN_SIDE
    sides = [b[1] - b[0], b[3] - b[2], b[5] - b[4]]
    if any(not lo <= s <= hi for s in sides):
        raise Stop(USAGE, '%s: each side is from %g to %g units (min below max), not %s' % (
            where, lo, hi, ', '.join('%g' % s for s in sides)), code='solids-size')
    if abs(turn) > asset_store.OWN_TURN:
        raise Stop(USAGE, '%s: a turn is within %g degrees either way' % (where, asset_store.OWN_TURN), code='solids-turn')
    centre = [(b[0] + b[1]) / 2 + pivot[0], (b[2] + b[3]) / 2 + pivot[1], (b[4] + b[5]) / 2 + pivot[2]]
    out = dict(centre=[_tidy(v) for v in centre], size=[_tidy(s) for s in sides])
    if turn:
        out['turn'] = _tidy(turn)
    return out


def _tidy(v):
    """A number as JSON keeps it: a whole one as an int-valued float, else as it is (nothing rounded)."""
    return float(v)


def as_input(boxes, pivot):
    """The record's own boxes as a solids file gives them (from the pivot at size 1): [{box, turn?}]."""
    out = []
    for b in boxes or ():
        c = [b['centre'][i] - pivot[i] for i in range(3)]
        s = b['size']
        row = dict(box=[c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2])
        if b.get('turn'):
            row['turn'] = b['turn']
        out.append(row)
    return out


def words(collision):
    """A collision record in a few words for what changed, as asset set says other fields ("cell 24, mode boxes"), its
    own boxes counted ("boxes 3, mode own")."""
    return ', '.join('%s %s' % (k, len(v) if k == 'boxes' else v) for k, v in sorted(collision.items()))


def change(new, args, said):
    """`--solids <file>` (and `--solids-for <name>`) into the record `new`: its own boxes in place of those it keeps, its
    mode own unless --collision names another (the boxes are kept whatever the mode; --cell with --collision boxes).
    What changed into `said`."""
    if getattr(args, 'solids', None) is None:
        if getattr(args, 'solids_for', None):
            raise Stop(USAGE, '--solids-for names the model in a solids file: give --solids <file.json> with it',
                       code='usage')
        return
    names = [args.solids_for] if args.solids_for else [new.get('name'), getattr(args, 'id', None),
                                                       Path((new.get('origin') or {}).get('file') or '').stem]
    boxes, taken = read(args.solids, names, new.get('pivot') or [0, 0, 0])
    coll = dict(new['collision'])
    coll['mode'] = args.collision or 'own'
    if coll['mode'] == 'boxes':
        coll['cell'] = args.cell or coll.get('cell') or asset_store.COLLISION_CELL
    elif getattr(args, 'cell', None) is not None:
        raise Stop(USAGE, '--cell is the filled boxes\' cell: give it with --collision boxes', code='cell')
    else:
        coll.pop('cell', None)
    if not boxes and coll['mode'] == 'own':
        raise Stop(USAGE, '%s gives no box: its collision would be none (give --collision none for that)' % args.solids,
                   code='solids-none')
    if boxes:
        coll['boxes'] = boxes
    else:
        coll.pop('boxes', None)
    if coll != new['collision']:
        said.append('collision %s -> %s (from %s%s)' % (words(new['collision']), words(coll), Path(args.solids).name,
                                                        ', its entry "%s"' % taken if taken else ''))
        new['collision'] = coll


def add_arguments(p):
    """--solids and --solids-for on asset set and asset import."""
    p.add_argument('--solids', type=Path, metavar='<file.json>', help='collision boxes of its own from a JSON file: '
                   '[{"box": [min X, max X, min Y, max Y, min Z, max Z], "turn": <degrees>}] in game units from its '
                   'pivot at size 1, or an object keyed by models\' names holding {"solids": [...]}; the collision '
                   'mode becomes own unless --collision says another')
    p.add_argument('--solids-for', metavar='<name>', help='the entry of a solids file keyed by models\' names (default: '
                   'the model\'s name, id or file\'s name, any case)')
