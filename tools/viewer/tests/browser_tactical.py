"""Tactical Preview is available before a save, without editing or triggering a build."""


def check_cover_shield(page):
    """A crate between the camera and the tile hides the ground strip but leaves the cover icon readable."""
    pixels = page.evaluate("""async () => {
      const T = await import('three');
      const {createTacticalOverlay} = await import('/tactical_overlay.js');
      const renderer = new T.WebGLRenderer(), world = new T.Scene();
      const camera = new T.OrthographicCamera(-32, 32, 64, 0, 1, 300);
      camera.position.z = 200;
      const crate = new T.Mesh(new T.BoxGeometry(96, 64, 96), new T.MeshBasicMaterial({color: 0xff0000}));
      crate.position.set(0, 32, 96);
      world.add(crate);
      const overlay = createTacticalOverlay({world, camera, chosenStorey: () => null});
      const side = {face: 'N', direction: [0, 1], height: 'low'};
      const row = {tile: [0,0,0], location: [0,0,0], normal: [0,0,1], status: 'stop', faces: [side]};
      overlay.show({corner: [-48,-48,0], size: [96,96,64]}, new Map([[String(row.tile), row]]));
      const target = new T.WebGLRenderTarget(64, 64);
      renderer.setRenderTarget(target);
      function sample(active, lift = 0) {
        overlay.draw(row, active, null, null, null, 0, lift);
        overlay.orient(camera);
        renderer.render(world, camera);
        return [7, 20, 33].map(y => {
          const pixel = new Uint8Array(4);
          renderer.readRenderTargetPixels(target, 32, y, 1, 1, pixel);
          return [...pixel.slice(0, 3)];
        });
      }
      const low = sample(null);
      side.height = 'high';
      const high = sample('N'), lifted = sample(null, 1);
      overlay.clear(); crate.geometry.dispose(); crate.material.dispose();
      target.dispose(); renderer.dispose(); renderer.forceContextLoss();
      return {low, high, lifted};
    }""")
    red = [255, 0, 0]
    strip, fill, backing = pixels['low']
    assert strip == red and fill[2] > fill[1] > fill[0] and max(backing) < 40, pixels
    strip, fill, top = pixels['high']
    assert strip == red and fill == top and fill[1] > fill[2] > fill[0], pixels
    assert pixels['lifted'] == [red] * 3, pixels


def check_tactical(page):
    check_cover_shield(page)
    before = page.evaluate("viewer.changes()")
    page.locator('#viewsButton').click()
    page.locator('#editTactical').click()
    page.wait_for_selector('#tacticalPanel')
    original = page.evaluate('!viewer.project() && !viewer.dirty() && viewer.mapId')
    if original in ('URB_Bar', 'CSmallScout_Farm'):
        page.wait_for_function("!document.querySelector('#tacReady').hidden || document.querySelector('#tacActions').innerText.includes('Retry')")
        assert 'Original package' in page.text_content('#tacLimits'), page.inner_text('#tacticalPanel')
    if original == 'CSmallScout_Farm':
        # The package spells its name CsmallScout_Farm. The original preview needs the catalogue ID.
        page.click('#tacDetails summary')
        page.fill('#tacCoords', '39,12,0')
        page.press('#tacCoords', 'Enter')
        page.wait_for_function("document.querySelector('#tacticalPanel').dataset.tile === '39,12,0'")
        for shooter, shot in [('34,12,0', 'High cover'), ('39,17,0', 'Flanking')]:
            page.fill('#tacCoords', shooter)
            page.press('#tacCoords', 'Enter')
            page.wait_for_selector('#tacticalPanel[data-pair]')
            assert page.inner_text('#tacLos') == 'Clear'
            assert page.inner_text('#tacCover') == shot
            page.click('#tacClear')
        page.click('#tacDetails summary')
        page.keyboard.press('Escape')
    if original == 'URB_Bar':
        assert page.locator('#tacticalFlyout button').all_text_contents() == ['Inspect', 'Movement']
        assert not page.locator('#tacticalFlyout select, #tacFaces, #tacLock, #tacShooter').count()
        page.click('#tacDetails summary')
        page.fill('#tacCoords', '12,12,0')
        page.press('#tacCoords', 'Enter')
        page.wait_for_function("document.querySelector('#tacticalPanel').dataset.tile === '12,12,0'")
        page.fill('#tacCoords', '0,8,0')
        page.press('#tacCoords', 'Enter')
        page.wait_for_selector('#tacticalPanel[data-pair]')
        page.click('#tacDetails summary')
        assert page.inner_text('#tacLos') == 'Clear'
        assert page.inner_text('#tacCover') in ('Open', 'Flanking', 'High cover', 'Low cover')
        # Pan across a freshness check. It should validate the ready lease and leave both pins alone.
        pair = page.get_attribute('#tacticalPanel', 'data-pair')
        assert pair
        page.keyboard.down('a')
        try:
            with page.expect_response('**/tactical/jobs/*', timeout=8000) as heartbeat:
                page.evaluate("window.dispatchEvent(new Event('focus'))")
            assert heartbeat.value.json()['state'] == 'ready'
        finally:
            page.keyboard.up('a')
        assert page.get_attribute('#tacticalPanel', 'data-pair') == pair
        def wait_levels(a, b):
            page.wait_for_function("""([a,b]) => {
              const data = document.querySelector('#tacticalPanel').dataset.pair;
              if (!data) return false;
              const r = JSON.parse(data);
              return r.from[2] === a && r.to[2] === b;
            }""", arg=[a,b])
        page.click('[aria-label="Raise target"]')
        wait_levels(0, 1)
        page.click('[aria-label="Raise shooter"]')
        wait_levels(1, 1)
        page.click('[aria-label="Lower target"]')
        wait_levels(1, 0)
        page.click('#tacSwap')
        wait_levels(0, 1)
        assert page.input_value('#tacTargetLift') == '1'
        page.click('[aria-label="Lower target"]')
        wait_levels(0, 0)
        if not page.is_visible('#tacMove'): page.click('#viewsButton')
        with page.expect_response(lambda r: r.url.endswith('/tactical/query') and r.request.post_data_json['op'] == 'range') as reach:
            page.click('#tacMove')
        result = reach.value.json()['result']
        assert result['budgets'] == [8, 28 * 64 / 96]
        assert {tile['band'] for tile in result['tiles']} == {1, 2}
        page.wait_for_function("""() => {
          const bands = new Set([0x57c9ff, 0xffcf54]);
          viewer.world.traverseVisible(obj => {
            if (obj.isMesh && obj.geometry.attributes.position?.count)
              bands.delete(obj.material.color?.getHex());
          });
          return bands.size === 0;
        }""")
        assert page.locator('#tacRoute button, #tacRoute select').count() == 0
        assert page.locator('#tacRoute input').count() == 1
        assert page.input_value('#tacMobility') == '8.0'
        with page.expect_response('**/tactical/query') as updated:
            page.fill('#tacMobility', '8.6')
        assert updated.value.json()['result']['budgets'] == [13 * 64 / 96, 31 * 64 / 96]
        with page.expect_response('**/tactical/query') as stepped:
            page.press('#tacMobility', 'ArrowUp')
        assert page.input_value('#tacMobility') == '9.3'
        assert stepped.value.json()['result']['budgets'] == [14 * 64 / 96, 33 * 64 / 96]
        page.fill('#tacMobility', '9.5')
        page.press('#tacMobility', 'Enter')
        assert page.input_value('#tacMobility') == '9.3'
        if not page.is_visible('#tacInspect'): page.click('#viewsButton')
        page.click('#tacInspect')
        wait_levels(0, 0)
        page.click('#tacClear')
        page.wait_for_selector('#tacShot', state='hidden')
        page.keyboard.press('Escape')
        assert page.is_visible('#tacticalPanel')
    page.keyboard.press('Delete')
    page.keyboard.press('Control+v')
    assert page.evaluate("viewer.changes()") == before
    page.keyboard.press('Escape')
    page.wait_for_selector('#tacticalPanel', state='hidden')
    page.keyboard.press('Shift+v')
    page.wait_for_selector('#tacticalPanel')
    page.keyboard.press('Shift+n')
    page.wait_for_selector('#tacticalPanel', state='hidden')
    assert page.evaluate("viewer.changes()") == before
