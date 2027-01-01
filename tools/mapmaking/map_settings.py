"""The map's settings a generator does not write itself (the agent map making plan, section 5.2 item 4): the time of
day, which only the page works out, set with the page's own controls; the background sound, set as the page's Map
settings window sets it; and what the saved project sets, beside what the base map has.

    mapmaker settings time <key> <hours> [--heading <degrees>] [--time-of-day auto|day|night] [--sky own|follow|<words>]
    mapmaker settings show <key>
    mapmaker settings rain <key> on|off
    mapmaker settings sound <key> <words...> [--volume <percent>]  |  mapmaker settings sound <key> --none
    mapmaker settings sounds [words...]

The time of day is the Map settings window's Sun, moon and sky section (sun_settings.js, its rules sun_rules.js): a
drag along its time bar sets the sun or moon's height, side, colour and brightness, the sky light's, and the fog's
colours, the tint and the shadows of that hour together, from the curve of the game's own maps' lights; the arrow keys
then move it five minutes at a time; the dial sets the side the light stands at its highest; More's "In the game"
choice says whether the campaign takes the map for day or night missions; the Sky row chooses the dome behind the map
(the map's own, one the time of day picks as the bar moves, or one of the game's maps' skies, which the Build brings
in place of the map's own). The page saves what they made (the
project's `sun` and `atmosphere`), and the step is checked through the server afterwards: the saved time within a
minute of what was asked, else within the bar's own step, and the page's own words for it reported.

The background sound is a document edit, saved with the revision it was read at: the record is the one the window
writes for that choice and volume (background_sound_rules.js `soundRecord`: none for the map's own bed at its own
volume, else {cue, volume?}), from the editor's own list of the game's beds (tools/viewer/background_sounds.json), and
the field is left out for the map's own, as the page leaves it out.

Settings classify the map before they change it (map_ownership.py, the rule generate shares). On a map `new` made here
each generation starts again from base.json, so its base is checked before the save and takes what was set as well
(keep_in_base: the command's own fields, `rain`, `backgroundSound`, or `sun` and `atmosphere`, never the pieces): a setting
made once is kept by every later generation. A project of the user's (fetched, published, a transfer pending) takes
the setting in its working copy alone, whatever base lies in its folder; `put` sends it. A map whose records disagree
is refused before anything is saved.

The project is read from its file before the change and again after the save, and the save is kept in a run (the
project before it and the very file after). Then come the local steps, each on its own: the run, map.json's
`settingsSaved` (the save's SHA-256, when the project before it was a state the workspace's commands left, so the next
generation takes it for its own) and the base. One that fails leaves the save standing and the answer partial (exit
1, `data.partial`), and the same command again finishes it: the project has the setting already, so nothing is saved
again, and the steps left are done.
"""
import copy
import math
import re

import paths
paths.use('viewer')
import atomic_files  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop
from editor_client import EditorError
import game_scene
import map_ownership
import map_runs
import page_steps
from page_runner import PageSession
import workspace
import workspace_server

SERVER_KEYS = ('revision', 'savedAt', 'file')
VOLUME_SLIDER = (0.0, 2.0, 0.05)        # the window's volume slider (background_sound_rules.js VOLUME_SLIDER)
SAME_VOLUME = 0.005                     # a volume within this of another is the same (a slider step is 0.05)
SOUND_EXPORT = 39                       # the export that first says a map's background sound
KEY_MINUTES = 5                         # what an arrow key moves the time bar by (sun_settings.js)

# ---- the page's steps ------------------------------------------------------------------------------------------------

OPEN_SUN = """
viewer.select?.(null);
if (!viewer.project()) return {refused: 'no project is open'};
viewer.showMapSettings();
const end = Date.now() + 30000;
// (ready: the time of day's curve made the map's own; or why it can't be had; or the map has no sun or moon to set)
const ready = () => viewer.mapSettings().open && (viewer.timeOfDay().ready || viewer.timeOfDay().why || !viewer.timeOfDay().own);
while (!ready()) {
  if (Date.now() > end) return {refused: 'the Map settings window did not show the time of day'};
  await new Promise(r => setTimeout(r, 100));
}
const s = viewer.mapSettings().sun;
if (!viewer.timeOfDay().ready || !s.shown) return {refused: viewer.timeOfDay().why || s.note};
return {own: viewer.timeOfDay().own};
"""
SUN_NOW = """
const t = viewer.timeOfDay(), s = viewer.mapSettings().sun;
return {time: t.shown?.time ?? null, heading: t.shown?.heading ?? null, record: t.record, words: s.time, light: s.words,
        hour: s.hour, gameTime: s.gameTime};
"""
# the Sky row (sun_settings.js fillSky): whether it is shown, its choice and its options, each with its group's label
SKY_NOW = """
const row = document.getElementById('mapSunSkyRow'), sel = document.getElementById('mapSunSky');
return {shown: Boolean(row && !row.hidden), disabled: Boolean(sel && sel.disabled), value: sel ? sel.value : null,
        options: [...(sel ? sel.options : [])].map(o => ({value: o.value, label: o.textContent,
                  group: o.parentElement && o.parentElement.tagName === 'OPTGROUP' ? o.parentElement.label : null}))};
"""
SKY_WORDS = ('own', 'follow')       # the Sky row's two choices that are no dome: the map's own, the one the hour picks


def wrap180(deg):
    return (deg + 180) % 360 - 180


def parse_hours(text):
    """An hour of the day from '19.5' or '19:30': hours from 0 to under 24."""
    match = re.fullmatch(r'\s*(\d{1,2}):(\d{2})\s*', str(text))
    hours = int(match.group(1)) + int(match.group(2)) / 60 if match and int(match.group(2)) < 60 else None
    if hours is None:
        try: hours = float(text)
        except ValueError: hours = None
    if hours is None or not 0 <= hours < 24 or not math.isfinite(hours):
        raise Stop(USAGE, 'a time of day is hours from 0 to under 24, as 19.5 or 19:30: %r' % (text,))
    return hours


def clock(hours):
    m = int(round(hours * 60)) % 1440
    return '%02d:%02d' % (m // 60, m % 60)


def drag_bar(page, minutes):
    """The time bar dragged to the whole minute `minutes`: pressed where that minute is, then moved a little either side
    while held, reading the time the page shows, and let go where it shows that minute, or the one from which the arrow
    keys' five minutes reach it nearest. Gives the minute it was let go at."""
    mouse, box = page.page.mouse, page.page.locator('#mapTimeBar').bounding_box()
    if not box or box['width'] < 10:
        raise Stop(FAILED, 'the time bar is not shown in the Map settings window')
    y = box['y'] + box['height'] / 2
    at = box['x'] + box['width'] * minutes / 1440
    shown = lambda: int(round(page.run(SUN_NOW)['time'] * 60))  # noqa: E731
    mouse.move(at, y)
    mouse.down()
    best = None
    try:
        for dx in sorted((k / 4 for k in range(-24, 25)), key=abs):
            mouse.move(at + dx, y)
            got = shown()
            d = minutes - got
            rest = d - KEY_MINUTES * round(d / KEY_MINUTES)
            rank = (abs(rest), abs(d))
            if best is None or rank < best[0]:
                best = (rank, dx, got)
            if d == 0: break
        mouse.move(at + best[1], y)
    finally:
        mouse.up()
    return shown()


def step_keys(page, minutes, got):
    """The arrow keys on the time bar from `got` toward `minutes`: an hour with Shift, five minutes without."""
    d = minutes - got
    steps = round(d / KEY_MINUTES)
    if not steps: return got
    page.page.locator('#mapTimeBar').focus()
    key = 'ArrowRight' if steps > 0 else 'ArrowLeft'
    hours, rest = divmod(abs(steps), 60 // KEY_MINUTES)
    for _ in range(hours): page.page.keyboard.press('Shift+' + key)
    for _ in range(rest): page.page.keyboard.press(key)
    return int(round(page.run(SUN_NOW)['time'] * 60))


def drag_dial(page, heading):
    """The dial turned to `heading` degrees: pressed above its middle and dragged round, far out so a pixel is a small
    angle, the hand read back and the pointer moved again until the page shows that heading. Gives the heading shown."""
    mouse, box = page.page.mouse, page.page.locator('#mapSunDial').bounding_box()
    size = page.page.viewport_size
    if not box or box['width'] < 10:
        raise Stop(FAILED, 'the dial is not shown in the Map settings window')
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    reach = max(20.0, min(cx, cy, size['width'] - cx, size['height'] - cy) - 2)
    start = page.run(SUN_NOW)['heading']
    mouse.move(cx, cy - box['height'] * 0.3)
    mouse.down()
    try:
        turn = wrap180(heading - start)
        for _ in range(6):
            a = math.radians(turn)
            mouse.move(cx + reach * math.sin(a), cy - reach * math.cos(a))
            got = page.run(SUN_NOW)['heading']
            miss = wrap180(heading - got)
            if abs(miss) < 0.05: break
            turn += miss
    finally:
        mouse.up()
    return page.run(SUN_NOW)['heading']


def sky_option(options, words):
    """The Sky row's option `words` asks for, by its value: 'own' (the map's own sky), 'follow' (the one the time of day
    picks) or one dome whose label, group and value hold every word (any case; its value '<map>|<actor>' matches whole
    too, though a .cmd launcher can't pass the |). Stops naming the choices when none or several match."""
    asked = ' '.join(str(words).split())
    values = [o['value'] for o in options]
    if asked.lower() in SKY_WORDS and asked.lower() in values:
        return asked.lower()
    domes = [o for o in options if o['value'] not in SKY_WORDS]
    whole = [o for o in domes if o['value'].lower() == asked.lower()]
    found = whole or [o for o in domes if asked and game_scene.matches(asked, '%s %s %s' % (o['label'], o.get('group') or '', o['value']))]
    if len(found) == 1:
        return found[0]['value']
    named = lambda rows: '; '.join('%s%s' % (o['label'], ' (%s)' % o['group'] if o.get('group') else '') for o in rows)  # noqa: E731
    if not found:
        raise Stop(USAGE, 'no sky of the Sky row is %r: own (the map\'s own sky), follow (the one the time of day picks) or '
                   'words of one of %s' % (asked, named(domes) or 'none'), code='sky-unknown')
    raise Stop(USAGE, '%r names %d skies: %s; add a word' % (asked, len(found), named(found)), code='sky-ambiguous')


def choose_sky(page, words):
    """The Sky row set to the choice `words` names (sky_option), as a pick in its list makes it; gives the value chosen."""
    now = page.run(SKY_NOW)
    if not isinstance(now, dict) or not now.get('shown'):
        raise Stop(FAILED, 'this map draws no sky dome of its own, so its Map settings window has no Sky to choose', code='no-sky')
    if now.get('disabled'):
        raise Stop(FAILED, 'the Map settings window offers the Sky greyed on this project: it can\'t be changed', code='no-sky')
    value = sky_option(now.get('options') or [], words)
    if now.get('value') != value:
        page.page.locator('#mapSunSky').select_option(value)
    return value


def sky_choice(sun):
    """The Sky choice a saved `sun` record makes (sun_rules.js skyChoice): 'own', 'follow' or the dome's '<map>|<actor>'."""
    dome = (sun or {}).get('dome') if isinstance(sun, dict) else None
    if not isinstance(dome, dict) or not dome:
        return 'own'
    return 'follow' if dome.get('follows') else '%s|%s' % (dome.get('map'), dome.get('actor'))


def sky_words(sun):
    """The sky a saved `sun` record shows, in words."""
    dome = (sun or {}).get('dome') if isinstance(sun, dict) else None
    if not isinstance(dome, dict) or not dome:
        return 'the map\'s own'
    there = ' %s of %s' % (dome['actor'], dome['map']) if dome.get('map') else ''
    return ('follows the light (now%s)' % (there or ': the map\'s own')) if dome.get('follows') else there.strip()


def set_time(page, map_id, project_id, hours, heading=None, time_of_day=None, sky=None):
    """The project's time of day set by the page's own Sun, moon and sky controls, then saved by the page: the time bar
    (a drag, then the arrow keys), the dial when a heading is asked, More's "In the game" choice when a time of day is,
    the Sky row when a sky is. Gives what the page showed and saved: {revision, minutes, heading, words, light, hour,
    gameTime, record, sky}."""
    page.open(map_id, project=project_id)
    opened = page.run(OPEN_SUN)
    if not isinstance(opened, dict) or opened.get('refused'):
        raise Stop(FAILED, 'the time of day can\'t be set on this map: %s' % (opened or {}).get('refused'), code='no-sun')
    minutes = int(round(hours * 60)) % 1440
    got = drag_bar(page, minutes)
    if got != minutes:
        got = step_keys(page, minutes, got)
    if heading is not None:
        drag_dial(page, heading % 360)
    if time_of_day is not None:
        now = page.run(SUN_NOW)
        if now['gameTime'] != time_of_day:
            fold = page.page.locator('#mapSunFold')
            if not fold.evaluate('el => el.open'):
                page.page.locator('#mapSunFold > summary').click()
            page.page.locator('#mapSunGameTime button[data-value="%s"]' % time_of_day).click()
    chosen = None if sky is None else choose_sky(page, sky)
    shown = page.run(SUN_NOW)
    saved = page.run(page_steps.SAVE)
    if not isinstance(saved, dict) or saved.get('refused'):
        raise Stop(FAILED, 'the page did not save the time of day: %s' % (saved or {}).get('refused'))
    shown.update(revision=saved['revision'], before=saved['before'], minutes=int(round(shown['time'] * 60)), sky=chosen)
    return shown


def time_findings(result, document, asked, heading=None, time_of_day=None, sky=None):
    """The saved project's time of day held against what was asked: its time within a minute (else within the arrow
    keys' five minutes, said), its heading within half a degree, the game's time of day, the Sky choice (`sky`: the
    value chosen, sky_choice's form), and the fog and colour of the hour that came with it."""
    sun = document.get('sun')
    if sun is None:
        result.note('own-time', 'the saved project keeps the map\'s own time of day: the bar at %s set nothing the map has not'
                    % clock(asked / 60))
        if sky not in (None, 'own'):
            result.error('sky', 'the saved project keeps the map\'s own sky, not the %s chosen' % sky)
        return
    off = abs(sun['time'] * 60 - asked)
    off = min(off, 1440 - off)
    if off <= 1:
        result.note('time', 'saved at %s (%g hours)' % (clock(sun['time']), sun['time']))
    elif off <= KEY_MINUTES / 2:
        result.warn('bar-step', 'saved at %s, %.0f minutes from %s: the nearest the bar\'s keys reach from where its drag could '
                    'be let go' % (clock(sun['time']), off, clock(asked / 60)))
    else:
        result.error('time', 'saved at %s, not %s' % (clock(sun['time']), clock(asked / 60)))
    if heading is not None and abs(wrap180(sun['heading'] - heading)) > 0.5:
        result.error('heading', 'the saved heading is %.2f degrees, not %.2f' % (sun['heading'], heading % 360))
    if time_of_day is not None and sun.get('timeOfDay') != time_of_day:
        result.error('time-of-day', 'the saved game\'s time of day is %s, not %s' % (sun.get('timeOfDay'), time_of_day))
    if sky is not None:
        if sky_choice(sun) != sky:
            result.error('sky', 'the saved sky is %s (%s), not the %s chosen' % (sky_words(sun), sky_choice(sun), sky))
        else:
            result.note('sky', 'the sky: %s' % sky_words(sun))
    marks = hour_members(document)
    if marks['time']:
        result.note('hour', 'the fog and colour of the hour came with it: %s' % ', '.join(marks['time']))
    if marks['custom']:
        result.note('hour-kept', 'set by hand before and kept as it was: %s' % ', '.join(marks['custom']))


def game_time(sun):
    """The game's time of day a saved record says, in words: 'day', 'night', with whether it follows the light."""
    import sun_curve
    if not sun or sun_curve.problem(sun):
        return 'as the map has it'
    return '%s (%s)' % (sun_curve.game_time(sun), 'follows the light' if sun['timeOfDay'] == 'auto' else 'set')


def hour_members(document):
    """Which of the fog and colour members the time sets hold the hour's value now ('time') and which were changed by
    hand and kept ('custom'), by the marks the saved `sun` carries (sun_rules.js memberMark)."""
    out = dict(time=[], custom=[])
    marks = ((document.get('sun') or {}).get('atmosphere')) or {}
    atmosphere = document.get('atmosphere') or {}
    for section, members in marks.items():
        for name, mark in members.items():
            value = (atmosphere.get(section) or {}).get(name)
            if value is None: continue
            same = (isinstance(value, list) and isinstance(mark, list) and len(value) == len(mark)
                    and all(abs(a - b) <= 1e-6 for a, b in zip(value, mark))) or value == mark
            out['time' if same else 'custom'].append('%s.%s' % (section, name))
    return out


# ---- kept for the next generation ------------------------------------------------------------------------------------

# what is no setting of the map: who the project is, what the server writes, the page's view, and the pieces and what
# names them (each generation writes those anew from the base)
NOT_SETTINGS = SERVER_KEYS + ('created', 'schema', 'schemaVersion', 'id', 'name', 'mode', 'source', 'output', 'blankBase', 'view', 'picture',
                              'added', 'overrides', 'groups', 'buildings', 'nextSerial', 'areaLightBindings', 'diagonalCover',
                              'exaltCleanup', 'starterSurface')


SOUND_FIELDS = ('backgroundSound',)         # what settings sound writes
TIME_FIELDS = ('atmosphere', 'sun')         # what the page's time of day writes (its view aside)


class Saved:
    """The saved project as its file holds it: `document`, the file's bytes `data`, their `sha256`, and `state`, the
    known state it is (map_ownership.saved_state: 'generation', 'settings', 'base') or None."""

    def __init__(self, ws, folder, owner):
        self.document, self.data, self.sha256 = map_ownership.saved_file(ws, owner.record['id'])
        self.state = (map_ownership.saved_state(folder, owner, self.document, self.sha256)
                      if owner.kind == map_ownership.GENERATOR else None)


def owner_of(folder, command):
    """The map's owner for a settings command: a map `new` made, its base checked (map_ownership.classify takes a
    base only when it is the cleared base of the map's project), or the user's; a map whose records disagree stops here,
    before anything is saved."""
    return map_ownership.expect(folder, command, kinds=(map_ownership.GENERATOR, map_ownership.USER))


def keep_in_base(folder, base, document, fields):
    """The settings `fields` of the saved `document` written into a map's base.json (`base`, as read and checked),
    where the base differs, so every later generation (which starts from the base) keeps them: a field the document
    lacks goes from the base too. Only the command's own fields, never the pieces, what names them or the view. Gives
    the fields written."""
    missing = object()
    changed = [k for k in sorted(fields) if base.get(k, missing) != document.get(k, missing)]
    if changed:
        kept = dict(base)
        for key in changed:
            if key in document: kept[key] = copy.deepcopy(document[key])
            else: kept.pop(key, None)
        map_runs.write_json(folder.base_file, kept)
    return changed


def keep_run(folder, command, fields, before, after):
    """The save kept in a run of its own: the project before it (before.json, its bytes) and the very file after."""
    run = folder.new_run()
    run.record.update(command=command, fields=list(fields), before=dict(revision=before.document.get('revision'),
                                                                         sha256=before.sha256, state=before.state))
    run.save()
    atomic_files.write_bytes(run.path('before.json'), before.data)
    return run.keep_project(after.document, after.data)


def ours(folder, command, fields, saved):
    """Whether the saved project is the one an earlier run of this command saved, its record left unwritten: the
    newest such run started from a known state, and the project is that state with only the command's fields (and the
    view the page keeps) changed. Gives the run or None."""
    ignore = set(fields) | set(SERVER_KEYS) | {'created', 'view'}
    for path in sorted(folder.runs.glob('*/run.json'), key=lambda p: map_runs.run_order(p.parent.name), reverse=True):
        run = map_runs.Run(folder, path.parent.name).load()
        if run.record.get('command') != command:
            continue
        if not (run.record.get('before') or {}).get('state') or not run.path('before.json').is_file():
            return None
        before = map_runs.read_json(run.path('before.json'))
        same = {k: v for k, v in before.items() if k not in ignore} == {k: v for k, v in saved.document.items() if k not in ignore}
        return run if same else None
    return None


def finish(folder, owner, command, fields, before, after, result, again):
    """The local steps after a settings save (`after`), or after finding the project set already (`after` None): the run,
    map.json's settingsSaved and a generator's base, each on its own. A step that fails is an error of its own and the
    answer partial: the save stands, and `again` (the same command) finishes the steps left. Gives the fields kept in
    the base."""
    failed = []

    def step(name, act):
        try:
            return act()
        except (OSError, ValueError, Stop) as error:
            failed.append(name)
            result.error('not-kept', 'the project is saved (revision %s), but %s failed: %s' % (
                (after or before).document.get('revision'), STEPS[name] % folder.key, getattr(error, 'message', None) or error))
            return None
    saved = after or before
    run = step('run', lambda: keep_run(folder, command, fields, before, after)) if after is not None else None
    if run is not None:
        result.run = run.name
        result.keep(run.path('project.json'), 'the saved project')
    kept = []
    if owner.kind == map_ownership.GENERATOR:
        # (the save is a state of the workspace's own when the project before it was one; the same command again, with
        # the project set already, proves its earlier save by that save's run)
        known = (before.state if after is not None else
                 saved.state or (ours(folder, command, fields, saved) is not None and 'settings'))
        unrecorded = after is not None or saved.state is None
        if known and unrecorded and (owner.record.get('settingsSaved') or {}).get('sha256') != saved.sha256:
            step('record', lambda: folder.write_record(settingsSaved=dict(revision=saved.document.get('revision'),
                                                                           fields=list(fields), sha256=saved.sha256)))
        kept = step('base', lambda: keep_in_base(folder, owner.base, saved.document, fields)) or []
        if kept:
            result.note('kept-for-generate', 'written into maps/%s/base.json too (%s): every later mapmaker generate %s keeps it'
                        % (folder.key, ', '.join(kept), folder.key))
        if not known:
            result.warn('not-generated-state', 'the project was not as the workspace\'s commands left it before this setting: '
                        'mapmaker generate %s keeps it as a change by hand' % folder.key)
    else:
        result.note('working-copy', 'maps/%s is the user\'s project (%s): the setting is in its working copy alone, no base '
                    'is kept for it, and mapmaker put %s --editor sends it on the user\'s word' % (
                        folder.key, '; '.join(owner.why), folder.key))
    result.revision = saved.document.get('revision')
    result.data.update(owner=owner.kind, saved=saved.document.get('revision'), keptInBase=kept)
    if failed:
        result.data['partial'] = dict(saved=saved.document.get('revision'), notDone=failed)
        if 'run' in failed and 'record' in failed:
            result.next = ('No save receipt survived. Preserve this copy and inspect its edits. '
                           'Use mapmaker generate %s --into <new-key> for a separate candidate.' % folder.key)
        else:
            result.next = '%s (the project has it: nothing is saved again, and the steps left are done)' % again
    return kept


STEPS = {'run': 'keeping it in a run of maps/%s', 'record': 'noting it in maps/%s/map.json',
         'base': 'writing it into maps/%s/base.json'}


# ---- the background sound --------------------------------------------------------------------------------------------

def beds():
    """The game's beds the window offers, in its order: [{cue, label, map, maps}] (tools/viewer/background_sounds.json)."""
    import background_sound
    return background_sound.catalogue()


def own_volume(own):
    """The map's own volume: its sound's, else 1 (the game's default for a sound it saves none for)."""
    v = (own or {}).get('volume')
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else 1


def sound_now(record, own):
    """What plays now: (cue, volume), from the project's record and the map's own sound (background_sound_rules.js
    soundNow)."""
    if not record: return own['cue'], own_volume(own)
    v = record.get('volume')
    return record.get('cue'), (v if isinstance(v, (int, float)) and not isinstance(v, bool) else own_volume(own))


def sound_record(cue, volume, own):
    """The project's record for `cue` (None: none) at `volume`, as the window writes it (background_sound_rules.js
    soundRecord): None for the map's own bed at its own volume, else {cue, volume?}, the volume only where it is not the
    map's own, to four places."""
    same = abs(volume - own_volume(own)) < SAME_VOLUME
    if cue == own['cue'] and same: return None
    out = {'cue': cue}
    if not same: out['volume'] = round(volume, 4) + 0
    return out


def choices(own):
    """The window's choices: the map's own bed first, the game's others in the list's order (soundChoices)."""
    rows = beds()
    if own['cue'] is None:
        return [dict(b, own=False) for b in rows]
    label = next((b['label'] for b in rows if b['cue'] == own['cue']), None) or re.sub(r'_?Cue$', '', own['cue'].rsplit('.', 1)[-1])
    return [dict(cue=own['cue'], label='%s (this map\'s)' % label, own=True)] + [dict(b, own=False) for b in rows if b['cue'] != own['cue']]


def choose(own, words):
    """The one choice whose label is `words` (any case), else whose label, cue or map holds every word. Stop when none
    or several match."""
    rows = choices(own)
    text = ' '.join(words).strip()
    exact = [c for c in rows if c['label'].lower() in (text.lower(), '%s (this map\'s)' % text.lower())]
    found = exact or [c for c in rows if game_scene.matches(text, '%s %s %s' % (c['label'], c['cue'], c.get('map') or ''))]
    if len(found) != 1:
        raise Stop(USAGE, ('no background sound matches %r' % text) if not found else
                   '%d background sounds match %r: %s' % (len(found), text, ', '.join(c['label'] for c in found[:12])),
                   next='mapmaker settings sounds lists them')
    return found[0]


def sound_volume(percent):
    """A volume from a percentage, one the window's slider can be set to (0 to 200 in steps of 5)."""
    low, high, step = VOLUME_SLIDER
    v = percent / 100
    if not low <= v <= high or abs(v / step - round(v / step)) > 1e-6:
        raise Stop(USAGE, 'a volume is one the window\'s slider takes: 0 to %d%% in steps of %d%%, not %g%%' % (high * 100, step * 100, percent))
    return round(round(v / step) * step, 4)


def own_sound(scene, document=None):
    """The base map's own background sound ({cue, volume}), or Stop where the page offers none to change."""
    if (scene.exporter or 0) < SOUND_EXPORT or 'backgroundSound' not in scene.s:
        raise Stop(UNAVAILABLE, 'this export of %s says nothing of its background sound (export %s): prepare it again'
                   % (scene.map, scene.exporter), code='old-export', next='mapmaker prepare %s' % scene.map)
    import background_sound
    own = background_sound.editable(scene.s, document or {})
    if not own or not (own.get('cue') or own.get('starter')):
        raise Stop(FAILED, '%s starts no background sound when it loads, so there is none to change (the page offers none)'
                   % scene.map, code='no-sound')
    return own


def set_sound(ws, client, key, words=None, none=False, percent=None, again=None):
    """`mapmaker settings sound`: the background sound set in the saved project as the window sets it. `again`: the
    command line that finishes what a partial answer left."""
    folder = map_runs.MapFolder(ws, key)
    owner = owner_of(folder, 'settings sound')
    map_ownership.require_no_draft(ws, owner.record['id'], key)
    before = Saved(ws, folder, owner)
    current = before.document
    scene = game_scene.scene_of(ws, current)
    own = own_sound(scene, current)
    _, volume = sound_now(current.get('backgroundSound'), own)
    if none:
        cue, label, volume = None, 'None', own_volume(own)
        if percent is not None:
            raise Stop(USAGE, 'None plays nothing: it takes no volume')
    else:
        choice = choose(own, words or [])
        cue, label = choice['cue'], choice['label']
    if percent is not None:
        volume = sound_volume(percent)
    after = sound_record(cue, volume, own)
    result = Result('settings sound', key)
    result.data.update(cue=cue, label=label, volume=volume, record=after, own=dict(cue=own['cue'], volume=own_volume(own)))
    again = again or 'mapmaker settings sound %s %s' % (key, '--none' if none else ' '.join(words or []))
    if after == current.get('backgroundSound'):
        # (nothing to save; what a save left undone here is done now)
        kept = finish(folder, owner, 'settings sound', SOUND_FIELDS, before, None, result, again)
        result.summary = 'The project plays %s at %d%% already: nothing changed%s.' % (
            label, round(volume * 100), '; kept in the base now, so later generations keep it' if kept else '')
        return result
    back = save_field(ws, client, folder, owner, current, 'backgroundSound', after, again)
    kept = finish(folder, owner, 'settings sound', SOUND_FIELDS, before, back, result, again)
    result.summary = 'The background sound: %s%s (the record %s)%s.' % (
        label, '' if cue is None else ' at %d%%' % round(volume * 100), 'left out: the map\'s own' if after is None else after,
        '; kept in the base, so later generations keep it' if kept else '')
    result.next = result.next or 'a Build writes it into the map; mapmaker compile %s' % key
    return result


def save_field(ws, client, folder, owner, current, field, after, again):
    """Save one setting at the revision read and check the persisted copy. None restores the default."""
    body = {k: copy.deepcopy(v) for k, v in current.items() if k not in SERVER_KEYS}
    if after is None: body.pop(field, None)
    else: body[field] = after
    try:
        saved = client.save_project(owner.record['id'], body, current['revision'], require=dict(drafts='none'))
    except EditorError as error:
        if error.conflict:
            raise Stop(CONFLICT, 'the project was saved since it was read (revision %s): not changed' % current['revision'],
                       code='project-moved', next='%s again' % again)
        raise
    back = Saved(ws, folder, owner)
    if back.document.get('revision') != saved.get('revision') or back.document.get(field) != after:
        raise Stop(FAILED, 'the project was saved as revision %s, but its file holds %r at revision %s, not what was saved' % (
            saved.get('revision'), back.document.get(field), back.document.get('revision')), code='not-as-saved',
            next='mapmaker settings show %s, then the same command again' % folder.key)
    return back


def run_rain(args):
    """Match the editor's opt-in setting without changing the map's sound, light or fog."""
    ws = workspace.current(args)
    folder = map_runs.MapFolder(ws, args.key)
    owner = owner_of(folder, 'settings rain')
    map_ownership.require_no_draft(ws, owner.record['id'], args.key)
    before = Saved(ws, folder, owner)
    if 'blankBase' not in before.document:
        raise Stop(USAGE, 'Continuous rain is available only for New maps.', code='rain-source')
    again = f'mapmaker settings rain {args.key} {args.mode}'
    value = True if args.mode == 'on' else None
    back = None
    if before.document.get('rain') is not value:
        with workspace_server.session(ws) as client:
            back = save_field(ws, client, folder, owner, before.document, 'rain', value, again)
    result = Result('settings rain', args.key)
    result.data.update(rain=bool(value), changed=back is not None)
    finish(folder, owner, 'settings rain', ('rain',), before, back, result, again)
    result.summary = f'Continuous rain is {args.mode}. Build to apply rain, thunder and lightning flashes in the game.'
    result.next = result.next or f'mapmaker compile {args.key}'
    return result


# ---- what the project sets -------------------------------------------------------------------------------------------

def saved_project(ws, project_id):
    """The saved project as the workspace's projects folder holds it (no server needed to read it)."""
    import projects
    try:
        return projects.ProjectStore(ws.projects).load(project_id)
    except projects.ProjectError as error:
        raise Stop(UNAVAILABLE, 'the workspace has no saved project %s (%s)' % (project_id, error.message), code='no-project')


def settings_of(document, scene):
    """What the saved project sets, each part with the base map's own beside it where the export has it: {time,
    atmosphere, rain on New maps, sound, missions, landingZones, spawnRules, lwrMapInfo}."""
    import sun_curve
    out = {}
    sun, light = document.get('sun'), sun_curve.sun_light(scene.s)
    own_light = dict(rotation=light.get('rotation'), color=[round(c * 255) for c in (light.get('color') or [])[:3]],
                     brightness=light.get('brightness')) if light else None
    if sun and not sun_curve.problem(sun):
        curve = sun_curve.load()
        out['time'] = dict(set=True, clock=clock(sun['time']), time=sun['time'], heading=sun['heading'], timeOfDay=sun['timeOfDay'],
                           game=sun_curve.game_time(sun, curve), up=sun_curve.light_up(curve, sun['time']), light=sun['light'],
                           sky=sun.get('sky'), dome=sun.get('dome'), custom=sun.get('custom'), own=own_light)
    else:
        out['time'] = dict(set=False, record=sun, own=own_light)
    world = ((scene.s.get('atmosphere') or {}).get('world')) or {}
    changed = []
    for section, members in sorted((document.get('atmosphere') or {}).items()):
        for name, value in sorted(members.items()):
            changed.append(dict(member='%s.%s' % (section, name), value=value, own=(world.get(section) or {}).get(name)))
    out['atmosphere'] = dict(members=changed, hour=hour_members(document))
    import atmosphere
    if atmosphere.zero_falloff(scene.s, (document.get('atmosphere') or {}).get('fog') or {}):
        out['atmosphere']['zeroFalloff'] = True
    if 'blankBase' in document:
        out['rain'] = document.get('rain') is True
    import background_sound
    own = background_sound.editable(scene.s, document)
    record = document.get('backgroundSound')
    if own and (own.get('cue') or own.get('starter')):
        cue, volume = sound_now(record, own)
        out['sound'] = dict(set=record is not None, cue=cue, volume=volume, label=label_of(cue),
                            own=dict(cue=own['cue'], volume=own_volume(own), label=label_of(own['cue'])))
    else:
        out['sound'] = dict(set=record is not None, record=record, own=None)
    missions = scene.s.get('missions') or []
    asked = document.get('missions')
    out['missions'] = dict(set=asked is not None, missions=[mission_words(m, missions) for m in asked] if asked else None,
                           own=[m.get('label') or m.get('type') for m in missions])
    zones = document.get('landingZones')
    out['landingZones'] = dict(set=zones is not None, zones=[dict(id=z.get('id'), kind=z.get('kind'), direction=z.get('direction'),
                                                                 location=z.get('location')) for z in zones or []],
                               own=len(scene.s.get('landings') or []))
    out['spawnRules'] = dict(set=document.get('spawnRules') is not None, rules=document.get('spawnRules'))
    out['lwrMapInfo'] = dict(set=bool(document.get('lwrMapInfo')), info=document.get('lwrMapInfo'))
    return out


def label_of(cue):
    if cue is None: return 'None'
    import background_sound
    return background_sound.words(cue)


def mission_words(entry, missions):
    if isinstance(entry, dict) and isinstance(entry.get('record'), int) and 0 <= entry['record'] < len(missions):
        m = missions[entry['record']]
        return m.get('label') or m.get('type')
    if isinstance(entry, dict) and entry.get('kind'):
        return entry['kind'] + (' (%s)' % entry['ship'] if entry.get('ship') else '')
    return str(entry)


def settings_lines(s):
    t = s['time']
    if t['set']:
        light = t['light']
        lines = ['Time of day: %s, heading %.1f degrees; the %s is up; in the game: %s%s; light %s at %g' % (
            t['clock'], t['heading'], t['up'], t['game'], ' (follows the light)' if t['timeOfDay'] == 'auto' else ' (set)',
            tuple(light['color']), light['brightness']) + (' (set by hand: %s)' % ', '.join(t['custom']) if t.get('custom') else '')]
        lines.append('  the sky: %s' % sky_words(dict(dome=t.get('dome'))))
    else:
        lines = ['Time of day: the map\'s own' + (' (a record the page can\'t read is kept: %s)' % t['record'] if t.get('record') else '')]
    if t.get('own'):
        lines.append('  the map\'s own light: colour %s at %g, rotation %s' % (tuple(t['own']['color']), t['own']['brightness'], t['own']['rotation']))
    a = s['atmosphere']
    lines.append('Fog and colour: %s' % ('the map\'s own' if not a['members'] else '%d member(s) changed' % len(a['members'])))
    for m in a['members']:
        lines.append('  %s: %s (the map\'s own: %s)%s' % (m['member'], m['value'], m['own'],
                                                          ', the hour\'s' if m['member'] in a['hour']['time'] else ''))
    if 'rain' in s:
        lines.append('Continuous rain is %s (experimental, game only).' % (
            'on with rain audio, thunder and lightning flashes' if s['rain'] else 'off'))
    snd = s['sound']
    if snd.get('own'):
        lines.append('Background sound: %s%s%s' % (snd['label'], '' if snd['cue'] is None else ' at %d%%' % round(snd['volume'] * 100),
                                                   '' if snd['set'] else ' (the map\'s own)'))
        if snd['set'] and snd['own']['cue'] is not None:
            lines.append('  the map\'s own: %s at %d%%' % (snd['own']['label'], round(snd['own']['volume'] * 100)))
    else:
        lines.append('Background sound: the map starts none%s' % (' (the project names %s)' % snd['record'] if snd['record'] else ''))
    m = s['missions']
    lines.append('Missions: %s (the map\'s own: %s)' % (', '.join(m['missions']) if m['set'] else 'every mission of the map',
                                                       ', '.join(m['own']) or 'none'))
    z = s['landingZones']
    lines.append('Landing zones: %s (the map has %d landing(s) of its own)' % (
        '; '.join('%s %s %s at (%s)' % (q['id'], q['kind'], q['direction'], ', '.join('%.0f' % v for v in q['location'] or []))
                  for q in z['zones']) if z['set'] else 'the map\'s own', z['own']))
    r = s['spawnRules']
    lines.append('Spawn rule: %s' % ('scripted drop-ins land where placed' if (r['rules'] or {}).get('dropIns') == 'placed'
                                     else r['rules'] if r['set'] else 'the map\'s own (Long War moves scripted drop-ins)'))
    i = s['lwrMapInfo']
    lines.append('Long War Rebalance map info: %s' % (', '.join('%s %s' % kv for kv in sorted(i['info'].items())) if i['set'] else 'nothing told'))
    return lines


# ---- commands --------------------------------------------------------------------------------------------------------

def at_time(document, asked, heading=None, time_of_day=None, sky=None):
    """Whether the saved project is at the time asked already (within a minute), with the heading, the game's time of
    day and the sky asked where they are (a sky asked by words of a dome's label is for the page to find: not known
    here, so not at it)."""
    sun = document.get('sun')
    if not isinstance(sun, dict) or not isinstance(sun.get('time'), (int, float)):
        return False
    off = abs(sun['time'] * 60 - asked)
    if min(off, 1440 - off) > 1:
        return False
    if heading is not None and (not isinstance(sun.get('heading'), (int, float)) or abs(wrap180(sun['heading'] - heading)) > 0.5):
        return False
    if sky is not None and sky_choice(sun) != str(sky).strip().lower():
        return False
    return time_of_day is None or sun.get('timeOfDay') == time_of_day


def run_time(args):
    ws = workspace.current(args)
    hours = parse_hours(args.hours)
    heading = None if args.heading is None else args.heading % 360
    folder = map_runs.MapFolder(ws, args.key)
    owner = owner_of(folder, 'settings time')
    map_ownership.require_no_draft(ws, owner.record['id'], args.key)
    record = owner.record
    asked = int(round(hours * 60)) % 1440
    result = Result('settings time', args.key)
    sky = None if args.sky is None else ' '.join(str(args.sky).split())
    again = 'mapmaker settings time %s %s%s%s%s' % (args.key, args.hours, '' if args.heading is None else ' --heading %g' % args.heading,
                                                   '' if args.time_of_day is None else ' --time-of-day %s' % args.time_of_day,
                                                   '' if sky is None else ' --sky %s' % (sky if ' ' not in sky else '"%s"' % sky))
    before = Saved(ws, folder, owner)
    if at_time(before.document, asked, heading, args.time_of_day, sky):
        # (nothing for the page to do; what a save left undone here is done now)
        time_findings(result, before.document, asked, heading, args.time_of_day, None if sky is None else sky.lower())
        kept = finish(folder, owner, 'settings time', TIME_FIELDS, before, None, result, again)
        result.data.update(asked=clock(hours), gameTime=game_time(before.document.get('sun')), sun=before.document.get('sun'),
                           atmosphere=before.document.get('atmosphere'))
        result.summary = 'The project is at %s already: nothing changed%s.' % (
            clock(hours), '; kept in the base now, so later generations keep it' if kept else '')
        return result
    with workspace_server.session(ws, timeout=600) as client:
        with PageSession(client) as page:
            shown = set_time(page, record['map'], record['id'], hours, heading, args.time_of_day, sky)
    after = Saved(ws, folder, owner)
    if after.document.get('revision') != shown['revision']:
        raise Stop(CONFLICT, 'the page saved revision %s, but the project\'s file is at revision %s: saved again since'
                   % (shown['revision'], after.document.get('revision')), code='moved-after-save',
                   next='mapmaker settings show %s, then the same command again' % args.key)
    if shown['before'] != before.document.get('revision'):
        # (the page saved over another revision than the one read: what that one was is not known here)
        result.warn('opened-other', 'the page opened revision %s, not the %s read before it' % (shown['before'], before.document.get('revision')))
        before.state = None
    time_findings(result, after.document, asked, heading, args.time_of_day, shown.get('sky'))
    kept = finish(folder, owner, 'settings time', TIME_FIELDS, before, after, result, again)
    game = game_time(after.document.get('sun'))
    result.data.update(asked=clock(hours), words=shown['words'], light=shown['light'], hour=shown['hour'], gameTime=game,
                       sun=after.document.get('sun'), atmosphere=after.document.get('atmosphere'))
    result.summary = 'The page shows "%s" (%s); in the game: %s. %s%s' % (
        shown['words'], shown['light'], game, shown['hour'],
        ' Kept in the base too (%s), so later generations keep it.' % ', '.join(kept) if kept else '')
    result.next = result.next or 'mapmaker settings show %s; a full build bakes the light of that hour' % args.key
    return result


def run_show(args):
    import identity_settings
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    document = saved_project(ws, folder.record()['id'])
    scene = game_scene.scene_of(ws, document)
    s = settings_of(document, scene)
    result = Result('settings show', args.key)
    result.revision = document.get('revision')
    result.data.update(s)
    if s['atmosphere'].get('zeroFalloff'):
        import atmosphere
        result.warn('fog-zero-falloff', atmosphere.ZERO_FALLOFF)
    identity_settings.show(result, ws, document)
    result.summary = '\n'.join(settings_lines(s))
    return result


def run_sound(args):
    if args.none == bool(args.words):
        raise Stop(USAGE, 'name a background sound (words of its label), or --none: one of the two')
    ws = workspace.current(args)
    again = 'mapmaker settings sound %s %s%s' % (args.key, '--none' if args.none else ' '.join(args.words),
                                                '' if args.volume is None else ' --volume %g' % args.volume)
    with workspace_server.session(ws) as client:
        return set_sound(ws, client, args.key, args.words, args.none, args.volume, again=again)


def run_sounds(args):
    rows = [b for b in beds() if not args.words or game_scene.matches(' '.join(args.words), '%s %s %s' % (b['label'], b['cue'], b['map']))]
    result = Result('settings sounds', ' '.join(args.words) or None)
    result.data['sounds'] = [dict(label=b['label'], cue=b['cue'], map=b['map'], maps=b.get('maps')) for b in rows]
    result.summary = '\n'.join('%-26s %-56s played by %2d map(s), as on %s' % (b['label'][:26], b['cue'][:56], b.get('maps') or 0, b['map'])
                               for b in rows) or 'No background sound matches.'
    result.next = 'mapmaker settings sound <key> <label>: a map can also keep its own, or play none (--none)'
    return result


def add_commands(commands):
    import identity_settings
    commands.group('settings', 'Map identity, time of day, rain, background sound and the saved project settings')
    identity_settings.add_command(commands)
    p = commands.leaf('rain', run_rain, 'Turn continuous rain on or off for a New map (experimental, game only)',
                      group='settings', description='Save the New map rain setting. Quick and baked builds use the '
                      'intro storm with rain audio, thunder and intermittent lightning flashes. The chosen background '
                      'sound plays separately. The editor has no storm preview. Use settings show to read the saved choice.')
    p.add_argument('key', help='the map key')
    p.add_argument('mode', choices=('on', 'off'))
    p = commands.leaf('time', run_time, 'Set the time of day with the page\'s own Sun, moon and sky controls, and save',
                      group='settings', description='Open the project headless, drag the Map settings window\'s time bar to the hour '
                      '(then its arrow keys, five minutes a press): the sun or moon, the sky light and the fog and colour of that '
                      'hour, from the curve of the game\'s own maps. --heading turns the dial (the side the light stands at its '
                      'highest; 0 is the map\'s +x, 90 its +y), --time-of-day picks More\'s "In the game" choice, --sky the Sky '
                      'row\'s (the dome behind the map: own, follow, or words of one of the game\'s skies). The page saves, '
                      'and the saved time is read back, held to what was asked and kept in a run. On a map mapmaker new made, '
                      'what it set is written into the map\'s base.json too, so every later generate keeps it; a project of '
                      'the user\'s (fetched or published) takes it in its working copy alone. A project at that time already '
                      'is left as it is (a step an earlier run left undone is done). An answer that says partial saved the '
                      'project: the same command again finishes it.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('hours', help='the time of day: hours as 19.5, or 19:30')
    p.add_argument('--heading', type=float, metavar='<degrees>', help='the dial: the side the light stands at its highest')
    p.add_argument('--time-of-day', choices=('auto', 'day', 'night'), help='the game\'s time of day for the map: auto follows the '
                   'light (night while the moon is up); day or night whatever the light')
    p.add_argument('--sky', metavar='own|follow|<words>', help='the Sky row: own (the map\'s own dome), follow (the dome the hour '
                   'picks, kept following as the time moves) or words of one of the game\'s skies, its label or map (the '
                   'Build brings that dome in place of the map\'s own)')
    p = commands.leaf('show', run_show, 'Say what the saved project sets, beside the base map\'s own',
                      group='settings', description='Read the saved project and say its time of day, fog and colour, rain, background sound, '
                      'identity, missions, landing zones, spawn rule and Long War Rebalance map info, with the base map\'s own values beside '
                      'them where its export has them. Enabled height fog at zero falloff raises fog-zero-falloff, '
                      'including when the map supplies the value.')
    p.add_argument('key', help='the map\'s key')
    p = commands.leaf('sound', run_sound, 'Choose the map\'s background sound from the editor\'s list, as the Map settings window does',
                      group='settings', description='Set the map\'s background sound bed, the sound its script starts as the level '
                      'loads, to one of the game\'s beds the editor offers (mapmaker settings sounds), the map\'s own, or none, '
                      'and save it with the revision the project was read at. New maps start silent. Choose a bed to '
                      'add it or --none to restore silence. Other maps require an existing background sound. '
                      'The record is the one the Map settings window '
                      'writes for that choice and volume; the save is read back and kept in a run. On a map mapmaker new '
                      'made it is written into the map\'s base.json too, so every later generate keeps it; a project of the '
                      'user\'s (fetched or published) takes it in its working copy alone. An answer that says partial saved '
                      'the project: the same command again finishes it.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('words', nargs='*', help='the bed\'s label (or words of its label, cue or map), as settings sounds lists them')
    p.add_argument('--none', action='store_true', help='play no background sound')
    p.add_argument('--volume', type=float, metavar='<percent>', help='its volume, as the window\'s slider: 0 to 200 in steps of 5 '
                   '(default: the volume it plays at now)')
    p = commands.leaf('sounds', run_sounds, 'List the game\'s background sounds the editor offers',
                      group='settings', description='List the background sound beds the Map settings window offers: each one\'s label, '
                      'its cue, how many of the game\'s maps play it and one that does.')
    p.add_argument('words', nargs='*', help='words the label, cue or map must all hold (any case)')
