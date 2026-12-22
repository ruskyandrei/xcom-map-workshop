"""Shared page actions, report state and fixture names for browser_smoke.py."""
import sys
import time


MAIN_PORT = 8768        # the user's own server: never checked against
# the camera's place and target, for settled()
CAMERA = "(() => ({c: viewer.camera.position.toArray(), t: viewer.controls.target.toArray()}))()"
# What the run left out, and why (review finding 24): skip() records each, and the report lists them.
SKIPPED = []
# What a check gives back when it skipped itself whole: the report lists it as skipped, not as ran too.
WHOLE = object()
# This run's mark, in the names of what the checks save (projects, prefabs): a check run again against the same
# projects folder saves under names of its own, not the last run's.
RUN = f'{int(time.time()) % 1_000_000:06d}'
# The server's answers of status 500 and above that any check's page met, with their address and the check (a console
# error says only "the server responded with a status of 500"): watch_answers records them, the report lists them and
# a failure prints them. CURRENT names the check running.
SERVER_ERRORS = []
CURRENT = dict(check=None)


def watch_answers(page):
    """The page, its answers of status 500 and above recorded in SERVER_ERRORS from now on."""
    page.on('response', lambda r: SERVER_ERRORS.append(dict(check=CURRENT['check'], status=r.status, method=r.request.method, url=r.url))
            if r.status >= 500 else None)
    return page


def print_server_errors():
    if SERVER_ERRORS:
        print('Answers of status 500 and above during the run:\n' + '\n'.join(
            f"  {e['status']} {e['method']} {e['url']} ({e['check'] or 'opening the map'})" for e in SERVER_ERRORS), file=sys.stderr, flush=True)


def skip(check, reason, page=None, whole=False):
    """Record that `check`, or the part of it the reason names, was left out, and why; closes the check's own page
    when given. `whole`: the check (or this part of an on_page check) did nothing else, and the skip ends it: returns
    WHOLE, for `return skip(...)` to give back to the run. Otherwise returns None, so `return skip(...)` ends a check
    as a bare return did."""
    if page is not None: page.close()
    SKIPPED.append(dict(check=check, reason=reason))
    return WHOLE if whole else None


def library_filters(page, scope='libMap'):
    """Expose this scope's filters without clearing search or changing the scope."""
    fold = page.locator(f'#{scope} .libfilters')
    if not fold.evaluate('d => d.open'):
        fold.locator('summary').click()


def open_damage(page):
    """Expose the selected piece's Durability and Preview controls without closing a remembered open fold."""
    fold = page.locator('#damageDetails')
    if not fold.evaluate('d => d.open'):
        fold.locator('summary').click()


def value(page, id):
    """The value of a select or of a row of segmented buttons."""
    return page.evaluate("id => document.getElementById(id).value", id)


def open_view_options(page):
    if page.locator('#viewOptions').is_hidden(): page.locator('#viewButton').click()


def choose(page, id, option):
    """Click one of a segmented control's buttons: scene and floors in the dock, lighting in the view options."""
    if id == 'lighting': open_view_options(page)
    page.locator(f'#{id} button[data-value="{option}"]').click()
    assert value(page, id) == option, (id, option)


def check_option(page, id, on):
    open_view_options(page)
    closed = page.locator(f'#viewOptions details:not([open]):has(#{id}) > summary')
    if closed.count():
        closed.click()
    page.locator('#'+id).set_checked(on)


def camera_delta(before, after):
    return max(abs(a - b) for key in ('c', 't') for a, b in zip(before[key], after[key]))


def settled(page, state, timeout=10000):
    """The camera's state once it has stopped moving (OrbitControls' damping eases a drag out over a second or more)."""
    last = page.evaluate(state)
    for _ in range(timeout // 250):
        page.wait_for_timeout(250)
        now = page.evaluate(state)
        if camera_delta(last, now) < 1e-4:
            return now
        last = now
    raise AssertionError(f'the camera kept moving: {last}')


def set_snap(page, mode):
    """The rail's snap button pressed until the snap is `mode` ('off', 'fine' or 'tile')."""
    for _ in range(3):
        if page.evaluate('viewer.gizmo.snap') == mode: return
        page.locator('#editSnap').click()
    assert page.evaluate('viewer.gizmo.snap') == mode


def drag_handle(page, key, tiles):
    """The selected cover piece's handle `key` dragged out along its face's axis by `tiles` tiles (in: below 0)."""
    x, y, x1, y1 = page.evaluate('t => viewer.coverHandles(t)', tiles)[key]
    assert abs(x1 - x) + abs(y1 - y) > 20, (key, x, y, x1, y1)      # far enough on the screen to drag by
    page.mouse.move(x, y); page.mouse.down()
    page.mouse.move(x1, y1, steps=6)
    page.mouse.up()


def look_down(page, xyz, height=3200):
    page.evaluate("""([[x, y, z], h]) => { viewer.controls.target.set(x, z, y); viewer.camera.position.set(x + 200, z + h, y + h * 0.28); viewer.controls.update(); }""", [xyz, height])
    settled(page, CAMERA)


def open_viewer(browser, url, errors, expected=(), *, before_load=None):
    """A page of its own, with its errors collected (HTTP statuses in `expected` are a test's own doing)."""
    page = browser.new_page(viewport=dict(width=1600, height=1000), device_scale_factor=1)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and not any(f'status of {s}' in m.text for s in expected) else None)
    page.on('dialog', lambda d: d.accept())
    if before_load:
        before_load(page)
    page.goto(url)
    page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
    return page


def project_url(page, project_id):
    return page.url.split('?')[0] + f"?map={page.evaluate('viewer.mapId')}&project={project_id}"


def wait_recovery(page, present):
    for _ in range(60):
        kept = page.evaluate("id => fetch(`/projects/${id}/recovery.json`).then(r => r.json())", page.evaluate('viewer.project().id'))
        if (kept is not None) == present: return kept
        page.wait_for_timeout(250)
    raise AssertionError(f'recovery state never became {"present" if present else "absent"}')


def type_pose(page, field, delta):
    """Move or turn the selection by typing into the piece panel (one undo step)."""
    index = ['posX', 'posY', 'posZ', 'rotP', 'rotY', 'rotR'].index(field)
    pose = page.evaluate('viewer.gizmo.pose()')
    value = (pose['location'] + pose['rotation'])[index] + delta
    page.locator('#' + field).fill(f'{value:.2f}'); page.locator('#' + field).press('Enter')


def wait_opened(page, project_id):
    """After a project was chosen in the Load dialog or the recent list: the page reloads on it."""
    for _ in range(240):
        if f'project={project_id}' in page.url: break
        page.wait_for_timeout(250)
    else:
        raise AssertionError(f'never opened {project_id}: still at {page.url}, dialog '
                             f'{"open" if page.locator("#fileDialog").is_visible() else "closed"}, '
                             f'project {page.evaluate("viewer.project() && viewer.project().id")}')
    page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id",
                           arg=project_id, timeout=120000)


def type_project_name(page, name):
    """The Save dialog's name box filled in, and the map name it builds as worked out by the server (Save waits for
    it: output names plan 3.3)."""
    page.locator('#fileName').fill(name)
    page.wait_for_function("() => !document.getElementById('fileOk').disabled")
    return page.locator('#fileOutput').inner_text()


def save_dialog(page, name):
    """Save as…: the Save dialog, a name typed into it (and its map name worked out)."""
    page.locator('#projectButton').click()
    page.locator('#projectSaveAs').click()
    page.wait_for_selector('#fileDialog:not([hidden]) .filerow, #fileDialog:not([hidden]) .filelist .empty')
    assert page.locator('#fileTitle').inner_text() == 'Save project' and page.locator('#fileOk').inner_text() == 'Save'
    return type_project_name(page, name)


# what a check makes go wrong on purpose (a refused request it asks for): left out of the run's errors
EXPECTED = set()
