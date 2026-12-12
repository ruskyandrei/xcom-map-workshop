"""Imported maps lending their pieces in the page (the import map lending plan, L3), on a test server with scratch
stores, never the main one: run through browser_smoke.py --only imported-pieces. It needs --projects (it imports into
the server's library of imported maps, kept beside its scratch projects), and a library map that places a piece no
game map places for its first part (skipped without one).

- All maps: a piece whose source is an imported map is tagged Imported (its title names the map by its label), its
  line names that map by its label, and the From any map list names imported maps by their labels.
- Remove… on that map asks first, naming the projects on it and the projects and prefabs that use pieces of it, as
  the server's GET /maps/<id>/uses.json lists them; Keep it removes nothing.
- An import (a copy of the install's Bar under a name of the run's, imported through the route) is merged into the
  library in the background: All maps, opened meanwhile, says it is listing that map's pieces, and the scan ends
  merged; Remove… then takes it out with nothing using it, and the index drops it at once.
"""
import json
import shutil
import tempfile
from pathlib import Path

from browser_import import game_bar
from browser_open_window import ready, shown


def library(page):
    return page.evaluate("fetch('/library.json?index=1', { cache: 'no-store' }).then(r => r.json())")


def open_all_maps(page):
    page.keyboard.press('p')
    page.locator('#libScope button[data-value="all"]').click()


def check_imported_pieces(browser, url, open_viewer, run, skip):
    base = url.split('?')[0]
    errors = []
    out = {}
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    answer = library(page)
    index, labels = answer.get('index'), (answer.get('status') or {}).get('labels') or {}
    lent = [e for e in (index or {}).get('entries', []) if e['source'].get('imported') and e['placeable'] and e.get('size')]
    # (only the maps this server's own imported maps hold, as /maps.json lists them: a cache whose library was read
    # with another folder of imported maps, the user's, lists maps the server has not got, whose uses.json is a 404)
    held = {m['id'].lower() for m in page.evaluate("fetch('/maps.json').then(r => r.json())")['maps'] if m.get('imported')}
    foreign = sorted({e['source']['package'] for e in lent if e['source']['package'].lower() not in held})
    lent = [e for e in lent if e['source']['package'].lower() in held]
    uses_of = {m: page.evaluate("n => fetch(`/maps/${n}/uses.json`).then(r => r.json())", m)
               for m in sorted({e['source']['package'] for e in lent})}
    if lent:
        # (the lending map whose pieces most projects and prefabs use, for Remove's question below)
        package = max(uses_of, key=lambda m: len(uses_of[m]['placing']) + len(uses_of[m]['prefabs']))
        entry = next(e for e in lent if e['source']['package'] == package)
        label = labels.get(package, package)
        open_all_maps(page)
        page.wait_for_function('viewer.library.ready()', timeout=60000)
        page.locator('#libAllFilter').fill(entry['name'])
        row = page.locator(f'#libAllList .libitem[data-key="{entry["key"]}"]')
        row.wait_for()
        tag = row.locator('.tag', has_text='Imported')
        assert tag.count() == 1, row.inner_text()
        assert label in tag.get_attribute('title') and package in tag.get_attribute('title'), tag.get_attribute('title')
        if entry['placed']['maps'] == 1:
            assert label in row.inner_text(), row.inner_text()
        assert f'brought from {label}' in row.get_attribute('title'), row.get_attribute('title')
        homes = page.evaluate("[...document.getElementById('libAllHome').options].map(o => o.textContent)")
        assert any(h.startswith(f'{label} (') for h in homes), homes
        out['tagged'] = dict(piece=entry['name'], map=package, label=label)
        page.locator('#libAllFilter').fill('')
        page.keyboard.press('p')
        # Remove… asks, naming what uses it; Keep it
        uses = uses_of[package]
        page.locator('#mapButton').click()
        page.locator('#openMaps').click()
        shown(page, '#mapDialog')
        page.locator('#mapSearch').fill(package)
        page.locator(f'#mapList .maprow[data-id="{package}"]').first.click()
        page.locator('#mapRemove').click()
        shown(page, '#mapConfirm')
        asked = page.locator('#mapConfirm').inner_text()
        assert f'Take {label} ({package}) out of your imported maps?' in asked, asked
        for p in uses['projects'][:3] + uses['placing'][:3] + uses['prefabs'][:3]:
            assert (p.get('name') or p['id']) in asked, (p, asked)
        if uses['placing']:
            assert 'next Build leaves each one out with a message until the map is imported again' in asked, asked
        if uses['prefabs']:
            assert 'hold' in asked and 'pieces of it' in asked, asked
        out['asked'] = asked
        page.locator('#mapConfirm button:not(.primary)').click()
        assert page.locator('#mapConfirm').is_hidden()
        assert page.evaluate("n => fetch('/maps.json').then(r => r.json()).then(j => j.maps.some(m => m.id === n))", package)
        page.keyboard.press('Escape')
        page.close()
    else:
        skip('imported-pieces', 'All maps lists no piece of an imported map that no game map places'
             + (f' and this server holds (it lists {", ".join(foreign)}, which the server\'s imported maps don\'t have: its '
                'cache\'s library was read with another folder of imported maps)' if foreign else '')
             + ': its tag and Remove\'s question were not looked at')
        page.close()
    # an import merged in the background, then removed
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    bar = game_bar(page)
    if bar is None:
        return skip('imported-pieces', 'needs the install\'s URB_Bar.upk (the server\'s game setting)', page)
    if library(page).get('index') is None:
        return skip('imported-pieces', 'needs the library scanned (an import merges into an index there is)', page)
    folder = Path(tempfile.mkdtemp(prefix='lending-check-'))
    name = f'Bar_Lend_{run}'
    file = folder / f'{name}.upk'
    shutil.copyfile(bar, file)
    try:
        done = page.evaluate("""([file, name]) => fetch('/maps/import', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ file, name, label: name.replaceAll('_', ' '), missions: ['Abduction'] }) }).then(r => r.json())""",
                             [str(file), name])
        assert done.get('library') == dict(merging=True), done
        open_all_maps(page)
        # the panel follows the merge as a scan, in words of its own, or it ended before the panel asked
        said = page.wait_for_function("""n => { const t = document.getElementById('libScan').textContent;
          return t.includes(`Listing the pieces of ${n.replaceAll('_', ' ')}, which you imported`) ? t
            : (viewer.library.ready() && !viewer.library.status()?.scan?.state?.startsWith('running')) ? 'ended first' : null; }""",
                                          arg=name, timeout=120000).json_value()
        out['merging'] = said
        scan = None
        for _ in range(240):
            scan = page.evaluate("fetch('/library/scan.json', { cache: 'no-store' }).then(r => r.json())")
            if scan['state'] != 'running':
                break
            page.wait_for_timeout(500)
        assert (scan['state'], scan['merge']) == ('ready', name), scan
        merged = library(page)['index']
        assert any(d['package'] == name and d.get('imported') for d in merged['donors']), [d['package'] for d in merged['donors'][:8]]
        # Remove…: nothing uses it, and the index drops it at once (the page opened again: its Open window lists the
        # maps it opened with, and this import went through the route, not its Import…)
        page.reload()
        ready(page)
        page.locator('#mapButton').click()
        page.locator('#openMaps').click()
        shown(page, '#mapDialog')
        page.locator('#mapSearch').fill(name)
        page.locator(f'#mapList .maprow[data-id="{name}"]').first.click()
        page.locator('#mapRemove').click()
        shown(page, '#mapConfirm')
        asked = page.locator('#mapConfirm').inner_text()
        assert 'place' not in asked and 'hold' not in asked, asked
        page.locator('#mapConfirm button.primary').click()
        page.wait_for_function(f"!document.querySelector('#mapList .maprow[data-id=\"{name}\"]')")
        assert page.locator('#mapMessage').inner_text().startswith(f'{name.replace("_", " ")} is out of your imported maps'), page.locator('#mapMessage').inner_text()
        assert not any(d['package'] == name for d in library(page)['index']['donors'])
        out['removed'] = page.locator('#mapMessage').inner_text()
        assert not errors, errors
    finally:
        page.evaluate("n => fetch(`/maps/${n}/remove`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })"
                      ".then(r => r.status)", name)
        page.close()
        shutil.rmtree(folder, ignore_errors=True)
    print(json.dumps(out, indent=1))
    return out
