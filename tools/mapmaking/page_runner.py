"""One headless browser session on a workspace's test server: the editor's own page opened, asked and closed (the
agent map making plan, sections 2 and 5).

The page does what only the page can: Clear map, a prefab pasted, a building saved as a prefab, a project saved in
the schema the editor writes now, and the pictures. It runs in the installed Microsoft Edge, driven by the bundled
Playwright, always headless, in a fresh browser context with no profile of the user's.

    with PageSession(client) as page:
        page.open('URB_Bar', project=project_id)
        added = page.run('return viewer.editState().added.length')

A session opens only the server it was given, which must be a test server: a request to any other address is
refused, and the editor the user keeps open (port 8768) is never opened headless. The page is ready when the editor
says so: its test hooks are up, its loading screen is gone, and the map and project asked for are the ones open. A
page that reports an error fails the step that caused it.

`probe()` says whether this works here, telling apart a missing driver, a driver that will not start, an Edge that is
not installed, an installed Edge that will not start and a browser without WebGL2, for `mapmaker doctor`.
"""
import os
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from command_results import FAILED, UNAVAILABLE, Stop
from editor_client import MAIN, check_loopback

OPEN_SECONDS = 900          # a map's first open exports it
READY = """([map, project, prefab]) => {
  if (!window.viewer || !document.querySelector('#loading')?.hidden) return false;
  if (prefab) return viewer.builderMode === true && Boolean(viewer.builderRecords?.()?.pieces?.length);
  if (project) return viewer.project?.()?.id === project;
  return true;
}"""
SETTLED = """() => new Promise(resolve => {
  let last = -1, same = 0;
  const tick = () => {
    const now = viewer.roots.size;
    same = now === last ? same + 1 : 0;
    last = now;
    if (same >= 4) resolve(now); else setTimeout(tick, 250);
  };
  tick();
})"""
WEBGL2 = "() => { const c = document.createElement('canvas'); return Boolean(c.getContext('webgl2')); }"
# where Playwright's msedge channel looks for the installed Edge: an Edge found at none of them is not installed, so a
# launch that fails with one there failed for another reason (a damaged Edge, or a sandbox that keeps it from starting)
EDGE_PLACES = ('LOCALAPPDATA', 'ProgramFiles(x86)', 'ProgramFiles')


def installed_edge(env=None):
    """The installed Microsoft Edge where Playwright's msedge channel looks for it, or None. `env` (default: this
    process's environment) is read as Windows reads one, its names in any case."""
    env = {name.upper(): value for name, value in (os.environ if env is None else env).items()}
    for var in EDGE_PLACES:
        if env.get(var.upper()):
            path = Path(env[var.upper()]) / 'Microsoft' / 'Edge' / 'Application' / 'msedge.exe'
            if path.is_file(): return path
    return None


def driver():
    """Playwright's sync API, or Stop when the driver is not there."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise Stop(UNAVAILABLE, 'the browser driver (Playwright) is not installed with this editor (%s)' % error, code='no-driver',
                   next='install the editor again; in a checkout, python -m pip install -r tools/viewer/requirements.txt')
    return sync_playwright


def launch(playwright):
    """The installed Edge, headless. Stop when it will not start. Never installs or replaces a browser."""
    try:
        return playwright.chromium.launch(channel='msedge', headless=True)
    except Exception as error:      # noqa: BLE001 (Playwright's own error types, whatever the cause)
        raise Stop(UNAVAILABLE, 'Microsoft Edge did not start headless (%s)' % str(error).splitlines()[0], code='no-browser',
                   next='install or repair Microsoft Edge; the commands that need no page still work')


def probe():
    """Whether a page can run here: {ok, code, detail, [next], edge (the installed Edge's path, or None)}. The codes:
    no-driver (Playwright is not installed), driver-failed (it is, and did not start), no-edge (no Edge where it is
    looked for), no-browser (an installed Edge did not start headless), page-failed (it started and a page did not
    open), no-webgl2 (the page had no WebGL2), browser (it works)."""
    edge = installed_edge()
    found = dict(edge=str(edge) if edge else None)
    try:
        start = driver()
    except Stop as stop:
        return dict(found, ok=False, code=stop.code, detail=stop.message, next=stop.next)
    try:
        manager = start()
        playwright = manager.__enter__()
    except Exception as error:      # noqa: BLE001 (its own node process, refused or failing for any cause)
        return dict(found, ok=False, code='driver-failed', detail='the browser driver (Playwright) is installed but did '
                    'not start (%s)' % _first_line(error))
    try:
        try:
            browser = launch(playwright)
        except Stop as stop:
            if edge is None:
                return dict(found, ok=False, code='no-edge', detail='Microsoft Edge is not installed where the browser '
                            'driver looks for it (%s)' % stop.message, next='install Microsoft Edge; the commands that need '
                            'no page still work')
            return dict(found, ok=False, code=stop.code, detail='%s, though it is installed (%s)' % (stop.message, edge),
                        next=stop.next)
        try:
            page = browser.new_context().new_page()
            if not page.evaluate(WEBGL2):
                return dict(found, ok=False, code='no-webgl2', detail='Microsoft Edge starts, but gives the page no WebGL2 '
                            '(its graphics are switched off or too old)', next='update the graphics driver, or allow '
                            'hardware acceleration in Edge')
            return dict(found, ok=True, code='browser', detail='Edge %s, WebGL2' % browser.version)
        except Exception as error:      # noqa: BLE001 (Playwright's own error types)
            return dict(found, ok=False, code='page-failed', detail='Microsoft Edge started headless, but a page did not '
                        'open in it (%s)' % _first_line(error))
        finally:
            try: browser.close()
            except Exception: pass      # noqa: BLE001 (a browser that is gone already is closed)
    finally:
        try: manager.__exit__(None, None, None)
        except Exception: pass          # noqa: BLE001 (the driver gone already)


def _first_line(error):
    return (str(error).strip().splitlines() or [type(error).__name__])[0]


class PageSession:
    """The editor's page on one test server. Use it as a context manager: the browser is closed however the block
    ends."""

    def __init__(self, client, width=1600, height=1000):
        if check_loopback(client.base) == MAIN:
            raise Stop(FAILED, 'a headless page is never opened on the editor the user keeps open (%s)' % MAIN)
        self.client, self.size = client, dict(width=width, height=height)
        self.errors = []
        self._manager = self._playwright = self._browser = self.page = None

    def __enter__(self):
        self._manager = driver()()
        self._playwright = self._manager.__enter__()
        try:
            self._browser = launch(self._playwright)
            context = self._browser.new_context(viewport=self.size, device_scale_factor=1)
            origin = self.client.base
            # only this server: whatever the page asks of another address is refused
            context.route('**/*', lambda route: route.continue_() if self._ours(route.request.url, origin) else route.abort())
            self.page = context.new_page()
            self.page.on('pageerror', lambda error: self.errors.append(str(error)))
            self.page.on('console', lambda message: self.errors.append(message.text) if message.type == 'error' else None)
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    @staticmethod
    def _ours(url, origin):
        parts = urlsplit(url)
        return parts.scheme in ('data', 'blob', 'about') or '%s://%s' % (parts.scheme, parts.netloc) == origin

    def close(self):
        for closer in (getattr(self._browser, 'close', None), lambda: self._manager and self._manager.__exit__(None, None, None)):
            try:
                if closer: closer()
            except Exception:       # noqa: BLE001 (a browser that is gone already is closed)
                pass
        self._browser = self._manager = self.page = None

    # ---- opening --------------------------------------------------------------------------------------------------
    def open(self, map_id, project=None, prefab=None, mission=None, timeout=OPEN_SECONDS):
        """Open a map, with a project of it, or a prefab in the prefab builder (`map_id` None: the builder has no
        map), and wait until the page says it is ready and its pieces have stopped arriving. Gives how many pieces
        the view holds."""
        query = dict(map=map_id) if map_id else {}
        if project: query['project'] = project
        if prefab: query['prefab'] = prefab
        if mission is not None: query['mission'] = str(mission)
        self.errors.clear()
        self.page.goto(self.client.base + '/?' + urlencode(query))
        try:
            self.page.wait_for_function(READY, arg=[map_id, project, prefab], timeout=timeout * 1000)
        except Exception as error:      # noqa: BLE001 (Playwright's timeout)
            words = self.page.evaluate("() => document.querySelector('#loading')?.innerText ?? ''")
            raise Stop(FAILED, 'the page did not open %s%s in %d seconds (%s; the page says: %s)'
                       % (map_id or 'the prefab', ' with its project' if project else ' in the prefab builder' if prefab else '', timeout,
                          str(error).splitlines()[0], (words or '').strip()[:300] or 'nothing'))
        opened = self.page.evaluate('() => viewer.data?.name')
        if map_id and (not isinstance(opened, str) or opened.lower() != map_id.lower()):
            raise Stop(FAILED, 'the page opened %s, not %s' % (opened, map_id))
        return self.page.evaluate(SETTLED)

    # ---- asking ---------------------------------------------------------------------------------------------------
    def run(self, body, arg=None):
        """Run an async function body in the page with `arg`, and give what it returns. An error it throws, or one
        the page reports while it runs, stops the step."""
        before = len(self.errors)
        try:
            out = self.page.evaluate('async (arg) => {%s}' % body, arg)
        except Exception as error:      # noqa: BLE001
            raise Stop(FAILED, 'the page refused the step: %s' % str(error).splitlines()[0][:600])
        if len(self.errors) > before:
            raise Stop(FAILED, 'the page reported an error during the step: %s' % '; '.join(self.errors[before:before + 3])[:600])
        return out

    def settle(self):
        return self.page.evaluate(SETTLED)

    def shot(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=str(path))
        return path
