"""The map's one Skyranger in the Landing zones view (skyranger_wiring.js; the Skyranger place plan, stage 1: S2 to S5,
S9, S10), on the Bar: drawn where landing 1's grounded Skyranger stands and its pieces hidden while it leaves after the
landing; picked with a click; its panel (design A): the chip, Put back, the flights with the map's own marked, the
picked flight's line, Stays on the map; its gizmo moving it smoothly with Snap off and by whole tiles with tile snap;
[ and ] a quarter turn; Delete, Ctrl+C and Ctrl+D saying a map has one Skyranger; each change one undo step; the record
saved and read back.

Run by browser_smoke.py (its check `skyranger`, which needs a test server with a projects folder of its own).
"""
import browser_controls as bc
import browser_documents as bd
import browser_walls as bw

QUARTER = 16384


def hint_of(page):
    return page.locator('#dragHint').inner_text()


def key(page, k):
    page.evaluate('document.activeElement?.blur?.()')
    page.keyboard.press(k)
    page.wait_for_timeout(80)


def sky(page):
    return page.evaluate('viewer.skyranger()')


def check_skyranger(browser, url, open_viewer):
    errors, out = [], {}
    base = url.split('?')[0]
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    page.evaluate("viewer.setSnapMode('off')")
    page.evaluate('viewer.setZonesShown(true)')
    page.wait_for_function('viewer.skyranger().flights > 0', timeout=30000)
    s = sky(page)
    # where landing 1's grounded Skyranger stands (Bar's XComLevelActor_138), its pieces hidden: it leaves after the
    # landing, and the Build takes it out
    assert s['place']['how'] == 'landing' and s['record'] is None and s['panel'] is None, s
    mesh = page.evaluate("viewer.data.landings[0].skyranger.actors.find(a => a.role === 'mesh')")
    assert [round(v, 2) for v in s['place']['location']] == [round(v, 2) for v in mesh['location']], (s['place'], mesh)
    assert mesh['path'] in s['hidden'], s['hidden']
    out['place'] = s['place']
    # picked with a click on it
    bw.look_at(page, s['place']['location'])
    x, y = page.evaluate('p => viewer.screenOf(p)', [s['place']['location'][0], s['place']['location'][1] + 300, s['place']['location'][2]])
    page.mouse.click(x, y); page.wait_for_timeout(200)
    assert page.evaluate('viewer.pickedZone()') == 'skyranger', page.evaluate('viewer.pickedZone()')
    p = sky(page)['panel']
    assert p and p['chip'] == 'Beside zone 1' and not p['back'] and not p['shown'], p
    assert p['flight'] == '03' and ['03', "03 Street, long (the map's own)"] in p['options'] and len(p['options']) == 8, p['options']
    assert p['line'].startswith('A long low curve'), p['line']
    assert 'leaves when the squad is out' in p['info'], p['info']
    assert page.locator('#landingPanel').is_hidden()
    # one Skyranger: no copy, cut or delete
    key(page, 'Delete'); assert hint_of(page).startswith('Not deleted: a map has one Skyranger'), hint_of(page)
    key(page, 'Control+c'); assert "It isn't copied: a map has one Skyranger" in hint_of(page), hint_of(page)
    key(page, 'Control+d'); assert hint_of(page).startswith('Not copied: a map has one Skyranger'), hint_of(page)
    assert sky(page)['record'] is None
    # the flight: another, then the map's own (said by saying nothing)
    page.locator('#skyrangerFlight').select_option('06')
    s = sky(page)
    assert s['record'] == {'flight': '06'} and s['panel']['line'].startswith('The glide of 02'), s
    page.locator('#skyrangerFlight').select_option('03')
    assert sky(page)['record'] is None
    # Stays on the map: the grounded Skyranger shows again where it stands (not moved by hand)
    page.locator('#skyrangerShown').check()
    s = sky(page)
    assert s['record'] == {'shown': True} and mesh['path'] not in s['hidden'] and 'stays after the landing' in s['panel']['info'], s
    key(page, 'Control+z'); assert sky(page)['record'] is None
    # ] turns it a quarter: placed by hand from then on, Put back offered; Ctrl+Z puts it back
    key(page, ']')
    s = sky(page)
    want = (round(mesh['rotation'][1]) + QUARTER + 32768) % 65536 - 32768
    assert s['record']['yaw'] == want and s['place']['how'] == 'hand' and s['panel']['chip'] == 'Placed by hand' and s['panel']['back'], s
    assert mesh['path'] in s['hidden']      # (drawn at its place, its own piece hidden)
    key(page, 'Control+z'); assert sky(page)['record'] is None
    # its gizmo: smoothly with Snap off, by whole tiles with tile snap; each drag one undo step
    key(page, 'g')
    g = page.evaluate('viewer.skyrangerGizmo()')
    assert g['enabled'] and g['mode'] == 'translate', g
    bw.look_at(page, g['at'])
    handle = bc.arrow(page, g['at'], 'viewer.skyrangerGizmo().axis')
    drag(page, handle, 70)
    s = sky(page)
    moved = s['record']['location'][0] - out['place']['location'][0]
    assert s['place']['how'] == 'hand' and abs(moved) > 20 and abs(s['record']['location'][1] - out['place']['location'][1]) < 1, (s, moved)
    assert abs(moved / 24 - round(moved / 24)) > 1e-6, moved      # (in no step: smooth)
    out['smoothMove'] = moved
    key(page, 'Control+z'); assert sky(page)['record'] is None
    page.evaluate("viewer.setSnapMode('tile')")
    page.wait_for_timeout(100)
    drag(page, handle, 140)
    s = sky(page)
    moved = s['record']['location'][0] - out['place']['location'][0]
    assert abs(moved) >= 96 and abs(moved - 96 * round(moved / 96)) < 0.01, moved      # (the record keeps 0.01)
    out['tileMove'] = moved
    # Put back beside zone 1: the place set by hand goes
    page.locator('#skyrangerBack').click()
    assert sky(page)['record'] is None and sky(page)['panel']['chip'] == 'Beside zone 1'
    page.evaluate("viewer.setSnapMode('off')")
    # saved and read back
    page.locator('#skyrangerFlight').select_option('02')
    key(page, ']')
    record = sky(page)['record']
    project = bd.save_new(page, 'Skyranger check')
    page.close()
    page = bd.open_project(browser, url, project, errors)
    assert page.evaluate('viewer.project().doc.skyranger') == record, (page.evaluate('viewer.project().doc.skyranger'), record)
    page.evaluate('viewer.setZonesShown(true)')
    assert sky(page)['record'] == record and sky(page)['place']['how'] == 'hand'
    out['saved'] = record
    page.close()
    assert not errors, errors
    return out


def drag(page, handle, pixels):
    x, y, ux, uy = handle
    page.mouse.move(x, y)
    page.mouse.down(); page.mouse.move(x + ux * pixels, y + uy * pixels, steps=8); page.mouse.up()
    page.wait_for_timeout(250)
