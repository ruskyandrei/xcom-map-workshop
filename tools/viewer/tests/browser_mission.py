"""Mission streams and spawn checks for browser_smoke.py."""
from browser_common import RUN, check_option, skip, wait_opened


def landing_shape(page, zone):
    """Read the marker geometry. A start without an exit draws only the squad, arrow and badge."""
    return page.evaluate("""id => {
        const children = viewer.landingLayer.children.find(g => g.userData.zoneId === id).children;
        const dots = children.filter(o => o.userData.zoneMark === true).map(o => [o.position.x, o.position.z]);
        return [dots, children.some(o => o.geometry?.type === 'PlaneGeometry'),
                      children.some(o => o.geometry?.type === 'EdgesGeometry')];
    }""", zone)


def check_paired_landing(page, kind, label, level):
    """The landing tick moves the squad. Only an assault moves its exit with the squad."""
    rescue = kind == 'Special/Rescue'
    assert page.locator('#mission').input_value() == 'kind:' + kind
    levels = page.evaluate('viewer.levelZones().map(z => z.level)')
    assert levels == [level], levels
    streams = page.evaluate("""[...new Set([...viewer.roots.values()].filter(r => r.visible &&
        r.userData.source.layer === 'stream').map(r => r.userData.source.stream))]""")
    assert level in streams and set(streams) <= set(page.evaluate('k => viewer.data.councilMissions[k].streams', kind)), streams
    page.evaluate('viewer.setZonesShown(true)')
    page.evaluate('id => viewer.pickZone(id)', 'level:' + level)
    dots, plane, box = landing_shape(page, 'level:' + level)
    assert len(dots) == 6 and plane == box == (not rescue)
    title = page.locator('#landingTitle').text_content()
    if rescue:
        assert title == label + ' · squad start' and 'original exit' in page.locator('#landingInfo').text_content()
        actual = page.evaluate("""level => viewer.data.streams[level].landings[0].actors
            .filter(a => a.role.startsWith('soldier')).map(a => a.location.slice(0, 2))""", level)
        assert dots == actual, (dots, actual)
    else:
        assert title == label + "'s own landing"
    first = page.evaluate('viewer.zones()[0].id')
    page.evaluate('id => viewer.pickZone(id)', first)
    before = landing_shape(page, first)
    tick = page.locator('#landingMissions label', has_text=label)
    widths = page.locator('#landingMissions').evaluate('el => [el.scrollWidth, el.clientWidth]')
    assert widths[0] <= widths[1], widths
    assert tick.count() == 1 and 'donor' not in tick.get_attribute('title')
    assert ('fixed evac' in tick.inner_text()) == rescue
    tick.locator('input').check()
    assert page.evaluate('viewer.zones()[0].mission') == [level] and page.evaluate('viewer.levelZones()') == []
    assert landing_shape(page, first) == [before[0], not rescue, not rescue]
    if rescue:
        assert 'original exit' in page.locator('#landingInfo').text_content()
        assert 'original exit' in page.locator('#landingKind').evaluate('el => el.parentElement.title')
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.levelZones().map(z => z.level)') == [level]
    assert landing_shape(page, first) == before
    page.evaluate('viewer.setZonesShown(false)')


def check_council_pairs(page):
    """A layout keeps its original mission numbers and opts into paired Council levels independently."""
    from browser_documents import save_new
    from browser_new_map import done, settings
    source = {'URB_ResearchOutpost_EWI': 'URB_ResearchOutpost', 'URB_PierA_Asian': 'URB_PierA',
              'URB_CommercialAlley_Terror': 'URB_CommercialAlley'}.get(page.evaluate('viewer.data.name'))
    if not source:
        return skip('council-pairs', 'needs a map with a paired Council rescue', whole=True)

    def missions():
        page.locator('#mapButton').click()
        page.locator('#projectMissions').click()
        page.wait_for_selector('#missionsDialog:not([hidden])')

    def options():
        return page.locator('#mission option').evaluate_all('opts => opts.map(o => [o.value, o.label])')

    base = options()
    assert base == [[str(i), label] for i, label in enumerate(page.evaluate('viewer.data.missions.map(m => m.label)'))], base
    original = page.evaluate('viewer.zones()')
    outpost = source == 'URB_ResearchOutpost'
    choices = []
    if source != 'URB_CommercialAlley':
        choices.append(('Special/Assault', 'Asset Recovery', source + ('_Stream' if outpost else '_StreamB')))
    choices.append(('Special/Rescue', 'Rescue Dr. Marazuki' if outpost else 'Council rescue',
                    source + ('_Rescue' if outpost else '_Stream')))
    rows = [page.locator('#missionsList .missionrow', has_text=label) for _, label, _ in choices]
    # A project needs both its original layout and Variant identity to add either mission.
    settings(page)
    page.locator('#identityIndependent').check()
    done(page)
    missions()
    assert all(row.locator('input').is_disabled() and 'Variant' in row.inner_text() for row in rows)
    page.locator('#missionsCancel').click()
    page.keyboard.press('Control+z')
    page.locator('#mapButton').click()
    page.locator('#projectClear').click()
    page.locator('#clearMapOk').click()
    page.wait_for_selector('#missionsDialog:not([hidden])', timeout=60000)
    assert all(row.locator('input').is_disabled() and 'layout' in row.inner_text() for row in rows)
    page.locator('#missionsCancel').click()
    page.keyboard.press('Control+z')
    missions()
    for row in rows:
        assert row.count() == 1 and row.locator('.chip').inner_text() == 'Council'
        assert 'Replace' in row.inner_text() and source in row.inner_text()
        box = row.locator('input')
        assert box.is_enabled() and not box.is_checked()
        box.check()
    page.locator('#missionsOk').click()
    selected = [dict(record=k) for k in range(len(base))] + [dict(kind=kind) for kind, _, _ in choices]
    expanded = base + [['kind:' + kind, label] for kind, label, _ in choices]
    assert page.evaluate('viewer.missions()') == selected and options() == expanded, options()
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.missions()') is None and options() == base
    assert page.evaluate('viewer.zones()') == original
    page.keyboard.press('Control+y')
    for kind, label, level in choices:
        page.locator('#mission').select_option('kind:' + kind)
        check_paired_landing(page, kind, label, level)
    project = save_new(page, source + ' pair ' + RUN)
    page.reload()
    wait_opened(page, project)
    assert page.evaluate('viewer.missions()') == selected and options() == expanded, options()
    check_paired_landing(page, *choices[-1])
    missions()
    assert all(row.locator('input').is_checked() for row in rows)
    rows[-1].locator('input').uncheck()
    page.locator('#missionsOk').click()
    assert options() == expanded[:-1] and page.evaluate('viewer.missions()') == (selected[:-1] if len(choices) > 1 else None)
    assert page.locator('#mission').input_value() == '0' and page.evaluate('viewer.levelZones()') == []
    page.keyboard.press('Control+z')


def check_streams(page):
    """The packages the map's missions stream (export 13): their pieces show with the chosen mission only, LWR's hidden
    helpers hidden by default (Hide patch helpers) and as a wireframe when it is unticked. In Normal view a streamed
    piece can be inspected only. A Long War part opens its level in the Patches view for edits."""
    if page.evaluate('!viewer.data.streams || Boolean(viewer.data.preview)'):
        return skip('streams', 'the map (or preview) has no streamed packages', whole=True)
    shown = """() => [...viewer.roots.values()].filter(r => r.userData.source.layer === 'stream' && r.visible)
                 .map(r => r.userData.source.stream)"""
    def consistent():
        streams = set(page.evaluate('viewer.data.missions[viewer.mission()]?.streams ?? []'))
        assert set(page.evaluate(shown)) <= streams, (page.evaluate(shown), streams)
    consistent()
    helpers = """() => [...viewer.roots.values()].filter(r => r.userData.source.layer === 'stream' && r.userData.source.hidden
                   && r.visible).length"""
    if page.evaluate("[...viewer.roots.values()].some(r => r.userData.source.layer === 'stream' && r.userData.source.hidden)"):
        assert page.locator('#hideHelpers').is_checked() and page.evaluate(helpers) == 0
        check_option(page, 'hideHelpers', False)
        assert page.evaluate(helpers) > 0
        check_option(page, 'hideHelpers', True)
        assert page.evaluate(helpers) == 0
    missions = page.evaluate('viewer.data.missions.length')
    assert page.locator('#missionPick').is_visible() == (missions > 1)
    first_with_piece = None
    if missions > 1:
        for i in list(range(missions)) + [0]:
            page.locator('#mission').select_option(str(i))
            assert page.evaluate('viewer.mission()') == i
            consistent()
            if first_with_piece is None and page.evaluate(shown):
                first_with_piece = i
        assert 'mission=' not in page.url
    # Many maps show only hidden helpers on their first mission. Exercise the visible piece
    # on the mission that actually loads it, then leave the page on the original record.
    if first_with_piece:
        page.locator('#mission').select_option(str(first_with_piece))
    piece = page.evaluate("[...viewer.roots.values()].find(r => r.userData.source.layer === 'stream' && r.visible)?.userData.source.id")
    if not piece: return skip('streams', 'a streamed piece edited: none is drawn')
    before = page.evaluate('viewer.changes().total')
    page.evaluate('id => viewer.select(id)', piece)
    assert page.evaluate('viewer.gizmo.selection().length') == 0
    assert page.locator('#posX').is_disabled() and page.locator('#editDelete').is_disabled()
    chips = ' '.join(page.locator('#details .chip').all_text_contents())
    if page.evaluate("id => viewer.data.streams[viewer.roots.get(id).userData.source.stream].kind === 'lwr'", piece):
        assert 'Long War patch' in chips and page.locator('#patchShow').is_visible(), chips
    else:
        assert 'Mission stream' in chips and 'not editable' in chips, chips
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('Delete')
    assert page.evaluate('viewer.changes().total') == before
    assert not any(o['target']['level'] == 'stream' for o in page.evaluate('viewer.editState().overrides'))
    page.evaluate('viewer.select(null)')
    if first_with_piece:
        page.locator('#mission').select_option('0')
        consistent()
        assert 'mission=' not in page.url
    # a mission's object moves with its group (mission types plan, Part E): its gizmo on its marker, the group's parts
    # saved as stream overrides, its streamed mesh drawn where it stands; one undo step puts it all back
    found = page.evaluate("""() => {
      for (const [k, m] of (viewer.data.missions ?? []).entries())
        for (const s of m.streams ?? []) {
          // A capture point moves inside its hold area. Pick the volume to move the whole group.
          const o = (viewer.data.streams[s]?.missionObjects ?? []).find(x => x.group &&
            (['powerNode', 'bomb'].includes(x.kind) || (x.kind === 'capturePoint' && x.role === 'volume')));
          if (o) return { mission: k, stream: s, actor: o.actor, parts: viewer.data.streams[s].missionObjects.filter(x => x.group === o.group).length };
        }
      return null; }""")
    if not found: return skip('streams', 'a mission object\'s group: no streamed package has one')
    page.locator('#mission').select_option(str(found['mission'])) if missions > 1 else None
    normal = page.evaluate('viewer.normalSpawns()')
    page.evaluate('viewer.setNormalSpawns(true)')       # (the Normal button's Spawn points and objectives)
    page.evaluate('o => viewer.setPickedMission({ stream: o.stream, actor: o.actor })', found)
    assert page.evaluate('viewer.missionGizmo().enabled') and page.locator('#spawnPanel').is_visible()
    at = page.evaluate('viewer.missionGizmo().at')
    assert page.evaluate('o => viewer.moveMissionGroup(o.stream, o.actor, [96, 0, 0])', found)
    moved = page.evaluate("viewer.editState().overrides.filter(o => o.target.level === 'stream')")
    assert len(moved) == found['parts'] and all(o['target']['package'] == found['stream'] for o in moved), moved
    assert abs(page.evaluate('viewer.missionGizmo().at')[0] - (at[0] + 96)) < 1e-3
    assert 'mission object' in page.locator('#editCount').inner_text()
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.missionMoves().length') == 0 and page.evaluate('viewer.changes().total') == before
    page.evaluate('viewer.setPickedMission(null)')
    page.evaluate('on => viewer.setNormalSpawns(on)', normal)
    if missions > 1: page.locator('#mission').select_option('0')


def check_spawns_view(page):
    """The Spawns view and the Normal button's switch (editor spawns implementation plan, SP3): the view entered with
    the switch off picks a pod through the walls by a click, never a piece; back in Normal with the switch on a click
    picks a marker ahead of the piece behind it; with the switch off no marker picks and no gizmo is left. On a map
    with a council bomb record: one marker for the bomb and one for each power node, none on another record and
    nothing left picked; the bomb and a node moved apart and undone, the bomb's group with its helper."""
    if not page.evaluate('viewer.data.scope === "map" && !viewer.data.preview && Array.isArray(viewer.data.spawns)'):
        return skip('spawns', 'the Spawns view: needs a map (not a preview) of an export with spawn points', whole=True)
    normal = page.evaluate('viewer.normalSpawns()')
    page.evaluate('viewer.setNormalSpawns(false); viewer.select(null)')
    pod = page.evaluate("(viewer.spawns().find(s => s.kind === 'pod' && s.layer === 'base') ?? null)")
    if pod:
        page.evaluate('k => { const s = viewer.spawns().find(x => x.key === k); viewer.showSpawn(s.actor, null); viewer.pickSpawn(null); viewer.setNormalSpawns(false); }', pod['key'])
        page.wait_for_timeout(200)      # (a frame drawn where showSpawn put the camera, before the screen point)
        pod = page.evaluate('k => viewer.spawns().find(x => x.key === k)', pod['key'])
        x, y = pod['screen']
        page.evaluate('document.activeElement && document.activeElement.blur()')
        page.keyboard.press('Shift+U')
        assert page.evaluate('viewer.spawnsOn()') and page.locator('#editSpawns').get_attribute('aria-pressed') == 'true'
        page.mouse.click(x, y)
        assert page.evaluate('viewer.pickedSpawn()') == pod['key'] and page.evaluate('viewer.gizmo.active') is None
        assert page.locator('#spawnPanel').is_visible() and page.locator('#spawnTitle').text_content().startswith('Pod')
        assert page.locator('#spawnOverview').is_visible()
        if not page.locator('#spawnInfo').is_visible():
            page.locator('#spawnPanel [data-fold=spawnabout] summary').click()
        assert 'In the game' in page.locator('#spawnInfo').inner_text()
        page.keyboard.press('Shift+N')
        assert not page.evaluate('viewer.spawnsOn()') and not page.evaluate('viewer.spawnLayer.visible')
        assert page.locator('#spawnPanel').is_hidden()
        page.evaluate('viewer.setNormalSpawns(true)')
        assert page.evaluate('viewer.spawnLayer.visible') and page.locator('#normalSpawns').is_checked()
        page.mouse.click(x, y)
        assert page.evaluate('viewer.pickedSpawn()') == pod['key'] and page.evaluate('viewer.gizmo.active') is None
        page.evaluate('viewer.setNormalSpawns(false)')
        assert page.evaluate('viewer.pickedSpawn()') is None and not page.evaluate('viewer.missionGizmo().enabled')
        page.mouse.click(x, y)
        assert page.evaluate('viewer.pickedSpawn()') is None
        page.evaluate('viewer.select(null)')
    bomb_record = page.evaluate("viewer.headerMissions().find(m => m.label === 'Council bomb')?.value ?? null")
    if bomb_record is None:
        page.evaluate('on => viewer.setNormalSpawns(on)', normal)
        return
    page.evaluate('viewer.setSpawnsShown(true)')
    page.locator('#mission').select_option(bomb_record)
    marked = page.evaluate("viewer.spawns().filter(s => s.marked && ['bomb', 'powerNode'].includes(s.kind)).map(s => s.kind)")
    assert sorted(marked) == ['bomb'] + ['powerNode'] * 8, marked
    bomb = page.evaluate("viewer.spawns().find(s => s.kind === 'bomb')")
    node = page.evaluate("viewer.spawns().find(s => s.kind === 'powerNode')")
    page.evaluate('k => viewer.pickSpawn(k)', bomb['key'])
    assert page.evaluate('viewer.missionGizmo().enabled')
    before = page.evaluate('viewer.changes().total')
    assert page.evaluate('b => viewer.moveMissionGroup(b.stream, b.actor, [288, 0, 0])', bomb)
    moved = page.evaluate("viewer.editState().overrides.filter(o => o.target.level === 'stream').map(o => o.target.actor.split('.').pop())")
    assert len(moved) == 11 and 'PointInSpace_0' in moved, moved
    assert page.evaluate('n => viewer.moveMissionGroup(n.stream, n.actor, [0, 96, 0])', node)
    assert page.evaluate("viewer.editState().overrides.filter(o => o.target.level === 'stream').length") == 16
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('Control+z')
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.missionMoves().length') == 0 and page.evaluate('viewer.changes().total') == before
    # a project from before export 33 moved the bomb without its helper: opening it adds the helper's move
    page.evaluate('b => viewer.moveMissionGroup(b.stream, b.actor, [288, 0, 0])', bomb)
    fixed = page.evaluate("""() => { const all = viewer.missionMoves(); viewer.gizmo.undo();
      const without = new Map(all.filter(m => !m.actor.endsWith('PointInSpace_0')).map(m => [`${m.stream}|${m.actor}`, m]));
      const fix = viewer.bombHelperFix(without); return fix ? [...fix.values()].map(m => m.actor.split('.').pop()) : null; }""")
    assert fixed and len(fixed) == 11 and 'PointInSpace_0' in fixed, fixed
    abduction = page.evaluate("viewer.headerMissions().find(m => m.label === 'Abduction')?.value ?? null")
    if abduction is not None:
        page.evaluate('k => viewer.pickSpawn(k)', bomb['key'])
        page.locator('#mission').select_option(abduction)
        assert not page.evaluate("viewer.spawns().some(s => s.marked && ['bomb', 'powerNode'].includes(s.kind))")
        assert page.evaluate('viewer.pickedSpawn()') is None and not page.evaluate('viewer.missionGizmo().enabled')
    page.evaluate('viewer.setSpawnsShown(false)')
    page.locator('#mission').select_option('0')
    page.evaluate('on => viewer.setNormalSpawns(on)', normal)


def check_spawn_edits(page):
    """The spawn edits where the spawn family builds (editor spawns implementation plan, SP6 to SP8, and the Add
    panel's spawn points): every marker in a halo, the picked one's larger; a base pod moved a tile, turned a quarter
    by ] and given a value, an undo step each; Ctrl+D copies a plain pod a tile east, picked, and Delete takes the copy
    away; Delete deletes a base Meld point; the Add panel's entries, Escape cancelling a placing, and a pod placed by a
    click, whole tiles from its template; the drop-in rule's box ticked and undone; all of it undone back to as the
    map was."""
    if not page.evaluate('viewer.data.scope === "map" && !viewer.data.preview && Array.isArray(viewer.data.spawns)'):
        return skip('spawns', 'spawn edits: needs a map (not a preview) of an export with spawn points', whole=True)
    entries = page.evaluate('viewer.spawnAddEntries().map(e => e.name)')
    if not entries: return skip('spawns', 'spawn edits: the spawn family doesn\'t build on this server', whole=True)
    # (a map with a data recovery or covert extraction offers its Radar array too: browser_exalt.py)
    assert set(entries) <= {'Pod', 'Meld point', 'No-spawn volume', 'Radar array'} and 'No-spawn volume' in entries, entries
    # a map with no no-spawn volume of its own (Act1_IntroLevel) offers a fresh one, which has no actor: the Add panel
    # opened on it threw before (18 November 2026)
    fresh = page.evaluate('''() => { const kept = viewer.data.spawns;
        viewer.data.spawns = kept.filter(o => o.kind !== 'noSpawn');
        try { return viewer.spawnAddEntries().find(e => e.spawnAdd === 'noSpawn')?.pkg ?? null; } finally { viewer.data.spawns = kept; } }''')
    assert fresh == "made from one of the map's volumes", fresh
    normal = page.evaluate('viewer.normalSpawns()')
    before = page.evaluate('viewer.changes().total')
    page.evaluate('viewer.select(null); viewer.pickSpawn(null); viewer.setSpawnsShown(true)')
    page.evaluate('document.activeElement && document.activeElement.blur()')
    spawns = lambda: page.evaluate('viewer.spawns()')
    moves = lambda: page.evaluate('viewer.missionMoves()')
    halo = lambda key: page.evaluate('k => viewer.spawnLayer.children.find(m => m.userData.spawn === k)?.userData.halo?.scale.x ?? null', key)
    undo = lambda n=1: [page.keyboard.press('Control+z') for _ in range(n)]
    shown = page.evaluate('viewer.spawnLayer.children.filter(m => m.userData.spawn).map(m => m.userData.halo ? m.userData.halo.scale.x : null)')
    assert shown and all(s == 2.6 for s in shown), shown
    # multiplayer teams' starts get no marker; a no-spawn volume is drawn with its box
    mp = page.evaluate("(viewer.data.spawns ?? []).filter(o => o.kind === 'point' && [8, 9].includes(o.unitType)).map(o => o.actor)")
    assert not any(s['marked'] for s in spawns() if s['actor'] in mp)
    assert page.evaluate("viewer.spawnLayer.children.filter(m => m.userData.spawnBox).length") == \
        sum(1 for s in spawns() if s['kind'] == 'noSpawn' and s['marked'])
    # a plain pod: one Ctrl+D copies (a pod with a flag, a forced type or links isn't copied)
    pods = [s for s in spawns() if s['kind'] == 'pod' and s['layer'] == 'base']
    pod = copy = None
    for p in pods:
        page.evaluate('k => viewer.pickSpawn(k)', p['key'])
        page.keyboard.press('Control+d')
        if page.evaluate('viewer.pickedSpawn()') != p['key']:
            pod, copy = p, page.evaluate('viewer.pickedSpawn()')
            break
    if pod:
        c = next(s for s in spawns() if s['key'] == copy)
        assert c['layer'] == 'copy' and abs(c['at'][0] - pod['at'][0] - 96) < 1e-3 and abs(c['at'][1] - pod['at'][1]) < 1e-3, c
        assert halo(copy) > 2.6 and halo(pod['key']) == 2.6
        page.keyboard.press('Delete')
        assert not any(s['key'] == copy for s in spawns()) and not moves()
        # the pod moved a tile and given a value: two undo steps; a pod has no turn (its facing aims nothing), so
        # neither its panel nor ] turns it
        page.evaluate('k => viewer.pickSpawn(k)', pod['key'])
        assert page.evaluate('viewer.spawnEditShown()')
        assert page.locator('#spawnEdit button', has_text='Turn').count() == 0
        assert page.evaluate('p => viewer.moveMissionGroup(null, p.actor, [96, 0, 0])', pod)
        at = next(s for s in spawns() if s['key'] == pod['key'])['at']
        assert abs(at[0] - pod['at'][0] - 96) < 1e-3, at
        yaw = lambda: next(m for m in moves() if m['stream'] is None and m['actor'] == pod['actor'])['rotation'][1]
        was = yaw()
        page.keyboard.press(']')
        assert yaw() == was, (was, yaw())
        assert page.evaluate("a => viewer.editBaseSpawn(a, { spawn: { commander: true } }) || viewer.editBaseSpawn(a, { spawn: { commander: false } })", pod['actor'])
        assert page.evaluate('viewer.changes().total') > before
        undo(2)
        assert not moves(), moves()
    meld = next((s for s in spawns() if s['kind'] == 'meld' and s['layer'] == 'base'), None)
    if meld:
        page.evaluate('k => viewer.pickSpawn(k)', meld['key'])
        page.keyboard.press('Delete')
        assert [m.get('deleted') for m in moves() if m['actor'] == meld['actor']] == [True], moves()
        # (a deleted point shows only with the flyout's Deleted points switch)
        assert not next(s for s in spawns() if s['key'] == meld['key'])['marked']
        page.evaluate("viewer.setSpawnFilter('deleted', true)")
        assert next(s for s in spawns() if s['key'] == meld['key'])['marked']
        page.evaluate("viewer.setSpawnFilter('deleted', false)")
        undo()
        assert not moves()
    # a no-spawn volume: picked by a click inside its box, away from its marker (as the Buildings view picks a box), and
    # in the normal view by its box's edge; with tile snap, its east side's handle dragged two tiles out (whole tiles,
    # one undo step), its arrows moving it a tile and a level, Ctrl+D copying it a tile east with its size, its
    # civilians tick off, four undo steps; with snap off its handle goes smoothly (the game reads a volume as it stands)
    snap0 = page.evaluate('viewer.gizmo.snap')
    vol = next((s for s in spawns() if s['kind'] == 'noSpawn' and s['layer'] == 'base'), None)
    if vol:
        b0 = vol['box']
        page.evaluate('a => viewer.showSpawn(a, null)', vol['actor'])
        page.evaluate("document.activeElement && document.activeElement.blur(); viewer.setNormalSpawns(false); viewer.setSpawnsShown(true)")
        page.evaluate('viewer.pickSpawn(null)')
        page.evaluate('''b => { const c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2]]; viewer.controls.target.set(c[0], c[2], c[1]);
            viewer.camera.position.set(c[0] + 500, c[2] + 900, c[1] + 900); viewer.camera.lookAt(c[0], c[2], c[1]); viewer.controls.update(); }''', b0)
        page.wait_for_timeout(300)      # (a frame drawn from where the camera was put: screenOf reads its matrices)
        # (a point inside the box whose screen point is clear of the box's twelve edges by 20 pixels and of every marker)
        inside = page.evaluate('''b => {
            const s = p => viewer.screenOf(p), at = (f, k) => b[k] + (b[k + 3] - b[k]) * f, corner = c => s(c.map((u, k) => b[k + u * 3]));
            const edges = [];
            for (let axis = 0; axis < 3; axis++) for (const u of [0, 1]) for (const v of [0, 1]) {
              const lo = [0, 0, 0], [p, q] = [0, 1, 2].filter(k => k !== axis); lo[p] = u; lo[q] = v;
              const hi = [...lo]; hi[axis] = 1; edges.push([corner(lo), corner(hi)]);
            }
            const away = (x, y) => Math.min(...edges.map(([a, c]) => { const dx = c[0] - a[0], dy = c[1] - a[1], l = dx * dx + dy * dy;
              const t = l ? Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / l)) : 0; return Math.hypot(a[0] + t * dx - x, a[1] + t * dy - y); }));
            for (const fx of [0.15, 0.3, 0.7, 0.85]) for (const fy of [0.25, 0.5, 0.75]) for (const fz of [0.8, 0.5, 0.2]) {
              const p = s([at(fx, 0), at(fy, 1), at(fz, 2)]);
              if (p && away(...p) > 20 && !viewer.spawnPicksAt(...p).markers.length) return p;
            }
            return null; }''', b0)
        assert inside, 'no point inside the volume clear of its edges and the markers'
        picks = page.evaluate('([x, y]) => viewer.spawnPicksAt(x, y)', inside)
        assert picks['markers'] == [] and picks['boxes'][:1] == [vol['key']], picks
        page.mouse.move(*inside); page.mouse.click(*inside)
        assert page.evaluate('viewer.pickedSpawn()') == vol['key'], page.evaluate('viewer.pickedSpawn()')
        assert not moves(), moves()
        # (the normal view: an edge picks it, a click inside its box leaves it to the pieces there)
        page.evaluate('viewer.pickSpawn(null); viewer.setSpawnsShown(false); viewer.setNormalSpawns(true)')
        page.wait_for_timeout(100)
        assert page.evaluate('([x, y]) => viewer.spawnPicksAt(x, y)', inside)['boxes'] == []
        edge = page.evaluate('p => viewer.screenOf(p)', [b0[0] + (b0[3] - b0[0]) * 0.3, b0[1], b0[5]])
        assert page.evaluate('([x, y]) => viewer.spawnPicksAt(x, y)', edge)['boxes'][:1] == [vol['key']]
        page.mouse.move(*edge); page.mouse.click(*edge)
        assert page.evaluate('viewer.pickedSpawn()') == vol['key'], page.evaluate('viewer.pickedSpawn()')
        page.evaluate("viewer.pickSpawn(null); viewer.setNormalSpawns(false); viewer.setSpawnsShown(true); viewer.setSnapMode('tile')")
        page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
        page.wait_for_timeout(100)      # (a frame drawn, before the handles' screen points)
        handles = page.evaluate('viewer.spawnVolumeHandles()')
        assert handles and sorted(handles) == ['x0', 'x1', 'y0', 'y1', 'z0', 'z1'], handles
        mid = [(b0[1] + b0[4]) / 2, (b0[2] + b0[5]) / 2]

        def drag_east(units):
            # the east side's handle dragged `units` along x on the screen (the press takes the handle under its own point
            # and the release keeps the box, in their listeners, which the mouse calls wait for)
            h = page.evaluate('viewer.spawnVolumeHandles()')['x1']
            a = page.evaluate('p => viewer.screenOf(p)', [b0[3], *mid])
            b = page.evaluate('p => viewer.screenOf(p)', [b0[3] + units, *mid])
            page.mouse.move(*h)
            page.mouse.down(); page.mouse.move(h[0] + b[0] - a[0], h[1] + b[1] - a[1], steps=12); page.mouse.up()
            return next(s for s in spawns() if s['key'] == vol['key'])['box']
        now = drag_east(192)
        # (an edited box is kept to a thousandth of a unit: the map's -863.9998 is -864)
        assert all(abs(now[k] - b0[k] - (192 if k == 3 else 0)) < 1e-2 for k in range(6)), (b0, now)
        assert [m['box'] for m in moves() if m['actor'] == vol['actor']] == [now], moves()
        assert page.evaluate('v => viewer.moveMissionGroup(null, v.actor, [0, 96, 64])', vol)
        moved = next(s for s in spawns() if s['key'] == vol['key'])['box']
        assert moved == [now[0], now[1] + 96, now[2] + 64, now[3], now[4] + 96, now[5] + 64], moved
        page.keyboard.press('Control+d')
        c = next(s for s in spawns() if s['key'] == page.evaluate('viewer.pickedSpawn()'))
        assert c['layer'] == 'copy' and c['box'] == [moved[0] + 96, moved[1], moved[2], moved[3] + 96, moved[4], moved[5]], c
        assert page.evaluate("a => viewer.editBaseSpawn(a, { spawn: { civilians: false } })", vol['actor'])
        assert [m['spawn'] for m in moves() if m['actor'] == vol['actor']] == [{'civilians': False}]
        undo(4)
        assert not moves(), moves()
        # snap off: about 140 units' drag (the screen's step is worked out at the face, the handle stands out past it) is
        # that, off the steps of 24 and the tiles (tile snap would give 96, fine 144)
        page.evaluate("viewer.setSnapMode('off')")
        page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
        page.wait_for_timeout(100)
        now = drag_east(140)
        out = now[3] - b0[3]
        assert 120 < out < 160 and min(out % 24, 24 - out % 24) > 0.01 and all(abs(now[k] - b0[k]) < 1e-2 for k in (0, 1, 2, 4, 5)), (b0, now)
        undo()
        assert not moves(), moves()
    # the Add panel's No-spawn volume: with tile snap placed over whole tiles round the click; with snap off its
    # template's size as it is, round the click
    page.evaluate("viewer.pickSpawn(null); viewer.setSnapMode('tile')")
    page.evaluate("viewer.startSpawnPlacing('noSpawn')")
    cx, cy = page.evaluate("(() => { const r = viewer.renderer.domElement.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    page.mouse.click(cx, cy)
    made = [m for m in moves() if m.get('copy')]
    assert len(made) == 1 and made[0]['copy']['kind'] == 'noSpawn', moves()
    origin = page.evaluate('viewer.data.tileGrid.origin')
    assert all(abs((made[0]['box'][k] - origin[k % 3]) / 96 - round((made[0]['box'][k] - origin[k % 3]) / 96)) < 1e-3 for k in (0, 1, 3, 4)), made
    undo()
    assert not moves()
    if vol:
        page.evaluate("viewer.pickSpawn(null); viewer.setSnapMode('off')")
        page.evaluate("viewer.startSpawnPlacing('noSpawn')")
        page.mouse.click(cx + 7, cy + 5)
        made = [m for m in moves() if m.get('copy')]
        size = lambda b: [round(b[k + 3] - b[k], 3) for k in range(3)]
        assert len(made) == 1 and size(made[0]['box']) == size(page.evaluate(
            "a => { const o = viewer.data.spawns.find(r => r.actor === a); return [...o.box.min, ...o.box.max]; }", made[0]['copy']['from'])), made
        undo()
        assert not moves()
    page.evaluate('s => viewer.setSnapMode(s)', snap0)
    # the Add panel's spawn points: Escape cancels a placing; a click places a copy of the kind's template (a map with
    # no plain pod and no Meld point, as Act1_IntroLevel, has nothing more to place)
    if 'Pod' not in entries and 'Meld point' not in entries: return skip('spawns', 'the Add panel\'s spawn points: the map has no plain pod or Meld point to copy')
    kind = 'pod' if 'Pod' in entries else 'meld'
    page.evaluate('k => viewer.startSpawnPlacing(k)', kind)
    assert page.evaluate('viewer.spawnPlacing()') == kind
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.spawnPlacing()') is None and not moves()
    page.evaluate('viewer.pickSpawn(null)')     # no picked point's arrows under the click
    page.evaluate('k => viewer.startSpawnPlacing(k)', kind)
    # the middle of the 3D view, where the camera looks at the map
    x, y = page.evaluate("(() => { const r = viewer.renderer.domElement.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    assert page.evaluate('([x, y]) => document.elementFromPoint(x, y) === viewer.renderer.domElement', [x, y])
    page.mouse.click(x, y)
    assert page.evaluate('viewer.spawnPlacing()') is None
    added = [m for m in moves() if m.get('copy')]
    assert len(added) == 1, moves()
    template = next(o for o in page.evaluate('viewer.data.spawns') if o['actor'] == added[0]['copy']['from'])
    steps = [(added[0]['location'][i] - template['location'][i]) / 96 for i in (0, 1)]
    assert all(abs(s - round(s)) < 1e-3 for s in steps), (added[0]['location'], template['location'])
    assert page.evaluate('viewer.pickedSpawn()') == next(s['key'] for s in spawns() if s['layer'] == 'copy')
    undo()
    assert not moves()
    # the drop-in rule's box (where the install has Long War's drop-in mutator)
    box = page.locator('#dropInsPlaced')
    if not box.is_disabled() and not box.is_checked():
        page.evaluate("() => { const b = document.getElementById('dropInsPlaced'); b.checked = true; b.dispatchEvent(new Event('change')); }")
        assert page.evaluate('viewer.projectSpawnRules()') == {'dropIns': 'placed'}
        page.evaluate('document.activeElement && document.activeElement.blur()')
        undo()
        assert page.evaluate('viewer.projectSpawnRules()') is None and not box.is_checked()
    assert page.evaluate('viewer.changes().total') == before
    page.evaluate('viewer.pickSpawn(null); viewer.setSpawnsShown(false)')
    page.evaluate('on => viewer.setNormalSpawns(on)', normal)
