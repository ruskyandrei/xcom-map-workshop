"""Clear map and map settings checks for browser_smoke.py."""
import math

from browser_common import CAMERA, EXPECTED, settled, skip, library_filters
from browser_atmosphere import check_fog_and_colour


# the parts a clear marks in the project (web/clear_parts.js CLEAR_PARTS)
CLEAR_PARTS = ('pieces', 'lights', 'effects', 'triggers', 'patches')
# the Long War patch levels the map's missions stream (export 13's streams of kind lwr), each once
PATCH_LEVELS = """[...new Set((viewer.data.missions ?? []).flatMap(m => m.streams ?? []))]
                  .filter(s => viewer.data.streams?.[s]?.kind === 'lwr')"""


def drag_grid(page, axis, pixels):
    at = page.evaluate('a => viewer.gridHandleAt(a)', axis)
    p0 = page.evaluate('p => viewer.screenOf(p)', at)
    p1 = page.evaluate('p => viewer.screenOf(p)', [at[k] + (100 if k == axis else 0) for k in range(3)])
    n = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); d = [(p1[0] - p0[0]) / n, (p1[1] - p0[1]) / n]
    # (the press takes the handle under its own point and the release sets the size, in their listeners, which
    # the mouse calls wait for)
    page.mouse.move(*p0)
    page.mouse.down(); page.mouse.move(p0[0] + d[0] * pixels, p0[1] + d[1] * pixels, steps=12); page.mouse.up()
    return page.evaluate('viewer.gridTool().dims')


def open_grid(page):
    page.evaluate("""() => { const b = viewer.data.playableBounds, c = [0, 1, 2].map(k => (b.min[k] + b.max[k]) / 2),
                             s = Math.max(b.max[0] - b.min[0], b.max[2] - b.min[2]);
                             viewer.camera.position.set(c[0] + s * 0.55, s * 0.95, c[2] - s * 0.75); viewer.controls.target.set(c[0], 0, c[2]); viewer.controls.update(); }""")
    settled(page, CAMERA)
    page.locator('#viewsButton').hover(); page.locator('#editGrid').click(); page.mouse.move(5, 300)


def check_zone_placement(page, original):
    """With Tile snap, both Add and Paste centre the six dots on the game's tile grid."""
    snap = page.evaluate('viewer.gizmo.snap')
    page.evaluate("viewer.setSnapMode('tile')")
    page.evaluate('document.activeElement?.blur()')
    page.keyboard.press('p')
    page.wait_for_selector('#library:not([hidden])')
    if page.locator('#libMap').is_hidden(): page.locator('#libScope button[data-value="map"]').click()
    library_filters(page)
    page.locator('#libKind').select_option('landing')
    entry = page.locator('#libList .libitem[data-id="zone-new"]')
    assert entry.count() == 1 and 'Landing zone' in entry.inner_text()
    entry.click()
    grid = page.evaluate('viewer.data.tileGrid')
    corner = grid.get('tiles') or [v - 1 for v in grid['origin']]
    for n in (1, 2):
        if n == 2:
            page.evaluate('document.activeElement?.blur()')
            page.keyboard.press('Control+c')
            assert page.evaluate("viewer.clipboard()?.thing === 'zone'")
            # The old zone's arrows cross the next tile. Paste takes the click, Escape restores the arrows.
            page.keyboard.press('Control+v')
            assert not page.evaluate('viewer.zoneGizmo().enabled')
            page.keyboard.press('Escape')
            assert page.evaluate('viewer.zoneGizmo().enabled')
            page.keyboard.press('Control+v')
        # Click off centre on two different tiles near the middle of the cleared map.
        x, y = [corner[k] + (grid['dimensions'][k] // 2 + 0.5) * 96 for k in (0, 1)]
        x += (n - 1) * 3 * 96
        spot = page.evaluate('p => viewer.screenOf(p)', [x + 14, y - 10, original['location'][2] - 64])
        page.mouse.click(*spot)
        zones = page.evaluate('viewer.zones()')
        assert len(zones) == n + 1 and zones[0]['location'] == original['location'], (zones, page.evaluate('viewer.zoneGizmo()'))
        assert page.evaluate('viewer.zoneGizmo().enabled')
        assert math.dist(zones[-1]['location'][:2], [x, y]) < 0.001, (zones[-1], x, y)
        dots = page.evaluate("""() => viewer.landingLayer.children.find(g => g.userData.zoneId === viewer.pickedZone())
            .children.filter(o => o.userData.zoneMark).map(o => [o.position.x, o.position.z])""")
        assert len(dots) == 6 and all(abs((p[k] - corner[k]) % 96 - 48) < 0.001 for p in dots for k in (0, 1)), dots
    for remaining in (2, 1):
        page.keyboard.press('Control+z')
        assert len(page.evaluate('viewer.zones()')) == remaining
    page.locator('#libKind').select_option('all')
    page.keyboard.press('p')
    page.evaluate('s => viewer.setSnapMode(s)', snap)


def check_clear_map(page):
    """Clear map, the ground grid and the landing zones (private/plans/done/clear-map-plan.md, C2 to C4), on an export
    22 map: the dialog's parts and counts (the clear-by-parts plan, section 3); a clear at a smaller size as one undo step
    (the pieces deleted but the landing's, the grid, the ground grid over every tile); a landing zone turned, copied,
    deleted and undone; the clear undone and redone; each part alone and two clears over each other. Nothing is
    saved."""
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && viewer.data.exporterVersion >= 22"):
        return skip('clear-map', 'needs a map (not a preview) of export 22 or later', whole=True)
    # (a piece a check before left selected, typed-pose's, stays selected: the Map grid's panel opens beside its panel,
    # and its Done is clicked below)
    page.wait_for_function("viewer.zones().length > 0 || viewer.landingLines().lines.length === 0", timeout=10000)
    plan = page.evaluate('viewer.clearPlan()')
    # the landing's pieces the clear keeps: its frame and grounded Skyranger, none on a landing with no frame (the
    # tutorial's: its Skyranger a loose piece)
    framed = page.evaluate("(viewer.data.landings ?? []).some(l => l.actors.some(a => a.role === 'frame'))")
    assert plan['pieces'] > 0 and plan['landing'] >= (1 if framed else 0), plan
    dims = page.evaluate('[...viewer.data.tileGrid.dimensions]')
    bare = page.evaluate('viewer.groundGrid().bare')
    assert bare < dims[0] * dims[1], (bare, dims)       # a map as it is: the grid over holes only
    # the rail's Map grid on the map as it is: handles on the far X and Y sides and the top; a drag out grows the grid by
    # whole tiles or levels, one undo step; a drag in can't make it smaller or lower than the map's own
    open_grid(page)
    g = page.evaluate('viewer.gridTool()')
    assert g['on'] and g['handles'] == [0, 1, 2] and page.locator('#gridPanel').is_visible(), g
    grown = drag_grid(page, 0, 140)
    assert grown[0] > dims[0] and grown[1:] == dims[1:], (grown, dims)
    assert page.evaluate('viewer.stage()') == dict(grid=grown[:2])
    # a change like any other: counted, and said in the header
    assert page.evaluate('viewer.changes()')['grid'] == 1 and page.evaluate('viewer.changes().total') >= 1
    assert ('grid %d × %d' % (grown[0], grown[1])) in page.locator('#editCount').inner_text()
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.changes()')['grid'] == 0
    assert page.evaluate('viewer.gridTool().dims') == dims and page.evaluate('viewer.stage()') is None
    assert drag_grid(page, 1, -140) == dims and page.evaluate('viewer.stage()') is None     # never under the map's own
    # higher as it is (13 November): levels by the top handle, the panel saying the Build adds cursor storeys
    if dims[2] < 18:
        higher = drag_grid(page, 2, 120)
        assert higher[2] > dims[2] and higher[:2] == dims[:2], (higher, dims)
        assert page.evaluate('viewer.stage()') == dict(grid=higher), page.evaluate('viewer.stage()')
        assert 'storeys the Build adds' in page.locator('#gridNotes').inner_text()
        assert ('crash before the first turn' in page.locator('#gridNotes').inner_text()) == (higher[2] >= 21 or math.prod(higher) >= 144_480)
        page.keyboard.press('Control+z')
        assert page.evaluate('viewer.gridTool().dims') == dims and page.evaluate('viewer.stage()') is None
        assert drag_grid(page, 2, -120) == dims and page.evaluate('viewer.stage()') is None
    page.locator('#gridDone').click()
    assert not page.evaluate('viewer.gridTool()')['on'] and page.locator('#gridPanel').is_hidden()
    # the dialog (the clear-by-parts plan, section 3: design A): a tick for each part with a short count, every part
    # ticked on a map with nothing cleared, the button saying it clears the map (23 November 2026: a short
    # count, no breakdown; no size: a clear keeps the grid)
    page.evaluate("document.getElementById('projectClear').click()")
    text = page.locator('#clearMap').inner_text()
    rows = page.evaluate("""[...document.querySelectorAll('#clearMapParts .check')].map(r => ({ part: r.dataset.part,
        ticked: r.querySelector('input').checked, open: !r.querySelector('input').disabled, words: r.querySelector('.tickval').textContent }))""")
    assert [r['part'] for r in rows] == ['pieces', 'lights', 'effects', 'spawns', 'zones', 'triggers', 'patches'], rows
    assert all(r['ticked'] == r['open'] for r in rows), rows
    assert rows[0]['words'] == ('%d piece%s' % (plan['pieces'], '' if plan['pieces'] == 1 else 's')), rows[0]
    assert page.locator('#clearMapOk').inner_text() == 'Clear map'
    assert 'SeqAct_' not in text and page.locator('#clearMap input[type=number]').count() == 0, text
    # the map's ambient sounds go with the effects, but the landing's (18 November 2026)
    sounds = page.evaluate("[...viewer.effectRoots.values()].map(r => r.userData.source).filter(o => o.kind === 'sound' && !o.landingActor && !o.stream && !o.added).length")
    if sounds:
        assert ('%d sound' % sounds) in rows[2]['words'], rows[2]
    # the triggers' row counts them from the export (39; its voice lines, 51), and has nothing to take on a map with none
    counts = page.evaluate('viewer.data.triggerCounts ?? null')
    if counts and not counts['volumes'] + counts['sight'] + counts.get('talk', 0):
        assert rows[5]['words'] == 'none' and not rows[5]['open'], rows[5]
    elif counts:
        assert rows[5]['open'] and any(w in rows[5]['words'] for w in ('trigger', 'sight point', 'voice line')), rows[5]
        if counts.get('talk'):
            assert ('%d voice line' % counts['talk']) in rows[5]['words'], rows[5]
    # Long War's patch levels (KB-39): counted on a map an LWR install patches, none on plain Enemy Within
    levels = page.evaluate(PATCH_LEVELS)
    if levels:
        assert rows[6]['open'] and rows[6]['words'].startswith('%d level' % len(levels)), (rows[6], levels)
    else:
        assert rows[6]['words'] == 'none' and not rows[6]['open'], rows[6]
    # unticked, a part's leftovers that may surprise are said, and the button counts the parts
    tick = lambda part, on: page.locator('#clearMapParts [data-part="%s"] input' % part).set_checked(on)  # noqa: E731
    open_parts = [r['part'] for r in rows if r['open']]
    for part in ('lights', 'effects'):
        if part in open_parts:
            tick(part, False)
    notes = page.locator('#clearMapPlan').inner_text()
    if 'lights' in open_parts and rows[1]['words'] != 'none':
        assert "The map's lights stay where they are" in notes, notes
    if 'effects' in open_parts and rows[2]['words'] != 'none':
        assert 'smoke, fire and sounds stay' in notes, notes
    assert page.locator('#clearMapOk').inner_text() == 'Clear %d parts' % (len(open_parts) - 2)
    # the lights alone: the pieces keep their baked light, and nothing asks what the map is for
    for r in rows:
        if r['open']:
            tick(r['part'], r['part'] == 'lights')
    assert page.locator('#clearMapOk').inner_text() == 'Clear 1 part'
    assert 'keep the light baked into them' in page.locator('#clearMapPlan').inner_text()
    assert page.locator('#clearMapMissions').is_hidden()
    for r in rows:
        tick(r['part'], False) if r['open'] else None
    assert page.locator('#clearMapOk').is_disabled()
    page.keyboard.press('Escape')
    page.evaluate("document.getElementById('projectClear').click()")
    assert all(page.locator('#clearMapParts [data-part="%s"] input' % r['part']).is_checked() == r['open'] for r in rows)
    # the window at the narrow widths (UI-GUIDELINES.md section 3): no part of it past the window's sides, its rows on
    # one line each
    size = page.viewport_size
    for width in (1280, 1024, 800):
        page.set_viewport_size(dict(width=width, height=size['height']))
        box = page.locator('#clearMapForm').bounding_box()
        assert box['x'] >= 0 and box['x'] + box['width'] <= width, (width, box)
        assert page.evaluate("(() => { const f = document.getElementById('clearMapForm'); return f.scrollWidth <= f.clientWidth; })()"), width
        heights = page.evaluate("[...document.querySelectorAll('#clearMapParts .check')].map(r => r.getBoundingClientRect().height)")
        assert max(heights) < 40, (width, heights)
    page.set_viewport_size(size)
    # a window taller than the screen (a large zoom) scrolls under its buttons, which stay in view
    size = page.viewport_size
    tall = page.evaluate("document.getElementById('clearMapForm').scrollHeight")
    low = max(150, int(tall * 0.6))
    page.set_viewport_size(dict(width=1280, height=low))
    form = page.evaluate("(() => { const f = document.getElementById('clearMapForm'); f.scrollTop = 0; return [f.scrollHeight, f.clientHeight]; })()")
    assert form[0] > form[1], form
    for at in (0, 10 ** 5):
        page.evaluate("t => { document.getElementById('clearMapForm').scrollTop = t; }", at)
        box = page.locator('#clearMapOk').bounding_box()
        assert box and box['y'] >= 0 and box['y'] + box['height'] <= low, (at, box)
        assert page.evaluate("(() => { const b = document.getElementById('clearMapOk').getBoundingClientRect(); return document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2)?.id; })()") == 'clearMapOk'
    page.set_viewport_size(size)
    page.keyboard.press('Escape')
    # what the cleared map is for (mission types plan, D2): the dialog says it asks; a clear from the dialog asks "What
    # is this map for?", the header's abduction or terror ticked (else an abduction); OK sets the missions, one undo
    # step apart from the clear; undone, the clear takes them back to the base map's
    page.evaluate("document.getElementById('projectClear').click()")
    assert 'Choose missions' in page.locator('#clearMapMissions').inner_text()
    page.locator('#clearMapOk').click()
    page.wait_for_selector('#missionsDialog', state='visible', timeout=60000)
    assert page.locator('#missionsTitle').inner_text() == 'What is this map for?'
    default = page.evaluate('viewer.missions()')
    assert len(default) == 1 and (default[0].get('record') is not None or default[0].get('kind') == 'Abduction'), default
    rows = page.locator('#missionsDialog .missionrowwrap')
    assert rows.count() >= len(page.evaluate('viewer.data.missions ?? []')) + 1
    terror = page.locator('#missionsDialog .missionrowwrap', has_text='Terror (added)')
    if terror.count():
        terror.locator('input').check()
        page.locator('#missionsOk').click()
        assert page.evaluate('viewer.missions()') == default + [dict(kind='TerrorSite')]
        assert page.evaluate("[...document.querySelectorAll('#mission option')].map(o => o.value)")[-1] == 'kind:TerrorSite'
        page.keyboard.press('Control+z')
    else:
        page.locator('#missionsCancel').click()
    assert page.evaluate('viewer.missions()') == default and page.evaluate('viewer.cleared()')
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.missions()') is None and not page.evaluate('viewer.cleared()')
    before_zones = page.evaluate('viewer.zones()')
    assert page.locator('#clearMap').is_hidden()
    small = [max(1, dims[0] - 12), max(1, dims[1] - 9), max(1, dims[2] - 4)]
    # the project's added effects go with a clear as its added pieces do, and a map effect it moved is deleted as a
    # moved piece is (23 November 2026: a clear left a boat's 35 added effects standing)
    fx = page.evaluate("""() => [...viewer.effectRoots.values()].map(r => r.userData.source)
                            .filter(o => o.kind === 'effect' && !o.added && !o.stream && !o.landingActor && !o.carriedBy).slice(0, 2)
                            .map(o => ({ actor: o.actor, location: o.location, rotation: o.rotation, id: o.id }))""")
    if len(fx) == 2:
        seeded = page.evaluate("""fx => { const s = viewer.editState(), pkg = viewer.data.name;
            s.added = [...s.added, { id: 'c1ea0000-0000-4000-8000-000000000001', actor: fx[0].actor + '_copy901', kind: 'effect',
                                     from: { package: pkg, level: 'base', actor: fx[0].actor },
                                     location: [fx[0].location[0] + 96, fx[0].location[1], fx[0].location[2]], rotation: fx[0].rotation }];
            s.overrides = [...s.overrides, { target: { package: pkg, level: 'base', actor: fx[1].actor },
                                             location: [fx[1].location[0] + 96, fx[1].location[1], fx[1].location[2]], rotation: fx[1].rotation }];
            return viewer.applyState(s).then(() => fx[0].actor + '_copy901'); }""", fx)
        copied = "a => [...viewer.effectRoots.values()].some(r => r.userData.source.actor === a)"
        assert page.evaluate(copied, seeded)
        assert page.evaluate("id => viewer.effectState(id).moved", fx[1]['id'])
        assert page.evaluate('viewer.clearPlan().addedEffects') == 1 and page.evaluate('viewer.clearPlan().movedEffects') == 1
        page.evaluate('size => viewer.clearMap(size)', small)
        assert not page.evaluate(copied, seeded)
        assert page.evaluate("id => viewer.effectState(id).deleted", fx[1]['id'])
        assert not [o for o in page.evaluate('viewer.editState().added') if o.get('kind') == 'effect']
        page.keyboard.press('Control+z')
        assert page.evaluate(copied, seeded) and not page.evaluate("id => viewer.effectState(id).deleted", fx[1]['id'])
        # (the seeded edits out again: the check goes on from the map as it was)
        page.evaluate("""() => { const s = viewer.editState(); s.added = s.added.filter(o => o.kind !== 'effect' || !o.actor.endsWith('_copy901'));
                                 s.overrides = s.overrides.filter(o => !o.location || !String(o.target.actor).includes('Emitter'));
                                 return viewer.applyState(s); }""")
    page.evaluate('size => viewer.clearMap(size)', small)
    assert page.evaluate('viewer.cleared()') and page.evaluate('viewer.stage()') == dict(grid=small)
    assert page.evaluate('viewer.data.tileGrid.dimensions') == small
    assert page.evaluate('viewer.groundGrid().bare') == small[0] * small[1]
    state = page.evaluate('viewer.editState()')
    assert state['cleared'] == {k: {} for k in CLEAR_PARTS} and sum(1 for o in state['overrides'] if o.get('deleted')) >= plan['pieces'], len(state['overrides'])
    assert page.evaluate('viewer.lastClearMs()') < 1000
    # nothing of Long War's patch levels is drawn on the cleared map: their pieces, lights, effects and spawn points
    # (its build streams none of them, KB-23)
    lwr = "o => o?.stream && viewer.data.streams?.[o.stream]?.kind === 'lwr'"
    assert not [s for s in page.evaluate('viewer.spawns()') if s['layer'] == 'patch']
    assert page.evaluate(f"() => {{ const lwr = {lwr}; return [...viewer.lightRoots.values()].filter(r => r.visible && lwr(r.userData.source)).length; }}") == 0
    page.evaluate('viewer.effectMarkers()')
    assert page.evaluate(f"() => {{ const lwr = {lwr}; return [...viewer.effectRoots.values()].filter(r => r.userData.there && lwr(r.userData.source)).length; }}") == 0
    # the map's pods, Meld points and drop-in points go with it, but one something names; its no-spawn volumes stay; the
    # deleted points draw no marker (18 November 2026)
    if page.evaluate('viewer.spawnAddEntries().length'):
        recs = page.evaluate('(viewer.data.spawns ?? []).filter(o => !o.landing)')
        gone = {m['actor'] for m in page.evaluate('viewer.spawnEdits()') if m.get('deleted')}
        want = {o['actor'] for o in recs if o['kind'] in ('pod', 'meld', 'dropIn') and o.get('listed') is not False and not o.get('unread')
                and not o.get('uses') and not o.get('referencedBy')}
        assert gone == want, (gone ^ want)
        assert not any(s['marked'] for s in page.evaluate('viewer.spawns()') if s['actor'] in gone)
    # one landing zone left: the map's own first landing, used by both games
    left = page.evaluate('viewer.zones()')
    first_own = next((z for z in before_zones if z.get('ew')), before_zones[0])
    assert len(left) == 1 and left[0]['id'] == first_own['id'] and left[0].get('lwr') is not False, left
    assert left[0].get('ew') is (True if page.evaluate('viewer.ownLandingCount()') else None), left
    # the zone left is where the map has its landing (the Bar's line a unit off its frame), so nothing of the landing is
    # taken for moved; its Skyranger, hidden after the landing by default since the Skyranger place plan's stage 1, is
    # what the view hides, with its dust and sound (export 58's `skyrangers`), and no other effect or sound is left
    sky = page.evaluate("[...new Set((viewer.data.skyrangers ?? []).flatMap(s => s.actors.map(a => a.path)))]")
    assert sky and sorted(page.evaluate('viewer.movedLandingActors()')) == sorted(sky), (page.evaluate('viewer.movedLandingActors()'), sky)
    page.evaluate('viewer.effectMarkers()')
    left_fx = page.evaluate("""() => [...viewer.effectRoots.values()].filter(r => r.userData.there).map(r => r.userData.source)
                                .filter(o => !o.added && !o.stream).map(o => [o.actor, o.kind, Boolean(o.landingActor)])""")
    assert all(landing for _, _, landing in left_fx), left_fx
    # zones are picked in the Landing zones view (Shift+Z): drawn over everything, a click on one (its number badge
    # here) picks it and never a piece; in the normal view with the Normal button's Landing zones switch a click on its
    # number picks it there, the view staying, and with the switch off they are not drawn and the click goes to
    # pieces; the Lights view takes over
    badge_at = """() => { let b = null; viewer.landingLayer.traverse(o => { if (o.userData.zoneBadge) b = o; });
                          return b && viewer.screenOf([b.position.x, b.position.z, b.position.y]); }"""
    page.evaluate('viewer.pickZone(null)')
    page.evaluate('viewer.setZonesShown(false)')
    settled(page, CAMERA)
    def normal_zones(on):
        page.locator('#viewsButton').click()        # (the list pinned open: the Normal view's switches show)
        page.locator('#normalZones').set_checked(on)
        page.locator('#viewsButton').click(); page.mouse.move(5, 300)       # (and put away)
        assert page.evaluate('viewer.normalZones()') == on and page.evaluate('viewer.landingLayer.visible') == on
    normal_zones(False)
    page.mouse.click(*page.evaluate(badge_at))
    assert page.evaluate('viewer.pickedZone()') is None and not page.evaluate('viewer.zonesOn()')
    page.evaluate('viewer.select(null)')
    normal_zones(True)
    at = page.evaluate(badge_at)
    page.mouse.click(*at)
    assert page.evaluate('viewer.pickedZone()') == left[0]['id'] and not page.evaluate('viewer.zonesOn()') \
        and page.evaluate('viewer.gizmo.active') is None and page.evaluate('viewer.zoneGizmo()')['enabled'] \
        and page.locator('#landingPanel').is_visible(), (page.evaluate('viewer.pickedZone()'), at)
    # the tile grid round the picked zone: the tiles under its soldier points filled, as the game counts them from its
    # corner, on its ground's level
    soldier_tiles = page.evaluate("""() => { const g = viewer.data.tileGrid, [sx, sy] = g.size ?? [96, 96];
        const c = g.tiles ?? g.origin.map(v => v - 1), out = new Set();
        viewer.landingLayer.traverse(o => { if (!o.userData.zoneMark) return;
          const p = o.getWorldPosition(o.position.clone()), i = Math.floor((p.x - c[0]) / sx), j = Math.floor((p.z - c[1]) / sy);
          if (i >= 0 && j >= 0 && i < g.dimensions[0] && j < g.dimensions[1]) out.add(`${i},${j}`); });
        return [...out].sort(); }""")
    tiles = page.evaluate('viewer.tileGrid()')
    assert tiles and sorted(tiles['tiles']) == soldier_tiles and soldier_tiles and not tiles['edges'], (tiles, soldier_tiles)
    assert 'the squad stands on' in page.locator('#tileNote').inner_text()
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('Escape')                                    # Esc lets it go, and its tiles with it
    assert page.evaluate('viewer.pickedZone()') is None and page.evaluate('viewer.tileGrid()') is None
    page.evaluate('id => viewer.pickZone(id)', left[0]['id'])        # another view lets it go
    page.keyboard.press('Shift+L')
    assert page.evaluate('viewer.pickedZone()') is None and not page.evaluate('viewer.zoneGizmo()')['enabled']
    page.keyboard.press('Shift+N')
    page.evaluate('viewer.select(null)')
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('Shift+Z')
    assert page.evaluate('viewer.zonesOn()') and page.locator('#editZones').get_attribute('aria-pressed') == 'true'
    settled(page, CAMERA)               # the camera eases to rest: the badge's place on screen is its last
    at = page.evaluate(badge_at)
    page.mouse.click(*at)
    assert page.evaluate('viewer.pickedZone()') == left[0]['id'] and page.evaluate('viewer.gizmo.active') is None, \
        (page.evaluate('viewer.pickedZone()'), page.evaluate('viewer.gizmo.active'), at, page.evaluate('p => viewer.zoneHit(p[0], p[1])', at), page.evaluate(
            "p => { const e = document.elementFromPoint(p[0], p[1]); return [e?.tagName, e?.id, innerWidth, innerHeight]; }", at))
    # a piece selected another way than a click on the view (a list, a paste), or box select, leaves the view: one
    # gizmo at a time, and Delete is the zone's only while a zone is what is picked
    some_piece = page.evaluate("[...viewer.roots.keys()].find(id => !viewer.roots.get(id).userData.deleted)")
    page.evaluate('id => viewer.select(id)', some_piece)
    assert not page.evaluate('viewer.zonesOn()') and page.evaluate('viewer.pickedZone()') is None \
        and page.evaluate('viewer.gizmo.active') == some_piece
    page.evaluate('viewer.select(null)')
    page.evaluate('viewer.setZonesShown(true)')
    page.evaluate('id => viewer.pickZone(id)', left[0]['id'])
    page.evaluate('viewer.setPickTool(true)')
    assert not page.evaluate('viewer.zonesOn()') and page.evaluate('viewer.pickedZone()') is None
    page.evaluate('viewer.setPickTool(false)')
    page.evaluate('viewer.setZonesShown(true)')
    page.evaluate('id => viewer.pickZone(id)', left[0]['id'])
    page.keyboard.press('Shift+L')
    assert not page.evaluate('viewer.zonesOn()') and page.evaluate('viewer.lightsShown()') and page.evaluate('viewer.pickedZone()') is None
    page.keyboard.press('Shift+N')
    assert page.locator('#editNormal').get_attribute('aria-pressed') == 'true'
    check_zone_placement(page, left[0])
    # the Map grid on the cleared map: the top too, and smaller as well as larger
    page.locator('#viewsButton').hover(); page.locator('#editGrid').click(); page.mouse.move(5, 300)
    assert page.evaluate('viewer.gridTool()')['handles'] == [0, 1, 2]
    lower = drag_grid(page, 2, -90)
    assert lower[2] < small[2] and lower[:2] == small[:2], (lower, small)
    narrower = drag_grid(page, 0, -120)
    assert narrower[0] < small[0], (narrower, small)
    page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert page.evaluate('viewer.gridTool().dims') == small
    page.keyboard.press('Escape')                                      # Esc puts the handles away
    assert not page.evaluate('viewer.gridTool()')['on']
    # a landing zone: moved and turned with its gizmo, turned by key, copied, deleted, each one undo step
    zones = page.evaluate('viewer.zones()')
    page.evaluate('id => viewer.pickZone(id)', zones[0]['id'])
    assert page.locator('#landingPanel').is_visible()
    assert page.locator('#landingPlay').is_hidden()     # Land here plays a project's build: none is open
    assert page.locator('#landingPanel button', has_text='Turn left').count() == 0
    g = page.evaluate('viewer.zoneGizmo()')
    assert g['enabled'] and g['shown'] and g['mode'] == 'translate', g
    z0 = zones[0]
    assert [round(v) for v in g['at'][:2]] == [round(v) for v in z0['location'][:2]], (g, z0)
    page.evaluate('viewer.frame()'); settled(page, CAMERA)
    page.evaluate("p => viewer.camera.position.set(p[0] + 600, 1400, p[1] - 900)", g['at'])
    page.evaluate("p => { viewer.controls.target.set(p[0], 0, p[1]); viewer.controls.update(); }", g['at'])
    settled(page, CAMERA)

    def grab(axis, points):
        for pt in points:
            page.mouse.move(*pt)        # (the gizmo takes its hovered axis in its pointermove listener, as copy-drag's does)
            if page.evaluate('viewer.zoneGizmo().axis') == axis: return pt
        raise AssertionError("the zone gizmo's %s handle not found" % axis)
    at = g['at']
    p0 = page.evaluate('p => viewer.screenOf(p)', at)
    px = page.evaluate('p => viewer.screenOf([p[0] + 100, p[1], p[2]])', at)
    n = ((px[0] - p0[0]) ** 2 + (px[1] - p0[1]) ** 2) ** 0.5
    d = [(px[0] - p0[0]) / n, (px[1] - p0[1]) / n]
    # its moves follow the snap setting (21 November 2026): whole tiles under tile snap, and smoothly with snap
    # off; either keeps its height (the police station's zone stands 48 over its grid's first level)
    snap_was = page.evaluate('viewer.gizmo.snap')

    def drag_x(snap, length):
        page.evaluate('s => viewer.setSnapMode(s)', snap)
        pt = grab('X', [[p0[0] + d[0] * r, p0[1] + d[1] * r] for r in range(20, 200, 5)])
        page.mouse.down(); page.mouse.move(pt[0] + d[0] * length, pt[1] + d[1] * length, steps=10); page.mouse.up()
        return page.evaluate('viewer.zones()[0]')
    # Losing capture (a cancelled drag) must not leave the zone stuck to the cursor.
    pt = grab('X', [[p0[0] + d[0] * r, p0[1] + d[1] * r] for r in range(20, 200, 5)])
    page.evaluate("""window.addEventListener('pointerdown', e => { window.testPointer = e.pointerId; },
                    { capture: true, once: true })""")
    page.mouse.down()
    try:
        page.mouse.move(pt[0] + d[0] * 90, pt[1] + d[1] * 90, steps=5)
        assert page.evaluate('viewer.zoneGizmo().dragging')
        page.evaluate("""[...document.querySelectorAll('canvas')].find(el => el.hasPointerCapture(window.testPointer))
                         .releasePointerCapture(window.testPointer)""")
        page.mouse.move(*pt)
        assert not page.evaluate('viewer.zoneGizmo().dragging'), 'lost capture left a landing handle active'
    finally:
        page.mouse.up()
    assert page.evaluate('viewer.zones()[0]')['location'] == z0['location']
    moved = drag_x('tile', 160)
    dx = moved['location'][0] - z0['location'][0]
    assert dx > 0 and dx % 96 == 0 and moved['location'][1:] == z0['location'][1:], (moved, z0)
    assert page.evaluate('viewer.pickedZone()') == z0['id']           # the drag did not let the zone go
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.zones()[0]')['location'] == z0['location']
    moved = drag_x('off', 70)
    dx = moved['location'][0] - z0['location'][0]
    assert dx > 0 and dx % 24 and moved['location'][1:] == z0['location'][1:], (moved, z0)
    page.evaluate('s => viewer.setSnapMode(s)', snap_was)
    # R: the ring, quarter turns about the vertical only
    page.keyboard.press('r'); page.wait_for_timeout(100)    # (a frame drawn: the ring's handles are placed by a render)
    g = page.evaluate('viewer.zoneGizmo()')
    assert g['mode'] == 'rotate', g
    import math
    p0 = page.evaluate('p => viewer.screenOf(p)', g['at'])
    ring = [[p0[0] + r * math.cos(a / 18 * math.pi), p0[1] + r * math.sin(a / 18 * math.pi)] for r in range(40, 220, 8) for a in range(36)]
    pt = grab('Y', ring)
    v = [pt[0] - p0[0], pt[1] - p0[1]]
    t = [-v[1], v[0]]; m = (t[0] ** 2 + t[1] ** 2) ** 0.5
    page.mouse.down()
    for k in range(1, 13): page.mouse.move(pt[0] + t[0] / m * 15 * k + v[0] * 0.05 * k, pt[1] + t[1] / m * 15 * k + v[1] * 0.05 * k)
    page.mouse.up()
    turned = page.evaluate('viewer.zones()[0]')
    assert turned['direction'] != z0['direction'] and turned['location'] == moved['location'], (turned, z0)
    page.keyboard.press('g')
    page.keyboard.press(']')
    assert page.evaluate('viewer.zones()[0].direction') != turned['direction']
    # Used by: no order buttons; Plain EW on as many zones as the map has landings, and on one at least
    assert page.locator('#landingPanel button', has_text='Earlier').count() == 0
    own = page.evaluate('viewer.zones().filter(z => z.ew).length')
    assert own >= 1 and page.locator('#landingEw').is_checked() == bool(page.evaluate('viewer.zones()[0].ew'))
    marked = page.evaluate('viewer.zones().filter(z => z.ew).map(z => z.id)')
    unmarked = page.evaluate('viewer.zones().filter(z => !z.ew).map(z => z.id)')
    if unmarked and len(marked) >= page.evaluate('viewer.ownLandingCount()'):
        # (B13: a tick past the map's landings moves the mark from the marked zone next in the list, else the last
        # before it; one undo step)
        order = [z['id'] for z in page.evaluate('viewer.zones()')]
        k = order.index(unmarked[0])
        after = [m for m in marked if order.index(m) > k]
        gone = after[0] if after else max(marked, key=order.index)
        page.evaluate('id => viewer.pickZone(id)', unmarked[0])
        page.locator('#landingEw').click()
        assert page.locator('#landingEw').is_checked()
        now = page.evaluate('viewer.zones().filter(z => z.ew).map(z => z.id)')
        assert len(now) == own and unmarked[0] in now and gone not in now, (now, marked, gone)
        hint = page.locator('#dragHint').inner_text()
        assert f'no longer at zone {order.index(gone) + 1}' in hint, hint
        page.evaluate('document.activeElement?.blur?.()'); page.keyboard.press('Control+z')
        assert page.evaluate('viewer.zones().filter(z => z.ew).map(z => z.id)') == marked
    if len(marked) == 1:
        page.evaluate('id => viewer.pickZone(id)', marked[0])
        page.locator('#landingEw').click()           # (the last mark stays: a list with none goes by order)
        assert page.locator('#landingEw').is_checked() and 'tick Plain EW on the zone it should land at' in page.locator('#projectBanner').inner_text()
        # (closed, as a user would: the banner stays eight seconds, over the view's top, where the later checks press)
        page.locator('#projectBanner .close').click()
        assert page.locator('#projectBanner').is_hidden()
    page.evaluate('id => viewer.pickZone(id)', z0['id'])
    lwr = page.locator('#landingLwr').is_checked()
    page.locator('#landingLwr').click()
    assert (page.evaluate('viewer.zones()[0].lwr') is not False) == (not lwr)
    # (the panel's Copy copies, as a piece's does: Ctrl+V and a click place it; Ctrl+D makes one beside at once)
    page.locator('#landingCopy').click()
    assert page.evaluate('viewer.clipboard()?.thing') == 'zone' and len(page.evaluate('viewer.zones()')) == len(zones)
    page.evaluate('document.activeElement?.blur?.()'); page.keyboard.press('Control+d')
    assert len(page.evaluate('viewer.zones()')) == len(zones) + 1
    x, y, z = page.evaluate('viewer.zones()[0].location')
    assert page.evaluate('viewer.zones().at(-1).location') == [x + 192, y, z]
    assert not page.evaluate('viewer.zones().at(-1).ew')                # a copy is Long War's
    page.locator('#landingDelete').click()
    assert len(page.evaluate('viewer.zones()')) == len(zones)
    assert not page.evaluate('viewer.zoneGizmo()')['shown']           # no zone picked, no gizmo
    for _ in range(6): page.keyboard.press('Control+z')
    first = page.evaluate('viewer.zones()[0]')        # the six zone edits undone: the first zone faces and stands as it did
    assert (first['direction'], first['location']) == (z0['direction'], z0['location']) and len(page.evaluate('viewer.zones()')) == len(zones), (first, z0)
    # the clear undone: the map's size, the pieces and the mark come back; redone, cleared again
    page.keyboard.press('Escape')
    page.keyboard.press('Control+z')
    assert not page.evaluate('viewer.cleared()') and page.evaluate('viewer.data.tileGrid.dimensions') == dims
    assert [z['id'] for z in page.evaluate('viewer.zones()')] == [z['id'] for z in before_zones]
    assert not any(o.get('deleted') for o in page.evaluate('viewer.editState()')['overrides'])
    page.keyboard.press('Control+y')
    assert page.evaluate('viewer.cleared()')
    # Reset all: the map as exported, its grid, its landing zones and no clear mark; one undo step
    assert page.evaluate('viewer.changes()')['zones'] == 1 and 'landing zones changed' in page.locator('#editCount').inner_text()
    page.locator('#editResetAll').click()
    assert not page.evaluate('viewer.cleared()') and page.evaluate('viewer.stage()') is None
    assert page.evaluate('viewer.editState().landingZones') is None and page.evaluate('viewer.changes().total') == 0
    assert page.evaluate('viewer.data.tileGrid.dimensions') == dims
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.cleared()') and page.evaluate('viewer.data.tileGrid.dimensions') == small
    page.keyboard.press('Control+z')
    assert not page.evaluate('viewer.cleared()')
    # keeping the scenery outside the play area: the window's tick changes its counts; the clear leaves the pieces
    # wholly outside and the lights placed outside, and saves the mark; undone, all of it goes back
    keep, whole = page.evaluate('dims => viewer.clearPlan(dims)', dims), page.evaluate('viewer.clearPlan()')
    page.evaluate("document.getElementById('projectClear').click()")
    tick = page.locator('#clearMapKeepOutside')
    pieces_words = lambda: page.locator('#clearMapParts [data-part="pieces"] .tickval').inner_text()  # noqa: E731
    if tick.is_checked(): tick.uncheck()
    assert pieces_words().startswith('%d piece' % whole['pieces']), pieces_words()
    tick.check()
    assert pieces_words().startswith('%d piece' % keep['pieces']), pieces_words()
    tick.uncheck()                                      # (remembered: left as it was at first)
    page.keyboard.press('Escape')
    if keep['outside']:
        assert keep['pieces'] == plan['pieces'] - keep['outside'], (keep, plan)
        page.evaluate('dims => viewer.clearMap(dims, true)', dims)
        state = page.evaluate('viewer.editState()')
        # (schema 9: every part cleared, each keeping the outside but the patch levels, which go whole)
        assert state['cleared'] == {k: {} if k == 'patches' else {'keepOutside': True} for k in CLEAR_PARTS}, state['cleared']
        page.keyboard.press('Control+z')
        assert page.evaluate('viewer.clearedParts()') is None and page.evaluate('viewer.editState()')['cleared'] is None
    # the old clear that kept the triggers (the project's clearKeepsTriggers): every part but the triggers
    page.evaluate('dims => viewer.clearMap(dims, false, true)', dims)
    state = page.evaluate('viewer.editState()')
    assert state['cleared'] == {k: {} for k in CLEAR_PARTS if k != 'triggers'}, state['cleared']
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.clearedParts()') is None and page.evaluate('viewer.editState()')['cleared'] is None
    # each part alone (the clear-by-parts plan, section 2), each one undo step that leaves the rest as it was
    pieces_gone = lambda: page.evaluate("[...viewer.roots.values()].filter(r => r.userData.deleted).length")  # noqa: E731
    lights_gone = lambda: page.evaluate("[...viewer.lightRoots.values()].filter(r => r.userData.deleted).length")  # noqa: E731
    editable = page.evaluate('viewer.clearPlan().editableLights')
    # the lights: the editable ones deleted, the mark set; no piece, no grid, no missions touched; the window then shows
    # the part cleared, counting none, and ticks the rest
    page.evaluate("viewer.clearParts(['lights'])")
    assert page.evaluate('viewer.clearedParts()') == {'lights': {}} and not page.evaluate('viewer.cleared()')
    assert lights_gone() == editable and pieces_gone() == 0, (lights_gone(), editable, pieces_gone())
    assert page.evaluate('viewer.missions()') is None and page.evaluate('viewer.stage()') is None
    assert page.locator('#missionsDialog').is_hidden()
    page.evaluate("document.getElementById('projectClear').click()")
    row = page.locator('#clearMapParts [data-part="lights"]')
    assert row.locator('.chip').is_visible() and not row.locator('input').is_checked(), row.inner_text()
    assert page.locator('#clearMapParts [data-part="pieces"] input').is_checked()
    page.keyboard.press('Escape')
    # then the pieces over it: both marked; undone twice, nothing
    page.evaluate('dims => viewer.clearParts(["pieces"], { size: dims })', dims)
    assert page.evaluate('viewer.clearedParts()') == {'pieces': {}, 'lights': {}} and page.evaluate('viewer.cleared()')
    assert pieces_gone() > 0 and lights_gone() == editable
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.clearedParts()') == {'lights': {}} and pieces_gone() == 0 and lights_gone() == editable
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.clearedParts()') is None and lights_gone() == 0
    # the triggers alone: the mark only
    page.evaluate("viewer.clearParts(['triggers'])")
    assert page.evaluate('viewer.clearedParts()') == {'triggers': {}} and pieces_gone() == 0 and lights_gone() == 0
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.clearedParts()') is None
    # Long War's patch levels alone (KB-39, schema 13): the mark only, the map's own pieces and lights left; their
    # lights no longer drawn and the window's row chipped, counting none; a note says the map's pieces stay as the
    # original made them; undone, drawn again
    levels = page.evaluate(PATCH_LEVELS)
    if levels:
        lwr_lights = ("() => [...viewer.lightRoots.values()].filter(r => r.visible && r.userData.source?.stream"
                      " && viewer.data.streams?.[r.userData.source.stream]?.kind === 'lwr').length")
        shown = page.evaluate(lwr_lights)
        page.evaluate("document.getElementById('projectClear').click()")
        for r in page.evaluate("[...document.querySelectorAll('#clearMapParts .check')].map(r => r.dataset.part)"):
            box = page.locator('#clearMapParts [data-part="%s"] input' % r)
            if box.is_enabled():
                box.set_checked(r == 'patches')
        assert "without Long War's cover blocks" in page.locator('#clearMapPlan').inner_text()
        assert page.locator('#clearMapOk').inner_text() == 'Clear 1 part'
        page.locator('#clearMapOk').click()
        assert page.evaluate('viewer.clearedParts()') == {'patches': {}} and not page.evaluate('viewer.cleared()')
        assert pieces_gone() == 0 and lights_gone() == 0 and page.locator('#missionsDialog').is_hidden()
        assert page.evaluate(lwr_lights) == 0, shown
        page.evaluate("document.getElementById('projectClear').click()")
        row = page.locator('#clearMapParts [data-part="patches"]')
        assert row.locator('.chip').is_visible() and row.locator('input').is_disabled(), row.inner_text()
        assert row.locator('.tickval').inner_text() == 'none'
        page.keyboard.press('Escape')
        page.keyboard.press('Control+z')
        assert page.evaluate('viewer.clearedParts()') is None and page.evaluate(lwr_lights) == shown
    # the landing zones alone: one kept, no mark
    page.evaluate("viewer.clearParts(['zones'])")
    assert len(page.evaluate('viewer.zones()')) == 1 and page.evaluate('viewer.clearedParts()') is None
    page.keyboard.press('Control+z')
    assert [z['id'] for z in page.evaluate('viewer.zones()')] == [z['id'] for z in before_zones]
    # the spawn points alone: the map's pods and the like deleted, no mark, no piece
    if page.evaluate('viewer.spawnAddEntries().length'):
        page.evaluate("viewer.clearParts(['spawns'])")
        assert page.evaluate('viewer.clearedParts()') is None and pieces_gone() == 0
        assert any(m.get('deleted') for m in page.evaluate('viewer.spawnEdits()'))
        page.keyboard.press('Control+z')
        assert not any(m.get('deleted') for m in page.evaluate('viewer.spawnEdits()'))


def check_map_settings(page):
    """The Map settings window (map_settings.js; export 39), the user's design B with the volume as a bar: opened from
    the Map menu and from View options' "Sun, moon and sky…"; it lists the sun and sky light; its background sound
    offers the map's own first, the game's other beds and None; a choice and a volume are each one undo step, kept as
    the project's backgroundSound and counted in the header; the server serves each wave of a bed for Play; Esc closes
    it. Its Long War Rebalance section (the project's lwrMapInfo, schema 6): the largest abduction and Hold the Line
    kept off the map, each one undo step, counted in the header. Nothing is saved."""
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && viewer.data.exporterVersion >= 39"):
        return skip('map-settings', 'needs a map (not a preview) of export 39 or later', whole=True)
    own = page.evaluate('viewer.data.backgroundSound')
    page.evaluate("document.getElementById('mapButton').click()")
    page.locator('#mapSettingsOpen').click()
    page.wait_for_function('viewer.mapSettings().open && (viewer.mapSettings().choices.length > 0 || !viewer.data.backgroundSound)',
                           timeout=10000)
    # (the time of day's bar, and the map's own lights listed in its More: T-S1)
    assert page.locator('#mapSettings').is_visible() and page.locator('#skyList').text_content().strip()
    assert page.locator('#mapTimeBar').is_visible() or not page.evaluate('viewer.timeOfDay().ready')
    st = page.evaluate('viewer.mapSettings()')
    if not own:
        assert 'no background sound' in st['note'] and page.locator('#mapSound').is_disabled(), st
        page.keyboard.press('Escape')
        return
    choices = st['choices']
    assert choices[0]['value'] == own['cue'] and "(this map's)" in choices[0]['label'], choices[:2]
    assert choices[-1] == dict(value='', label='None') and len(choices) >= 27, len(choices)
    assert st['choice'] == own['cue'] and abs(st['volume'] - (own['volume'] or 1)) < 1e-6, st
    other = next(c['value'] for c in choices[1:] if c['value'])
    # a bed chosen: one undo step, kept and counted
    steps = page.evaluate('viewer.gizmo.canUndo()')
    if not page.locator('#mapSoundSection').evaluate('e => e.open'):
        page.locator('#mapSoundSection > summary').click()
    page.select_option('#mapSound', other)
    assert page.evaluate('viewer.backgroundSound()') == dict(cue=other)
    assert page.evaluate('viewer.editState()')['backgroundSound'] == dict(cue=other)
    assert page.evaluate('viewer.changes()')['sound'] == 1 and 'background sound changed' in page.locator('#editCount').inner_text()
    # its volume, set by the bar under the choice: one step on release
    page.evaluate("""() => { const v = document.getElementById('mapSoundVolume'); v.value = '0.5';
                             v.dispatchEvent(new Event('input')); v.dispatchEvent(new Event('change')); }""")
    assert page.evaluate('viewer.backgroundSound()') == dict(cue=other, volume=0.5)
    assert page.locator('#mapSoundVolumeValue').inner_text() == '50%'
    # Play: the server serves every wave of the bed (an Ogg stream); the button plays and stops
    waves = page.evaluate("""async cue => { const beds = (await (await fetch('/background-sounds.json')).json()).sounds;
                                            const row = beds.find(b => b.cue === cue);
                                            return Promise.all(row.waves.map(async (_, k) => { const r = await fetch(`/background-sound.ogg?cue=${encodeURIComponent(cue)}&wave=${k}`, { method: 'HEAD' });
                                                                                               return [r.status, r.headers.get('content-type')]; })); }""", other)
    assert waves and all(w == [200, 'audio/ogg'] for w in waves), waves
    # (a bed the list lacks is 404: the page's log of it is expected)
    bogus = page.evaluate("location.origin + '/background-sound.ogg?cue=No.SuchCue&wave=0'")
    EXPECTED.update({'Failed to load resource: the server responded with a status of 404 (Not Found)', f'HTTP 404: {bogus}'})
    assert page.evaluate("u => fetch(u, { method: 'HEAD' }).then(r => r.status)", bogus) == 404
    page.locator('#mapSoundPlay').click()
    assert page.evaluate('viewer.mapSettings().playing') == other or page.evaluate('viewer.mapSettings().status'), page.evaluate('viewer.mapSettings()')
    if page.evaluate('viewer.mapSettings().playing'):
        page.locator('#mapSoundPlay').click()
        assert page.evaluate('viewer.mapSettings().playing') is None
    # None: no volume of its own, and the bar can't be moved
    page.select_option('#mapSound', '')
    assert page.evaluate('viewer.backgroundSound()') == dict(cue=None) and page.locator('#mapSoundVolume').is_disabled()
    # three steps, undone: the map's own again, and the window follows
    for _ in range(3):
        page.evaluate('viewer.gizmo.undo()')
    assert page.evaluate('viewer.backgroundSound()') is None and page.evaluate('viewer.changes()')['sound'] == 0
    assert page.evaluate('viewer.mapSettings().choice') == own['cue']
    assert page.evaluate('viewer.gizmo.canUndo()') == steps
    # what Long War Rebalance is told of the map: nothing at first; a size and Hold the Line kept off are a step each
    lwr = page.evaluate('viewer.mapSettings().lwr')
    assert page.evaluate('viewer.lwrMapInfo()') is None and (lwr['density'], lwr['noHold']) == ('', False), lwr
    assert [c['value'] for c in lwr['choices']] == ['', 'Light', 'Moderate', 'Heavy', 'Swarming'], lwr['choices']
    assert 'beta 17' in lwr['note'], lwr['note']
    if lwr['shown'] and not lwr['disabled']:
        assert page.locator('#mapLwrSection').is_visible()
        if not page.locator('#mapLwrSection').evaluate('e => e.open'):
            page.locator('#mapLwrSection > summary').click()
        page.select_option('#mapLwrDensity', 'Moderate')
        assert page.evaluate('viewer.lwrMapInfo()') == dict(alienDensity='Moderate')
        page.locator('#mapLwrNoHold').check()
        assert page.evaluate('viewer.lwrMapInfo()') == dict(alienDensity='Moderate', holdTheLine='No')
        assert page.evaluate('viewer.editState()')['lwrMapInfo'] == dict(alienDensity='Moderate', holdTheLine='No')
        assert page.evaluate('viewer.changes()')['info'] == 1 and 'Long War Rebalance map info set' in page.locator('#editCount').inner_text()
        page.select_option('#mapLwrDensity', '')
        assert page.evaluate('viewer.lwrMapInfo()') == dict(holdTheLine='No')
        for _ in range(3):
            page.evaluate('viewer.gizmo.undo()')
        lwr = page.evaluate('viewer.mapSettings().lwr')
        assert page.evaluate('viewer.lwrMapInfo()') is None and (lwr['density'], lwr['noHold']) == ('', False), lwr
        assert page.evaluate('viewer.changes()')['info'] == 0 and page.evaluate('viewer.gizmo.canUndo()') == steps
    else:
        # plain Enemy Within reads none of it: no section there until a project tells something
        assert not lwr['shown'] and page.evaluate("viewer.landingLines().kind === 'ew'"), lwr
    check_fog_and_colour(page, steps)
    page.keyboard.press('Escape')
    assert not page.evaluate('viewer.mapSettings().open')
    # View options' row opens it too
    page.evaluate("document.getElementById('viewButton').click()")
    page.locator('#skyOpen').click()
    assert page.evaluate('viewer.mapSettings().open')
    page.keyboard.press('Escape')
    assert not page.evaluate('viewer.mapSettings().open')
