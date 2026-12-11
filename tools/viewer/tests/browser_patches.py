"""The Patches view in the browser (the patch levels plan, Part C: read only), on a test server: run through
browser_smoke.py --only patches (it opens the blank multiplayer map, URB_Bar and, where the install has it,
COverseer_TheBarrens, each on a page of its own: the server exports a map the first time).

On a map whose missions stream no Long War patch level (CB2_MP_Blank) the Views list has no Patches row and Shift+P
does nothing. On the Bar: the row (Shift+P) and its list, the header's mission's two Long War levels (patch_bar
picked, its 15 hidden cover blocks, 2 hidden ladders and 8 rework areas counted, its 3 lights in a line of their own,
its script's three changes in words with their counts, the fences' change marked for the 3 fences no rework area
holds) and the landing intro named at its foot; the level isolated (the map dimmed, its blocks and ladders in their
colours, its areas drawn); a click on a dumpster's hidden cover block picks it through the dimmed dumpster, the piece
panel's Long War patch section saying it adds nothing the dumpster does not give, and Ctrl and the wheel's list there
holding the block and the areas around it; a click beside the parts lets it go; the fences' change picked in the list
outlines its nine fences, the panel saying its sentence, what it looks for and the rule 9 line; Escape lets it go; a
rework area picked; Delete and Ctrl+C change nothing; the whole script of patch_hide_randomized_objects as one row;
a piece of the map picked another way takes the view off, and so does Shift+P. Out of the view, a picked block's
section has Show in the Patches view, which opens the view with its level picked and the block kept. On the Barrens:
a change that removes 13 pieces by name draws them as ghosts."""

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
    changes = [(x['text'], x['value'], x['warn']) for x in rows if x['change']]
    assert changes == [('When one dumpster piece in each of 2 rework areas is destroyed, its hidden cover block goes with it', '2', False),
                       ('Stretches 2 ladders a little so the game links them again', '2', False),
                       ('Every metal fence piece stops blocking sight', '9', True)], changes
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
    assert page.evaluate('viewer.patches().panel') is None          # (the piece panel shows it)
    # the keys that would edit change nothing
    page.keyboard.press('Delete'); page.keyboard.press('Control+c')
    assert page.evaluate('viewer.changes().total') == 0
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
    # a rework area picked: its panel
    page.evaluate("viewer.pickPatchArea('TheWorld.PersistentLevel.XComRebuildWorldDataVolume_11')")
    panel = page.evaluate('viewer.patches().panel')
    assert panel['title'] == 'Rework area 11' and 'Its script chooses by it:' in panel['text'], panel
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.patches().area') is None
    # the whole script of patch_hide_randomized_objects: one row, what could be read of it under it
    page.evaluate("viewer.pickPatchLevel('patch_hide_randomized_objects')")
    rows = _rows(page)
    whole = next(x for x in rows if x['change'] == 'script')
    assert whole['text'] == 'Its script', whole
    assert sum(1 for x in rows if x['change'] and x['change'] != 'script') == 11
    assert page.evaluate('viewer.patches().looks').get('dim', 0) > 500
    page.evaluate("viewer.pickPatchLevel('patch_bar')")
    # a piece of the map picked another way takes the view off
    piece = page.evaluate("viewer.data.objects.find(o => o.actorClass === 'XComDestructibleActor').id")
    page.evaluate('id => viewer.select(id)', piece)
    assert not page.evaluate('viewer.patches().on')
    assert 'dim' not in page.evaluate('viewer.patches().looks')
    # out of the view: a picked block's section opens the view with its level picked, the block kept
    page.evaluate('viewer.select(null)')
    helpers(page, False)
    page.evaluate('id => viewer.select(id)', block['id'])
    chip = page.locator('#details .chip.warn').first.text_content()
    assert chip.startswith('Long War patch'), chip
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
    return out
