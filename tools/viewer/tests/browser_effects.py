"""Effects, flares, likeness and wave preview checks for browser_smoke.py."""
import re

from browser_common import CAMERA, EXPECTED, RUN, choose, open_viewer, settled, skip, type_project_name


def check_effect_values(browser, url):
    """An effect's and a sound's values (effects and sounds plan, stage FX5), on URB_Bar against a test server whose
    page edits them (serve --family effect-values --family sound-values, its --projects and --builds scratch
    folders): Emitter_38's starting state, a parameter it saves (a scalar on a vector distribution), its colour and
    one it doesn't save; its size handle dragged (one undo step); a simple sound's radius handle, volume and pitch;
    a copy keeps the values it was copied with; a shared cue's sound shows no values; saved, reopened, built without
    baking, the Build's values read in its report."""
    errors = []
    page = open_viewer(browser, url, errors)
    if not page.evaluate("viewer.data.scope === 'map' && viewer.data.source.file.toLowerCase().endsWith('urb_bar.upk')"):
        return skip('effect-values', 'URB_Bar only', page, whole=True)
    if not page.evaluate("viewer.families()?.families?.['effect-values']?.builds"):
        return skip('effect-values', 'the server doesn\'t build effect values (families.json)', page, whole=True)
    page.evaluate('viewer.setEffectsShown(true)')
    root = lambda actor: page.evaluate("a => [...viewer.effectRoots.values()].find(r => r.userData.source.actor.endsWith('.' + a)).userData.source.id", actor)
    fx = root('Emitter_38')
    page.evaluate(f'viewer.pickEffect({fx!r})')
    page.wait_for_selector('#effectValues:not([hidden])')
    row = lambda name: page.locator(f'#effectValues [data-parameter="{name}"]')
    # The short display names retain the exact particle parameter as a tooltip and binding.
    assert row('Chunk_Color').locator('.name').inner_text() == 'Chunk Colour'
    assert row('Chunk_Brightness').get_attribute('title') == 'Chunk_Brightness'
    assert row('Dust_Desaturation').count() == 1 and not row('Dust_Desaturation').is_visible()
    page.locator('#effectValues input[type=checkbox]').uncheck()
    row('Chunk_Brightness').locator('input[type=number]').fill('3')
    row('Chunk_Brightness').locator('input[type=number]').press('Enter')
    page.wait_for_function("id => viewer.effectState(id).values?.parameters?.Chunk_Brightness === 3", arg=fx)
    page.locator('#effectValues details > summary').click()
    row('Dust_Desaturation').locator('input[type=number]').fill('0.5')
    row('Dust_Desaturation').locator('input[type=number]').press('Enter')
    page.wait_for_function("id => viewer.effectState(id).values?.parameters?.Dust_Desaturation === 0.5", arg=fx)
    row('Chunk_Color').locator('input[type=color]').evaluate("e => { e.value = '#ff0000'; e.dispatchEvent(new Event('change')); }")
    page.wait_for_function("id => viewer.effectState(id).values?.parameters?.Chunk_Color?.[0] === 1", arg=fx)
    assert 'edited' in row('Chunk_Brightness').get_attribute('class')
    assert 'Starts off (as set here)' in page.locator('#effectInfo').text_content()
    # the size handle: dragged out, the box and the panel follow; one undo step puts it back
    page.evaluate('document.activeElement?.blur()')
    page.keyboard.press('f')
    settled(page, CAMERA)
    handle = page.evaluate('viewer.lightHandles()')
    assert [h['key'] for h in handle] == ['size'], handle
    hx, hy = handle[0]['screen']
    ox, oy = handle[0]['origin']
    page.mouse.move(hx, hy); page.mouse.down(); page.mouse.move(hx + (hx - ox) * 0.6, hy, steps=6); page.mouse.up()
    scale = page.evaluate('id => viewer.effectState(id).values.scale', fx)
    assert scale and scale > 1.2, scale
    assert f'Size {scale} times' in page.locator('#effectValues .valueline').inner_text()
    page.keyboard.press('Control+z')
    assert page.evaluate('id => viewer.effectState(id).values.scale', fx) is None
    page.keyboard.press('Control+y')
    assert page.evaluate('id => viewer.effectState(id).values.scale', fx) == scale
    # a copy keeps what it was copied with
    page.keyboard.press('Control+c')
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.4, box['y'] + box['height'] * 0.6
    page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function("id => viewer.gizmo.active && viewer.gizmo.active !== id && viewer.effectRoots.get(viewer.gizmo.active)?.userData.source.added", arg=fx)
    copy = page.evaluate('viewer.gizmo.active')
    assert page.evaluate('id => viewer.effectState(id).values', copy) == page.evaluate('id => viewer.effectState(id).values', fx)
    # the copy's panel, its About line a long one: every value row and field inside the panel, none cut off at its
    # right edge (Discord B6: the rows were laid out as wide as that line)
    page.wait_for_function("() => document.getElementById('effectAboutSum').textContent.startsWith('A copy of')")
    over = page.evaluate("""() => { const p = document.getElementById('effectPanel'), right = p.getBoundingClientRect().right;
      return { wider: p.scrollWidth - p.clientWidth, cut: [...document.querySelectorAll('#effectValues .effectvalue, #effectValues input')]
        .filter(e => e.getBoundingClientRect().right > right + 0.5).length }; }""")
    assert over == dict(wider=0, cut=0), over
    # a simple sound: its outer radius dragged, its volume and pitch set
    sound = root('AmbientSoundSimple_0')
    page.evaluate(f'viewer.pickEffect({sound!r})')
    page.evaluate('document.activeElement?.blur()')
    page.keyboard.press('f')
    settled(page, CAMERA)
    handles = {h['key']: h for h in page.evaluate('viewer.lightHandles()')}
    assert sorted(handles) == ['radiusMax', 'radiusMin'], handles
    hx, hy = handles['radiusMax']['screen']
    ox, oy = handles['radiusMax']['origin']
    page.mouse.move(hx, hy); page.mouse.down(); page.mouse.move(hx + (hx - ox) * 0.3, hy, steps=6); page.mouse.up()
    outer = page.evaluate('id => viewer.effectState(id).values?.radiusMax', sound)
    assert outer and outer > 750, (outer, handles, page.evaluate('viewer.lightHandles()'))
    assert page.locator('#effectValues .soundprofile').is_visible()
    assert page.locator('#effectValues .valuepair input').count() == 2
    page.locator('#effectRanges').check()
    pair = page.locator('#effectValues .valuepair').first.locator('input[type=number]')
    pair.nth(0).fill('0.5'); pair.nth(0).press('Enter')
    page.wait_for_function("id => viewer.effectState(id).values?.volume?.[0] === 0.5", arg=sound)
    pitch = page.locator('#effectValues .valuepair').nth(1).locator('input[type=number]')
    pitch.nth(1).fill('1.2'); pitch.nth(1).press('Enter')
    page.wait_for_function("id => viewer.effectState(id).values?.pitch?.[1] === 1.2", arg=sound)
    assert page.evaluate('id => viewer.effectState(id).values', sound) == dict(radiusMax=outer, volume=[0.5, 1], pitch=[1, 1.2])
    # a sound that plays a shared cue: no values to set, what it has shown
    shared = page.evaluate("[...viewer.effectRoots.values()].find(r => r.userData.source.kind === 'sound' && r.userData.source.cue && !r.userData.source.cue.private)?.userData.source.id")
    if shared:
        page.evaluate(f'viewer.pickEffect({shared!r})')
        assert page.locator('#effectValues').is_hidden()
    page.evaluate('viewer.pickEffect(null)')
    # saved and reopened as they were
    saved = [o for o in page.evaluate('viewer.editState().overrides') if o['target']['actor'].endswith(('.Emitter_38', '.AmbientSoundSimple_0'))]
    assert sorted(o['target']['actor'].rsplit('.', 1)[1] for o in saved) == ['AmbientSoundSimple_0', 'Emitter_38'], saved
    assert next(o for o in saved if 'Emitter' in o['target']['actor'])['effect']['parameters'] == [
        dict(name='Chunk_Brightness', value=3), dict(name='Chunk_Color', value=[1, 0, 0, 1]), dict(name='Dust_Desaturation', value=0.5)]
    state = page.evaluate('viewer.projectState()')
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Effect values smoke {RUN}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    project = page.evaluate('viewer.project().id')
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=120000)
    assert page.evaluate('viewer.projectState()') == state
    # built: the report counts them and the Build's record says what it wrote
    page.keyboard.press('Control+b')
    page.wait_for_selector('#buildOptions:not([hidden])')
    page.locator('#buildOptionsOk').click()
    page.locator('#buildModal').wait_for(state='visible')
    page.wait_for_function("!document.getElementById('buildTitle').textContent.startsWith('Building')", timeout=300000)
    assert page.locator('#buildTitle').inner_text().startswith(f'Built Effect values smoke {RUN}'), page.locator('#buildModal').inner_text()
    build = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", project)
    assert build['state'] == 'built', build
    page.locator('#buildClose').click()
    assert not errors, errors
    page.close()
    return project


def check_effects_view(page):
    """The Effects view (export 28; effects and sounds plan, FX1): Shift+X shows a marker for each effect, sound and lens
    flare (Full scene), a click on one picks it (never a piece) and its panel says what it is, a picked sound shows its
    reach, the flyout's boxes hide a kind, Escape lets the picked one go, and plain X still flips the gizmo's axes.
    The selection it found is selected again at its end."""
    if page.evaluate("!(viewer.data.exporterVersion >= 28) || viewer.data.scope !== 'map' || Boolean(viewer.data.preview)"):
        return skip('effects', 'the Effects view: needs a map (not a preview) of export 28 or later', whole=True)
    held = page.evaluate('viewer.gizmo.active')
    page.evaluate('viewer.select(null)')
    if page.locator('#scenery').is_visible(): choose(page, 'scenery', 'full')
    page.keyboard.press('Shift+X')
    assert page.evaluate('viewer.effectsOn()') and page.locator('#editEffects').get_attribute('aria-pressed') == 'true'
    marks = page.evaluate('viewer.effectMarkers()')
    # (the map's own, but those the Build takes out with their landing or Skyranger: the Skyranger leaves after the
    # landing by default, its emitter, dust and sound with it, drawn as gone)
    own = page.evaluate('''(() => { const gone = new Set(viewer.movedLandingActors());
      return [...(viewer.data.effects ?? []), ...(viewer.data.sounds ?? []), ...(viewer.data.flares ?? [])].filter(o => !gone.has(o.actor)).length; })()''')
    assert len([m for m in marks if not m['derived'] and not m['id'].startswith('stream-')]) == own, (len(marks), own)
    if not marks:
        page.keyboard.press('Shift+X'); page.evaluate('id => viewer.select(id)', held); return
    box = page.evaluate('(() => { const r = viewer.renderer.domElement.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })()')
    on_screen = [m for m in marks if m['screen'] and box[0] + 40 < m['screen'][0] < box[2] - 340 and box[1] + 40 < m['screen'][1] < box[3] - 80]
    if on_screen:
        target = on_screen[0]
        page.mouse.click(*target['screen'])
        assert page.evaluate('viewer.pickedEffect()') == target['id'], (page.evaluate('viewer.pickedEffect()'), target)
        assert page.locator('#effectPanel').is_visible() and page.evaluate('viewer.gizmo.picks().ids') == [target['id']]
        assert re.match(r'(Effect|Sound|Lens flare): ', page.locator('#effectTitle').inner_text(), re.I)
        page.keyboard.press('Escape')
        assert page.evaluate('viewer.pickedEffect()') is None and page.locator('#effectPanel').is_hidden()
    # (a sound the Build keeps: not the Skyranger's, which leaves after the landing by default)
    heard = page.evaluate("""(() => { const gone = new Set(viewer.movedLandingActors());
      return (viewer.data.sounds ?? []).find(s => s.values?.radiusMax > 0 && s.values?.attenuate !== false && !gone.has(s.actor))?.id ?? null; })()""")
    if heard:
        page.evaluate(f'viewer.pickEffect({heard!r})')
        assert page.evaluate('viewer.effectShapes.children.length') == 1
        page.evaluate('viewer.pickEffect(null)')
    check_wave_preview(page)
    # the flyout's Sounds box hides the sounds and brings them back
    count = lambda kind: page.evaluate(f"viewer.effectMarkers().filter(m => m.kind === {kind!r}).length")
    if count('sound'):
        page.evaluate("(() => { const b = document.getElementById('effectShow-sound'); b.checked = false; b.onchange({ target: b }); })()")
        assert count('sound') == 0
        page.evaluate("(() => { const b = document.getElementById('effectShow-sound'); b.checked = true; b.onchange({ target: b }); })()")
        assert count('sound') > 0
    space = page.evaluate('viewer.gizmo.space')
    page.keyboard.press('x')
    assert page.evaluate('viewer.gizmo.space') != space and page.evaluate('viewer.effectsOn()')
    page.keyboard.press('x')
    page.keyboard.press('Shift+X')
    assert not page.evaluate('viewer.effectsOn()') and not page.evaluate('viewer.effectMarkers().length')
    page.evaluate('id => viewer.select(id)', held)


def check_effects_editing(page):
    """Effects and sounds edited (effects and sounds plan, FX3), in the Effects view: with their families held back
    (the server's default until their game check passes) a picked effect is view only and Delete says why. With them
    built (serve --family effect --family sound): a typed move and Delete are undo steps; a copy pastes as a copy of
    the effect, its hint naming an effect; the normal view's Effects and sounds switch draws and picks them with
    pieces; a piece and an effect grouped move together; an effect a piece carries follows it, and Keep where it is
    keeps it where the map has it. Everything is undone at the end, and the selection it found selected again; the
    snap setting it found is put back on every way out (a skip, an effect that is view only, a failure)."""
    if page.evaluate("!(viewer.data.exporterVersion >= 28) || viewer.data.scope !== 'map' || Boolean(viewer.data.preview)"):
        return skip('effects', 'effect edits: needs a map (not a preview) of export 28 or later', whole=True)
    snap = page.evaluate('viewer.gizmo.snap')
    page.evaluate("viewer.gizmo.setSnap('off')")
    try:
        return effects_editing(page, snap)
    finally:
        if not page.is_closed(): page.evaluate('s => viewer.gizmo.setSnap(s)', snap)


def effects_editing(page, snap):
    """check_effects_editing's edits, with the snap off (`snap`: the setting it found, put back as it ends)."""
    held = page.evaluate('viewer.gizmo.active')
    blur = lambda: page.evaluate('document.activeElement?.blur()')
    state = lambda id: page.evaluate('id => { viewer.effectMarkers(); return viewer.effectState(id); }', id)
    # a drag of the gizmo along game X, as TransformControls makes one (an effect's panel has no pose fields)
    drag = lambda dx: page.evaluate('''dx => { const c = viewer.gizmo.controls, p = c.object; c.dispatchEvent({type: 'mouseDown'});
        p.position.x += dx; p.updateMatrixWorld(true); c.dispatchEvent({type: 'objectChange'}); c.dispatchEvent({type: 'mouseUp'}); }''', dx)
    fx = page.evaluate("""[...viewer.effectRoots.values()].map(r => r.userData.source).find(o => o.kind === 'effect' && !o.stream
        && !o.carriedBy && !o.landingActor && o.can?.move && o.can?.delete && o.can?.copy)?.id ?? null""")
    if not fx: return skip('effects', 'effect edits: the map has no effect that can be moved, copied and deleted', whole=True)
    page.evaluate('viewer.select(null); viewer.setNormalEffects(false); viewer.setEffectsShown(true)')
    page.evaluate('id => viewer.pickEffect(id)', fx)
    assert page.evaluate('viewer.effectsOn()') and page.evaluate('viewer.pickedEffect()') == fx
    blur()
    if state(fx)['viewOnly']:
        page.keyboard.press('Delete')
        assert not state(fx)['deleted'] and 'shown, not changed' in page.locator('#dragHint').inner_text()
        page.keyboard.press('Control+c')
        assert "It isn't copied" in page.locator('#dragHint').inner_text()
        page.keyboard.press('Shift+X'); page.evaluate('([s, id]) => { viewer.gizmo.setSnap(s); viewer.select(id); }', [snap, held]); return
    edits = 'viewer.gizmo.undoDepth()'
    depth = page.evaluate(edits)
    # a move, undone
    start = state(fx)['at']
    drag(96)
    moved = state(fx)
    assert moved['moved'] and abs(moved['at'][0] - start[0] - 96) < 0.01, (start, moved)
    actor = page.evaluate('id => viewer.effectRoots.get(id).userData.source.actor', fx)
    assert page.evaluate('a => viewer.editState().overrides.some(o => o.target.actor === a && o.location)', actor)
    blur(); page.keyboard.press('Control+z')
    assert not state(fx)['moved'] and state(fx)['at'] == start
    # Delete, undone
    page.evaluate('id => viewer.pickEffect(id)', fx); blur()
    page.keyboard.press('Delete')
    assert state(fx)['deleted'] and not state(fx)['visible']
    page.keyboard.press('Control+z')
    assert not state(fx)['deleted'] and state(fx)['visible']
    # a copy pasted: a copy of the effect, said as one
    roots = 'viewer.effectRoots.size'
    base = page.evaluate(roots)
    page.evaluate('id => viewer.pickEffect(id)', fx); blur()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.45, box['y'] + box['height'] * 0.55
    page.keyboard.press('Control+c')
    assert 'Copied 1 effect' in page.locator('#dragHint').inner_text(), page.locator('#dragHint').inner_text()
    page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.effectRoots.size > n', arg=base)
    copy = page.evaluate('viewer.gizmo.active')
    assert copy.startswith('effect-added:') and state(copy)['added'] and state(copy)['kind'] == 'effect', copy
    assert page.evaluate('id => viewer.effectRoots.get(id).userData.source.added.from.actor', copy) == actor
    blur(); page.keyboard.press('Control+z')
    assert page.evaluate(roots) == base
    page.keyboard.press('Shift+X')
    assert not page.evaluate('viewer.effectsOn()')
    # the normal view's switch: effects drawn and picked with pieces; a piece and an effect grouped move together
    page.evaluate('viewer.setNormalEffects(true)')
    assert page.evaluate('viewer.normalEffects()') and page.evaluate('viewer.effectMarkers().length') > 0 and not page.evaluate('viewer.effectsOn()')
    piece = page.evaluate("""[...viewer.roots.values()].find(r => r.visible && !r.userData.deleted && !r.userData.source.hidden
        && !r.userData.source.environment && !r.userData.source.cover && !r.userData.source.stream && r.userData.source.layer === 'base'
        && r.userData.source.actorClass === 'XComLevelActor')?.userData.source.id ?? null""")
    if piece:
        page.evaluate('id => viewer.select(id)', piece)
        page.evaluate('id => viewer.pickEffect(id, true)', fx)
        assert not page.evaluate('viewer.effectsOn()') and sorted(page.evaluate('viewer.gizmo.picks().ids')) == sorted([piece, fx])
        blur(); page.keyboard.press('Control+g')
        group = page.evaluate('viewer.editState().groups')
        assert len(group) == 1 and len(group[0]['members']) == 2, group
        start = state(fx)['at']
        page.evaluate('id => viewer.select(id)', piece)
        assert sorted(page.evaluate('viewer.gizmo.selection().map(r => r.userData.source.id)')) == sorted([piece, fx])
        drag(96)
        assert abs(state(fx)['at'][0] - start[0] - 96) < 0.01, (start, state(fx))
        blur(); page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
        assert state(fx)['at'] == start and not page.evaluate('viewer.editState().groups')
    # an effect a piece carries follows it; Keep where it is keeps it where the map has it
    carried = page.evaluate("""(() => { const own = r => [...viewer.roots.values()].find(p => p.userData.source.actor === r.userData.source.carriedBy
        && !p.userData.source.added && !p.userData.deleted);
      const r = [...viewer.effectRoots.values()].find(r => r.userData.source.carriedBy && !r.userData.source.landingActor
        && !r.userData.source.stream && r.visible && own(r));
      return r ? [r.userData.source.id, own(r).userData.source.id] : null; })()""")
    if carried and not state(carried[0])['viewOnly']:
        effect, carrier = carried
        start = state(effect)['at']
        page.evaluate('id => viewer.select(id)', carrier)
        drag(96)
        assert abs(state(effect)['at'][0] - start[0] - 96) < 0.5, (start, state(effect))
        page.evaluate('id => viewer.pickEffect(id)', effect)
        assert page.locator('#effectStay').is_visible()
        page.locator('#effectStay').click()
        kept = state(effect)
        assert kept['stays'] and max(abs(a - b) for a, b in zip(kept['at'], start)) < 0.01, (start, kept)
        held = page.evaluate('id => viewer.effectRoots.get(id).userData.source.actor', effect)
        assert page.evaluate("a => viewer.editState().overrides.some(o => o.target.actor === a && o.effect?.follow === 'none')", held)
        blur(); page.keyboard.press('Control+z')
        assert not state(effect)['stays'] and abs(state(effect)['at'][0] - start[0] - 96) < 0.5
        page.keyboard.press('Control+z')
        assert state(effect)['at'] == start
        # a copy of the carrier carries a copy of the effect, drawn as its own marker (the view threw on it before)
        pieces = page.evaluate('viewer.roots.size')
        page.evaluate('id => viewer.select(id)', carrier); blur()
        page.keyboard.press('Control+c')
        page.mouse.move(cx, cy); page.keyboard.press('Control+v')
        page.wait_for_function('viewer.placing()?.ghost.visible')
        page.mouse.click(cx, cy)
        page.wait_for_function('n => viewer.roots.size > n', arg=pieces)
        page.evaluate('viewer.setEffectsShown(true)')
        assert any(m['derived'] and m['id'] == effect for m in page.evaluate('viewer.effectMarkers()'))
        page.evaluate('viewer.setEffectsShown(false)')
        blur(); page.keyboard.press('Control+z')
        assert page.evaluate('viewer.roots.size') == pieces
    page.evaluate('s => { viewer.select(null); viewer.setNormalEffects(false); viewer.gizmo.setSnap(s); }', snap)
    assert page.evaluate(edits) == depth and not page.evaluate('viewer.effectMarkers().length')
    page.evaluate('id => viewer.select(id)', held)


def check_effects_box(page):
    """Box select and effects (effects and sounds plan, FX3b): in the normal view the box takes pieces only until the
    Normal button's Effects and sounds switch is on, then the effects and sounds inside with them, counted in the
    bar; in the Effects view it takes markers only and the view stays; Select all of a kind takes every effect of a
    picked one's particle system, in the box where one is drawn. Nothing of it is an edit."""
    if page.evaluate("!(viewer.data.exporterVersion >= 28) || viewer.data.scope !== 'map' || Boolean(viewer.data.preview)"):
        return skip('effects', 'the effect box: needs a map (not a preview) of export 28 or later', whole=True)
    held = page.evaluate('viewer.gizmo.active')
    state = page.evaluate('viewer.projectState()')
    page.evaluate('viewer.select(null); viewer.setEffectsShown(false); viewer.setNormalEffects(true)')
    fx = page.evaluate("""(() => { viewer.effectMarkers(); const all = [...viewer.effectRoots.values()].filter(r => r.visible && !r.userData.source.stream
        && r.userData.source.kind === 'effect' && r.userData.source.system && !viewer.effectState(r.userData.source.id).viewOnly);
      const by = new Map(); for (const r of all) by.set(r.userData.source.system, (by.get(r.userData.source.system) ?? 0) + 1);
      const r = all.find(r => by.get(r.userData.source.system) > 1) ?? all[0];
      return r ? { id: r.userData.source.id, at: viewer.effectState(r.userData.source.id).at, same: by.get(r.userData.source.system) } : null; })()""")
    if not fx:
        page.evaluate('viewer.setNormalEffects(false)'); page.evaluate('id => viewer.select(id)', held); return
    at = fx['at']
    around = lambda r: [at[0] - r, at[1] - r, at[2] - r, at[0] + r, at[1] + r, at[2] + r]
    wide = around(400)
    # switch off: the box holds pieces only
    page.evaluate('viewer.setNormalEffects(false)')
    page.evaluate('box => viewer.setPickBox(box)', wide)
    assert fx['id'] not in page.evaluate('viewer.pickHits()')
    # switch on: the effect is inside, and the bar counts it (the markers drawn first: a frame draws them otherwise)
    page.evaluate('viewer.setNormalEffects(true); viewer.effectMarkers()')
    page.evaluate('box => viewer.setPickBox(box)', wide)
    hits = page.evaluate('viewer.pickHits()')
    assert fx['id'] in hits, hits
    words = page.locator('#boxBarText').inner_text()
    # (the bar's words: "<n> inside: <what>", since the EXALT stages plan)
    assert re.match(r'\d+ inside: ', words) and re.search(r'\d+ effects?\b', words), words
    page.keyboard.press('Enter')
    assert fx['id'] in page.evaluate('viewer.gizmo.picks().ids') and page.evaluate('viewer.pickBox()') is None
    assert not page.evaluate('viewer.effectsOn()')
    # the Effects view: markers only, and the view stays
    page.evaluate('viewer.select(null); viewer.setEffectsShown(true)')
    page.keyboard.press('t')
    assert page.evaluate('viewer.pickTool()') and page.evaluate('viewer.effectsOn()')
    page.keyboard.press('Escape')
    page.evaluate('box => viewer.setPickBox(box)', wide)
    hits = page.evaluate('viewer.pickHits()')
    assert fx['id'] in hits and all(page.evaluate('id => viewer.effectRoots.has(id)', h) for h in hits), hits
    assert 'piece' not in page.locator('#boxBarText').inner_text()
    page.locator('#boxTake').click()
    picked = page.evaluate('viewer.gizmo.picks().ids')
    assert fx['id'] in picked and page.evaluate('viewer.effectsOn()'), picked
    page.evaluate('box => viewer.setPickBox(box)', [at[0], at[1], at[2] + 90000, at[0] + 10, at[1] + 10, at[2] + 90010])
    assert page.locator('#boxBarText').inner_text() == 'No effect or sound inside'
    page.locator('#boxCancel').click()
    # Select all of a kind: every drawn effect of the same system; with a box, those inside
    page.evaluate('id => { viewer.select(null); viewer.pickEffect(id); }', fx['id'])
    button = page.locator('#effectKind')
    if fx['same'] > 1:
        assert button.is_enabled() and f"({fx['same']})" in button.inner_text(), button.inner_text()
        button.click()
        assert len(page.evaluate('viewer.gizmo.picks().ids')) == fx['same']
        page.evaluate('id => { viewer.select(null); viewer.pickEffect(id); }', fx['id'])
        page.evaluate('box => viewer.setPickBox(box)', around(6))
        assert 'in box (1)' in button.inner_text(), button.inner_text()
        page.locator('#boxCancel').click()
    page.evaluate('viewer.select(null); viewer.setEffectsShown(false); viewer.setNormalEffects(false)')
    assert page.evaluate('viewer.projectState()') == state
    page.evaluate('id => viewer.select(id)', held)


def check_flares(page):
    """Lens flares edited (effects and sounds plan, stage FX6b), on a map with a free one, in the Effects view. With
    the flare family held back (the server's default until its game check) a picked flare is view only and Delete says
    why. With it built (serve --family flare): its panel says what it is and offers no values; a move and Delete are
    undo steps and its override has a pose and nothing else; a copy pastes as a copy of the flare, saved with its kind
    and no values; box select takes it and counts it; Select all of a kind takes the flares of its template; a prefab
    of it holds a flare piece. Everything is undone at the end."""
    if page.evaluate("!(viewer.data.exporterVersion >= 28) || viewer.data.scope !== 'map' || Boolean(viewer.data.preview)"):
        return skip('flares', 'lens flares: needs a map (not a preview) of export 28 or later', whole=True)
    flare = page.evaluate("""(() => { const all = [...viewer.effectRoots.values()].map(r => r.userData.source).filter(o => o.kind === 'flare' && !o.stream
        && o.layer === 'base' && o.template && o.can?.move && o.can?.delete && o.can?.copy);
      return all.length ? { id: all[0].id, actor: all[0].actor, template: all[0].template, same: all.filter(o => o.template === all[0].template).length } : null; })()""")
    if not flare: return skip('flares', 'the map has no lens flare that can be moved, copied and deleted', whole=True)
    held = page.evaluate('viewer.gizmo.active')
    before = page.evaluate('viewer.projectState()')
    blur = lambda: page.evaluate('document.activeElement?.blur()')
    state = lambda id: page.evaluate('id => { viewer.effectMarkers(); return viewer.effectState(id); }', id)
    drag = lambda dx: page.evaluate("""dx => { const c = viewer.gizmo.controls, p = c.object; c.dispatchEvent({type: 'mouseDown'});
        p.position.x += dx; p.updateMatrixWorld(true); c.dispatchEvent({type: 'objectChange'}); c.dispatchEvent({type: 'mouseUp'}); }""", dx)
    snap = page.evaluate('viewer.gizmo.snap')
    page.evaluate("viewer.gizmo.setSnap('off')")
    fx = flare['id']
    page.evaluate('viewer.select(null); viewer.setNormalEffects(false); viewer.setEffectsShown(true)')
    page.evaluate('id => viewer.pickEffect(id)', fx)
    assert page.evaluate('viewer.pickedEffect()') == fx
    assert page.locator('#effectTitle').text_content() == 'Lens flare: ' + flare['template'].split('.')[-1]
    assert 'Shows ' + flare['template'] in page.locator('#effectInfo').text_content()
    assert page.locator('#effectValues').is_hidden() and page.locator('#effectWaves').is_hidden()
    blur()
    done = lambda: (page.evaluate('s => { viewer.select(null); viewer.setEffectsShown(false); viewer.setNormalEffects(false); viewer.gizmo.setSnap(s); }', snap),
                    page.evaluate('id => viewer.select(id)', held))
    if state(fx)['viewOnly']:
        assert not page.evaluate('viewer.families().families.flare.builds')
        page.keyboard.press('Delete')
        assert not state(fx)['deleted'] and 'lens flares are shown, not changed' in page.locator('#dragHint').inner_text()
        assert 'The gizmo' not in page.locator('#effectInfo').text_content()
        done(); return
    assert page.evaluate('viewer.families().families.flare.builds')
    assert 'The gizmo moves and turns it, Ctrl+C and Ctrl+V copy it, Delete deletes it' in page.locator('#effectInfo').text_content()
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    # a move: an override with a pose and nothing else; undone
    start = state(fx)['at']
    drag(96)
    moved = state(fx)
    assert moved['moved'] and abs(moved['at'][0] - start[0] - 96) < 0.01, (start, moved)
    override, = page.evaluate('a => viewer.editState().overrides.filter(o => o.target.actor === a)', flare['actor'])
    assert sorted(override) == ['location', 'rotation', 'target'], override
    assert page.locator('#effectInfo').text_content().startswith('Moved')
    blur(); page.keyboard.press('Control+z')
    assert not state(fx)['moved'] and state(fx)['at'] == start
    # Delete, undone
    page.evaluate('id => viewer.pickEffect(id)', fx); blur()
    page.keyboard.press('Delete')
    assert state(fx)['deleted'] and not state(fx)['visible']
    assert page.evaluate('a => viewer.editState().overrides.find(o => o.target.actor === a)', flare['actor']) == dict(
        target=dict(package=page.evaluate('viewer.data.name'), level='base', actor=flare['actor']), deleted=True)
    page.keyboard.press('Control+z')
    assert not state(fx)['deleted'] and state(fx)['visible']
    # a copy pasted: a copy of the flare, said and saved as one, with no values
    base = page.evaluate('viewer.effectRoots.size')
    page.evaluate('id => viewer.pickEffect(id)', fx); blur()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.45, box['y'] + box['height'] * 0.55
    page.keyboard.press('Control+c')
    assert 'Copied 1 lens flare' in page.locator('#dragHint').inner_text(), page.locator('#dragHint').inner_text()
    page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.effectRoots.size > n', arg=base)
    copy = page.evaluate('viewer.gizmo.active')
    assert copy.startswith('effect-added:') and state(copy)['added'] and state(copy)['kind'] == 'flare', copy
    added, = page.evaluate('viewer.editState().added')
    assert sorted(added) == ['actor', 'from', 'id', 'kind', 'location', 'rotation'] and added['kind'] == 'flare', added
    assert added['from']['actor'] == flare['actor'] and added['actor'].startswith(flare['actor'] + '_copy')
    assert page.locator('#effectTitle').text_content().startswith('Lens flare: ')
    assert page.locator('#effectInfo').text_content().startswith('A copy of ' + flare['actor'].split('.')[-1])
    assert page.locator('#effectValues').is_hidden()
    # a prefab of the copy and its original holds two flare pieces, each where it stands
    page.evaluate('([a, b]) => { viewer.pickEffect(a); viewer.pickEffect(b, true); }', [fx, copy])
    records = page.evaluate("(() => { const r = viewer.prefabRecords(); return { pieces: r.pieces, left: r.left, counts: r.counts, donors: r.donors }; })()")
    assert records['left'] == [] and (records['counts']['flares'], records['counts']['pieces'], records['counts']['effects']) == (2, 0, 0), records
    assert all(sorted(p) == ['actor', 'from', 'kind', 'location', 'rotation'] and p['kind'] == 'flare' and p['from']['actor'] == flare['actor']
               for p in records['pieces']), records['pieces']
    # Select all of a kind: the flares of its template (the copy among them)
    page.evaluate('id => { viewer.select(null); viewer.pickEffect(id); }', fx)
    button = page.locator('#effectKind')
    assert button.is_visible() and f"({flare['same'] + 1})" in button.inner_text() and flare['template'].split('.')[-1] in button.get_attribute('title'), button.inner_text()      # (the kind's name is in its tooltip)
    button.click()
    assert len(page.evaluate('viewer.gizmo.picks().ids')) == flare['same'] + 1
    assert 'lens flare' in page.locator('#dragHint').inner_text(), page.locator('#dragHint').inner_text()
    # box select takes it and counts it
    page.evaluate('viewer.select(null)')
    at = state(fx)['at']
    page.evaluate('box => viewer.setPickBox(box)', [at[0] - 6, at[1] - 6, at[2] - 6, at[0] + 6, at[1] + 6, at[2] + 6])
    assert fx in page.evaluate('viewer.pickHits()')
    assert re.search(r'\d+ lens flares?\b', page.locator('#boxBarText').inner_text()), page.locator('#boxBarText').inner_text()
    page.locator('#boxCancel').click()
    page.evaluate('id => viewer.pickEffect(id)', copy)
    blur(); page.keyboard.press('Control+z')
    assert page.evaluate('viewer.effectRoots.size') == base
    done()
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth and page.evaluate('viewer.projectState()') == before


def check_beam_axis(page):
    """A sideways headlight must turn with the lamp. Read back its footprint on a plain background,
    from above, with a white texture so both drawing paths show the entire sprite."""
    spans = page.evaluate("""async () => {
      const system = Object.values(viewer.data.effectSystems).find(s => s?.path === 'Fog_Cones.HeadLight_Beam_Cheap');
      if (!system || system.drawVersion < 9) return [];
      const T = await import('/vendor/three/three.module.js');
      const { makeLikeness, SWAP } = await import('/effects_preview.js');
      const { actorMatrix } = await import('/gizmo.js');
      const beam = system.emitters.find(e => e.draw).draw, renderer = viewer.renderer;
      const white = new T.DataTexture(new Uint8Array([255,255,255,255]), 1, 1);
      white.needsUpdate = true;
      const camera = new T.PerspectiveCamera(45, 1, 1, 2000);
      camera.position.y = 800; camera.up.set(0, 0, -1); camera.lookAt(0, 0, 0);
      const target = new T.WebGLRenderTarget(128, 128), was = renderer.getRenderTarget(), spans = [];
      const scene = new T.Scene(); scene.background = new T.Color(0);
      try {
        for (const draw of [beam, {...beam, program: null}]) {
          const fx = makeLikeness({emitters: [{draw}]}, {texture: async () => white});
          await fx.ready();
          scene.add(fx.group);
          for (const yaw of [0, 16384]) {
            // Centre the beam whose centre lies 200 units along local X.
            fx.group.matrix.copy(actorMatrix(yaw ? [0,-200,0] : [-200,0,0], [0,yaw,0])).multiply(SWAP);
            fx.group.matrixWorldNeedsUpdate = true; fx.step(1/30);
            renderer.setRenderTarget(target); renderer.render(scene, camera);
            const buf = new Uint8Array(128*128*4), xs = new Set(), ys = new Set();
            renderer.readRenderTargetPixels(target, 0, 0, 128, 128, buf);
            for (let i = 0; i < 128*128; i++) if (buf[4*i]) { xs.add(i % 128); ys.add(i >> 7); }
            spans.push([xs.size, ys.size]);
          }
          scene.remove(fx.group); fx.dispose();
        }
      } finally { renderer.setRenderTarget(was); target.dispose(); white.dispose(); }
      return spans;
    }""")
    for (width, height), (turned_width, turned_height) in zip(spans[::2], spans[1::2]):
        assert width > 2 * height > 0 and turned_height > 2 * turned_width > 0, spans


def check_likeness(page):
    """The likeness (effects and sounds plan, FXV2; export 29): every effect the map has and the page can draw is
    drawn in the normal view, with no marker shown, stepped while it is in the picture; the picture round a framed
    effect differs with View options' Effects as they look on and off; switched off nothing is drawn or stepped, and
    the choice is kept; a deleted effect's likeness goes and Ctrl+Z brings it back; nothing of it is an edit. Gives
    the frame time with and without it."""
    if page.evaluate("!(viewer.data.exporterVersion >= 29) || viewer.data.scope !== 'map' || Boolean(viewer.data.preview)"):
        return skip('likeness', 'needs a map (not a preview) of export 29 or later', whole=True)
    held = page.evaluate('viewer.gizmo.active')
    state = page.evaluate('viewer.projectState()')
    page.evaluate('viewer.select(null); viewer.setEffectsShown(false); viewer.setNormalEffects(false); viewer.setLikeness(true)')
    if page.locator('#scenery').is_visible(): choose(page, 'scenery', 'full')
    page.evaluate('viewer.frame()')
    page.wait_for_timeout(1500)     # (the likenesses drawn a while, their textures read, before the frame time)
    like = lambda: page.evaluate('viewer.likenessState()')
    # (the map's own, but those the Build takes out with their landing or Skyranger, as the effects check counts them:
    # the Skyranger leaves after the landing by default, its idle emitters with it, drawn as gone; neither has a likeness)
    drawable = """(r => r.userData.source.kind === 'effect' && !r.userData.source.stream && r.userData.source.startsOn !== false
        && viewer.data.effectSystems[r.userData.source.system]?.emitters.some(e => e.draw))"""
    can = page.evaluate(f"""(() => {{ const gone = new Set(viewer.movedLandingActors());
        return [...viewer.effectRoots.values()].filter({drawable}).filter(r => !gone.has(r.userData.source.actor)).map(r => r.userData.source.id); }})()""")
    taken = page.evaluate(f"""(() => {{ const gone = new Set(viewer.movedLandingActors());
        return [...viewer.effectRoots.values()].filter({drawable}).filter(r => gone.has(r.userData.source.actor)).map(r => r.userData.source.id); }})()""")
    assert not [i for i in taken if page.evaluate('id => viewer.likenessOf(id)', i)], taken
    now = like()
    assert now['on'] and not page.evaluate('viewer.effectMarkers().length')
    if not can:
        assert now['effects'] == 0
        page.evaluate('id => viewer.select(id)', held); return None
    assert now['effects'] >= len(can), now      # (seen whole from afar, a large map's are too small to step)
    assert page.locator('#likenessToggle').is_checked()
    check_beam_axis(page)
    # (export 48: an emitter whose material has a program is drawn by it once its textures are in, game-likeness plan E1;
    # ?programs=off or =pieces draws them by their textures' roles)
    if page.evaluate("viewer.data.exporterVersion >= 48 && !/programs=(off|pieces)/.test(location.search)"):
        page.wait_for_function('ids => ids.some(id => (viewer.likenessOf(id) ?? []).some(e => e.program && e.shown))', arg=can, timeout=60000)
        # (E2: a lit material takes the light the view draws where its effect stands: another in the other look)
        lit = page.evaluate('ids => ids.find(id => (viewer.likenessOf(id) ?? []).some(e => e.light))', can)
        if lit and page.evaluate("viewer.lighting?.available !== false && document.getElementById('lighting')"):
            light = "id => JSON.stringify(viewer.likenessOf(id).find(e => e.light).light)"
            look = page.evaluate("document.getElementById('lighting').value")
            before = page.evaluate(light, lit)
            page.evaluate("l => viewer.setLook(l === 'game' ? 'neutral' : 'game')", look)
            page.wait_for_function('([id, was]) => JSON.stringify(viewer.likenessOf(id).find(e => e.light).light) !== was', arg=[lit, before], timeout=30000)
            page.evaluate("l => viewer.setLook(l)", look)
        # (E3: the Game look's frame draws the likenesses after the pieces, reading the pieces' depth)
        look = page.evaluate("document.getElementById('lighting')?.value ?? null")
        if look and page.evaluate('Boolean(viewer.post) && Boolean(viewer.setLook("game"))'):
            page.wait_for_function('viewer.post.ready()', timeout=300000)
            page.evaluate('viewer.post.draw(false)')
            assert page.evaluate('viewer.post.chain.soft'), 'the Game look drew no likenesses pass'
            page.evaluate("l => viewer.setLook(l)", look)

    def frame_time():
        return page.evaluate("""() => new Promise(done => { let n = 0, t0 = performance.now(); const tick = () => { if (++n === 60) done((performance.now() - t0) / 60); else requestAnimationFrame(tick); }; requestAnimationFrame(tick); })""")
    with_it = frame_time()
    # one effect close: the picture with the likeness is not the picture without (a system that spawns seldom, as far
    # traffic does, may show nothing for a while: the next is tried)
    ranked = page.evaluate("""ids => ids.map(id => viewer.effectRoots.get(id).userData.source).sort((a, b) =>
        (viewer.data.effectSystems[b.system].emitters.filter(e => e.draw).length) - (viewer.data.effectSystems[a.system].emitters.filter(e => e.draw).length))
        .filter((o, i, all) => all.findIndex(x => x.system === o.system) === i).map(o => o.id)""", can)
    box = page.locator('#viewport > canvas').first.bounding_box()
    clip = dict(x=box['x'] + box['width'] / 2 - 200, y=box['y'] + box['height'] / 2 - 200, width=400, height=400)
    without = seen = target = None
    for target in ranked[:6]:
        page.evaluate('viewer.setLikeness(true)')
        page.evaluate('id => { viewer.setEffectsShown(true); viewer.pickEffect(id); }', target)
        page.keyboard.press('f')
        page.wait_for_timeout(300)      # (the camera framed on it drawn, before its pictures)
        page.evaluate('viewer.setEffectsShown(false)')
        page.wait_for_function('id => viewer.likenessState().drawn.includes(id)', arg=target)     # (stepped in the picture)
        assert target in like()['drawn'], like()
        page.evaluate('viewer.setLikeness(false)')
        page.wait_for_function('() => { const s = viewer.likenessState(); return !s.on && s.effects === 0 && s.particles === 0; }')
        off = like()
        assert not off['on'] and off['effects'] == 0 and off['particles'] == 0, off
        assert not page.locator('#likenessToggle').is_checked() and page.evaluate("localStorage.getItem('workshop.likeness')") == '0'
        hidden = page.screenshot(clip=clip)
        for _ in range(5):                                   # (the camera's glide to the effect may still be ending)
            again = page.screenshot(clip=clip)
            if again == hidden: break
            hidden = again; page.wait_for_timeout(400)
        assert page.screenshot(clip=clip) == hidden          # (a still picture without it)
        without = without or frame_time()
        page.evaluate('viewer.setLikeness(true)')
        page.wait_for_function('n => viewer.likenessState().effects >= n', arg=len(can))
        assert like()['effects'] >= len(can) and page.evaluate("localStorage.getItem('workshop.likeness')") == '1'
        for _ in range(12):                                  # (its textures and meshes are read first)
            if page.screenshot(clip=clip) != hidden: seen = target; break
            page.wait_for_timeout(250)
        if seen: break
    assert seen, 'no likeness changes anything in the picture'
    # (E5: an effect a building's upper floor lists is not drawn while the Floor picker cuts that floor away)
    upper = page.evaluate('ids => ids.find(id => (viewer.effectRoots.get(id).userData.source.floors ?? []).some(f => f.floor >= 1))', can)
    if upper and page.locator('#floor button[data-value="1"]').count():
        page.evaluate('id => { viewer.setEffectsShown(true); viewer.pickEffect(id); }', upper)
        page.keyboard.press('f')
        page.wait_for_timeout(300)
        page.evaluate('viewer.setEffectsShown(false)')
        page.wait_for_function('id => viewer.likenessState().drawn.includes(id)', arg=upper)
        floor_before = page.evaluate("document.getElementById('floor').value")
        choose(page, 'floor', '1')
        page.wait_for_function('id => !viewer.likenessState().drawn.includes(id)', arg=upper)
        choose(page, 'floor', floor_before or 'all')
        page.wait_for_function('id => viewer.likenessState().drawn.includes(id)', arg=upper)
    if not page.evaluate('id => viewer.effectState(id).viewOnly', target):
        likeness_project_floor(page, target)
    # a deleted effect is not drawn; Ctrl+Z draws it again (where the editor changes effects)
    page.evaluate('id => { viewer.setEffectsShown(true); viewer.pickEffect(id); }', target)
    if not page.evaluate('id => viewer.effectState(id).viewOnly', target):
        page.evaluate('document.activeElement?.blur()')
        page.keyboard.press('Delete')
        page.wait_for_function('([id, n]) => { const s = viewer.likenessState(); return !s.drawn.includes(id) && s.effects < n; }',
                               arg=[target, now['effects']])
        assert target not in like()['drawn'] and like()['effects'] < now['effects'], like()      # (its linked effects go with it)
        page.keyboard.press('Control+z')
        page.wait_for_function('n => viewer.likenessState().effects === n', arg=now['effects'])
        assert like()['effects'] == now['effects']
    page.evaluate('viewer.select(null); viewer.setEffectsShown(false)')
    assert page.evaluate('viewer.projectState()') == state
    page.evaluate('viewer.frame()')
    page.evaluate('id => viewer.select(id)', held)
    return dict(effects=now['effects'], particles=now['particles'], frameWith=round(with_it, 2), frameWithout=round(without, 2))


def likeness_project_floor(page, fx):
    """check_likeness's effect `fx` copied into a building the project draws: a copy pasted beside it, and a building
    of two floors drawn round the copy (floor 2 holding it), the Floor picker's 1 hides the copy's likeness, its
    listing naming the project's building as the Build lists it (native_effects.floor_lists' `made`), and 2 and All
    show it; both edits undone. (Before 2 December 2026 only the map's own buildings listed a moved or added effect,
    and a copy took its source's listings where it was copied from: a copied fog pod on an upper floor of a drawn
    building showed whatever floor was picked.)"""
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    floor_before = page.evaluate("document.getElementById('floor').value") or 'all'
    drawn = 'id => viewer.likenessState().drawn.includes(id)'
    page.evaluate('id => { viewer.setEffectsShown(true); viewer.pickEffect(id); }', fx)
    page.keyboard.press('f')
    page.wait_for_timeout(300)
    had = page.evaluate('[...viewer.effectRoots.keys()]')
    page.evaluate('''async () => { const T = await import('/vendor/three/three.module.js');
        await viewer.pasteSnapshot(viewer.snapshot(), new T.Matrix4().makeTranslation(96, 0, 0)); }''')
    copy = page.evaluate('ids => [...viewer.effectRoots.keys()].find(id => !ids.includes(id)) ?? null', had)
    assert copy and page.evaluate('id => viewer.effectState(id).added', copy), copy
    at = page.evaluate('id => viewer.effectState(id).at', copy)
    page.evaluate('''at => viewer.addVolumes([{ box: [at[0] - 96, at[1] - 96, at[2] - 300, at[0] + 96, at[1] + 96, at[2] - 100], floor: 0 },
        { box: [at[0] - 96, at[1] - 96, at[2] - 100, at[0] + 96, at[1] + 96, at[2] + 100], floor: 1 }], viewer.newBuilding())''', at)
    page.evaluate('viewer.select(null); viewer.setVolumesShown(false); viewer.setEffectsShown(false)')
    page.wait_for_selector('#floor button[data-value="2"]')
    page.wait_for_function(drawn, arg=copy)
    choose(page, 'floor', '1')
    page.wait_for_function(f'id => !({drawn})(id)', arg=copy)
    floors = page.evaluate('id => viewer.effectRoots.get(id).userData.floorsNow', copy)
    assert any(str(f['building']).startswith('project:') and f['floor'] == 1 for f in floors), floors
    choose(page, 'floor', '2')
    page.wait_for_function(drawn, arg=copy)
    choose(page, 'floor', 'all')
    page.wait_for_function(drawn, arg=copy)
    page.evaluate('viewer.gizmo.undo(); viewer.gizmo.undo()')
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth and not page.evaluate('id => viewer.effectRoots.has(id)', copy)
    if page.locator(f'#floor button[data-value="{floor_before}"]').count(): choose(page, 'floor', floor_before)


def check_wave_preview(page):
    """The Effects view's Wave preview (effects and sounds plan, FX2; /maps/<id>/wave.ogg, audio.py): a click on a
    sound's Play plays its wave, decoded by the browser at the length the export gives; a seek moves it and it lets go
    at its end; Stop, Escape and picking something else stop it; an id the map doesn't list shows the server's reason."""
    # (a sound the Build keeps: not the Skyranger's, which leaves after the landing by default)
    sound = page.evaluate("""(() => { const gone = new Set(viewer.movedLandingActors());
      return (viewer.data.sounds ?? []).find(s => !gone.has(s.actor) && (s.waves ?? []).some(w => viewer.data.soundWaves?.[w]?.playable))?.id ?? null; })()""")
    if not sound: return skip('effects', 'the Wave preview: the map has no sound with a playable wave')
    page.evaluate(f'viewer.pickEffect({sound!r})')
    wave = page.evaluate(f"viewer.data.sounds.find(s => s.id === {sound!r}).waves.find(w => viewer.data.soundWaves[w].playable)")
    button = page.locator('#effectWaves button[data-wave]').filter(has_text='Play').first
    assert page.locator('#effectWaves').is_visible() and button.get_attribute('data-wave') == wave
    playing = "viewer.wave() && ['playing', 'failed'].includes(viewer.wave().state)"
    button.click()
    page.wait_for_function(playing, timeout=15000)
    state = page.evaluate('viewer.wave()')
    assert state['state'] == 'playing' and state['wave'] == wave and state['volume'] == 0.6, state
    seconds = page.evaluate(f'viewer.data.soundWaves[{wave!r}].seconds')
    if seconds and state['duration']: assert abs(state['duration'] - seconds) < 0.1, (state, seconds)
    stop = page.locator(f'#effectWaves button[data-wave]').first
    assert stop.inner_text() == 'Stop'
    page.evaluate(f"viewer.seekWave({max(0, (state['duration'] or 0) - 0.5)})")
    page.wait_for_function('viewer.wave() === null', timeout=10000)     # the end lets it go
    assert stop.inner_text() == 'Play'
    stop.click()
    page.wait_for_function(playing, timeout=15000)
    stop.click()                                                        # Stop
    assert page.evaluate('viewer.wave()') is None and stop.inner_text() == 'Play'
    stop.click()
    page.wait_for_function(playing, timeout=15000)
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.wave()') is None and page.evaluate('viewer.pickedEffect()') is None
    page.evaluate(f'viewer.pickEffect({sound!r})')
    bogus = page.evaluate("viewer.data.name + '|No.Such.Wave'")
    page.evaluate(f"viewer.playWave({bogus!r})")
    page.wait_for_function('viewer.wave()?.why', timeout=10000)
    assert 'not one of this map' in page.evaluate('viewer.wave().why')
    refused = page.evaluate("w => location.origin + '/maps/' + encodeURIComponent(viewer.mapId) + '/wave.ogg?id=' + encodeURIComponent(w)", bogus)
    # another map's wave (a copy of its sound, FX4) is asked of the library, which says what it can't find
    page.evaluate("viewer.playWave('URB_NoSuchMap|No.Such.Wave')")
    page.wait_for_function("viewer.wave()?.wave === 'URB_NoSuchMap|No.Such.Wave' && viewer.wave()?.why", timeout=10000)
    assert 'URB_NoSuchMap' in page.evaluate('viewer.wave().why'), page.evaluate('viewer.wave()')
    elsewhere = page.evaluate("location.origin + '/library/wave.ogg?' + new URLSearchParams({ package: 'URB_NoSuchMap', id: 'URB_NoSuchMap|No.Such.Wave' })")
    EXPECTED.update({'Failed to load resource: the server responded with a status of 404 (Not Found)', f'HTTP 404: {refused}',
                     f'HTTP 404: {elsewhere}'})
    page.evaluate('viewer.stopWave(); viewer.pickEffect(null)')
