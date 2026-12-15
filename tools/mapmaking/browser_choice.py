"""Choose a local browser for map-making pages, the doctor and release checks.

Try standard Windows installations and then engines already present for this version of Playwright.
An explicit choice is binding. Never search the working directory or install anything. Every attempt
uses a fresh profile and must open a page with WebGL2 before any editor operation runs.
"""
import os
from pathlib import Path

from command_results import UNAVAILABLE, Stop

INSTALL_ROOTS = ('LOCALAPPDATA', 'PROGRAMFILES', 'PROGRAMFILES(X86)')
# A Chromium derivative can use the same driver. A retail Firefox or Safari cannot stand in for
# Playwright's own Firefox and WebKit builds.
WINDOWS = (
    ('Edge', 'Microsoft/Edge/Application/msedge.exe'),
    ('Chrome', 'Google/Chrome/Application/chrome.exe'),
    ('Brave', 'BraveSoftware/Brave-Browser/Application/brave.exe'),
    ('Chromium', 'Chromium/Application/chrome.exe'),
    ('Chromium', 'Chromium/Application/chromium.exe'),
    ('Vivaldi', 'Vivaldi/Application/vivaldi.exe'),
    ('Opera', 'Opera/opera.exe'),
    ('Opera', 'Programs/Opera/opera.exe'),
)
ENGINES = ('Chromium', 'Firefox', 'WebKit')
WEBGL2 = "() => { const c = document.createElement('canvas'); return Boolean(c.getContext('webgl2')); }"
NAMES = {name.lower() for name, _ in WINDOWS} | {name.lower() for name in ENGINES}
CHOICE = 'XCOM_MAP_BROWSER'
CHOOSE = ('use Edge, Chrome, Brave or Chromium, or set XCOM_MAP_BROWSER to the full path of a compatible '
          'Chromium browser executable')


def candidates(playwright, env=None):
    """Installed (display name, Playwright engine, executable) choices, in preference order."""
    env = {key.upper(): value for key, value in (os.environ if env is None else env).items()}
    choice = env.get(CHOICE, '').strip()
    wanted = choice.lower()
    if choice and wanted not in NAMES:
        path = Path(choice)
        if not path.is_absolute() or not path.is_file() or (os.name == 'nt' and path.suffix.lower() != '.exe'):
            raise Stop(UNAVAILABLE, 'XCOM_MAP_BROWSER does not name an installed browser or an absolute executable file',
                       code='browser-choice', next='clear XCOM_MAP_BROWSER for automatic selection or ' + CHOOSE)
        return [(path.name, 'chromium', path)]
    options = []
    for name, relative in WINDOWS:
        if wanted and name.lower() != wanted:
            continue
        for var in INSTALL_ROOTS:
            if not env.get(var):
                continue
            path = Path(env[var]) / relative
            if path.is_absolute() and path.is_file():
                options.append((name, 'chromium', path))
    for name in ENGINES:
        if wanted and name.lower() != wanted:
            continue
        path = Path(getattr(playwright, name.lower()).executable_path)
        if path.is_absolute() and path.is_file():
            options.append(('Playwright ' + name, name.lower(), path))
    if not options and choice:
        raise Stop(UNAVAILABLE, 'XCOM_MAP_BROWSER selects %s but no matching installation was found' % choice,
                   code='browser-choice', next='clear XCOM_MAP_BROWSER for automatic selection or ' + CHOOSE)
    return list(dict.fromkeys(options))


def _launch_checked(engine, path):
    """Return a working browser. Close failed attempts, even when opening or closing a page failed."""
    try:
        browser = engine.launch(executable_path=str(path), headless=True)
    except Exception as error:
        raise Stop(UNAVAILABLE, 'could not start (%s)' % first_line(error), code='no-browser') from error
    try:
        context = browser.new_context()
        if not context.new_page().evaluate(WEBGL2):
            raise Stop(UNAVAILABLE, 'the page has no WebGL2', code='no-webgl2')
        context.close()
        return browser
    except Exception as error:
        close(browser)
        if isinstance(error, Stop):
            raise
        raise Stop(UNAVAILABLE, 'page check failed (%s)' % first_line(error), code='page-failed') from error


def choose(playwright, env=None):
    """Return the browser and the evidence for doctor. Only retry setup, never replay a user's edit."""
    failed = []
    for name, engine, path in candidates(playwright, env):
        try:
            browser = _launch_checked(getattr(playwright, engine), path)
        except Stop as stop:
            failed.append(dict(name=name, path=str(path), code=stop.code, detail=stop.message))
            continue
        detail = '%s %s, WebGL2' % (name, browser.version)
        if failed:
            detail += ' (after %s)' % ', '.join(f['name'] + ' failed' for f in failed)
        return browser, dict(name=name, path=str(path), engine=engine, detail=detail, attempts=failed)
    if not failed:
        raise Stop(UNAVAILABLE, 'no supported browser found in standard locations or the Playwright cache',
                   code='no-browser-installed', next=CHOOSE)
    reason = next(code for code in ('no-webgl2', 'page-failed', 'no-browser') if any(f['code'] == code for f in failed))
    detail = ' / '.join('{name} ({path}) {detail}'.format(**f) for f in failed)
    advice = 'check graphics support for WebGL2 or ' if reason == 'no-webgl2' else ''
    raise Stop(UNAVAILABLE, detail, code=reason, next=advice + CHOOSE, attempts=failed)


def launch(playwright):
    """The same selection and checks for a real session as for doctor."""
    return choose(playwright)[0]


def close(browser):
    try:
        browser.close()
    except Exception:
        pass  # the browser may already have exited


def first_line(error):
    return (str(error).strip().splitlines() or [type(error).__name__])[0]
