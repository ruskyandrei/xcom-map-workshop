"""Fog, time, sky and TempleShip checks for browser_smoke.py."""
from browser_common import skip


def check_fog_and_colour(page, steps):
    """The window's Fog and colour section (game-likeness plan, C5b; the project's atmosphere, schema 10), on a map of
    export 43: the map's own look first and ringed, four others and every map's in a list; a look taken is one undo
    step, kept as the project's atmosphere (the members that differ), drawn in the Game look's fog and grade and counted
    in the header; a slider is one undo step on release; Reset puts the map's own back."""
    if not page.evaluate('Boolean(viewer.data.atmosphere)'):
        return
    page.wait_for_function('viewer.mapSettings().atmosphere.looks.length > 1', timeout=10000)
    if not page.locator('#mapLookSection').evaluate('e => e.open'):
        page.locator('#mapLookSection > summary').click()
    st = page.evaluate('viewer.mapSettings().atmosphere')
    assert st['looks'][0]['name'] == "This map's own" and st['looks'][0]['on'] and st['record'] is None, st
    assert 3 <= len(st['looks']) <= 5 and st['all'] > 10 and not st['changed'], st
    assert st['fog'] and st['colour'].startswith('tint '), st
    # a look of another map: one undo step, the project's record, the view's grade, the header
    page.locator('#mapLooks button.fogcard').nth(1).click()
    taken = page.evaluate('viewer.mapSettings().atmosphere')
    assert taken['record'] and taken['looks'][1]['on'] and taken['changed'], taken
    assert page.evaluate('viewer.editState().atmosphere') == taken['record']
    assert page.evaluate('viewer.changes().atmosphere') == 1 and 'fog and colour changed' in page.locator('#editCount').inner_text()
    colorize = taken['record'].get('postProcess', {}).get('Scene_Colorize')
    if colorize:
        assert page.evaluate('viewer.post.now().settings.Scene_Colorize') == colorize
    page.evaluate('viewer.gizmo.undo()')
    assert page.evaluate('viewer.mapSettings().atmosphere.record') is None
    # a slider: the fog's density, one undo step on release
    page.locator('#mapFogFold summary').click()
    page.evaluate("""() => { const s = document.querySelector('#mapFogSliders input'); s.value = '0.25';
                             s.dispatchEvent(new Event('input')); s.dispatchEvent(new Event('change')); }""")
    assert page.evaluate('viewer.mapSettings().atmosphere.record') == dict(fog=dict(FogDensity=0.25))
    page.locator('#mapLookReset').click()
    assert page.evaluate('viewer.mapSettings().atmosphere.record') is None
    page.evaluate('viewer.gizmo.undo()')
    assert page.evaluate('viewer.mapSettings().atmosphere.record') == dict(fog=dict(FogDensity=0.25))
    page.evaluate('viewer.gizmo.undo()')
    assert page.evaluate('viewer.mapSettings().atmosphere.record') is None
    assert page.evaluate('viewer.changes().atmosphere') == 0 and page.evaluate('viewer.gizmo.canUndo()') == steps


def check_time_of_day(page):
    """The Map settings window's Sun, moon and sky section (game-likeness plan, T-S1; the project's sun, schema 10), on
    Bar's moon, in the Game look: the bar's knob at the map's own time, where the bar changes nothing (a key away and
    back leaves no record and the light as it was); a drag along the bar to the afternoon lights the view as the curve
    says (the sun's colour, height and the sky light) while it moves, and is one undo step on release, the project's sun
    in the edit state and counted in the header, the fog and colour of the hour marked in Fog and colour; Ctrl+Z puts the
    map's own back. In the Lights view the sun or moon's marker on its arc is dragged for the time too, one undo step."""
    if not page.evaluate("viewer.data.exporterVersion >= 43 && Boolean(viewer.data.atmosphere)"):
        return skip('time-of-day', 'needs a map of export 43 or later', whole=True)
    page.wait_for_function('viewer.timeOfDay().ready', timeout=20000)
    assert page.evaluate("viewer.setLook('game')")
    page.wait_for_function('viewer.post.ready()', timeout=180000)
    light = ("(() => ({ colour: viewer.sun.color.toArray(), intensity: viewer.sun.intensity, at: viewer.sun.position.clone()"
             ".sub(viewer.sun.target.position).normalize().toArray(), sky: viewer.hemisphere.color.toArray() }))()")
    near = lambda a, b, eps=1e-4: all(abs(x - y) <= eps for x, y in zip(a, b))  # noqa: E731
    same = lambda a, b: all(near(a[k], b[k]) for k in ('colour', 'at', 'sky')) and abs(a['intensity'] - b['intensity']) < 1e-4  # noqa: E731
    st = page.evaluate('viewer.timeOfDay()')
    assert st['record'] is None and st['view'] is None and st['own']['time'] == 1, st
    own = page.evaluate(light)
    steps = page.evaluate('viewer.gizmo.undoDepth()')
    page.evaluate('viewer.showMapSettings()')
    page.wait_for_function('viewer.mapSettings().open && viewer.mapSettings().sun.shown', timeout=10000)
    section = page.evaluate('viewer.mapSettings().sun')
    assert section['time'].startswith("01:00 · night") and abs(section['knob'] - 100 / 24) < 0.01, section
    assert section['words'].startswith('Moon high'), section
    # the bar at the map's own time changes nothing: five minutes on and back is the map's own again (two steps)
    page.locator('#mapTimeBar').focus()
    page.keyboard.press('ArrowRight')
    assert abs(page.evaluate('viewer.timeOfDay().record.time') - (1 + 5 / 60)) < 1e-3
    page.keyboard.press('ArrowLeft')
    page.wait_for_timeout(150)
    assert page.evaluate('viewer.timeOfDay().record') is None and page.evaluate('viewer.editState().sun') is None
    assert page.evaluate('viewer.editState().atmosphere') is None
    assert same(page.evaluate(light), own), (page.evaluate(light), own)
    page.evaluate('viewer.gizmo.undo()'); page.evaluate('viewer.gizmo.undo()')
    assert page.evaluate('viewer.gizmo.undoDepth()') == steps
    # a drag along the bar: the view follows while it moves, no step until it is let go
    box = page.locator('#mapTimeBar').bounding_box()
    at = lambda hours: box['x'] + box['width'] * hours / 24  # noqa: E731
    y = box['y'] + box['height'] / 2
    page.mouse.move(at(1), y); page.mouse.down()
    for hours in (3, 6, 9, 12, 15.5):
        page.mouse.move(at(hours), y, steps=3)
    page.wait_for_timeout(200)
    moving = page.evaluate('viewer.timeOfDay()')
    assert moving['record'] and abs(moving['record']['time'] - 15.5) < 0.1, moving['record']
    assert page.evaluate('viewer.gizmo.undoDepth()') == steps and not same(page.evaluate(light), own)
    page.mouse.up()
    page.wait_for_timeout(200)
    kept = page.evaluate('viewer.timeOfDay()')['record']
    assert page.evaluate('viewer.gizmo.undoDepth()') == steps + 1, 'one undo step a drag'
    assert kept['timeOfDay'] == 'auto' and kept['light']['color'][0] == 255 and kept['light']['color'][2] < 220, kept
    lit = page.evaluate(light)
    assert lit['colour'][0] > 0.9 and lit['colour'][2] < lit['colour'][0] and lit['at'][1] > 0.4, lit     # (a warm sun, half way up)
    assert not near(lit['sky'], own['sky'], 1e-3), (lit['sky'], own['sky'])
    assert page.evaluate('viewer.editState().sun') == kept
    assert page.evaluate('viewer.changes().sun') == 1 and 'time of day set' in page.locator('#editCount').inner_text()
    section = page.evaluate('viewer.mapSettings().sun')
    assert section['time'].startswith('15:30 · afternoon') and 'set by the time' in section['hour'], section
    # the fog and colour of the hour: in the project's atmosphere, marked in Fog and colour
    tint = page.evaluate('viewer.editState().atmosphere.postProcess.Scene_Colorize')
    assert tint[0] < 1 and tint[2] > 1.1, tint          # (the day maps' bluer tint, most of the way to 16:00's)
    if not page.locator('#mapLookSection').evaluate('e => e.open'):
        page.locator('#mapLookSection > summary').click()
    page.locator('#mapColourFold summary').click()
    assert page.locator('#mapTintMark').is_visible() and page.locator('#mapTintMark').inner_text() == 'the hour'
    # Ctrl+Z: the map's own again, its light as it was
    page.evaluate('viewer.gizmo.undo()')
    page.wait_for_timeout(150)
    assert page.evaluate('viewer.timeOfDay().record') is None and page.evaluate('viewer.editState().atmosphere') is None
    assert same(page.evaluate(light), own), (page.evaluate(light), own)
    assert page.evaluate('viewer.mapSettings().sun.time').startswith('01:00')
    page.keyboard.press('Escape')
    assert not page.evaluate('viewer.mapSettings().open')
    # the marker in the Lights view: dragged up its arc, one undo step
    # (the map framed as it opens: an earlier check of the whole run, clear-map's among them, can leave the camera where
    # the marker is off the view)
    page.evaluate('viewer.setLightsShown(true); viewer.frame()')
    page.wait_for_function('viewer.timeOfDay().marker !== null', timeout=5000)
    # (a frame drawn first: the marker drawn while the window was open stands where the framing had the sun before, until
    # the next frame places it)
    page.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
    point, size = page.evaluate('viewer.timeOfDay().markerAt'), page.viewport_size
    assert point, 'the marker is behind the camera'
    assert 0 <= point[0] < size['width'] and 0 <= point[1] < size['height'], f'the marker is off the view at {point}'
    # (the press must reach the view: a banner or panel over the marker takes it, as clear-map's eight-second banner did
    # on a run fast enough to come here within those seconds)
    over = page.evaluate("([x, y]) => { const e = document.elementFromPoint(x, y); return e === viewer.renderer.domElement ? null "
                         ": e ? e.id || e.className || e.tagName : 'nothing'; }", point)
    assert over is None, f'the marker at {point} is under {over}, not the view'
    page.mouse.move(*point); page.mouse.down()
    page.mouse.move(point[0] + 60, point[1] + 120, steps=6)
    assert page.evaluate('viewer.timeOfDay().dragging')
    page.mouse.up()
    page.wait_for_timeout(150)
    moved = page.evaluate('viewer.timeOfDay()')['record']
    assert moved and moved['time'] != 1 and page.evaluate('viewer.gizmo.undoDepth()') == steps + 1, moved
    page.evaluate('viewer.gizmo.undo()')
    assert page.evaluate('viewer.timeOfDay().record') is None and page.evaluate('viewer.gizmo.undoDepth()') == steps
    page.evaluate('viewer.setLightsShown(false)')
    page.evaluate("viewer.setLook('neutral')")


def check_sky_choice(page):
    """The Sun, moon and sky section's Sky row (game-likeness plan, T-S6), on Bar (its two night domes), in the Game
    look: the map's own sky first; another map's sky chosen is one undo step, the project's sun saying the dome, its
    copies drawn where Bar's two domes stand (those drawn no longer) in the Game look alone; Follows the light at Bar's own
    time is Bar's own night sky (no dome brought) and the noon sky once the bar is moved to noon; Ctrl+Z steps back."""
    if not page.evaluate("viewer.data.exporterVersion >= 43 && Boolean(viewer.data.atmosphere)"):
        return skip('sky-choice', 'needs a map of export 43 or later', whole=True)
    page.wait_for_function('viewer.timeOfDay().ready', timeout=20000)
    st = page.evaluate('viewer.timeOfDay()')
    assert [d['material'] for d in st['own']['domes']] == ['Skybox.Materials.NightSky'] * 2, st['own']
    assert page.evaluate("viewer.setLook('game')")
    page.wait_for_function('viewer.post.ready()', timeout=180000)
    steps = page.evaluate('viewer.gizmo.undoDepth()')
    page.evaluate('viewer.showMapSettings()')
    page.wait_for_function('viewer.mapSettings().open && viewer.mapSettings().sun.shown', timeout=10000)
    section = page.evaluate('viewer.mapSettings().sun')
    assert section['skyShown'] and section['sky'] == 'own', section
    noon = 'URB_TruckStop_EWI|XComLevelActor_46'
    assert section['skyOptions'][:2] == ['own', 'follow'] and noon in section['skyOptions'], section['skyOptions']
    assert page.evaluate('viewer.timeOfDay().dome.ownShown') == 2
    # another map's sky: one undo step; its dome drawn where Bar's two stand, in the chosen dome's own material
    page.locator('#mapSunSky').select_option(noon)
    assert page.evaluate('viewer.gizmo.undoDepth()') == steps + 1
    assert page.evaluate('viewer.editState().sun.dome') == {'map': 'URB_TruckStop_EWI', 'actor': 'XComLevelActor_46'}
    page.wait_for_function('viewer.timeOfDay().dome.drawn === 2 || viewer.timeOfDay().dome.why', timeout=60000)
    dome = page.evaluate('viewer.timeOfDay().dome')
    assert dome['why'] is None and dome['shown'] == 2 and dome['replaced'] == 2 and dome['ownShown'] == 0, dome
    assert dome['materials'] == ['Skybox.Materials.NoonSky'] * 2, dome
    assert page.evaluate('viewer.mapSettings().sun.sky') == noon
    # the Neutral look draws no sky, the chosen one included
    page.evaluate("viewer.setLook('neutral')")
    page.wait_for_timeout(100)
    dome = page.evaluate('viewer.timeOfDay().dome')
    assert dome['shown'] == 0 and dome['ownShown'] == 0, dome
    assert page.evaluate("viewer.setLook('game')")
    # following the light at Bar's own time (night): Bar's own night sky, no dome brought; at noon the noon sky
    page.locator('#mapSunSky').select_option('follow')
    assert page.evaluate('viewer.editState().sun.dome') == {'follows': True}
    page.wait_for_function('viewer.timeOfDay().dome.drawn === 0', timeout=10000)
    assert page.evaluate('viewer.timeOfDay().dome.ownShown') == 2
    page.locator('#mapTimeBar').focus()
    for _ in range(12):
        page.keyboard.press('Shift+ArrowRight')
    assert abs(page.evaluate('viewer.timeOfDay().record.time') - 13) < 1e-3
    assert page.evaluate('viewer.editState().sun.dome') == {'map': 'URB_TruckStop_EWI', 'actor': 'XComLevelActor_46', 'follows': True}
    page.wait_for_function('viewer.timeOfDay().dome.drawn === 2', timeout=60000)
    assert page.evaluate('viewer.mapSettings().sun.sky') == 'follow'
    # back, one step at a time, to the map's own sky
    for _ in range(14):
        page.evaluate('viewer.gizmo.undo()')
    assert page.evaluate('viewer.gizmo.undoDepth()') == steps and page.evaluate('viewer.timeOfDay().record') is None
    page.wait_for_function('viewer.timeOfDay().dome.drawn === 0 && viewer.timeOfDay().dome.ownShown === 2', timeout=10000)
    page.keyboard.press('Escape')
    page.evaluate("viewer.setLook('neutral')")


def check_sky_ground(page):
    """The ground under a point in the Game look, on Bar (its two night domes, shown in that look alone): the domes are
    no ground. groundAt finds there the floor the Neutral look finds, and a wall drawn from the Build menu in the Game
    look stands on the ground, its ghost while it is drawn too. (A line down from inside a dome took the top of the
    dome's one collision solid, some 66000 up, and the drawing went up there, out of sight.)"""
    if not page.evaluate("viewer.data.exporterVersion >= 43 && Boolean(viewer.data.atmosphere)"):
        return skip('sky-ground', 'needs a map of export 43 or later', whole=True)
    at = [719.0, -1681.0]       # (the street by one of Bar's landing zones)
    page.evaluate("viewer.setLook('neutral')")
    page.evaluate('p => viewer.groundAt(p[0], p[1], 464)', at)     # (it asks for the map's collision)
    page.wait_for_function('viewer.collisionRead() !== null', timeout=60000)
    floor = page.evaluate('p => viewer.groundAt(p[0], p[1], 464)', at)
    assert floor is not None and abs(floor) < 200, floor
    assert page.evaluate("viewer.setLook('game')")
    page.wait_for_function('viewer.post.ready()', timeout=180000)
    domes = page.evaluate("[...viewer.roots.values()].filter(r => r.userData.source.environment && r.visible).length")
    assert domes == 2, domes
    game = page.evaluate('p => viewer.groundAt(p[0], p[1], 464)', at)
    assert game == floor, (floor, game)
    # a wall drawn there in the Game look, a tile line long: its ghost and the wall stay by the ground
    page.evaluate("""c => { viewer.controls.target.set(c[0], c[2], c[1]); viewer.camera.position.set(c[0] + 500, c[2] + 900, c[1] + 900);
      viewer.camera.lookAt(c[0], c[2], c[1]); viewer.controls.update(); }""", [*at, floor])
    page.wait_for_timeout(300)      # (a frame drawn from where the camera was put: screenOf reads its matrices)
    snap_was, steps = page.evaluate('viewer.gizmo.snap'), page.evaluate('viewer.gizmo.undoDepth()')
    page.evaluate("viewer.setSnapMode('tile')")
    page.evaluate("viewer.startBuild('wall')")
    page.wait_for_function("viewer.buildTool() === 'wall' && viewer.wallDrawing()?.ready", timeout=90000)
    a = page.evaluate('p => viewer.screenOf(p)', [*at, floor])
    b = page.evaluate('p => viewer.screenOf(p)', [at[0] + 384, at[1], floor])
    page.mouse.move(*a); page.mouse.down(); page.mouse.move(*b, steps=12)
    ghost = page.evaluate('viewer.wallDrawing().last.location')
    page.mouse.up()
    page.wait_for_function("viewer.gizmo.active && viewer.wallState(viewer.gizmo.active)", timeout=60000)
    made = page.evaluate('viewer.wallState(viewer.gizmo.active).location')
    assert abs(made[2] - floor) <= 64 and abs(ghost[2] - made[2]) < 1e-2, (floor, ghost, made)
    page.evaluate('viewer.gizmo.undo()')
    assert page.evaluate('viewer.gizmo.undoDepth()') == steps
    page.evaluate('s => viewer.setSnapMode(s)', snap_was)
    page.keyboard.press('Escape')
    page.evaluate("viewer.setLook('neutral')")
    return dict(floor=floor, wall=made[2])


def check_temple_interior(ctx):
    """TempleShip (export 11) opens in Interior: its backdrop, roof and helpers hidden, every piece where its matrix
    says; the report counts the pieces then drawn."""
    page = ctx.page
    assert ctx.report['initialView'] == 'interior'
    assert page.evaluate("[...viewer.roots.values()].every(r=>!['backdrop','roof','helper'].includes(r.userData.source.sceneryRole)||!r.visible)")
    assert page.evaluate("[...viewer.roots.values()].every(r=>r.userData.source.matrix.every((v,i)=>Math.abs(v-r.matrix.elements[i])<1e-5))")
    ctx.report['interiorPieces'] = page.evaluate('[...viewer.roots.values()].filter(r=>r.visible).length')
    page.screenshot(path=str(ctx.shot('interior')))


def check_temple_look(ctx):
    """TempleShip's alien materials: their glow from the emissive texture the export names and glowing energy, and no
    alpha test where the material isn't masked. A material drawn by its program (export 43, the game-likeness plan's
    A6) glows by the program's glow output, which reads that texture, and has no emissive map of its own; one drawn
    without a program (?programs=off, or a program that can't be drawn) by its emissive map."""
    appearance=ctx.page.evaluate("""() => {
      let emissive=0,energy=0,wrongMasks=0;
      for(const root of viewer.roots.values()) root.traverse(part=>{
        if(!part.isMesh)return;
        const material=part.userData.baseMaterial;
        const info=viewer.data.materials[root.userData.source.materials[0]];
        const texture=String(info?.emissive ?? '').split('-')[0];      // (a channel of it: '<key>-G')
        const glows=material.userData.program
          ? Boolean(info?.program?.outputs?.glow) && material.userData.programTextures?.length > 0
            && Object.values(info.program.textures ?? {}).some(t => t.texture === texture)
          : Boolean(material.emissiveMap);
        if(info?.render.family==='alien' && glows)emissive++;
        if(info?.render.family==='alien-energy' && material.emissiveIntensity>0)energy++;
        if(info?.render.family==='alien' && !info.staticSwitches.OpacityMasked && material.alphaTest!==0)wrongMasks++;
      });
      return {emissive,energy,wrongMasks};
    }""")
    assert appearance['emissive']>0 and appearance['energy']>0 and appearance['wrongMasks']==0,appearance
