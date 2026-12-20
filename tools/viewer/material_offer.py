"""The game's materials as the material picker offers them for a kind of made piece (the asset library plan, 10.3, and
its mock 6A; stage M4): every material of the index with the fitness rule's verdict for that kind (material_fit.py,
the one rule the compiler and the Build keep: nothing is offered that the Build would leave off), its kind of
material, a readable name and the facts a card and the status line show.

  KINDS                       the kinds of material, in the picker's order: (key, words)
  kind_of(entry)              an index entry's kind (a key of KINDS), from its name, its colour texture's and its tags
  readable(name)              a material's name in words: 'MInst_BrickDarkRedGrey' -> 'Brick Dark Red Grey'
  row(entry, use, install)    one material's row (the module's words below)
  offer(index, on, install)   dict(on, use, total, offered, refused, levelOwn, kinds [{key, words, count}], rows): every
                              material the index holds but a map's own instance under its level (`level`: never one of
                              the game's materials to copy), the offered ones first
  judged(index, on, paths, install)   the rows of a few paths (one no map holds refused as `not-indexed`): what the
                              eyedropper asks of the section it read

  mine(store, on, cache)      the library's materials made from pictures judged for that kind ([mine_row's]: stage
                              L4a), which the offer route gives as `mine` beside the game's rows

A row: {path, name (readable), kind, tags, tiling (tiles | bands | once | ambiguous | unknown), repeat [u, v] world units
or null, source (the map a copy comes from), maps (how many maps hold it), bytes (what a copy brings into a map that
has none of it), twin (what a breaking piece shows once broken, or null), swatch (its colour texture's digest, GET
/materials/swatches/<digest>.png), walls (the sections of the game's own breaking walls and floors drawn in it: "On game
walls"), status (offered | refused | unknown), evidence (played | measured | inferred, offered), notes [codes], why
(refused or unknown: the first reason's words), code (its code), parent (true for one of the game's parent materials
itself, not an instance of one: the picker groups them last, stage L4b)}. `on` is the made piece's kind (wall | floor |
ground, material_index.ON_USE), the fitness rule's use following it.
"""
from pathlib import Path
import re
import sys

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
paths.use('viewer', 'upk')
import material_fit  # noqa: E402
import material_rows  # noqa: E402  (an entry's short name, a map's own instances' prefix)

# the kinds of material, in the picker's order (a group each); the first whose words match the material's name, its
# colour texture's name or its tags, in the order of TESTS, is its kind
KINDS = (('brick', 'Brick'), ('stone', 'Stone and rock'), ('concrete', 'Concrete and plaster'),
         ('paint', 'Paint and wallpaper'), ('tiles', 'Tiles'), ('metal', 'Metal'), ('wood', 'Wood'),
         ('roofing', 'Roofing'), ('road', 'Road and pavement'), ('earth', 'Earth and grass'), ('glass', 'Glass'),
         ('fabric', 'Fabric and carpet'), ('trim', 'Trims and bands'), ('alien', 'Alien'),
         ('props', 'Props and things'), ('vehicles', 'Vehicles'), ('characters', 'Characters'), ('effects', 'Effects'),
         ('other', 'Other'))
WORDS = dict(KINDS)
# (tested in this order: a package's own kind first, then the surfaces; an alien brick is alien)
TESTS = (
    ('effects', re.compile(r'^FX_', re.I), 'package'),
    ('characters', re.compile(r'_MOD$|^CHA_|^CHH_|^CIN_', re.I), 'package'),
    ('vehicles', re.compile(r'^VEH_', re.I), 'package'),
    ('alien', re.compile(r'alien|ufo|xeno|elerium|sectoid|muton|psi(?![a-z])', re.I), 'text'),
    ('brick', re.compile(r'brick', re.I), 'text'),
    ('tiles', re.compile(r'tile|ceramic|mosaic|linoleum', re.I), 'text'),
    ('stone', re.compile(r'stone|rock(?!et)|marble|granite|cobble|cliff|boulder|slate|paver', re.I), 'text'),
    ('road', re.compile(r'asphal|road|street|tarmac|sidewalk|pavement|curb|kerb|parking', re.I), 'text'),
    ('earth', re.compile(r'dirt(?!y)|grass|mud(?![a-z])|soil|sand(?!wich|bag)|gravel|earth|snow|(?<![a-z])ice(?![a-z])|'
                         r'clay|moss|leaf|leaves|lawn|ground|forest', re.I), 'text'),
    ('concrete', re.compile(r'concrete|cement|plaster|stucco|cinder', re.I), 'text'),
    ('paint', re.compile(r'wallpaper|paintedwall|painted ?wall|wains', re.I), 'text'),
    ('metal', re.compile(r'metal|steel|iron(?!ing)|rust|corrugat|alum|chrome|grat(e|ing)', re.I), 'text'),
    ('wood', re.compile(r'wood|plank|board|timber|deck|bark', re.I), 'text'),
    ('glass', re.compile(r'glass|window', re.I), 'text'),
    ('fabric', re.compile(r'carpet|rug(?![a-z])|fabric|cloth|canvas|tarp|curtain', re.I), 'text'),
    ('roofing', re.compile(r'shingle|roof', re.I), 'text'),
    ('trim', re.compile(r'trim|header|band(?!age)', re.I), 'text'),
)
PREFIX = re.compile(r'^(?:MINST|MInst|MIC|MITV|MAT|MI|M)_', re.I)
SUFFIX = re.compile(r'_(?:MIC|INST|MAT|MITV)$', re.I)


def readable(name):
    """A material's short name in words: its prefix and suffix of kind taken off (MInst_, MI_, _MIC), its parts split
    at underscores, hyphens and the starts of capitalised words."""
    short = material_rows.short(name)
    short = SUFFIX.sub('', PREFIX.sub('', short)) or short
    words = re.sub(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', re.sub(r'[_\-]+', ' ', short))
    return re.sub(r'\s+', ' ', words).strip() or short


def _colour(entry):
    """The short name of the texture an entry's swatch is made of, or ''."""
    return next((material_rows.short(t['path']) for t in entry.get('textures') or []
                 if t.get('digest') and t.get('digest') == entry.get('swatch') and t.get('path')), '')


def kind_of(entry):
    """An index entry's kind of material (KINDS' key): its package's kind (effects, characters, vehicles), else the
    first kind whose words its name, its colour texture's name or its tags hold; a material each of whose pieces lies
    within one repeat of it (an unwrapped prop) is a prop's, the rest other."""
    path = entry['path']
    package = path.split('.', 1)[0]
    text = ' '.join([material_rows.short(path), _colour(entry), ' '.join(entry.get('tags') or [])])
    for key, rx, where in TESTS:
        if rx.search(package if where == 'package' else text):
            return key
    return 'props' if (entry.get('tiling') or {}).get('kind') == 'once' else 'other'


def row(entry, use, install=None):
    """One material's row for a use (the module's words)."""
    # A brush samples the picture. The source never has to run its shader on a ground mesh.
    if use == 'paint':
        paths.use('bake')
        import paint_pictures
        ok = paint_pictures.offered(entry)
        fit = dict(status='offered' if ok else 'refused', evidence='inferred' if ok else None, notes=[],
                   reasons=[dict(code='no-picture', words='This material has no usable colour picture.')])
    else:
        fit = material_fit.fitness(entry, use, install)
    holders = entry.get('holders') or []
    repeat = entry.get('repeat') or {}
    out = dict(path=entry['path'], name=readable(entry['path']), kind=kind_of(entry), tags=list(entry.get('tags') or []),
               tiling=(entry.get('tiling') or {}).get('kind') or 'unknown',
               repeat=[round(float(repeat['u']), 1), round(float(repeat['v']), 1)] if repeat.get('u') and repeat.get('v') else None,
               source=holders[0]['package'] if holders else None, maps=len(holders),
               bytes=holders[0].get('bytes') if holders else None, twin=entry.get('twin'), swatch=entry.get('swatch'),
               walls=(entry.get('uses') or {}).get('fracturing', 0), status=fit['status'], evidence=fit['evidence'],
               notes=[n['code'] for n in fit['notes']])
    if use == 'paint':
        out['swatch'] = paint_pictures.swatch(entry)
    if fit['status'] != 'offered':
        out.update(why=fit['reasons'][0]['words'] if fit['reasons'] else fit['status'],
                   code=fit['reasons'][0]['code'] if fit['reasons'] else fit['status'])
    if entry.get('imported'):
        out['imported'] = True
    if entry.get('cls') == 'Material':      # (a parent material itself, not an instance of one: the picker groups them last)
        out['parent'] = True
    return out


def _use(on):
    import material_index
    if on == 'paint':
        return on
    if on not in material_index.ON_USE:
        raise ValueError('on is the made piece\'s kind: %s' % ', '.join(material_index.ON_USE))
    return material_index.ON_USE[on]


def _pictures(index):
    """Expose the other colour layers of a game material as individual brushes."""
    paths.use('bake')
    import paint_pictures
    entries = {e['path']: e for e in index['materials']}
    for picture in paint_pictures.extra_pictures(index):
        parent = entries[picture['material']]
        yield dict(row(parent, 'paint'), path=picture['path'], name=readable(picture['name']),
                   source=picture['source'], swatch=picture['swatch'], picture=True, parent=False)


def offer(index, on, install=None):
    """Every material of the index judged for the made piece's kind `on` (the module's words): the offered ones first,
    each part by kind (KINDS' order), then by name."""
    use = _use(on)
    rows, level = [], 0
    for e in index['materials']:
        if e['path'].startswith(material_rows.LEVEL_OWN):
            level += 1
            continue
        rows.append(row(e, use, install))
    if on == 'paint':
        rows.extend(_pictures(index))
    order = {k: i for i, (k, _) in enumerate(KINDS)}
    rows.sort(key=lambda r: (r['status'] != 'offered', order[r['kind']], r['name'].lower(), r['path'].lower()))
    offered = sum(1 for r in rows if r['status'] == 'offered')
    counts = {}
    for r in rows:
        if r['status'] == 'offered':
            counts[r['kind']] = counts.get(r['kind'], 0) + 1
    return dict(on=on, use=use, total=len(rows), offered=offered, refused=len(rows) - offered, levelOwn=level,
                kinds=[dict(key=k, words=w, count=counts.get(k, 0)) for k, w in KINDS], rows=rows)


def judged(index, on, paths, install=None):
    """{path: row} of a few paths for the made piece's kind `on`: one the index has no entry of (or a map's own
    instance) refused with its reason."""
    use = _use(on)
    by = {e['path']: e for e in index['materials']}
    extras = {r['path']: r for r in _pictures(index)} if on == 'paint' else {}
    out = {}
    for p in paths:
        if p in extras:
            out[p] = extras[p]
            continue
        e = by.get(p)
        if e is None:
            fit = material_fit.fitness(None, 'ground' if use == 'paint' else use, install)
            out[p] = dict(path=p, name=readable(p), kind='other', status='refused', evidence=None, notes=[],
                          why=fit['reasons'][0]['words'], code=fit['reasons'][0]['code'])
        else:
            out[p] = row(e, use, install)
    return out


# ---- the user's own: materials made from pictures (stage L4a) --------------------------------------------------------

# a material's surface (material_pictures.SURFACES) as the picker's kind
SURFACE_KINDS = dict(stone='stone', brick='brick', plaster='concrete', concrete='concrete', tile='tiles', sand='earth',
                     dirt='earth', earth='earth', gravel='earth', metal='metal', wood='wood', glass='glass', cloth='fabric',
                     asphalt='road', foliage='earth', water='other', alien='alien')


def mine_row(summary, record, files, digest, on, cache=None):
    """One of the library's materials made from pictures as a row for the made piece's kind `on` (wall | floor |
    ground | slot): {asset, revision, name, mine: true, kind, tags, tiling (tiles | bands), repeat [u, v], mapping (the
    surface a zone takes by default), zone (the entry a zone names: {material: {asset, revision}}), sample, surface,
    base, phys, status (offered | refused), evidence (played, offered), why/code (refused), weight {disk, memory}, once
    a map, uses (the uses that work: wall, floor, ground, slot)}. Judged by the Build's own table of a use's base (material_pictures.uses: material_bases.offered)."""
    paths.use('bake')
    import material_pictures
    import material_weight
    aid = summary['id']
    use = next(u for u in material_pictures.uses(record) if u['use'] == ('ground' if on == 'paint' else on))
    if on == 'paint':
        use = dict(use, works=True)
    repeat = list(record.get('repeat') or [material_pictures.REPEAT] * 2)
    out = dict(asset=aid, revision=record['revision'], name=record.get('name') or aid, mine=True,
               kind=SURFACE_KINDS.get(record.get('surface') or material_pictures.SURFACE, 'other'),
               tags=list(record.get('tags') or []), tiling='bands' if record.get('mapping') == 'along' else 'tiles',
               repeat=[round(float(v), 1) for v in repeat], mapping=material_pictures.mapping(record),
               zone=dict(material=dict(asset=aid, revision=record['revision'])),
               sample='/assets/materials/%s/sample.png' % aid, surface=record.get('surface') or material_pictures.SURFACE,
               base=use['base'], phys=use['phys'], status='offered' if use['works'] else 'refused',
               evidence='played' if use['works'] else None, notes=[],
               uses=[u['use'] for u in material_pictures.uses(record) if u['works']])
    if not use['works']:
        out.update(why=use['words'], code='custom-material-use')
    try:
        card = material_weight.card(record, files, cache, digest)
        out['weight'] = dict(disk=card['disk'], memory=card['memory'])
    except (ValueError, KeyError, OSError) as error:       # (a weight that can't be worked out is said, the row kept)
        out['weightError'] = str(error)
    return out


def mine(store, on, cache=None):
    """The library's materials made from pictures judged for the made piece's kind `on` ([mine_row's], the offered
    ones first, then by name), or for a model's slot (`on` 'slot': the asset view's Choose…, stage L4b); one that can't
    be read is a row refused with its reason. None with no store."""
    if on != 'slot':
        _use(on)
    if store is None:
        return None
    from projects import ProjectError
    rows = []
    for summary in store.list('material'):
        aid = summary['id']
        if summary.get('state') != 'ok':
            rows.append(dict(asset=aid, name=summary.get('name') or aid, mine=True, kind='other', status='refused',
                             code='material-%s' % (summary.get('state') or 'unreadable'),
                             why=summary.get('error') or 'it was saved by a newer editor'))
            continue
        try:
            record, files, digest = store.capture('material', aid)
        except ProjectError as error:
            rows.append(dict(asset=aid, name=summary.get('name') or aid, mine=True, kind='other', status='refused',
                             code='material-unreadable', why=error.message))
            continue
        rows.append(mine_row(summary, record, files, digest, on, cache))
    rows.sort(key=lambda r: (r['status'] != 'offered', str(r['name']).lower(), r['asset']))
    return rows


__all__ = ['KINDS', 'SURFACE_KINDS', 'kind_of', 'readable', 'row', 'offer', 'judged', 'mine', 'mine_row']
