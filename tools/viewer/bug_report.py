"""Save a bug report (editor log plan, section 5): one zip of what a report of a problem with the editor needs, made
when the user asks and written to `Documents\\XCOM Map Workshop\\bug reports` (`default_folder`), never sent anywhere.

It holds the user's words on what happened, the editor log of this session and the one before (editor_log.py), the
settings with the Game install and checks results (settings.doctor), the open project as saved with its unsaved
state (its newest draft), and its last build's files (builds.py `report_files`: the build window's Save a bug report
opens the same window). Every text in it goes through the folder scrubber.

The zip stays under REPORT_MAX bytes, small enough to attach on Discord without Nitro: this session's log takes up to
LOG_SHARE of it (a longer one keeps its first line, the session's, and its newest part), the project and the build's
files what fits, the smallest first, and the session before what is left. What was left out or cut is named in
report.json and in the answer.

A project that places the user's models (asset_report.py) adds project/assets.json with its project: each model's id,
revisions, digest, sizes, triangles, slots and collision mode as the library holds it and as the last Build took it,
and no file's name. The library's files of those models are offered as a part of their own, `originals`, off unless
ticked; each is taken whole or left out (and named in leftOut), never cut.

  GET  /bug-report.json[?project=<id>]   the parts the window offers: {parts: [{key, available, bytes, name}], folder}
  POST /bug-report {words, parts, project}
                                         the zip made: {zip, files, leftOut, trimmed}
  POST /bug-report/reveal {path}         the zip shown in Explorer (selected, never run); only the reports folder's
"""
from datetime import datetime
import json
from pathlib import Path
import re
import time
import zipfile
import zlib

import atomic_files
import folder_scrub
from projects import ProjectError

REPORT_MAX = 9_500_000
LOG_SHARE = 0.6
LEAST_LOG = 64 << 10          # the session before is left out when less than this is left for it
WORDS_MAX = 20000
PARTS = ('log', 'previous', 'setup', 'project', 'build')
OFFERED = ('originals',)       # (offered only where there are some, and off unless ticked: asset_report.py)

README = """XCOM Map Workshop bug report

Made {made} by XCOM Map Workshop {version}. Attach this zip to your bug report.

What it holds:
  what-happened.txt   what you wrote in the Save a bug report window
  logs/               the editor's log: what was done in the editor, what went wrong and how long things took, one
                      file per start of the editor (a long one keeps its first line and its newest part)
  setup.json          the editor's settings and the Game install and checks results
  project/            the open project as saved, and its unsaved changes (draft.json) if it had any
  build/              the project's last build: its project, manifest, logs and what it printed
  project/assets.json the models the project places: ids, revisions, digests, sizes, slots, collision (no file names)
  assets/             the files of those models as your library keeps them, if you ticked them
  report.json         what is in the zip, and what was left out to keep it small

The editor replaces local folder paths in its diagnostics with placeholders such as <projects> and <game>.
Paths in the text you enter are kept. If you include original model files and their sources, the report copies
those files unchanged, including any embedded metadata. The log also names your browser, graphics card and
Windows version, the maps and projects you opened and what you did with them. The editor only writes this ZIP
on your computer.
"""


def default_folder():
    """Where the reports go: beside the settings file (Documents\\XCOM Map Workshop\\bug reports)."""
    from settings import settings_path
    return settings_path().parent / 'bug reports'


def packed(data):
    """About what `data` takes in the zip (deflated as zipfile does)."""
    return len(zlib.compress(data, 6)) + 100


def tail_to_fit(data, budget):
    """A log's bytes cut to about `budget` packed bytes: its first line (the session's) and its newest lines.
    (bytes, cut: whether lines were left out)."""
    if packed(data) <= budget: return data, False
    first, _, rest = data.partition(b'\n')
    ratio = packed(data) / max(len(data), 1)
    keep = int(budget / ratio * 0.95)
    while keep > 0:
        tail = rest[-keep:]
        tail = tail[tail.find(b'\n') + 1:] if b'\n' in tail else b''
        out = first + b'\n' + tail
        if packed(out) <= budget: return out, True
        keep = int(keep * 0.85)
    return first + b'\n', True


class BugReports:
    """The reports' maker. `log`: the server's editor log (its sessions' files, its scrubber); `projects` and
    `builds`: the stores the project and its build's files come from; `settings()`: the settings as now;
    `roots()`: the folders written as placeholders; `doctor(settings)`: the setup's checks; `reveal_with`: Explorer
    (tests stub it)."""

    def __init__(self, folder, *, log=None, projects=None, builds=None, settings=None, roots=None, doctor=None,
                 reveal_with=None, clock=time.time, assets=None):
        self.assets = assets            # (the assets folder, a getter; None: the builds' own)
        self.folder = Path(folder)
        self.log, self.projects, self.builds = log, projects, builds
        self.settings, self.roots, self.doctor = settings, roots or (lambda: {}), doctor
        self.reveal_with, self.clock = reveal_with, clock

    def sessions(self):
        """This session's log file and the one before (either None)."""
        files = self.log.sessions() if self.log is not None else []
        return (files[0] if files else None), (files[1] if len(files) > 1 else None)

    def build_files(self, project_id):
        """The project's last build's files for the report (builds.py report_files), or None when it has none."""
        if not project_id or self.builds is None: return None
        try: return self.builds.report_files(project_id)
        except ProjectError: return None

    def project_name(self, project_id):
        if not project_id or self.projects is None: return None
        try: return self.projects.load(project_id).get('name')
        except ProjectError: return None

    def parts(self, project_id=None):
        """What the window offers, each with whether it can be had, about how large it is and its name."""
        size = lambda p: p.stat().st_size if p is not None and p.is_file() else 0      # noqa: E731
        current, before = self.sessions()
        name = self.project_name(project_id)
        build = self.build_files(project_id) if name else None
        build_size = sum(size(p) for p, _ in build['files']) if build else 0
        project_size = 0
        if name:
            try: project_size = size(self.projects.path(project_id))
            except ProjectError: pass
        offered = [dict(key='log', available=current is not None, bytes=size(current), name=current.name if current else None),
                   dict(key='previous', available=before is not None, bytes=size(before), name=before.name if before else None),
                   dict(key='setup', available=True, bytes=None, name=None),
                   dict(key='project', available=bool(name), bytes=project_size, name=name),
                   dict(key='build', available=bool(build), bytes=build_size, name=(build or {}).get('variant'))]
        # (the original files of the models it places, named with their sizes, off unless ticked)
        originals = self.originals(project_id) if name else []
        if originals:
            offered.append(dict(key='originals', available=True, checked=False, bytes=sum(b for _, _, b, _ in originals),
                                name=None, files=[dict(name=shown, bytes=b) for _, _, b, shown in originals]))
        return dict(folder=str(self.folder), parts=offered)

    # ---- the user's assets the project uses (asset_report.py)
    def asset_store(self):
        root = self.assets() if self.assets else getattr(self.builds, 'assets', None)
        if not root or not Path(root).is_dir(): return None
        from asset_store import AssetStore
        return AssetStore(root)

    def documents(self, project_id):
        """The project as saved and its unsaved state."""
        out = []
        try: out.append(self.projects.load(project_id))
        except (ProjectError, OSError, ValueError, AttributeError): return out
        try: draft = self.projects.recovery(project_id)
        except (ProjectError, OSError, ValueError, AttributeError): draft = None
        if isinstance(draft, dict) and isinstance(draft.get('document'), dict): out.append(draft['document'])
        return out

    def originals(self, project_id):
        """[(name in the zip, path, bytes, the name the window shows)] of the placed models' files."""
        import asset_report
        store = self.asset_store()
        rows = asset_report.originals(self.documents(project_id), store) if project_id and self.projects is not None else []
        return [(arc, path, b, '%s: %s' % (arc.split('/')[1], path.relative_to(store.place('model', arc.split('/')[1])).as_posix()))
                for arc, path, b in rows]

    def asset_summary(self, project_id, text):
        """project/assets.json's entry, or None where the project places no model."""
        import asset_report
        manifest = None
        build = self.build_files(project_id)
        for path, arc in (build or {}).get('files', []):
            if arc == 'package/manifest.json':
                try: manifest = json.loads(self.read(path).decode('utf-8'))
                except ValueError: manifest = None
        try:
            value = asset_report.summary(self.documents(project_id), self.asset_store(), manifest,
                                         getattr(self.builds, 'cache', None))
        except (ProjectError, OSError, ValueError) as error:
            value = dict(schema=asset_report.SCHEMA, error=f'{type(error).__name__}: {error}')
        return None if value is None else ('project/assets.json', text(json.dumps(value, indent=1).encode('utf-8')))

    def make(self, request):
        """The zip, from {words, parts: [keys], project}: {zip, files, leftOut, trimmed}."""
        if not isinstance(request, dict): raise ProjectError(400, 'Send {words, parts, project}.')
        words = request.get('words') or ''
        if not isinstance(words, str): raise ProjectError(400, 'The words are text.')
        asked = request.get('parts')
        if not isinstance(asked, list) or any(p not in PARTS + OFFERED for p in asked):
            raise ProjectError(400, f'The parts are some of {", ".join(PARTS + OFFERED)}.')
        project_id = request.get('project') or None
        if project_id is not None and not isinstance(project_id, str): raise ProjectError(400, 'The project is its id.')
        from version import VERSION
        made = self.clock()
        name = 'bug-report-' + datetime.fromtimestamp(made).strftime('%Y%m%d-%H%M%S')
        if self.log is not None:
            self.log.write('mark', why='bug report', file=f'{name}.zip', parts=asked)
            self.log.flush()
        scrub = folder_scrub.scrubber({k: v for k, v in self.roots().items() if v})
        text = lambda data: scrub(data.decode('utf-8', 'replace')).encode('utf-8')  # noqa: E731
        fixed = [('README.txt', README.format(made=datetime.fromtimestamp(made).isoformat(timespec='seconds'),
                                              version=VERSION).replace('\n', '\r\n').encode('utf-8'))]
        if words.strip(): fixed.append(('what-happened.txt', words[:WORDS_MAX].replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8')))
        if 'setup' in asked: fixed.append(('setup.json', self.setup(scrub)))
        files, left, cut = list(fixed), [], []
        spent = sum(packed(d) for _, d in fixed) + 4096          # (report.json, written last)
        current, before = self.sessions()
        if 'log' in asked and current is not None:
            data, trimmed = tail_to_fit(self.read(current), int(min(REPORT_MAX * LOG_SHARE, REPORT_MAX - spent)))
            files.append((f'logs/{current.name}', data))
            spent += packed(data)
            if trimmed: cut.append(f'logs/{current.name}')
        extra, summary = [], None
        if 'project' in asked and project_id:
            extra += self.project_entries(project_id, text)
            if (assets := self.asset_summary(project_id, text)): extra.append(assets)
        if 'build' in asked and project_id and (build := self.build_files(project_id)):
            summary = build.get('build')
            for path, arc in build['files']:
                data = self.read(path)
                if arc == 'package/manifest.json':
                    import asset_report
                    data = asset_report.scrubbed_manifest(data)
                extra.append((f'build/{arc}', text(data) if path.suffix in ('.json', '.log', '.txt') else data))
            if build.get('lines'): extra.append(('build/build-output.txt', text('\n'.join(build['lines']).encode('utf-8') + b'\n')))
        for arc, data in sorted(extra, key=lambda e: packed(e[1])):
            size = packed(data)
            if spent + size <= REPORT_MAX:
                files.append((arc, data))
                spent += size
            else:
                left.append(arc)
        # the original files, as asked: each whole where it fits, else named as left out (one far past the room left
        # is not even read)
        if 'originals' in asked and project_id:
            for arc, path, size, _ in self.originals(project_id):
                room = REPORT_MAX - spent
                if size > room * 20: left.append(arc); continue
                try: data = Path(path).read_bytes()
                except OSError: left.append(arc); continue
                if packed(data) <= room:
                    files.append((arc, data))
                    spent += packed(data)
                else:
                    left.append(arc)
        if 'previous' in asked and before is not None:
            room = REPORT_MAX - spent
            if room >= LEAST_LOG:
                data, trimmed = tail_to_fit(self.read(before), room)
                files.append((f'logs/{before.name}', data))
                if trimmed: cut.append(f'logs/{before.name}')
            else:
                left.append(f'logs/{before.name}')
        report = dict(editorVersion=VERSION, madeAt=datetime.fromtimestamp(made).isoformat(timespec='seconds'),
                      project=dict(id=project_id, name=self.project_name(project_id)) if project_id else None,
                      parts=asked, files=[a for a, _ in files] + ['report.json'],
                      **({'build': summary} if summary else {}), **({'leftOut': left} if left else {}),
                      **({'trimmed': cut} if cut else {}))
        files.append(('report.json', json.dumps(folder_scrub.scrubbed(report, scrub), indent=1).encode('utf-8')))
        self.folder.mkdir(parents=True, exist_ok=True)
        target, n = self.folder / f'{name}.zip', 2
        while target.exists():
            target, n = self.folder / f'{name}-{n}.zip', n + 1
        temp = target.with_suffix('.zip.tmp')
        try:
            with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as z:
                for arc, data in files: z.writestr(arc, data)
            atomic_files.replace(temp, target)
        finally:
            temp.unlink(missing_ok=True)
        return dict(zip=str(target), files=[a for a, _ in files], **({'leftOut': left} if left else {}),
                    **({'trimmed': cut} if cut else {}))

    @staticmethod
    def read(path):
        try: return Path(path).read_bytes()
        except OSError as error: return f'(not read: {error})\n'.encode('utf-8')

    def setup(self, scrub):
        """setup.json: the settings and the Game install and checks results, scrubbed."""
        try: settings = self.settings() if self.settings else {}
        except (OSError, ValueError) as error: settings, checks = {}, [dict(name='settings', status='wrong', detail=str(error))]
        else:
            try: checks = self.doctor(settings) if self.doctor else []
            except Exception as error:      # noqa: BLE001 (the report is made whatever a check does)
                checks = [dict(name='checks', status='wrong', detail=f'{type(error).__name__}: {error}')]
        value = dict(settings={k: (str(v) if v is not None else None) for k, v in settings.items()}, checks=checks)
        return json.dumps(folder_scrub.scrubbed(value, scrub), indent=1, default=str).encode('utf-8')

    def project_entries(self, project_id, text):
        """The project as saved and its newest draft (its unsaved state), scrubbed."""
        out = []
        try: path = self.projects.path(project_id)
        except ProjectError: return out
        if path.is_file(): out.append((f'project/{path.name}', text(self.read(path))))
        try: draft = self.projects.recovery(project_id)
        except ProjectError: draft = None
        if draft: out.append(('project/draft.json', text(json.dumps(draft, indent=1).encode('utf-8'))))
        return out

    def reveal(self, path):
        """Show a report in Explorer: selected in its folder, never run; nothing outside the reports folder."""
        if not isinstance(path, str) or not path.strip(): raise ProjectError(400, 'Send {path}.')
        target, root = Path(path).resolve(), self.folder.resolve()
        if root not in target.parents or not re.fullmatch(r'bug-report-[\d-]+\.zip', target.name):
            raise ProjectError(403, 'Only a bug report can be shown.')
        if not target.is_file(): raise ProjectError(404, f'{target} is not there any more.')
        if self.reveal_with is None: raise ProjectError(501, 'Showing a file needs Windows Explorer.')
        self.reveal_with(f'/select,"{target}"')
        return dict(shown=str(target))
