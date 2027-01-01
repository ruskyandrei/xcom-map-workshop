"""The project manager (the Project menu's Manage projects): every project with its last build, and what is done with
several at once: installed into the game for campaigns, or zipped into one map pack to hand on. Taking them out
again is the Game maps window's (gamemaps.py).

Play in game (play.py) installs one build under its own name with a record no campaign draws. The manager installs
builds for campaigns instead (installs.install_rotation), each in one of two ways:
- additional: the variant's records go into the rotation beside the base map's, so missions draw from both;
- replace: as well, the base map's own records are commented out, so missions draw the variant where they drew the
  map.
A variant's records copy the base map's, one per mission it serves, each in or out of rotation as the base map's is.
The missions whose records the install keeps out of rotation (council missions, the story's) get their map by its
record's display name: to replace it there the variant's record takes that name; beside it a variant is never picked,
but for bombs under Long War, whose mutator makes an extra bomb mission of each extra bomb record. Only abductions
have been played in the game with a variant. All of that is said as warnings, never refused.

  GET  /manager.json      every project: its saved revision, its last build (when, of which revision, by which editor
                          version, whether its lighting is baked), the missions its base map serves in the install,
                          what is in the game of it, and warnings (its build's, and each way's: modeWarnings); the
                          install the manager installs into
  POST /manager/install   {"projects": [id...], "mode": "additional" | "replace", "modes": {id: mode} optional}: each
                          project's last build installed its own way (modes), or else the request's (mode)
                          for campaigns; one that can't be is reported and the others go on
  POST /manager/pack      {"projects": [id...], "mode": ..., "modes": optional, "name": optional (a new pack's),
                          "pack": optional (a saved pack's folder: exported again as its next version, packs.py),
                          "author": optional, "projectFiles": optional}: one zip in <builds>/Map packs, named
                          <Folder> v<n>.zip (LWR map packs plan, section 6; fixes batch plan, part B):
                            CookedPCConsole/LWRMapPacks/<Folder>/
                                                         the pack: every build's maps, XComLWRMapPacks.ini (its lines,
                                                         tools/upk/pack_lines.py) and a README. Copied into a game's
                                                         CookedPCConsole\\LWRMapPacks it is installed on Long War
                                                         Rebalance 3.00.00 beta 18 or later; deleted, it is out
                                                         Each map holds its build's baked lighting inside it, as every
                                                         build does: the game finds a .tfc only in CookedPCConsole
                                                         itself, never in a folder (F-140). A build from before 19
                                                         November 2026, with its .tfc, is left out until it is built
                                                         again (installs.read_package says so)
                                                         A build whose packages are stored uncompressed (one from
                                                         before 29 November 2026, or made with --no-compress: its
                                                         manifest has no `compressed`) has them compressed in the
                                                         pack's own copies (package_edit.compress_package, F-266);
                                                         pack.json's hashes are of the files as packed
                                                         One copy of each landing intro for all the maps,
                                                         <Intro>_<Folder>_<pack number>.upk (intro_copy.py pack_copy,
                                                         F-142, compressed as a build's packages are), in place of
                                                         each build's own; a map whose flight differs from another's
                                                         of its base keeps its own
                            Install.cmd, Uninstall.cmd   put the pack into any game folder and take it out again
                                                         (pack_scripts.py): the folder where the game reads pack
                                                         folders, else the files and the lines in DefaultMaps.ini
                            README.txt, pack.json (schema 3: the pack's record, the ini's lines as text, each map's own
                            lines of the ini and its classic lines, the files with their SHA-256), packages/<variant>/
                            (each build's manifest and README), and with "projectFiles": true each packed map's saved
                            editor project under projects/ (the file as it is in the projects folder, its map picture
                            beside it)
                          The ini: each map's records (installs.rotation_plan, pack=True: a map that replaces its
                          original takes the original records' display names, which is how LWR swaps a line in, by
                          DisplayName and ShipType), a Pictures line lending the base map's picture to a map without
                          one of its own (a map that replaces its original would show the original's anyway), the
                          landing zones and what LWR is told of the map, grouped by map. The ini can't carry a
                          drop-in exclusion: LWR undoes a pack folder's config merges once it has read its lines, so
                          Install.cmd adds that line to DefaultRandomSpawns.ini.
  GET  /manager/packs.json     the saved packs, and those found only as zips in <builds>/Map packs
  DELETE /manager/packs/<folder>   a saved pack forgotten (its zips stay)

The pack's lines, the ini's and the classic ones, are worked out from the game install the editor reads (the same
lines install_rotation would add there, the landing zones as it would add them to an install without the variant's:
installs.variant_zones); the README says so, since another install's records may differ.

Install and the pack read packages while the build queue may be building (build queue plan, 9.4): they lease the
projects' packages (builds.py lease), so a project being built, or about to be, is left out with the reason and the
queue waits before it starts one being read; and they hold each package's guard (publication.py) while they read and
copy it, so no build swaps it meanwhile. The pack takes all its packages' guards at once, in one order, and reads their
manifests again once it holds them.
"""
import datetime
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import zipfile

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
import atomic_files
from folder_scrub import EXAMPLE_GAME, UNKNOWN_FOLDER, USER_FOLDER, scrubbed, scrubber  # noqa: F401  (the pack's guard)
import installs
import council_pairs
import map_identity
import mapsini
import packs
import spawnrules
import pack_scripts
import pictures
import publication
from projects import ProjectError
from settings import COOKED, kind_label, lwr_game

paths.use('upk')
import pack_lines  # noqa: E402
import package_edit  # noqa: E402
from version import VERSION

PACKS = 'Map packs'             # in the builds folder; no variant can have the name (a space)
PACK_SCHEMA = 'xcom-map-workshop/map-pack'
EOL = '\r\n'
MODE_WORDS = dict(additional='as additional maps in the rotation', replace='replacing the original maps in the rotation',
                  mixed='some replacing the original maps, some as additional maps in the rotation')


def _manifest(builds, project_id, variant):
    """The manifest of the project's last package and its folder, or (None, None)."""
    if not variant or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', variant): return None, None
    folder = builds.output / variant
    try: m = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    except (OSError, ValueError): return None, None
    if (not isinstance(m, dict) or not isinstance(m.get('project'), dict) or m['project'].get('id') != project_id
            or not isinstance(m.get('source'), dict) or not isinstance(m.get('config', {}), dict)):
        return None, None
    return m, folder


def _lines(game):
    """The install's own DefaultMaps.ini lines (bytes), or None when they can't be read."""
    if game is None: return None
    try: return installs.pristine_lines(game)
    except (OSError, ValueError, installs.InstallError): return None


def _missions(lines, base):
    """The missions the base map serves in the install: [{type, label, group, inRotation, byName, bomb, firstMission
    (when true)}] (installs.base_mission), or None when not known."""
    if lines is None or not base: return None
    return [installs.base_mission(line) for _, line in installs.base_records(lines, base)]


def _mode_warnings(lines, m, missions, base, mode, lwr):
    """What installing the project one way does to the missions (installs.mission_warnings): from its last build's
    records when it has one (which of the base map's missions it has records for, F-118), else from the base map's."""
    if m and m.get('mapIdentity') and mode != 'additional':
        return ['This build is independent. Select Additional to keep the original in rotation.']
    if m and lines is not None:
        try: plan = installs.rotation_plan(lines, m, '', mode, lwr=lwr)
        except installs.InstallError as error:
            if m.get('mapIdentity') or 'loadoutArea' in m: return [str(error)]
            plan = None
        except (KeyError, TypeError, ValueError): plan = None
        if plan: return installs.mission_warnings(plan['missions'], base, mode, lwr=lwr, kept=plan['kept'],
                                                  imported=bool(plan.get('imported')))
    return installs.mission_warnings(missions, base, mode, lwr=lwr) if missions else []


def _targets(player):
    """(the game the manager installs into or None, why not, the game install the editor reads or None)."""
    if player is None: return None, 'This server installs nothing.', None
    game, note, _ = player.target()
    read, _ = lwr_game(player.settings)
    return game, None if game is not None else note, read


def listing(projects, builds, player):
    from settings import game_kind
    game, why, read = _targets(player)
    lwr = game_kind(game if game is not None else read) == 'lwr' if (game or read) is not None else True
    if game is not None:
        with player.lock:
            why, _, lines, status = installs.listing_data(game, partial=True)
    else:
        lines, status = _lines(read), None
    # (a play installs under play names: its `variant` is the map's own, play_names.py)
    played = {i.get('variant') or i.get('map'): i for i in (status or {}).get('installed') or [] if i.get('kind') == 'project'}
    rotation = {e['variant']: e for e in (status or {}).get('rotation') or []}
    # being built now, or about to be (the build queue's next): the shared active-writer query
    building = builds.active_projects()
    rows = []
    # each project read once, its summary from the very document read (review finding 20)
    with projects.lock:
        listing_rows = projects.listing()
        folders = projects.folder_info()
    for summary, document in listing_rows:
        if document is None:
            rows.append(summary)
            continue
        variant = (document.get('output') or {}).get('shipAs')
        m, folder = _manifest(builds, summary['id'], variant)
        build = None
        if m:
            build = dict(buildId=m.get('buildId'), builtAt=m.get('builtAt'), revision=(m.get('project') or {}).get('revision'),
                         editorVersion=m.get('editorVersion'), quick=bool(m.get('quick')),
                         lightingUnchanged=bool(m.get('lightingUnchanged')), seconds=m.get('seconds'), folder=str(folder),
                         stale=(m.get('project') or {}).get('revision') != summary.get('revision'))
            if m.get('mapIdentity'):
                build['independent'] = True
            if council_pairs.built(m.get('config')):
                build['pairedCouncil'] = True
            # on a map of the library of imported maps the game has no record of: nothing to replace (installs.py)
            if (m.get('source') or {}).get('imported') and lines is not None                     and not installs.base_records(lines, (m.get('source') or {}).get('map')):
                build['imported'] = True
        missions = _missions(lines, summary.get('map'))
        warnings = []
        if m and not map_identity.same_binding(document, m):
            warnings.append('The saved identity or source differs from the last build. Build again before installing or exporting.')
        if build and build['quick']: warnings.append('Its last build is a quick one: its lighting is not baked.')
        if build and build['stale']:
            warnings.append(f'Its last build is of revision {build["revision"]}; the project is at revision {summary.get("revision")}.')
        if m and any(str(f).lower().endswith('.tfc') for f in m.get('files') or {}):
            warnings.append('Its last build has its lighting in a texture cache beside the map, as builds before 19 November '
                            '2026 did: build it again to install or pack it.')
        by_mode = {mode: _mode_warnings(lines, m, missions, summary.get('map'), mode, lwr) for mode in installs.ROTATION_MODES}
        in_game = None
        if variant in played or variant in rotation:
            entry = rotation.get(variant)
            in_game = dict(play=variant in played, rotation=entry['mode'] if entry else None,
                           buildId=(entry or played[variant]).get('buildId'),
                           current=bool(build) and (entry or played[variant]).get('buildId') == build['buildId'])
        # whose picture the map shows (pictures.py; one sent beside the project's file counts: a listing changes no
        # file)
        picture = pictures.status(projects, document, installs.cooked(read) if read is not None else None)
        rows.append(dict(summary, variant=variant, build=build, missions=missions, warnings=warnings,
                         modeWarnings=by_mode, inGame=in_game, picture=picture,
                         building=summary['id'] in building))
    return dict(projects=rows, folder=str(projects.root), output=str(builds.output), editorVersion=VERSION, **folders,
                install=dict(folder=None if game is None else str(game), ready=game is not None and why is None, why=why,
                             kind=None if game is None else kind_label(game)))


def _request(request, need_mode=True):
    """The request's project ids (in order, once each) and mode, checked."""
    if not isinstance(request, dict) or not isinstance(request.get('projects'), list) or not request['projects'] \
            or not all(isinstance(p, str) for p in request['projects']):
        raise ProjectError(400, 'Send {"projects": [id...]}.')
    mode = request.get('mode')
    if need_mode and mode not in installs.ROTATION_MODES:
        raise ProjectError(400, 'Send "mode": "additional" or "replace".')
    modes = request.get('modes') or {}
    if not isinstance(modes, dict) or any(v not in installs.ROTATION_MODES for v in modes.values()):
        raise ProjectError(400, 'Send "modes": {project id: "additional" or "replace"}.')
    return list(dict.fromkeys(request['projects'])), mode, modes


def _chosen(projects, builds, request, building, need_mode=True):
    """The request's projects and mode: ([(id, name, manifest or None, folder, why not, its mode)], mode). A project's
    mode is its own where the request's "modes" ({id: mode}) names it, else the request's "mode". `building`: the
    projects being built (the lease's), which are left out."""
    ids, mode, modes = _request(request, need_mode)
    out = []
    for project_id in ids:
        try: document = projects.load(project_id)
        except ProjectError as error:
            out.append((project_id, project_id, None, None, error.message, mode))
            continue
        name = document.get('name') or project_id
        m, folder = _manifest(builds, project_id, (document.get('output') or {}).get('shipAs'))
        why = ('It is building; it can be used when the build ends.' if project_id in building
               else None if m else 'It has not been built yet.')
        choice = modes.get(project_id, mode)
        if m and need_mode:
            if not map_identity.same_binding(document, m):
                raise ProjectError(409, f'{name} has changed identity or source. Build it again before installing or exporting.')
            if council_pairs.built(m.get('config')) and choice != 'replace':
                raise ProjectError(422, f'{name} has paired Council missions. Choose Replace before installing or exporting.')
            if m.get('mapIdentity') and choice != 'additional':
                raise ProjectError(422, f'{name} is independent. Select Additional before installing or exporting.')
        out.append((project_id, name, m if why is None else None, folder, why, choice))
    return out, mode


def _game(player, what):
    game, why, _ = _targets(player)
    if game is None: raise ProjectError(409 if player is not None else 404, f'{what}: {why}')
    return game


def _guarded_project(projects, project_id, selected, current):
    """Recheck the selection under the package guard. Its lease cannot prevent a separate build process
    or a project save. The store lock is held only for capture, never while waiting for a guard or copying.
    A change at this stage affects just this item in a batch."""
    try:
        document, data, digest, path = projects.capture(project_id)
    except ProjectError as error:
        raise installs.InstallError(error.message) from None
    if not all(map_identity.same_binding(document, manifest) for manifest in (selected, current)):
        raise installs.InstallError('The project identity or source changed. Check the project and build it again.')
    # _project_files needs only these fields alongside the raw bytes. Release the decoded layout now.
    return {k: document.get(k) for k in ('id', 'revision', 'picture')}, data, digest, path


def install(projects, builds, player, request):
    """Each chosen project's last build installed for campaigns (installs.install_rotation); the results, one per
    project, and the listing afterwards."""
    ids, _, _ = _request(request)
    game = _game(player, 'Not installed')
    results = []
    with builds.lease(ids) as building:
        chosen, mode = _chosen(projects, builds, request, building)
        with player.lock:
            why = installs.ready(game)
            if why: raise ProjectError(409, f'Not installed: {why}.')
            for project_id, name, m, folder, why, its in chosen:
                if m is None:
                    results.append(dict(id=project_id, name=name, ok=False, error=why))
                    continue
                try:
                    # the package's guard held while it is read and copied: no build swaps it meanwhile
                    with publication.guard(folder.parent, folder.name):
                        current, _ = _manifest(builds, project_id, folder.name)
                        _guarded_project(projects, project_id, m, current)
                        done = installs.install_rotation(game, folder, its)
                    # (the way it went in: beside, whatever was asked, for a build on an imported map the game has
                    # no record of)
                    results.append(dict(id=project_id, name=name, ok=True, mode=done.get('mode', its), variant=done['variant'], base=done['base'],
                                        switchedOff=done['switchedOff'], quick=done['quick'], warnings=done['warnings'],
                                        missions=[x['label'] for x in done['missions'] if x['inRotation']]))
                except (OSError, ValueError, KeyError, installs.InstallError, publication.PublishError) as error:
                    results.append(dict(id=project_id, name=name, ok=False, error=str(error)))
    return dict(listing(projects, builds, player), results=results, mode=mode)


def _safe(name):
    return re.sub(r'\s+', ' ', re.sub(r'[^A-Za-z0-9 _.()-]', '', name or '')).strip(' .')[:60]


def _info_words(line, short=False):
    """A map info line in a README's words: 'abductions up to Moderate' (with what LWR does with a larger one, unless
    `short`), 'no Hold the Line'."""
    fields = pack_lines.parse_record(line).fields
    key, value = fields.get('Key'), fields.get('Value')
    if key == 'AlienDensity':
        return 'abductions up to %s%s' % (value, '' if short else ' (a larger one is moved to another map)')
    if key == 'HoldTheLine': return 'no Hold the Line' if value == 'No' else 'Hold the Line allowed'
    return '%s %s' % (key, value)


def pack_readme(pack, parts):
    """The map pack's README: what is in it, how it goes into a game that reads pack folders (LWR 3.00.00 beta 18 and
    later: copy the folder into LWRMapPacks) and into any other (Install.cmd, or by hand). parts: one per build,
    dict(name, variant, base, mode, files, records (text lines), switch (the base map's display names to comment out),
    keep (those of its records to leave in use: the build has no record for their missions), landingZones (text lines
    or None), warnings, quick)."""
    replace = any(p['mode'] == 'replace' for p in parts)
    mixed = pack['mode'] == 'mixed'
    folder = pack['folder']
    ini = pack['ini']['file']
    lines = [
        '%s: %d map%s made with the XCOM Map Workshop %s, %s.' % (pack['pack']['name'] + ' v%d' % pack['pack']['version'],
                                                              len(parts), '' if len(parts) == 1 else 's',
                                                              pack['editorVersion'], MODE_WORDS[pack['mode']]),
        'Made on %s from %s.' % (pack['madeAt'], pack['game'] or 'a game install'),
    ]
    if pack['pack'].get('author'): lines += ['By %s.' % pack['pack']['author']]
    if pack.get('requiresLwr'):
        lines += ['This pack requires Long War Rebalance.']
    if any(p.get('pairedSources') for p in parts):
        lines += ['Paired Council records depend on the original mission names and scripts. Use the same game configuration.']
    lines += ['', 'Maps:']
    for p in parts:
        lines += ['  %s: %s, a variant of %s%s%s' % (p['variant'], p['name'], p['base'],
                                                   (', replacing it' if p['mode'] == 'replace' else ', beside it') if mixed else '',
                                                   ' (QUICK BUILD: its lighting is not baked)' if p['quick'] else '')]
    for file, intro in (pack.get('introFiles') or {}).items():
        lines += ['  %s: the landing intro (%s) of %s, each landing as in its base map' % (file, intro['stream'], ', '.join(intro['maps']))]
    lines += [
        '',
        'LONG WAR REBALANCE 3.00.00 beta 18 or later (with XCOM closed): open the CookedPCConsole folder of this zip and copy',
        'what is in it into the game\'s ...\\XCom-Enemy-Unknown\\XEW\\XComGame\\CookedPCConsole (it merges with the game\'s',
        'LWRMapPacks folder, or makes it):',
        '     the folder LWRMapPacks\\%s' % folder,
        'Nothing else is needed: no file of the game is changed. Install.cmd does the same copying for you.',
        'To take the pack out, delete the folder %s in LWRMapPacks. A new version of this pack goes over the old one:' % folder,
        'delete the old folder first. A mid-mission save on a map of a pack that is taken out will not load.',
        'To check it, type',
        '   Mutate LWRMapTest Packs',
        'in the game\'s console: it lists the pack, by its folder\'s name, and each of its map lines as used or not. If the pack',
        'is not listed and the game\'s Launch.log says "Removing : %s", the game\'s exe is not the one LWR\'s installer' % folder,
        'patches (Steam may have put the original back): run LWR\'s installer again.',
        'The pack\'s lines are in LWRMapPacks\\%s\\%s: you may edit them, and a change takes effect at the next game' % (folder, ini),
        'start. When two packs replace one map, the folder whose name comes later (A to Z) wins.',
        'A copy of this pack in CookedPCConsole\\%s itself (where packs made by the XCOM Map Workshop 0.6.0 to 0.7.2 went, with' % folder,
        'a card LWR 3.00.00 beta 18 no longer reads) must go, or the game has each map twice: Install.cmd takes it out.',
    ]
    excluded = [p for p in parts if p.get('dropInExclusion')]
    if excluded:
        lines += ['', 'One thing the pack\'s ini cannot carry (LWR undoes a pack folder\'s config once it has read its lines):',
                  '%s scripted drop-ins where placed, which needs a line in'
                  % ('these maps leave' if len(excluded) > 1 else '%s leaves' % excluded[0]['variant']),
                  'XEW\\XComGame\\Config\\DefaultRandomSpawns.ini, in its [%s] section, after its' % spawnrules.DROP_IN_SECTION,
                  'ExcludeMaps lines (Install.cmd adds it). Without it Long War\'s drop-in mutator handles the map as any other.']
        for p in excluded:
            lines += ['   %s' % l for l in p['dropInExclusion']]
    borrowed = [p for p in parts if p.get('pictureFrom')]
    none = [p for p in parts if not p.get('ownPicture') and not p.get('pictureFrom')]
    own = [p for p in parts if p.get('ownPicture')]
    lines += ['', 'Pictures on the mission screens:']
    lines += ['  %s: its own' % p['variant'] for p in own]
    lines += ['  %s: %s\'s (%s)' % (p['variant'], p['base'], p['pictureFrom']) for p in borrowed]
    lines += ['  %s: none ("No satellite imagery"): the game has no picture of %s' % (p['variant'], p['base']) for p in none]
    told = [p for p in parts if p.get('mapInfo')]
    if told:
        lines += ['', 'What Long War Rebalance is told of the maps (the MapInfo lines of the pack\'s ini):']
        lines += ['  %s: %s' % (p['variant'], ', '.join(_info_words(l) for l in p['mapInfo'])) for p in told]
    lines += [
        '',
        'Landing zones: once a map has landing lines in a pack, its built-in landing zone is no longer used, and some kinds',
        'of mission never move the landing zone.',
        '',
        ('EARLIER LONG WAR REBALANCE INSTALL, with' if pack.get('requiresLwr') else
         'ANY OTHER INSTALL (plain Enemy Within, Long War, Long War Rebalance 2.x, a Long War Rebalance 3 beta before 18), with'),
        'XCOM closed: unzip the whole pack, then double-click Install.cmd. It asks for the game folder (the one with the XEW',
        'folder in it; it offers the Steam install it finds). On an install that reads no pack folders it keeps a copy of',
        'DefaultMaps.ini as it is, copies the maps\' files and adds the lines below. Uninstall.cmd takes the pack out again:',
        'the lines it added go, the lines it commented out come back and its files are deleted, and it says whether',
        'DefaultMaps.ini is then exactly as it was. On LWR 3.00.00 beta 18 or later the two scripts put the folder into',
        'LWRMapPacks and take it out (with the drop-in lines above, if any).',
        f'Both can be given the game folder instead: Install.cmd "{EXAMPLE_GAME}".',
        'What the scripts did is written down in <game>\\XCOM Map Workshop\\packs, with the copies of the files from before.',
        'A map whose base map this game has no record for is left out, and so is one the game already has a record for.',
        '',
        'By hand instead (what Install.cmd does there):',
        '',
        '1. Files. Copy these files into the game\'s XEW\\XComGame\\CookedPCConsole itself (not in a folder; %s is' % ini,
        '   not needed). They replace none of the game\'s own:',
    ]
    lines += ['     %s' % f for f in dict.fromkeys(f for p in parts for f in p['files'])]
    lines += [
        '',
        '2. XEW\\XComGame\\Config\\DefaultMaps.ini (keep a copy of the file first). For each map below, add its lines to the',
        '   [XComGame.XComMapManager] list, after the last line that has Name="<its base map>".' + (
            ' Then, for a map that replaces its' if mixed else ' Then, on the base map\'s' if replace else ''),
    ]
    if mixed: lines += ['   base map: on the base map\'s own lines named under it, put a ; at the start of the line (that comments it out),',
                        '   so that missions use the new map where they used the original.']
    elif replace: lines += ['   own lines named under it, put a ; at the start of the line (that comments it out), so that missions use the',
                          '   new map where they used the original.']
    for p in parts:
        lines += ['', '   %s (after %s\'s records):' % (p['variant'], p['base'])] + p['records']
        if p['mode'] == 'replace' and p['switch']:
            lines += ['', '   %s\'s own records to comment out (a ; before the line), by their DisplayName:' % p['base']]
            lines += ['     %s' % d for d in p['switch']]
        elif p['mode'] == 'replace' and not p.get('keep'):
            lines += ['', '   %s has no live record here: nothing to comment out.' % p['base']]
        if p['mode'] == 'replace' and p.get('keep'):
            lines += ['', '   %s\'s own records to leave as they are (the map has no record for their missions, so the' % p['base'],
                      '   original stays in use there):']
            lines += ['     %s' % d for d in p['keep']]
    zones = [p for p in parts if p['landingZones']]
    if zones:
        lines += ['', '3. XEW\\XComGame\\Config\\DefaultLZMutator.ini (Long War\'s landing zones; skip this without Long War): add each',
                  '   map\'s lines beside its base map\'s.']
        for p in zones:
            lines += ['', '   %s (beside %s\'s):' % (p['variant'], p['base'])] + p['landingZones']
    if excluded:
        lines += ['', '%d. XEW\\XComGame\\Config\\DefaultRandomSpawns.ini (Long War\'s drop-in settings; skip this without Long War):'
                  % (4 if zones else 3),
                  '   in its [%s] section, after its ExcludeMaps lines, add each map\'s lines (its project leaves' % spawnrules.DROP_IN_SECTION,
                  '   scripted drop-ins where placed: Long War\'s drop-in mutator leaves the map alone).']
        for p in excluded:
            lines += ['', '   %s:' % p['variant']] + p['dropInExclusion']
    shared = pack.get('projects') or []
    if shared:
        lines += ['', 'Editor projects. The projects folder has the XCOM Map Workshop project of %s, to open and change in the'
                  % ('this map' if len(shared) == 1 else 'these maps'),
                  'editor: copy the .json file into the editor\'s projects folder (by default <editor folder>\\projects), then open',
                  'it with Open in the Project menu. A .picture.png beside a project is its map picture: copy it along. The',
                  'editor reads the base map from your own game install.']
        for s in shared:
            later = s['revision'] != s['buildRevision'] and s['buildRevision'] is not None
            lines += ['  projects\\%s%s' % (s['file'], ' (saved after this build: the project is at revision %s, the map is of revision %s)'
                                            % (s['revision'], s['buildRevision']) if later else '')]
    warned = [p for p in parts if p['warnings']]
    if warned:
        lines += ['', 'Notes:']
        for p in warned:
            lines += ['  %s: %s' % (p['variant'], ' '.join(p['warnings']))]
    lines += [
        '',
        'The lines above come from the game this pack was made with. Keep the supplied mission names, area codes and',
        'streamed levels. The game uses them to identify missions and load objectives. The packages folder has each',
        'map\'s README and manifest.',
        '',
        'Start a new mission afterwards: a tactical save from before does not use the new maps.',
        'To take it out by hand: remove the lines you added, take the ; off the lines you commented out, and delete the files',
        'listed above.',
        '',
    ]
    return EOL.join(lines)


def folder_readme(pack, parts):
    """The README inside the pack's folder: what the folder is, for whoever finds it in CookedPCConsole\\LWRMapPacks."""
    record = pack['pack']
    lines = ['%s v%d: a map pack for Long War Rebalance 3.00.00 beta 18 or later, made with the XCOM Map Workshop %s.'
             % (record['name'], record['version'], pack['editorVersion'])]
    if record.get('author'): lines += ['By %s.' % record['author']]
    lines += ['', 'This folder lies in ...\\XEW\\XComGame\\CookedPCConsole\\%s. Its lines are in %s, which may be edited:'
              % (pack_lines.FOLDER, pack['ini']['file']), 'a change takes effect at the next game start.', '', 'Maps:']
    # (what Long War Rebalance is told of a map after the map's line)
    lines += ['  %s: %s, a variant of %s (%s)%s' % (p['variant'], p['name'], p['base'],
                                                  'in its place' if p['mode'] == 'replace' else 'beside it',
                                                  '; LWR is told: %s' % ', '.join(_info_words(l, short=True) for l in p['mapInfo'])
                                                  if p.get('mapInfo') else '') for p in parts]
    lines += ['  %s: the landing intro (%s) of %s' % (file, intro['stream'], ', '.join(intro['maps']))
              for file, intro in (pack.get('introFiles') or {}).items()]
    lines += ['', 'Files of this folder:'] + ['  %s' % n for n in pack['folderFiles']]
    lines += ['', 'To take the pack out, delete this folder. A mid-mission save on one of its maps will not load once it is out.', '']
    return EOL.join(lines)


# What of a build's manifest a pack carries (packages/<variant>/manifest.json), by an explicit list: what the build is
# and holds, with the names and hashes a recipient checks, and never a folder of the computer it was made on: no
# project.file, source.file or work, no stages (each tool's report, with its paths), no donor's file (review finding
# 14). The build's own manifest stays as it is in the builds folder.
PUBLIC_MANIFEST = ('schema', 'schemaVersion', 'editorVersion', 'buildId', 'builtAt', 'quick', 'variant', 'patch', 'cache',
                   'lightingInside', 'compressed', 'files', 'streams', 'config', 'intros', 'replaceStreams', 'streamCopies', 'dropPatches', 'dropStreams', 'families',
                   'nativeCopies', 'nativeHides', 'coverBlocks', 'pieceFlags', 'pieceDurability', 'spawnEdits', 'buildings', 'buildingEdits',
                   'foreignPieces', 'foreignEffects', 'lights', 'lightingUnchanged', 'picture', 'pictureNote', 'leftOut',
                   'shell', 'tools', 'mapIdentity', 'blankBase', 'loadoutArea', 'packageOptions')
PUBLIC_PROJECT = ('id', 'name', 'revision', 'savedAt')
PUBLIC_SOURCE = ('map', 'sha256', 'exporterVersion')
PUBLIC_DONOR = ('map', 'sha256', 'pieces', 'effects', 'flares', 'objectsBrought', 'objectsReused', 'cut', 'sizes', 'bytes')


def public_manifest(m, scrub=lambda text: text):
    """A build's manifest as a pack carries it: the fields of PUBLIC_MANIFEST, the project's, the source's and each
    donor's public ones, every text scrubbed."""
    out = {k: m[k] for k in PUBLIC_MANIFEST if k in m}
    for key, fields in (('project', PUBLIC_PROJECT), ('source', PUBLIC_SOURCE)):
        if isinstance(m.get(key), dict): out[key] = {k: m[key][k] for k in fields if k in m[key]}
    # A generated map has no source line on another install. Keep its verified template for re-import.
    if m.get('blankBase') and out.get('source') and m['source'].get('imported'):
        out['source'].update(imported=True, records=m['source']['records'])
    if isinstance(m.get('donors'), list):
        out['donors'] = [{k: d[k] for k in PUBLIC_DONOR if k in d} for d in m['donors'] if isinstance(d, dict)]
    return scrubbed(out, scrub)


def pack(projects, builds, player, request, now=None):
    """One zip of the chosen projects' last builds (see the module notes). Projects without a build are left out and
    named; with none left it is an error."""
    ids, _, _ = _request(request)
    with builds.lease(ids) as building:
        chosen, mode = _chosen(projects, builds, request, building)
        variants = [folder.name for _, _, m, folder, _, _ in chosen if m is not None]
        try:
            # every package's guard at once, in one order, while they are read and zipped (their manifests read again
            # once held: _pack's read_package); the maps with their lighting put inside are written to a scratch
            # folder, deleted once the zip is made
            with publication.guards(builds.output, variants), _scratch(builds) as work:
                return _pack(projects, builds, player, request, chosen, mode, now, Path(work))
        except publication.Busy as error:
            raise ProjectError(409, f'Not made: {error}')


def _scratch(builds):
    """A folder beside the zips for the pack's own copies of the landing intros, deleted with all in it."""
    folder = builds.output / PACKS
    folder.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(prefix='.pack-', dir=folder)


def _compressed(m, staged, work, packed):
    """A build's files as the pack takes them ({name: (file, sha256)}, from `staged`): as they are when its build
    compressed its packages (the manifest's `compressed`, every build since 29 November 2026), else each package
    compressed in the pack's own copy in `work` (package_edit.compress_package; F-266): a build from before, or one
    made with --no-compress, need not be built again for a small pack. `packed` keeps the copies made, by the file
    as built, for a file two builds share. A package that can't be compressed raises ValueError, saying which."""
    if m.get('compressed'):
        return staged
    import hashlib
    out = {}
    for name, (src, digest) in staged.items():
        if (name, digest) not in packed:
            folder = work / 'compressed' / digest[:16]
            folder.mkdir(parents=True, exist_ok=True)
            try:
                done = package_edit.compress_package(src, folder / name)
            except (OSError, ValueError, KeyError, struct.error) as error:
                raise ValueError(f'{name} could not be compressed ({error})') from None
            copy = folder / name
            packed[name, digest] = (copy, hashlib.sha256(copy.read_bytes()).hexdigest()) if done['written'] else (src, digest)
        out[name] = packed[name, digest]
    return out


def _intro_actions(m):
    """{intro stream: [the flight actions its build moved, filled or placed in its own copy]}, from the build's report."""
    out = {}
    for s in m.get('stages') or []:
        if not isinstance(s, dict) or s.get('stage') != 'intro': continue
        names = [r.get('action') for r in s.get('filled') or [] if isinstance(r, dict) and 'left' not in r] \
            + [r.get('action') for r in (s.get('moved') or []) + (s.get('placed') or []) if isinstance(r, dict)]
        out.setdefault(s.get('stream'), []).extend(n for n in names if isinstance(n, str))
    return out


def _intro_ends(m):
    """{intro stream: (the remote events its build wrote a flight into, whether its end unloads the intro)}, from the
    build's report (the Skyranger place plan, S6 and S9): a build whose report names no unload left unloads it."""
    out = {}
    for s in m.get('stages') or []:
        if not isinstance(s, dict) or s.get('stage') != 'intro': continue
        events = [r.get('event') for r in s.get('flights') or [] if isinstance(r, dict) and isinstance(r.get('event'), str)]
        kept = any(isinstance(r, dict) and r.get('kind') == 'unload' and r.get('new') is None for r in s.get('levels') or [])
        out[s.get('stream')] = (events, not kept)
    return out


def _intros_of(m):
    """[(intro stream, the build's own copy)]: the manifest's intros, or for a manifest without them its replaceStreams'
    intros; the game's intros alone (an imported base's own landing copy, which the game lacks, is the build's own
    file in the pack)."""
    import outputnames
    listed = [(i.get('stream'), i.get('copy')) for i in m.get('intros') or [] if isinstance(i, dict)]
    if not listed:
        listed = list((m.get('replaceStreams') or {}).items())
    # Rebuilding a donor's case from the base map would restore the wrong flight, or the wrong cinematic.
    donors = {stage.get('stream') for stage in m.get('stages') or []
              if isinstance(stage, dict) and stage.get('stage') == 'intro' and stage.get('donor')
              and isinstance(stage.get('stream'), str)}
    return [(s, c) for s, c in listed if isinstance(s, str) and isinstance(c, str)
            and s in outputnames.INTROS and s not in donors]


def intro_file(stream, record):
    """The pack's one copy of an intro: <stream>_<folder>_<pack number>, a name no build's own copy
    (<stream>_<variant>) takes even when the folder is a project's name. The same at every version of the pack, as
    maps' lines and saves name it (the number is the saved record's `card`, packs.py)."""
    return f'{stream}_{record["folder"]}_{int(record["card"]):04d}'


def _shared_intros(parts, files, work, record, cooked):
    """One copy of each landing intro for all the pack's maps (tools/bake/intro_copy.py pack_copy; EXP-87, F-142): the
    game's intro (the install the editor reads) with each map's case added after its base map's, and each map's moved
    or placed flight, its flights, whether its end unloads the intro, its chain and its end's place (the Skyranger
    place plan, stage 2: intro_chain.copy_chain and copy_end), from its build's own copy and report. It takes the maps'
    own copies' place in `files`, in their file lists and in their lines (the ini's and the classic ones). A map it
    can't take (its own copy can't be read, or the pack's can't be written) keeps its own copy: the pack then works as
    before, and the map's introOwn says why. Returns {file: {stream, maps}}."""
    import hashlib
    paths.use('bake')
    import intro_chain
    import intro_copy
    groups = {}
    for p in parts:
        for stream, copy in p['intros']:
            if f'{copy}.upk' in p['files'] and f'{copy}.upk' in files:
                groups.setdefault(stream, []).append((p, copy))
    out = {}
    for stream, members in groups.items():
        name = intro_file(stream, record)
        maps, why = [], {}
        for p, copy in members:
            try:
                places = intro_copy.flight_places(files[f'{copy}.upk'][0], p['introActions'].get(stream) or [])
                events, unload = (p.get('introEnds') or {}).get(stream, ([], True))
                flights = intro_copy.flight_names(files[f'{copy}.upk'][0], events) if events else {}
                chain = intro_chain.copy_chain(files[f'{copy}.upk'][0], p['variant'])
                end = intro_chain.copy_end(files[f'{copy}.upk'][0])
                maps.append(dict(base=p['base'], variant=p['variant'], places=places, flights=flights, unload=unload,
                                 chain=chain, end=end))
            except Exception as error:                    # its own copy can't be read: it goes as it is
                why[p['variant']] = f'its own copy can\'t be read ({error})'
        report = dict(cases=[], left=[])
        src = cooked / f'{stream}.upk' if cooked is not None else None
        path = work / f'{name}.upk'
        try:
            if src is None or not src.is_file(): raise ValueError(f'the game install has no {stream}.upk')
            if maps:
                report = intro_copy.pack_copy(src, work / f'{name}.upk', maps)
                # its blocks the copy wrote compressed, as a build's are (F-266)
                compact = any((part.get('packageOptions') or {}).get('compact') for part, _ in members)
                if package_edit.compress_package(path, work / f'{name}.packed.upk', compact=compact)['written']:
                    path = work / f'{name}.packed.upk'
        except Exception as error:
            report = dict(cases=[], left=[])
            for m in maps: why[m['variant']] = f'the pack\'s copy could not be written ({error})'
        why.update({l['variant']: l['why'] for l in report['left']})
        inside = {c['variant'] for c in report['cases']}
        if inside:
            files[f'{name}.upk'] = (path, hashlib.sha256(path.read_bytes()).hexdigest())
            out[f'{name}.upk'] = dict(stream=stream, maps=[c['variant'] for c in report['cases']])
        for p, copy in members:
            if p['variant'] not in inside:
                p.setdefault('introOwn', []).append(dict(stream=stream, file=f'{copy}.upk', why=why.get(p['variant'], '')))
                continue
            files.pop(f'{copy}.upk', None)
            p['files'] = sorted({f for f in p['files'] if f != f'{copy}.upk'} | {f'{name}.upk'})
            for key in ('records', 'packLines'):
                p[key] = [mapsini.renamed_maps(line, {copy: name}) for line in p[key]]
            p.setdefault('introShared', []).append(dict(stream=stream, file=f'{name}.upk', instead=f'{copy}.upk'))
    return out


def _pack_record(projects, builds, request, parts, now, rng=None):
    """The pack's record for this export (packs.py): a saved pack's (request "pack": its folder), with its folder and
    number kept and its version raised, or a new one (request "name"), with a folder made from the name and a number
    no other saved record has."""
    zips = builds.output / PACKS
    asked = request.get('pack')
    author = request.get('author')
    if asked is not None:
        record = packs.resolve(projects.root, zips, asked) if isinstance(asked, str) else None
        if record is None: raise ProjectError(404, f'Not made: there is no saved pack {asked!r}.')
        record = dict(record)
    else:
        name = _safe(request.get('name') if isinstance(request.get('name'), str) else '') or (
            _safe(parts[0]['name']) if len(parts) == 1 else f'Map pack of {len(parts)}') or 'Map pack'
        record = dict(schema=packs.SCHEMA, schemaVersion=1, name=name, folder=packs.new_folder(projects.root, zips, name),
                      card=None, version=0, author='')
    if record.get('card') is None:
        taken = {r['card'] for r in packs.records(projects.root) if r.get('card') is not None}
        record['card'] = packs.draw_number(taken, rng or packs.random)
    if isinstance(author, str): record['author'] = _safe(author)
    record.update(version=int(record.get('version') or 0) + 1, projectFiles=request.get('projectFiles') is True,
                  maps=[dict(project=p['id'], name=p['name'], variant=p['variant'], mode=p['mode'],
                             **{k: p[k] for k in ('mapIdentity', 'loadoutArea', 'packageOptions') if k in p}) for p in parts],
                  exportedAt=now.isoformat(timespec='seconds'))
    record['zip'] = f'{record["folder"]} v{record["version"]}.zip'
    return record


def _pack(projects, builds, player, request, chosen, mode, now, work):
    import mapsini as dep
    from settings import game_kind
    _, _, read = _targets(player)
    game = read if read is not None else _targets(player)[0]
    lwr = game_kind(game) == 'lwr' if game is not None else False
    lines = _lines(game)
    if lines is None: raise ProjectError(409, 'Not made: the game install\'s DefaultMaps.ini can\'t be read, and the pack\'s config lines come from it.')
    lz_path = installs.config(game, installs.LZ)
    try: lz = dep.lines_of(lz_path.read_bytes()) if lz_path.is_file() else None
    except (OSError, ValueError): lz = None
    cooked = installs.cooked(game)
    now = now or datetime.datetime.now()
    stamp = now.strftime('%Y%m%d-%H%M%S')
    note = f'{installs.RECORD_NOTE}, {stamp[:8]}'
    parts, skipped, files = [], [], {}
    built, packed = {}, {}      # each file as its build has it (name: (file, sha256)); the pack's compressed copies
    # each project's files, lines and picture are staged on their own and join the pack only once the whole project
    # has passed, so a project left out leaves nothing in it (review finding 13)
    for project_id, name, m, folder, why, its in chosen:
        if m is None:
            skipped.append(dict(id=project_id, name=name, error=why))
            continue
        try:
            selected = m
            m, package_files = installs.read_package(folder)
            saved = _guarded_project(projects, project_id, selected, m)
            # a build on a map of the library of imported maps: the game has no record of its base to replace
            imported = bool((m.get('source') or {}).get('imported')) and not installs.base_records(lines, m['source']['map'])
            installs.check_independent(m, its)
            if imported: its = 'additional'
            plan = installs.rotation_plan(lines, m, note, its, lwr=lwr)
            in_pack = installs.rotation_plan(lines, m, note, its, pack=True, lwr=lwr)
            base, variant = m['source']['map'], m['variant']
            staged = {}
            for src, _, digest in package_files:
                if built.get(src.name, staged.get(src.name, (src, digest)))[1] != digest:
                    raise installs.InstallError(f'{src.name} is in two of the builds with different contents')
                staged[src.name] = (src, digest)
            as_built = dict(staged)
            staged = _compressed(m, staged, work, packed)
            # replacing: the base map's live records the build has records for are commented out (switch), the others
            # stay in use (keep, F-118); a map whose records the install comments out has none
            live = [l for l in lines if dep.is_record(l) and installs.same_map(dep.field(l, 'Name'), base)] if its == 'replace' else []
            stands = set(plan['standsFor'])
            paired = sorted({x['pairedSource'] for x in plan['missions'] if x.get('pairedSource')})
            switch = [dep.field(l, 'DisplayName') or '' for l in live if l.decode('latin-1') in stands]
            if paired:
                switch += [dep.field(l, 'DisplayName') for l in plan['standsFor'] if dep.field(l, 'Name') in paired]
            keep = [dep.field(l, 'DisplayName') or '' for l in live if l.decode('latin-1') not in stands]
            # the build's own landing lines, whatever the author's install holds of the variant (installed there, its
            # lines are in its file already); a build that sets none copies the base map's from that file
            zones = installs.variant_zones(lz or [], m, note)
            # the project's spawn rule (spawns plan, SP8): its ExcludeMaps lines, which the scripts add where the
            # target install has Long War's drop-in section
            exclusion = ([l.decode('latin-1') for l in spawnrules.exclusion_block(variant, installs.exclusion_note(note, m))]
                         if (m.get('config') or {}).get('dropInExclusion') else None)
            warnings = (['Its lighting is not baked (a quick build).'] if m.get('quick') else []) \
                + installs.mission_warnings(plan['missions'], base, its, lwr=lwr, kept=plan['kept'],
                                           imported=bool(plan.get('imported')))
            if its == 'replace' and 'loadoutArea' in m and any(
                    not (dep.field(line, 'DisplayName') or '').endswith(f" |{m['loadoutArea']}") for line in in_pack['block'][1:]):
                warnings.append('Replace keeps the original mission names and their area codes in LWR map packs. '
                                'Use Additional to keep the chosen Area of Operations.')
            # the picture on the mission screens (plan 4.6): the map's own, else the base map's lent by a Pictures
            # line, else none (a map that replaces its base map shows the base map's under LWR 3.00.00 beta 18)
            own = bool(m.get('picture'))
            library = None if own or not pictures.borrow_base(m) else pictures.base_library(cooked, base)
            ending = packs.picture_ending(variant)
            if ending:
                warnings.append(f'Its name holds "{ending}", which the game drops from a map\'s name before it looks for the '
                                'map\'s picture: under LWR the map shows no picture of its own or lent to it.')
            if m.get('pictureNote'): warnings.append(str(m['pictureNote']))
            if exclusion:
                warnings.append('The pack\'s ini can\'t carry its drop-in exclusion (LWR undoes a pack folder\'s config once it '
                                'has read its lines): Install.cmd adds the line to DefaultRandomSpawns.ini, and by hand the '
                                'README gives it.')
            for src, _, _ in package_files:
                if src.suffix.lower() == '.upk' and packs.package_guid(src) == bytes(16):
                    warnings.append(f'{src.name} has an all-zero GUID: LWR takes such a map file as missing and skips its lines.')
            mine = [l.decode('latin-1') for l in in_pack['block'] if pack_lines.parse_record(l) is not None]
            zone_lines = [l.decode('latin-1') for l in zones if pack_lines.parse_record(l) is not None]
            picture_lines = [f'Pictures=(Map="{variant}", Picture="{library}.{base}")'] if library else []
            # what Long War Rebalance is told of the map (the manifest's config.mapInfo: LWR 3.00.00 beta 17's map info)
            info_lines = [line for line in (m.get('config') or {}).get('mapInfo') or []
                          if (entry := pack_lines.parse_record(line)) and not pack_lines.is_workshop_info(entry)]
            # the pack's lines typed now: one the game can't read leaves this project out, with why (review finding 44)
            pack_lines.check_lines(mine + picture_lines + zone_lines + info_lines)
            part = dict(id=project_id, name=name, variant=variant, base=base, mode=its, quick=bool(m.get('quick')),
                        requiresLwr='loadoutArea' in m or bool(paired and lwr)
                        or bool(m.get('mapIdentity') and any(x.get('bomb') for x in plan['missions'])),
                        **{k: m[k] for k in ('mapIdentity', 'loadoutArea', 'packageOptions') if k in m},
                        pairedSources=paired, intros=_intros_of(m), introActions=_intro_actions(m), introEnds=_intro_ends(m),
                        revision=(m.get('project') or {}).get('revision'), buildVersion=m.get('editorVersion'),
                        buildId=m.get('buildId'), folder=folder,
                        files=sorted(src.name for src, _, _ in package_files),
                        records=[l.decode('latin-1') for l in plan['block']], switch=switch, keep=keep,
                        packLines=mine + picture_lines + zone_lines + info_lines, ownPicture=own,
                        pictureFrom=f'{library}.{base}' if library else None,
                        landingZones=[l.decode('latin-1') for l in zones] or None,
                        **({'mapInfo': info_lines} if info_lines else {}),
                        **({'dropInExclusion': exclusion} if exclusion else {}),
                        **({'ownZones': True} if (m.get('config') or {}).get('landingZonesFromProject') else {}),
                        # (its records after the game's map records, its zones at the end: the install script)
                        **({'imported': True} if imported else {}),
                        # the maps its pieces of other maps came from, for the record (no folder of this PC)
                        donors=[{k: d.get(k) for k in ('map', 'sha256', 'pieces')} for d in m.get('donors') or []],
                        # its packages compressed by the pack (_compressed): its own manifest's hashes are of them
                        # as built, pack.json's of them as packed
                        **({'compressedInPack': True} if not m.get('compressed') else {}),
                        warnings=warnings)
        except (OSError, ValueError, KeyError, TypeError, installs.InstallError) as error:
            skipped.append(dict(id=project_id, name=name, error=str(error)))
            continue
        built.update(as_built)
        files.update(staged)
        if request.get('projectFiles') is True:
            # A later save must not put a different identity beside the package checked above.
            part['savedProject'] = saved
        parts.append(part)
    if not parts:
        raise ProjectError(409, 'Not made: none of the chosen projects has a build to pack. '
                           + ' '.join(f'{s["name"]}: {s["error"]}' for s in skipped), skipped=skipped)
    shared, project_data = _project_files(projects, request, parts)
    # the pack's mode: its maps' own, or "mixed" when some replace and some are added
    mode = parts[0]['mode'] if len({p['mode'] for p in parts}) == 1 else 'mixed'
    try: record = _pack_record(projects, builds, request, parts, now)
    except packs.PackError as error: raise ProjectError(409, f'Not made: {error}')
    name, pack_folder = record['name'], record['folder']
    pack_name = '%s v%d%s' % (name, record['version'], ' by %s' % record['author'] if record.get('author') else '')
    # one copy of each landing intro for all the maps, in place of each build's own (F-142); the lines then stream it
    intro_files = _shared_intros(parts, files, work, record, cooked)
    # Only the folder INI carries diagnostics. Keep gameplay settings, classic records and shared intros intact.
    # Saved packs can come from old ZIPs whose titles predate the name restrictions.
    title = name if name and _safe(name) == name else pack_folder
    for part in parts:
        part['packLines'].extend(pack_lines.workshop_lines(part['variant'], title, record['version'],
                                                           part['revision'], part['buildVersion']))
    try: ini_data, ini_lines = _ini(parts, pack_name)
    except ValueError as error: raise ProjectError(409, f'Not made: the pack\'s {pack_lines.INI_FILE} could not be written ({error}).')
    # nothing in the folder the game would merge into its config but the pack's ini (a build holds map packages only)
    if any(n.lower().endswith(('.ini', '.int')) for n in files):
        raise ProjectError(500, 'Not made: a build of the pack holds a config file, which the game would merge into its own.')
    notes = _pack_notes(ini_lines, files, cooked, pack_folder)
    in_folder = sorted(list(files) + [pack_lines.INI_FILE, 'README.txt'], key=str.lower)
    described = dict(schema=PACK_SCHEMA, schemaVersion=3, editorVersion=VERSION, name=name, mode=mode,
                     **({'requiresLwr': True} if any(p['requiresLwr'] for p in parts) else {}),
                     id=pack_folder, folder=pack_folder, pack=record, root=f'{COOKED}/{pack_lines.FOLDER}',
                     ini=dict(file=pack_lines.INI_FILE, lines=ini_lines),
                     oldCard='LWRMapPack_%04d.upk' % record['card'],
                     madeAt=now.isoformat(timespec='seconds'), game=kind_label(game) if game is not None else None,
                     maps=[{**{k: p[k] for k in ('id', 'name', 'variant', 'base', 'mode', 'quick', 'revision', 'buildId', 'files',
                                              'records', 'switch', 'keep', 'landingZones', 'donors', 'warnings', 'packLines',
                                              'ownPicture', 'pictureFrom')},
                           **({'pairedSources': p['pairedSources']} if p.get('pairedSources') else {}),
                           **({'ownZones': True} if p.get('ownZones') else {}),
                           **{k: p[k] for k in ('mapIdentity', 'loadoutArea', 'packageOptions') if k in p},
                           **({'imported': True} if p.get('imported') else {}),
                           **({'mapInfo': p['mapInfo']} if p.get('mapInfo') else {}),
                           **({'introShared': p['introShared']} if p.get('introShared') else {}),
                           **({'introOwn': p['introOwn']} if p.get('introOwn') else {}),
                           **({'compressedInPack': True} if p.get('compressedInPack') else {}),
                           **({'dropInExclusion': p['dropInExclusion']} if p.get('dropInExclusion') else {})} for p in parts],
                     files={n: digest for n, (_, digest) in sorted(files.items())},
                     folderFiles=in_folder, introFiles=intro_files, notes=notes,
                     **({'projects': shared} if shared else {}))
    target = builds.output / PACKS / record['zip']
    # no text of the pack names a folder of this computer: each build's manifest goes as its public fields, and every
    # text the pack writes is scrubbed of the folders the editor knows (review finding 14); the editor projects, when
    # asked for, go byte for byte as saved
    scrub = scrubber(dict(builds=builds.output, projects=projects.root, cache=getattr(builds, 'cache', None), game=game,
                          install=_targets(player)[0], temp=tempfile.gettempdir(), home=Path.home()))
    members = _write_zip(target, described, parts, files, ini_data, project_data, scrub)
    if scrub.unknown:
        notes.append(f'{scrub.unknown} text{"s" if scrub.unknown > 1 else ""} of the pack named a folder of this computer '
                     'that the editor was not told of: <folder> or <user> stands in its place in the zip.')
    packs.save(projects.root, record)
    return dict(zip=str(target), name=name, mode=mode, size=target.stat().st_size, folder=pack_folder, card=record['card'],
                version=record['version'], notes=notes, packageFiles=members,
                packageBytes=sum(row['bytes'] for row in members), zipPackageBytes=sum(row['packed'] for row in members),
                packed=[dict(id=p['id'], name=p['name'], variant=p['variant'], mode=p['mode'], warnings=p['warnings']) for p in parts],
                skipped=skipped, projects=[s['file'] for s in shared])


def _project_files(projects, request, parts):
    """The packed maps' editor projects, when the request asks for them: ([one entry per project for pack.json],
    {file name: bytes}), each saved file as it is on disk, for projects/, its map picture beside it."""
    shared, project_data, names = [], {}, set()
    if request.get('projectFiles') is not True: return shared, project_data
    for p in parts:
        try: document, data, digest, path = p.pop('savedProject', None) or projects.capture(p['id'])
        except ProjectError as error:
            p['warnings'].append(f'Its editor project is not in the pack: {error.message}')
            continue
        # The archive stays flat. Two projects from different folders may have the same file name.
        original, n = path, 1
        while path.name.casefold() in names:
            n += 1
            path = original.with_name(f'{original.stem} ({n}){original.suffix}')
        names.add(path.name.casefold())
        project_data[path.name] = data
        entry = dict(id=p['id'], name=p['name'], file=path.name, revision=document.get('revision'),
                     buildRevision=p['revision'], sha256=digest)
        picture = pictures.project_picture(projects, document)
        if picture is not None:
            try:
                project_data[pictures.beside(path).name] = picture.read_bytes()
                entry['picture'] = pictures.beside(path).name
            except OSError: pass
        shared.append(entry)
    return shared, project_data


def _ini(parts, pack_name):
    """The pack's XComLWRMapPacks.ini (pack_lines.ini_text), each map's lines under a comment naming it: (its bytes,
    its lines in the file's order without their +), read back with no problem the game would meet."""
    groups = []
    seen = {}
    for part in parts:
        independent = bool(part.get('mapIdentity'))
        if independent:
            label = f"{part['variant']}: {part['name']}, independent map, Additional"
        else:
            how = 'in its place' if part['mode'] == 'replace' else 'beside it'
            label = f"{part['variant']}: {part['name']}, a variant of {part['base']}, {how}"
        for line in part['packLines']:
            record = pack_lines.parse_record(line)
            if not record or record.kind != 'Maps':
                continue
            display = record.fields.get('DisplayName', '')
            key = display.lower()
            if key in seen and (independent or seen[key]):
                raise ValueError(f'Two maps would share "{display}". Give the independent map a different title.')
            seen[key] = independent
        groups.append((label, part['packLines']))
    notes = ['Made with the XCOM Map Workshop %s for Long War Rebalance 3.00.00 beta 18 or later.' % VERSION,
             'Its folder goes into XEW\\XComGame\\CookedPCConsole\\%s; to take the pack out, delete the folder.' % pack_lines.FOLDER,
             'These lines may be edited: a change takes effect at the next game start.']
    data = pack_lines.ini_text(groups, pack_name, notes)
    held = pack_lines.read_ini(data)
    if held['problems']: raise pack_lines.LineError('; '.join(held['problems']))
    return data, held['lines']


def _pack_notes(ini_lines, files, cooked, pack_folder):
    """The export's notes on the pack as a whole: the ini's own (a key LWR passes over), two map lines LWR takes for
    one (a DisplayName and a ShipType they share: the later is used), and a map file whose name another file in the
    install the editor reads has, outside this pack's own folders (the game uses one of two files of a name)."""
    _, notes = pack_lines.check_lines(ini_lines)
    seen, shared = set(), []
    for line in ini_lines:
        record = pack_lines.parse_record(line)
        if record.kind != 'Maps': continue
        display = record.fields.get('DisplayName', '')
        key = (display.lower(), pack_lines.ship_number(record.fields.get('ShipType', 0)))
        if key in seen and display not in shared: shared.append(display)
        seen.add(key)
    notes += [f'Two lines of the pack have the display name "{d}" and one ShipType: LWR uses the later one alone.' for d in shared]
    same = packs.same_names(cooked, [n for n in files if n.lower().endswith('.upk')],
                            own=[f'{pack_lines.FOLDER}/{pack_folder}', pack_folder])
    for file, where in same.items():
        notes.append(f'{file} is also in {", ".join(where)} of the game install the editor reads: the game uses one of two '
                     'files of a name.')
    return notes


def _write_zip(target, described, parts, files, ini_data, project_data, scrub):
    """The pack's zip written beside its place and put there whole (review finding 46: nothing is left of one that
    failed part-way)."""
    temp = target.with_suffix('.zip.tmp')
    there = f'{COOKED}/{pack_lines.FOLDER}/{described["folder"]}'
    try:
        with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('README.txt', scrub(pack_readme(described, parts)).encode('latin-1', 'replace'))
            z.writestr('pack.json', json.dumps(scrubbed(described, scrub), indent=1) + '\n')
            z.writestr('Install.cmd', pack_scripts.INSTALL_CMD)
            z.writestr('Uninstall.cmd', pack_scripts.UNINSTALL_CMD)
            z.writestr('pack-tools/pack.ps1', pack_scripts.PS1)
            z.writestr(f'{there}/{pack_lines.INI_FILE}', ini_data)
            z.writestr(f'{there}/README.txt', scrub(folder_readme(described, parts)).encode('latin-1', 'replace'))
            members = []
            for n, (src, _) in sorted(files.items()):
                z.write(src, f'{there}/{n}')
                info = z.getinfo(f'{there}/{n}')
                members.append(dict(file=n, bytes=info.file_size, packed=info.compress_size))
            for p in parts:
                readme, manifest = p['folder'] / 'README.txt', p['folder'] / 'manifest.json'
                if readme.is_file():
                    z.writestr(f'packages/{p["variant"]}/README.txt', scrub(readme.read_bytes().decode('latin-1')).encode('latin-1'))
                if manifest.is_file():
                    z.writestr(f'packages/{p["variant"]}/manifest.json',
                               json.dumps(public_manifest(json.loads(manifest.read_text(encoding='utf-8')), scrub), indent=1) + '\n')
            for n, data in sorted(project_data.items()):
                z.writestr(f'projects/{n}', data)
        atomic_files.replace(temp, target)
        return members
    except OSError as error:
        raise ProjectError(500, f'Not made: the zip could not be written ({error}).')
    finally:
        temp.unlink(missing_ok=True)


def pack_list(projects, builds):
    """GET /manager/packs.json: the saved packs and those found only as zips (packs.listing), each map marked
    `missing` when its project is no longer in the projects folder."""
    with projects.lock:
        known = {s['id']: (doc.get('mapIdentity'), doc.get('loadoutArea')) for s, doc in projects.listing() if doc is not None}
    out = []
    for record in packs.listing(projects.root, builds.output / PACKS):
        maps = []
        for item in record['maps']:
            key = item.get('project')
            row = dict(item, missing=key not in known)
            if key in known and (item.get('mapIdentity'), item.get('loadoutArea')) != known[key]:
                row['identityChanged'] = True
            maps.append(row)
        out.append(dict(record, maps=maps))
    return dict(packs=out, folder=str(builds.output / PACKS))


def pack_forget(projects, builds, folder):
    """DELETE /manager/packs/<folder>: the pack's record removed (its zips stay)."""
    if not packs.forget(projects.root, folder): raise ProjectError(404, 'There is no saved pack of that name.')
    return pack_list(projects, builds)
