"""Lights, baked lighting and Game frame checks for browser_smoke.py."""
import json

from browser_common import CAMERA, choose, settled, type_pose, value


def check_light_grid(page):
    """A Lightmass area light 120 000 units out with a 2.4 million unit radius (Deluge) opened no map: the grid
    covers only the map's pieces, with cells doubled past MAX_CELLS, and still reaches every piece."""
    assert page.evaluate("""async () => {
      const {buildLightGrid,packLightGrid,sceneLightClip,MAX_CELLS,CELL}=await import('/light_grid.js');
      const far={location:[122899,2500,28972],radius:2438430},near={location:[0,0,0],radius:300};
      const scene={objects:[{location:[0,0,0],mesh:'m',scale:[1,1,1]},
                            {location:[0,0,0],mesh:'m',scale:[1024,1024,1024],environment:true}],
                   meshes:{m:{bounds:[0,0,0,500,500,10,700]}},
                   playableBounds:{min:[-800,0,-800],max:[800,500,800]},lights:[far,near]};
      const clip=sceneLightClip(scene), grid=buildLightGrid([far,near],{clip}), packed=packLightGrid(grid);
      const free=buildLightGrid([far,near],{clip:{x0:-1e5,z0:-1e5,x1:1e5,z1:1e5}});
      const at=(g,x,z)=>g.lists[Math.floor((z-g.bounds.z0)/g.cell)*g.bounds.nx+Math.floor((x-g.bounds.x0)/g.cell)];
      return clip.x1-clip.x0 < 20000 && grid.cell===CELL && packed.deepest===2
        && at(grid,0,0).length===2 && free.cell>CELL && free.lists.length<=MAX_CELLS
        && at(free,0,0).length===2 && buildLightGrid([near],{clip:{x0:5000,z0:5000,x1:6000,z1:6000}}).bounds===null;
    }""")


def check_dense_lighting(browser, url):
    """Only light 300 emits: a rendered red pixel proves lights past 128 reach the GPU."""
    probe=browser.new_page()
    probe.route('**/app.js',lambda route:route.fulfill(status=200,content_type='text/javascript',body=''))
    probe.goto(url)
    result=probe.evaluate("""async () => {
      const T=await import('/vendor/three/three.module.js');
      const {createMapLighting,withLocalLights}=await import('/lighting.js');
      const renderer=new T.WebGLRenderer(),world=new T.Scene();
      const sun=new T.DirectionalLight(0,0),hemisphere=new T.HemisphereLight(0,0,0);
      world.add(sun,sun.target,hemisphere);
      const lights=Array.from({length:300},(_,i)=>({kind:'point',enabled:true,role:'static',
        location:[0,0,10],direction:[0,0,-1],radius:100,color:[1,0,0],brightness:i===299?1:0,falloffExponent:2}));
      const lighting=createMapLighting({world,sun,hemisphere,scene:{lights},maxTextureSize:renderer.capabilities.maxTextureSize});
      lighting.apply('map',new T.Vector3(),100);
      const geometry=new T.PlaneGeometry(10,10),material=withLocalLights(new T.MeshPhongMaterial({color:0xffffff}));
      const plane=new T.Mesh(geometry,material);plane.rotation.x=-Math.PI/2;world.add(plane);
      const camera=new T.PerspectiveCamera(45,1,0.1,100);camera.position.set(0,10,10);camera.lookAt(0,0,0);
      const target=new T.WebGLRenderTarget(32,32),pixel=new Uint8Array(4);
      renderer.setRenderTarget(target);renderer.render(world,camera);renderer.readRenderTargetPixels(target,16,16,1,1,pixel);
      target.dispose();geometry.dispose();material.dispose();renderer.dispose();renderer.forceContextLoss();
      return {pixel:[...pixel],deepest:lighting.packed.deepest};
    }""")
    probe.close()
    assert result['deepest']==300 and result['pixel'][0]>50 and max(result['pixel'][1:3])<5,result


def check_light_bar(page):
    """Police Station (export 16): a sedan's standalone police light bar, which no prefab places with it, is in its
    car's assembly (compiler.assemblies, from the glass's `breaks`): it selects with the sedan, and a pasted copy's
    light bar shares the copied sedan's link tag, so it moves with the copy and not with the original."""
    pl = 'TheWorld.PersistentLevel.'
    find = """name => [...viewer.roots.values()].find(r => r.userData.source.actor === name && r.userData.source.layer === 'base')
                ?.userData.source.id"""
    body, bar = (page.evaluate(find, pl + n) for n in ('XComDestructibleActor_1056', 'XComDestructibleActor_468'))
    assert body and bar, (body, bar)
    before = page.evaluate('viewer.gizmo.active')
    page.evaluate('id => viewer.select(id)', bar)
    chosen = page.evaluate('viewer.gizmo.selection().map(r => r.userData.source.actor)')
    assert pl + 'XComDestructibleActor_1056' in chosen and pl + 'XComFracLevelActor_192' in chosen, chosen
    count, parts = page.evaluate('viewer.roots.size'), len(chosen)
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    page.keyboard.press('Control+c'); page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible'); page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n', arg=count + parts)
    tags = page.evaluate("""() => [...new Set([...viewer.roots.values()].filter(r => r.userData.source.added)
                                     .map(r => r.userData.source.prefab))]""")
    assert len(tags) == 1 and tags[0], tags
    copied_bar = page.evaluate("""() => [...viewer.roots.values()].find(r => r.userData.source.added
                                     && r.userData.source.added.from.actor.endsWith('XComDestructibleActor_468')).userData.source.id""")
    page.evaluate('id => viewer.select(id)', copied_bar)
    assert page.evaluate('viewer.gizmo.selection().length') == parts
    assert page.evaluate('viewer.gizmo.selection().every(r => r.userData.source.added)')
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count
    page.evaluate('id => viewer.select(id)', before)


def check_lights(page, is_bar):
    """Lights in the editor (private/plans/done/editor-lights-plan.md, 4.6): Shift+L shows the map's point and spot lights as
    markers; a click on a marker selects its light (ahead of the piece behind it) and opens the light panel; a typed
    brightness is one undo step and changes the reach note; Solo dims the map to the selected light; a light copies,
    pastes, deletes and comes back; the Map lighting mode takes the lights as edited; on Bar, a glowing piece moved or
    copied takes its generated lights along. An export older than 18 shows the lights view only and offers Prepare.
    Reset all puts it all back."""
    blur = lambda: page.evaluate('document.activeElement?.blur()')
    if page.evaluate('viewer.data.exporterVersion < 18'):
        assert 'Prepare now' in page.locator('#projectBanner').inner_text()
        some = page.evaluate("[...viewer.lightRoots.values()].find(r => r.userData.source.role === 'static')?.userData.source.id")
        if some:
            page.evaluate('id => viewer.select(id)', some)
            assert page.locator('#lightBrightness').is_disabled() and 'export 18' in page.locator('#lightNote').inner_text()
            page.evaluate('viewer.select(null)')
        return
    original = page.evaluate('viewer.gizmo.active')
    base = page.evaluate('viewer.lightRoots.size')
    placed = page.evaluate("viewer.data.lights.filter(l => ['point', 'spot'].includes(l.kind) && Array.isArray(l.location)).length")
    assert base >= placed > 0, (base, placed)
    blur()
    page.evaluate('viewer.setNormalLights(false); viewer.setLightsShown(false)')     # (a light added earlier turned the switch on)
    layer_shown = "[...viewer.lightRoots.values()][0].parent.visible"
    assert not page.evaluate(layer_shown) and page.evaluate('viewer.pickLight(0, 0)') is None
    page.keyboard.press('Shift+L')
    assert page.evaluate('viewer.lightsShown()') and page.evaluate(layer_shown)
    assert 'on' in page.locator('#editLights').get_attribute('class')
    # a click on an editable light's marker selects it
    light = page.evaluate("""() => { const r = [...viewer.lightRoots.values()].find(r => r.userData.source.role === 'static'
        && !r.userData.source.channels && r.userData.source.bakedInto?.length && r.visible);
      viewer.select(null); viewer.frame(r); return r.userData.source.id; }""")
    settled(page, CAMERA)
    at = page.evaluate("""id => { const r = viewer.lightRoots.get(id), front = r.userData.marker.userData.front;
      viewer.world.updateMatrixWorld(true); front.geometry.computeBoundingSphere();
      const p = front.geometry.boundingSphere.center.clone().applyMatrix4(front.matrixWorld).project(viewer.camera);
      const rect = viewer.renderer.domElement.getBoundingClientRect();
      return [rect.left + (p.x + 1) / 2 * rect.width, rect.top + (1 - p.y) / 2 * rect.height]; }""", light)
    page.mouse.click(*at)
    assert page.evaluate('viewer.gizmo.active') == light, page.evaluate('viewer.gizmo.active')
    assert page.locator('#lightBox').is_visible() and 'Baked into' in page.locator('#lightReach').inner_text()
    assert 'Lower values keep the light brighter' in page.locator('label:has(#lightFalloff)').get_attribute('title')
    # the outlines of the pieces it reaches are View options' choice, off at first
    shapes, reach_toggle = 'viewer.lightShapes.children.length', "document.getElementById('reachToggle')"
    assert not page.evaluate(reach_toggle + '.checked') and page.evaluate(shapes) == 1
    page.evaluate(reach_toggle + '.click()')
    assert page.evaluate(shapes) == 2 and '(outlined)' in page.locator('#lightReach').inner_text()
    page.evaluate(reach_toggle + '.click()')
    assert page.evaluate(shapes) == 1 and '(outlined)' not in page.locator('#lightReach').inner_text()
    values = lambda: page.evaluate('id => viewer.lightRoots.get(id).userData.values', light)
    start = values()
    page.locator('#lightBrightness').fill(str(start['brightness'] + 1)); page.locator('#lightBrightness').press('Enter')
    assert values()['brightness'] == start['brightness'] + 1 and page.evaluate('viewer.changes().lights') == 1
    assert 'Reaches about' in page.locator('#lightReach').inner_text()
    page.locator('#lightBrightness').fill('500'); page.locator('#lightBrightness').press('Enter')   # out of range: refused
    assert values() == {**start, 'brightness': start['brightness'] + 1}
    blur()
    page.keyboard.press('Control+z')
    assert values() == start and page.evaluate('viewer.changes().total') == 0
    page.keyboard.press('Control+y')
    assert values()['brightness'] == start['brightness'] + 1
    # Solo: the map dimmed, the light alone
    page.keyboard.press('o')
    assert page.evaluate('viewer.soloOn() && viewer.hemisphere.intensity < 0.2 && viewer.sun.intensity === 0')
    page.keyboard.press('o')
    assert page.evaluate('!viewer.soloOn() && viewer.hemisphere.intensity > 0.2')
    # copy, paste, delete, undo
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.45, box['y'] + box['height'] * 0.55
    page.keyboard.press('Control+c'); page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.lightRoots.size > n', arg=base)
    copy = page.evaluate('viewer.gizmo.active')
    assert page.evaluate('id => viewer.lightRoots.get(id).userData.source.added.from.actor', copy) == \
        page.evaluate('id => viewer.lightRoots.get(id).userData.source.actor', light)
    assert page.evaluate('id => viewer.lightRoots.get(id).userData.values.brightness', copy) == start['brightness'] + 1
    blur()
    page.keyboard.press('Delete')
    assert page.evaluate('viewer.lightRoots.size') == base
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.lightRoots.size') == base + 1
    # the Map lighting mode takes the lights as edited
    choose(page, 'lighting', 'game'); page.wait_for_function('viewer.lighting.counts.all === viewer.lightRecords().length')
    assert page.evaluate('viewer.lighting.counts.all === viewer.lightRecords().length')
    assert page.evaluate('id => viewer.lightRecords().some(l => l.actor === viewer.lightRoots.get(id).userData.source.actor)', copy)
    choose(page, 'lighting', 'neutral')
    page.keyboard.press('Escape')
    # drag handles: a spot light's outer cone and a point light's radius follow the pointer live, the camera stays, the
    # release is one undo step, and Escape during a drag puts it back
    values_of = lambda i: page.evaluate('id => viewer.lightRoots.get(id).userData.values', i)
    dragged = {}
    for kind, field, keys in (('spot', 'outerConeAngle', {'radius', 'outer', 'inner'}), ('point', 'radius', {'radius'})):
        lid = page.evaluate("""([kind, skip]) => { const r = [...viewer.lightRoots.values()].find(r => r.userData.source.kind === kind
            && r.userData.source.role === 'static' && !r.userData.source.channels && !r.userData.source.added && r.visible
            && r.userData.source.id !== skip && r.userData.values.radius > 150 && r.userData.values.radius < 900
            && (kind !== 'spot' || (r.userData.values.outerConeAngle > 20 && r.userData.values.outerConeAngle < 89
                                    && r.userData.values.innerConeAngle < 10)));
          viewer.select(r.userData.source.id); const e = r.matrix.elements, R = r.userData.values.radius;
          viewer.controls.target.set(e[12], e[13] - (kind === 'spot' ? R * 0.4 : 0), e[14]);
          viewer.camera.position.set(e[12] + R * 1.8, e[13] + R * 1.2, e[14] + R * 1.8); viewer.controls.update();
          return r.userData.source.id; }""", [kind, light])
        settled(page, CAMERA)
        handles = {h['key']: h for h in page.evaluate('viewer.lightHandles()')}
        assert set(handles) == keys, (kind, handles)
        start_at = handles['outer' if kind == 'spot' else 'radius']['screen']
        if kind == 'spot':   # half way to the end of its axis: narrower
            end = handles['radius']['screen']
            to = [start_at[0] + (end[0] - start_at[0]) * 0.5, start_at[1] + (end[1] - start_at[1]) * 0.5]
        else:                # further from the light: wider
            o = handles['radius']['origin']
            to = [start_at[0] + (start_at[0] - o[0]) * 0.4, start_at[1] + (start_at[1] - o[1]) * 0.4]
        before, edits = values_of(lid), page.evaluate('viewer.changes().lights')
        cam = page.evaluate('viewer.camera.position.toArray()')
        page.mouse.move(*start_at); page.mouse.down(); page.mouse.move(*to, steps=8)
        assert page.evaluate('viewer.lightDragging()') and values_of(lid)[field] != before[field], values_of(lid)
        page.keyboard.press('Escape'); page.mouse.up()
        assert values_of(lid) == before and not page.evaluate('viewer.lightDragging()')
        page.mouse.move(*start_at); page.mouse.down(); page.mouse.move(*to, steps=8); page.mouse.up()
        after = values_of(lid)
        assert (after[field] < before[field]) if kind == 'spot' else (after[field] > before[field]), (kind, before, after)
        assert {k for k in after if after[k] != before[k]} == {field}, (before, after)
        assert max(abs(a - b) for a, b in zip(page.evaluate('viewer.camera.position.toArray()'), cam)) < 1
        assert page.evaluate('viewer.changes().lights') == edits + 1 and page.evaluate('viewer.gizmo.active') == lid
        blur()
        page.keyboard.press('Control+z')
        assert values_of(lid) == before, (before, values_of(lid))
        dragged[kind] = (lid, start_at, to)
    page.keyboard.press('Escape')
    check_light_set(page, dragged['spot'][0], dragged['point'], values_of, blur)
    if is_bar:
        # the claw machine glows: its 33 generated lights follow it, and its copy gets copies of them
        claw = page.evaluate("""() => { const r = [...viewer.roots.values()].find(r => !r.userData.source.added
            && r.userData.source.actor.endsWith('.XComDestructibleActor_316')); viewer.select(r.userData.source.id); viewer.frame(r);
          return r.userData.source.id; }""")
        mine = "[...viewer.lightRoots.values()].filter(r => r.userData.source.emitterAttachment?.owner?.target?.actor?.endsWith('.XComDestructibleActor_316'))"
        assert page.evaluate(mine + '.length') == 33
        piece_x = 'id => viewer.roots.get(id).matrix.elements[12]'
        before, piece_before = page.evaluate(mine + '[0].matrix.elements[12]'), page.evaluate(piece_x, claw)
        assert 'Glows · 33 lights' in page.locator('#details').inner_text()
        type_pose(page, 'posX', 192)
        moved = page.evaluate(piece_x, claw) - piece_before
        assert abs(moved - 192) < 0.01 and abs(page.evaluate(mine + '[0].matrix.elements[12]') - before - moved) < 1e-3, moved
        assert page.evaluate('viewer.gizmo.active') == claw
        blur()
        page.keyboard.press('Control+c'); page.mouse.move(cx, cy); page.keyboard.press('Control+v')
        page.wait_for_function('viewer.placing()?.ghost.visible')
        n = page.evaluate('viewer.roots.size')
        page.mouse.click(cx, cy)
        page.wait_for_function('n => viewer.roots.size > n', arg=n)
        try:
            page.wait_for_function('viewer.derivedCopies().length === 33', timeout=5000)
        except Exception:
            raise AssertionError(page.evaluate("""() => ({ derived: viewer.derivedCopies().length,
              added: [...viewer.roots.values()].filter(r => r.userData.source.added).map(r => r.userData.source.actor) })"""))
    page.locator('#editResetAll').click()
    assert page.evaluate('viewer.changes().total') == 0 and page.evaluate('viewer.lightRoots.size') == base
    assert page.evaluate('id => JSON.stringify(viewer.lightRoots.get(id).userData.values)', light) == json.dumps(start, separators=(',', ':'))
    # (selecting a piece on the way left the Lights view: back to the normal view either way)
    page.keyboard.press('Shift+N')
    assert not page.evaluate('viewer.lightsShown() || viewer.lightsOn()')
    page.evaluate('id => viewer.select(id)', original)


def check_light_set(page, spot, point, values_of, blur):
    """Discord S25: a spot and a point light picked together take one edit each from the panel, one undo step: the kind
    line, a field reading mixed, a brightness, one colour channel (each keeping its others), the colour picker, a cone
    (the spot alone), the On tick (indeterminate where they differ); a handle drag changes the active light alone."""
    point, handle_at, handle_to = point
    depth = lambda: page.evaluate('viewer.gizmo.undoDepth()')  # noqa: E731
    both = lambda: page.evaluate('([s, p]) => { viewer.select(s); viewer.select(p, true); }', [spot, point])  # noqa: E731
    def typed(field, value):
        page.locator(field).fill(str(value)); page.locator(field).press('Enter'); blur()
    s0, n0 = values_of(spot), depth()
    # the point light's brightness made to differ (one step of its own)
    page.evaluate('p => viewer.select(p)', point)
    typed('#lightBrightness', s0['brightness'] + 1.5)
    p0 = values_of(point)
    both()
    assert page.locator('#lightKind').inner_text() == '2 lights · 1 spot, 1 point', page.locator('#lightKind').inner_text()
    assert page.locator('#lightBrightness').input_value() == '' and page.locator('#lightBrightness').get_attribute('placeholder') == 'mixed'
    assert page.locator('#lightOuterRow').is_visible() and 'cones go to the 1 spot light' in page.locator('#lightNote').inner_text()
    # a brightness typed: both lights, one undo step
    n = depth()
    typed('#lightBrightness', 3.5)
    assert values_of(spot)['brightness'] == 3.5 and values_of(point)['brightness'] == 3.5 and depth() == n + 1
    page.keyboard.press('Control+z')
    assert values_of(spot) == s0 and values_of(point) == p0
    # red typed alone: each light keeps its own green and blue
    both(); typed('#lightR', 200)
    assert values_of(spot)['color'] == [200, *s0['color'][1:]] and values_of(point)['color'] == [200, *p0['color'][1:]], (values_of(spot), values_of(point))
    page.keyboard.press('Control+z')
    # the colour picker: the whole colour on both
    both()
    page.locator('#lightColor').evaluate("e => { e.value = '#102030'; e.dispatchEvent(new Event('change', { bubbles: true })); }")
    assert values_of(spot)['color'] == [16, 32, 48] and values_of(point)['color'] == [16, 32, 48] and depth() == n + 1
    page.keyboard.press('Control+z')
    # an outer cone typed: the spot light's alone
    both(); typed('#lightOuter', 70)
    assert values_of(spot)['outerConeAngle'] == 70 and values_of(point) == p0 and depth() == n + 1, (values_of(spot), values_of(point))
    page.keyboard.press('Control+z')
    assert values_of(spot) == s0 and values_of(point) == p0
    # On: the point switched off alone, then both picked: indeterminate; a click switches both on, one undo step
    page.evaluate('p => viewer.select(p)', point)
    page.locator('#lightOn').click(); blur()
    assert values_of(point)['enabled'] is False
    both()
    assert page.locator('#lightOn').evaluate('e => e.indeterminate')
    n = depth()
    page.locator('#lightOn').click(); blur()
    assert values_of(point)['enabled'] is True and values_of(spot)['enabled'] is True and depth() == n + 1
    page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert values_of(point) == p0
    # a handle drag: the active light's alone (the point, picked last), said in the hint
    both()
    page.evaluate("""id => { const r = viewer.lightRoots.get(id), e = r.matrix.elements, R = r.userData.values.radius;
      viewer.controls.target.set(e[12], e[13], e[14]); viewer.camera.position.set(e[12] + R * 1.8, e[13] + R * 1.2, e[14] + R * 1.8);
      viewer.controls.update(); }""", point)
    settled(page, CAMERA)
    radius = {h['key']: h for h in page.evaluate('viewer.lightHandles()')}['radius']
    at, o = radius['screen'], radius['origin']
    page.mouse.move(*at); page.mouse.down()
    page.mouse.move(at[0] + (at[0] - o[0]) * 0.4, at[1] + (at[1] - o[1]) * 0.4, steps=8)
    assert 'type it in the panel for all 2' in page.locator('#dragHint').inner_text(), page.locator('#dragHint').inner_text()
    page.mouse.up()
    assert values_of(point)['radius'] != p0['radius'] and values_of(spot) == s0, (values_of(point), values_of(spot))
    blur(); page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert values_of(spot) == s0 and depth() == n0, (depth(), n0)
    page.keyboard.press('Escape')


def check_map_lights(ctx):
    """The map's own lights (export 9): neutral light by default (chosen 7 November), the map's
    switchable, and every local light inside the shader's grid; each lighting mode pictured."""
    page = ctx.page
    lights = page.evaluate("viewer.lighting.counts")
    assert lights['enabled'] > 0 and value(page,'lighting') == 'neutral', lights
    assert page.evaluate("document.getElementById('areaLights').disabled")      # (no say in the Neutral look)
    choose(page,'lighting','game')
    assert not page.evaluate("document.getElementById('areaLights').disabled")
    assert page.evaluate("viewer.lighting.grid.local.length") == lights['local']
    assert 'local lights' in page.locator('#lightCount').text_content()
    assert 'dropped' not in page.locator('#lightCount').text_content()
    if page.evaluate('viewer.data.exporterVersion >= 10'):
        assert page.evaluate("""() => {
          const {cells,indices}=viewer.lighting.packed;
          return viewer.lighting.grid.lists.every((list,c)=>{
            const first=cells[c*4],count=cells[c*4+1];
            return count===list.length && list.every((id,n)=>indices[first+n]===id);
          });
        }""")
    check_game_frame(page)
    check_baked_light(page)
    check_light_functions(page)
    # the Game look without and with its area lights, then the Neutral look, each pictured; K switches the look
    for mode, area in (('game', False), ('game', True), ('neutral', True)):
        page.evaluate('on => { const a = document.getElementById("areaLights"); a.checked = on; a.onchange(); }', area)
        choose(page,'lighting',mode)
        page.wait_for_timeout(300)      # (a frame drawn in the new light for the picture)
        page.screenshot(path=str(ctx.shot('light-%s%s' % (mode, '' if area else '-no-area'))))
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('k')
    assert value(page, 'lighting') == 'game'
    page.keyboard.press('k')
    assert value(page, 'lighting') == 'neutral'
    assert page.evaluate("viewer.sun.intensity > 0 && viewer.hemisphere.intensity > 0")


GAME_FRAME = """async () => {
  const T = await import('/vendor/three/three.module.js');
  const v = viewer, r = v.renderer, gl = r.getContext(), size = new T.Vector2();
  const read = (x, y) => { const p = new Uint8Array(4); gl.readPixels(x, y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); return [...p.slice(0, 3)]; };
  const middle = () => { r.getDrawingBufferSize(size); return [Math.floor(size.x / 2), Math.floor(size.y / 2)]; };
  // a helper's square before the camera, and one under the map's ground at the camera's target (hidden by it)
  const square = new T.Mesh(new T.PlaneGeometry(1, 1), new T.MeshBasicMaterial({ color: 0xd04020, side: T.DoubleSide }));
  const away = new T.Vector3(); v.camera.getWorldDirection(away);
  // (in front of the near plane, whatever it is: a map framed from far away has it at tens of units; the same size seen)
  const before = Math.max(10, v.camera.near * 4);
  square.position.copy(v.camera.position).addScaledVector(away, before); square.lookAt(v.camera.position); square.scale.setScalar(before / 5);
  v.world.add(square);
  try {
    const [x, y] = middle();
    v.post.draw(true); const game = read(x, y);
    r.render(v.world, v.camera); const neutral = read(x, y);
    square.position.copy(v.controls.target).addScaledVector(away, 3000); square.scale.setScalar(400); square.updateMatrixWorld(true);
    v.post.draw(true); const hidden = read(x, y);
    r.render(v.world, v.camera); const hiddenBefore = read(x, y);
    return { game, neutral, hidden, hiddenBefore };
  } finally { v.world.remove(square); square.geometry.dispose(); square.material.dispose(); }
}"""

FOG_BANDS = """async () => {
  const v = viewer, fog = v.post.fog.fogOn, on = fog.value;
  // a low camera over the map: the picture's top is far away, its bottom near
  const box = new (v.camera.position.constructor)(), centre = v.controls.target.clone();
  v.camera.position.copy(centre).add(box.set(0, 900, -2400)); v.controls.update(); v.camera.updateMatrixWorld(true);
  const pixels = async () => {
    const picture = new Image(); picture.src = v.grabView(); await picture.decode();
    const c = document.createElement('canvas'), w = c.width = picture.width, h = c.height = picture.height, g = c.getContext('2d');
    g.drawImage(picture, 0, 0);
    return { w, h, data: g.getImageData(0, 0, w, h).data };
  };
  try {
    const fogged = await pixels(); fog.value = 0; const clear = await pixels();
    // how much the fog changed each tenth of the picture, top to bottom (the sky and the background take none)
    const bands = [];
    for (let b = 0; b < 10; b++) {
      let sum = 0, n = 0;
      for (let y = Math.floor(fogged.h * b / 10); y < Math.floor(fogged.h * (b + 1) / 10); y++) {
        for (let i = y * fogged.w * 4; i < (y + 1) * fogged.w * 4; i += 4) { sum += Math.abs(fogged.data[i] - clear.data[i]) + Math.abs(fogged.data[i + 1] - clear.data[i + 1]) + Math.abs(fogged.data[i + 2] - clear.data[i + 2]); n++; }
      }
      bands.push(+(sum / n).toFixed(2));
    }
    return bands;
  } finally { fog.value = on; v.frame(); }
}"""


BAKED_POOL = """async () => {
  const v = viewer;
  // the first of the map's static spot lights that points down: its beam meets the ground below it
  const lamp = v.lightRecords().find(l => l.role === 'static' && l.kind === 'spot' && l.enabled && l.direction[2] < -0.9);
  if (!lamp) return null;
  const t = lamp.location[2] / -lamp.direction[2];
  const hit = [0, 1, 2].map(k => lamp.location[k] + lamp.direction[k] * t);
  v.controls.target.set(hit[0], 0, hit[1]); v.camera.position.set(hit[0] + 1, 1200, hit[1] + 1);
  v.controls.update(); v.camera.updateMatrixWorld(true);
  const picture = new Image(); picture.src = v.grabView(); await picture.decode();
  const c = document.createElement('canvas'), w = c.width = picture.width, h = c.height = picture.height, g = c.getContext('2d');
  g.drawImage(picture, 0, 0);
  const mean = (x0, y0, size) => { const d = g.getImageData(x0, y0, size, size).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s / (d.length / 4); };
  const s = Math.round(h / 12), centre = mean(Math.round(w / 2 - s / 2), Math.round(h / 2 - s / 2), s);
  const corners = [mean(0, 0, s), mean(w - s, 0, s), mean(0, h - s, s), mean(w - s, h - s, s)];
  v.frame();
  return { lamp: lamp.id, centre, corners };
}"""


def check_baked_light(page):
    """The map's baked light in the Game look (game-likeness plan, B2 and B3), on a map of export 44: the lightmaps
    loaded once the Game look is on, every lightmapped piece's parts lit by them with the materials still shared; a
    street lamp's pool on the ground is where the map's light is (its static light is drawn by the lightmap alone);
    the sun's shadow maps packed and taken."""
    if page.evaluate('(viewer.data.exporterVersion || 0) < 44 || !viewer.data.objects.some(o => o.lightmap)'):
        return
    page.wait_for_function('viewer.post.ready() && viewer.post.baked() && viewer.post.baked().on', timeout=120000)
    baked = page.evaluate('viewer.post.baked()')
    assert baked['parts'] > 100 and baked['atlas'], baked
    # B3: the sun's shadow from the pieces' shadow maps, packed into one atlas; none of the sun on a piece wholly in
    # its shadow (export 45)
    if page.evaluate('viewer.data.objects.some(o => o.lightmap && o.sunShadow && !o.sunShadow.factor)'):
        assert baked['shadows'] > 0 and baked['shadowAtlas'] and baked['sunShadows'], baked
    if page.evaluate('viewer.data.objects.some(o => o.lightmap && o.sunIrrelevant)'):
        assert baked['sunless'] > 0, baked
    # B4: the live lights' factor worked out on the lightmapped pieces; a piece moved is lit live and by its lightmap
    # again once undone; a static light changed lights the pieces its bake lists live, until undone
    assert baked['factor'] and 0.05 < baked['factor'] < 20 and baked['samples'] >= 20 and baked['live'] == 0, baked
    piece = page.evaluate("[...viewer.roots].find(([, r]) => r.userData.source.lightmap && !r.userData.source.hidden"
                          " && r.userData.parts?.length)[0]")
    page.evaluate('id => viewer.select(id)', piece)
    start = page.evaluate('viewer.gizmo.pose()')
    page.locator('#posX').fill(f"{start['location'][0] + 48:.2f}"); page.locator('#posX').press('Enter')
    mark = "id => viewer.roots.get(id).userData.parts[0].geometry.attributes.bakedScale0.getW(0)"
    assert page.evaluate('viewer.post.baked().live') == 1 and page.evaluate(mark, piece) == 4
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.post.baked().live') == 0 and page.evaluate(mark, piece) in (1, 2, 3)
    light = page.evaluate("(viewer.data.lights.find(l => l.role === 'static' && l.bakedInto?.length && l.enabled) || {}).id")
    if light:
        page.evaluate('id => viewer.select(id)', light)
        listed = page.evaluate("id => viewer.data.lights.find(l => l.id === id).bakedInto"
                               ".filter(k => viewer.roots.get(k)?.userData.source.lightmap).length", light)
        page.locator('#lightBrightness').fill('7.5'); page.locator('#lightBrightness').press('Enter')
        assert 0 < page.evaluate('viewer.post.baked().live') <= listed, (listed, page.evaluate('viewer.post.baked()'))
        page.keyboard.press('Control+z')
        assert page.evaluate('viewer.post.baked().live') == 0
    page.evaluate('viewer.select(null)')
    pool = page.evaluate(BAKED_POOL)
    if pool:
        assert pool['centre'] > max(pool['corners']) and pool['centre'] > 1.5 * sum(pool['corners']) / 4, pool


def check_light_functions(page):
    """The lights a light function pulses (game-likeness plan, F1; export 46), on a map that has one (DLC2_3_Furies'
    four): in the Game look each is set to its colour times its program's factor at the time asked for (the pulse's
    full at 0.5 s, none at 1.5 s), and the draw loop moves them on its own; the Neutral look leaves them."""
    if page.evaluate('!(viewer.data.lights || []).some(l => l.lightFunction)'):
        return
    assert value(page, 'lighting') == 'game'
    lights = page.evaluate('viewer.lighting.flickering')
    assert lights, 'no light pulses'
    at = 't => { viewer.lighting.flicker(t); return viewer.lighting.flickering.map(l => l.colour); }'
    full, none, half = (page.evaluate(at, t) for t in (0.5, 1.5, 0.0))
    for f, n, h in zip(full, none, half):
        assert max(f) > 0 and max(n) < 1e-6, (f, n)
        assert all(abs(hv - fv / 2) < 1e-4 * max(f) for hv, fv in zip(h, f)), (h, f)
    first = page.evaluate('viewer.lighting.flickering.map(l => l.colour)')
    page.wait_for_timeout(400)
    assert page.evaluate('viewer.lighting.flickering.map(l => l.colour)') != first      # (the draw loop's time)
    choose(page, 'lighting', 'neutral')
    page.evaluate('viewer.lighting.flicker(0.5)')
    still = page.evaluate('viewer.lighting.flickering.map(l => l.colour)')
    page.evaluate('viewer.lighting.flicker(1.5)')
    assert page.evaluate('viewer.lighting.flickering.map(l => l.colour)') == still
    choose(page, 'lighting', 'game')


def check_game_frame(page):
    """The Game look's frame (game-likeness plan, C2 and C3): drawn through the chain once its shaders are compiled, a
    helper drawn after it keeps its own colour and is still hidden behind the map's pieces; the map's fog changes the
    far part of the view more than the near."""
    page.wait_for_function('viewer.post.ready()', timeout=300000)
    probe = page.evaluate(GAME_FRAME)
    assert all(abs(a - b) <= 2 for a, b in zip(probe['game'], probe['neutral'])), probe        # (its own colour)
    assert probe['game'][0] > probe['game'][1] + 40, probe
    # under the ground: hidden in the Game look wherever the Neutral look's frame hides it (by the scene's depth)
    square = lambda p: all(abs(a - b) <= 6 for a, b in zip(p, probe['game']))
    assert square(probe['hidden']) == square(probe['hiddenBefore']), probe
    if page.evaluate('Boolean(viewer.data.atmosphere?.world?.fog?.bEnabled)'):
        bands = page.evaluate(FOG_BANDS)
        assert max(bands[:8]) > 1.2 * bands[9] and max(bands) > 1, bands      # (farther up the picture: more fog)
