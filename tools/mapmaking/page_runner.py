"""One headless browser session on a workspace's test server: the editor's own page opened, asked and closed (the
agent map making plan, sections 2 and 5).

The page does what only the page can: Clear map, a prefab pasted, a building saved as a prefab, a project saved in
the schema the editor writes now, and the pictures. The bundled Playwright runs a local browser headless
in a fresh context. It never uses the user's profile.

    with PageSession(client) as page:
        page.open('URB_Bar', project=project_id)
        added = page.run('return viewer.editState().added.length')

A session opens only the server it was given, which must be a test server: a request to any other address is
refused, and the editor the user keeps open (port 8768) is never opened headless. The page is ready when the editor
says so: its test hooks are up, its loading screen is gone, and the map and project asked for are the ones open. A
page that reports an error fails the step that caused it.

The doctor and the actual session use the same browser selection and WebGL2 check.
"""
from urllib.parse import urlencode, urlsplit

import browser_choice
from browser_choice import WEBGL2  # used by the page script checks
from command_results import FAILED, UNAVAILABLE, Stop
from editor_client import MAIN, check_loopback

OPEN_SECONDS = 900          # a map's first open exports it
READY = """([map, project, prefab]) => {
  // (the page asking for another map instead, its Open window over the loading screen with a warning, opens nothing
  // more: said at once; the window preparing the map asked for, its first open, is waited for)
  const dialog = document.getElementById('mapDialog'), said = document.getElementById('mapMessage');
  if (dialog && !dialog.hidden && said && !said.hidden && said.classList.contains('warn') && !document.querySelector('#loading')?.hidden)
    return {asked: said.textContent || 'choose a map'};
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


def driver():
    """Playwright's sync API, or Stop when the driver is not there."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise Stop(UNAVAILABLE, 'the browser driver (Playwright) is not installed with this editor (%s)' % error, code='no-driver',
                   next='install the editor again; in a checkout, python -m pip install -r tools/viewer/requirements.txt')
    return sync_playwright


def browser_loopback(browser):
    """Ask the selected browser to read a one-use local page. No workspace data is served."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    import secrets
    token = secrets.token_hex(16)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.send_header('Content-Length', str(len(token)))
            self.end_headers()
            self.wfile.write(token.encode('ascii'))

    try:
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    except OSError as error:
        raise Stop(UNAVAILABLE, 'Python could not open the local test page (%s)' % error, code='listener-failed')
    with server:
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            page = browser.new_page()
            response = page.goto('http://127.0.0.1:%d/' % server.server_port, timeout=5000)
            if response is None or response.text() != token:
                raise ValueError('unexpected reply from local page')
        except Exception as error:
            raise Stop(UNAVAILABLE, 'The selected browser could not read the local page (%s).' %
                       browser_choice.first_line(error), code='browser-loopback',
                       next='Check browser access to 127.0.0.1 and local proxy settings.')
        finally:
            server.shutdown()
            thread.join()


def probe(check_local=False):
    """The same browser and WebGL2 test as a real session, with diagnostics for mapmaker doctor."""
    try:
        start = driver()
    except Stop as stop:
        return dict(ok=False, code=stop.code, detail=stop.message, next=stop.next)
    try:
        with start() as playwright:
            browser, info = browser_choice.choose(playwright)
            try:
                if check_local:
                    browser_loopback(browser)
                    info.update(loopback=True, detail=info['detail'] + ', local page reached')
                return dict(ok=True, code='browser', **info)
            finally:
                browser_choice.close(browser)
    except Stop as stop:
        return dict(ok=False, code=stop.code, detail=stop.message, next=stop.next, **stop.data)
    except Exception as error:
        return dict(ok=False, code='driver-failed', detail='the browser driver (Playwright) failed to run (%s)' %
                    browser_choice.first_line(error))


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
        try:
            self._manager = driver()()
            self._playwright = self._manager.__enter__()
            self._browser = browser_choice.launch(self._playwright)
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
            got = self.page.wait_for_function(READY, arg=[map_id, project, prefab], timeout=timeout * 1000).json_value()
        except Exception as error:      # noqa: BLE001 (Playwright's timeout)
            words = self.page.evaluate("() => document.querySelector('#loading')?.innerText ?? ''")
            raise Stop(FAILED, 'the page did not open %s%s in %d seconds (%s; the page says: %s)'
                       % (map_id or 'the prefab', ' with its project' if project else ' in the prefab builder' if prefab else '', timeout,
                          str(error).splitlines()[0], (words or '').strip()[:300] or 'nothing'))
        if isinstance(got, dict) and got.get('asked'):
            raise Stop(FAILED, 'the page did not open %s: it asks for a map instead (%s)' % (
                map_id or 'the prefab', ' '.join(str(got['asked']).split())[:300]), code='map-asked',
                next='mapmaker prepare <map> (mapmaker maps lists them), then name it with --map')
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
