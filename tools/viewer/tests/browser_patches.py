"""The Patches view in the browser (the patch levels plan, Parts C and D), on a test server: run through
browser_smoke.py --only patches (it opens the blank multiplayer map, URB_Bar, Nuked City, the Police Station and
COverseer_TheBarrens, each on a page of its own: the server exports a map the first time; the test server's
--projects is a scratch folder, where Part D's project is saved).

On a map whose missions stream no Long War patch level (CB2_MP_Blank) the Views list has no Patches row and Shift+P
does nothing. On the Bar: the row (Shift+P) and its list, the header's mission's two Long War levels (patch_bar
picked, its 15 hidden cover blocks, 2 hidden ladders and 8 rework areas counted, its 3 lights in a line of their own,
its script's three changes in words with their counts, the fences' change marked for the 3 fences no rework area
holds) and the landing intro named at its foot; the level isolated (the map dimmed, its blocks and ladders in their
colours, its areas drawn); a click on a dumpster's hidden cover block picks it through the dimmed dumpster, the piece
panel's Long War patch section saying it adds nothing the dumpster does not give, and Ctrl and the wheel's list there
holding the block and the areas around it; a click beside the parts lets it go; the fences' change picked in the list
outlines its nine fences, the panel saying its sentence, what it looks for and the rule 9 line; Escape lets it go; a
rework area picked (what it holds counted by kind); Ctrl+C says a part isn't copied and Delete takes the block out,
Ctrl+Z bringing it back; the whole script of patch_hide_randomized_objects as one row, its moves out of play saying no
turn; a piece of the map picked another way takes the view off, and so does Shift+P. Out of the view, a picked block's
section has Show in the Patches view, which opens the view with its level picked and the block kept; it carries no
Mission script chip, and Save as prefab and Mirror are dimmed with their refusals. On the Barrens: a change that
removes 13 pieces by name draws them as ghosts. On the Police Station: the low cover block over the flipped sedan adds
nothing the sedan does not give (rule 8 for a low block).

Part D (check_patch_edits): on the Bar a hidden cover block picked in the view takes the pieces' gizmo (its chip's
tip says it is edited in the Patches view; Size, Save as prefab and Mirror dimmed with the reason, Mirror and Ctrl+C
refused with their hints; with area 11 deleted the dumpsters' change says what it did and names the blocks it no
longer runs for);
its X arrow dragged moves it freely with Snap off (undone) and in steps of 24 with Snap fine; Delete takes it out (the
list's edit row, its record), Ctrl+Z brings it back; a rework area picked takes its view gizmo and its white reach
handle: the handle dragged sizes its reach in Snap's steps, the arrow moves it, R and ] say it isn't turned, Reach
typed sizes it, the panel's Delete takes it out and Ctrl+Z brings it back; patch_bar unticked draws none of its parts,
in the view or out of it with Hide patch helpers unticked, and ticked again draws them; All off sets Clear map's patch
levels part and dims the ticks, Ctrl+Z puts it back; the project saved with patch_hide_randomized_objects off and
reopened has the same state."""

import re
import time

PL = 'TheWorld.PersistentLevel.'
# the hints of the controls a part refuses (patch_rules.js PATCH_HINTS)
NOT_COPIED = "A Long War level's part isn't copied: add your own from the Add panel"
NOT_MIRRORED = "Not mirrored: a Long War level's part is moved, turned or deleted, never mirrored"
NOT_SIZED = "a Long War level's part keeps its own size"
NOT_TURNED = "A rework area isn't turned: the game reads it unturned"

FENCES = 'SeqAct_SetLOSBlocking_0'


def helpers(page, hide):
    """View options' Hide patch helpers (its panel need not be open)."""
    page.evaluate("on => { const c = document.querySelector('#hideHelpers'); c.checked = on; c.dispatchEvent(new Event('change')); }", hide)


def _rows(page):
    return page.evaluate('viewer.patches().rows')


def check_patches(browser, url, open_viewer):
    errors = []
    base = url.split('?')[0]
    out = {}
    # ---- a map with no patch level: no row, no key
    page = open_viewer(browser, base + '?map=CB2_MP_Blank', errors)
    if page.evaluate('viewer.data.name').lower() == 'cb2_mp_blank':
        s = page.evaluate('viewer.patches()')
        assert not s['served'] and not s['shown'], s
        assert page.locator('#editPatches').is_hidden()
        page.mouse.click(800, 500)
        page.keyboard.press('Shift+P')
        assert not page.evaluate('viewer.patches().on')
        out['blank'] = 'no row'
    page.close()

    # ---- the Bar
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    s = page.evaluate('viewer.patches()')
    assert s['served'] and s['shown'] and not s['on'], s
    # its row in the Views list, picked as a hand picks it (across from the button at its height, then down)
    b = page.locator('#viewsButton').bounding_box()
    page.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)
    r = page.locator('#editPatches').bounding_box()
    page.mouse.move(r['x'] + 30, b['y'] + b['height'] / 2, steps=12)
    page.mouse.move(r['x'] + 30, r['y'] + r['height'] / 2, steps=13)
    page.mouse.click(r['x'] + 30, r['y'] + r['height'] / 2)
    page.wait_for_function('viewer.patches().on && viewer.patches().actions', timeout=20000)
    assert page.locator('#viewsIcon').get_attribute('href') == '#i-patch'
    assert page.locator('#editPatches').get_attribute('aria-pressed') == 'true'
    page.keyboard.press('Shift+P'); page.keyboard.press('Shift+P')      # (its key: off and on again)
    page.wait_for_function('viewer.patches().on')
    s = page.evaluate('viewer.patches()')
    assert s['level'] == 'patch_bar', s['level']
    # the list
    rows = s['rows']
    levels = [x['level'] for x in rows if x['level']]
    assert levels == ['patch_bar', 'patch_hide_randomized_objects', 'CIN_DropshipIntros'], levels
    counts = {x['text']: x['value'] for x in rows if not x['level'] and not x['change']}
    assert counts.get('Hidden cover blocks') == '15' and counts.get('Hidden ladders') == '2' and counts.get('Rework areas') == '8', counts
    assert '3 working lights: they light nothing in the game' in counts, counts
    changes = [(x['text'], x['value'], x['warn'], x['tick']['checked']) for x in rows if x['change'] and x['change'] != 'script']
    assert changes == [('When one dumpster piece in each of 2 rework areas is destroyed, its hidden cover block goes with it', '2', False, True),
                       ('Stretches 2 ladders a little so the game links them again', '2', False, True),
                       ('Every metal fence piece stops blocking sight', '3 of 9 outside', True, True)], changes
    head = next(x for x in rows if x['change'] == 'script')         # (the script's own tick, Part E)
    assert head['text'] == 'What its script does' and head['tick'] == dict(head['tick'], checked=True, disabled=False, mixed=False), head
    assert rows[0]['value'].startswith('25 parts') and rows[0]['on'], rows[0]
    intro = next(x for x in rows if x['level'] == 'CIN_DropshipIntros')
    assert intro['button'] is None, intro
    # the level isolated: the map dimmed, the blocks and ladders in their colours, the areas drawn
    looks = s['looks']
    assert looks.get('block') == 15 and looks.get('ladder') == 2 and looks.get('dim', 0) > 500 and 'target' not in looks, looks
    assert s['areas'] and s['panel']['title'] == 'patch_bar' and 'Its script makes 3 changes as the map loads.' in s['panel']['text'], s['panel']
    # a click on the dumpster's hidden cover block picks it through the dimmed dumpster
    block = page.evaluate("""() => { const o = viewer.data.streams.patch_bar.objects.find(x => x.actor.endsWith('.XComLevelActor_3'));
                                     return { id: o.id, at: o.location }; }""")
    page.evaluate("""p => { viewer.controls.target.set(p[0], p[2], p[1]); viewer.camera.position.set(p[0] + 300, p[2] + 700, p[1] + 420);
                            viewer.controls.update(); viewer.camera.updateMatrixWorld(); }""", block['at'])
    page.wait_for_timeout(300)
    x, y = page.evaluate('p => viewer.clientAt(p)', [block['at'][0], block['at'][1], block['at'][2] + 40])
    kinds = {c['kind'] for c in page.evaluate('([x, y]) => viewer.patchPartsAt(x, y)', [x, y])}
    assert kinds == {'piece', 'patch-area'}, kinds
    page.mouse.move(x, y); page.mouse.click(x, y)
    page.wait_for_timeout(300)
    assert page.evaluate('viewer.gizmo.active') == block['id'], page.evaluate('viewer.gizmo.active')
    box = page.evaluate('viewer.patches().box')
    assert box and box['level'] == 'patch_bar' and not box['show'], box
    assert 'Hidden cover block · High cover · 2 × 2 tiles' in box['text'] and 'Inside the dumpster: it adds nothing the dumpster does not give.' in box['text'], box
    # (Part E's polish: what the part is, its edit and its script; the standing explanation is the section's how-to note)
    assert 'not changed' not in box['text'] and 'other maps that stream it' in page.locator('#patchBoxHow').text_content(), box
    assert page.evaluate('viewer.patches().panel') is None          # (the piece panel shows it)
    # Ctrl+C says a part isn't copied; Delete takes it out of this map's copy of the level, Ctrl+Z brings it back
    page.keyboard.press('Control+c')
    assert page.evaluate('viewer.changes().total') == 0 and page.locator('#dragHint').inner_text() == NOT_COPIED
    page.keyboard.press('Delete')
    assert page.evaluate('viewer.changes().deleted') == 1
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.changes().total') == 0
    page.evaluate('id => viewer.select(id)', block['id'])
    # a click beside the parts (the sky over the map) lets it go
    page.evaluate("""p => { viewer.camera.position.set(p[0] + 300, p[2] + 400, p[1] + 420); viewer.controls.target.set(p[0] + 300, p[2] + 900, p[1] + 3000);
                            viewer.controls.update(); viewer.camera.updateMatrixWorld(); }""", block['at'])
    page.wait_for_timeout(300)
    assert page.evaluate('viewer.patchPartsAt(800, 300)') == []
    page.mouse.click(800, 300)
    page.wait_for_timeout(200)
    assert page.evaluate('viewer.gizmo.active') in (None, ''), (page.evaluate('viewer.gizmo.active'), page.evaluate('viewer.patchPartsAt(800, 300)'),
                                                                page.evaluate("document.querySelector('#dragHint').textContent"),
                                                                page.evaluate('document.elementFromPoint(800, 300).id'))
    # the fences' change picked in the list: its nine fences outlined, the panel's words
    page.click('#viewsButton')
    page.locator(f'#patchesFlyout [data-change="{FENCES}"]').click()
    page.wait_for_function('viewer.patches().outlined > 0')
    s = page.evaluate('viewer.patches()')
    assert s['change'] == dict(level='patch_bar', id=FENCES) and len(s['targets']) == 9 and s['outlined'] >= 9, (s['change'], s['targets'], s['outlined'])
    assert s['looks'].get('target', 0) >= 9 and 'gone' not in s['looks'], s['looks']
    assert next(x for x in s['rows'] if x['change'] == FENCES)['on']
    panel = s['panel']
    assert panel['title'] == "A change of patch_bar's script" and panel['sub'] == 'Runs as the map loads', panel
    for words in ('Every metal fence piece stops blocking sight', 'every ARC_MetalFence', 'Chosen by kind',
                  '3 of 9 lie in no rework area: unchanged in the game', 'Script steps9', 'Set LOS Blocking'):
        assert words in panel['text'], (words, panel['text'])
    out['outlined'] = len(s['targets'])
    page.mouse.click(1000, 22)                  # (the list let go)
    page.keyboard.press('Escape')
    s = page.evaluate('viewer.patches()')
    assert s['change'] is None and s['outlined'] == 0 and s['panel']['title'] == 'patch_bar', s
    # a rework area picked: its panel, what it holds counted by kind
    page.evaluate("viewer.pickPatchArea('TheWorld.PersistentLevel.XComRebuildWorldDataVolume_11')")
    panel = page.evaluate('viewer.patches().panel')
    assert panel['title'] == 'Rework area 11' and 'Its script chooses by it:' in panel['text'], panel
    page.evaluate("viewer.pickPatchArea('TheWorld.PersistentLevel.XComRebuildWorldDataVolume_12')")
    held = re.search(r'It holds (\d+) parts? of the level: ([^.]*)\.', page.evaluate('viewer.patches().panel.text'))
    assert held and re.fullmatch(r'\d+ [a-z ]+(, \d+ [a-z ]+)*( and \d+ [a-z ]+)?', held.group(2)), page.evaluate('viewer.patches().panel.text')
    assert sum(int(n) for n in re.findall(r'(\d+) ', held.group(2))) == int(held.group(1)), held.group(0)
    for n, kind in re.findall(r'(\d+) ([a-z ]+?)(?=, | and |$)', held.group(2)):
        assert (n == '1') != kind.endswith('s'), held.group(0)          # (each kind counted and made plural)
    out['held'] = held.group(0)
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.patches().area') is None
    # the whole script of patch_hide_randomized_objects: one row, what could be read of it under it
    page.evaluate("viewer.pickPatchLevel('patch_hide_randomized_objects')")
    rows = _rows(page)
    whole = next(x for x in rows if x['change'] == 'script')
    assert whole['text'] == 'Its script', whole
    assert sum(1 for x in rows if x['change'] and x['change'] != 'script') == 11
    assert page.evaluate('viewer.patches().looks').get('dim', 0) > 500
    # its moves out of play say no turn (a turn under the map is of no use)
    moves = [x['text'] for x in rows if x['text'].startswith('Moves ')]
    assert moves and all(t.endswith('under the map, out of play') for t in moves), moves
    assert not any('turn' in x['text'] for x in rows), [x['text'] for x in rows]
    page.evaluate("viewer.pickPatchLevel('patch_bar')")
    # a piece of the map picked another way takes the view off
    piece = page.evaluate("viewer.data.objects.find(o => o.actorClass === 'XComDestructibleActor').id")
    page.evaluate('id => viewer.select(id)', piece)
    assert not page.evaluate('viewer.patches().on')
    assert 'dim' not in page.evaluate('viewer.patches().looks')
    # (a piece of the map: Save as prefab and Mirror as they are)
    refused = page.evaluate('viewer.patches().refused')
    assert not any(b['dim'] for b in refused.values()) and refused['mirrorX']['title'].startswith('Mirror X (Alt+X)'), refused
    # out of the view: a picked block's section opens the view with its level picked, the block kept; Save as prefab
    # and Mirror dimmed on it there too, and no Mission script chip (its section names the change of its own script)
    page.evaluate('viewer.select(null)')
    helpers(page, False)
    page.evaluate('id => viewer.select(id)', block['id'])
    chip = page.locator('#details .chip.warn').first.text_content()
    assert chip.startswith('Long War patch'), chip
    assert page.evaluate("viewer.data.streams.patch_bar.objects.find(x => x.actor.endsWith('.XComLevelActor_3')).referencedBy.length") > 0
    assert 'Mission script' not in page.locator('#details').inner_text()
    refused = page.evaluate('viewer.patches().refused')
    assert refused['selectionPrefab'] == dict(dim=True, title=NOT_COPIED) and refused['mirrorZ'] == dict(dim=True, title=NOT_MIRRORED), refused
    page.evaluate("document.querySelector('#selectionPrefab').click()")
    assert _hint(page) == NOT_COPIED and page.locator('#prefabDialog').is_hidden(), _hint(page)
    page.evaluate("document.querySelector('#mirrorY').click()")
    assert _hint(page) == NOT_MIRRORED, _hint(page)
    box = page.evaluate('viewer.patches().box')
    assert box and box['show'], box
    page.locator('#patchShow').click()
    s = page.evaluate('viewer.patches()')
    assert s['on'] and s['level'] == 'patch_bar' and page.evaluate('viewer.gizmo.active') == block['id'], (s['on'], s['level'])
    page.keyboard.press('Escape'); page.keyboard.press('Shift+P')
    assert not page.evaluate('viewer.patches().on')
    helpers(page, True)
    assert page.evaluate('viewer.changes().total') == 0
    assert not errors, errors
    page.close()

    out['missions'] = check_patch_missions(browser, base, open_viewer)

    # ---- the Barrens: a change that removes pieces by name draws them as ghosts
    page = open_viewer(browser, base + '?map=COverseer_TheBarrens', errors)
    if page.evaluate('viewer.data.name').lower() == 'coverseer_thebarrens':
        page.evaluate('viewer.setPatchesShown(true)')
        page.wait_for_function('viewer.patches().on && viewer.patches().actions', timeout=20000)
        page.evaluate("viewer.pickPatchLevel('patch_clean_overseer_barrens')")
        row = next(x for x in _rows(page) if x['text'] == 'Removes 13 pieces by name')
        page.evaluate('id => viewer.pickPatchChange(id)', row['change'])
        s = page.evaluate('viewer.patches()')
        assert len(s['targets']) == 13 and s['looks'].get('gone', 0) >= 13 and 'target' not in s['looks'], (s['targets'], s['looks'])
        out['ghosts'] = s['looks']['gone']
    assert not errors, errors
    page.close()

    # ---- the Police Station: a low cover block over the flipped sedan, which fills the tiles at its foot, adds nothing
    # (rule 8 for a low block, EXP-137: its columns counted by the tile at its foot, not the storey over it)
    page = open_viewer(browser, base + '?map=URB_PoliceStation', errors)
    if page.evaluate('viewer.data.name').lower() == 'urb_policestation' and page.evaluate("Boolean(viewer.data.streams?.patch_policestation)"):
        page.evaluate("viewer.setPatchesShown(true, 'patch_policestation')")
        page.wait_for_function('viewer.patches().on', timeout=20000)
        sedan = page.evaluate("viewer.data.streams.patch_policestation.objects.find(x => x.actor.endsWith('.XComLevelActor_2')).id")
        page.evaluate('id => viewer.select(id)', sedan)
        box = page.evaluate('viewer.patches().box')
        assert box and 'it adds nothing' in box['text'] and 'Adds cover' not in box['text'], box
        out['low block'] = box['text']
    assert not errors, errors
    page.close()
    out.update(check_patch_edits(browser, base, open_viewer))
    out.update(check_patch_switches(browser, base, open_viewer))
    return out


def check_patch_missions(browser, base, open_viewer):
    """Nuked City (B34): the Terror car's level and a crash's level each survive a trip to the other mission."""
    errors = []
    page = open_viewer(browser, base + '?map=CSmallScout_NukedCity', errors)
    shared, terror, crash = 'patch_nukedcity', 'patch_clean_nukedcity', 'patch_hide_randomized_objects'
    mission = page.locator('#mission')
    records = page.evaluate('viewer.data.missions.map(m => m.streams ?? [])')
    if not all(any(level in streams for streams in records) for level in (shared, terror, crash)):
        page.close()
        return 'Nuked City patch levels unavailable'
    terror_id, crash_id = (str(next(i for i, streams in enumerate(records) if level in streams)) for level in (terror, crash))
    mission.select_option(terror_id)
    car = page.evaluate("""level => viewer.data.streams[level].objects.find(o =>
      viewer.data.meshes[o.mesh]?.name.includes('MercSUVTipped')).id""", terror)
    page.evaluate('id => viewer.select(id)', car)
    page.locator('#patchShow').click()
    page.wait_for_function('viewer.patches().on && viewer.patches().actions')

    def check(level):
        state = page.evaluate('viewer.patches()')
        assert state['on'] and state['level'] == level, (level, state['level'])
        assert [r['level'] for r in state['rows'] if r['level'] and r['on']] == [level]
        areas = next(r['value'] for r in state['rows'] if r['text'] == 'Rework areas')
        assert state['areas'] and int(areas) == page.evaluate('l => viewer.data.streams[l].rebuildSpheres.length', level)
        return int(areas)

    count = check(terror)
    mission.select_option(crash_id)
    check(shared)
    assert not page.evaluate('viewer.gizmo.active')
    # A part of the shared level still exists on Terror, but is no longer in the isolated level.
    page.evaluate('level => viewer.select(viewer.data.streams[level].objects[0].id)', shared)
    assert page.evaluate('viewer.patches().editable')
    mission.select_option(terror_id)
    assert check(terror) == count
    assert not page.evaluate('viewer.gizmo.active')
    mission.select_option(crash_id)
    page.evaluate('level => viewer.pickPatchLevel(level)', crash)
    page.evaluate("viewer.pickPatchArea('TheWorld.PersistentLevel.XComRebuildWorldDataVolume_0')")
    assert page.evaluate('viewer.patches().areaGizmo.enabled')
    mission.select_option(terror_id)
    check(terror)
    assert page.evaluate('!viewer.patches().area && !viewer.patches().areaGizmo.enabled')
    mission.select_option(crash_id)
    check(crash)
    # An explicit choice on Terror wins over the remembered one, without changing the crash's choice.
    mission.select_option(terror_id)
    page.evaluate('level => viewer.pickPatchLevel(level)', shared)
    mission.select_option(crash_id)
    check(crash)
    mission.select_option(terror_id)
    check(shared)
    assert page.evaluate('viewer.changes().total') == 0
    assert not errors, errors
    page.close()
    return dict(terrorAreas=count, crashLevel=crash)


def _hint(page):
    return page.locator('#dragHint').inner_text()


DUMPSTERS = 'SeqAct_AddDestructibleActorEvent_2'
DUMPSTERS_WORDS = 'When one dumpster piece in each of 2 rework areas is destroyed, its hidden cover block goes with it'
RUNS_1 = 'It runs for XComLevelActor_1, which the project keeps; for XComLevelActor_3, which the project deletes, it does nothing.'
KEPT_BOTH = ('It also names XComLevelActor_1 and XComLevelActor_3, which the project keeps: they stay when one dumpster piece in each '
             'of 2 rework areas is destroyed.')
FENCES_OFF = 'Off: the metal fence pieces block sight as Firaxis built them.'
SCRIPT_OFF = 'Off: none of its script runs as the map loads, and the level brings its parts alone.'


def check_patch_switches(browser, base, open_viewer):
    """Part E: on the Bar the fences' change switched off by its tick (dimmed, the script's tick a dash, the level's
    line "2 of 3 changes", the hint's sentence), picked off (nothing outlined, no ghost, what it would take standing in
    its own look, the panel's Off and sentence) and on by the panel's On, off by Delete on it picked and back by Ctrl+Z;
    the dumpster blocks' change kept running with one block deleted (rule 1 as played, EXP-141: its tick on, no
    warning; the hint, its row's title, its panel and the level's say it runs for the other block and does nothing for
    the deleted one), and the same with the delete undone; the whole script off by its tick (every change's tick dimmed with the reason) and on;
    the ticks under the level off, and under a cleared map with Clear map's reason in the hint; saved with the fences'
    change and patch_hide_randomized_objects' script off and reopened: the same state."""
    errors = []
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    page.evaluate('viewer.setPatchesShown(true)')
    page.wait_for_function('viewer.patches().on && viewer.patches().actions', timeout=20000)
    patches = lambda: page.evaluate('viewer.patches()')
    rows = lambda: patches()['rows']
    row = lambda change: next(r for r in rows() if r['change'] == change)
    level = lambda name='patch_bar': next(r for r in rows() if r['level'] == name)
    tick = lambda change: page.locator(f'#patchesFlyout [data-change="{change}"] .patchtick')
    saved = lambda: page.evaluate('viewer.editState().patches')
    page.click('#viewsButton')
    # the fences' tick: off; its row dimmed, the script's tick a dash, the level's line counts what runs
    tick(FENCES).click()
    assert saved() == {'patch_bar': {'skip': [FENCES]}}, saved()
    r = row(FENCES)
    assert r['dim'] and not r['warn'] and (r['tick']['checked'], r['tick']['disabled']) == (False, False), r
    assert row('script')['tick']['mixed'] and level()['value'] == '25 parts · 2 of 3 changes', (row('script'), level())
    assert _hint(page) == FENCES_OFF + ' · Ctrl+Z brings it back', _hint(page)
    assert page.evaluate('viewer.changes().patches') == 1
    # picked while off: nothing outlined and no ghost, its fences standing in their own look; the panel's Off
    page.locator(f'#patchesFlyout [data-change="{FENCES}"]').click()
    s = patches()
    assert s['change'] == dict(level='patch_bar', id=FENCES) and s['outlined'] == 0 and s['targets'] == [], (s['outlined'], s['targets'])
    assert s['looks'].get('target', 0) >= 9 and 'gone' not in s['looks'], s['looks']
    assert s['panel']['switch'] == dict(off=True, can=True, note=FENCES_OFF) and 'Off' in s['panel']['chips'], s['panel']
    # On in the panel: on, outlined again
    page.locator('#patchOn').click()
    s = patches()
    assert saved() is None and s['outlined'] >= 9 and s['panel']['switch']['off'] is False and s['panel']['switch']['note'] == '', s['panel']
    # Delete on it picked: off, said; Delete again says so; Ctrl+Z: on
    page.mouse.click(1000, 22)
    page.keyboard.press('Delete')
    assert saved() == {'patch_bar': {'skip': [FENCES]}} and _hint(page).startswith(FENCES_OFF), (saved(), _hint(page))
    page.keyboard.press('Delete')
    assert _hint(page).startswith('This change is off already'), _hint(page)
    page.keyboard.press('Control+z')
    assert saved() is None and patches()['outlined'] >= 9
    page.keyboard.press('Escape')
    # the dumpster blocks' change keeps running with one of its blocks deleted (rule 1 as played, EXP-141): its tick
    # on, no warning; the hint, its row's title, its panel and the level's panel say it runs for the other dumpster's
    # block and does nothing for the deleted one
    block = page.evaluate("viewer.data.streams.patch_bar.objects.find(x => x.actor.endsWith('.XComLevelActor_3')).id")
    page.evaluate('id => viewer.select(id)', block)
    page.keyboard.press('Delete')
    assert _hint(page).endswith(' · the change that acts on it keeps running for XComLevelActor_1'), _hint(page)
    page.evaluate('viewer.select(null)')
    r = row(DUMPSTERS)
    assert not r['dim'] and not r['warn'] and (r['tick']['checked'], r['tick']['disabled']) == (True, False), r
    assert r['text'] == DUMPSTERS_WORDS, r
    assert page.evaluate(f"document.querySelector('#patchesFlyout [data-change=\"{DUMPSTERS}\"]').title").endswith(RUNS_1)
    assert ('A change of its script acts on XComLevelActor_3, which the project deletes: it still runs for XComLevelActor_1, '
            'which the project keeps, and does nothing for it.') in patches()['panel']['text'], patches()['panel']
    page.evaluate('id => viewer.pickPatchChange(id)', DUMPSTERS)
    panel = patches()['panel']
    sw = panel['switch']
    assert sw == dict(off=False, can=True, note=RUNS_1) and 'Off' not in panel['chips'], panel
    assert panel['text'].startswith(DUMPSTERS_WORDS), panel['text']
    assert saved() is None          # (no switch of the project's own)
    page.keyboard.press('Control+z')
    assert (row(DUMPSTERS)['tick']['checked'], row(DUMPSTERS)['tick']['disabled']) == (True, False)
    assert RUNS_1 not in page.evaluate(f"document.querySelector('#patchesFlyout [data-change=\"{DUMPSTERS}\"]').title")
    page.keyboard.press('Escape')
    # the whole script off by its tick: every change's tick dimmed with the reason; picked, its panel's sentence
    page.click('#viewsButton')
    tick('script').click()
    assert saved() == {'patch_bar': {'script': False}} and level()['value'] == '25 parts · script off', (saved(), level())
    for c in (DUMPSTERS, FENCES):
        r = row(c)
        assert r['dim'] and r['tick']['disabled'] and not r['tick']['checked'] and r['tick']['title'].startswith('Its script is off'), r
    page.locator('#patchesFlyout [data-change="script"]').click()
    s = patches()
    assert s['panel']['title'] == "patch_bar's script" and s['panel']['switch'] == dict(off=True, can=True, note=SCRIPT_OFF), s['panel']
    page.mouse.click(1000, 22)
    page.keyboard.press('Control+z')
    assert saved() is None
    page.keyboard.press('Escape')
    # the level off: every tick under it dimmed with the reason
    page.click('#viewsButton')
    page.locator('#patchesFlyout [data-level="patch_bar"] .patchtick').click()
    for c in ('script', FENCES):
        assert row(c)['tick']['disabled'] and row(c)['tick']['title'].startswith('The level is off'), row(c)
    page.mouse.click(1000, 22)
    page.keyboard.press('Control+z')
    # a cleared map (All off): the ticks dimmed with Clear map's reason, and the hint gives it, never the level's tick;
    # the words name Clear map's part plainly ("Clear map, Long War's patch levels")
    page.click('#viewsButton')
    page.locator('#patchesFlyout .exalthead button[data-all="off"]').click()
    assert _hint(page).startswith("Every Long War level off: this map streams none of them (Clear map, Long War's patch levels)"), _hint(page)
    for c in ('script', FENCES):
        t = row(c)['tick']
        assert t['disabled'] and t['title'].startswith("All off (Clear map, Long War's patch levels)"), t
    page.evaluate('id => viewer.pickPatchChange(id)', FENCES)         # (the view's own hint, after the switch's notice)
    assert _hint(page).startswith("All off (Clear map, Long War's patch levels)") and 'its tick in the list' not in _hint(page), _hint(page)
    assert patches()['panel']['switch']['note'].startswith("All off (Clear map, Long War's patch levels)"), patches()['panel']
    titles = page.evaluate("[...document.querySelectorAll('#patchesFlyout .exalthead button')].map(b => b.title)")
    assert titles[0].startswith('Every Long War level streamed in this map again (Clear map, Long War') and titles[1] == 'Every level is off', titles
    assert not any("Clear map's Long War's" in t for t in titles), titles
    page.keyboard.press('Escape')
    page.mouse.click(1000, 22)
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.clearedParts()') is None
    # saved with the fences' change and patch_hide_randomized_objects' script off, and reopened: the same state
    page.click('#viewsButton')
    tick(FENCES).click()
    page.evaluate("viewer.pickPatchLevel('patch_hide_randomized_objects')")
    whole = row('script')
    assert whole['text'] == 'Its script' and whole['tick'] and not whole['tick']['disabled'], whole
    tick('script').click()
    assert row('script')['value'] == 'off' and all(r['dim'] for r in rows() if r['change'] and r['change'] != 'script')
    page.mouse.click(1000, 22)
    want = {'patch_bar': {'skip': [FENCES]}, 'patch_hide_randomized_objects': {'script': False}}
    assert saved() == want, saved()
    state = page.evaluate('viewer.projectState()')
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    page.locator('#fileName').fill(f'Patch switches {int(time.time()) % 100000}')
    page.wait_for_function("() => !document.getElementById('fileOk').disabled")
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=120000)
    assert page.evaluate('viewer.projectState()') == state
    assert saved() == want and page.evaluate('viewer.project().carried.overrides') == []
    page.evaluate('viewer.setPatchesShown(true)')
    page.wait_for_function('viewer.patches().on && viewer.patches().actions', timeout=20000)
    assert level()['value'] == '25 parts · 2 of 3 changes' and row(FENCES)['dim'] and not row(FENCES)['tick']['checked']
    assert not errors, errors
    page.close()
    return dict(switches=want)


def check_patch_edits(browser, base, open_viewer):
    """Part D: a Long War level's parts moved and deleted, an area moved and sized, a level off, saved and reopened."""
    from browser_controls import arrow
    errors = []
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    page.evaluate('viewer.setPatchesShown(true)')
    page.wait_for_function('viewer.patches().on && viewer.patches().actions', timeout=20000)
    patches = lambda: page.evaluate('viewer.patches()')
    actor = PL + 'XComLevelActor_3'
    block = page.evaluate("""a => { const o = viewer.data.streams.patch_bar.objects.find(x => x.actor === a); return { id: o.id, at: o.location }; }""", actor)

    def override(name=actor):
        return next((o for o in page.evaluate('viewer.editState().overrides')
                     if o['target']['package'] == 'patch_bar' and o['target']['actor'] == name), None)
    # the block picked in the view takes the pieces' gizmo; Size dimmed with the reason, Mirror and Ctrl+C refused
    page.evaluate("""p => { viewer.controls.target.set(p[0], p[2], p[1]); viewer.camera.position.set(p[0] + 300, p[2] + 700, p[1] + 420);
                            viewer.controls.update(); viewer.camera.updateMatrixWorld(); }""", block['at'])
    page.wait_for_timeout(300)
    x, y = page.evaluate('p => viewer.clientAt(p)', [block['at'][0], block['at'][1], block['at'][2] + 40])
    page.mouse.click(x, y)
    page.wait_for_timeout(300)
    assert page.evaluate('viewer.gizmo.active') == block['id'] and page.evaluate('viewer.gizmo.selection().length') == 1
    chip = page.locator('#details .chip.warn').first
    assert patches()['editable'] and chip.text_content() == 'Long War patch · hidden in game', chip.text_content()
    assert 'In the Patches view (Shift+P) it is moved, turned and deleted' in chip.get_attribute('title'), chip.get_attribute('title')
    assert 'Mission script' not in page.locator('#details').inner_text()           # (its own level's script names it)
    assert not page.evaluate("document.querySelector('#editDelete').disabled")
    assert page.evaluate('viewer.sizeWhy()') == NOT_SIZED
    # Save as prefab and Mirror dimmed, as Size is, their tips the refusals' sentences; the keys keep their hints
    refused = patches()['refused']
    assert refused == {'selectionPrefab': dict(dim=True, title=NOT_COPIED), 'mirrorX': dict(dim=True, title=NOT_MIRRORED),
                       'mirrorY': dict(dim=True, title=NOT_MIRRORED), 'mirrorZ': dict(dim=True, title=NOT_MIRRORED)}, refused
    assert page.locator('#selectionPrefab').evaluate('b => getComputedStyle(b).opacity') == '0.4'
    page.keyboard.press('Alt+x')
    assert _hint(page) == NOT_MIRRORED, _hint(page)
    page.keyboard.press('Control+c')
    assert _hint(page) == NOT_COPIED and page.evaluate('viewer.changes().total') == 0
    # its X arrow dragged: freely with Snap off (undone), in steps of 24 with Snap fine
    pivot = '(p => [p.x, p.z, p.y])(viewer.gizmo.controls.object.position)'

    def drag(handle, pixels=70):
        hx, hy, ux, uy = handle
        page.mouse.move(hx, hy); page.mouse.down(); page.mouse.move(hx + ux * pixels, hy + uy * pixels, steps=8); page.mouse.up()
        page.wait_for_timeout(250)
    page.evaluate("viewer.setSnapMode('off')")
    drag(arrow(page, page.evaluate(pivot), 'viewer.gizmo.controls.axis'))
    moved = override()['location'][0] - block['at'][0]
    assert abs(moved) > 1 and min(abs(moved % 24), 24 - abs(moved % 24)) > 0.01, moved
    page.keyboard.press('Control+z')
    assert override() is None
    page.evaluate("viewer.setSnapMode('fine')")
    drag(arrow(page, page.evaluate(pivot), 'viewer.gizmo.controls.axis'))
    o = override()
    moved = o['location'][0] - block['at'][0]
    assert abs(moved) > 1 and abs(moved / 24 - round(moved / 24)) < 1e-3 and all(abs(o['location'][k] - block['at'][k]) < 1e-3 for k in (1, 2)), (moved, o)
    edits = [(r['edit'], r['value']) for r in patches()['rows'] if r['edit']]
    assert edits == [('XComLevelActor_3', 'moved')], edits
    # Delete takes it out: its record, the list's row; Ctrl+Z brings it back where it was moved
    page.keyboard.press('Delete')
    assert override() == {'target': {'package': 'patch_bar', 'level': 'stream', 'actor': actor}, 'deleted': True}, override()
    assert [(r['edit'], r['value']) for r in patches()['rows'] if r['edit']] == [('XComLevelActor_3', 'deleted')]
    assert not page.evaluate('id => viewer.roots.get(id).visible', block['id'])
    page.keyboard.press('Control+z')
    assert override() == o and page.evaluate('id => viewer.roots.get(id).visible', block['id'])
    # a rework area: its white handle sizes its reach in Snap's steps, its arrow moves it, R and ] say it isn't
    # turned, Reach typed sizes it, Delete takes it out and Ctrl+Z brings it back
    area = PL + 'XComRebuildWorldDataVolume_11'
    page.evaluate('a => viewer.pickPatchArea(a)', area)
    page.wait_for_timeout(200)
    s = patches()
    assert s['area']['actor'] == area and s['handle'] and s['areaGizmo']['enabled'] and s['areaGizmo']['shown'], s
    r0, c0 = s['picked']['radius'], s['picked']['centre']
    assert s['panel']['reach'] == f'{round(r0 * 100) / 100:g}' and s['panel']['reset'] is False, s['panel']
    hx, hy = s['handle']
    page.mouse.move(hx, hy); page.mouse.down(); page.mouse.move(hx, hy - 80, steps=10); page.mouse.up()
    page.wait_for_timeout(250)
    edit = patches()['areaEdits'].get(f'patch_bar|{area}')
    assert edit and edit['centre'] == c0 and edit['radius'] > r0 and abs((edit['radius'] - r0) / 24 - round((edit['radius'] - r0) / 24)) < 1e-6, edit
    sized = next(x for x in page.evaluate('viewer.editState().overrides') if x['target']['actor'] == area)
    assert set(sized) == {'target', 'area'} and sized['area']['radius'] == edit['radius'], sized
    drag(arrow(page, patches()['picked']['centre'], 'viewer.patches().areaGizmo.axis'), 60)
    edit = patches()['areaEdits'][f'patch_bar|{area}']
    shift = edit['centre'][0] - c0[0]
    assert abs(shift) > 1 and abs(shift / 24 - round(shift / 24)) < 1e-6 and edit['centre'][1:] == c0[1:], edit
    page.keyboard.press('r')
    assert _hint(page) == NOT_TURNED, _hint(page)
    page.keyboard.press('g'); page.keyboard.press(']')
    assert _hint(page) == NOT_TURNED, _hint(page)
    reach = page.evaluate('viewer.patches().picked.radius')
    page.locator('#patchReach').fill(str(reach + 50)); page.locator('#patchReach').press('Enter')
    assert patches()['picked']['radius'] == reach + 48, patches()['picked']           # (in Snap's steps from the reach it had)
    sized = patches()['picked']
    page.locator('#patchDelete').click()           # (the panel's Delete; the key's below, on the block)
    assert patches()['areaEdits'][f'patch_bar|{area}'] == {'deleted': True} and patches()['area'] is None
    assert ('XComRebuildWorldDataVolume_11', 'deleted') in [(r['edit'], r['value']) for r in patches()['rows'] if r['edit']]
    # the dumpsters' change goes off with it (rule 2) and still says what it did; cut whole, it no longer runs for
    # either block, which the project keeps: the hint and its row's warning triangle say so
    assert _hint(page).endswith(' · the change that chooses by it goes off too, and no longer runs for XComLevelActor_1 and XComLevelActor_3'), _hint(page)
    r = next(x for x in patches()['rows'] if x['change'] == DUMPSTERS)
    assert r['text'] == DUMPSTERS_WORDS and r['dim'] and r['warn'], r
    assert page.evaluate(f"document.querySelector('#patchesFlyout [data-change=\"{DUMPSTERS}\"] .tickval').title") == KEPT_BOTH
    page.keyboard.press('Control+z')
    assert patches()['picked'] == sized, patches()['picked']
    page.keyboard.press('Escape')
    page.evaluate("viewer.setSnapMode('off')")
    # patch_bar unticked: none of its parts drawn, in the view or out of it with Hide patch helpers unticked; ticked again
    page.click('#viewsButton')
    page.locator('#patchesFlyout [data-level="patch_bar"] .patchtick').click()
    s = patches()
    assert s['off'] == ['patch_bar'] and page.evaluate('viewer.editState().patches') == {'patch_bar': {'off': True}}, (s['off'], s['patches'])
    assert 'block' not in s['looks'] and 'ladder' not in s['looks'] and not s['areas'], s['looks']
    bar = "[...viewer.roots.values()].filter(r => r.userData.source.stream === 'patch_bar' && r.visible).length"
    page.mouse.click(1000, 22)
    page.keyboard.press('Shift+P')
    helpers(page, False)
    assert page.evaluate(bar) == 0
    helpers(page, True)
    page.keyboard.press('Shift+P')
    page.wait_for_function('viewer.patches().on')
    page.click('#viewsButton')
    page.locator('#patchesFlyout [data-level="patch_bar"] .patchtick').click()
    s = patches()
    assert s['off'] == [] and s['looks'].get('block') == 15 and page.evaluate('viewer.editState().patches') is None, (s['off'], s['looks'])
    # All off: Clear map's patch levels part, every tick dimmed; Ctrl+Z puts it back
    page.locator('#patchesFlyout .exalthead button[data-all="off"]').click()
    s = patches()
    assert page.evaluate('viewer.clearedParts()') == {'patches': {}} and len(s['off']) == 2, s['off']
    assert all((r['tick']['checked'], r['tick']['disabled']) == (False, True) for r in s['rows'] if r['tick']), [r['tick'] for r in s['rows']]
    assert [a['disabled'] for a in s['all']] == [False, True], s['all']
    page.mouse.click(1000, 22)
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.clearedParts()') is None and patches()['off'] == []
    # saved with patch_hide_randomized_objects off, and reopened: the same state
    page.evaluate("viewer.pickPatchLevel('patch_hide_randomized_objects')")
    page.click('#viewsButton')
    page.locator('#patchesFlyout [data-level="patch_hide_randomized_objects"] .patchtick').click()
    page.mouse.click(1000, 22)
    state = page.evaluate('viewer.projectState()')
    saved = page.evaluate('viewer.editState()')
    assert saved['patches'] == {'patch_hide_randomized_objects': {'off': True}}, saved['patches']
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    page.locator('#fileName').fill(f'Patch edits {int(time.time()) % 100000}')      # (a name of its own each run)
    page.wait_for_function("() => !document.getElementById('fileOk').disabled")
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=120000)
    assert page.evaluate('viewer.projectState()') == state
    page.evaluate('viewer.setPatchesShown(true)')
    page.wait_for_function('viewer.patches().on')
    s = patches()
    kept = s['areaEdits'].get(f'patch_bar|{area}')      # (saved to four places, as every place of a project)
    assert s['off'] == ['patch_hide_randomized_objects'] and list(s['areaEdits']) == [f'patch_bar|{area}'], s
    assert kept['centre'] == sized['centre'] and abs(kept['radius'] - sized['radius']) < 1e-4, (kept, sized)
    assert override() == o and page.evaluate('viewer.project().carried.overrides') == [], override()
    assert not errors, errors
    page.close()
    return dict(edits=len(saved['overrides']), off=s['off'])
