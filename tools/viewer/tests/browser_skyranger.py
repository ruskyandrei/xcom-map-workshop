"""The map's one Skyranger in the Landing zones view (skyranger_wiring.js; the Skyranger place plan, stage 1: S2 to S5,
S9, S10), on the Bar: drawn where landing 1's grounded Skyranger stands and its pieces hidden while it leaves after the
landing; picked with a click; its panel (design A): the chip, Put back, the flights with the map's own marked, the
picked flight's line, Stays on the map; its gizmo moving it smoothly with Snap off and by whole tiles with tile snap;
[ and ] a quarter turn; Delete, Ctrl+C and Ctrl+D saying a map has one Skyranger; each change one undo step; stage 2's
zone flight (a zone's Flight row in the landing zone panel, its flight place drawn behind it, landing 1's zone landing
at the Skyranger); the record saved and read back.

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
    # in the Game look too: the baked light keeps a geometry and an interleaved buffer in each part's userData, and the
    # copy of the grounded Skyranger drawn at the place (three's clone, which copies userData through JSON) threw at
    # every drawing of the zones
    page.locator('#lighting button[data-value=game]').click()
    page.wait_for_function('viewer.post.baked()?.on === true', timeout=120000)
    page.evaluate('viewer.setZonesShown(false)')
    page.evaluate('viewer.setZonesShown(true)')
    assert not errors, errors
    assert sky(page)['place'] == s['place'], sky(page)['place']
    page.locator('#lighting button[data-value=neutral]').click()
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
    # Locate the landing footprint without changing the saved flight or dropping the selection.
    page.locator('#skyrangerLocate').click()
    assert page.evaluate("viewer.pickedZone()") == 'skyranger' and sky(page)['record'] is None
    target = page.evaluate('viewer.controls.target.toArray()')
    location = sky(page)['place']['location']
    assert abs(target[1] - location[2] - 4) < 0.1, (target, location)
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
    # stage 2: a zone ten tiles east lands the intro's flight behind it, landing 1's ship carried there; its own flight
    first = page.evaluate('viewer.zones()')[0]
    east = dict(first, id='east', location=[first['location'][0] + 960, first['location'][1], first['location'][2]])
    east.pop('ew', None)
    page.evaluate('zs => viewer.setZones(zs)', [dict(first, ew=True), east])
    page.evaluate("viewer.pickZone('east')")
    f = page.evaluate('viewer.zoneFlight()')
    assert f and not f['first'] and f['row'] and f['drawn'] and f['value'] == '' and len(f['options']) == 9, f
    assert f['options'][0][1].startswith("The Skyranger's (03"), f['options']
    # (the zone stands where the map's landing does to the unit, its frame a unit off the landing's own)
    want = [out['place']['location'][0] + 960, out['place']['location'][1], out['place']['location'][2]]
    assert all(abs(a - b) < 2 for a, b in zip(f['place']['location'], want)), (f['place'], want)
    page.locator('#landingFlight').select_option('05')
    assert next(z for z in page.evaluate('viewer.zones()') if z['id'] == 'east').get('flight') == '05'
    assert page.evaluate('viewer.zoneFlight()')['value'] == '05'
    # Rope changes the map's intro, leaving the zone's own dropship flight intact for switching back.
    viewport = page.viewport_size
    for width in (1280, 1024, 800):
        page.set_viewport_size(dict(width=width, height=720))
        assert page.locator('#landingIntro').evaluate('el => el.getBoundingClientRect().right <= el.closest("section").getBoundingClientRect().right')
    page.set_viewport_size(viewport)
    page.locator('#landingIntro').select_option('rope')
    assert sky(page)['record'] == {'rope': True} and sky(page)['place'] is None
    assert page.locator('#landingFlightRow').is_hidden() and mesh['path'] in sky(page)['hidden']
    assert 'follows the squad' in page.locator('#landingFlightLine').inner_text()
    page.evaluate(f"viewer.pickZone('{first['id']}')")
    assert page.locator('#landingIntro').input_value() == 'rope'
    key(page, 'Control+z')
    assert sky(page)['record'] is None and page.locator('#landingIntro').input_value() == 'default'
    page.evaluate("viewer.pickZone('east')")
    assert page.evaluate('viewer.zoneFlight()')['value'] == '05'
    key(page, 'Control+z')
    assert 'flight' not in next(z for z in page.evaluate('viewer.zones()') if z['id'] == 'east')
    out['zoneFlight'] = f['place']
    # a zone a unit east of that one: the intro can't tell their volumes apart, so neither has a Flight row, and the
    # panel says why (spawns.js flightClashes, the compiler's zone-flight-shared: the Codex review)
    near = dict(east, id='near', location=[east['location'][0] + 1, east['location'][1], east['location'][2]])
    page.evaluate('zs => viewer.setZones(zs)', [dict(first, ew=True), east, near])
    page.evaluate("viewer.pickZone('near')")
    f = page.evaluate('viewer.zoneFlight()')
    assert f and not f['row'] and not f['drawn'] and "stands where zone 2's does" in f['line'], f
    page.locator('#landingIntro').select_option('rope')
    assert 'another landing has an evac' in page.locator('#landingFlightLine').inner_text()
    key(page, 'Control+z')
    page.evaluate('zs => viewer.setZones(zs)', [dict(first, ew=True), east])
    # landing 1's zone: its flight lands at the Skyranger, whose panel picks it
    page.evaluate(f"viewer.pickZone('{first['id']}')")
    f = page.evaluate('viewer.zoneFlight()')
    assert f['first'] and not f['row'] and 'lands at the Skyranger' in f['line'] and not f['drawn'], f
    page.evaluate("viewer.pickZone('skyranger')")
    # saved and read back
    page.locator('#skyrangerFlight').select_option('02')
    key(page, ']')
    record = sky(page)['record']
    page.evaluate(f"viewer.pickZone('{first['id']}')")
    page.locator('#landingIntro').select_option('rope')
    project = bd.save_new(page, 'Skyranger check')
    page.close()
    page = bd.open_project(browser, url, project, errors)
    assert page.evaluate('viewer.project().doc.skyranger') == dict(record, rope=True)
    page.evaluate('viewer.setZonesShown(true)')
    page.evaluate(f"viewer.pickZone('{first['id']}')")
    assert page.locator('#landingIntro').input_value() == 'rope'
    page.locator('#landingIntro').select_option('default')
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
