"""Camera navigation and view controls for browser_smoke.py."""
from browser_common import CAMERA, camera_delta, check_option, choose, settled, skip, value


def check_arrow_pan(page):
    """The arrow keys and WASD move the camera: target and camera together. By default they pan across the map at a
    constant height; with View options' Keys move along the view, forward and back follow the camera's facing."""
    page.evaluate('document.activeElement && document.activeElement.blur()')
    state = CAMERA

    def held(key):
        before = page.evaluate(state)
        page.keyboard.down(key); page.wait_for_timeout(300); page.keyboard.up(key); page.wait_for_timeout(100)
        after = page.evaluate(state)
        dc = [a - b for a, b in zip(after['c'], before['c'])]
        dt = [a - b for a, b in zip(after['t'], before['t'])]
        assert all(abs(a - b) < 1e-3 for a, b in zip(dc, dt)), (key, dc, dt)
        return before, dc

    keys = (('ArrowUp', 'w', 1), ('ArrowDown', 's', -1), ('ArrowRight', 'd', 1), ('ArrowLeft', 'a', -1))
    for arrow, letter, sign in keys:
        for key in (arrow, letter):
            before, dc = held(key)
            assert abs(dc[1]) < 1e-3 and (dc[0] ** 2 + dc[2] ** 2) ** 0.5 > 10, (key, dc)
            # Forward is the view's direction laid flat; right is across it.
            f = [before['t'][0] - before['c'][0], before['t'][2] - before['c'][2]]
            along = (dc[0] * f[0] + dc[2] * f[1]) / ((f[0] ** 2 + f[1] ** 2) ** 0.5)
            across = (dc[0] * -f[1] + dc[2] * f[0]) / ((f[0] ** 2 + f[1] ** 2) ** 0.5)
            if arrow in ('ArrowUp', 'ArrowDown'):
                assert along * sign > 10 and abs(across) < 1, (key, along, across)
            else:
                # Right of the view: forward x up, (-f.z, f.x) on the ground, as for a camera looking down -z.
                assert across * sign > 10 and abs(along) < 1, (key, along, across)
    # The same speed close in as far out (it once followed the distance to the point looked at).
    far = page.evaluate("viewer.camera.position.distanceTo(viewer.controls.target)")
    moves = []
    for scale in (1, 1 / 8):
        page.evaluate('''s => { const c = viewer.camera, t = viewer.controls.target;
          c.position.sub(t).multiplyScalar(s).add(t); viewer.controls.update(); }''', scale)
        moves.append(sum(x * x for x in held('ArrowUp')[1]) ** 0.5)
        page.evaluate('''s => { const c = viewer.camera, t = viewer.controls.target;
          c.position.sub(t).multiplyScalar(1 / s).add(t); viewer.controls.update(); }''', scale)
    assert 0.5 < moves[1] / moves[0] < 2, (far, moves)
    # Along the view: forward and back follow the camera's facing, tilt and all; sideways stays level.
    check_option(page, 'flyKeys', True)
    page.keyboard.press('Escape')
    page.evaluate('document.activeElement && document.activeElement.blur()')
    assert page.evaluate("localStorage.getItem('workshop.flyKeys')") == '1'
    try:
        for arrow, letter, sign in keys:
            for key in (arrow, letter):
                before, dc = held(key)
                f = [t - c for t, c in zip(before['t'], before['c'])]
                fn = sum(x * x for x in f) ** 0.5
                f = [x / fn for x in f]
                dn = sum(x * x for x in dc) ** 0.5
                assert dn > 10, (key, dc)
                along = sum(a * b for a, b in zip(dc, f))
                if arrow in ('ArrowUp', 'ArrowDown'):
                    # the whole move is along the facing, which tilts down: forward descends
                    assert along * sign > 0 and abs(abs(along) - dn) < 1e-3 * dn, (key, dc, f)
                    assert abs(f[1]) < 0.05 or dc[1] * f[1] * sign > 0, (key, dc, f)
                else:
                    assert abs(dc[1]) < 1e-3 and abs(along) < 1e-3 * dn, (key, dc, f)
                    across = (dc[0] * -f[2] + dc[2] * f[0]) / ((f[0] ** 2 + f[2] ** 2) ** 0.5)
                    assert across * sign > 10, (key, across)
        check_turn(page, fly=True)
        check_drag_look(page, fly=True)
    finally:
        check_option(page, 'flyKeys', False)
        page.keyboard.press('Escape')
    check_turn(page, fly=False)
    check_drag_look(page, fly=False)
    check_tool_keys(page)
    check_camera_speeds(page)
    # Typing in a field keeps the keys. (The Add panel's filter: the panel opened first, as a hidden field takes no
    # focus, and the keys then went to the camera: why the full run failed here since the camera checks moved on.)
    page.keyboard.press('p')
    page.locator('#libFilter').wait_for(state='visible')
    page.locator('#libFilter').focus()
    assert page.evaluate("document.activeElement?.id") == 'libFilter'
    before = settled(page, state)
    for key in ('ArrowUp', 'w', 'q', 'e'):
        page.keyboard.down(key); page.wait_for_timeout(200); page.keyboard.up(key)
    after = page.evaluate(state)
    assert camera_delta(before, after) < 1e-3, (before, after)
    page.evaluate('document.activeElement.blur()')
    page.keyboard.press('p')
    page.locator('#libFilter').wait_for(state='hidden')


def check_camera_speeds(page):
    """View options' camera speeds (Discord feedback S2, S3) scale the keys' move and turn and the drag's orbit,
    remembered, a double-click putting a slider back to 1; and Shift pressed while a move key is already held speeds it
    up at once (Discord feedback B1)."""
    page.evaluate('document.activeElement && document.activeElement.blur()')
    measure = """async ([key, shiftAfter]) => {
      const wait = ms => new Promise(r => setTimeout(r, ms)), cam = viewer.camera, t = viewer.controls.target;
      const send = (type, k, shift) => document.dispatchEvent(new KeyboardEvent(type, {key: k, shiftKey: shift, bubbles: true}));
      const angle = () => Math.atan2(cam.position.x - t.x, cam.position.z - t.z);
      const sample = async () => {
        const p = cam.position.clone(), a = angle(), t0 = performance.now();
        await wait(400);
        const s = (performance.now() - t0) / 1000, d = angle() - a;
        return {move: cam.position.distanceTo(p) / s, turn: Math.abs(Math.atan2(Math.sin(d), Math.cos(d))) / s};
      };
      send('keydown', key, false); await wait(120);
      const plain = await sample();
      let fast = null;
      if (shiftAfter) { send('keydown', 'Shift', true); await wait(80); fast = await sample(); send('keyup', 'Shift', false); }
      send('keyup', key, false); await wait(80);
      return {plain, fast};
    }"""
    def slide(id, v):
        page.evaluate("([id, v]) => { const e = document.getElementById(id); e.value = String(v); e.dispatchEvent(new Event('input')); }", [id, v])
    base = page.evaluate(measure, ['w', True])
    assert base['plain']['move'] > 100, base
    assert 2.6 < base['fast']['move'] / base['plain']['move'] < 3.4, base       # Shift during the hold: three times
    slide('moveSpeed', 0.5)
    half = page.evaluate(measure, ['w', False])
    assert 0.4 < half['plain']['move'] / base['plain']['move'] < 0.6, (base, half)
    assert page.evaluate("localStorage.getItem('workshop.moveSpeed')") == '0.5'
    assert page.locator('#moveSpeedValue').text_content() == '×0.50'
    page.locator('#moveSpeed').dispatch_event('dblclick')
    assert page.evaluate("document.getElementById('moveSpeed').value") == '1'
    assert page.evaluate("localStorage.getItem('workshop.moveSpeed')") == '1'
    turn = page.evaluate(measure, ['q', False])
    slide('turnSpeed', 2)
    turned = page.evaluate(measure, ['q', False])
    assert 1.6 < turned['plain']['turn'] / turn['plain']['turn'] < 2.4, (turn, turned)
    slide('turnSpeed', 1)
    slide('dragSpeed', 2)
    assert page.evaluate('viewer.controls.rotateSpeed') == 2
    slide('dragSpeed', 1)
    assert page.evaluate('viewer.controls.rotateSpeed') == 1


def check_pivot(page):
    """C, or the rail's pivot button, puts the gizmo on the selection's centre (Discord feedback S4): a typed turn then
    turns about the middle, so the piece's box stays where it was; with tile snap the pivot keeps to a tile's centre or
    corner. Back to the origin, the gizmo sits on the piece's own pivot again. The selection it found is put back:
    the checks after it go on with the piece selected before it."""
    page.evaluate('document.activeElement && document.activeElement.blur()')
    before = page.evaluate('viewer.gizmo.active')
    page.evaluate('viewer.select(null)')
    picked = page.evaluate("""async () => {
      const T = await import('/vendor/three/three.module.js');
      // a visible piece whose own pivot stands well off its middle across (game x, y are the viewer's x, z)
      const root = [...viewer.roots.values()].find(r => {
        const o = r.userData.source;
        if (!r.visible || r.userData.deleted || o.light || !o.location) return false;
        const box = new T.Box3().setFromObject(r), s = box.getSize(new T.Vector3()), c = box.getCenter(new T.Vector3());
        return s.x > 60 && s.z > 60 && s.x < 2000 && s.z < 2000 && Math.hypot(c.x - o.location[0], c.z - o.location[1]) > 40;
      });
      return root ? root.userData.source.id : null;
    }""")
    assert picked, 'no piece to turn'
    page.evaluate('id => viewer.select(id)', picked)
    middle = """async () => {
      const T = await import('/vendor/three/three.module.js');
      const box = new T.Box3();
      for (const r of viewer.gizmo.selection()) box.expandByObject(r);
      return {box: box.getCenter(new T.Vector3()).toArray(), proxy: viewer.gizmo.controls.object.position.toArray()};
    }"""
    assert page.evaluate('viewer.gizmo.pivot') == 'origin'
    at_origin = page.evaluate(middle)
    page.keyboard.press('c')
    assert page.evaluate('viewer.gizmo.pivot') == 'centre'
    assert page.evaluate("localStorage.getItem('workshop.pivot')") == 'centre'
    assert page.locator('#editPivot').get_attribute('aria-pressed') == 'true'
    at_centre = page.evaluate(middle)
    assert max(abs(a - b) for a, b in zip(at_centre['proxy'], at_centre['box'])) < 0.01, at_centre
    assert max(abs(a - b) for a, b in zip(at_origin['proxy'], at_origin['box'])) > 1, at_origin
    # the pose fields still show the piece's own pivot
    start = page.evaluate('viewer.gizmo.pose()')
    assert max(abs(a - b) for a, b in zip(start['location'], [at_origin['proxy'][0], at_origin['proxy'][2], at_origin['proxy'][1]])) < 0.01
    # a typed half turn about the middle: the box's middle stays, the piece's pivot moves
    page.locator('#rotY').fill(f"{start['rotation'][1] + 180:.2f}"); page.locator('#rotY').press('Enter')
    turned, after = page.evaluate('viewer.gizmo.pose()'), page.evaluate(middle)
    assert max(abs(a - b) for a, b in zip(after['box'], at_centre['box'])) < 0.5, (at_centre, after)
    assert max(abs(a - b) for a, b in zip(turned['location'], start['location'])) > 1, (start, turned)
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.gizmo.edited().length') == 0
    # a half turn on the ring, as TransformControls makes one: the handle turned in place between its mouseDown and
    # mouseUp; the same holds
    page.evaluate("""async () => {
      const T = await import('/vendor/three/three.module.js');
      const c = viewer.gizmo.controls, p = c.object;
      viewer.gizmo.setMode('rotate');
      c.dispatchEvent({type: 'mouseDown'});
      p.quaternion.premultiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 1, 0), Math.PI)); p.updateMatrixWorld(true);
      c.dispatchEvent({type: 'objectChange'}); c.dispatchEvent({type: 'mouseUp'});
      viewer.gizmo.setMode('translate');
    }""")
    dragged, after = page.evaluate('viewer.gizmo.pose()'), page.evaluate(middle)
    assert max(abs(a - b) for a, b in zip(after['box'], at_centre['box'])) < 0.5, (at_centre, after)
    assert max(abs(a - b) for a, b in zip(dragged['location'], turned['location'])) < 0.5, (turned, dragged)
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.gizmo.edited().length') == 0
    # tile snap: the pivot on a tile corner or centre across
    if page.evaluate('Boolean(viewer.data.tileGrid?.origin)'):
        was = page.evaluate('viewer.gizmo.snap')
        page.evaluate("viewer.gizmo.setSnap('tile')")
        p = page.evaluate('viewer.gizmo.controls.object.position.toArray()')
        o = page.evaluate('viewer.data.tileGrid.origin')
        steps = [(p[0] - o[0]) / 48, (p[2] - o[1]) / 48]
        assert all(abs(s - round(s)) < 1e-3 for s in steps) and round(steps[0]) % 2 == round(steps[1]) % 2, (p, o)
        page.evaluate('s => viewer.gizmo.setSnap(s)', was)
    page.locator('#editPivot').click()
    assert page.evaluate('viewer.gizmo.pivot') == 'origin' and page.evaluate("localStorage.getItem('workshop.pivot')") == 'origin'
    back = page.evaluate(middle)
    assert max(abs(a - b) for a, b in zip(back['proxy'], at_origin['proxy'])) < 0.01, (at_origin, back)
    page.evaluate('id => viewer.select(id)', before)


def check_text_select(page):
    """The page's text doesn't select (Discord feedback S7); a piece's details and the build log do."""
    styles = page.evaluate("""() => Object.fromEntries(['body', '#details', '#buildLog', '#dragHint', '#help']
      .map(s => [s, getComputedStyle(document.querySelector(s)).userSelect]))""")
    assert styles['body'] == 'none' and styles['#dragHint'] == 'none' and styles['#help'] == 'none', styles
    assert styles['#details'] == 'text' and styles['#buildLog'] == 'text', styles


def check_turn(page, fly):
    """Q and E turn the view left and right about the vertical, keeping the tilt: round the point it looks at, or with
    Keys move along the view, where the camera stands."""
    page.evaluate('document.activeElement && document.activeElement.blur()')
    state = CAMERA
    for key, sign in (('q', 1), ('e', -1)):
        before = page.evaluate(state)
        page.keyboard.down(key); page.wait_for_timeout(300); page.keyboard.up(key); page.wait_for_timeout(100)
        after = page.evaluate(state)
        fixed, swung = ('c', 't') if fly else ('t', 'c')
        assert all(abs(a - b) < 1e-3 for a, b in zip(after[fixed], before[fixed])), (key, fly, before, after)
        f0 = [t - c for t, c in zip(before['t'], before['c'])]
        f1 = [t - c for t, c in zip(after['t'], after['c'])]
        # the same distance and tilt, the flat direction turned
        assert abs(f1[1] - f0[1]) < 1e-3 * abs(f0[1]) + 1e-3, (key, f0, f1)
        assert abs(sum(x * x for x in f1) - sum(x * x for x in f0)) < 1e-4 * sum(x * x for x in f0), (key, f0, f1)
        # turning left swings forward towards the screen's left: (f0.z, -f0.x) on the ground, as for a camera looking down -z
        left = f1[0] * f0[2] - f1[2] * f0[0]
        assert left * sign > 0 and abs(left) > 1e-3 * (f0[0] ** 2 + f0[2] ** 2), (key, fly, f0, f1)


def check_drag_look(page, fly):
    """A left-drag along the view looks round from where the camera stands: the camera keeps its place, the point it
    looks at swings round it at the same distance (right looks right, up looks up). Otherwise the drag orbits: the
    point stays and the camera moves."""
    page.evaluate('viewer.select(null)')
    page.evaluate('document.activeElement && document.activeElement.blur()')
    state = CAMERA
    box = page.locator('#viewport').bounding_box()
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    for dx, dy in ((120, 0), (0, -80)):
        before = page.evaluate(state)
        page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx + dx, cy + dy, steps=6); page.mouse.up()
        after = settled(page, state)    # the orbit's damping eases out
        moved = lambda key: max(abs(a - b) for a, b in zip(after[key], before[key]))
        f0 = [t - c for t, c in zip(before['t'], before['c'])]
        f1 = [t - c for t, c in zip(after['t'], after['c'])]
        if not fly:
            assert moved('t') < 1e-3 and moved('c') > 1, (dx, dy, before, after)
            continue
        assert moved('c') < 1e-3 and moved('t') > 1, (dx, dy, before, after)
        n0, n1 = (sum(x * x for x in f) ** 0.5 for f in (f0, f1))
        assert abs(n1 - n0) < 1e-3 * n0, (n0, n1)
        if dx:
            # right of the old flat forward: (-f0.z, f0.x)
            right = f1[2] * f0[0] - f1[0] * f0[2]
            assert right > 0 and abs(f1[1] - f0[1]) < 1e-3 * n0, (f0, f1)
        else:
            assert f1[1] / n1 > f0[1] / n0 + 0.05, (f0, f1)
    assert page.evaluate('viewer.gizmo.active') is None    # a drag is no click


def check_tool_keys(page):
    """G, R and X are Move, Rotate and the axes (WASD, Q and E move and turn the camera)."""
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.evaluate("viewer.select([...viewer.roots.keys()][0])")
    page.keyboard.press('r'); assert page.evaluate('viewer.gizmo.mode') == 'rotate'
    page.keyboard.press('g'); assert page.evaluate('viewer.gizmo.mode') == 'translate'
    space = page.evaluate('viewer.gizmo.space')
    page.keyboard.press('x'); assert page.evaluate('viewer.gizmo.space') != space
    page.keyboard.press('x'); assert page.evaluate('viewer.gizmo.space') == space
    for key in ('q', 'e', 'w', 'a', 's', 'd'):
        page.keyboard.press(key)
    assert page.evaluate('viewer.gizmo.mode') == 'translate' and page.evaluate('viewer.gizmo.space') == space
    assert page.locator('#library').is_hidden()
    # While placing, R turns the piece and leaves the tool alone.
    page.keyboard.press('Control+c')
    box = page.locator('#viewport').bounding_box()
    page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.keyboard.press('Control+v')
    page.wait_for_function('Boolean(viewer.placing())')
    page.keyboard.press('r')
    assert page.evaluate('viewer.placing().turns') == 1 and page.evaluate('viewer.gizmo.mode') == 'translate'
    page.keyboard.press('Escape')
    assert not page.evaluate('viewer.placing()')
    page.keyboard.press('v')
    page.keyboard.press('Escape')


def check_play_area(page):
    """The play area (the level volume) is drawn as amber walls and edges on its bounds; B and View options' Play area
    show and hide it, remembered."""
    if not page.evaluate("viewer.data.scope === 'map' && Boolean(viewer.data.playableBounds)"):
        assert page.evaluate('viewer.playArea.children.length') == 0 and page.locator('#playAreaRow').is_hidden()
        return skip('play-area', 'the map has no play area (none drawn and its row hidden: checked)')
    page.evaluate('document.activeElement && document.activeElement.blur()')
    drawn = page.evaluate("""async () => {
      const T = await import('/vendor/three/three.module.js');
      const box = new T.Box3().setFromObject(viewer.playArea), b = viewer.data.playableBounds;
      return {visible: viewer.playArea.visible, parts: viewer.playArea.children.length,
              off: Math.max(...[0, 1, 2].flatMap(k => [Math.abs(box.min.getComponent(k) - b.min[k]), Math.abs(box.max.getComponent(k) - b.max[k])]))};
    }""")
    assert drawn['visible'] and drawn['parts'] == 3 and drawn['off'] < 1, drawn
    page.keyboard.press('b')
    assert not page.evaluate('viewer.playArea.visible') and not page.locator('#playAreaToggle').is_checked()
    assert page.evaluate("localStorage.getItem('workshop.playArea')") == '0'
    page.keyboard.press('b')
    assert page.evaluate('viewer.playArea.visible') and page.evaluate("localStorage.getItem('workshop.playArea')") == '1'
    check_option(page, 'playAreaToggle', False)
    assert not page.evaluate('viewer.playArea.visible')
    check_option(page, 'playAreaToggle', True)
    assert page.evaluate('viewer.playArea.visible')
    page.keyboard.press('Escape')


def check_interior_whole(page):
    """Interior draws a piece that reaches into its area whole across the map (cut by height only), unless it reaches
    more than four tiles past the area's sides; such pieces, and the ones outside, stay cut at the sides."""
    if not page.locator('#scenery').is_visible(): return skip('play-area', 'Interior whole: the map has no Full and Interior choice', whole=True)
    was = value(page, 'scenery')
    choose(page, 'scenery', 'interior')
    found = page.evaluate("""async () => {
      const T = await import('/vendor/three/three.module.js');
      const f = viewer.data.tactical?.focusBounds || viewer.data.playableBounds;
      const focus = new T.Box3(new T.Vector3(...f.min), new T.Vector3(...f.max));
      const sides = planes => planes.filter(p => Math.abs(p.normal.y) < 0.5).length;
      let whole = 0, sticking = 0, cut = 0, wrong = [];
      for (const r of viewer.roots.values()) {
        if (!r.visible) continue;
        const box = new T.Box3().setFromObject(r);
        const over = Math.max(focus.min.x - box.min.x, box.max.x - focus.max.x, focus.min.z - box.min.z, box.max.z - focus.max.z);
        const planes = r.userData.clippingPlanes || [];
        const meant = !box.isEmpty() && box.intersectsBox(focus) && over <= 384;
        if (meant !== Boolean(r.userData.interiorWhole) || sides(planes) !== (meant ? 0 : 4)) wrong.push(r.userData.source.id);
        if (meant) { whole++; if (over > 1) sticking++; } else cut++;
      }
      return {whole, sticking, cut, wrong: wrong.slice(0, 5)};
    }""")
    assert not found['wrong'] and found['whole'] and found['sticking'], found
    choose(page, 'scenery', was)
    assert page.evaluate('[...viewer.roots.values()].every(r => !r.userData.interiorWhole)') or was == 'interior'


ZOOM_STATE = """p => { const c = viewer.camera, t = viewer.controls.target, v = new THREE_V(...p);
  const s = v.clone().project(c), r = viewer.renderer.domElement.getBoundingClientRect();
  return { distance: c.position.distanceTo(v), target: c.position.distanceTo(t), near: c.near,
           screen: [r.left + (s.x + 1) / 2 * r.width, r.top + (1 - s.y) / 2 * r.height] }; }"""


def check_zoom(page):
    """The wheel zooms towards what is under the cursor (navigation.js wheelZoom), all the way in: framed on the whole
    map, a piece off to the side, far from the orbit target, is zoomed to from 40 notches until the camera is a few
    units from it, the point staying under the cursor; OrbitControls' own zoom stalled at the target's distance. Zoomed
    back out as far, the camera returns to about where it was."""
    page.evaluate('viewer.select(null); viewer.frame()')
    settled(page, CAMERA)
    box = page.locator('#viewport > canvas').bounding_box()
    # a point under which a piece stands, as far from the orbit target as can be found; whole pixels, as the wheel
    # events give them (a quarter pixel is some 15 units on the map framed whole)
    spot = page.evaluate("""b => { let best = null;
      for (let i = 1; i < 8; i++) for (let j = 1; j < 8; j++) {
        const x = Math.round(b.x + b.width * i / 8), y = Math.round(b.y + b.height * j / 8), hit = viewer.pick(x, y);
        if (!hit) continue;
        const away = hit.point.distanceTo(viewer.controls.target);
        if (!best || away > best.away) best = { x, y, away, point: hit.point.toArray() };
      }
      return best; }""", box)
    assert spot, 'nothing under the cursor anywhere on the framed map'
    state = ZOOM_STATE.replace('THREE_V', 'viewer.camera.position.constructor')
    start = page.evaluate(state, spot['point'])
    assert spot['away'] > start['target'] * 0.15, (spot, start)
    page.mouse.move(spot['x'], spot['y'])
    for _ in range(40):
        page.mouse.wheel(0, -100)
    settled(page, CAMERA)
    close = page.evaluate(state, spot['point'])
    assert close['distance'] < max(30.0, start['distance'] * 0.01), (start, close)
    assert close['distance'] < spot['away'] * 0.5, (spot, close)    # well past where the old zoom stalled
    assert abs(close['screen'][0] - spot['x']) < 3 and abs(close['screen'][1] - spot['y']) < 3, (spot, close)
    assert close['near'] <= start['near'] and abs(close['target'] - close['distance']) < close['distance'], close
    for _ in range(40):
        page.mouse.wheel(0, 100)
    settled(page, CAMERA)
    back = page.evaluate(state, spot['point'])
    assert abs(back['distance'] - start['distance']) < start['distance'] * 0.05, (start, back)
    assert back['near'] == start['near'], (start, back)
    page.evaluate('viewer.frame()')


def check_frame_bounds(ctx):
    """Frame puts the visible bounds (the play area's) wholly in view."""
    page = ctx.page
    page.locator('#frame').click()
    assert page.evaluate("""async () => {
      const T=await import('/vendor/three/three.module.js');
      const {visibleBounds}=await import('/view_layout.js');
      const box=visibleBounds(viewer.roots,viewer.data.playableBounds);
      viewer.camera.updateMatrixWorld(true);
      return [0,1].every(x=>[0,1].every(y=>[0,1].every(z=>{
        const v=new T.Vector3(x?box.max.x:box.min.x,y?box.max.y:box.min.y,z?box.max.z:box.min.z).project(viewer.camera);
        return Math.abs(v.x)<=1 && Math.abs(v.y)<=1 && Math.abs(v.z)<=1;
      })));
    }""")
