"""Tactical Preview is available before a save, without editing or triggering a build."""


def check_tactical(page):
    before = page.evaluate("viewer.changes()")
    page.locator('#viewsButton').click()
    page.locator('#editTactical').click()
    page.wait_for_selector('#tacticalPanel')
    if page.evaluate('!viewer.project() && !viewer.dirty() && viewer.data.name === "URB_Bar"'):
        page.wait_for_function("!document.querySelector('#tacReady').hidden || document.querySelector('#tacActions').innerText.includes('Retry')")
        assert 'Original package' in page.text_content('#tacLimits'), page.inner_text('#tacticalPanel')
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
