"""Pieces sized and mirrored in the page (the size tool plan), in the browser, on a test server: run through
browser_smoke.py --only <name> on a server of its own, never the main one.

- sized-pieces (stage Z1): one of the map's own plain props sized about its pivot (`sizeBy`, through the test hook
  sizePiece) keeps its pose, its drawn box grows by the size on its own axes, and the project records the size alone
  (an override with no pose); moved, it keeps its size and records both; mirrored (one axis negative), its matrix turns
  over (a negative determinant) and a click on its middle still picks it, by its near face; copied, the copy's record
  has the size and the copy stands sized; the state read back (applyState) puts every piece where it stood at its size;
  Reset pose keeps the size, and undo takes the size back.
"""

# One of the map's own pieces that sizes plainly: a single-component level piece or static mesh, drawn, not linked to
# others, not named by the map's Kismet.
PLAIN_PROP = """() => {
  const all = [...viewer.roots.values()], count = new Map();
  for (const r of all) { const k = r.userData.source.actor; count.set(k, (count.get(k) ?? 0) + 1); }
  const ok = r => { const s = r.userData.source, b = viewer.pieceBox(s.id);
    return !s.added && r.visible && !s.hidden && !s.environment && count.get(s.actor) === 1 && !s.prefab && !s.partner
      && ['XComLevelActor', 'StaticMeshActor'].includes(s.actorClass) && !(s.referencedBy ?? []).length && b
      && Math.min(b[1] - b[0], b[3] - b[2], b[5] - b[4]) > 20 && Math.max(b[1] - b[0], b[3] - b[2], b[5] - b[4]) < 200
      && (s.rotation[1] % 16384) !== 0; };
  return (all.find(ok) ?? all.find(r => { const s = r.userData.source; return ok({ ...r, userData: { source: { ...s, rotation: [0, 1, 0] } } }); }))?.userData.source.id;
}"""

STATE_OF = """id => { const r = viewer.roots.get(id), s = r.userData.source, pose = viewer.gizmo.pose();
  return { matrix: [...r.matrix.elements], det: r.matrix.determinant(), sizeBy: viewer.sizeOf(id), box: viewer.pieceBox(id), pose,
           override: viewer.editState().overrides.find(o => o.target.actor === s.actor) ?? null }; }"""


def close(a, b, tol=1e-3):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def extent(box):
    return [box[1] - box[0], box[3] - box[2], box[5] - box[4]]


def check_sized(browser, url, open_viewer):
    errors = []
    page = open_viewer(browser, url, errors)
    pid = page.evaluate(PLAIN_PROP)
    assert pid, 'no plain prop to size on this map'
    page.evaluate('id => viewer.select(id)', pid)
    before = page.evaluate(STATE_OF, pid)
    assert before['sizeBy'] is None and before['override'] is None, before
    # sized about its pivot: its pose kept, its box grown, its size alone recorded
    assert page.evaluate('id => viewer.sizePiece(id, [1.5, 2, 0.5])', pid)
    sized = page.evaluate(STATE_OF, pid)
    assert sized['sizeBy'] == [1.5, 2, 0.5], sized['sizeBy']
    assert close(sized['pose']['location'], before['pose']['location']) and close(sized['pose']['rotation'], before['pose']['rotation']), (before['pose'], sized['pose'])
    assert extent(sized['box'])[2] < extent(before['box'])[2] * 0.6, ('its height halved', before['box'], sized['box'])
    assert sized['override'] == dict(target=sized['override']['target'], sizeBy=[1.5, 2, 0.5]), sized['override']
    # moved: the size kept, both recorded
    page.evaluate("() => viewer.gizmo.moveBy(new viewer.camera.matrix.constructor().makeTranslation(96, 0, 0))")
    moved = page.evaluate(STATE_OF, pid)
    assert moved['sizeBy'] == [1.5, 2, 0.5] and close(moved['pose']['rotation'], before['pose']['rotation']), moved
    assert abs(moved['pose']['location'][0] - before['pose']['location'][0] - 96) < 1e-3, moved['pose']
    assert moved['override']['sizeBy'] == [1.5, 2, 0.5] and moved['override']['rotation'] == page.evaluate(
        'id => viewer.roots.get(id).userData.source.rotation', pid), moved['override']
    assert close(extent(moved['box']), extent(sized['box'])), 'a move keeps its box'
    # mirrored: its matrix turns over, its pose and box kept, and a click on its middle picks it (its near face)
    assert page.evaluate('id => viewer.sizePiece(id, [-1.5, 2, 0.5])', pid)
    mirrored = page.evaluate(STATE_OF, pid)
    assert mirrored['det'] < 0 < moved['det'], (moved['det'], mirrored['det'])
    assert close(mirrored['pose']['rotation'], before['pose']['rotation']) and close(mirrored['pose']['location'], moved['pose']['location'])
    assert close(extent(mirrored['box']), extent(moved['box']), 0.5), (moved['box'], mirrored['box'])
    b = mirrored['box']
    middle = [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2]
    page.evaluate('id => viewer.frame(viewer.roots.get(id))', pid)
    page.wait_for_timeout(300)
    x, y = page.evaluate('p => viewer.clientAt(p)', middle)
    hits = [h for h in page.evaluate('([x, y]) => viewer.hitsAt(x, y)', [x, y]) if h['id'] == pid]
    centre = page.evaluate('p => viewer.camera.position.distanceTo(new viewer.camera.position.constructor(p[0], p[2], p[1]))', middle)
    assert hits and hits[0]['distance'] < centre, ('its near face first', hits, centre)
    # the copy: its record has the size, and it stands sized where it was dropped
    page.evaluate('id => viewer.select(id)', pid)
    page.evaluate("async () => { await viewer.pasteSnapshot(viewer.snapshot(), new viewer.camera.matrix.constructor().makeTranslation(0, 0, 192)); }")
    copy = page.evaluate("""id => { const s = viewer.roots.get(id).userData.source;
      const r = [...viewer.roots.values()].find(r => r.userData.source.added && r.userData.source.added.from.actor === s.actor);
      const rec = viewer.editState().added.find(a => a.actor === r.userData.source.actor);
      return { id: r.userData.source.id, sizeBy: viewer.sizeOf(r.userData.source.id), det: r.matrix.determinant(), box: viewer.pieceBox(r.userData.source.id), record: rec }; }""", pid)
    assert copy['sizeBy'] == [-1.5, 2, 0.5] and copy['record']['sizeBy'] == [-1.5, 2, 0.5] and copy['det'] < 0, copy
    assert copy['record']['rotation'] == page.evaluate('id => viewer.roots.get(id).userData.source.rotation', pid), copy['record']
    assert close(extent(copy['box']), extent(mirrored['box']), 0.5), (copy['box'], mirrored['box'])
    # the state read back: each piece where it stood at its size
    state = page.evaluate('() => viewer.editState()')
    page.evaluate('async s => { await viewer.applyState(s); }', state)
    again = page.evaluate(STATE_OF, pid)
    assert again['sizeBy'] == [-1.5, 2, 0.5] and close(again['matrix'], mirrored['matrix'], 1e-2), (again['matrix'], mirrored['matrix'])
    back = page.evaluate("""a => { const r = [...viewer.roots.values()].find(r => r.userData.source.added && r.userData.source.actor === a);
      return { sizeBy: viewer.sizeOf(r.userData.source.id), box: viewer.pieceBox(r.userData.source.id) }; }""", copy['record']['actor'])
    assert back['sizeBy'] == [-1.5, 2, 0.5] and close(back['box'], copy['box'], 0.5), (back, copy['box'])
    assert page.evaluate('() => viewer.editState()') == state, 'the state read back writes the same'
    # Reset pose keeps the size; undo (after the history restarts) takes nothing; a new size undone goes back
    page.evaluate('id => viewer.select(id)', pid)
    page.evaluate('() => viewer.gizmo.resetSelection()')
    reset = page.evaluate(STATE_OF, pid)
    assert reset['sizeBy'] == [-1.5, 2, 0.5] and close(reset['pose']['location'], before['pose']['location']), reset['pose']
    assert reset['override'] == dict(target=reset['override']['target'], sizeBy=[-1.5, 2, 0.5]), reset['override']
    assert page.evaluate('id => viewer.sizePiece(id, [1, 1, 1])', pid)
    assert page.evaluate(STATE_OF, pid)['override'] is None, 'back to 1 where the map has it: no override'
    page.evaluate('() => viewer.gizmo.undo()')
    assert page.evaluate('id => viewer.sizeOf(id)', pid) == [-1.5, 2, 0.5]
    page.close()
    assert not errors, errors
    return dict(piece=pid, near=round(hits[0]['distance'], 1), centre=round(centre, 1))
