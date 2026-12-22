"""Import a map in the page (the import map plan, M3), on a test server with scratch stores, never the main one: run
through browser_smoke.py --only import-map (it imports into the server's library of imported maps, which a server
started with --projects keeps beside its scratch projects, so it needs --projects).

The file is a copy of the install's URB_Bar under a name of the run's, with no record beside it, in a folder of its
own; the server's file dialog is answered by the check (the route's answer given by the browser), never opened.

- The Open window's Maps side has Import… and Remove… at the left of its foot; Remove… is dimmed with a game map
  chosen.
- Import… shows the import step: the file's name and size, its Name (the package's, free, not typed), Shown as, the
  mission ticks (no record found: Abduction ticked, the seven kinds there), Found beside it (records none, the game's
  landing, textures in the game's caches, no levels) and the line on what the import does; Esc closes it and nothing
  is imported.
- Import copies it: the dialog closes, the map is listed at once under Abduction with an imported tag, chosen, and
  the Imported chip counts it; the chip shows the imported maps alone.
- Open prepares it (its first open exports it) and opens it.
- Remove… on it asks first, then takes it out of the list and the chip goes with the last imported map.
- A taken name: importing the same file again offers another name, typed in the Name box.
"""
import json
import shutil
import tempfile
from pathlib import Path

from browser_open_window import ready, shown


def answer_browse(page, file):
    """The server's file dialog answered here: POST /maps/import/browse gives `file` without opening one."""
    page.route('**/maps/import/browse', lambda route: route.fulfill(status=200, content_type='application/json',
                                                                    body=json.dumps(dict(file=str(file)))))


def game_bar(page):
    """The install's URB_Bar.upk, from the server's settings (GET /setup.json)."""
    setup = page.evaluate("fetch('/setup.json?checks=0').then(r => r.json())")
    folder = Path((setup.get('game') or {}).get('folder') or '')
    for cooked in (folder / 'XEW' / 'XComGame' / 'CookedPCConsole', folder / 'XComGame' / 'CookedPCConsole'):
        if (cooked / 'URB_Bar.upk').is_file():
            return cooked / 'URB_Bar.upk'
    return None


def check_import_map(browser, url, open_viewer, run, skip):
    base = url.split('?')[0]
    errors = []
    page = open_viewer(browser, base, errors)          # (the server's first exported map)
    bar = game_bar(page)
    if bar is None:
        return skip('import-map', 'needs the install\'s URB_Bar.upk (the server\'s game setting)', page, whole=True)
    folder = Path(tempfile.mkdtemp(prefix='import-check-'))
    name = f'Bar_Import_{run}'
    file = folder / f'{name}.upk'
    shutil.copyfile(bar, file)
    out = dict(file=file.name)
    try:
        answer_browse(page, file)
        page.locator('#mapButton').click()
        page.locator('#openMaps').click()
        shown(page, '#mapDialog')
        foot = page.evaluate("[...document.querySelectorAll('#mapForm .mapfoot > *')].map(e => e.id)")
        # (New map… sits before Import…: the new map's stage, 17 December 2026; browser_new_map.py checks it)
        assert foot[:4] == ['mapNew', 'mapImport', 'mapRemove', 'mapCount'], foot
        page.locator('#mapSearch').fill('URB_Bar')
        page.wait_for_function("document.querySelector('#mapList .maprow.on')?.dataset.id === 'URB_Bar'")
        assert page.locator('#mapRemove').is_disabled()
        # Import…: the step, filled from what the server read
        page.locator('#mapSearch').fill('')
        page.locator('#mapImport').click()
        shown(page, '#importDialog')
        assert page.locator('#importFile').inner_text() == file.name
        assert page.locator('#importSize').inner_text().endswith('MB')
        assert page.locator('#importFormat').is_hidden()
        assert page.locator('#importName').input_value() == name and page.evaluate("document.getElementById('importName').readOnly")
        assert page.locator('#importLabel').input_value() == f'Bar Import {run}'
        ticks = page.evaluate("[...document.querySelectorAll('#importMissions input')].map(b => [b.value, b.checked, b.disabled])")
        assert len(ticks) == 7 and ticks[0] == ['Abduction', True, False] and not any(t[1] for t in ticks[1:]), ticks
        rows = page.evaluate("[...document.querySelectorAll('#importFound .importrow')].map(r => [r.className.split(' ')[1], r.children[1].textContent, r.children[2].textContent])")
        assert [r[1] for r in rows] == ['Records', 'Landing', 'Textures', 'Streamed levels'], rows
        assert rows[0][0] == 'none' and rows[2][0] == 'ok' and rows[3][0] == 'ok', rows
        assert 'Nothing is put into the game' in page.locator('#importWhere').inner_text()
        out['found'] = rows
        # Esc: nothing imported
        page.keyboard.press('Escape')
        page.wait_for_selector('#importDialog', state='hidden')
        assert page.locator('#mapDialog').is_visible()
        assert page.evaluate(f"fetch('/maps.json').then(r => r.json()).then(j => j.maps.some(m => m.id === '{name}'))") is False
        # Import: listed at once, chosen, tagged, counted by the Imported chip
        before = page.evaluate("fetch('/maps.json').then(r => r.json()).then(j => j.maps.filter(m => m.imported).map(m => m.id))")
        page.locator('#mapImport').click()
        shown(page, '#importDialog')
        page.locator('#importMissions input[value="TerrorSite"]').check()
        page.locator('#importOk').click()
        page.wait_for_selector('#importDialog', state='hidden', timeout=120000)
        page.wait_for_function(f"document.querySelector('#mapList .maprow.on')?.dataset.id === '{name}'")
        row = page.locator(f'#mapList .maprow.on[data-id="{name}"]').first
        assert 'imported' in row.locator('.mname small').all_inner_texts(), row.inner_text()
        assert page.locator('#mapGroups option[value="imported"]').text_content() == f'Imported ({len(before) + 1})'
        assert page.locator(f'#mapList .maprow[data-id="{name}"]').count() == 1
        assert 'Abduction' in row.inner_text() and 'Terror' in row.inner_text()
        assert page.locator('#mapRemove').is_enabled()
        page.locator('#mapGroups').select_option('imported')
        listed = page.evaluate("[...new Set([...document.querySelectorAll('#mapList .maprow')].map(r => r.dataset.id))]")
        assert sorted(listed) == sorted(before + [name]), (listed, before)
        # a taken name: the same file again
        page.locator('#mapImport').click()
        shown(page, '#importDialog')
        assert not page.evaluate("document.getElementById('importName').readOnly")
        assert page.locator('#importName').input_value() == f'{name}_2'
        assert 'is taken' in page.locator('#importNameNote').inner_text()
        page.locator('#importCancel').click()
        page.wait_for_selector('#importDialog', state='hidden')
        # Remove…: asks, then takes it out
        page.locator('#mapRemove').click()
        shown(page, '#mapConfirm')
        assert name in page.locator('#mapConfirm').inner_text()
        page.locator('#mapConfirm button.primary').click()
        page.wait_for_function(f"!document.querySelector('#mapList .maprow[data-id=\"{name}\"]')")
        # (the chip goes with the last imported map)
        assert page.locator('#mapGroups option[value="imported"]').count() == (1 if before else 0)
        assert page.evaluate(f"fetch('/maps.json').then(r => r.json()).then(j => j.maps.some(m => m.id === '{name}'))") is False
        out['removed'] = page.locator('#mapMessage').inner_text()
        # imported again and opened: its first open prepares it
        page.locator('#mapImport').click()
        shown(page, '#importDialog')
        page.locator('#importOk').click()
        page.wait_for_selector('#importDialog', state='hidden', timeout=120000)
        page.wait_for_function(f"document.querySelector('#mapList .maprow.on')?.dataset.id === '{name}'")
        page.locator('#mapOk').click()
        page.wait_for_url(f'**map={name}**', timeout=240000)
        ready(page)
        assert page.evaluate('viewer.mapId') == name
        out['opened'] = dict(roots=page.evaluate('viewer.roots.size'))
        assert not errors, errors
    finally:
        # (the library as it was: the map the check imported taken out again, its folder kept aside there)
        page.evaluate("n => fetch(`/maps/${n}/remove`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })"
                      ".then(r => r.status)", name)
        page.close()
        shutil.rmtree(folder, ignore_errors=True)
    return out
