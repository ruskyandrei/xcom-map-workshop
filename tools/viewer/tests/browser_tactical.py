"""Tactical Preview is available before a save, without editing or triggering a build."""


def check_tactical(page):
    before = page.evaluate("viewer.changes()")
    page.locator('#viewsButton').click()
    page.locator('#editTactical').click()
    page.wait_for_selector('#tacticalPanel')
    if page.evaluate('!viewer.project() && !viewer.dirty() && viewer.data.name === "URB_Bar"'):
        page.wait_for_function("!document.querySelector('#tacReady').hidden || document.querySelector('#tacActions').innerText.includes('Retry')")
        assert 'Original package' in page.inner_text('#tacSource'), page.inner_text('#tacticalPanel')
        assert page.input_value('#tacLevel') == 'auto'
        page.click('#tacDetails summary')
        page.fill('#tacCoords', '12,12,0')
        page.press('#tacCoords', 'Enter')
        page.wait_for_function("document.querySelector('#tacticalPanel').dataset.tile === '12,12,0'")
        page.fill('#tacCoords', '0,8,0')
        page.press('#tacCoords', 'Enter')
        page.wait_for_selector('#tacShot')
        page.click('#tacDetails summary')
        assert page.inner_text('#tacLos') == 'Clear'
        assert page.input_value('#tacLevel') == 'auto'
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
        page.click('#tacSwap')
        page.wait_for_function("document.querySelector('#tacTitle').textContent === 'Target 0, 8'")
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
