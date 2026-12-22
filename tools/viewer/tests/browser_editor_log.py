"""The editor log from the page (the editor log plan), on a test server whose settings file is a scratch one, never the
main one: run through browser_smoke.py --only editor-log.

- The page's events reach the session's file: the page line (its browser and graphics card), the map's open with its
  steps and the files it fetched, a selection, an undo step by its name and its undo, a dialog opened and closed, a
  notice in the hint line, an error the page did not catch, and a frames line (Record in detail, every five seconds).
- Record in detail switched from the Settings menu, and back.
- Save a bug report from the ? menu: its parts listed with their sizes, the words typed, the zip made with the log and
  the words in it, its path shown, and Esc closing it. (The build window's button calls the same window's opener with
  its build's project; no build runs here.)
"""
import json
from pathlib import Path
import zipfile


def ready(page):
    page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=180000)


def events(page):
    """The session's events as the server wrote them, the page's sent first."""
    page.evaluate("import('/editor_log.js').then(m => m.flushLog())")
    status = page.evaluate("fetch('/log.json').then(r => r.json())")
    assert status['on'], status
    path = Path(status['folder']) / status['file']
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()], status


def wait_for(page, test, what, tries=40):
    for _ in range(tries):
        found, status = events(page)
        if test(found): return found, status
        page.wait_for_timeout(250)
    raise AssertionError(f'never in the log: {what}')


def check_editor_log(browser, url, open_viewer):
    base = url.split('?')[0]
    errors = []
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    ready(page)
    tab = page.evaluate("import('/editor_log.js').then(m => m.TAB)")
    mine = lambda found: [e for e in found if e.get('tab') == tab]      # noqa: E731
    found, status = wait_for(page, lambda f: any(e['kind'] == 'open' for e in mine(f)), 'the map\'s open')
    # Record in detail from the Settings menu (a frames line every five seconds), then back
    page.locator('#settingsButton').click()
    page.locator('#logDetail').check()
    page.wait_for_function("fetch('/log.json').then(r => r.json()).then(s => s.detailed)")
    page.keyboard.press('Escape')
    # a selection, an undo step and its undo, a dialog, an error the page did not catch
    piece = page.evaluate("[...viewer.roots.entries()].find(([id, r]) => !r.userData.source.added && r.visible)?.[0]")
    page.evaluate('id => viewer.select(id)', piece)
    page.locator('canvas').first.focus()
    page.keyboard.press('Delete')
    page.keyboard.press('Control+z')
    page.locator('#settingsButton').click()
    page.locator('#projectSetup').click()
    page.wait_for_selector('#setupDialog:not([hidden])', timeout=20000)
    page.keyboard.press('Escape')
    page.evaluate("setTimeout(() => { throw new Error('a test error for the editor log'); })")
    found, status = wait_for(page, lambda f: any(e['kind'] == 'frames' for e in mine(f)), 'a frames line', tries=60)
    page.locator('#settingsButton').click()
    page.locator('#logDetail').uncheck()
    page.wait_for_function("fetch('/log.json').then(r => r.json()).then(s => !s.detailed)")
    page.keyboard.press('Escape')
    found, status = wait_for(page, lambda f: any(e['kind'] == 'error' and 'a test error' in e.get('words', '') for e in mine(f)), 'the error')
    own = mine(found)
    kinds = [e['kind'] for e in own]
    line = next(e for e in own if e['kind'] == 'page')
    assert line['gpu'] and line['browser'] and line['maxTexture'] > 0, line
    opened = next(e for e in own if e['kind'] == 'open')
    assert (opened['what'], opened['name']) == ('map', 'URB_Bar'), opened
    assert [s['step'] for s in opened['steps']] == ['layout', 'pieces', 'lights and effects', 'shaders', 'look'], opened['steps']
    assert opened['took'] > 0 and opened['files']['n'] > 10 and opened['counts']['pieces'] > 0, opened
    assert any(e['kind'] == 'select' and e['count'] >= 1 for e in own), 'no selection'
    edits = [(e['step'], e.get('do')) for e in own if e['kind'] == 'edit']
    assert ('Delete', None) in edits and ('Delete', 'undo') in edits, edits
    windows = [(e['name'], e['open']) for e in own if e['kind'] == 'window']
    assert ('setupDialog', True) in windows and ('setupDialog', False) in windows, windows
    failed = next(e for e in own if e['kind'] == 'error' and 'a test error' in e.get('words', ''))
    assert failed['where'] == 'page' and 'Error' in failed.get('stack', '') + failed['words'], failed
    frames = next(e for e in own if e['kind'] == 'frames')
    assert frames['frames'] > 0 and frames['cpu']['mean'] >= 0 and frames['look'] and len(frames['camera']) == 6, frames
    assert [e['on'] for e in found if e['kind'] == 'detail'][-2:] == [True, False]
    assert 'notice' in kinds or 'view' in kinds, kinds
    # every line has its time, its offset and its source; the page's carry the tab
    assert all({'t', 'ms', 'src', 'kind'} <= set(e) for e in found)
    assert found[0]['kind'] == 'session'
    result = dict(events=len(own), kinds=sorted(set(kinds)), open=opened['took'], frames=frames['cpu'])
    result.update(check_bug_report(page, base))
    unexpected = [e for e in errors if 'a test error for the editor log' not in e]
    assert not unexpected, unexpected
    page.close()
    return result


def check_bug_report(page, base):
    """Save a bug report from the ? menu: the parts with their sizes, the words, the zip, Esc."""
    page.locator('#helpButton').click()
    page.locator('#bugReportOpen').click()
    page.wait_for_selector('#bugReportModal:not([hidden])')
    page.wait_for_function("document.querySelector('#bugReportParts input[value=setup]')")
    parts = page.evaluate("[...document.querySelectorAll('#bugReportParts input')].map(i => [i.value, i.checked, !i.disabled])")
    keys = [k for k, _, _ in parts]
    assert [k for k in keys if k in ('log', 'previous', 'setup')] in (['log', 'previous', 'setup'], ['log', 'setup']), parts
    assert all(can for _, _, can in parts), parts
    assert dict((k, (on, can)) for k, on, can in parts)['log'] == (True, True), parts
    page.locator('#bugReportWords').fill('A check of Save a bug report.')
    page.locator('#bugReportSave').click()
    page.wait_for_selector('#bugReportDone:not([hidden])', timeout=60000)
    path = page.locator('#bugReportPath').inner_text().strip()
    assert Path(path).is_file(), path
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        assert 'what-happened.txt' in names and 'README.txt' in names and any(n.startswith('logs/') for n in names), names
        assert z.read('what-happened.txt').decode() == 'A check of Save a bug report.'
    page.keyboard.press('Escape')
    page.wait_for_selector('#bugReportModal', state='hidden')
    return dict(report=Path(path).name, files=len(names))
