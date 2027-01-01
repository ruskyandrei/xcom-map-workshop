"""Aligned editor views and saved play evidence for a comparison. Only the workspace server is used."""
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
import uuid
import zlib

import atomic_files
from command_results import CONFLICT, FAILED, Stop
import game_scene
import map_doc
import map_pictures as shots
import map_runs
from page_runner import PageSession
import project_view
import workspace_server


def save_tiles(run, play):
    """Compact evidence for the exact package just checked, usable after the next build replaces it."""
    import tile_rule
    mask = tile_rule.DIAGONAL | sum(row[key] for row in tile_rule.TABLE for key in ('cover', 'low', 'left', 'right'))
    tiles = [[*t, int(play.m.cover.get(t, 0)) & mask, t in play.stops, float(play.floor_z(t)),
              sorted([*n, str(k if k is not None else 'step')] for n, k in play.forward.get(t, ()))] for t in sorted(play.floors)]
    body = dict(inspected=run.inspected(), tiles=tiles)
    atomic_files.write_bytes(run.run.path('review-tiles.z'), zlib.compress(json.dumps(body, separators=(',', ':')).encode()))


def evidence(folder, doc):
    for run in folder.attempts():
        record = run.record
        if not record['build'].get('identity') or (record.get('project') or {}).get('id') != doc['id']:
            continue
        if run.project() != doc:
            continue
        path = run.path('review-tiles.z')
        if not path.exists():
            return None
        data = json.loads(zlib.decompress(path.read_bytes()))
        if (data['inspected']['attempt'] == record['build']['attempt']
                and data['inspected']['sha256'] == record['project']['sha256']):
            return data
        return None


def tile_changes(before, after):
    a, b = [{tuple(t[:3]): t[3:] for t in data['tiles']} for data in (before, after)]
    rows = []
    for tile in sorted(a.keys() | b.keys()):
        old, new = a.get(tile, [0, False, None, []]), b.get(tile, [0, False, None, []])
        if old != new:
            rows.append(dict(tile=list(tile), cover=old[0] != new[0], movement=old[1:] != new[1:],
                             before=old, after=new))
    return rows


def positions(scene, old, new):
    def located(doc):
        return {e.target: e for e in project_view.View(doc, scene).entries()
                if e.location is not None and len(e.location) == 3}
    left, right = located(old), located(new)
    rows = []
    for key in sorted(left.keys() | right.keys()):
        a, b = left.get(key), right.get(key)
        if a and b and a.record == b.record and a.group == b.group and a.location == b.location:
            continue
        rows.append(dict(target=key, before=a.location if a else None, after=b.location if b else None))
    return rows


@contextmanager
def snapshot(ws, client, map_id, doc):
    """Open an older snapshot as an existing document. Only the page can migrate it."""
    import project_edits
    import projects
    pid = str(uuid.uuid4())
    name = 'Review ' + pid[:12]
    store = projects.ProjectStore(ws.projects)
    try:
        store.path(pid)
    except projects.ProjectError as error:
        if error.status != 404:
            raise
    else:
        raise Stop(CONFLICT, 'This review ID is already in use.')
    if store.state(pid).exists():
        raise Stop(CONFLICT, 'This review ID has saved state.')
    offer = client.post('/projects/output-names', dict(name=name, map=map_id, target=None))
    if not offer.get('output') or offer.get('conflicts'):
        raise Stop(CONFLICT, 'No disposable project name is available for the review.')
    body = {k: v for k, v in doc.items() if k not in map_doc.SERVER_KEYS + ('picture',)}
    body.update(id=pid, name=name, output=offer['output'])
    current = body.get('schemaVersion') == projects.SCHEMA_VERSION
    if not current:
        # A save of an old schema is rightly refused. Stage the readable file
        # under a new name, just as a fetched project arrives in the workspace.
        body['revision'] = doc.get('revision', 0)
        try:
            store.check(body)
        except projects.ProjectError as error:
            raise Stop(FAILED, error.message, code='review-snapshot') from error
        path = ws.projects / (pid + '.json')
        stage = tempfile.NamedTemporaryFile(dir=ws.projects, suffix='.tmp', delete=False)
        try:
            with stage:
                stage.write(json.dumps(body, allow_nan=False).encode('utf-8'))
            atomic_files.move_new(Path(stage.name), path)
        finally:
            Path(stage.name).unlink(missing_ok=True)
    try:
        if current:
            client.save_project(pid, body, 0)
        yield pid
    finally:
        project_edits.drop_scratch(ws, pid)


def render(ws, scene, old, new, folder, changes, tiles):
    """Open an independent disposable copy of each snapshot so no draft or view changes."""
    origin = list(scene.origin)
    dims = [map_doc.Doc(doc, scene, None).dimensions for doc in (old, new)]
    box = shots.grid_box(origin, [max(a, b) for a, b in zip(*dims)])
    ground = shots.ground_of(scene)
    spots = [r[k] for r in changes for k in ('before', 'after') if r[k]]
    tile_marks = []
    for row in tiles:
        i, j, level = row['tile']
        tile_marks.append(dict(at=[origin[0]+96*(i+.5), origin[1]+96*(j+.5), origin[2]+64*level],
                               n='*' if row['cover'] and row['movement'] else 'C' if row['cover'] else 'M',
                               color='#fbd65a' if row['cover'] else '#ba9aff', r=12))
    pairs = []
    with workspace_server.session(ws, timeout=600) as client, PageSession(client, shots.WIDTH, shots.HEIGHT) as page:
        plans = None
        for side, doc, colour in [('before', old, '#ff9666'), ('after', new, '#5bd8c5')]:
            with snapshot(ws, client, scene.map, doc) as pid:
                page.open(scene.map, project=pid)
                aspect = shots.Pictures(page, folder, folder / 'shots.json', {}).ready()
                if plans is None:
                    plans = [shots.overhead('overview', box, ground, aspect, 'Whole map')]
                    if spots:
                        x, y, z = zip(*spots)
                        close = [min(x)-384, min(y)-384, max(x)+384, max(y)+384]
                        plans.append(shots.overhead('detail', close, max(z), aspect, 'Changed area'))
                marks = [dict(at=row[side], n=n+1, r=18, color=colour)
                         for n, row in enumerate(changes[:32]) if row[side]]
                items = []
                for plan in plans:
                    detail = plan['out'] == 'detail.png'
                    overlay = (tile_marks[:64] if detail or len(plans) == 1 else []) + marks
                    shot = dict(plan, grid=False, markers=False, lights=False, effects=False,
                                marks=overlay, lighting='neutral')
                    path = folder / (side + '-' + plan['out'])
                    shots.take(page, shot, path)
                    if shots.plain(path):
                        raise Stop(FAILED, 'The review picture is blank. Check the browser and map export.')
                    items.append((path, '%s   %s   %s   revision %s' % (
                        side.upper(), doc['name'], plan['title'], doc.get('revision', '?'))))
                pairs.append(items)
    return shots.contact_sheet([item for pair in zip(*pairs) for item in pair], folder / 'comparison.png',
                               'Changed objects by number     C  cover     M  movement     *  both', columns=2)


def compare(ws, run, old, new, against, result):
    if old.get('source', {}).get('sha256') != new.get('source', {}).get('sha256'):
        result.skip('different-base', 'Aligned views need the same base map.')
        return
    scene = game_scene.scene_of(ws, new)
    changes = positions(scene, old, new)
    tiles = []
    key = against.partition('@')[0]
    other = map_runs.MapFolder(ws, key) if not against.endswith('.json') else None
    before = evidence(other, old) if other and other.exists() else None
    after = evidence(run.map, new)
    if before and after:
        tiles = tile_changes(before, after)
    else:
        result.skip('comparison-tiles', 'Play evidence is missing for one or both saves. Run check play on each before comparing.')
    details = dict(changes=changes, tiles=tiles, attempts=[d['inspected'] if d else None for d in (before, after)],
                   fields=['stored cover flags', 'destination', 'floor height', 'outgoing soldier links'])
    result.data['comparison'] = details
    if len(changes) > 32 or len(tiles) > 64:
        result.warn('mark-limit', 'Pictures mark the first 32 objects and 64 tiles. See comparison.json for every change.')
    folder = run.folder / ('comparison-' + map_runs.sha256(json.dumps(old, sort_keys=True).encode())[:16])
    result.keep(map_runs.write_json(folder / 'comparison.json', details), 'object positions and measured tile changes')
    sheet = render(ws, scene, old, new, folder, changes, tiles)
    result.keep(sheet, 'matching before and after pictures')
    result.summary += ' %d marked objects. ' % len(changes)
    result.summary += '%d measured tile differences.' % len(tiles) if before and after else 'Tile comparison skipped.'
