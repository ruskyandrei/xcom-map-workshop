"""Whose a map of the workspace is, and whether its saved project is still a state this workspace's own commands left:
the one rule `mapmaker generate`, `mapmaker new --replace` and the settings commands share before they change a map.

The map's folder (map_runs.py) says it, and nothing else is asked:

    generator  made by `mapmaker new` here and never fetched, published or sent: its base.json is its own project's
               cleared base. A generation may save over the project while the project is a known state
               (`saved_state`), and a setting is kept in the base for the next generation
    user       the user's project too: map.json has a working `copy` put there from a baseline, a `publishing` under
               way or cut short, or the `editor` it came from, or maps/<key>/published/ holds a baseline or a
               transfer's record (a pending one among them). Any one is enough, so a folder an older map maker wrote,
               with only one of them, reads the same. Only the editing flow changes it (fetch, patch, diff, put): a
               generation would lay the generator's map over the user's edits
    unknown    the records are missing or disagree (no base and no sign of the editor, a base of another project, a
               record that can't be read): nothing is taken to be safe to overwrite, and the command stops, saying how
               to look at the map without changing it

A saved project is a known state when its file's bytes hash as the last generation left them (map.json's
`generated.sha256`; an older record without it, as that generation's run kept them), as the last settings save of a
known state left them (`settingsSaved.sha256`), or when it is the cleared base `new` saved, untouched. Revisions are
never compared for this: a file put in place from another store can carry the same revision as a save of this one.
"""
import paths
paths.use('viewer')
from projects import ProjectError, ProjectStore  # noqa: E402

from command_results import CONFLICT, UNAVAILABLE, Stop
from editor_client import MAIN
import map_runs

GENERATOR, USER, UNKNOWN = 'generator', 'user', 'unknown'
FILE_KEYS = ('file',)       # what a read of a project through the server may carry that its file does not


class Owner:
    """What a map's folder says of whose it is: `kind` (GENERATOR, USER or UNKNOWN), `why` (the records that say
    so, in words), `record` (map.json, or None when it can't be read) and `base` (base.json when it is the cleared base
    of map.json's project, else None)."""

    def __init__(self, kind, why, record=None, base=None):
        self.kind, self.why, self.record, self.base = kind, list(why), record, base

    def as_dict(self):
        return dict(kind=self.kind, why=self.why)


def classify(folder):
    """The map's Owner, read from its folder alone. Stop (unavailable) when the workspace has no such map."""
    if not folder.exists():
        folder.record()         # (the Stop that names the maps the workspace has)
    try:
        record = map_runs.read_json(folder.record_file)
    except (OSError, ValueError) as error:
        return Owner(UNKNOWN, ['maps/%s/map.json can\'t be read (%s)' % (folder.key, error)])
    if not isinstance(record, dict):
        return Owner(UNKNOWN, ['maps/%s/map.json holds no map record' % folder.key])
    base, base_why = _base_of(folder, record)
    marks = []
    if record.get('copy'):
        marks.append('map.json has a working copy put there from the user\'s editor (copy)')
    if record.get('publishing'):
        marks.append('a publish to the user\'s editor is under way or was cut short (publishing)')
    if record.get('editor'):
        marks.append('map.json names the user\'s editor it came from or went to (editor)')
    if _published(folder):
        marks.append('maps/%s/published holds the editor\'s baseline or a transfer\'s record' % folder.key)
    if marks:
        return Owner(USER, marks, record, base)
    if base is None:
        return Owner(UNKNOWN, [base_why + ', and nothing says the project came from the user\'s editor'], record)
    return Owner(GENERATOR, ['made by mapmaker new here (maps/%s/base.json is project %s\'s cleared base), never fetched, '
                             'published or sent' % (folder.key, record.get('id'))], record, base)


NOTHING_MADE = ('not-made', 'refused')      # how a transfer of which the editor holds nothing ended


def _published(folder):
    """Whether maps/<key>/published says the project is, or may be, in the user's editor. Only a folder that holds
    nothing but transfers that each ended with nothing made there says it is not: a publish the editor refused
    leaves the map the generator's. An empty folder, a record that can't be read and anything else count as the
    user's: an absent or torn record is never taken as leave to overwrite."""
    home = folder.published
    if not home.exists():
        return False
    try:
        entries = sorted(home.iterdir())
        if [e.name for e in entries] != ['transfers']:
            return True
        transfers = sorted(entries[0].iterdir())
        return not transfers or any(map_runs.read_json(t / 'outcome.json').get('outcome') not in NOTHING_MADE for t in transfers)
    except (OSError, ValueError, AttributeError):
        return True


def _base_of(folder, record):
    """(base.json when it is the cleared base of the record's project, else None; why not, in words)."""
    if not folder.base_file.is_file():
        return None, 'maps/%s has no cleared base (base.json)' % folder.key
    try:
        base = map_runs.read_json(folder.base_file)
    except (OSError, ValueError) as error:
        return None, 'maps/%s/base.json can\'t be read (%s)' % (folder.key, error)
    if not isinstance(base, dict) or base.get('id') != record.get('id'):
        return None, 'maps/%s/base.json is the base of project %s, not of %s, which map.json names' % (
            folder.key, base.get('id') if isinstance(base, dict) else '(none)', record.get('id'))
    return base, None


# ---- the refusals ------------------------------------------------------------------------------------------------------

def editing_flow(key, record):
    """The way a project of the user's is changed: fetched again, patched, read whole, put back on their word."""
    record = record or {}
    url = record.get('editor')
    url = url.get('url') if isinstance(url, dict) else url
    editor = '--editor' if not url or url == MAIN else '--editor %s' % url
    # (a map tied to an editor is fetched by its key, which takes the project's id and the editor from its records;
    # one whose records name no editor, an older folder, is fetched by the id map.json names)
    fetch = ('mapmaker fetch --from-key %s %s' % (key, editor) if url else
             'mapmaker fetch %s --editor --key %s' % (record.get('id') or '<project id>', key))
    return ('the editing flow: %s (the editor\'s newest save as the baseline), change the copy with mapmaker patch ... '
            '%s, read mapmaker diff %s@baseline %s, then mapmaker put %s %s on the user\'s word'
            % (fetch, key, key, key, key, editor))


def read_only(key):
    """How to look at a map whose records disagree, changing nothing."""
    return ('look without changing anything: mapmaker runs %s, mapmaker settings show %s, and maps/%s/map.json; then '
            'start a map of its own under another key (mapmaker new ... --key <another key>), or fetch the user\'s '
            'project under another key' % (key, key, key))


def refusal(owner, folder, command):
    """The conflict a command that would change a map meets on one it may not change (a map of the user's, or one
    whose records disagree): nothing was run and nothing changed."""
    if owner.kind == USER:
        return Stop(CONFLICT, 'maps/%s is the user\'s project too (%s): %s would put the map\'s generated state in place '
                    'of their saved work, so nothing was run or changed' % (folder.key, '; '.join(owner.why), command),
                    next=editing_flow(folder.key, owner.record), code='user-project', owner=owner.as_dict())
    return Stop(CONFLICT, 'maps/%s can\'t be told apart as a generated map or the user\'s (%s): %s changes nothing on such '
                'a map' % (folder.key, '; '.join(owner.why), command), next=read_only(folder.key), code='owner-unknown',
                owner=owner.as_dict())


def expect(folder, command, kinds=(GENERATOR,)):
    """The map's Owner when it is of one of `kinds`; else the refusal, raised."""
    owner = classify(folder)
    if owner.kind not in kinds:
        raise refusal(owner, folder, command)
    return owner


# ---- the saved project: a state this workspace's commands left, or changed by hand -------------------------------------

def saved_file(ws, project_id):
    """The workspace's saved project, read whole from its file under the store's lock: (document, bytes, SHA-256). Stop
    (conflict) when the workspace's store no longer has it."""
    try:
        document, data, digest, _ = ProjectStore(ws.projects).capture(project_id)
    except ProjectError as error:
        if error.status == 404:
            raise Stop(CONFLICT, 'the workspace\'s server no longer has the project %s of this map' % project_id, code='no-project')
        raise Stop(CONFLICT, 'the workspace\'s copy of %s can\'t be read: %s' % (project_id, error.message), code='project-unreadable')
    return document, data, digest


def draft(ws, project_id):
    """The newest unsaved draft the workspace's page keeps of the project ({owner, savedAt, baseRevision}), or None."""
    try:
        kept = ProjectStore(ws.projects).recovery(project_id)
    except ProjectError:
        return None
    if not kept: return None
    return dict(owner=kept.get('owner'), savedAt=kept.get('savedAt'), baseRevision=kept.get('baseRevision'))


def require_no_draft(ws, project_id, key):
    """Check before editing or replacing a working copy, including edits made by the page."""
    kept = draft(ws, project_id)
    if kept:
        raise Stop(CONFLICT, "The workspace page has unsaved changes from %s. Nothing was changed." % kept.get('savedAt'),
                   code='draft', next='save or discard the draft in the workspace page (mapmaker open %s), then retry' % key)


def saved_state(folder, owner, document, digest):
    """Which known state the saved project is (its document and its file's SHA-256): 'generation', 'settings' or
    'base', or None when it is none of them (changed by hand, or put there from elsewhere)."""
    record, base = owner.record or {}, owner.base
    last = record.get('generated') or {}
    settings = record.get('settingsSaved') or {}
    if last.get('sha256') and last['sha256'] == digest:
        return 'generation'
    if settings.get('sha256') and settings['sha256'] == digest:
        return 'settings'
    generated = _generation_file(folder, last)
    if not last.get('sha256') and generated is not None and generated[1] == digest:
        return 'generation'         # (a record from before the hash was kept: its run kept it)
    if base is not None and _same(document, base):
        return 'base'
    if settings and not settings.get('sha256') and _settings_only(document, base, generated, settings):
        return 'settings'
    return None


def _same(a, b):
    strip = lambda d: {k: v for k, v in d.items() if k not in FILE_KEYS}     # noqa: E731
    return strip(a) == strip(b)


def _generation_file(folder, last):
    """(the project the last generation's run kept, its file's SHA-256) of a generation recorded before map.json kept
    the hash, or None."""
    if not last.get('run'):
        return None
    run = map_runs.Run(folder, last['run'])
    if not run.file.is_file():
        return None
    try:
        run.load()
        project = run.record.get('project') or {}
        if project.get('revision') != last.get('revision') or not project.get('sha256'):
            return None
        return run.project(), project['sha256']
    except (OSError, ValueError, Stop):
        return None


def _settings_only(document, base, generated, settings):
    """Whether a settings save recorded before its hash was kept left the project as it is: at that revision, its
    pieces and what names them as the last generation saved them (or the base, before any), and each setting either
    the generation's or the one the base keeps (where every settings command wrote what it set)."""
    import map_settings
    if base is None or document.get('revision') != settings.get('revision'):
        return False
    before = generated[0] if generated is not None else base
    missing = object()
    for key in (set(document) | set(before) | set(base)) - set(map_settings.SERVER_KEYS) - {'created', 'view'}:
        now = document.get(key, missing)
        if key in map_settings.NOT_SETTINGS:
            if now != before.get(key, missing): return False
        elif now != before.get(key, missing) and now != base.get(key, missing):
            return False
    return True


def unavailable_base(folder, why):
    """The stop for a map whose cleared base is missing where it is needed."""
    return Stop(UNAVAILABLE, why, next=read_only(folder.key), code='no-base')
