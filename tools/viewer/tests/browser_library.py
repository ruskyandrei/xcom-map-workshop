"""Piece, assembly and effect library checks for browser_smoke.py."""
import re

from browser_common import RUN, choose, open_viewer, skip, type_project_name, value, library_filters


def check_actor_filters(page, prefix):
    """The Bar and All maps both have destructible props of each kind. Check rows, cards and an empty intersection."""
    actor = page.locator(f'#{prefix}Actor')
    destroyed = page.locator(f'#{prefix}Destroyed')
    rows = page.locator(f'#{prefix}List .libitem')
    actor.select_option('XComDestructibleActor')
    for look, label in [('mesh', 'Leaves wreckage'), ('gone', 'Disappears')]:
        destroyed.select_option(look)
        assert rows.count() > 0
        assert set(rows.locator('.actorclass').all_text_contents()) == {'XComDestructibleActor'}
        assert set(rows.locator('.outcome').all_text_contents()) == {label}
        assert rows.count() == rows.locator('.outcome').count()
        page.locator('#libraryLarge').click()
        assert rows.first.locator('.outcome').inner_text() == label
        page.locator('#libraryLarge').click()
    actor.select_option('StaticMeshActor')
    assert rows.count() == 0
    if prefix == 'libAll':
        page.locator('#libAll .activefilters button', has_text='Disappears').click()
        assert destroyed.input_value() == 'all'
        assert set(rows.locator('.actorclass').all_text_contents()) == {'StaticMeshActor'}
    destroyed.select_option('all')
    actor.select_option('all')


def scroll_to_entry(page, index):
    page.locator('#libAllList').evaluate("(list, i) => list.scrollTop = i * list.querySelector('.libitem').offsetHeight", index)


def build_steps(page):
    if not page.locator('#buildStages').evaluate('d => d.open'):
        page.locator('#buildStages summary').click()
    return page.locator('#buildSteps').inner_text()


def check_library(page, is_bar):
    """The piece list (P): one entry per distinct piece with a drawn thumbnail; filters and sorting; choosing an entry
    places a copy where the view is clicked (Shift+click keeps placing), as one undo step each."""
    count, original = page.evaluate('viewer.roots.size'), page.evaluate('viewer.gizmo.active')
    page.evaluate('viewer.select(null)')
    page.keyboard.press('p')
    assert page.locator('#library').is_visible() and 'on' in page.locator('#editAdd').get_attribute('class')
    entries = page.evaluate('viewer.pieces.entries().length')
    lights = page.evaluate('viewer.pieces.entries().filter(e => e.light).length')
    visible = page.evaluate('[...viewer.roots.values()].filter(r => !r.userData.source.hidden && !r.userData.source.environment).length')
    zones = page.evaluate('viewer.pieces.entries().filter(e => e.zone).length')   # the Landing zones kind's one entry
    assert zones == 1, zones
    # the Spawn points kind's Pod and Meld point, where the spawn family builds: recipes, not pieces
    spawns = page.evaluate('viewer.pieces.entries().filter(e => e.spawnAdd).length')
    pieces = entries - lights - zones - spawns
    assert 0 < pieces <= visible, (entries, lights, zones, spawns, visible)
    assert page.locator('.libitem').count() == entries and f'{pieces} pieces' in page.locator('#libFoot').inner_text(), (
        page.locator('.libitem').count(), entries, lights, zones, spawns, page.locator('#libFoot').inner_text())
    if lights: assert f'and {lights} light' in page.locator('#libFoot').inner_text()
    # Entries are distinct: no two alike in every part.
    assert page.evaluate('new Set(viewer.pieces.entries().map(e => e.key)).size') == entries
    # The lightweight buttons remain reachable in order, with canvases only around the viewport.
    if is_bar:
        mounted = page.locator('#libList canvas').count()
        assert 0 < mounted < entries // 2, (mounted, entries)
        page.evaluate('document.querySelector("#libList").scrollTop = 1e6')
        page.wait_for_selector('#libList .libitem:last-child canvas[data-drawn]')
        assert page.locator('#libList canvas').count() < entries // 2
        page.evaluate('document.querySelector("#libList").scrollTop = 0')
        page.wait_for_selector('#libList .libitem:first-child canvas[data-drawn]')
    # Thumbnails are drawn a few per frame; each holds a picture, not just the background.
    page.wait_for_function("[...document.querySelectorAll('.libitem canvas')].every(c => c.dataset.drawn)", timeout=60000)
    assert page.evaluate("""() => [...document.querySelectorAll('.libitem canvas')].slice(0, 20).some(c => {
      const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, colours = new Set();
      for (let i = 0; i < d.length; i += 16) colours.add(d[i] << 16 | d[i + 1] << 8 | d[i + 2]);
      return colours.size > 20;
    })""")
    # A kind shows its own entries only; its option carries their number.
    library_filters(page)
    if is_bar:
        check_actor_filters(page, 'lib')
    option = page.locator('#libKind option').nth(1)
    kind, label = option.get_attribute('value'), option.inner_text()
    page.locator('#libKind').select_option(kind)
    assert page.locator('.libitem').count() == int(re.search(r'\((\d+)\)', label).group(1))
    # Build milestones stay on the affected rows, and both scopes share the same category labels.
    later = page.evaluate('viewer.pieces.entries().filter(e => e.milestone > 1).length')
    page.locator('#libKind').select_option('all')
    assert page.locator('.libitem .tag.later').count() == later
    options = page.locator('#libKind option').all_inner_texts()
    assert not any(' · M' in t or 'first build' in t for t in options), options
    assert page.evaluate("viewer.pieces.entries().filter(e => ['Fracturing', 'Physics'].includes(e.kind) && e.milestone > 1).length") == 0
    # Largest first: each entry's size is no bigger than the one above it.
    page.locator('#libSort').select_option('size')
    extents = page.evaluate("""() => [...document.querySelectorAll('.libitem')].map(b =>
      viewer.pieces.entries().find(e => e.id === b.dataset.id).extent)""")
    assert all(a >= b for a, b in zip(extents, extents[1:]))
    page.locator('#libSort').select_option('name')
    # Filtering by name narrows the list to that piece.
    name = page.evaluate('viewer.pieces.entries()[0].name')
    page.locator('#libFilter').fill(name)
    assert 0 < page.locator('.libitem').count() < entries
    page.locator('#libFilter').fill('')
    # The Lights kind (export 18): Point Light and Spot Light, each with a drawn icon; choosing one places a new light.
    if lights:
        page.locator('#libKind').select_option('lights')
        assert sorted(page.locator('.libitem strong').all_inner_texts()) == sorted(
            page.evaluate("viewer.pieces.entries().filter(e => e.light).map(e => e.name)")), page.locator('.libitem strong').all_inner_texts()
        assert page.evaluate("[...document.querySelectorAll('.libitem canvas')].every(c => c.dataset.drawn)")
        n = page.evaluate('viewer.lightRoots.size')
        first = page.evaluate("viewer.pieces.entries().find(e => e.light).id")
        page.locator(f'.libitem[data-id="{first}"]').click()
        assert page.evaluate('viewer.placing()?.fromList') and page.evaluate('viewer.lightsShown()')
        box = page.locator('#viewport > canvas').bounding_box()
        page.mouse.move(box['x'] + box['width'] * 0.6, box['y'] + box['height'] / 2)
        page.wait_for_function('viewer.placing()?.ghost.visible')
        page.mouse.click(box['x'] + box['width'] * 0.6, box['y'] + box['height'] / 2)
        page.wait_for_function('n => viewer.lightRoots.size === n + 1', arg=n)
        assert page.locator('#lightBox').is_visible() and page.evaluate('viewer.changes().lights') == 1
        page.keyboard.press('Control+z')
        assert page.evaluate('viewer.lightRoots.size') == n and page.evaluate('viewer.changes().total') == 0
        page.keyboard.press('Shift+L')
        page.locator('#libKind').select_option('all')
    # Choose the entry with the most parts (a car, a van on the Bar) and place it with a click in the view.
    key, parts = page.evaluate("""() => { const e = viewer.pieces.entries().reduce((a, b) => b.sources.length > a.sources.length ? b : a);
      return [e.id, e.sources.length]; }""")
    if is_bar and page.evaluate('viewer.data.exporterVersion >= 12'): assert parts >= 2, parts
    page.locator(f'.libitem[data-id="{key}"]').click()
    assert page.locator(f'.libitem[data-id="{key}"]').get_attribute('class').split().count('on') == 1
    assert 'Placing' in page.locator('#dragHint').inner_text()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.6, box['y'] + box['height'] / 2
    page.mouse.move(cx, cy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n', arg=count + parts)
    page.wait_for_function("document.querySelector('#dragHint').textContent.startsWith('Placed')")
    assert page.evaluate('viewer.placing()') is None
    assert page.evaluate('viewer.gizmo.selection().length') == parts
    assert page.evaluate('viewer.gizmo.selection().every(r => r.userData.source.added)')
    assert page.evaluate('viewer.changes().added') == parts
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0
    # Shift+click keeps placing until Escape; each placement is its own undo step.
    page.locator(f'.libitem[data-id="{key}"]').click()
    page.mouse.move(cx, cy)
    page.keyboard.down('Shift')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n', arg=count + parts)
    page.mouse.click(cx + 60, cy)
    page.keyboard.up('Shift')
    page.wait_for_function('n => viewer.roots.size === n', arg=count + 2 * parts)
    assert page.evaluate('Boolean(viewer.placing())')
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.placing()') is None and page.locator('#dragHint').is_hidden()
    assert page.locator('.libitem.on').count() == 0
    page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0
    page.keyboard.press('p')
    assert page.locator('#library').is_hidden() and 'on' not in page.locator('#editAdd').get_attribute('class').split()
    page.evaluate('id => viewer.select(id)', original)


def check_library_all(browser, url):
    """The Add panel's All maps (library.js): the pieces of every map of the game. Only against a test server (its
    --projects and --builds scratch folders, and XCOM_MAP_WORKSHOP_SETTINGS a scratch settings file, beside which the
    favourites are written) whose cache has the library scanned (`viewer.py library scan`; without it the panel
    offers the scan, which is then run here). The list drawn only where it shows, its filters, a favourite kept by the
    server, a piece of another map placed, saved, reopened and built without baking."""
    errors = []
    page = open_viewer(browser, url, errors)
    if not page.evaluate('viewer.data.scope === "map" && !viewer.data.preview'): return skip('library-all', 'needs a map, not a preview', page, whole=True)
    count = page.evaluate('viewer.roots.size')
    page.evaluate("localStorage.removeItem('workshop.libraryScope'); localStorage.removeItem('workshop.libraryView')")
    page.keyboard.press('p')
    # the panel opens on This map, as before; All maps is the other scope
    assert page.locator('#libMap').is_visible() and page.locator('#libAll').is_hidden() and value(page, 'libScope') == 'map'
    mine = page.locator('.libitem').count()
    assert mine == page.evaluate('viewer.pieces.entries().length')
    choose(page, 'libScope', 'all')
    assert page.locator('#libAll').is_visible() and page.locator('#libMap').is_hidden()
    # first use offers the scan and follows it
    page.wait_for_function("viewer.library.ready() || !document.getElementById('libScan').hidden", timeout=30000)
    if not page.evaluate('viewer.library.ready()'):
        assert 'about half a minute' in page.locator('#libScan').inner_text()
        page.locator('#libScan button').click()
        page.wait_for_function("document.getElementById('libScan').textContent.includes('Reading the game')")
        page.wait_for_function('viewer.library.ready()', timeout=300000)
    assert page.locator('#libScan').is_hidden()
    kinds = "id => [...document.getElementById(id).options].map(o => [o.value, o.textContent.split(' (')[0]])"
    # (All maps lists the base maps' effects and sounds too: their kinds after the pieces')
    effect_kinds = "id => [...document.getElementById(id).options].filter(o => /^(effects|sounds|fx:|snd:)/.test(o.value)).length"
    assert page.evaluate(kinds, 'libAllKind')[:len(page.evaluate(kinds, 'libKind'))] == page.evaluate(kinds, 'libKind')
    assert page.evaluate(effect_kinds, 'libAllKind') > 2 and page.evaluate(effect_kinds, 'libKind') == 0
    # (the made pieces of This map's kinds, the same in All maps: Invisible's cover block, floor and, since the invisible
    # ladders plan's L3, ladder; the lights)
    library_filters(page, 'libAll')
    check_actor_filters(page, 'libAll')
    for kind in ('Invisible', 'lights'):
        page.locator('#libAllKind').select_option(kind)
        want = page.evaluate("kind => viewer.pieces.entries().filter(e => kind === 'lights' ? e.light : e.kind === kind).map(e => e.name).sort()", kind)
        assert want and page.locator('#libAllList .libitem strong').all_inner_texts() == want, (kind, want)
    if page.evaluate('viewer.library.entries().some(e => e.floor && e.placeable)'):
        page.locator('#libAllKind').select_option('floors')
        assert page.evaluate('viewer.library.shown().length > 0 && viewer.library.shown().every(e => e.floor)')
    page.locator('#libAllKind').select_option('all')
    total, placeable = page.evaluate('[viewer.library.entries().length, viewer.library.entries().filter(e => e.placeable).length]')
    assert 0 < placeable < total, (placeable, total)
    # only what can be placed, by default; and only the rows in view are in the page
    assert page.evaluate('viewer.library.shown().filter(e => e.library).length') == placeable and page.locator('#libAllPlaceable').is_checked()
    assert 0 < page.locator('#libAllList .libitem').count() < 40
    assert f'{placeable:,} of {total:,} pieces' in page.locator('#libMatches').get_attribute('title')
    page.locator('#libAll .activefilters button', has_text='Can be placed').click()
    assert not page.locator('#libAllPlaceable').is_checked()
    assert page.evaluate('viewer.library.shown().filter(e => e.library).length') == total
    # what the library only holds back (hidden, linked, a kind not switched on, waiting for its game test) is placed
    # since 14 November 2026, and since 16 November 2026 nothing says it is untried; what can't be brought stays off
    soft = "['hidden', 'assembly', 'family', 'check']"
    later = page.evaluate("viewer.library.shown().findIndex(e => e.library && !e.effect && !e.placeable && !%s.includes(e.blocked))" % soft)
    if later >= 0:
        scroll_to_entry(page, later)
        page.wait_for_selector('#libAllList .libitem.off .tag.later')
        # a piece that can't be placed yet says why, and is not placed
        page.locator('#libAllList .libitem.off').first.click()
        assert "can't be placed yet" in page.locator('#dragHint').inner_text() and page.evaluate('viewer.placing()') is None
    untried = page.evaluate("viewer.library.shown().findIndex(e => e.library && !e.effect && !e.placeable && %s.includes(e.blocked))" % soft)
    if untried >= 0:
        scroll_to_entry(page, untried)
        row = page.locator(f'#libAllList .libitem:not(.off)[data-key="{page.evaluate("i => viewer.library.shown()[i].key", untried)}"]')
        row.wait_for()
        assert not page.locator('#libAllList .tag', has_text='Untried').count()
        row.click()
        assert 'untried' not in page.locator('#dragHint').inner_text().lower(), page.locator('#dragHint').inner_text()
        page.wait_for_function('viewer.placing()', timeout=60000)      # (read from the game the first time)
        page.keyboard.press('Escape')
        assert page.evaluate('viewer.placing()') is None
    page.locator('#libAllPlaceable').check()
    # the kinds and the maps carry their counts; a map narrows the list to the pieces placed in it
    home = page.evaluate("[...document.getElementById('libAllHome').options].find(o => o.textContent.startsWith('URB_PoliceStation ')).value")
    page.locator('#libAllHome').select_option(home)
    station = page.evaluate('viewer.library.shown().length')
    assert 0 < station < placeable
    assert page.evaluate("h => viewer.library.shown().every(e => e.placed.in.includes(Number(h)))", home)
    # Not in this map leaves out what the open map has
    page.locator('#libAllElsewhere').check()
    assert page.evaluate('viewer.library.shown().length') <= station and page.evaluate('viewer.library.shown().every(e => !e.here)')
    page.locator('#libAllElsewhere').uncheck()
    # largest first
    page.locator('#libAllSort').select_option('size')
    extents = page.evaluate('viewer.library.shown().slice(0, 50).map(e => e.extent)')
    assert all(a >= b for a, b in zip(extents, extents[1:]))
    page.locator('#libAllSort').select_option('name')
    # a search by name finds a piece: the Police Station's lamp post (EXP-37's)
    page.locator('#libAllFilter').fill('parklamppost_b')
    found = page.evaluate('viewer.library.shown().map(e => [e.key, e.source.package, e.source.actor])')
    assert len(found) == 1 and found[0][1] == 'URB_PoliceStation', found
    key = found[0][0]
    row = page.locator(f'#libAllList .libitem[data-key="{key}"]')
    assert 'URB_PoliceStation' in row.inner_text()
    # its picture: read from the server, or drawn from the piece and then kept there
    page.wait_for_function("k => document.querySelector(`#libAllList .libitem[data-key=\"${k}\"] canvas`)?.dataset.drawn", arg=key, timeout=60000)
    assert page.evaluate("""k => { const c = document.querySelector(`#libAllList .libitem[data-key="${k}"] canvas`);
      const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, colours = new Set();
      for (let i = 0; i < d.length; i += 16) colours.add(d[i] << 16 | d[i + 1] << 8 | d[i + 2]);
      return colours.size > 5; }""", key)
    page.wait_for_function("k => fetch('/library.json?index=1').then(r => r.json()).then(a => a.thumbs.includes(k))", arg=key, timeout=20000)
    # a favourite is kept by the server (a file beside the settings), and the Favourites filter shows it alone
    before = page.evaluate("fetch('/library/state.json').then(r => r.json())")
    was = any(f['key'] == key for f in before['favourites'])
    if was:
        row.locator('.star').click()
        page.wait_for_function("k => !viewer.library.state().favourites.some(f => f.key === k)", arg=key)
    row.locator('.star').press('Enter')
    page.wait_for_function("k => viewer.library.state().favourites.some(f => f.key === k)", arg=key)
    assert page.evaluate('viewer.placing()') is None
    kept = page.evaluate("fetch('/library/state.json').then(r => r.json())")
    assert any(f['key'] == key and f['name'] == 'ParkLampPost_B' for f in kept['favourites']), kept
    page.locator('#libAllFilter').fill('')
    page.locator('#libAllHome').select_option('all')
    page.locator('#libAllFavourites').check()
    assert sorted(page.evaluate('viewer.library.shown().map(e => e.key)')) == sorted(f['key'] for f in kept['favourites']), kept
    assert 'on' in page.locator(f'#libAllList .libitem[data-key="{key}"] .star').get_attribute('class').split()
    # placing it: the piece is read from its home map, a preview follows the cursor, a click puts it down
    page.locator(f'#libAllList .libitem[data-key="{key}"]').click()
    page.wait_for_function('viewer.placing()?.fromList', timeout=60000)
    assert 'on' in page.locator(f'#libAllList .libitem[data-key="{key}"]').get_attribute('class').split()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.6, box['y'] + box['height'] / 2
    page.mouse.move(cx, cy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count)
    page.wait_for_function("document.querySelector('#dragHint').textContent.startsWith('Placed')")
    added = page.evaluate('viewer.editState().added')
    assert len(added) == 1 and added[0]['from'] == dict(package='URB_PoliceStation', level='base', actor='TheWorld.PersistentLevel.' + found[0][2]), added
    assert added[0]['actor'].endswith(found[0][2] + '_copy1') and len(added[0]['components']) == 1
    # the piece panel says where it is from
    assert 'From URB_PoliceStation' in page.locator('#details .chips').inner_text()
    # it heads the recently used pieces
    page.wait_for_function("k => viewer.library.state().recent[0]?.key === k", arg=key)
    # a copy of the copy is of the same piece of the same map; undo and redo as any piece
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count
    page.keyboard.press('Control+y')
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count)
    page.keyboard.press('p')
    assert page.locator('#library').is_hidden() and page.locator('.libitem').count() == mine
    # saved and reopened: the piece is read from its home map again, and nothing is carried
    state = page.evaluate('viewer.projectState()')
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Library smoke {RUN}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    project = page.evaluate('viewer.project().id')
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=120000)
    assert page.evaluate('viewer.projectState()') == state and page.evaluate('viewer.roots.size') == count + 1
    carried = page.evaluate('viewer.project().carried')
    assert not any(carried.values()), carried
    assert page.evaluate("[...viewer.roots.values()].filter(r => r.userData.source.foreign).length") == 1
    # the panel reopens on All maps (the scope is remembered), with the piece first under Recently used
    page.keyboard.press('p')
    assert page.locator('#libAll').is_visible()
    page.wait_for_function('viewer.library.ready() && viewer.library.state()')
    library_filters(page, 'libAll')
    page.locator('#libAllSort').select_option('recent')
    assert page.evaluate('viewer.library.shown()[0].key') == key
    page.locator('#libAllSort').select_option('name')
    page.keyboard.press('p')
    # Build: the panel says what baking does for a piece of another map; the lighting can be baked or not
    page.keyboard.press('Control+b')
    page.wait_for_selector('#buildOptions:not([hidden])')
    assert page.locator('#buildBake').is_enabled() and not page.locator('#buildBake').is_checked()
    assert '1 piece from other maps: baked, it is lit for where it stands' in page.locator('#buildBakeNote').inner_text()
    page.locator('#buildOptionsOk').click()
    page.locator('#buildModal').wait_for(state='visible')
    page.wait_for_function("!document.getElementById('buildTitle').textContent.startsWith('Building')", timeout=300000)
    assert page.locator('#buildTitle').inner_text().startswith(f'Built Library smoke {RUN}'), page.locator('#buildModal').inner_text()
    steps = build_steps(page)
    assert 'Bring the pieces from other maps' in steps and '1 piece from URB_PoliceStation' in steps, steps
    build = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", project)
    assert build['state'] == 'built' and build['package']['quick'], build      # (a baked one: test_transplant FreshLight)
    assert build['package']['foreignPieces'] == 1 and [d['map'] for d in build['package']['donors']] == ['URB_PoliceStation'], build['package']
    page.locator('#buildClose').click()
    assert not errors, errors
    page.close()


def check_library_effects(browser, url):
    """Effects and sounds of other maps in the Add panel's All maps (effects and sounds plan, stage FX4), on URB_Bar:
    their kinds, a row's picture and words, a landing's listed and not placed; an effect (moths, which Bar lacks) and a
    sound with a shared cue (a hyperwave beacon) placed, their panel and the Wave preview through the library's route;
    saved, reopened (read from their maps again) and built without baking. Only against a test server as
    check_library_all's (its --projects and --builds scratch folders, its cache's library scanned at index 9)."""
    errors = []
    page = open_viewer(browser, url, errors)
    if not page.evaluate("viewer.data.scope === 'map' && viewer.data.source.file.toLowerCase().endsWith('urb_bar.upk')"):
        return skip('library-effects', 'URB_Bar only', page, whole=True)
    page.evaluate("localStorage.removeItem('workshop.libraryView')")
    page.keyboard.press('p')
    choose(page, 'libScope', 'all')
    page.wait_for_function('viewer.library.ready()', timeout=60000)
    fx = page.evaluate("viewer.library.entries().filter(e => e.effect).length")
    assert fx > 1000, fx
    # placeable since EXP-69 (the compiler's foreign gate lists effects and sounds)
    library_filters(page, 'libAll')
    page.locator('#libAllKind').select_option('effects')
    assert page.evaluate("viewer.library.shown().length > 0 && viewer.library.shown().every(e => e.effect === 'effect' && e.placeable)")
    # (what the editor can't bring, a landing's, shows with Placeable only off)
    library_filters(page, 'libAll')
    page.locator('#libAllPlaceable').uncheck()
    # the kinds: Effects, Sounds and each of theirs, with counts
    page.locator('#libAllKind').select_option('effects')
    assert page.evaluate("viewer.library.shown().length > 0 && viewer.library.shown().every(e => e.effect === 'effect')")
    page.locator('#libAllKind').select_option('snd:Alien')
    assert page.evaluate("viewer.library.shown().every(e => e.effect === 'sound' && e.group === 'Alien')")
    page.locator('#libAllKind').select_option('all')
    # a landing's actor is listed and can't be placed, with the reason
    page.locator('#libAllFilter').fill('P_Skyranger_Idle')
    page.wait_for_selector('#libAllList .libitem.off .tag.later')
    assert page.locator('#libAllList .libitem.off .tag.later').first.inner_text() == 'Not brought'
    page.locator('#libAllList .libitem.off').first.click()
    assert "can't be placed" in page.locator('#dragHint').inner_text() and 'landing' in page.locator('#dragHint').inner_text()
    assert page.evaluate('viewer.placing()') is None
    count = page.evaluate('viewer.effectRoots.size')

    def place(words, at):
        page.locator('#libAllFilter').fill(words)
        key = page.evaluate("w => viewer.library.shown().find(e => e.effect && e.name === w && e.source.package !== 'URB_Bar')?.key", words)
        assert key, words
        row = page.locator(f'#libAllList .libitem[data-key="{key}"]')
        row.wait_for()
        entry = page.evaluate("k => viewer.library.entry(k)", key)
        # its picture is the Effects view's marker, drawn at once; its lines say what it is and where it is from
        page.wait_for_function("k => document.querySelector(`#libAllList .libitem[data-key=\"${k}\"] canvas`)?.dataset.drawn", arg=key)
        text = row.inner_text()
        assert ('Effect: ' if entry['effect'] == 'effect' else 'Sound: ') + entry['group'] in text, text
        row.click()
        page.wait_for_function('viewer.placing()', timeout=60000)
        box = page.locator('#viewport > canvas').bounding_box()
        x, y = box['x'] + box['width'] * at[0], box['y'] + box['height'] * at[1]
        page.mouse.move(x, y)
        page.wait_for_function('viewer.placing()?.ghost.visible')
        # an effect's likeness comes with the cursor (stage FXV3)
        if entry['effect'] == 'effect': page.wait_for_function('viewer.ghostLikenesses() >= 1')
        page.mouse.click(x, y)
        page.wait_for_function("document.querySelector('#dragHint').textContent.startsWith('Placed')")
        return entry

    # stage FXV3: an effect's row shows its likeness, kept by the server; the pointer on a row plays it in the pane
    page.locator('#libAllPlaceable').check()
    page.locator('#libAllKind').select_option('effects')
    page.locator('#libAllFilter').fill('Fire')
    page.wait_for_function("[...document.querySelectorAll('#libAllList .libitem canvas')].some(c => c.dataset.likeness)", timeout=120000)
    # The pane hides on its row's mouseleave. The list is drawn again whenever its size changes, which the busy row
    # under it does while the pictures in view are read and drawn; the one time the wait for the pane to hide timed out
    # (1 of 76 hovers, five pages at once), the list had been drawn again during that hover, which then put every row
    # back. Rows in view stay in place since 29 November 2026 (below); the pointer still goes on a row once the list has
    # settled: every picture in view drawn, none being read.
    page.wait_for_function("[...document.querySelectorAll('#libAllList .libitem canvas')].every(c => c.dataset.drawn)"
                           " && document.querySelector('#libAll .busyrow').hidden", timeout=120000)
    key = page.evaluate("document.querySelector('#libAllList .libitem canvas[data-likeness]').closest('.libitem').dataset.key")
    row = page.locator(f'#libAllList .libitem[data-key="{key}"]')
    row.hover()
    page.wait_for_function('!viewer.likenessPane().hidden && viewer.likenessPane().shown', timeout=60000)
    assert page.locator('#likenessPane').is_visible()
    page.mouse.move(900, 500)
    page.wait_for_function('viewer.likenessPane().hidden')
    # the list scrolled with the wheel under a pointer at rest on the row: the pane goes with the scroll, the row's tip
    # given back; and a pane still coming when the list scrolls never comes (the list put every row back as it
    # scrolled, and the row moved from under the pointer got no mouseleave: the pane stayed beside it, or came up seconds
    # later with the pointer elsewhere)
    # (the row the pointer comes to rest on may play its own once the browser says it is there: only the first row's is
    # looked for)
    handle = row.element_handle()
    row.hover()
    page.wait_for_function('!viewer.likenessPane().hidden && viewer.likenessPane().shown', timeout=60000)
    first = page.evaluate('viewer.likenessPane().shown')
    top = page.evaluate("document.getElementById('libAllList').scrollTop")
    page.mouse.wheel(0, 400)
    page.wait_for_function("t => document.getElementById('libAllList').scrollTop !== t", arg=top, timeout=5000)
    page.wait_for_function('s => viewer.likenessPane().shown !== s', arg=first, timeout=5000)
    assert handle.evaluate('r => r.dataset.tip === undefined && r.title.startsWith("Particle system: ")'), handle.evaluate('r => [r.dataset.tip, r.title]')
    page.mouse.move(900, 500)
    page.evaluate("document.getElementById('libAllList').scrollTop = 0")
    page.wait_for_function("k => document.querySelector(`#libAllList .libitem[data-key=\"${k}\"]`)", arg=key)
    # (the cause, whatever a browser then does about the hover: every row was taken out and put back each time the list
    # was drawn again; a scroll that keeps the rows in view now leaves them where they are, so the browser keeps the
    # pointer's hover on its row. This browser gives the row put back its mouseleave; the app's and others don't)
    # (the list settled first: no picture being read. A read puts the busy row up under the list, which makes the list
    # shorter and drops the farthest of the rows kept past its foot until the read is done; the scroll to 400 above
    # left reads going on a fresh cache, whose server keeps no pictures yet)
    page.wait_for_function("!viewer.library.busy() && document.querySelector('#libAll .busyrow').hidden"
                           " && [...document.querySelectorAll('#libAllList .libitem canvas')].every(c => c.dataset.drawn)", timeout=120000)
    height = page.evaluate("document.getElementById('libAllList').clientHeight")
    page.evaluate("""() => { window.__rowsOut = []; window.__rowsWatch = new MutationObserver(ms => { for (const m of ms)
      for (const n of m.removedNodes) window.__rowsOut.push(n.dataset?.key ?? null); });
      window.__rowsWatch.observe(document.querySelector('#libAllList .libwindow'), { childList: true }); }""")
    page.evaluate("document.getElementById('libAllList').scrollTop = 8")
    page.wait_for_timeout(300)
    rows_out = page.evaluate('window.__rowsWatch.disconnect(), window.__rowsOut')
    now = page.evaluate("document.getElementById('libAllList').clientHeight")
    assert rows_out == [], (rows_out, 'the list resized meanwhile' if now != height else 'the scroll took them out')
    page.evaluate("document.getElementById('libAllList').scrollTop = 0")
    row.hover(); page.mouse.wheel(0, 400)                  # (well within the 300 ms the pane waits)
    page.wait_for_timeout(2000)
    assert page.evaluate('viewer.likenessPane().shown') != first, page.evaluate('viewer.likenessPane()')
    page.mouse.move(900, 500)
    page.wait_for_function('viewer.likenessPane().hidden')
    page.evaluate("document.getElementById('libAllList').scrollTop = 0")
    # (sounds keep their marker: no likeness, no pane. The Sounds kinds list the effects that play a sound too, since
    # effects that play a sound are listed under Sounds (58c38c2b), and those keep their likeness: a sound's rows asked)
    page.locator('#libAllKind').select_option('sounds')
    sound_rows = "[...document.querySelectorAll('#libAllList .libitem')].filter(r => viewer.library.entry(r.dataset.key)?.effect === 'sound')"
    page.wait_for_function(f"{sound_rows}.length > 0 && {sound_rows}.every(r => r.querySelector('canvas').dataset.drawn)")
    assert page.evaluate(f"!{sound_rows}.some(r => r.querySelector('canvas').dataset.likeness)")
    first = page.locator(f'#libAllList .libitem[data-key="{page.evaluate(f"{sound_rows}[0].dataset.key")}"]')
    first.hover()
    # (a row whose likeness the pane is to show takes the row's tip at once, on the pointer's arrival, the pane coming
    # after: a sound's row has taken none)
    assert first.evaluate('row => row.dataset.tip === undefined'), first.evaluate('row => [row.dataset.tip, row.title]')
    assert page.evaluate('viewer.likenessPane().hidden')
    page.mouse.move(900, 500)
    page.locator('#libAllPlaceable').uncheck()
    page.locator('#libAllKind').select_option('all')
    page.locator('#libAllFilter').fill('')

    moths = place('P_Moths_Wandering', (0.45, 0.5))
    beacon = place('HyperWaveBeacon', (0.6, 0.55))
    assert page.evaluate('viewer.effectRoots.size') == count + 2
    added = page.evaluate('viewer.editState().added')
    assert sorted((a['kind'], a['from']['package']) for a in added) == [('effect', moths['source']['package']), ('sound', beacon['source']['package'])], added
    assert all(not a.get('components') for a in added)
    # selected once placed, which shows the Effects view (as a paste of the map's own does)
    assert page.evaluate('viewer.effectsOn()')
    page.keyboard.press('p')
    sound = page.evaluate("[...viewer.effectRoots.values()].find(r => r.userData.source.added && r.userData.source.kind === 'sound').userData.source.id")
    page.evaluate(f'viewer.pickEffect({sound!r})')
    info = page.locator('#effectPanel').inner_text()
    assert f"of {beacon['source']['package']}" in info and 'the Build brings it into this map' in info, info
    # the Wave preview plays the beacon's wave from its own map (/library/wave.ogg)
    wave = page.locator('#effectWaves button[data-wave]').first
    assert wave.is_enabled(), page.locator('#effectWaves').inner_html()
    wave.click()
    page.wait_for_function("viewer.wave() && ['playing', 'failed'].includes(viewer.wave().state)", timeout=15000)
    assert page.evaluate('viewer.wave().state') == 'playing', page.evaluate('viewer.wave()')
    page.evaluate('viewer.stopWave()')
    # a copy of the copy is another copy of the same map's sound
    page.evaluate('document.activeElement?.blur()')
    page.keyboard.press('Control+c')
    assert 'Copied 1 sound' in page.locator('#dragHint').inner_text(), page.locator('#dragHint').inner_text()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.5, box['y'] + box['height'] * 0.6
    page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.effectRoots.size === n + 3', arg=count)
    copy = page.evaluate('viewer.gizmo.active')
    assert page.evaluate('id => viewer.effectRoots.get(id).userData.source.added.from.package', copy) == beacon['source']['package']
    page.evaluate('document.activeElement?.blur()')
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.effectRoots.size') == count + 2
    page.evaluate('viewer.pickEffect(null)')
    # saved and reopened: each read from its map again, nothing carried
    state = page.evaluate('viewer.projectState()')
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Library effects smoke {RUN}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    project = page.evaluate('viewer.project().id')
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=120000)
    assert page.evaluate('viewer.projectState()') == state
    carried = page.evaluate('viewer.project().carried')
    assert not any(carried.values()), carried
    assert page.evaluate("[...viewer.effectRoots.values()].filter(r => r.userData.source.added?.base?.foreign).length") == 2
    # Build: the step says what comes from which map
    page.keyboard.press('Control+b')
    page.wait_for_selector('#buildOptions:not([hidden])')
    page.locator('#buildOptionsOk').click()
    page.locator('#buildModal').wait_for(state='visible')
    page.wait_for_function("!document.getElementById('buildTitle').textContent.startsWith('Building')", timeout=300000)
    assert page.locator('#buildTitle').inner_text().startswith(f'Built Library effects smoke {RUN}'), page.locator('#buildModal').inner_text()
    steps = build_steps(page)
    assert 'Bring the pieces from other maps' in steps and '2 effects and sounds from' in steps, steps
    build = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", project)
    assert build['state'] == 'built' and build['package']['foreignEffects'] == 2, build['package']
    assert sorted(d['map'] for d in build['package']['donors']) == sorted([moths['source']['package'], beacon['source']['package']])
    page.locator('#buildClose').click()
    assert not errors, errors
    page.close()


def check_library_assembly(browser, url):
    """An assembly of another map from All maps (a car: its body, glass and parts are one entry): placed as one, its
    parts linked to each other and not to the car they come from, saved and reopened. Only against a test server as
    check_library_all's, whose scanned library has such an entry that can be placed and that the open map lacks; a
    ladder of another map, if the library has one to place, is placed too and keeps to the grid. Returns what it
    placed."""
    errors = []
    page = open_viewer(browser, url, errors)
    if not page.evaluate('viewer.data.scope === "map" && !viewer.data.preview'): return skip('library-assembly', 'needs a map, not a preview', page, whole=True)
    count = page.evaluate('viewer.roots.size')
    page.keyboard.press('p')
    choose(page, 'libScope', 'all')
    page.wait_for_function('viewer.library.ready()', timeout=60000)
    done = {}
    box = page.locator('#viewport > canvas').bounding_box()
    spots = dict(car=(0.6, 0.5), door=(0.45, 0.6), ladder=(0.7, 0.65))
    for family in ('car', 'door', 'ladder'):
        entry = page.evaluate("""f => viewer.library.entries().find(e => e.placeable && !e.here && e.family === f
            && (f === 'ladder' || e.assembly)) ?? null""", family)
        if entry is None: continue
        key, parts = entry['key'], (entry.get('assembly') or dict(members=1))['members']
        page.locator('#libAllFilter').fill(entry['name'])
        at = page.evaluate('k => viewer.library.shown().findIndex(e => e.key === k)', key)
        assert at >= 0, entry['name']
        scroll_to_entry(page, at)
        row = page.locator(f'#libAllList .libitem[data-key="{key}"]')
        row.wait_for()
        if parts > 1: assert f'{parts} pieces placed as one' in row.get_attribute('title')
        before = set(page.evaluate('viewer.editState().added.map(a => a.id)'))
        row.click()
        page.wait_for_function('viewer.placing()?.fromList', timeout=120000)
        cx, cy = box['x'] + box['width'] * spots[family][0], box['y'] + box['height'] * spots[family][1]
        page.mouse.move(cx, cy)
        page.wait_for_function('viewer.placing()?.ghost.visible')
        page.mouse.click(cx, cy)
        page.wait_for_function("document.querySelector('#dragHint').textContent.startsWith('Placed')")
        added = [a for a in page.evaluate('viewer.editState().added') if a['id'] not in before]
        # one record for each part, each from its own actor of the home map
        assert len(added) == parts, (family, len(added), parts)
        assert {a['from']['package'] for a in added} == {entry['source']['package']}, (added, entry['source'])
        assert len({a['from']['actor'] for a in added}) == parts and len({a['actor'] for a in added}) == parts
        if parts > 1:
            # the parts share one link tag of this copy, so they move, copy and delete as one
            tags = {a.get('prefab') for a in added}
            assert len(tags) == 1 and re.match(r'copy\d+:', next(iter(tags)) or ''), tags
        if family == 'car':
            # the body's partner is the glass of this copy, not the home map's
            partners = [a['partner'] for a in added if a.get('partner')]
            assert partners and all(p in {a['actor'] for a in added} for p in partners), partners
        # it is of its family for the page's rules too: it stands on this map's tile grid as on its own
        assert page.evaluate("""n => { const picked = viewer.gizmo.picks().ids; return picked.length >= n; }""", parts)
        done[family] = dict(name=entry['name'], package=entry['source']['package'], parts=parts)
    if not done: return skip('library-assembly', 'no assembly of another map could be placed', page, whole=True)
    page.keyboard.press('p')
    total = page.evaluate('viewer.roots.size')
    assert total > count
    state = page.evaluate('viewer.projectState()')
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, 'Library assembly smoke %d' % page.evaluate('Date.now() % 100000'))   # a name of its own, run after run
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=120000)
    assert page.evaluate('viewer.projectState()') == state and page.evaluate('viewer.roots.size') == total
    assert not any(page.evaluate('viewer.project().carried').values())
    assert errors == [], errors
    page.close()
    return done


def check_library_flares(browser, url):
    """Lens flares of other maps and in a prefab (effects and sounds plan, stage FX6b), on URB_Bar against a test
    server started with --family flare, --projects and --builds scratch folders, its cache's library scanned at index
    10: All maps lists them under Lens flares, each row with the view's star and its template; one of another map
    (a hyperwave beacon's glare) is placed, its panel naming its map; it and one of Bar's own are saved as a prefab
    (two flare pieces, two donors), which is placed; the project is saved, reopened and built without baking, the
    step naming the lens flare brought."""
    errors = []
    page = open_viewer(browser, url, errors, expected=(409, 422))
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && viewer.data.source.file.toLowerCase().endsWith('urb_bar.upk')"
                         " && Boolean(viewer.families()?.families?.flare?.builds)"):
        return skip('library-flares', 'needs URB_Bar (not a preview) on a server that builds lens flares', page, whole=True)
    page.evaluate("localStorage.removeItem('workshop.libraryView')")
    page.keyboard.press('p')
    choose(page, 'libScope', 'all')
    page.wait_for_function('viewer.library.ready()', timeout=60000)
    if not page.evaluate("viewer.library.entries().some(e => e.effect === 'flare')"):
        return skip('library-flares', 'the library lists no lens flare (scan it again: viewer.py library scan)', page, whole=True)
    library_filters(page, 'libAll')
    page.locator('#libAllPlaceable').uncheck()
    page.locator('#libAllKind').select_option('flares')
    shown = page.evaluate("viewer.library.shown().map(e => ({ effect: e.effect, kind: e.kind, blocked: e.blocked, name: e.name }))")
    assert len(shown) > 10 and all(e['effect'] == 'flare' and e['kind'] == 'flare:Lens flare' for e in shown), shown[:3]
    assert re.match(r'Lens flares \(\d+\)', page.locator('#libAllKind option:checked').inner_text())
    # one that rides on another actor is listed and can't be placed
    assert any(e['blocked'] == 'unavailable' for e in shown)
    page.locator('#libAllFilter').fill('LF_Hyperwave_Beacon')
    key = page.evaluate("viewer.library.shown().find(e => e.effect === 'flare' && e.source.package !== 'URB_Bar')?.key")
    assert key
    entry = page.evaluate('k => viewer.library.entry(k)', key)
    row = page.locator(f'#libAllList .libitem[data-key="{key}"]')
    row.wait_for()
    page.wait_for_function("k => document.querySelector(`#libAllList .libitem[data-key=\"${k}\"] canvas`)?.dataset.drawn", arg=key)
    assert 'Lens flare · FX_Lens_Flares' in row.inner_text() and 'Flare template: FX_Lens_Flares.LF_Hyperwave_Beacon' in row.get_attribute('title'), row.inner_text()
    count = page.evaluate('viewer.effectRoots.size')
    row.click()
    page.wait_for_function('viewer.placing()', timeout=60000)
    box = page.locator('#viewport > canvas').bounding_box()
    x, y = box['x'] + box['width'] * 0.45, box['y'] + box['height'] * 0.5
    page.mouse.move(x, y)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(x, y)
    page.wait_for_function("document.querySelector('#dragHint').textContent.startsWith('Placed')")
    assert page.evaluate('viewer.effectRoots.size') == count + 1 and page.evaluate('viewer.effectsOn()')
    added, = page.evaluate('viewer.editState().added')
    assert (added['kind'], added['from']['package']) == ('flare', entry['source']['package']) and 'flare' not in added and 'components' not in added, added
    page.keyboard.press('p')
    foreign = page.evaluate("[...viewer.effectRoots.values()].find(r => r.userData.source.added).userData.source.id")
    page.evaluate('id => viewer.pickEffect(id)', foreign)
    info = page.locator('#effectPanel').inner_text()
    assert f"of {entry['source']['package']}" in info and 'with the flare template it needs' in info, info
    # it and one of Bar's own as a prefab: two flare pieces, two donors
    own = page.evaluate("[...viewer.effectRoots.values()].map(r => r.userData.source).find(o => o.kind === 'flare' && !o.added && !o.stream && o.can?.copy).id")
    page.evaluate('([a, b]) => { viewer.pickEffect(a); viewer.pickEffect(b, true); }', [foreign, own])
    records = page.evaluate("(() => { const r = viewer.prefabRecords(); return { pieces: r.pieces, left: r.left, counts: r.counts, donors: r.donors }; })()")
    assert records['left'] == [] and records['counts']['flares'] == 2 and records['counts']['pieces'] == 0, records
    assert sorted(d['package'] for d in records['donors']) == sorted(['URB_Bar', entry['source']['package']])
    saved = page.evaluate("n => viewer.savePrefab(n).then(s => ({ id: s.id, revision: s.revision }))", f'Smoke flares {RUN}')
    listed = page.evaluate("fetch('/prefabs.json').then(r => r.json())")['prefabs']
    prefab, = [p for p in listed if p['id'] == saved['id']]
    assert (prefab['pieces'], prefab['effects'], prefab['sounds'], prefab['flares']) == (0, 0, 0, 2), prefab
    doc = page.evaluate('id => viewer.prefabApi.load(id)', saved['id'])
    assert doc['schemaVersion'] == 13 and all(sorted(p) == ['actor', 'from', 'kind', 'location', 'rotation'] and p['kind'] == 'flare' for p in doc['pieces']), doc['pieces']
    page.keyboard.press('p')
    choose(page, 'libScope', 'prefabs')
    page.wait_for_selector('#prefabList .libitem')
    item = page.locator('#prefabList .libitem', has_text=f'Smoke flares {RUN}')
    assert '2 lens flares' in item.get_attribute('title'), item.get_attribute('title')
    fxs = page.evaluate('viewer.effectRoots.size')
    item.click()
    page.wait_for_function('viewer.placing()?.fromList', timeout=180000)
    px, py = box['x'] + box['width'] * 0.6, box['y'] + box['height'] * 0.6
    page.mouse.move(px, py)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(px, py)
    page.wait_for_function('n => viewer.effectRoots.size === n + 2', arg=fxs)
    added = page.evaluate('viewer.editState().added')
    assert [a['kind'] for a in added] == ['flare'] * 3 and sorted({a['from']['package'] for a in added}) == sorted(['URB_Bar', entry['source']['package']]), added
    page.keyboard.press('p')
    page.evaluate('viewer.pickEffect(null)')
    state = page.evaluate('viewer.projectState()')
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Library flares smoke {RUN}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    project = page.evaluate('viewer.project().id')
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=120000)
    assert page.evaluate('viewer.projectState()') == state and not any(page.evaluate('viewer.project().carried').values())
    assert page.evaluate("[...viewer.effectRoots.values()].filter(r => r.userData.source.added && r.userData.source.kind === 'flare').length") == 3
    page.keyboard.press('Control+b')
    page.wait_for_selector('#buildOptions:not([hidden])')
    page.locator('#buildOptionsOk').click()
    page.locator('#buildModal').wait_for(state='visible')
    page.wait_for_function("!document.getElementById('buildTitle').textContent.startsWith('Building')", timeout=600000)
    assert page.locator('#buildTitle').inner_text().startswith(f'Built Library flares smoke {RUN}'), page.locator('#buildModal').inner_text()
    steps = build_steps(page)
    assert f"1 lens flare from {entry['source']['package']}" in steps, steps
    build = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", project)
    donor, = build['package']['donors']
    assert build['state'] == 'built' and donor['map'] == entry['source']['package'] and donor['effects'] == 1, build['package']
    page.locator('#buildClose').click()
    page.evaluate('id => viewer.prefabApi.remove(id)', saved['id'])
    assert not errors, errors
    page.close()
