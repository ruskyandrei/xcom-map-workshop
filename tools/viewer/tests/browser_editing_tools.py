"""Piece edits, groups, alignment and cover checks for browser_smoke.py."""
from collections import Counter

from browser_common import CAMERA, drag_handle, look_down, set_snap, settled, skip, type_pose, library_filters, open_damage
from browser_buildings import check_floor_on_no_collision, check_floor_paste


def check_destruction(page, is_bar):
    """Export 17: every piece says what the game's damage does to it (`destruction`), and the panel's source details
    show it as Destructible and Health lines. On the Bar: a car (500, Toughness_SMALLCAR), its glass (a fracturing
    piece with fragile glass, 1 per fragment) and a ground plane (no health)."""
    assert page.evaluate("viewer.data.objects.every(o => 'destruction' in o)")
    fields = """id => { viewer.select(id); const out = {};
                  for (const dt of document.querySelectorAll('#sourceFields dt')) out[dt.textContent] = dt.nextElementSibling.textContent;
                  return out; }"""
    find = """name => [...viewer.roots.values()].find(r => r.userData.source.actor === name && r.userData.source.layer === 'base')
                ?.userData.source.id"""
    before = page.evaluate('viewer.gizmo.active')
    # A focused destruction run can start with nothing selected.
    sample = before or page.evaluate("viewer.data.objects.find(o => o.layer === 'base' && o.mesh && !o.hidden).id")
    shown = page.evaluate(fields, sample)
    assert shown.get('Destructible'), shown
    if is_bar:
        pl = 'TheWorld.PersistentLevel.'
        glass = page.evaluate(f"viewer.data.objects.find(o => o.actor === '{pl}XComDestructibleActor_20').partner")
        car, pane, ground = (page.evaluate(fields, page.evaluate(find, name))
                             for name in (pl + 'XComDestructibleActor_20', glass, pl + 'XComLevelActor_242'))
        assert car['Destructible'] == 'Yes' and car['Health'] == '500 (Toughness_SMALLCAR)', car
        assert pane['Destructible'] == 'Yes, a part at a time' and pane['Health'] == '1 per fragment (Toughness_GLASS, fragile)', pane
        assert ground['Destructible'] == 'No' and 'Health' not in ground, ground
        if page.evaluate('viewer.data.exporterVersion') >= 52:
            check_disappearing_prop(page, find, pl, fields, glass)
            check_props_built_broken(page, find, pl)
    page.evaluate('id => viewer.select(id)', before)


def check_disappearing_prop(page, find, pl, fields, glass):
    """A moving van door disappears. Its Damage panel explains Delete without B breaking the linked van."""
    door = page.evaluate(find, pl + 'XComDestructibleActor_17')
    assert page.evaluate(fields, door)['Destructible'] == 'Yes'
    open_damage(page)
    assert page.locator('#pieceBreakBox').is_visible() and page.locator('#pieceBroken').is_visible()
    assert page.locator('#pieceBreak').is_disabled() and page.locator('#pieceRepair').is_disabled()
    assert not page.locator('#pieceBlastSize').is_visible() and not page.locator('#pieceFurtherRow').is_visible()
    assert 'no broken version' in page.locator('#pieceBreak').get_attribute('title')
    assert 'Ctrl+Z' in page.locator('#pieceRepair').get_attribute('title')
    assert 'disappears when destroyed' in page.locator('#sourceFields dt:text-is("Destructible") + dd').get_attribute('title')
    note = page.locator('#pieceBroken').inner_text()
    assert 'disappears when destroyed' in note and 'Linked pieces' in note and 'Delete' in note, note
    assert 'cab' in page.locator('#pieceBreakHow').text_content()
    assert 'linked pieces' in page.locator('#editDelete').get_attribute('title')
    original = page.viewport_size
    try:
        page.set_viewport_size(dict(width=800, height=original['height']))
        assert page.get_by_role('button', name='Save as prefab…', exact=True).is_visible()
        assert page.locator('#selectionPrefab').evaluate('b => b.scrollWidth <= b.clientWidth')
        assert page.locator('#pieceBreakBox').evaluate('b => b.scrollWidth <= b.clientWidth')
    finally:
        page.set_viewport_size(original)
    before = page.evaluate('viewer.editState()')
    shown = page.evaluate('viewer.playArea.visible')
    page.keyboard.press('b')
    assert page.evaluate('viewer.editState()') == before
    # (B where nothing breaks is the play area's key: it switched that alone, and is pressed again to put it back, so
    # the checks after this one find the play area as it was)
    if page.evaluate('viewer.playArea.children.length'):
        assert page.evaluate('viewer.playArea.visible') is not shown
        page.keyboard.press('b')
    assert page.evaluate('viewer.playArea.visible') is shown and page.evaluate('viewer.editState()') == before
    # Switching back to a fracturing piece restores its original controls and tips.
    page.evaluate(fields, page.evaluate(find, glass))
    assert page.locator('#pieceBlastSize').is_visible() and page.locator('#pieceBreak').is_enabled()
    assert 'blast' in page.locator('#pieceBreak').get_attribute('title')
    assert 'Delete' not in page.locator('#pieceBroken').inner_text()
    page.evaluate(fields, page.evaluate(find, pl + 'XComLevelActor_242'))
    assert not page.locator('#pieceBreakBox').is_visible()


def check_props_built_broken(page, find, pl):
    """Export 52 (the broken props plan, D4): a prop's Damage section. B steps a window to its damaged look (drawn with
    its broken glass, the note says so, its destroyed look being gone it breaks no further and the section says Delete
    does that), Ctrl+Z takes it back, Repair mends it, the project records its state, a copy and paste carries it; a
    car picked whole steps to its wreck with its glass gone."""
    window = page.evaluate(find, pl + 'XComDestructibleActor_103')
    state = "id => viewer.roots.get(id).userData.propState ?? null"
    drawn = "id => viewer.roots.get(id).userData.drawnLook ?? 'whole'"
    page.evaluate('id => viewer.select(id)', window)
    assert page.locator('#pieceBreakBox').is_visible()
    assert not page.locator('#pieceBlastSize').is_visible()
    assert page.locator('#pieceBreak').is_enabled() and 'damaged (B)' in page.locator('#pieceBreak').get_attribute('title')
    page.keyboard.press('b')
    assert page.evaluate(state, window) == 'damaged'
    damaged = page.evaluate(f"viewer.data.objects.find(o => o.actor === '{pl}XComDestructibleActor_103').destruction.states.damaged.mesh")
    page.wait_for_function(f'id => ({drawn})(id).includes("{damaged}")', arg=window)
    assert page.locator('#pieceBroken').inner_text() == 'Starts damaged'
    assert page.locator('#pieceBreak').is_disabled() and not page.locator('#pieceRepair').is_disabled()
    assert 'disappears when destroyed' in page.locator('#pieceBreakHow').text_content()
    assert 'Delete' in page.locator('#pieceBreak').get_attribute('title')
    record = page.evaluate(f"viewer.editState().overrides.find(r => r.target.actor === '{pl}XComDestructibleActor_103')")
    assert record == dict(target=record['target'], state='damaged'), record
    assert 'broken' in page.locator('#editCount').inner_text()
    page.keyboard.press('Control+z')
    assert page.evaluate(state, window) is None
    page.wait_for_function(f"id => ({drawn})(id) === 'whole'", arg=window)
    page.keyboard.press('b')
    # a copy carries its state (the clipboard's piece_records.js)
    count = page.evaluate('viewer.roots.size')
    page.locator('#editCopy').click()
    box = page.locator('#viewport > canvas').bounding_box()
    page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.wait_for_function('n => viewer.roots.size > n', arg=count)
    copy = page.evaluate('viewer.gizmo.active')
    assert page.evaluate(state, copy) == 'damaged'
    added = page.evaluate("id => viewer.editState().added.find(r => r.actor === viewer.roots.get(id).userData.source.actor)", copy)
    assert added['state'] == 'damaged', added
    page.keyboard.press('Control+z')
    page.wait_for_function('n => viewer.roots.size === n', arg=count)
    page.evaluate('id => viewer.select(id)', window)
    page.locator('#pieceRepair').click()
    assert page.evaluate(state, window) is None
    # a car picked whole: its body to its wreck, its glass gone with it
    car = page.evaluate(find, pl + 'XComDestructibleActor_20')
    glass = page.evaluate(f"viewer.data.objects.find(o => o.actor === '{pl}XComDestructibleActor_20').partner")
    page.evaluate('id => viewer.select(id)', car)
    page.keyboard.press('b')
    assert page.evaluate(state, car) == 'destroyed'
    glass_id = page.evaluate(find, glass)
    page.wait_for_function(f"id => ({drawn})(id) === 'gone'", arg=glass_id)
    page.keyboard.press('Control+z')
    page.wait_for_function(f"id => ({drawn})(id) === 'whole'", arg=glass_id)


def check_adding(page, is_bar):
    """Trial copies and deletions on a piece it picks (typed-pose's): copy, paste through the placing preview,
    undo/redo, delete and Reset all."""
    page.evaluate('id => viewer.select(id)', own_piece(page, is_bar))
    count = page.evaluate('viewer.roots.size')
    group = page.evaluate('viewer.gizmo.selection().length')
    original = page.evaluate('viewer.gizmo.active')
    start = page.evaluate('viewer.gizmo.pose()')
    near = lambda a, b, tolerance=0.01: all(abs(x - y) < tolerance for x, y in zip(a, b))
    # Copy, then paste: the copy follows the cursor as a preview, with the gizmo held, and nothing is added until a
    # click; Escape drops it. A click puts the pivot on the point under the cursor, turned as its source, and the
    # copies become the selection.
    page.locator('#editCopy').click()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    page.mouse.move(cx, cy)
    hit = page.evaluate('([x, y]) => { const h = viewer.pick(x, y); return h && [h.point.x, h.point.z, h.point.y]; }', [cx, cy])
    page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    assert page.evaluate('viewer.roots.size') == count and not page.evaluate('viewer.gizmo.controls.enabled')
    assert 'Placing' in page.locator('#dragHint').inner_text()
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.placing()') is None and page.evaluate('viewer.roots.size') == count
    assert page.evaluate('viewer.gizmo.active') == original and page.evaluate('viewer.changes().total') == 0
    page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n', arg=count + group)
    assert page.evaluate('viewer.placing()') is None
    assert page.evaluate("viewer.gizmo.controls.enabled === (viewer.gizmo.mode !== 'off')")
    pasted = page.evaluate('viewer.gizmo.pose()')
    assert page.evaluate('viewer.gizmo.selection().every(r => r.userData.source.added)')
    assert page.evaluate('viewer.gizmo.selection().length') == group
    if hit: assert near(pasted['location'], hit), (hit, pasted)
    else: assert abs(pasted['location'][2] - start['location'][2]) < 0.01, (start, pasted)
    assert near(pasted['rotation'], start['rotation']), (start, pasted)
    assert 'added' in page.locator('#editCount').inner_text()
    # Undo takes the paste away and gives the selection back; redo pastes the same pieces again.
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0
    assert page.evaluate('viewer.gizmo.active') == original
    page.keyboard.press('Control+y')
    assert page.evaluate('viewer.roots.size') == count + group
    page.keyboard.press('Control+z')
    # Whole-tile snap and a quarter turn: the copy lands whole tiles from its source, turned 90 degrees (R).
    page.locator('#editSnap').click(); page.locator('#editSnap').click()
    assert page.locator('#snapBadge').inner_text() == '96'
    page.mouse.move(cx, cy)
    page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.keyboard.press('r')
    assert page.evaluate('viewer.placing().turns') == 1 and '90' in page.locator('#dragHint').inner_text()
    page.mouse.click(cx + 40, cy + 30)
    page.wait_for_function('n => viewer.roots.size === n', arg=count + group)
    turned = page.evaluate('viewer.gizmo.pose()')
    for axis in (0, 1):
        steps = (turned['location'][axis] - start['location'][axis]) / 96
        assert abs(steps - round(steps)) < 1e-3, (start, turned)
    assert abs((turned['rotation'][1] - start['rotation'][1] - 90 + 180) % 360 - 180) < 0.01, (start, turned)
    page.locator('#editSnap').click()
    assert page.evaluate('viewer.gizmo.snap') == 'off' and page.locator('#snapBadge').inner_text() == ''
    page.keyboard.press('Control+z'); page.keyboard.press('Control+y')
    # Delete removes the pasted copy; deleting an original hides it until Reset all (or undo).
    page.keyboard.press('Delete')
    assert page.evaluate('viewer.roots.size') == count and page.locator('#inspector').is_hidden()
    page.evaluate('id => viewer.select(id)', original)
    page.keyboard.press('Delete')
    assert page.evaluate('id => viewer.roots.get(id).userData.deleted && !viewer.roots.get(id).visible', original)
    assert 'deleted' in page.locator('#editCount').inner_text()
    page.locator('#editResetAll').click()
    assert page.evaluate('id => !viewer.roots.get(id).userData.deleted && viewer.roots.get(id).visible', original)
    assert page.evaluate('viewer.changes().total') == 0 and page.locator('#editCount').is_hidden()
    page.keyboard.press('Control+z')
    assert page.evaluate('id => viewer.roots.get(id).userData.deleted', original)
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.changes().total') == 0 and page.evaluate('viewer.roots.size') == count
    if is_bar and page.evaluate('viewer.data.exporterVersion >= 12'):
        # A copied car keeps its parts together, linked to each other and not to the original car.
        car = page.evaluate("[...viewer.roots.keys()].find(id => !viewer.roots.get(id).userData.source.hidden && viewer.gizmo.linkedCount(id) >= 2)")
        parts = page.evaluate('id => viewer.gizmo.linkedCount(id) + 1', car)
        page.evaluate('id => viewer.select(id)', car)
        page.keyboard.press('Control+c'); page.keyboard.press('Control+v')
        page.mouse.click(cx, cy)
        page.wait_for_function('n => viewer.roots.size === n', arg=count + parts)
        assert page.evaluate('viewer.gizmo.selection().length') == parts
        assert page.evaluate("""() => {
          const copies = [...viewer.roots.values()].filter(r => r.userData.source.added);
          viewer.select(copies.at(-1).userData.source.id);
          return viewer.gizmo.selection().length === copies.length && viewer.gizmo.selection().every(r => r.userData.source.added);
        }""")
        page.evaluate('id => viewer.select(id)', car)
        assert page.evaluate('viewer.gizmo.selection().every(r => !r.userData.source.added)')
        page.keyboard.press('Control+z')
        assert page.evaluate('viewer.roots.size') == count
    # Two copies of one original, pasted together, stay two actors with names of their own: a project keeps an actor's
    # pieces together by name (EXP-14 run 8: two stacked consoles pasted as a group were saved as one).
    page.evaluate('id => viewer.select(id)', original)
    page.keyboard.press('Control+c')
    for k, dx in enumerate((0, 80)):
        page.mouse.move(cx + dx, cy); page.keyboard.press('Control+v')
        page.wait_for_function('viewer.placing()?.ghost.visible'); page.mouse.click(cx + dx, cy)
        page.wait_for_function('n => viewer.roots.size === n', arg=count + group * (k + 1))
        if k == 0: per_paste = len(page.evaluate('viewer.editState().added'))
    page.evaluate("() => { const ids = [...viewer.roots.values()].filter(r => r.userData.source.added).map(r => r.userData.source.id);"
                  " viewer.gizmo.setSelection(ids, ids[0]); }")
    page.keyboard.press('Control+c'); page.mouse.move(cx - 80, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible'); page.mouse.click(cx - 80, cy)
    page.wait_for_function('n => viewer.roots.size === n', arg=count + group * 4)
    added = page.evaluate('viewer.editState().added')
    names = [a['actor'] for a in added]
    assert len(added) == 4 * per_paste and len(set(names)) == len(names), names
    assert all(len(a['components']) == len(set(a['components'])) for a in added), added
    for _ in range(3): page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0
    # Destructible props build in M1 (EXP-13); a car's body, which names its glass as partner, and a van's since EXP-24;
    # The scout's frameless door also builds with the native door recipe.
    prop = page.evaluate("() => [...viewer.roots.keys()].find(id => { const r = viewer.roots.get(id), o = r.userData.source;"
                         " return r.visible && !o.added && o.actorClass === 'XComDestructibleActor' && !o.partner; })")
    body = ("family => { const a = (viewer.families()?.assemblies ?? []).find(a => a.family === family);"
            " return a && [...viewer.roots.keys()].find(id => { const o = viewer.roots.get(id).userData.source;"
            " return !o.added && o.layer === 'base' && o.actor === a.pivot; }); }")
    car_body, van_body, ufo_door = (page.evaluate(body, f) for f in ('car', 'van', 'frameless-door'))
    if prop:
        page.evaluate('id => viewer.select(id)', prop)
        assert 'Builds from' not in page.locator('#details').inner_text()
    if car_body:
        page.evaluate('id => viewer.select(id)', car_body)
        assert 'Builds from' not in page.locator('#details').inner_text()
    if van_body:
        page.evaluate('id => viewer.select(id)', van_body)
        assert 'Builds from' not in page.locator('#details').inner_text()
    if ufo_door:
        page.evaluate('id => viewer.select(id)', ufo_door)
        assert 'Builds from' not in page.locator('#details').inner_text()
    # Fracturing pieces (walls, storey floors) and physics props build since 9 November 2026: no milestone chip. A
    # fracturing piece of its own has a pose rule, as the assemblies do: Align to game pose puts it on it (since
    # 21 November 2026; it moves as any piece under every snap); a physics prop has none.
    single = ("cls => [...viewer.roots.keys()].find(id => { const r = viewer.roots.get(id), o = r.userData.source;"
              " return r.visible && !o.added && o.layer === 'base' && o.actorClass === cls"
              " && !(viewer.families()?.assemblies ?? []).some(a => a.members.includes(o.actor)); })")
    wall, physics_prop = (page.evaluate(single, c) for c in ('XComDecoFracLevelActor', 'KAsset'))
    if wall:
        page.evaluate('id => viewer.select(id)', wall)
        details = page.locator('#details').inner_text()
        assert 'Builds from' not in details and 'Recipe snap' not in details, details
        assert page.evaluate('viewer.gizmo.gridPiece')
        assert page.locator('#alignPose').is_visible()
        page.evaluate("viewer.setSnapMode('tile')")
        assert page.locator('#snapBadge').inner_text() == '96'
        page.evaluate("viewer.setSnapMode('off')")
    if physics_prop:
        page.evaluate('id => viewer.select(id)', physics_prop)
        details = page.locator('#details').inner_text()
        assert 'Builds from' not in details and 'Recipe snap' not in details, details
    # Collectibles (Temple Ship's power cores) build in M1 too, marked as mission loot.
    core = page.evaluate("() => [...viewer.roots.keys()].find(id => { const r = viewer.roots.get(id), o = r.userData.source;"
                         " return r.visible && !o.added && o.actorClass === 'XComCollectible'; })")
    if core:
        page.evaluate('id => viewer.select(id)', core)
        details = page.locator('#details').inner_text()
        assert 'Builds from' not in details and 'Mission loot' in details, details
    # a collectible's copy is loot too, as the Build makes it (compiler.py LOOT_NOTES; Discord S15: the chip said not)
    copy_note = page.evaluate("async () => (await import('/pieces.js')).lootNote({ actorClass: 'XComCollectible', added: {} })")
    assert copy_note['label'] == 'Mission loot' and 'counts it as mission loot' in copy_note['title'], copy_note
    page.evaluate('id => viewer.select(id)', original)


# What the recipe snap checks: every edit of a ladder, door, car or van (an original moved, a copy) against the pose
# rule (poserule.js gridMove), from the project state the page would save.
GRID_EDITS = """async () => {
  const rule = await import('/poserule.js'), state = viewer.editState(), origin = viewer.data.tileGrid.origin;
  const key = t => `${t.package}|${t.level}|${t.actor}`;
  const originals = new Map([...viewer.roots.values()].map(r => r.userData.source).filter(o => !o.added)
    .map(o => [key({ package: o.sourcePackage, level: o.layer, actor: o.actor }), o]));
  const records = [...state.overrides.filter(o => !o.deleted).map(o => ({ from: o.target, location: o.location, rotation: o.rotation })),
                   ...state.added.map(a => ({ from: a.from, location: a.location, rotation: a.rotation, prefab: a.prefab }))];
  return records.flatMap(({ from: target, ...rec }) => {
    rec.actor = target.actor;
    const o = originals.get(key(target)), from = o && viewer.recipeOf(o.id);
    if (!from) return [];
    const m = rule.gridMove(from.location, from.rotation, rec.location, rec.rotation, origin);
    return [{ actor: rec.actor, prefab: rec.prefab ?? null, valid: m.valid, why: m.why, turns: m.turns, translation: m.translation }];
  });
}"""


def check_recipe(page):
    """The pose rule of ladders, doors, cars and vans (private/plans/done/cars-doors-ladders-plan.md, sections 3.2 and
    8), on Bar (the page's pose rule on the compiler's cases is shared_cases_test.mjs's): the map's assemblies are
    served, each with its core; a door selects with its frame with linked pieces on, its leaf alone with it off (S22),
    and its copy keeps them together. Such a piece moves
    as any piece does under every snap (the recipe snap went on 21 November 2026: the custom geometry improvements
    plan, D4): with snap off a typed move takes it off the grid, its chip says so, and the piece panel's Align to Game
    pose puts it back on its rule; under tile snap a typed move and turn step whole tiles, levels and quarter turns
    from where it stands, so a piece on its rule stays on it; copies pasted and turned while placing are put on the
    rule by Game pose."""
    original = page.evaluate('viewer.gizmo.active')
    families = page.evaluate('viewer.families()')
    assert families and Counter(a['family'] for a in families['assemblies']) == {'car': 13, 'door': 7, 'van': 4, 'ladder': 2}, families
    first = lambda family: next(a for a in families['assemblies'] if a['family'] == family)
    pl = 'TheWorld.PersistentLevel.'
    root_of = lambda actor: page.evaluate("a => [...viewer.roots.keys()].find(k => { const o = viewer.roots.get(k).userData.source;"
                                          " return !o.added && o.actor === a; })", actor)
    selected_actors = lambda: sorted(set(page.evaluate('viewer.gizmo.selection().map(r => r.userData.source.actor)')))
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2

    def paste(turns=0, dx=0):
        page.keyboard.press('Control+c')
        page.mouse.move(cx + dx, cy); page.keyboard.press('Control+v')
        page.wait_for_function('viewer.placing()?.ghost.visible')
        for _ in range(turns): page.keyboard.press('r')
        n = page.evaluate('viewer.roots.size')
        page.mouse.click(cx + dx, cy)
        page.wait_for_function('n => viewer.roots.size > n', arg=n)

    # A door selects with its frame with linked pieces on, its leaf alone with it off (its core: S22).
    door = first('door')
    assert door['core'] == [door['pivot']], door
    assert all(a['core'] for a in families['assemblies'])
    linked_on = 'on' in (page.locator('#editLinked').get_attribute('class') or '')
    for _ in range(2):
        on = 'on' in (page.locator('#editLinked').get_attribute('class') or '')
        page.evaluate('id => viewer.select(id)', root_of(door['pivot']))
        assert selected_actors() == (door['members'] if on else [door['pivot']]), (selected_actors(), door, on)
        page.locator('#editLinked').click()
    assert ('on' in (page.locator('#editLinked').get_attribute('class') or '')) == linked_on
    # A ladder with snap off: no pose rule held, and a typed move takes it off the grid (its chip says so; the Build
    # warns); undone, the chip goes.
    ladder = pl + 'XComLadder_3'
    page.evaluate('id => { viewer.select(id); viewer.frame(viewer.roots.get(id)); }', root_of(ladder))
    assert page.evaluate('viewer.gizmo.snap') == 'off'
    assert page.locator('#snapBadge').inner_text() == '' and page.evaluate('viewer.gizmo.gridPiece')
    details = page.locator('#details').inner_text()
    assert 'Recipe snap' not in details and 'Off the grid' not in details and 'Builds from' not in details, details
    start = page.evaluate('viewer.gizmo.pose()')
    type_pose(page, 'posX', 150); type_pose(page, 'rotY', 30)
    moved = page.evaluate('viewer.gizmo.pose()')
    assert abs(moved['location'][0] - start['location'][0] - 150) < 0.01, (start, moved)
    assert abs((moved['rotation'][1] - start['rotation'][1] - 30 + 180) % 360 - 180) < 0.01, (start, moved)
    assert 'Off the grid' in page.locator('#details').inner_text()
    edits = page.evaluate(GRID_EDITS)
    assert [e['actor'] for e in edits] == [ladder] and not edits[0]['valid'], edits
    assert set(edits[0]['why']) == {'whole tiles', 'quarter turns'}, edits
    # Align to Game pose (the piece panel's Align section) puts it on its rule: the chip goes, one undo step
    assert page.locator('#alignPose').is_visible()
    page.locator('#alignPose').click()
    assert 'Off the grid' not in page.locator('#details').inner_text()
    edits = page.evaluate(GRID_EDITS)
    assert [e['actor'] for e in edits] == [ladder] and edits[0]['valid'], edits
    for _ in range(3): page.keyboard.press('Control+z')
    assert page.evaluate('viewer.changes().total') == 0
    assert 'Off the grid' not in page.locator('#details').inner_text()
    # Tile snap: the snap button says 96, and it builds (no milestone); a typed move and turn step from where it
    # stands, so it stays on its rule; a typed tilt under a step of 90 leaves it as it was.
    page.evaluate("viewer.setSnapMode('tile')")
    assert page.locator('#snapBadge').inner_text() == '96'
    details = page.locator('#details').inner_text()
    assert 'Recipe snap' not in details and 'Builds from' not in details, details
    # Its climb's ends (ladders.js, the twin of ladders.py): foot (11, 23, 0), top (12, 23, 6) on the roof; its helper
    # in patch_bar. Moved four tiles along its wall (-Y), its top lands where the roof ends: marked, and the chip says so.
    ends = page.evaluate('id => viewer.ladderEnds(id)', root_of(ladder))
    assert (ends['footTile'], ends['linkedTop'], ends['climbs']) == ([11, 23, 0], [12, 23, 6], True), ends
    assert 'Climbs' in details and 'Patch helper' in details, details
    assert [h['actor'] for h in families['helpers'][ladder]] == [pl + 'XComLadder_11']
    assert page.evaluate('viewer.ladderMarks.visible')
    type_pose(page, 'posY', -384)
    ends = page.evaluate('id => viewer.ladderEnds(id)', root_of(ladder))
    assert (ends['footTile'], ends['climbs'], ends['why']) == ([11, 19, 0], False, ['top']), ends
    assert "Won't climb: no floor at its top" in page.locator('#details').inner_text()
    page.keyboard.press('Control+z')
    # Export 15: the landing's Kismet hides the grounded Skyranger, so its chip says Mission script (mission-linked)
    if page.evaluate('viewer.data.exporterVersion') >= 15:
        page.evaluate('id => viewer.select(id)', root_of(pl + 'XComLevelActor_138'))
        assert 'Mission script' in page.locator('#details').inner_text()
        page.evaluate('id => viewer.select(id)', root_of(ladder))
    assert page.evaluate('id => viewer.ladderEnds(id).climbs', root_of(ladder))
    start = page.evaluate('viewer.gizmo.pose()')
    type_pose(page, 'posX', 150)
    moved = page.evaluate('viewer.gizmo.pose()')
    assert abs(moved['location'][0] - start['location'][0] - 192) < 0.01, (start, moved)
    type_pose(page, 'posZ', 40); type_pose(page, 'rotY', 50); type_pose(page, 'rotP', 20)
    turned = page.evaluate('viewer.gizmo.pose()')
    assert abs(turned['location'][2] - start['location'][2] - 64) < 0.01, (start, turned)
    assert abs((turned['rotation'][1] - start['rotation'][1] - 90 + 180) % 360 - 180) < 0.01, (start, turned)
    assert abs(turned['rotation'][0]) < 0.01 and abs(turned['rotation'][2]) < 0.01, turned
    edits = page.evaluate(GRID_EDITS)
    assert [e['actor'] for e in edits] == [ladder] and edits[0]['valid'] and edits[0]['turns'] == 1, edits
    # Copies of a door, a car and a van, pasted and turned while placing, are put on the rule by Game pose; the door's
    # copies stay linked.
    for family, turns, dx in (('door', 0, 0), ('car', 1, 60), ('van', 1, -60)):
        assembly = first(family)
        page.evaluate('id => { viewer.select(id); viewer.frame(viewer.roots.get(id)); }', root_of(assembly['pivot']))
        before = set(page.evaluate('viewer.editState().added.map(a => a.id)'))
        paste(turns, dx)
        page.evaluate('viewer.alignToGamePose()')
        copies = page.evaluate('viewer.gizmo.selection().map(r => r.userData.source)')
        assert all(c['added'] for c in copies) and len({c['actor'] for c in copies}) == len(assembly['members']), (family, copies)
        assert page.evaluate('viewer.editState().added.length') == len(before) + len(assembly['members'])
    edits = page.evaluate(GRID_EDITS)
    assert all(e['valid'] for e in edits), [e for e in edits if not e['valid']]
    assert sorted(Counter(e['turns'] for e in edits).items()) == [(0, len(first('door')['members'])),
        (1, 1 + len(first('car')['members']) + len(first('van')['members']))], edits
    door_tags = {e['prefab'] for e in edits if e['actor'] in first('door')['members']}
    assert len(door_tags) == 1 and next(iter(door_tags)).endswith(':' + door['pivot'].split('.')[-1]), door_tags
    # A piece of no grid family has no Game pose.
    page.evaluate('id => viewer.select(id)', original)
    assert page.locator('#snapBadge').inner_text() == '96' and not page.evaluate('viewer.gizmo.gridPiece')
    assert page.locator('#alignPose').is_hidden()
    page.evaluate("viewer.setSnapMode('off')")
    assert page.locator('#snapBadge').inner_text() == ''
    page.locator('#editResetAll').click()
    assert page.evaluate('viewer.changes().total') == 0
    page.evaluate('id => viewer.select(id)', original)


def check_groups(page):
    """Groups: two pieces grouped (Ctrl+G) select and move as one, shown by the panel, a chip, a gold selection box
    and a search tag; there is no unlocking; break together is a group option (for breakable pieces); a copied group
    pastes as a new group; Ctrl+Shift+G ungroups; groups nest. Each is one undo step."""
    original = page.evaluate('viewer.gizmo.active')
    free = ("cls => [...viewer.roots.keys()].filter(k => { const r = viewer.roots.get(k), o = r.userData.source;"
            " return r.visible && !o.hidden && !o.environment && !o.added && viewer.gizmo.linkedCount(k) === 0 && !viewer.recipeOf(k)"
            " && (!cls || o.actorClass === cls); }).slice(0, 2)")
    pair = page.evaluate(free, 'XComDestructibleActor')
    breakable = len(pair) == 2
    if not breakable: pair = page.evaluate(free, None)
    a, b = pair
    actors = "() => [...new Set(viewer.gizmo.selection().map(r => r.userData.source.id))].sort()"
    groups = 'viewer.editState().groups'
    gold = 'viewer.highlight.material.color.getHex() === 0xe8bd5c'
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', pair)
    assert page.locator('#groupBox').is_visible() and page.locator('#groupMake').is_visible()
    assert page.locator('#groupTitle').text_content() == 'Not grouped' and not page.evaluate(gold)
    page.keyboard.press('Control+g')
    [g] = page.evaluate(groups)
    assert g['locked'] and not g['breakTogether'] and len(g['members']) == 2, g
    assert page.locator('#groupTitle').text_content() == 'Group · 2 pieces' and page.evaluate(gold)
    assert page.locator('#details .chip.group').inner_text() == 'Group of 2'
    assert page.locator('#groupMake').is_hidden() and page.locator('#groupDissolve').is_visible()
    assert page.locator('#groupLock, #groupPick, #groupOuter').count() == 0
    # One piece picked selects the group, linked pieces on or off, and a move takes both.
    page.locator('#editLinked').click()
    page.evaluate('id => viewer.select(id)', a)
    assert page.evaluate(actors) == sorted(pair) and page.evaluate(gold)
    type_pose(page, 'posX', 96)
    assert len(page.evaluate('viewer.editState().overrides')) == 2
    page.locator('#editLinked').click()
    # No unlocking: Ctrl+G on a group leaves it as it is.
    page.evaluate('id => viewer.select(id)', b)
    page.keyboard.press('Control+g')
    assert page.evaluate(groups) == [g] and page.evaluate(actors) == sorted(pair)
    # Break together, for breakable pieces only.
    if breakable:
        assert page.locator('#groupBreak').is_enabled()
        page.locator('#groupBreak').check()
        assert page.evaluate(groups)[0]['breakTogether']
    else:
        assert page.locator('#groupBreak').is_disabled() and page.locator('#groupNote').text_content().startswith('Breaking together needs')
    # A copied group pastes as a new group of the copies, with the same lock and options; undo takes both away.
    page.keyboard.press('Control+c')
    box = page.locator('#viewport > canvas').bounding_box()
    page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible'); page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.wait_for_function('viewer.editState().groups.length === 2')
    pasted = [x for x in page.evaluate(groups) if x['id'] != g['id']][0]
    assert all('added' in m for m in pasted['members']) and pasted['locked'] and pasted['breakTogether'] == breakable, pasted
    page.keyboard.press('Control+z')
    assert len(page.evaluate(groups)) == 1
    # Ungroup ends it; undo brings it back; Reset all clears groups with the rest.
    page.evaluate('id => viewer.select(id)', a)
    page.keyboard.press('Control+Shift+g')
    assert page.evaluate(groups) == [] and page.evaluate(actors) == [a]
    page.keyboard.press('Control+z')
    assert len(page.evaluate(groups)) == 1
    # Add to group (19 November 2026): the group and a piece in no group selected: Add to group beside Group
    # puts the piece in the group (no new group), one undo step; two loose pieces, or the group alone, have no Add to group
    loose = [k for k in page.evaluate(free.replace('.slice(0, 2)', '.slice(0, 6)'), None) if k not in pair]
    if len(loose) >= 2:
        third, fourth = loose[:2]
        [kept] = page.evaluate(groups)
        page.evaluate('([a, c]) => { viewer.select(a); viewer.select(c, true); }', [a, third])
        assert page.locator('#groupMake').is_visible() and page.locator('#groupAdd').is_visible()
        assert 'Add to group puts the 1 piece in the group instead' in page.locator('#groupText').text_content()
        page.locator('#groupAdd').click()
        [added] = page.evaluate(groups)
        assert added['id'] == g['id'] and len(added['members']) == 3 and added['breakTogether'] == kept['breakTogether'], added
        page.evaluate('id => viewer.select(id)', third)
        assert page.evaluate(actors) == sorted([a, b, third]) and page.locator('#groupTitle').text_content() == 'Group · 3 pieces'
        assert page.locator('#groupAdd').is_hidden()
        page.keyboard.press('Control+z')
        [back] = page.evaluate(groups)
        assert len(back['members']) == 2, back
        page.evaluate('([c, d]) => { viewer.select(c); viewer.select(d, true); }', [third, fourth])
        assert page.locator('#groupAdd').is_hidden()
    page.locator('#editResetAll').click()
    assert page.evaluate(groups) == [] and page.evaluate('viewer.changes().total') == 0
    # Groups nest (prefab plan 5.4): two groups grouped; a piece picks the outermost group; ungrouping peels one
    # level; a copy pastes the tree.
    four = page.evaluate(free.replace('.slice(0, 2)', '.slice(0, 4)'), None)
    if len(four) == 4:
        w, x, y, z = four
        pick = "ids => { viewer.select(ids[0]); for (const i of ids.slice(1)) viewer.select(i, true); }"
        for pair2 in ([w, x], [y, z]):
            page.evaluate(pick, pair2); page.keyboard.press('Control+g')
        page.evaluate(pick, [w, y])
        assert page.evaluate(actors) == sorted(four) and page.locator('#groupTitle').text_content() == 'Not grouped'
        page.keyboard.press('Control+g')
        tree = page.evaluate(groups)
        assert len(tree) == 3 and sum(1 for g in tree for m in g['members'] if 'group' in m) == 2, tree
        page.evaluate('id => viewer.select(id)', x)
        assert page.evaluate(actors) == sorted(four) and '2 groups inside' in page.locator('#groupTitle').text_content()
        page.keyboard.press('Control+g')        # already a group: nothing changes
        assert page.evaluate(groups) == tree and page.evaluate(actors) == sorted(four)
        count = page.evaluate('viewer.roots.size')
        page.evaluate('id => viewer.select(id)', z)
        page.keyboard.press('Control+c')
        page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); page.keyboard.press('Control+v')
        page.wait_for_function('viewer.placing()?.ghost.visible'); page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        page.wait_for_function('n => viewer.roots.size === n', arg=count + 4)
        assert len(page.evaluate(groups)) == 6 and len(page.evaluate(actors)) == 4
        page.keyboard.press('Control+z')
        assert len(page.evaluate(groups)) == 3 and page.evaluate('viewer.roots.size') == count
        page.evaluate('id => viewer.select(id)', z)
        page.keyboard.press('Control+Shift+g')  # the outer group ends, the two inside stay
        assert len(page.evaluate(groups)) == 2
        page.evaluate('id => viewer.select(id)', z)
        assert page.evaluate(actors) == sorted([y, z])
        page.locator('#editResetAll').click()
        assert page.evaluate(groups) == [] and page.evaluate('viewer.changes().total') == 0
    page.evaluate('id => viewer.select(id)', original)


def check_copy_drag(page):
    """Shift held as a move handle is taken drags a copy along that axis: the original stays (a stand-in is drawn in
    its place meanwhile), the copy lands where it was dragged to and is the selection, as one undo step. Escape during
    the drag makes no copy."""
    original = page.evaluate('viewer.gizmo.active')
    page.evaluate('viewer.select(null)')
    steps = page.evaluate('viewer.gizmo.undoDepth()')     # the checks before this one leave undo steps (a Reset all)
    a = page.evaluate("() => [...viewer.roots.keys()].find(k => { const r = viewer.roots.get(k), o = r.userData.source;"
                      " return r.visible && !o.hidden && !o.environment && !o.added && !o.stream && viewer.gizmo.linkedCount(k) === 0"
                      " && !viewer.recipeOf(k) && viewer.pieceBox(k); })")
    page.evaluate('id => { viewer.select(id); viewer.frame(); }', a)
    settled(page, CAMERA)
    if page.evaluate("viewer.gizmo.mode !== 'translate'"): page.evaluate("viewer.gizmo.setMode('translate')")
    if page.evaluate("viewer.gizmo.space !== 'world'"): page.evaluate('viewer.gizmo.toggleSpace()')
    count, group = page.evaluate('viewer.roots.size'), page.evaluate('viewer.gizmo.selection().length')
    matrix = "id => viewer.roots.get(id).matrix.elements.slice()"
    before, start = page.evaluate(matrix, a), page.evaluate('viewer.gizmo.pose()')
    # the X arrow on the screen: from the pivot towards a point further along the axis, until the handle lights up
    ends = page.evaluate("""async () => { const T = await import('/vendor/three/three.module.js');
      const c = viewer.gizmo.controls, at = c.object.getWorldPosition(new T.Vector3()), box = viewer.renderer.domElement.getBoundingClientRect();
      const screen = v => { const p = v.clone().project(viewer.camera); return [box.left + (p.x + 1) / 2 * box.width, box.top + (1 - p.y) / 2 * box.height]; };
      return [screen(at), screen(at.clone().add(new T.Vector3(viewer.camera.position.distanceTo(at) * 0.1, 0, 0)))]; }""")
    (x0, y0), (x1, y1) = ends
    length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    assert length > 5, ends
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    for d in range(20, 140, 6):
        page.mouse.move(x0 + ux * d, y0 + uy * d)
        if page.evaluate('viewer.gizmo.controls.axis') == 'X': break
    assert page.evaluate('viewer.gizmo.controls.axis') == 'X', ends
    hx, hy = x0 + ux * d, y0 + uy * d
    # Escape during a Shift drag: nothing is copied or moved
    serial = page.evaluate('viewer.copySerial()')
    page.keyboard.down('Shift'); page.mouse.down(); page.mouse.move(hx + ux * 60, hy + uy * 60, steps=5)
    assert 'copy' in page.locator('#dragHint').inner_text()
    assert page.evaluate('viewer.roots.size') == count
    page.keyboard.press('Escape'); page.mouse.up(); page.keyboard.up('Shift')
    # the release handled (the gizmo's mouseUp, which hands the copy on), and no paste begun: a paste numbers its copies
    # before anything it waits for, so one begun would show in the serial at once
    page.wait_for_function('!viewer.gizmo.controls.dragging')
    assert page.evaluate('viewer.copySerial()') == serial, (serial, page.evaluate('viewer.copySerial()'))
    assert page.evaluate('viewer.roots.size') == count and page.evaluate(matrix, a) == before
    assert page.evaluate('viewer.changes().total') == 0 and page.evaluate('viewer.gizmo.undoDepth()') == steps
    # the drag itself: the copy along X only, the original where it was
    page.mouse.move(hx, hy)
    assert page.evaluate('viewer.gizmo.controls.axis') == 'X'
    page.keyboard.down('Shift'); page.mouse.down(); page.mouse.move(hx + ux * 80, hy + uy * 80, steps=6)
    page.mouse.up(); page.keyboard.up('Shift')
    page.wait_for_function('n => viewer.roots.size === n', arg=count + group)
    assert page.evaluate(matrix, a) == before
    assert page.evaluate('viewer.gizmo.selection().every(r => r.userData.source.added)')
    assert page.evaluate('viewer.gizmo.selection().length') == group
    placed, changes = page.evaluate('viewer.gizmo.pose()'), page.evaluate('viewer.changes()')
    assert abs(placed['location'][0] - start['location'][0]) > 1, (start, placed)
    assert all(abs(placed['location'][k] - start['location'][k]) < 0.01 for k in (1, 2)), (start, placed)
    assert all(abs(p - q) < 0.01 for p, q in zip(placed['rotation'], start['rotation'])), (start, placed)
    assert changes['moved'] == 0 and changes['added'] >= 1, changes
    # one undo step takes the copy away and gives the selection back
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0
    assert page.evaluate('viewer.gizmo.active') == a and page.evaluate('viewer.gizmo.undoDepth()') == steps
    # without Shift the handle moves the piece itself
    page.mouse.move(hx, hy); page.mouse.down(); page.mouse.move(hx + ux * 80, hy + uy * 80, steps=6); page.mouse.up()
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().moved') >= 1
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.changes().total') == 0
    page.evaluate('id => viewer.select(id)', original)

def check_box_select(page):
    """Box select: T arms the tool and a drag over the view draws the box; its bar counts the pieces whose middle is
    inside; a face handle stretches it and the middle dot moves it; Enter selects what is inside (a group whole),
    Shift+Enter adds to the selection; Escape and the Buildings view put it away. Nothing of it is an edit."""
    original = page.evaluate('viewer.gizmo.active')
    state = page.evaluate('viewer.projectState()')
    page.evaluate('viewer.select(null)')
    free = ("() => [...viewer.roots.keys()].filter(k => { const r = viewer.roots.get(k), o = r.userData.source;"
            " return r.visible && !o.hidden && !o.environment && !o.added && !o.stream && viewer.gizmo.linkedCount(k) === 0"
            " && !viewer.recipeOf(k) && viewer.pieceBox(k); })")
    ids = page.evaluate(free)
    middle = "id => { const b = viewer.pieceBox(id); return [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2]; }"
    a = ids[0]
    at = page.evaluate(middle, a)
    # a second piece whose middle is well away from the first's
    b = next(k for k in ids[1:] if max(abs(p - q) for p, q in zip(page.evaluate(middle, k), at)) > 60)
    around = lambda c, r=10: [c[0] - r, c[1] - r, c[2] - r, c[0] + r, c[1] + r, c[2] + r]
    actors = "() => [...new Set(viewer.gizmo.selection().map(r => r.userData.source.id))].sort()"
    # T arms the tool; a drag over the view draws the box, and the tool is done
    page.evaluate('viewer.frame()')
    settled(page, CAMERA)
    page.keyboard.press('t')
    assert page.evaluate('viewer.pickTool()') and 'on' in page.locator('#editBox').get_attribute('class')
    assert 'Box select' in page.locator('#dragHint').inner_text() and page.locator('#boxBar').is_hidden()
    view = page.locator('#viewport > canvas').first.bounding_box()
    cx, cy = view['x'] + view['width'] / 2, view['y'] + view['height'] / 2
    page.mouse.move(cx - 60, cy + 40); page.mouse.down(); page.mouse.move(cx + 80, cy + 120, steps=6); page.mouse.up()
    box = page.evaluate('viewer.pickBox()')
    assert box and box[3] - box[0] >= 8 and box[4] - box[1] >= 8 and box[5] > box[2], box
    assert not page.evaluate('viewer.pickTool()') and page.locator('#boxBar').is_visible()
    assert 'on' in page.locator('#editBox').get_attribute('class')
    # the bar counts the pieces whose middle is inside: one small box around a piece's middle holds it
    page.evaluate('box => viewer.setPickBox(box)', around(at))
    hits = page.evaluate('viewer.pickHits()')
    assert a in hits and b not in hits, (a, hits)
    assert page.locator('#boxBarText').inner_text() == f"{len(hits)} inside: {len(hits)} piece{'' if len(hits) == 1 else 's'}"
    # a face handle stretches that face alone; the middle dot moves the box and keeps its size
    before = page.evaluate('viewer.pickBox()')
    hx, hy = page.evaluate("viewer.pickFaceHandle('z1')")
    mx, my = page.evaluate('viewer.pickMoveHandle()')
    page.mouse.move(hx, hy); page.mouse.down(); page.mouse.move(hx, hy - 60, steps=6); page.mouse.up()
    after = page.evaluate('viewer.pickBox()')
    assert after[5] > before[5] and after[:5] == before[:5], (before, after)
    mx, my = page.evaluate('viewer.pickMoveHandle()')
    page.mouse.move(mx, my); page.mouse.down(); page.mouse.move(mx + 70, my + 10, steps=6); page.mouse.up()
    moved = page.evaluate('viewer.pickBox()')
    assert moved != after and moved[2] == after[2] and moved[5] == after[5], (after, moved)
    assert [round(moved[k + 3] - moved[k]) for k in range(3)] == [round(after[k + 3] - after[k]) for k in range(3)]
    # Enter selects what is inside, and the box goes
    page.evaluate('box => viewer.setPickBox(box)', around(at))
    page.keyboard.press('Enter')
    assert a in page.evaluate(actors) and b not in page.evaluate(actors)
    assert page.evaluate('viewer.pickBox()') is None and page.locator('#boxBar').is_hidden()
    assert 'on' not in page.locator('#editBox').get_attribute('class')
    # Shift+Enter adds to the selection
    page.evaluate('id => viewer.select(id)', b)
    page.evaluate('box => viewer.setPickBox(box)', around(at))
    page.keyboard.press('Shift+Enter')
    picked = page.evaluate(actors)
    assert a in picked and b in picked, picked
    # an empty box selects nothing and stays
    page.evaluate('box => viewer.setPickBox(box)', [at[0], at[1], at[2] + 90000, at[0] + 10, at[1] + 10, at[2] + 90010])
    assert page.locator('#boxBarText').inner_text() == 'No piece inside' and page.locator('#boxTake').is_disabled()
    page.keyboard.press('Enter')
    assert page.evaluate('viewer.pickBox()') and page.evaluate(actors) == picked
    # a group comes whole: one of its pieces inside takes the other
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [a, b])
    page.keyboard.press('Control+g')
    page.evaluate('viewer.select(null)')
    page.evaluate('box => viewer.setPickBox(box)', around(at))
    assert b not in page.evaluate('viewer.pickHits()')
    page.locator('#boxTake').click()
    assert a in page.evaluate(actors) and b in page.evaluate(actors)
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.editState().groups') == []
    # Escape puts the tool and the box away; so does the Buildings view
    page.keyboard.press('t')
    assert page.evaluate('viewer.pickTool()')
    page.keyboard.press('Escape')
    assert not page.evaluate('viewer.pickTool()') and page.locator('#dragHint').is_hidden()
    page.evaluate('box => viewer.setPickBox(box)', around(at))
    page.locator('#boxCancel').click()
    assert page.evaluate('viewer.pickBox()') is None
    if page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview"):
        page.evaluate('box => viewer.setPickBox(box)', around(at))
        page.evaluate('viewer.setVolumesShown(true)')
        assert page.evaluate('viewer.pickBox()') is None and page.locator('#boxBar').is_hidden()
        page.evaluate('viewer.setVolumesShown(false)')
    # nothing of it is an edit
    assert page.evaluate('viewer.projectState()') == state
    page.evaluate('id => viewer.select(id)', original)


def check_align(page):
    """Align: with two pieces selected, the other lines up with the target (by default the last one picked) along the
    ticked game axes (here X and Z, by low edges), keeping its Y; one undo step. Choosing the other as the target
    moves the last one picked instead. A group lines up as one."""
    original = page.evaluate('viewer.gizmo.active')
    free = page.evaluate("""() => {
      const count = new Map();
      for (const r of viewer.roots.values()) count.set(r.userData.source.actor, (count.get(r.userData.source.actor) || 0) + 1);
      return [...viewer.roots.keys()].filter(k => { const r = viewer.roots.get(k), o = r.userData.source;
        return r.visible && !o.hidden && !o.environment && !o.added && count.get(o.actor) === 1 && viewer.gizmo.linkedCount(k) === 0
          && !viewer.recipeOf(k); }).slice(0, 40);
    }""")
    boxes = """async ids => { const T = await import('/vendor/three/three.module.js');
      return ids.map(id => { const x = new T.Box3().expandByObject(viewer.roots.get(id)); return [...x.min.toArray(), ...x.max.toArray()]; }); }"""
    near = lambda p, q: all(abs(x - y) < 0.01 for x, y in zip(p, q))
    # Two pieces whose low edges differ on game X and Z (pieces in a row may already line up), and a third.
    found = page.evaluate(boxes, free)
    a = free[0]
    b = next(k for k, x in zip(free[1:], found[1:]) if abs(x[0] - found[0][0]) > 1 and abs(x[1] - found[0][1]) > 1)
    c = next(k for k in free[1:] if k != b)
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [a, b])
    assert page.locator('#alignBox').is_visible()
    # Red X, blue Y, green Z and a neutral Turn label.
    colours = page.evaluate(r"""() => [...document.querySelectorAll('#alignPair .axis')].map(label =>
        getComputedStyle(label).color.match(/\d+/g).map(Number))""")
    assert len(colours) == 4 and [row.index(max(row)) for row in colours[:3]] == [0, 2, 1], colours
    assert max(colours[3]) - min(colours[3]) < 30, colours
    target = page.locator('#alignTarget')
    assert target.input_value() == b and '(last picked)' in target.locator('option:checked').inner_text()
    assert target.locator('option').count() == 2
    for axis, on in (('X', True), ('Y', False), ('Z', True)): page.locator(f'#align{axis}').set_checked(on)
    page.locator('#alignBy').select_option('min')
    (ba, bb) = page.evaluate(boxes, [a, b])
    page.locator('#alignGo').click()
    (na, nb) = page.evaluate(boxes, [a, b])
    # Viewer axes: x is game X, y is up (game Z), z is game Y. Low edges meet on X and Z; Y stays.
    assert not near(na, ba) and abs(na[0] - nb[0]) < 0.01 and abs(na[1] - nb[1]) < 0.01, (na, nb)
    assert abs(na[2] - ba[2]) < 0.01 and nb == bb, (ba, na, bb, nb)
    page.keyboard.press('Control+z')
    assert near(page.evaluate(boxes, [a])[0], ba)
    # The first one picked as the target: now b moves to a, and a stays.
    target.select_option(a)
    assert target.input_value() == a and page.evaluate('viewer.gizmo.active') == b
    page.locator('#alignGo').click()
    (na, nb) = page.evaluate(boxes, [a, b])
    assert near(na, ba) and not near(nb, bb) and abs(na[0] - nb[0]) < 0.01 and abs(na[1] - nb[1]) < 0.01 and abs(nb[2] - bb[2]) < 0.01, (ba, na, bb, nb)
    page.keyboard.press('Control+z')
    assert near(page.evaluate(boxes, [b])[0], bb)
    check_align_turn(page, a, b, target, boxes, near)
    # A group (a and c) lines up as one: both move by the same step. A new selection starts again from the
    # last one picked.
    page.evaluate('([a, c]) => { viewer.select(a); viewer.select(c, true); }', [a, c])
    page.keyboard.press('Control+g')
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [a, b])
    assert target.input_value() == b and target.locator('option').count() == 2, target.input_value()
    assert target.locator('option').first.inner_text().startswith('The group of')
    for axis, on in (('X', True), ('Y', True), ('Z', False)): page.locator(f'#align{axis}').set_checked(on)
    page.locator('#alignBy').select_option('centre')
    assert 'line up with the target' in page.locator('#alignText').inner_text()
    (ba, bc) = page.evaluate(boxes, [a, c])
    page.locator('#alignGo').click()
    (na, nc, nb) = page.evaluate(boxes, [a, c, b])
    step = [na[i] - ba[i] for i in (0, 2)]
    assert all(abs(step[k] - (nc[i] - bc[i])) < 0.01 for k, i in enumerate((0, 2))), (step, bc, nc)
    assert abs(na[1] - ba[1]) < 0.01 and abs(nc[1] - bc[1]) < 0.01
    # The group's box centre meets b's on X and Y.
    for i in (0, 2):
        assert abs((min(na[i], nc[i]) + max(na[i + 3], nc[i + 3])) / 2 - (nb[i] + nb[i + 3]) / 2) < 0.01, (na, nc, nb)
    # Turn on the group (a and c): both turned by one move, about one point, so that one of them stands as b does
    page.evaluate('b => { viewer.select(b); viewer.gizmo.setPose(null, [0, 30, 0]); }', b)
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [a, b])
    for axis in 'XYZ': page.locator(f'#align{axis}').set_checked(False)
    page.locator('#alignTurn').set_checked(True)
    ma, mc = page.evaluate(ALIGN_MATRIX, a), page.evaluate(ALIGN_MATRIX, c)
    page.locator('#alignGo').click()
    ta, tc = page.evaluate(ALIGN_MOVE, [a, ma]), page.evaluate(ALIGN_MOVE, [c, mc])
    assert all(abs(x - y) < 1e-4 for x, y in zip(ta, tc)), (ta, tc)
    yaw = page.evaluate(ALIGN_POSE, b)['rotation'][1]
    assert any(abs((page.evaluate(ALIGN_POSE, k)['rotation'][1] - yaw + 180) % 360 - 180) < 0.01 for k in (a, c))
    page.locator('#alignTurn').set_checked(False)
    page.locator('#editResetAll').click()
    assert page.evaluate('viewer.changes().total') == 0 and page.evaluate('viewer.editState().groups') == []
    page.evaluate('id => viewer.select(id)', original)


# Align's Turn: a piece's pose (game units, degrees) where it is drawn; its render matrix; the move from a matrix it had
ALIGN_POSE = """async k => { const g = await import('/gizmo.js'), r = viewer.roots.get(k), p = g.placedPose(r.userData.source, r.matrix);
  return { location: p.location, rotation: p.rotation.map(v => v * 360 / 65536) }; }"""
ALIGN_MATRIX = 'k => viewer.roots.get(k).matrix.toArray()'
ALIGN_MOVE = """async ([k, before]) => { const T = await import('/vendor/three/three.module.js');
  return viewer.roots.get(k).matrix.clone().multiply(new T.Matrix4().fromArray(before).invert()).toArray(); }"""


def check_align_turn(page, a, b, target, boxes, near):
    """Discord S24: Align's Turn gives the others the target's rotation, all three angles, about each one's own pivot
    (its box's middle with the rail's Pivot on Centre), one undo step; with an axis ticked, the box is measured after
    the turn; a piece with a pose rule is turned all the same and the hint says it left its game pose. `a` and `b` are
    two free pieces, `b` the target."""
    same = lambda p, q: all(abs((x - y + 180) % 360 - 180) < 0.01 for x, y in zip(p, q))  # noqa: E731
    depth = lambda: page.evaluate('viewer.gizmo.undoDepth()')  # noqa: E731
    hint = lambda: page.locator('#dragHint').inner_text()  # noqa: E731
    b0 = page.evaluate(ALIGN_POSE, b)
    page.evaluate('b => { viewer.select(b); viewer.gizmo.setPose(null, [10, 30, 5]); }', b)     # (so that the rotations differ)
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [a, b])
    target.select_option(b)
    for axis in 'XYZ': page.locator(f'#align{axis}').set_checked(False)
    assert page.locator('#alignGo').is_disabled()
    page.locator('#alignTurn').set_checked(True)
    assert page.locator('#alignGo').is_enabled()
    pa, pb, n = page.evaluate(ALIGN_POSE, a), page.evaluate(ALIGN_POSE, b), depth()
    page.locator('#alignGo').click()
    na = page.evaluate(ALIGN_POSE, a)
    assert same(na['rotation'], pb['rotation']) and near(na['location'], pa['location']), (pa, na, pb)
    assert page.evaluate(ALIGN_POSE, b) == pb and depth() == n + 1 and "rotation" in hint(), hint()
    page.keyboard.press('Control+z')
    assert same(page.evaluate(ALIGN_POSE, a)['rotation'], pa['rotation']) and near(page.evaluate(ALIGN_POSE, a)['location'], pa['location'])
    # Turn and X by low edges: turned, then measured: its low X edge on the target's, one undo step
    page.locator('#alignX').set_checked(True); page.locator('#alignBy').select_option('min')
    page.locator('#alignGo').click()
    (xa, xb) = page.evaluate(boxes, [a, b])
    assert same(page.evaluate(ALIGN_POSE, a)['rotation'], pb['rotation']) and abs(xa[0] - xb[0]) < 0.01, (xa, xb)
    assert depth() == n + 1 and 'aligned them on X' in hint(), hint()
    page.keyboard.press('Control+z')
    page.locator('#alignX').set_checked(False)
    # the Centre pivot: the turn is about the middle of a's box, which its move leaves where it is
    pivot = page.evaluate('viewer.gizmo.pivot')
    page.evaluate("viewer.gizmo.setPivot('centre')")
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [a, b])
    (ba,) = page.evaluate(boxes, [a])
    middle, before = [(ba[k] + ba[k + 3]) / 2 for k in range(3)], page.evaluate(ALIGN_MATRIX, a)
    page.locator('#alignGo').click()
    move = page.evaluate(ALIGN_MOVE, [a, before])
    moved = [sum(move[j * 4 + i] * v for j, v in enumerate([*middle, 1])) for i in range(3)]
    assert near(moved, middle) and same(page.evaluate(ALIGN_POSE, a)['rotation'], pb['rotation']), (middle, moved)
    page.keyboard.press('Control+z')
    page.evaluate('p => viewer.gizmo.setPivot(p)', pivot)
    # a piece with a pose rule (a door, a car...) turned to the target's odd angles: turned, and said
    ruled = page.evaluate("[...viewer.roots.keys()].find(k => viewer.recipeOf(k) && !viewer.roots.get(k).userData.source.added && viewer.roots.get(k).visible)")
    if ruled:
        page.evaluate('([d, b]) => { viewer.select(d); viewer.select(b, true); }', [ruled, b])
        n = depth()
        page.locator('#alignGo').click()
        assert depth() == n + 1 and 'game pose' in hint(), hint()
        page.keyboard.press('Control+z')
    page.locator('#alignTurn').set_checked(False)
    page.keyboard.press('Control+z')        # (b's own turn)
    back = page.evaluate(ALIGN_POSE, b)
    assert same(back['rotation'], b0['rotation']) and near(back['location'], b0['location']), (b0, back)
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [a, b])


def check_blocker(page, recipe, count, cx, cy, drawn):
    """The blocker (Discord feedback S6): a cover block with Cover set to None is of type 'block' (blocks walking, no
    cover), saved by a recipe version that makes it; a block saved by version 1 turned into a blocker is saved by the
    latest version, and back to high cover keeps its own."""
    page.evaluate('viewer.select(null)')
    page.keyboard.press('p')
    library_filters(page)
    page.locator('#libKind').select_option('Invisible')
    page.locator('.libitem[data-id="cover-block"]').click()
    page.mouse.move(cx, cy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count)
    page.keyboard.press('p')
    page.locator('#coverHeight').select_option('block')
    assert page.locator('#details h2').inner_text() == 'Blocker' and page.locator('#coverHead').text_content() == 'Blocker'
    assert page.locator('#coverHeight').input_value() == 'block'
    assert 'blocks walking, no cover' in page.locator('#details .sub').inner_text()
    assert 'Units beside it get no cover from it' in page.locator('#coverNote').inner_text()
    assert page.locator('#coverSight').inner_text() == 'Sight: units see and shoot through it.'
    block = recipe['heights']['block']
    assert [round(v) for v in drawn()] == [96, 96, round(block[0]), round(block[1])], drawn()
    [rec] = page.evaluate('viewer.editState().added')
    assert rec['template'] == dict(kind='cover', version=recipe['latest']) and rec['cover']['type'] == 'block', rec
    # a version 1 block (as an older project saved it): a blocker needs the latest version; high cover keeps version 1
    page.evaluate("viewer.roots.get(viewer.gizmo.active).userData.source.added.template.version = 1")
    page.locator('#coverHeight').select_option('high')
    assert page.locator('#details h2').inner_text() == 'Cover block'
    assert page.evaluate('viewer.editState().added[0].template.version') == 1
    page.locator('#coverHeight').select_option('block')
    assert page.evaluate('viewer.editState().added[0].template.version') == recipe['latest']
    for _ in range(4):      # the three cover changes, the placing
        page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0


def check_cover(page):
    """Cover blocks and invisible floors (cover.js): the Add panel's Invisible kind (a Cover block and an Invisible floor,
    with drawn thumbnails); the block placed by its first tile (1 x 1, one tall, high cover) is a selected added piece
    with the cover section; its size, height and cover change as one undo step each; the project saves it as a cover
    recipe record at its corner; copy and paste make a second one alike. The floor: placed the same way, its top 1 unit
    over the ground at its tile's centre (where the game looks for a floor), its panel without height or cover but with
    that height over the ground and Fit to ground, its plate two units thin under its location, saved as a floor
    record."""
    recipe = page.evaluate('viewer.families()?.coverRecipes')
    if not recipe:
        return skip('cover', 'the server builds no cover blocks (families.json has no cover recipes)', whole=True)
    count = page.evaluate('viewer.roots.size')
    page.evaluate('viewer.select(null)')
    page.keyboard.press('p')
    library_filters(page)
    page.locator('#libKind').select_option('Invisible')
    names = page.locator('.libitem strong').all_inner_texts()
    assert sorted(names) == ['Cover block', 'Invisible floor', 'Invisible ladder'], names     # (the ladder: browser_ladders.py)
    page.wait_for_function("[...document.querySelectorAll('.libitem canvas')].every(c => c.dataset.drawn)", timeout=30000)
    page.locator('.libitem[data-id="cover-block"]').click()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.6, box['y'] + box['height'] / 2
    page.mouse.move(cx, cy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count)
    page.keyboard.press('p')
    assert page.evaluate('viewer.changes().added') == 1
    assert page.locator('#coverBox').is_visible() and page.locator('#details h2').inner_text() == 'Cover block'
    assert page.locator('#coverHeight').input_value() == 'high' and page.locator('#coverTypeRow').is_visible()
    assert page.locator('#coverSize').inner_text() == '1 × 1 tiles across, from 12 units below its floor to 1 tile above it.'
    assert page.locator('#coverWidth').count() == 0       # sized with its handles, not fields
    high = recipe['heights']['high']
    def cover():
        return page.evaluate('viewer.editState().added[0].cover')
    assert cover() == dict(type='high', size=[96, 96], heights=high), cover()
    def drawn():
        return page.evaluate("""() => { const part = viewer.roots.get(viewer.gizmo.active).userData.parts[0];
          part.geometry.computeBoundingBox(); const g = part.geometry.boundingBox;   // the actor's frame, viewer basis
          return [g.max.x - g.min.x, g.max.z - g.min.z, g.min.y, g.max.y]; }""")
    # its six handles; each drag one undo step, by the snap setting's steps (the block framed, so a tile is many pixels)
    page.keyboard.press('f')
    # (once the view has come to it: a handle behind the camera has no place on the screen)
    page.wait_for_function("(() => { try { return Object.keys(viewer.coverHandles()).length === 6; } catch { return false; } })()")
    assert sorted(page.evaluate('viewer.coverHandles()')) == ['+x', '+y', '+z', '-x', '-y', '-z']
    set_snap(page, 'tile')
    start = page.evaluate('viewer.gizmo.pose()')['location']
    drag_handle(page, '+x', 1.3)                      # a tile and a bit: one tile more
    assert cover()['size'] == [192, 96], cover()
    drag_handle(page, '-y', 1.2)                      # out on the low side: the corner moves, the far side stays
    assert cover()['size'] == [192, 192], cover()
    moved = page.evaluate('viewer.gizmo.pose()')['location']
    assert abs(moved[1] - (start[1] - 96)) < 0.01 and abs(moved[0] - start[0]) < 0.01, (start, moved)
    drag_handle(page, '+z', 0.8)                      # up a level (64: tile snap's step up, the distance dragged)
    assert cover()['heights'] == [high[0], high[1] + 64], cover()
    drag_handle(page, '-z', -0.6)                     # the bottom up a level: off the floor
    assert cover()['heights'] == [high[0] + 64, high[1] + 64], cover()
    assert [round(v) for v in drawn()] == [192, 192, round(high[0] + 64), round(high[1] + 64)], drawn()
    for _ in range(4):
        page.keyboard.press('Control+z')
    assert cover() == dict(type='high', size=[96, 96], heights=high), cover()
    assert page.evaluate('viewer.gizmo.pose()')['location'] == start
    # snap off: smooth, not rounded; 24: steps of 24 dragged
    set_snap(page, 'off')
    drag_handle(page, '+x', -0.5)                     # half a tile in
    x = cover()['size'][0]
    assert 40 <= x <= 56, cover()
    assert 'units across' in page.locator('#coverSize').inner_text()
    page.keyboard.press('Control+z')
    set_snap(page, 'fine')
    drag_handle(page, '+y', 0.3)
    assert cover()['size'][1] % 24 == 0 and cover()['size'][1] > 96, cover()
    page.keyboard.press('Control+z')
    set_snap(page, 'off')
    # Esc during a drag puts it back
    h = page.evaluate('viewer.coverHandles()')['+x']
    page.mouse.move(h[0], h[1]); page.mouse.down(); page.mouse.move(h[2], h[3], steps=4)
    assert cover()['size'][0] > 150, cover()
    page.keyboard.press('Escape'); page.mouse.up()
    assert cover()['size'] == [96, 96], cover()
    # Discord S26: a block grows past 16 tiles, to the recipe's 128, and stops there (the floor's 16 is checked below)
    assert (recipe['maxTiles'], recipe['flatMaxTiles']) == (128, 16), recipe
    depth, at = page.evaluate('viewer.gizmo.undoDepth()'), page.evaluate('viewer.gizmo.pose()')['location']

    def grown(c, tiles):        # (the block is not turned: its +x face `tiles` tiles from its corner, looked down on)
        page.evaluate('c => viewer.setCover(viewer.gizmo.active, c)', c)
        look_down(page, [at[0] + 96 * tiles, at[1] + 48, at[2]], 900)
        drag_handle(page, '+x', 1.3)
        return cover()['size']
    set_snap(page, 'tile')
    assert grown(dict(type='high', size=[96 * 40, 96], heights=high), 40) == [96 * 41, 96], cover()
    assert grown(dict(type='high', size=[96 * 127, 96], heights=high), 127) == [96 * 128, 96], cover()
    assert grown(dict(type='high', size=[96 * 128, 96], heights=high), 128) == [96 * 128, 96], cover()     # the cap
    set_snap(page, 'off')
    while page.evaluate('viewer.gizmo.undoDepth()') > depth:
        page.keyboard.press('Control+z')
    assert cover() == dict(type='high', size=[96, 96], heights=high), cover()
    page.keyboard.press('f')
    # what the panel says the game makes of blocks smaller than a tile (coverTiles, research/native/cover-build.md),
    # each put on the tile lines by the position fields: EXP-59's five places
    ox, oy, oz = page.evaluate('viewer.data.tileGrid.origin')
    loc = page.evaluate('viewer.gizmo.pose()')['location']
    # on the tile lines, its floor 16 over its level's bottom (as the Bar's pavement)
    x0, y0, z0 = (round(ox + 96 * round((loc[0] - ox) / 96), 2), round(oy + 96 * round((loc[1] - oy) / 96), 2),
                  round(oz + 64 * ((loc[2] - oz) // 64) + 16, 2))
    steps = page.evaluate('viewer.gizmo.undoDepth()')

    def words_at(x, y, c):
        for field, v in (('#posX', x), ('#posY', y), ('#posZ', z0)):
            page.locator(field).fill(str(v)); page.locator(field).press('Enter')
        got = [round(v, 2) for v in page.evaluate('viewer.gizmo.pose()')['location']]
        assert got == [x, y, z0], (got, [x, y, z0])
        page.evaluate('c => viewer.setCover(viewer.gizmo.active, c)', c)
        return page.locator('#coverNote').inner_text()
    note = words_at(x0 + 24, y0 + 24, dict(type='high', size=[48, 48], heights=[-12, 96]))        # in a tile's middle
    assert "Units can't stand in the tile whose middle it fills." in note and 'the 4 tiles beside it get high cover' in note, note
    assert page.locator('#coverSight').inner_text().startswith('Sight: it blocks line of sight as a wall does')
    note = words_at(x0 + 92, y0, dict(type='high', size=[8, 96], heights=[-12, 96]))                # along a tile edge
    assert 'units can stand in the tiles it reaches into' in note and 'crossing the tile edge it stands across' in note \
        and 'the 2 tiles beside it get high cover' in note, note
    note = words_at(x0, y0, dict(type='high', size=[24, 24], heights=[-12, 96]))                    # in a tile's corner
    assert 'units walk past it' in note and 'off the lines the game looks for cover along' in note, note
    note = words_at(x0, y0, dict(type='high', size=[96, 96], heights=[-12, 40]))                    # short
    assert 'units can stand in the tile it reaches into' in note and 'Its top is under 44' in note, note
    sight = page.locator('#coverSight').inner_text()
    assert sight == "Sight: it doesn't stand across eye height (80 over its floor), so units see and shoot past it.", sight
    note = words_at(x0 + 95, y0, dict(type='high', size=[2, 96], heights=[-12, 96]))                # 2 units thin
    assert 'Under 4 units through' in note and 'crossing the tile edge it stands across' in note and 'No tile looks' in note, note
    while page.evaluate('viewer.gizmo.undoDepth()') > steps:
        page.keyboard.press('Control+z')
    assert cover() == dict(type='high', size=[96, 96], heights=high), cover()
    # the cover: low takes low cover's first top
    page.locator('#coverHeight').select_option('low')
    low = recipe['heights']['low']
    assert cover() == dict(type='low', size=[96, 96], heights=low), cover()
    assert 'low cover' in page.locator('#details .sub').inner_text()
    assert page.locator('#coverSight').inner_text() == 'Sight: units see and shoot over it, as over any low cover.'
    rec = page.evaluate('viewer.editState().added')[0]
    assert rec['template'] == dict(kind='cover', version=recipe['latest']), rec
    assert 'from' not in rec and 'components' not in rec and rec['actor'].endswith(tuple(f'_copy{n}' for n in range(1, 1000)))
    assert [round(v) for v in drawn()] == [96, 96, round(low[0]), round(low[1])], drawn()
    # copy and paste: a second block alike
    page.keyboard.press('Control+c'); page.keyboard.press('Control+v')
    page.mouse.move(cx + 80, cy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx + 80, cy)
    page.wait_for_function('n => viewer.roots.size === n + 2', arg=count)
    added = page.evaluate('viewer.editState().added')
    assert len(added) == 2 and all(a['cover'] == dict(type='low', size=[96, 96], heights=low) for a in added), added
    assert len({a['actor'] for a in added}) == 2
    for _ in range(3):      # the paste, the cover, the placing
        page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0
    if 'block' in recipe['heights']: check_blocker(page, recipe, count, cx, cy, drawn)
    # the invisible floor: no height or cover to set, a thin plate under its location
    page.evaluate('viewer.select(null)')
    page.keyboard.press('p')
    library_filters(page)
    page.locator('#libKind').select_option('Invisible')
    page.locator('.libitem[data-id="invisible-floor"]').click()
    # the ground's collision (collision.json), asked for as the entry is chosen: the floor goes 1 unit over it
    page.wait_for_function('viewer.collisionRead() !== null', timeout=60000)
    # over the map's own ground, near the tile grid's middle (off the map, a backdrop that collides with nothing is no
    # ground: the game's floor trace passes through it)
    spot = page.evaluate("""() => { const g = viewer.data.tileGrid, [ox, oy] = g.origin, [nx, ny] = g.dimensions;
      for (let r = 0; r < Math.max(nx, ny); r++) for (const [i, j] of [[r, 0], [-r, 0], [0, r], [0, -r]]) {
        const x = ox + 96 * (Math.floor(nx / 2) + i) + 48, y = oy + 96 * (Math.floor(ny / 2) + j) + 48, z = viewer.groundAt(x, y, 4096);
        if (z != null) return [x, y, z]; }
      return null; }""")
    assert spot, 'no ground on the tile grid'
    look_down(page, spot, 900)
    fx, fy = page.evaluate('p => viewer.screenOf(p)', spot)
    page.mouse.move(fx, fy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(fx, fy)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count)
    page.keyboard.press('p')
    assert page.locator('#details h2').inner_text() == 'Invisible floor' and page.locator('#coverHead').text_content() == 'Invisible floor'
    assert not page.locator('#coverTypeRow').is_visible()
    assert page.locator('#coverFit').is_visible()
    assert sorted(page.evaluate('viewer.coverHandles()')) == ['+x', '+y', '-x', '-y']      # its height is the Z arrow's
    assert 'it carries one tile' in page.locator('#coverSize').inner_text()
    assert not page.locator('#coverSight').is_visible()          # a floor has no sight line
    note = page.locator('#coverNote').inner_text()
    assert 'Its top is 1 unit over the ground' in note, note
    assert ("(The ground's collision, as the game sees it.)" if page.evaluate('viewer.collisionRead()')
            else 'Measured from the drawn ground') in note, note
    page.locator('#posZ').fill(str(float(page.locator('#posZ').input_value()) + 30)); page.locator('#posZ').press('Enter')
    note = page.locator('#coverNote').inner_text()
    assert 'Its top is 31 units over the ground' in note, note
    page.locator('#coverFit').click()
    note = page.locator('#coverNote').inner_text()
    assert 'Its top is 1 unit over the ground' in note, note
    page.keyboard.press('f')
    set_snap(page, 'tile')
    drag_handle(page, '+x', 1.2)
    set_snap(page, 'off')
    floor = recipe['heights']['floor']
    assert [round(v) for v in drawn()] == [192, 96, round(floor[0]), round(floor[1])], drawn()
    assert 'it carries 2 tiles' in page.locator('#coverSize').inner_text()
    added = page.evaluate('viewer.editState().added')
    assert len(added) == 1 and added[0]['cover'] == dict(type='floor', size=[192, 96]), added
    assert '_copy' in added[0]['actor'] and 'InvisibleFloor' in added[0]['actor'], added[0]['actor']
    # S26: an invisible floor stops at 16 tiles (the Build makes it one actor a tile)
    depth, at = page.evaluate('viewer.gizmo.undoDepth()'), page.evaluate('viewer.gizmo.pose()')['location']
    set_snap(page, 'tile')
    for tiles in (15, 16):
        page.evaluate('c => viewer.setCover(viewer.gizmo.active, c)', dict(type='floor', size=[96 * tiles, 96]))
        look_down(page, [at[0] + 96 * tiles, at[1] + 48, at[2]], 900)
        drag_handle(page, '+x', 1.3)
        assert cover()['size'] == [96 * 16, 96], cover()
    set_snap(page, 'off')
    while page.evaluate('viewer.gizmo.undoDepth()') > depth:
        page.keyboard.press('Control+z')
    assert cover() == dict(type='floor', size=[192, 96]), cover()
    check_floor_paste(page, cx, cy)
    for _ in range(4):      # the width, Fit to ground, the Z typed, the placing
        page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0
    check_floor_on_no_collision(page, count)


def own_piece(page, is_bar):
    """The piece typed-pose and adding pick: a dumpster on the Bar, else the first of the map's drawn pieces' meshes."""
    term = 'Dumpster_A' if is_bar else page.evaluate("viewer.data.meshes[viewer.data.objects.find(o=>!o.hidden && !o.environment).mesh].name.split('.').at(-1)")
    return page.evaluate("term => [...viewer.roots].find(([, r]) => !r.userData.source.hidden && !r.userData.source.environment"
                         " && viewer.data.meshes[r.userData.source.mesh].name.endsWith(term))[0]", term)


def check_typed_pose(ctx):
    """A picked piece opens its panel; a typed position moves the selection without turning it, as one undo step, and
    so does a typed yaw."""
    page = ctx.page
    page.keyboard.press('Escape')
    assert page.locator('#viewOptions').is_hidden()
    page.evaluate('viewer.select(null)')
    assert page.locator('#inspector').is_hidden() and page.locator('#finder').count() == 0
    page.evaluate('id => viewer.select(id)', own_piece(page, ctx.is_bar))
    assert page.locator('#inspector').is_visible() and page.locator("#details h2").inner_text()
    lw_chip = page.locator('#details .chips .chip', has_text='Long War cover block')
    if ctx.is_bar:
        # a piece Long War backs with hidden cover blocks in patch_bar says so (families.json's coverHelpers, KB-39):
        # a dumpster its 2 by 2 block, a moving van's cab its five blocks, which stand in the van's base too
        def pick_actor(name):
            page.evaluate('''actor => viewer.select([...viewer.roots.values()].find(r => r.userData.source.layer === 'base'
                && r.userData.source.actor === actor).userData.source.id)''', 'TheWorld.PersistentLevel.' + name)
        pick_actor('XComDestructibleActor_61')
        assert lw_chip.inner_text() == 'Long War cover block', lw_chip.all_inner_texts()
        assert lw_chip.get_attribute('title') == ('Long War backs this piece with a hidden cover block (high cover, 2 × 2 tiles) in '
                                                  'patch_bar; it goes when the piece is deleted or moved'), lw_chip.get_attribute('title')
        pick_actor('XComDestructibleActor_101')
        assert lw_chip.inner_text() == 'Long War cover blocks · 5', lw_chip.all_inner_texts()
        assert lw_chip.get_attribute('title').endswith('and they stand in XComLevelActor_1 too'), lw_chip.get_attribute('title')
        # (a piece no block stands in: a fence beside the dumpsters, which a block reaches over)
        pick_actor('XComDestructibleActor_89')
        assert lw_chip.count() == 0, lw_chip.all_inner_texts()
        page.evaluate('id => viewer.select(id)', own_piece(page, ctx.is_bar))
    start = page.evaluate('viewer.gizmo.pose()')
    page.locator('#posX').fill(f"{start['location'][0] + 48:.2f}"); page.locator('#posX').press('Enter')
    moved = page.evaluate('viewer.gizmo.pose()')
    assert abs(moved['location'][0] - start['location'][0] - 48) < 0.01, (start, moved)
    assert all(abs(moved['location'][i] - start['location'][i]) < 1e-6 for i in (1, 2)), (start, moved)
    assert all(abs(moved['rotation'][i] - start['rotation'][i]) < 1e-6 for i in range(3)), (start, moved)
    assert page.locator('#editCount').is_visible() and page.locator('#editUndo').is_visible()
    assert page.locator('#editResetAll').is_visible() and not page.locator('#editReset').is_disabled()
    page.locator('#rotY').fill(f"{start['rotation'][1] + 90:.2f}"); page.locator('#rotY').press('Enter')
    turned = page.evaluate('viewer.gizmo.pose()')
    assert abs((turned['rotation'][1] - start['rotation'][1] - 90 + 180) % 360 - 180) < 0.01, (start, turned)
    assert all(abs(turned['location'][i] - moved['location'][i]) < 0.01 for i in range(3)), (moved, turned)
    page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert page.evaluate('viewer.gizmo.edited().length') == 0
    assert page.locator('#editCount').is_hidden() and page.locator('#editResetAll').is_hidden()
