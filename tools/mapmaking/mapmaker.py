"""The map maker's command: what an agent runs to make, check and hand over a map with XCOM Map Workshop.

    mapmaker.cmd <command> ...                        in an installed editor, and in a workspace (its own launcher)
    python -B tools/mapmaking/mapmaker.py <command>   in a checkout

    mapmaker init [<folder>] [--game <folder>]  make or find a workspace: a folder of the user's own where an agent works
    mapmaker doctor                             what the workspace needs, checked
    mapmaker open <key>                         how to open a map of the workspace again (the reopening recipe)
    mapmaker <command> --help                   each command's own help

A command works in the workspace the current folder is in (or --workspace <folder>), on that workspace's own test
server and stores: nothing reaches the user's editor but the few commands that take --editor. It prints a short
answer, or with --json one object (command_results.py), with progress on the error stream, and ends with 0 (ok),
1 (a check failed), 2 (wrong usage), 3 (a conflict) or 4 (something it needs is missing).

Each family of commands is a module of this folder that adds its own (`add_commands`): this file holds the parser,
the workspace and how a command's answer is printed.
"""
import argparse
import importlib
from pathlib import Path
import sys
import traceback

# a checkout's entry point puts tools/ on the path once (a release's Python has it in its ._pth); every other folder
# comes through paths.use
if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('mapmaking', 'viewer')

from command_results import CONFLICT, FAILED, UNAVAILABLE, Result, Stop  # noqa: E402
from editor_client import EditorError  # noqa: E402
import workspace  # noqa: E402
import workspace_server  # noqa: E402

# the modules whose commands this one offers, in the order --help lists them
FAMILIES = ('game_scene', 'page_steps', 'piece_sources', 'map_generator', 'map_runs', 'project_patch', 'surface_drop', 'paint_commands', 'wall_cap_join', 'editor_reads', 'project_checks', 'scene_study', 'cover_checks', 'play_checks_map', 'prefab_commands', 'asset_commands', 'asset_transfers', 'asset_bundle_commands', 'map_settings', 'map_pictures', 'asset_pictures', 'build_checks', 'weight_checks', 'shape_commands', 'generator_api', 'project_edits', 'map_validation', 'map_features', 'cue_commands', 'tactical_commands')


class Commands:
    """What a family adds its commands through: `group` for a word that takes another (`server start`), `leaf` for a
    command that runs. Every leaf takes --json and --workspace, wherever on the line they come."""

    def __init__(self, parser):
        self.common = argparse.ArgumentParser(add_help=False)
        for target in (self.common, parser):        # (before the command too: a workspace's launcher names it there)
            target.add_argument('--json', action='store_true', default=argparse.SUPPRESS,
                                help='answer with one JSON object (progress goes to the error stream)')
            target.add_argument('--workspace', type=Path, default=argparse.SUPPRESS, metavar='<folder>',
                                help='the workspace (default: the one the current folder is in)')
        self.top = parser.add_subparsers(dest='command', metavar='<command>', required=True)
        self.groups = {}

    def group(self, name, help):
        if name not in self.groups:
            parser = self.top.add_parser(name, help=help, description=help)
            self.groups[name] = parser.add_subparsers(dest='subcommand', metavar='<%s command>' % name, required=True)
        return self.groups[name]

    def leaf(self, name, run, help, group=None, description=None):
        """The parser of a command `name` (of `group`, when given), run by `run(args)`."""
        parent = self.group(group, help) if group and group not in self.groups else self.groups[group] if group else self.top
        parser = parent.add_parser(name, help=help, description=description or help, parents=[self.common],
                                   formatter_class=argparse.RawDescriptionHelpFormatter)
        parser.set_defaults(run=run, command_name=('%s %s' % (group, name)) if group else name)
        return parser


the_workspace = workspace.current


# ---- the workspace's own commands ----------------------------------------------------------------------------------

def run_init(args):
    return workspace.init(args.folder, game=args.game)      # (no folder: the default workspace)


def run_update(args):
    return workspace.update(the_workspace(args), apply=args.apply)


def run_doctor(args):
    import page_runner
    import workspace_doctor
    # (its record not read first: the doctor reports a record this session can't read, and still checks the rest)
    return workspace_doctor.doctor(workspace.located(args), browser=None if args.no_browser else lambda: page_runner.probe(check_local=True),
                                   server=workspace_server.status)


def run_server_start(args):
    return workspace_server.start(the_workspace(args))


def run_server_status(args):
    ws = the_workspace(args)
    state = workspace_server.status(ws)
    result = Result('server status', str(ws.root))
    result.summary, result.next = state['detail'], state.get('next')
    result.data.update({k: v for k, v in state.items() if k not in ('detail', 'next')})
    return result


def run_server_stop(args):
    return workspace_server.stop(the_workspace(args), wait=args.wait)


def run_open(args):
    ws = the_workspace(args)
    return workspace_server.reopening(ws, args.key, start_server=args.start)


def add_commands(commands):
    p = commands.leaf('init', run_init, 'Make a workspace in a new or empty folder, or find one and bring it up to date',
                      description='Make <folder> a workspace with map-making and optional map-review skills for Codex and '
                      'Claude Code, a launcher (mapmaker.cmd) and stores of its own. In an existing workspace it updates '
                      'managed files and binds the launcher to this editor. It keeps hand edits, LESSONS.md and maps. '
                      'With no folder it makes or finds the default workspace, "%s" in your '
                      'Documents. It never writes inside the editor\'s own folder, and a folder holding anything else is '
                      'left alone. Its answer names both skills. Reviews run only on request.' % workspace.DEFAULT_NAME)
    p.add_argument('folder', type=Path, nargs='?', help='a new or empty folder, or a workspace, outside the editor and its '
                   'projects (default: "%s" in Documents)' % workspace.DEFAULT_NAME)
    p.add_argument('--game', type=Path, help='the game folder to read (default: the one the editor is set to)')
    commands.group('skill', 'Manage the map-making and optional map-review skills and workspace instructions')
    p = commands.leaf('update', run_update, 'Preview or apply an update of the skills and workspace instructions',
                      group='skill', description='Update map-making and map-review for Codex and Claude Code, the '
                      'instructions, launchers and worked examples. Ask the agent for map-review to check an existing map '
                      'or accept its offer at handoff. Updating the skills runs no review. Without --apply this command '
                      'only lists what would change. Hand edits are kept and the editor\'s newer text is put in '
                      '.mapmaker/incoming to compare. '
                      'LESSONS.md and the maps are never touched.')
    p.add_argument('--apply', action='store_true', help='make the changes')
    p = commands.leaf('doctor', run_doctor, 'Check what the workspace needs: the editor, the game, the browser, its server',
                      description='Check what the workspace needs, by trying each thing in this session: the editor its '
                      'launcher runs and the files it manages, the game, this computer\'s own address (which the test '
                      'server needs), every file of the workspace read and each of its folders written, the browser '
                      '(the driver, WebGL2 and a local page reached by the browser) and the test server. Tries installed Edge, Chrome, Brave, '
                      'Chromium, Vivaldi, Opera and local Playwright Chromium, Firefox or WebKit builds. '
                      'XCOM_MAP_BROWSER selects a name '
                      'or the full path of a Chromium browser. No downloads. It changes nothing. Where a failure could '
                      'be an agent\'s sandbox (a browser not starting, the address blocked, files another session wrote), it '
                      'says what it saw and to check the agent\'s permissions before reinstalling anything.')
    p.add_argument('--no-browser', action='store_true', help='leave the headless browser out of the checks')
    commands.group('server', 'The workspace\'s own test server (ports 8790-8799)')
    commands.leaf('start', run_server_start, 'Start the workspace\'s test server and leave it running', group='server',
                  description='Start the workspace\'s own editor server on a free test port, skip occupied ports and leave it running, so later '
                  'commands are quick and the project can be opened in a browser at the address it prints. Commands start '
                  'and stop one themselves when none runs.')
    commands.leaf('status', run_server_status, 'Say whether the workspace\'s test server runs, and where', group='server')
    p = commands.leaf('stop', run_server_stop, 'Stop the workspace\'s test server once its jobs have ended', group='server')
    p.add_argument('--wait', type=int, default=0, metavar='<seconds>', help='wait this long for a running build or export to end (default: don\'t)')
    p = commands.leaf('open', run_open, 'Say how to open a map of the workspace in a browser, now or in a later session',
                      description='The reopening recipe for a map of this workspace, a draft above all, to give the user and '
                      'for a later session to follow: the workspace, the map\'s key, the project\'s name and id, the '
                      'command that starts the workspace\'s test server, the address that opens the project there, and '
                      'when to stop the server. It only reads and starts nothing, unless --start: then the test server '
                      'is started and stays until mapmaker server stop. Neither the user\'s editor nor the game is '
                      'touched.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--start', action='store_true', help='start the workspace\'s test server now (it stays until server stop)')


# ---- main ----------------------------------------------------------------------------------------------------------

def parser():
    ap = argparse.ArgumentParser(prog='mapmaker', description=__doc__.split('\n\n')[0],
                                 epilog='mapmaker <command> --help says what each command takes.')
    commands = Commands(ap)
    add_commands(commands)
    for name in FAMILIES:
        importlib.import_module(name).add_commands(commands)
    return ap


def answer(result, as_json, out=None):
    out = out or sys.stdout
    out.write((result.as_json() if as_json else '\n'.join(result.lines())) + '\n')
    out.flush()
    return result.exit_code()


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try: stream.reconfigure(encoding='utf-8', errors='backslashreplace')
            except (OSError, ValueError): pass
    args = parser().parse_args(argv)
    as_json = getattr(args, 'json', False)
    try:
        result = args.run(args)
    except Stop as stop:
        result = Result(args.command_name).stop(stop.status, stop.message, stop.next, stop.code)
        result.data.update(stop.data)
    except EditorError as error:
        status = CONFLICT if error.conflict else UNAVAILABLE if error.unanswered else FAILED
        result = Result(args.command_name).stop(status, 'the editor refused %s %s: %s' % (error.method, error.path, error.message)
                                        if not error.unanswered else error.message)
    except KeyboardInterrupt:
        result = Result(args.command_name).stop(FAILED, 'interrupted')
    except Exception as error:      # noqa: BLE001 (a fault of the tool itself: said as one, never as a clean check)
        traceback.print_exc(file=sys.stderr)
        result = Result(args.command_name).stop(FAILED, 'mapmaker itself failed (%s: %s); the trace is on the error stream'
                                        % (type(error).__name__, error), code='internal')
    return answer(result, as_json)


if __name__ == '__main__':
    sys.exit(main())
