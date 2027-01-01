"""The editor's Build (first-editor plan, section 7; slice E4): a saved project to a finished variant package, with
its lighting baked. It never touches a game install: the game install (LWR, or plain Enemy Within) is only read, for
the pristine base map and its config lines. Installing a package somewhere is a separate step (the editor's Install
in game, installs.py, or a modder's own, from the package's README). The install's DefaultMaps.ini is read as it
has it: what the editor installed into it is taken out (installs.maps_text).

  python -B tools/editor/build.py <project file | project id or name> [--cache <viewer cache>] [--output <builds folder>]
      [--radius 1024] [--lwr <install>] [--udk <UDK 2011-09>] [--family other ...] [--quick] [--work <folder>]
      [--compact | --no-compact | --no-compress] [--paint-256 | --no-paint-256]

--quick is the editor's Build with Bake the lighting off (its default): the edit made in the map exactly as a full
build makes it, but its lighting not baked (stage 4 without the relight), in seconds instead of minutes. Pathing, cover
and line of sight in the game are a full build's; the lighting is not right (the copies keep their originals' lighting
and cast no shadows, and deleted or moved pieces leave their shadows behind). Its package replaces the project's last
one, as any build's does, and its manifest says `quick`.

--family builds a family the compiler doesn't build for every project (compiler.FAMILIES), for an experiment's build;
its choices are the families still switched off, which today is only `other` (the classes with no family of their
own). EXP-22 built ladders with --family ladder, EXP-23 doors with --family door, EXP-24 cars and vans with --family car
and --family van and EXP-26 run 1 lights with --family light, before each family was switched on for every project.
Fracturing pieces and physics props were switched on without one (9 November 2026; EXP-28 has their game runs).

Folders default to the editor's settings (tools/viewer/settings.py: projects, output, lwr, imported, and udk, which
only a patch needs) and the main viewer cache. A base map the install has no file of is looked for in the library of
imported maps (--imported, tools/viewer/map_sources.py): its records, landing zones and MiniMods lines are its own
where the install has none, its streams the install's or its folder's, and the stages read a copy of it in the work
folder (Build.library_base). Where Windows' long paths are off (the usual), a build whose files would
pass its 260 characters stops before its first stage, saying by how many (Build.check_paths, error code
path-too-long). Stages, each logged in the build's work folder (<output>/.work/<Variant>-<stamp>/logs;
--work gives another, and a prefab test's Build works in the test's own folder: Build.work_folder):
1. Snapshot: the project (its saved revision, read once; the manifest's project.sha256 names its bytes), the viewer
   export of its source map (by the project's SHA-256), and the base map from the game install, which must have that
   SHA-256. The server's builds read a snapshot it captured (--saved-file names the project's own file), with the map
   picture the project names beside it (project.picture.png): Build.find_picture.
2. Compile: tools/editor/compiler.py with --stream-only, split (native_edit.native_split): copies of every class the
   compiler builds (native_edit.NATIVE_CLASSES: scenery, props, destructibles, collectibles, fracturing pieces and
   physics props; and every assembly's parts) are
   made in the variant map itself (native-copies.json), and so are their groups that break together, linked in the
   map; hidden pieces are taken out of it. So a project the compiler accepts leaves the patch nothing. What would be
   left for it (copies of a class built only by the copier, and the groups they break with) waits for later
   milestones. Refused when there is nothing to build from (the document's schema, its source map, its names, an
   export without the light data or the tile grid the edit needs), or when the project changes nothing (has_work: its
   own missions list or a map picture is a change); a piece, or a part of the document, that can't be built is left
   out and named (the compile stage's leftOutPieces, the manifest's leftOut: a malformed group, building, landing
   zone, map size, spawn rule or missions entry among them), and the rest builds.
3. Patch: tools/patch/patchtool.ps1 build (-Force, so a rebuild replaces the project's last authoring package, which
   patchtool backs up) and cook, in UDK from the settings, with patchtool's work folder in the builds folder
   (<output>/.work/patchtool) and the original maps read from the game install (-Lwr). Skipped when the patch has
   nothing to do, which is every project the compiler accepts today: then the variant streams no patch, and UDK isn't
   run. The udk setting is optional: a build that would need a patch without it is refused with what to set.
4. Light: with copies, hides or light edits made in the map, tools/bake/native_copy.py --bake on the pristine base
   map: each copy a new actor (its own lighting textures, a fresh name and net indices), in the tiles (seeds and a
   rebuild volume), the cover blocks made (tools/bake/cover_blocks.py: hidden level actors on box meshes, from a
   recipe), the light edits made (tools/bake/native_lights.py: lights deleted, changed, added, generated glow
   lights following their pieces; private/plans/done/editor-lights-plan.md, 4.3), then tools/bake/relight.py with the copies,
   the light edits' before and after lights and the patch's spec (--edit-spec). Without, relight.py alone with the spec.
   A calculation that changes no texel (a disabled light added, say) is a valid build: the map keeps the original's
   lightmaps, the stage and the manifest say lightingUnchanged, and there is no texture cache. So is a project that
   changes nothing in the map's light (landing-zone lines, a spawn rule, a larger grid alone or with a mission's
   objects moved in their stream): no relight runs, and the map is the one a quick build makes.
   Hidden pieces stop casting shadows, copies cast them at their poses, a copy made in the map is lit for where it
   stands, and every texture-lightmapped component within --radius of the edit is relit as a change on the original
   bake (--receivers-near). Writes, in the work folder, the variant map and its texture cache, <Variant>_Lighting.tfc,
   which never leaves the work folder (step 5 puts its lightmaps inside the map; cache_name: the
   name added to the map's name table first, by native_copy.py's growing write, or for the relight alone by a named
   copy of the map in the work folder: Build.named_base; until 16 November 2026 it was Lighting_<n>, n from the
   variant's name). A quick build runs native_copy.py without --bake (Build.edit_unbaked): the same edit, no relight,
   no texture cache.
5. Seeds: the patch's seed plan (patchtool's seed-plan-built.tsv) is applied to the relit map
   (tools/upk/seed_map.py apply), so the copier's copies block and give cover on tiles the map left empty (F-29).
   Then the project's map picture, if it has one (tools/viewer/pictures.py keeps the file, 512 x 256), is written
   into the map as its top-level Texture2D `MapPicture` (tools/bake/map_frame.py: DXT1, as the game's own map
   pictures), in quick and full builds alike. Long War Rebalance 3 shows it on the
   mission screens; plain Enemy Within and earlier Long War versions look for no such object. A project that names
   a picture whose file is not on this computer builds without one and says so (a note: the stage, the manifest's
   pictureNote and the README). A changed picture is a change of the project like any other: the build is an
   ordinary one, with no shortcut that redoes the picture alone (which inputs of the last build still hold is not
   recorded, so "only the picture changed" can't be told safely).
   Last, the relight's lightmaps go inside the map (tools/bake/inline_lighting.py, Build.lighting_inside; EXP-86):
   every texture that names the build's cache holds all its mips inline, NeverStream, and the package ships no
   texture cache. The game finds a .tfc only in CookedPCConsole itself (F-140), so a map that carries its own lighting
   goes anywhere a map can, a map pack's folder included; its lightmaps stay in memory while the map is loaded.
   Every build does it, since 19 November 2026; a map that can't take its lightmaps in fails the build, saying why (no
   build ships a texture cache since 22 November 2026). A package built before 19 November has its
   <Variant>_Lighting.tfc (or Lighting_<n>.tfc) beside the map: the installs and the map pack refuse it until it is
   built again (installs.read_package).
6. Package: the intro and stream copies made, then, last, every package of the folder compressed (Build.compress,
   package_edit.compress_package; F-266): each block an edit or a stage wrote is a literal LZO run until here, so a
   built map was several times the game's; the pass compresses them in the game's own LZO and leaves the game's
   blocks as they are, the bytes no export and no table covers set to zero first (old tables and old copies of
   objects a stage wrote again, F-274): 77.4 MB to 36.9 MB on a full build of URB_Bar with 330 copies, in about 6 s.
   Quick builds too; --no-compress leaves it out (the manifest then has no `compressed`). Then <output>/<Variant>/,
   as the plan's variant package:
     CookedPCConsole/<Variant>.upk          the base map with the edit's copies, relit and seeded, under the
                                            variant's name, with the project's map picture and its baked lightmaps
                                            inside it (manifest: lightingInside; cache None)
     CookedPCConsole/<EditPatch>.upk        the cooked edit patch (hides, the copier's copies), if there is one
     CookedPCConsole/<Intro>_<Variant>.upk  the base map's intro (CIN_DropshipIntros, CIN_FastropeIntros, or the
                                            alien bases' CIN_TP05A_EnteringAlienBase) with its scene under the
                                            variant's name (tools/bake/intro_copy.py, F-45, F-76), one for each intro
                                            its records stream
     CookedPCConsole/<Patch>_<Variant>.upk  a streamed patch of the base map without the pieces the edit takes out of
                                            it (tools/bake/stream_copy.py: a moved or deleted ladder's hidden helper
                                            in patch_bar), one for each such patch; and a mission's stream with the
                                            objects the project moves moved in place (mission types plan, Part E),
                                            streamed by that mission's records alone
     README.txt                             what it is, where the files go, the config lines to add
     manifest.json                          project and revision, source map hash, names, files and hashes, streams,
                                            config lines, each stage's result, tool hashes, whether it is a quick
                                            build, how long the project's last full and quick builds took, and which
                                            built actor each copied piece became (builtActors). A build that relit
                                            the map also records the components it relit
                                            (relitComponents) and the project as built (asBuilt), by which the
                                            editor lights the pieces still as built from its own lightmaps
                                            (tools/viewer/build_light.py), and with placed models each one's meshes
                                            and their light layouts (modelLight: Build.model_light)
   The package is written beside the old one and swapped in last, so a failed build leaves the last good package as
   it was. No zip is made (until 10 November 2026 one was, <output>/<Variant>.zip: a build takes an earlier one away).

The config lines are the game install's own, renamed: each of the base map's DefaultMaps.ini records (one per mission
it serves: most maps have several) under the variant's name, out of rotation, with the patch (if any) streamed in
its lowest free slot and the intro and stream copies in place of the originals (the manifest's replaceStreams); its
landing zones (DefaultLZMutator.ini); its DefaultMiniMods.ini rules. A record's own mission streams (a bomb's,
say) stay as they are, placed for the original map, unless the project moves their objects: then the record streams
the variant's copy (<Stream>_<Variant>.upk), and the base map's tiles under a moved solid piece are rebuilt where it
stood and seeded and rebuilt where it stands (the native edit's streamTiles). The last two files are Long War's: an install without them (plain
Enemy Within) gets neither, and its variant lands as the map's own landing zones say. The records' display names end
in " |0" where the install's do (LWR's do; plain EW's don't).
"""
import argparse
import ast
import contextlib
import dataclasses
import datetime
import functools
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'upk'))
if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
import atomic_files  # noqa: E402
import builds as build_runs  # noqa: E402
import compiler  # noqa: E402
import decomp  # noqa: E402
import folder_scrub  # noqa: E402
import installs  # noqa: E402
import kismet_talk  # noqa: E402
import made_store  # noqa: E402  (tools/bake, on the path from compiler's import)
import build_materials  # noqa: E402
import made_materials  # noqa: E402  (tools/viewer)
import map_identity  # noqa: E402
import map_sources  # noqa: E402
import maplist  # noqa: E402
import mapsini  # noqa: E402
import missions as mission_kinds  # noqa: E402
import new_map_ground  # noqa: E402
import council_pairs  # noqa: E402
import outputnames  # noqa: E402
from outputnames import intro_kind  # noqa: E402
import pictures  # noqa: E402
import procs  # noqa: E402
import publication  # noqa: E402
import rope_intro  # noqa: E402
import spawnrules  # noqa: E402
import spawns  # noqa: E402
import settings as settings_module  # noqa: E402
from game_files import lwr_file  # noqa: E402
from projects import ID as PROJECT_ID, ProjectError, ProjectStore  # noqa: E402
from version import VERSION  # noqa: E402
# The modules one stage of a Build needs (the shell, the relight's lightmap writer, the map picture's writer, the
# streams' copier...) are imported in that stage's function, not here: none is loaded once the imports above have run,
# so an import here would load it earlier, in every process that imports the Build, and many Builds never reach the
# stage (a quick Build has no relight; most projects move no landing and no mission object).

SCHEMA ='xcom-map-workshop/variant-package'
SCHEMA_VERSION = 1
MODEL_LIGHT_VERSION = 1     # the manifest's modelLight (Build.model_light; research/editor-contracts.md 26.6)
PATCHTOOL = TOOLS / 'patch' / 'patchtool.ps1'
RELIGHT = TOOLS / 'bake' / 'relight.py'
NATIVE_COPY = TOOLS / 'bake' / 'native_copy.py'
TRANSPLANT = TOOLS / 'bake' / 'transplant.py'
SHELL = TOOLS / 'bake' / 'shell.py'
# the export generation a Build needs: one with the light and generated-light metadata (editor lights plan, 4.1 and
# 9.3), the compiler's own minimum
EXPORT_MINIMUM = compiler.EXPORT_MINIMUM
# the native edit's lanes of effects, ambient sounds and lens flares (compiler.native_split; native_copy.py makes them)
EFFECT_LANES = ('effects', 'sounds', 'flares')
LEFT_OUT_SHOWN = 100        # how many left-out pieces the compile stage names (the report file has them all)
OTHER_SHOWN = 20            # how many pieces the light stage names whose lightmaps the relight's writes reached
# what a quick build does with light edits (editor lights plan, 4.3): made in the map, not baked; the editor's build
# panel can show the same text beside Bake the lighting
QUICK_LIGHTS = ('Its light edits are made in the map but not baked: a deleted light\'s pool stays on the baked '
                'surfaces; a changed or moved light leaves its old pool baked where it was, and only what the game '
                'lights live (soldiers, aliens and other moving things) takes the edited light; an added light has no '
                'baked light of its own, so the surfaces it reaches show only what the game lights live; glow lights '
                'that follow their glowing pieces light soldiers and aliens at the new place, but the old glow stays '
                'baked where it was and the new place gets none.')
INTRO_COPY = TOOLS / 'bake' / 'intro_copy.py'
PICTURE_FORMAT = 'DXT1'
PICTURE_MISSING = ('the project names a map picture whose file is not on this computer (%s): the map is built '
                   'without a picture of its own. Choose the picture again in Map picture, save and build again')
PICTURE_FAILED = ('the map picture could not be written into %s (%s): the map is built without a picture of its own. '
                  'Choose the picture again in Map picture, save and build again')
STREAM_COPY = TOOLS / 'bake' / 'stream_copy.py'
# the tools the Build runs, each as a process of its own (the modules it imports itself are found from build.py's
# imports: tool_modules)
RUN_TOOLS = (NATIVE_COPY, RELIGHT, INTRO_COPY, STREAM_COPY, TRANSPLANT, SHELL)
# the streamed intros whose Kismet picks its scene by the map's exact name (intro_copy.py): the Skyranger and fast-rope
# landings (F-45) and the alien bases' entrance (F-76; Temple Ship's arrival names no map). A variant gets its own copy.
INTROS = outputnames.INTROS
LANDINGS = outputnames.LANDINGS
RADIUS = 1024.0
LOG_TAIL = 40       # the lines of a failing tool's log read for the pieces it names (Build.untried_named)
PREFAB_TEST_WORK = 'w'      # a prefab test's work folder, in the test's own folder (Build.work_folder)
# Windows' path limit (MAX_PATH, 260 with the closing nul) for a file, and for a folder, which is made only when an 8.3
# name (12 characters) still fits after it: what the Build's files must keep to where long paths are off (long_paths;
# Build.check_paths, KB-12)
PATH_LIMIT, FOLDER_LIMIT = 259, 247
PREVIEW_ACTOR = 32          # the longest actor name a relight preview is named by (28 in the game's maps)
# a decoded map the Build keeps in its work folder (decomp.py: <SHA-256>.unpacked, written as <name>.<pid>.tmp)
UNPACKED_NAME = '%s.unpacked.%s.tmp' % ('0' * 64, '0' * 6)
EOL = '\r\n'


class BuildError(Exception):
    """Why a build failed. `code`, when given, says which failure it is to the editor's build runner (main prints it
    on a "build failed code:" line before the reason; tools/viewer/builds.py keeps it as the job's errorCode)."""
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def imported_names(path):
    """The modules the Python file `path` imports by absolute name (`import x.y` gives x, `from x import y` gives x),
    wherever the statement stands (a stage's late import in a function too): its syntax tree's statements, read
    without walking every expression."""
    def statements(body):
        for s in body:
            yield s
            for field in ('body', 'orelse', 'finalbody'):
                yield from statements(getattr(s, field, None) or [])
            for part in (getattr(s, 'handlers', None) or []) + (getattr(s, 'cases', None) or []):
                yield from statements(part.body)
    for s in statements(ast.parse(Path(path).read_text(encoding='utf-8')).body):
        if isinstance(s, ast.Import):
            yield from (a.name.split('.')[0] for a in s.names)
        elif isinstance(s, ast.ImportFrom) and s.level == 0 and s.module:
            yield s.module.split('.')[0]


@functools.lru_cache(maxsize=None)
def imported_modules(roots, folders):
    """The files of `folders` (a tuple) that the files `roots` (a tuple) import, and theirs, found from their import
    statements (imported_names; a module is the first of `folders` holding <name>.py), as the release finds its
    modules: a sorted tuple, the roots that lie in `folders` among them. Worked out once a process (a Build is a
    process of its own; the tests run a hundred Builds in one)."""
    seen, todo = set(), list(roots)
    while todo:
        path = todo.pop()
        if path in seen:
            continue
        seen.add(path)
        for name in imported_names(path):
            todo += [p for p in (f / ('%s.py' % name) for f in folders) if p.is_file()][:1]
    return tuple(sorted(p for p in seen if p.parent in folders))


def editor_modules():
    """build.py and the modules of tools/editor it imports, and theirs: the compiler, the modules split off it and
    game_files (imported_modules). The manifest's `tools` names each (with its SHA-256), so a module split off the
    compiler later is named with no list to keep. build.py first, the rest by name."""
    own = HERE / 'build.py'
    return [own] + [p for p in imported_modules((own,), (HERE,)) if p != own]


def tool_modules():
    """The modules of tools/bake and tools/upk that make a package: the tools the Build runs (RUN_TOOLS), what
    build.py imports of the two folders itself (the seeder, the named copy's growing writer, the map picture's writer,
    the inline lighting...), and everything they import of the two (imported_modules), sorted. The manifest's
    `tools` names each with its SHA-256, so a module a tool takes on later is named with no list to keep (a hand list
    did until 21 November 2026, and left out the shell, the copy tool's makers and the relight's own modules)."""
    return imported_modules((HERE / 'build.py',) + RUN_TOOLS, (TOOLS / 'bake', TOOLS / 'upk'))


def long_paths():
    """Whether this process can open paths past Windows' 260 characters (Windows 10's LongPathsEnabled, which this
    Python honours; the Build's tools run on the same Python): then the Build has no path limit to keep to. True off
    Windows."""
    if sys.platform != 'win32':
        return True
    try:
        import ctypes
        enabled = ctypes.windll.ntdll.RtlAreLongPathsEnabled
        enabled.restype = ctypes.c_ubyte
        return bool(enabled())
    except (AttributeError, OSError):
        return False


# lightmaps inside one built map worth a warning (smaller built maps plan, decision D4; EXP-86 played 135 MB)
LARGE_LIGHTMAPS = 100 * 1000 * 1000


def cache_name(variant):
    """The variant's texture cache: <Variant>_Lighting (outputnames.cache_name), its own as its map name is, so a
    rebuild replaces its own. The name is added to the map's name table before the relight writes it (native_copy.py,
    Build.named_base). Until 16 November 2026 it was Lighting numbered from a hash of the variant's name (Lighting_<n>):
    a package built then keeps it until it is built again."""
    return outputnames.cache_name(variant)


def lightmaps_held(path):
    """What the built map at `path` holds of lightmaps inside it (tools/bake/lighting_size.py inside: textures, bytes,
    cached, whole)."""
    paths.use('bake')
    import lighting_size
    return lighting_size.inside(path)


def unread_texels(path):
    """The lighting texels no record reads in the built map at `path`, as new bytes of its mips with them at zero
    (tools/bake/unread_texels.py plan): ([(logical offset, bytes)], {textures, whole, bytes})."""
    paths.use('bake')
    import unread_texels as texels
    return texels.plan_file(path)


def compress_package(src, dst, texels=(), *, compact=False):
    """dst: the package `src` with the bytes nothing reads at zero (no export or table covers them; and `texels`, the
    lighting texels no record reads: unread_texels.plan) and every literal block compressed
    (package_edit.compress_package; F-266, F-274): {blocks, compressed, unread, zeroable, before, after, written,
    seconds, unreadNote where the unread bytes were left}. Nothing is written when nothing would change."""
    import package_edit
    return package_edit.compress_package(str(src), str(dst), texels, parallel=True, compact=compact)


class NotNamed(Exception):
    """No texture of the map names the cache (inline_lighting.NotNamed): nothing to put inside."""


def inline_map(src, dst, cache, tfc):
    """dst: the map `src` with the lightmaps of its cache `cache` (the file `tfc`) inside it (inline_lighting.inline):
    {cache, textures, mips, bytes, sha256}. NotNamed when no texture of the map names the cache; another error when it
    can't be done (the map is then left as it is)."""
    paths.use('bake')
    import inline_lighting
    try:
        return inline_lighting.inline(src, dst, cache, tfc, echo=lambda *_: None)
    except inline_lighting.NotNamed as error:
        raise NotNamed(str(error)) from None


def owned_folder(output, variant, project_id):
    """The builds folder's entry for `variant` (its name in any case), or None when there is none. A BuildError when
    it is there and is not a build of this project: a build replaces only its own project's last package (its
    manifest names the same project id), never another project's or a folder that is no build."""
    found = outputnames.find_ci(output, variant)
    if found is None:
        return None
    m = outputnames.read_manifest(found) if found.is_dir() else None
    owner = (m.get('project') or {}).get('id') if m else None
    if project_id and owner == project_id:
        return found
    what = ('the build of another project (%s)' % ((m.get('project') or {}).get('name') or owner) if owner
            else 'no build of this project (it has no readable manifest naming it)')
    raise BuildError('%s in the builds folder is %s; the build leaves it as it is. Save the project under a new name '
                     '(Save as) to build it under another, or move that folder away' % (found, what))


@contextlib.contextmanager
def publish_lock(output, variant, wait=publication.PUBLISH_WAIT):
    """One build at a time puts a variant's package in place, and no reader copies it meanwhile (the server's builds,
    its readers and a command line's build): the variant's guard, a lock the operating system holds for its holder
    (publication.guard; until 16 November 2026 a lock file taken over by its age)."""
    try:
        with publication.guard(output, variant, wait):
            yield
    except publication.Busy as error:
        raise BuildError(str(error))


def _previous_manifest(manifest, project_id):
    """Read the package being replaced once for timing, asset and disk measurements."""
    if not isinstance(manifest, dict):
        try:
            manifest = json.loads(Path(manifest).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return {}
    project = manifest.get('project') if isinstance(manifest, dict) else None
    return manifest if isinstance(project, dict) and project.get('id') == project_id else {}


def last_times(manifest, project_id):
    """How long the project's last full build and last quick build took ({'full': s, 'quick': s}, either or both), from
    the package a build replaces, so the editor's estimate for each kind survives a build of the other. A package of
    another project (the same variant name: never, but its manifest says) gives nothing; one from before quick builds
    gives its `seconds` as the full build's."""
    m = _previous_manifest(manifest, project_id)
    times = m.get('times')
    if isinstance(times, dict):
        return {k: v for k, v in times.items() if k in ('full', 'quick') and isinstance(v, (int, float))}
    return {} if m.get('quick') or not isinstance(m.get('seconds'), (int, float)) else {'full': m['seconds']}


def last_weight(manifest, project_id):
    """What the user's assets added to the package a build replaces ({disk, memory}: its `assetWeight`'s totals, none
    when it placed none), for the Build window's change since the last build; None for a package of another project
    or none."""
    m = _previous_manifest(manifest, project_id)
    if not m:
        return None
    table = m.get('assetWeight') if isinstance(m.get('assetWeight'), dict) else {}
    return {k: int(table.get(k) or 0) for k in ('disk', 'memory')}


def find_project(arg, projects):
    """A project file given as a path, or the file of the project with this id or name in the projects folder."""
    path = Path(arg)
    if path.suffix.lower() == '.json' or path.is_file():
        return path
    store = ProjectStore(projects)
    try:
        if PROJECT_ID.fullmatch(arg):
            return store.path(arg)
        named = [p for p in store.list() if not p.get('error') and (p.get('name') or '').casefold() == arg.casefold()]
        if len(named) == 1:
            return store.path(named[0]['id'])
    except ProjectError as error:
        raise BuildError('no project %s in %s (%s)' % (arg, projects, error.message))
    if named:
        raise BuildError('%d projects are called %s in %s; give the file or the id' % (len(named), arg, projects))
    raise BuildError('no project %s in %s' % (arg, projects))


def has_light_edits(native):
    """Whether the native edit makes light edits (its `lights`, editor lights plan 9.5): any light deleted, changed or
    added, or any generated area light moved, copied or deleted. A disabled added light is still a map edit."""
    lights = (native or {}).get('lights') or {}
    return any(lights.get(k) for k in ('deletes', 'changes', 'adds', 'area'))


def light_counts(native):
    """The native edit's light edits counted for the build window and the record: placed lights moved, changed (values
    set), added (and how many by the built-in spot recipe) and deleted, and the generated area lights following their
    pieces, counted apart with the pieces they follow. None without light edits."""
    if not has_light_edits(native):
        return None
    lights = native['lights']
    changes, adds, area = lights.get('changes') or [], lights.get('adds') or [], lights.get('area') or []

    def posed(c):
        before = c.get('before') or {}
        loc = c.get('location') is not None and before.get('location') is not None and any(
            abs(float(a) - float(b)) > 1e-3 for a, b in zip(c['location'], before['location']))
        rot = c.get('rotation') is not None and before.get('rotation') is not None and \
            [int(v) for v in c['rotation']] != [int(v) for v in before['rotation']]
        return loc or rot
    return dict(moved=sum(1 for c in changes if posed(c)), changed=sum(1 for c in changes if c.get('set')),
                added=len(adds), recipeSpots=sum(1 for a in adds if a.get('template')),
                deleted=len(lights.get('deletes') or []),
                area=dict(moved=sum(1 for a in area if a.get('op') == 'move'),
                          copied=sum(1 for a in area if a.get('op') == 'copy'),
                          deleted=sum(1 for a in area if a.get('op') == 'delete'),
                          pieces=sorted({str(a.get('ownerEntity') or a.get('owner')) for a in area
                                         if a.get('ownerEntity') or a.get('owner')})))


def other_pieces_changed(record):
    """The relight record's otherPiecesChanged (lightmap_writer.Fixture.others_changed: the texels its writes changed in the
    lightmaps of pieces it was not relighting, a write re-encoding whole 4-texel blocks) as the light stage carries
    it: {texels, largest (the largest change, 0 to 1), count (pieces), pieces (the first OTHER_SHOWN), textures}, or
    None when it changed none."""
    if not isinstance(record, dict) or not record.get('texels'):
        return None
    pieces = [str(p) for p in record.get('pieces') or []]
    return dict(texels=record['texels'], largest=record.get('largest'), count=len(pieces), pieces=pieces[:OTHER_SHOWN],
                textures=record.get('textures'))


def light_summary(counts):
    """The light edits in words, as the README and the stage lines say them, or '' without any."""
    if not counts:
        return ''

    def n(k, word):
        return '%d %s' % (k, word) if k else ''
    placed = [x for x in (n(counts['moved'], 'moved'), n(counts['changed'], 'changed'),
                          n(counts['added'], 'added'), n(counts['deleted'], 'deleted')) if x]
    area = counts['area']
    glow = [x for x in (n(area['moved'], 'moved'), n(area['copied'], 'copied'), n(area['deleted'], 'deleted')) if x]
    parts = []
    if placed:
        parts.append('lights %s' % ', '.join(placed))
    if glow:
        parts.append('glow lights following their pieces %s (%s)' % (', '.join(glow), ', '.join(area['pieces'])))
    return '; '.join(parts)


# ---------------------------------------------------------------- config lines

def drop_in_exclusion(lwr, variant):
    """The manifest's config.dropInExclusion for a project that leaves scripted drop-ins where placed (spawnRules;
    the editor spawns plan, SP8): {file, section, line}, the line written as the install's own ExcludeMaps lines are
    (spawnrules.exclusion_entry). Planned against the build's install as it is now, with `why` where that install
    can't take it (plain Enemy Within, which plays them where placed already; a Long War whose loader has no drop-in
    mutator, or whose file has no drop-in section); Play in game and the campaign install plan it again there."""
    out = dict(file=spawnrules.RANDOM_SPAWNS, section=spawnrules.DROP_IN_SECTION, line=spawnrules.exclusion_entry(variant))
    path = lwr_file(lwr, 'Config', spawnrules.RANDOM_SPAWNS)
    if not path.is_file():
        return dict(out, why='the install has no %s: plain Enemy Within lands scripted drop-ins where placed already'
                    % spawnrules.RANDOM_SPAWNS)
    if spawnrules.rules(lwr).get('dropIns') == 'absent':
        return dict(out, why='the install\'s Long War loads no drop-in mutator: its scripted drop-ins land where placed already')
    _, _, why = spawnrules.plan_exclusion(path.read_bytes().split(b'\n'), variant, 'planned')
    return dict(out, why=why) if why else out


def config_text(path):
    data = Path(path).read_bytes()
    if data.startswith(b'\xef\xbb\xbf'):
        data = data[3:]
    return data.decode('latin-1').replace('\r\n', '\n').split('\n')


@contextlib.contextmanager
def record_edits():
    """Records written by mapsini's writers (set_field, add_stream: the one writer of a DefaultMaps.ini record, which
    takes the Build's lines of text), a refusal of theirs the Build's error in their words: a record without the field
    to set ('record has no DisplayName'), a patch name it can't write or a stream the record has already (neither of
    which a Build makes)."""
    try:
        yield
    except ValueError as error:
        raise BuildError('a DefaultMaps.ini record can\'t be written: %s' % error) from None


def base_records(maps, base):
    """The base map's DefaultMaps.ini records, one per mission it serves (most maps have several: an abduction,
    a terror site, a council mission...), in project order: its live records, or the commented-out ones the editor takes
    for a switched-off map (maplist.records: Act1_IntroLevel's abduction). The name matches whatever its case, as the game's
    does: the farm's file is CsmallScout_Farm.upk, its records name CSmallScout_Farm (installs.same_map, the record's
    Name read by mapsini.field, as the install finds the same records: installs.base_records)."""
    records = [l for l in maplist.records('\n'.join(maps)) if installs.same_map(mapsini.field(l, 'Name'), base)]
    if not records:
        raise BuildError('the game install has no DefaultMaps.ini record for %s' % base)
    return records


def intro_stream(record, own=None):
    """The intro a map record streams (one of INTROS: a landing, or the alien bases' entrance), or None. `own`: a base
    map of the library of imported maps, whose records may stream its own copy of an intro, <intro>_<own> (a converted
    map's, a build's), which is the intro then."""
    return next((n for n in mapsini.slot_streams(record) if intro_kind(n, own)), None)


def mission_of(warning):
    """The mission a compiler warning is about, for the build window's list by mission: its `mission`, else, for one that
    names its mission by index or kind (missionIndex, missionKind), the words before its first ": "; else None (the
    map's own script)."""
    if warning.get('mission'):
        return warning['mission']
    if 'missionIndex' in warning or 'missionKind' in warning:
        head = str(warning.get('message') or '').split(': ', 1)
        return head[0] if len(head) == 2 else None
    return None


def intro_streams(records, own=None):
    """The distinct landing intros the records stream, in order: a map's missions can land differently (13 LWR maps
    have records with the Skyranger intro and records with the fast-rope one, or none). `own`: as intro_stream's."""
    return list(dict.fromkeys(s for s in (intro_stream(r, own) for r in records) if s))


def mission_label(record):
    """A record's mission, readable (maplist.mission_of): Abduction, Terror, Council bomb..."""
    return maplist.mission_of(record)[2]


def template_record(records):
    """The base map's record an added kind of mission is made from (mission types plan, D4): its abduction, else its
    first that is no council mission (whose streams a bomb or rescue needs), else its first: by the rule the
    install picks a play's record by when no mission is named (mapsini.slot_record, installs.plan_record)."""
    return records[mapsini.slot_record(records, range(len(records)))]


def mission_entries(records, listed, council=()):
    """The missions the variant serves, as `missions` entries: every base map record ({record: i}) when the project
    lists none, else the project's valid entries, its base records in project order and then its added kinds."""
    return map_identity.entries(records, listed, council)


def mission_level(name):
    """Whether a level a record streams is a mission's own: no landing intro or other cinematic (CIN_) and none of
    LWR's patch levels."""
    return not (name.upper().startswith('CIN_') or mapsini.is_patch(name))


def script_cut(script):
    """The ids of the changes a patch level's streamScripts record cuts ({skip: [edit]}: each edit's own and those
    folded into it), sorted: the stage's and the manifest's words for it."""
    return sorted({s['id'] for s in script.get('skip') or []} | {f for s in script.get('skip') or [] for f in s.get('folds') or []})


def config_lines(maps, lz, minimods, base, variant, patch, display, intros=None, zones=None, missions_list=None,
                 drop_patches=False, time_of_day=None, leave_out=(), drop_streams=(), *,
                 identity=None, lwr=False, blank=False, loadout_area=None, council_rope=False):
    """The variant's config lines from the game install's (lists of lines): one DefaultMaps.ini record per record of
    the base map (its missions), each under the variant's name and out of rotation, streaming `patch` unless it is
    None and the variant's own intro copies in place of the originals (`intros`, {original: copy}); landing zones and
    MiniMods rules (`lz` and `minimods` None where the install has no such file: plain EW; then they are None too).
    `display` None or {'tail': ' |0'}: each record's display name is '<variant> (<its base record's own words>) |n'
    (missions.variant_display; tail: the ending for a base record without one), a second record that would get the
    same name saying its mission too. Else `display` is the records' display name, or display(mission label) for
    each record's (the tests'); either keeps, after the
    variant's name, the text the game's script matches in the base record's display name (missions.markers: '_Bomb',
    so Long War still throttles a bomb mission's reinforcements; mission types plan, Part B), and `matchedNames` lists
    the records that carry some ({record, marker, why}). `zones` (the project's
    landingZones; Clear map plan, section 4): the variant's landing-zone lines are those zones, every one without
    `lwr: false`, in order (spawns.write_line), in place of the base map's copied; the result then says
    landingZonesFromProject. recordMissions: for each record, the missions it stands for (the indices of base map
    records in the export's `missions` order, or an added kind), which Play in game picks a mission by
    (installs.build_record). missions_list: the project's `missions` (mission types plan, D1): records for those
    alone, an added kind's made from the base map's abduction record (missions.added_record); then the result says
    missionsFromProject. drop_patches (a cleared map, KNOWN-BUGS.md KB-23, or the patch levels' part of a clear, KB-39):
    each record streams none of LWR's patch
    levels (mapsini.drop_patches), and the result lists those it took out in droppedStreams; drop_streams (the
    patch levels the project switches off, the native edit's dropStreams: the patch levels plan, Part D), without
    drop_patches: each record streams none of those (mapsini.drop_streams), listed the same. time_of_day (the project's
    time of day: the compiler's report `sun`, eMissionTime_Day or eMissionTime_Night): each record's TimeOfDay (every
    record of the game's has one), which a campaign draws the map for missions of that time by; the result then says
    timeOfDay. leave_out (the fixes batch plan, C1): levels of the template an added kind's record streams none of
    (Build.talk_left_out: a level that holds nothing but the template mission's voice lines, EXALT HQ's raid stream);
    the result then lists those it took out in leftOutStreams. A kept record of the template's mission still streams
    them. An added kind made from a template of another mission (the map has no abduction record) takes none of the
    template's words: '<variant> (Abduction) |0'."""
    records, missions, slots, stands, matched, dropped = [], [], [], [], [], []
    found = base_records(maps, base)
    template = template_record(found)
    requested = council_pairs.selected(missions_list)
    council = council_pairs.records(base, maps) if requested else {}
    if requested and (identity is not None or blank or len(requested) != len(set(requested))
                      or any(k not in council for k in requested)):
        raise BuildError('A paired Council mission needs its original record and a compatible Variant. Check Missions.')
    policy = None
    if identity is not None or blank or loadout_area is not None:
        plan = map_identity.preview(found, variant, identity, missions_list, lwr=lwr, blank=blank, loadout_area=loadout_area,
                                    council=council)
        if not plan['ok']:
            raise BuildError(' '.join(plan['errors']))
        names = {row['id']: row for row in plan['rows']}
        if identity is not None:
            policy = plan
            if conflict := map_identity.collision(policy, maps):
                raise BuildError(conflict)
    left_out = []
    seen = {}
    with record_edits():
        if leave_out and any('kind' in e for e in mission_entries(found, missions_list)):
            added_template, left_out = mapsini.drop_streams(template, leave_out)
        else:
            added_template = template
        for entry in mission_entries(found, missions_list, council):
            paired = entry.get('kind') in council
            if 'record' in entry or paired:
                index = entry['kind'] if paired else entry['record']
                base_line = council[index] if paired else found[index]
                mission = mission_label(base_line)
                base_display = mapsini.field(base_line, 'DisplayName') or ''
            else:
                index, base_line = entry['kind'], mission_kinds.added_record(added_template, entry)
                mission = mission_kinds.label(entry['kind'])
                base_display = '_Bomb' if entry['kind'] == 'Special/Bomb' else ''     # what the game matches for the kind
            marks = mission_kinds.markers(base_display, variant)
            # the record's own words (LWR map packs plan, section 3): the base record's, an added kind's after its
            # template's; the same at every build, whatever the project is called
            own = None
            if policy:
                own = names[index]['display']
                base_line = mapsini.set_field(base_line, 'MapFamily', names[index]['family'])
            elif loadout_area is not None and (display is None or isinstance(display, dict)):
                # Keep the preview's aliases and disambiguation before any stream or rotation edit can merge rows.
                own = names[index]['display']
            elif display is None or isinstance(display, dict):
                own = map_identity.variant_name(base_line if 'record' in entry or paired else template, entry, variant,
                                                (display or {}).get('tail', ''))

            def named(label, again=False):
                if own is not None:       # a second record that would get the same name says its mission too
                    return own if not again else map_identity.distinct_display(own, label)
                text = display(label) if callable(display) else display
                return variant + marks + text[len(variant):] if marks and text.startswith(variant) and not text.startswith(variant + marks) else text
            text = map_identity.with_loadout_area(named(mission), loadout_area)
            record = mapsini.set_field(mapsini.set_field(base_line, 'Name', variant), 'DisplayName', text)
            if mapsini.unquoted(record, 'bInRotation') is not None:
                record = mapsini.set_field(record, 'bInRotation', 'False', quoted=False)
            if time_of_day and mapsini.unquoted(record, 'TimeOfDay') is not None:
                record = mapsini.set_field(record, 'TimeOfDay', time_of_day, quoted=False)
            if drop_patches or drop_streams:
                record, gone = mapsini.drop_for(record, dict(dropPatches=drop_patches, dropStreams=list(drop_streams)))
                dropped += [s for s in gone if s not in dropped]
            if paired and intro_stream(base_line):
                # A level bringing a landing needs its own flight, even when the base also has a custom intro.
                flight = council_pairs.flight(base, index, variant, intros, council_rope)
                record = mapsini.renamed_maps(record, {**(intros or {}), council_pairs.DROPSHIP: flight})
            else:
                record = mapsini.renamed_maps(record, intros)
            record, slot = mapsini.add_stream(record, patch) if patch else (record, None)
            if policy:
                streams = mapsini.slot_streams(record)
                if blank:
                    # Only Council bomb streams Slaughterhouse, or the private copy after moving its helpers.
                    donor = mission_kinds.BOMB_STREAM
                    copy = (intros or {}).get(donor, donor)
                    bomb = [s for s in streams if s.casefold() in {donor.casefold(), copy.casefold()}]
                    if bomb != ([copy] if index == 'Special/Bomb' else []):
                        raise BuildError('Council bomb must load its mission level exactly once and only on its own record.')
                names[index]['streams'] = streams
            if record in records:
                if loadout_area is not None and names[stands[records.index(record)][0]]['display'] != names[index]['display']:
                    raise BuildError('Two missions would share a display name. Keep their original areas or select one mission.')
                stands[records.index(record)].append(index)
                continue    # two records the renaming makes the same
            # two records of one mission that differ (a landed transport and a landed terror ship) get display names of
            # their own: the game streams by display name (mission types plan 2.1)
            seen[mission] = seen.get(mission, 0) + 1
            again = seen[mission] > 1
            if again: mission = '%s %d' % (mission, seen[mission])
            if again and own is None:
                text = map_identity.with_loadout_area(named(mission), loadout_area)
                record = mapsini.set_field(record, 'DisplayName', text)
            elif own is not None and any(mapsini.field(r, 'DisplayName') == text for r in records):
                if policy:
                    raise BuildError(f'Two different records would share the display name "{text}". Check Missions.')
                text = map_identity.with_loadout_area(named(mission, again=True), loadout_area)
                record = mapsini.set_field(record, 'DisplayName', text)
            records.append(record)
            missions.append(mission)
            slots.append(slot)
            stands.append([index])
            matched += [dict(record=len(records) - 1, marker=marker, why=why) for marker, why in mission_kinds.matched(text)]
    # (the base map's name in the landing-zone and mini-mod lines matches whatever its case, as in base_records)
    tag = re.compile(re.escape('MapName="%s"' % base), re.IGNORECASE)
    # a map that lands no Skyranger (TempleShip) has no landing zones, and its variant needs none
    own = zones
    zones = None if lz is None else [tag.sub(lambda _: 'MapName="%s"' % variant, l, count=1) for l in lz
                                     if tag.search(l) and not l.lstrip().startswith(';')]
    ids = None
    if own is not None and lz is not None:
        # (a zone that lands by its line a little higher, so the intro can tell Long War's evac volume there from
        # plain EW's: spawns.line_zone, F-356)
        zones = [spawns.write_line(variant, spawns.line_zone(z)) for z in own if z.get('lwr', True) is not False]
        ids = [z['id'] for z in own if z.get('lwr', True) is not False]
    rule = re.compile(r'(?<![A-Za-z])' + re.escape('Map="%s")' % base), re.IGNORECASE)
    rules = None if minimods is None else [rule.sub(lambda _: 'Map="%s")' % variant, l) for l in minimods
                                           if rule.search(l) and not l.lstrip().startswith(';')]
    if policy and not policy['includeMiniMods'] and rules is not None:
        rules = []
    return dict(maps=records, missions=missions, recordMissions=stands, matchedNames=matched, streamSlots=slots,
                **({'councilRecords': {key: council_pairs.fingerprint(council[key]) for key in requested}} if requested else {}),
                **({'identity': policy} if policy else {}),
                **({'loadoutArea': loadout_area} if loadout_area is not None else {}),
                landingZones=zones, miniMods=rules, **({'missionsFromProject': True} if isinstance(missions_list, list) else {}),
                **({'droppedStreams': dropped} if drop_patches or drop_streams else {}),
                **({'leftOutStreams': left_out} if left_out else {}),
                **({'timeOfDay': time_of_day} if time_of_day else {}),
                **({'landingZonesFromProject': True, 'landingZoneIds': ids} if own is not None and lz is not None else {}))


def readme(m):
    c = m['config']
    identity = c.get('identity')
    title = ('%s is an independent map built as %s.' % (m['project']['name'], m['variant']) if identity else
             '%s: %s, a variant of %s' % (m['variant'], m['project']['name'], m['source']['map']))
    lines = [
        title + (' (QUICK BUILD: its lighting is not baked)' if m.get('quick') else ''),
        '',
        'Built by the XCOM Map Workshop %s from project %s, revision %s, on %s.' % (m.get('editorVersion', ''), m['project']['id'],
                                                                                 m['project']['revision'], m['builtAt']),
        ('Prepared New map source %s with SHA-256 %s.' if m.get('blankBase') else
         'Base map: %s with SHA-256 %s (the game release it was built from).') % (m['source']['map'], m['source']['sha256']),
        '',
        'Files: copy the contents of CookedPCConsole into XEW\\XComGame\\CookedPCConsole of the game:',
    ]
    lines += ['  %s' % Path(f).name for f in sorted(m['files'])]
    lit = light_summary(m.get('lights'))
    made = (('its copies made as pieces of the map, in its tiles; ' if m.get('nativeCopies') else '')
            + ('the pieces it deletes or moves taken out; ' if m.get('nativeHides') else '')
            + ('its cover blocks and invisible floors made as hidden pieces, in their tiles; '
               if m.get('coverBlocks') else '')
            + ('its invisible ladders made as hidden ladders, their climbs in the tiles; '
               if m.get('hiddenLadders') else '')
            + ('its light edits made in the map (%s); ' % lit if lit else ''))
    if m.get('quick'):
        lines += [
            '',
            '%s.upk is %s with the edit made in it: %sits lighting NOT baked. This is a quick build, to check pathing, '
            'cover and line of sight in the game, which are as a full build makes them. Its lighting is not right: the '
            'copies keep the lighting their originals have where they stand and cast no shadows, and the pieces it '
            'deletes or moves leave their shadows behind.%s Build the project with Bake the lighting ticked for its '
            'proper lighting.'
            % (m['variant'], m['source']['map'], made, ' ' + QUICK_LIGHTS if lit else ''),
        ]
    elif m.get('lightingUnchanged'):
        lines += [
            '',
            '%s.upk is %s with the edit made in it: %sits lighting calculated, and the edit changes no baked light '
            '(lighting unchanged), so it reads %s\'s own lightmaps and has no texture cache of its own.'
            % (m['variant'], m['source']['map'], made, m['source']['map']),
        ]
    else:
        lines += [
            '',
            '%s.upk is %s with the edit made in it: %sits lighting baked, its lightmaps inside the map (no texture '
            'cache goes with it).' % (m['variant'], m['source']['map'], made),
        ]
    if m.get('picture'):
        lines += ['%s.upk holds the project\'s map picture (MapPicture, 512 x 256, %s): Long War Rebalance 3 shows it '
                  'on the mission screens; plain Enemy Within and earlier Long War versions don\'t look for it.'
                  % (m['variant'], m['picture'].get('format'))]
    elif m.get('pictureNote'):
        lines += ['No map picture: %s.' % m['pictureNote']]
    counts = m.get('lights') or {}
    if lit and not m.get('quick') and (counts.get('added') or counts.get('changed') or counts.get('moved')):
        lines += ['Each added, moved or changed light is baked into the lightmaps of the pieces it reaches and listed '
                  'in them, so the game doesn\'t light those pieces with it a second time.']
    if m['patch']:
        lines += ['%s.upk is the rest of the edit, which the game makes at load, streamed into the variant.' % m['patch']]
    intros = m.get('intros') or []
    for intro in intros:
        if intro_kind(intro['copy'], m['variant']) == rope_intro.FASTROPE:
            lines += ['%s.upk plays the selected fast-rope landing.' % intro['copy']]
        elif m.get('blankBase') and intro['stream'] in LANDINGS:
            lines += ['%s.upk flies the Skyranger to this map\'s landing.' % intro['copy']]
        elif intro['stream'] in LANDINGS:
            lines += ['%s.upk is the landing intro (%s) with %s\'s landing under the variant\'s name, so the Skyranger '
                      'lands as it does in %s.' % (intro['copy'], intro['stream'], m['source']['map'], m['source']['map'])]
        else:
            lines += ['%s.upk is the intro (%s) with %s\'s scene under the variant\'s name, so the intro plays as it '
                      'does in %s.' % (intro['copy'], intro['stream'], m['source']['map'], m['source']['map'])]
    several = len(c['maps']) > 1
    slots = sorted(set(s for s in c['streamSlots'] if s is not None))
    if identity:
        lines += ['', 'Use Additional for campaigns. The map family is %s.' % identity['family']]
        for row in identity['rows']:
            lines += ['- %s uses "%s" in place of "%s".' % (row['label'], row['display'], row['oldDisplay'])]
    lines += [
        '',
        'Config: add these lines to XEW\\XComGame\\Config.',
        '',
        'DefaultMaps.ini, in the [XComGame.XComMapManager] list (out of rotation%s%s)%s:'
        % ('; streams %s in slot %s' % (m['patch'], ' or '.join(map(str, slots))) if m['patch'] else '',
           ''.join('; streams %s in place of %s' % (i['copy'], i['stream']) for i in intros)
           + ('; streams none of %s, the patch levels Long War made for the map %s'
              % (', '.join(c['droppedStreams']), 'the project clears' if m.get('dropPatches') else 'that the project switches off')
              if c.get('droppedStreams') else '')
           + ('; the added missions stream none of %s, which holds nothing the battle needs' % ', '.join(c['leftOutStreams'])
              if c.get('leftOutStreams') else ''),
           ('; one record for each mission the project is for (%s): keep the ones you want' % ', '.join(c['missions'])
            if c.get('missionsFromProject') else
            '; one record for each mission %s serves (%s): keep the ones you want' % (m['source']['map'], ', '.join(c['missions'])))
           if several else ''),
    ] + c['maps'] + ['']
    for m_ in c.get('matchedNames') or []:
        lines += ['The %s record\'s display name keeps "%s": %s.' % (c['missions'][m_['record']], m_['marker'], m_['why'])]
    if c.get('matchedNames'): lines += ['']
    if c['landingZones'] is None:
        pass    # the install has no DefaultLZMutator.ini (plain EW): the variant lands as the map itself says
    elif c.get('landingZonesFromProject'):
        lines += ['DefaultLZMutator.ini, the project\'s landing zones (beside %s\'s, or at the end):' % m['source']['map']]
        lines += c['landingZones'] or ['(none: the project has no landing zone with a line)']
    elif c['landingZones']:
        lines += ['DefaultLZMutator.ini, beside %s\'s landing zones:' % m['source']['map']] + c['landingZones']
    else:
        lines += ['DefaultLZMutator.ini: nothing to add; %s has no landing zones there, so its variant needs none.'
                  % m['source']['map']]
    ex = c.get('dropInExclusion')
    if ex and ex.get('why'):
        lines += ['', 'The project leaves scripted drop-ins where placed (Long War\'s %s, [%s]), but %s.'
                  % (ex['file'], ex['section'], ex['why'])]
    elif ex:
        lines += ['', '%s, in its [%s] section after its ExcludeMaps lines (the project leaves scripted drop-ins where '
                  'placed: Long War\'s drop-in mutator leaves the variant alone):' % (ex['file'], ex['section']), ex['line']]
    if c['miniMods']:
        lines += ['', 'DefaultMiniMods.ini, beside %s\'s rules (optional):' % m['source']['map']] + c['miniMods']
    if c.get('mapInfo'):
        lines += ['', '%s or later, what it is told of the map (a map pack made in the editor carries these in its '
                  'XComLWRMapPacks.ini; by hand they go there, each line with a + in front):' % mission_kinds.MAP_INFO_SINCE] + c['mapInfo']
    base = m['source']['map']
    lines += [
        '',
        'Playing it (with XCOM closed):',
        '- The editor\'s Play in game (Project menu) installs this build under its own name and starts the game in a '
        'battle on it, and Remove from game takes it back out; the editor keeps a backup of each file it changes.',
        ('- To install by hand, copy the files and add the lines above. Set bInRotation=True on the map records '
         'you want to use in campaigns. Keep the original records unchanged.' if identity else
         '- By hand: copy the files and add the lines above. The records are out of rotation (bInRotation=False), so no '
         'mission picks the variant yet. For missions to pick it like any other map, set bInRotation=True on the records '
         'you want. To play it instead of %s, also set bInRotation=False on %s\'s own records for the same missions '
         '(the lines with Name="%s" in DefaultMaps.ini).' % (base, base, base)),
        '- Start a fresh mission afterwards: a tactical save from before ignores the new pieces\' cover.',
        '- To take it out again: remove the lines you added and the files listed above.',
        '',
    ]
    return EOL.join(lines)


# ---------------------------------------------------------------- stages

@dataclasses.dataclass(frozen=True)
class BuildInputs:
    """What a Build is given, as one record (Build.__init__ took 22 parameters: review finding 23). main makes it from
    the command line, which is how the server's builds give it (tools/viewer/builds.py and buildqueue.py start this
    file as a process); the tests, build_outputs.py and the examples make it themselves. The first five are the
    project and its folders; the rest have the defaults a command line's build has. Build.__init__ reads it once and
    keeps each value as the stages read it (folders as paths)."""
    project: object         # the project file, or the server's snapshot of it (saved_file names the project's own)
    cache: object           # the viewer cache: the map's export and the library of other maps' pieces
    output: object          # the builds folder
    lwr: object             # the game install (LWR or plain Enemy Within), only read
    udk: object             # UDK 2011-09, or None: only a patch needs UDK, and no project the compiler accepts has one
    radius: float = RADIUS  # the relight's receivers are those within this many units of the edit
    patch_work: object = None   # patchtool's work folder (None: the builds folder's own)
    now: object = None      # the build's clock (None: now), for its id, its stamp and builtAt
    run: object = None      # runs a tool (None: Build._run; tests and build_outputs.py give a recorder)
    seed: object = None     # the seeder (None: Build._seed; tests give a stand-in)
    echo: object = print    # where the build's lines go
    enable: tuple = ()      # families built although the compiler doesn't build them yet (--family)
    quick: bool = False     # the edit made in the map without baking its lighting (edit_unbaked)
    foreign: tuple = ()     # families whose pieces from other maps build before their switch (--foreign-family)
    projects: object = None     # the projects folder the build's names are checked against (None: the project file's)
    games: tuple = ()       # other game installs whose names the build's are checked against (the one Play in game uses)
    named: object = None    # named_base's growing write (None: Build._name_copy; tests give a stand-in)
    # the server's launch this build is (builds.py: a UUID), carried into the manifest so the server knows its own
    # package, and into the build's id so two builds in one second are told apart
    attempt: object = None
    saved_file: object = None   # the project's own file when the build reads a snapshot of it (the build queue's)
    boundary: object = None     # publication.publish's step hook (tests)
    picture: object = None  # the map picture's writer (None: Build._picture; tests give a stand-in)
    # the build's work folder (--work; None: a prefab test's is `w` beside its project file, any other build's
    # <output>/.work/<Variant>-<stamp>: Build.work_folder)
    work: object = None
    # the last stage, every package's literal blocks compressed (Build.compress, F-266); off only by the command line's
    # --no-compress: the tests that don't look at a package's size, and an uncompressed build to compare with
    compress: bool = True
    # the library of imported maps' folder (tools/viewer/map_sources.py; --imported, else the settings'), or None: a
    # base map the install has no file of is looked for there
    imported: object = None
    # the user's assets its placed models are made from (tools/viewer/asset_pins.py; --assets): a capture (a folder
    # holding pins.json, the server's, made beside its snapshot) taken as it is, or an assets folder, captured into the
    # work folder as the build starts; None, no assets folder (every placed model is left out saying so)
    assets: object = None
    # Only a private Bake preview on the blank stage can borrow another map's static sky (F-895).
    preview_environment: object = None
    compact: bool | None = None    # denser LZO by default for all compressed maps
    paint256: bool | None = None   # limit baked paint pages to 256 pixels by default on full builds


class Build:
    def __init__(self, inputs):
        """The Build of `inputs` (BuildInputs). The state its stages fill is named here too, each with the stage that
        fills it, so none is made by first use."""
        self.project_path = Path(inputs.project)
        self.attempt = inputs.attempt
        self.saved_file = Path(inputs.saved_file) if inputs.saved_file else None
        self.boundary = inputs.boundary
        # whose names the build checks its own against (outputnames.Claims): the projects folder (the project file's
        # own, unless given), the builds folder, the game install it reads and `games` (the one Play in game uses)
        self.projects = Path(inputs.projects) if inputs.projects else self.project_path.parent
        self.games = tuple(Path(g) for g in inputs.games if g)
        self.quick = bool(inputs.quick)
        self.compress_packages = bool(inputs.compress)
        if inputs.compact and not inputs.compress:
            raise BuildError('Compact packages require compression.')
        options = {k: getattr(inputs, k) for k in build_runs.PACKAGE_FLAGS if getattr(inputs, k) is not None}
        self.package_options = build_runs.package_options(options, default_compact=self.compress_packages,
                                                          default_paint256=not self.quick)
        self.enable = tuple(inputs.enable)
        self.foreign = tuple(inputs.foreign)
        self.cache, self.output, self.lwr = Path(inputs.cache), Path(inputs.output), Path(inputs.lwr)
        self.imported = Path(inputs.imported) if inputs.imported else None
        self.assets_given = Path(inputs.assets) if inputs.assets else None
        self.preview_environment = inputs.preview_environment
        self.pins = None            # the build's captured assets (capture_assets: asset_pins.Pins)
        # the game materials its made pieces name on their zones (build_materials.py): the capture, their sources as
        # chosen and what the staging step brought
        self.named = self.named_chosen = self.named_brought = None
        self.starter_layout = self.starter_source = self.starter_result = None
        self.asset_weight = None    # what they add to the map (weigh_assets: model_weight's table), or None
        self.breaks_brought = None  # the transplant's `breakAssets` rows: what it brought for breaking models
        self.udk = Path(inputs.udk) if inputs.udk else None
        self.radius = inputs.radius
        # patchtool's work folder: the builds folder's own, so a build needs nothing from our lab's layout
        self.patch_work = Path(inputs.patch_work) if inputs.patch_work else self.output / '.work' / 'patchtool'
        self.now = inputs.now or datetime.datetime.now()
        self.stamp = (self.now.strftime('%Y%m%d-%H%M%S')
                      + ('-%s' % self.attempt.replace('-', '')[:8] if self.attempt else ''))
        self.run_tool = inputs.run or self._run
        self.seed_tool = inputs.seed or self._seed
        self.name_tool = inputs.named or self._name_copy
        self.picture_tool = inputs.picture or self._picture
        self.work_given = Path(inputs.work) if inputs.work else None
        self.echo = inputs.echo
        self.stages = []
        self.phase_times = dict(version=1, attempts=[])
        self.started = self.stage_started = time.monotonic()
        # The state the stages fill, in run's order; none of it is read before its stage has run.
        # snapshot: the project's document (its bytes read once), its picture file, its names and source map, the
        # export, the install's base map (`base`, which the shell stage may replace with the equipped map), the work
        # folder and the decoded packages kept in it (unpacked); `library`, the base map's entry in the library of
        # imported maps where the install has no file of it (map_sources.library_entry), else None
        self.doc = self.project_sha = self.picture_png = None
        self.variant = self.patch = self.map = self.sha = self.export = self.scene = None
        self.base = self.install_base = self.install_cooked = self.work = self.unpacked_work = None
        self.library = None
        # compile: the compiler's report (compile-report.json) and what it left out, whether the map's size and the
        # missions list are read, and the native edit with what the stages after it read of it; `copies` is the edit's
        # file (transplant names the staged one). drop_untried changes some of them, and lists the untried pieces the
        # Build itself left out
        self.compile_report = self.left_out = self.missions_listed = self.native = self.natives = None
        self.stage_kept = True
        self.covers = self.buildings = self.building_edits = self.any_buildings = None
        # the invisible ladders, and whether the edit makes any hidden piece (a cover block or an invisible ladder)
        self.ladder_paths, self.hidden_pieces = None, False
        self.piece_flags = self.piece_blasts = self.flags_edit = self.spawn_edits = self.effects_edit = None
        self.states_edit = None
        self.marks_edit, self.diagonal = None, None
        self.background_sound = self.sound_brought = self.atmosphere = None
        self.sun = self.time_of_day = None
        self.sun_turned = False
        self.has_patch = self.resizes = self.cleared = self.landing_zones = self.spawn_rules = self.map_info = None
        self.clears_lights = False
        self.has_lights, self.lights, self.moves_landings = False, None, False
        # the map's one Skyranger (the native edit's `skyranger`: skyranger_edits.py), and whether it changes the map
        # (a grounded Skyranger taken out or moved: its shadow goes with it, so it is relit as a moved landing is)
        self.skyranger, self.skyranger_edit = None, False
        self.stream_moves = self.stream_tiles = self.spec = self.copies = None
        self.untried_dropped = []
        # patch_and_cook: the cooked patch and its seed plan; shell: what the equipped map brought
        self.cooked = self.seed_plan = self.shelled = None
        # transplant: the map the copy tool reads (the base map, or the one staged with pieces of other maps) and the
        # maps those came from
        self.source = self.donors = None
        # light: the folder of the edited map, its texture cache's name, whether its lighting is unchanged, the
        # relight's record, and the components whose lightmap or sun shadow map the relight wrote (a baked Build's)
        self.lit = self.cache_name = self.relit = self.relit_components = None
        self._fixture = None       # one successful read of the writer's record for light and package
        self.unchanged = False
        # the map's own landings the project moves, read once, when the intro copies (package) first ask (landing_moves)
        self._landing_moves = None
        # the talk rule over the map and the levels loaded with it, read once, when the compile, the preflight or the
        # records first ask (talk_plan)
        self._talk = None
        # package: the seeds' report, the map picture written (or the note why not), the lightmaps put inside the map,
        # what the compress stage did, and the manifest and folder of the finished package
        self.seeded = self.pictured = self.picture_note = self.inside = self.compressed = None
        self.manifest = self.folder = None

    def tool(self, label, args, log):
        """Start a tool (run_tool), first saying what runs in a `running: <label>` line: the server shows the label
        on the build's step while the tool runs (tools/viewer/builds.py). None for a tool whose step says enough in
        its own words: the line is then `running:`, which clears the last tool's label."""
        self.echo(('running: %s' % (label or '')).rstrip())
        self.run_tool(args, log)

    def _run(self, args, log):
        """Run a tool, its output to the log file and the console; raise on a failure. The tool writes its output in
        UTF-8 (procs.utf8_env), so a path whose characters the system's code page lacks is printed, not fatal."""
        self.echo('  $ %s' % subprocess.list2cmdline([str(a) for a in args]))
        too_long = procs.command_too_long(args)
        if too_long:
            tool = next((Path(str(x)).name for x in args if str(x).endswith(('.py', '.ps1'))), str(args[0]))
            raise BuildError('%s can\'t be started: %s' % (tool, too_long))
        attempt = None
        if Path(log).name in ('native-copy.log', 'relight.log'):
            attempt = dict(tools=[])
            self.phase_times['attempts'].append(attempt)
        with open(log, 'w', encoding='utf-8', newline='\n') as f:
            proc = subprocess.Popen([str(a) for a in args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding='utf-8', errors='replace', cwd=str(TOOLS.parent),
                                    env=procs.utf8_env())
            for line in proc.stdout:
                f.write(line)
                if attempt is not None and line.startswith('build-timing: '):
                    try:
                        record = json.loads(line.split(': ', 1)[1])
                    except ValueError:
                        continue
                    if isinstance(record, dict) and record.get('tool') in ('native', 'relight'):
                        attempt['tools'].append(record)
                    continue
                self.echo('    ' + line.rstrip())
            code = proc.wait()
        if attempt is not None:
            attempt['exitCode'] = code
            self.save_timing()
            for tool in attempt['tools']:
                if tool['tool'] == 'relight' and (failed := tool.get('counts', {}).get('failedReceivers')):
                    # The child stopped before writing the map. Its report names the failed pieces.
                    self.relight_result(failed)
        if code:
            tool = next((Path(str(x)).name for x in args if str(x).endswith(('.py', '.ps1'))), str(args[0]))
            raise BuildError('%s failed (exit %d); see %s' % (tool, code, log))

    def save_timing(self):
        """Small diagnostics survive work-folder pruning, including unsuccessful retries."""
        try:
            atomic_files.write_text(self.work / 'logs' / 'build-timing.json', json.dumps(self.phase_times, indent=1) + '\n')
        except OSError as error:
            self.echo('could not save build timings (%s)' % error)

    def args_file(self, name, args):
        """A tool's per-piece arguments `args` written one a line to <work>/<name>, as the one argument @<file> that
        stands for them (argparse's fromfile_prefix_chars): a list of pieces has no bound, a command line has
        (KB-30, F-235). [] for none."""
        if not args:
            return []
        if any(not str(x) or '\n' in str(x) or '\r' in str(x) or str(x).startswith('@') for x in args):
            raise BuildError('an argument a tool\'s argument file can\'t hold: %r' % next(
                x for x in args if not str(x) or '\n' in str(x) or '\r' in str(x) or str(x).startswith('@')))
        listing = self.work / name
        listing.write_text(''.join('%s\n' % x for x in args), encoding='utf-8', newline='\n')
        return ['@%s' % listing]

    @staticmethod
    def _seed(src, dst, plan):
        import seed_map
        import seed_tiles
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            seed_map.apply(str(src), str(dst), [str(plan)], seed_tiles.SEED_DEFAULT)
        return out.getvalue().strip()

    def stage(self, name, **result):
        # how long the stage took: since the stage before it ended (faster-bake plan, 6.2)
        now = time.monotonic()
        result = dict(result, seconds=round(now - self.stage_started, 1))
        self.stage_started = now
        self.stages.append(dict(stage=name, **result))
        self.echo('%s: %s' % (name, json.dumps(result)))

    def unpacked(self):
        """Decoded packages are kept for this build's tools (decomp.py): what a tool decodes, in the work folder,
        for the tools after it and the relight's workers; the pristine base map's image in the viewer cache, for
        the next build of the map too (faster-bake plan, 3.1). The work folder's go when the build ends."""
        self.unpacked_work = self.work / 'unpacked'
        if not long_paths() and len(os.path.abspath(self.unpacked_work / UNPACKED_NAME)) > PATH_LIMIT:
            self.echo('note: the decoded maps can\'t be kept in the work folder (%s): its path is too long for their '
                      'names, so each tool decodes the maps it reads again, which is slower. A builds folder on a '
                      'shorter path avoids it' % self.unpacked_work)
        os.environ[decomp.WORK_ENV] = str(self.unpacked_work)
        keep = self.cache / '.unpacked'
        os.environ[decomp.KEEP_ENV] = str(keep)
        # what made shapes' numbers come to, for the compile in this process, the map edit after it, the next build
        # and the editor's server (tools/bake/made_store.py)
        os.environ[made_store.ENV] = str(self.cache / made_store.FOLDER)
        os.environ[made_store.WORK_ENV] = str(self.unpacked_work / 'shapes')
        try:
            # New map can equip a landing or separate the ground lighting in its work copy.
            expected = None if 'blankBase' in self.doc else self.sha
            decomp.keep(str(self.base), str(keep), expected_digest=expected)
        except decomp.SourceChanged as error:
            raise BuildError(str(error)) from None
        except (OSError, ValueError, KeyError, struct.error):
            pass        # not a package this can read: the stages after it say so

    def blank_source(self, src):
        """Use the package and *exact* verified export that New map prepared for this recipe. A fresh search
        would prefer a project's old exporter version, or a different generation without a receipt."""
        import catalogue
        import new_map
        try:
            self.library = new_map.ensure(self.lwr, self.imported, self.cache, self.doc['blankBase'], source=src)
            folder = self.library['exportPath']
            entry, self.scene = catalogue.read_scene(folder)
        except ProjectError as error:
            raise BuildError(error.message) from None
        except (OSError, ValueError) as error:
            raise BuildError(f'The prepared New map export could not be read. {error}') from None
        if entry['id'] != self.map or entry['sha256'] != self.sha or entry['scope'] != 'map':
            raise BuildError('The prepared New map export no longer matches the project source. Prepare it again.')
        self.export = folder / 'scene.json'

    def snapshot(self):
        # the bytes read once: the manifest names them by their SHA-256, as the server's job and bug report do
        data = self.project_path.read_bytes()
        self.doc = json.loads(data.decode('utf-8'))
        self.project_sha = hashlib.sha256(data).hexdigest()
        self.picture_png = self.find_picture()
        out = self.doc.get('output') or {}
        self.variant, self.patch = out.get('shipAs'), out.get('patch')
        src = self.doc.get('source') or {}
        self.map, self.sha = src.get('map'), src.get('sha256')
        if not (self.variant and self.patch and self.map and self.sha):
            raise BuildError('the project has no output names or source binding')
        if self.preview_environment is not None:
            import prefab_stage
            if self.quick or self.map != prefab_stage.MAP or not self.variant.startswith('bp_'):
                raise BuildError("Only a Bake preview on the blank stage can borrow a map's sky.")
        if why := map_identity.document_problem(self.doc):
            raise BuildError(why)
        if 'blankBase' in self.doc:
            self.blank_source(src)
        # a map of the library of imported maps: the base where the install has no file of its name (map_sources.py)
        elif not lwr_file(self.lwr, 'CookedPCConsole', '%s.upk' % self.map).is_file():
            self.library = map_sources.library_entry(self.imported, self.map)
            if self.library and self.library.get('generated'):
                raise BuildError('This project is missing its New map recipe. Restore the original project before building.')
        # the files it writes must fit Windows' path limit, checked before anything else (and again with the names
        # the compile adds: preflight)
        self.work = self.work_folder()
        records = self.initial_records()
        self.check_paths([self.variant] + self.intro_names(records))
        # the builds folder's package of this name must be this project's, checked before any costly work (and again
        # as the new one goes in: package)
        owned_folder(self.output, self.variant, self.doc.get('id'))
        # (the user's assets it names, captured once, after the checks that write nothing)
        self.capture_assets()
        # (and the game materials its made pieces name on their zones: build_materials.py)
        self.named = build_materials.capture(self.doc, self.cache, self.lwr, self.imported)
        if 'starterSurface' in self.doc or (self.doc.get('blankBase') or {}).get('game') == 'lwr':
            paths.use('bake')
            import starter_surface
            try:
                self.starter_layout = starter_surface.layout(self.doc, self.scene)
                if self.starter_layout['assigned'] and self.starter_layout['blocks']:
                    self.starter_source = build_materials.starter_source(settings_module.game_cooked(self.lwr))
            except (OSError, ValueError) as error:
                if 'starterSurface' in self.doc:
                    raise BuildError(f'Cannot prepare starter paint. {error}') from None
                self.echo(f'Keeping the original ground lighting layout. {error}')
        if self.named is not None:
            self.echo('named materials: %d asked%s' % (
                len(made_materials.document_paths(self.doc)), '' if self.named['indexed'] else
                "; the game's materials are not indexed in this cache, so each zone keeps its look's own (Cache "
                'everything, or mapmaker looks material --scan, makes the index)'))
        if 'blankBase' not in self.doc:
            # A pinned generation can predate the mission level even when a newer export is available (F-415).
            minimum = 60 if any(mapsini.needs_stream_refresh(r) for r in records) else EXPORT_MINIMUM
            try:
                self.export, self.scene = compiler.find_export(self.cache, self.doc, minimum=minimum,
                                                               imported=self.imported, game=self.lwr)
            except compiler.ExportMissing as error:
                raise BuildError(str(error), code=compiler.ExportMissing.code)
        self.base = self.library['package'] if self.library else lwr_file(self.lwr, 'CookedPCConsole', '%s.upk' % self.map)
        if not self.base.is_file():
            raise BuildError('the game install has no %s' % self.base
                             + (' and the imported maps have none either' if self.imported else ''))
        if sha256(self.base) != self.sha:
            raise BuildError('%s is not the map the project was made on (SHA-256 %s)' % (self.base, self.sha))
        # the map's own file and the install's folder (whose script packages, donors and texture caches the stages
        # read, whatever folder the map is in): `base` becomes the equipped map where the shell stage makes one
        self.install_base, self.install_cooked = self.base, settings_module.game_cooked(self.lwr)
        (self.work / 'logs').mkdir(parents=True, exist_ok=True)
        if self.library:
            self.base = self.library_base()
        self.unpacked()
        self.stage('snapshot', project=self.doc.get('id'), revision=self.doc.get('revision'), base=str(self.base),
                   export=str(self.export))

    def capture_assets(self):
        """The user's assets the project names, captured once for this attempt (asset_pins.capture; the asset library
        plan, 4.4): a capture given (the server's, beside its snapshot) is taken as it is; an assets folder is captured
        into the work folder's `assets` under the store's lock. Every later stage (the compile, the map edit, the
        manifest) reads that capture alone, never the live folder."""
        import asset_pins
        if self.assets_given is not None and asset_pins.pinned_folder(self.assets_given):
            folder = self.assets_given
        else:
            from asset_store import AssetStore
            store = AssetStore(self.assets_given) if self.assets_given is not None else None
            folder = self.work / 'assets'
            try:
                asset_pins.capture(store, self.doc, folder)
            except ProjectError as error:
                raise BuildError("the project's assets could not be captured: %s" % error.message)
        try:
            self.pins = asset_pins.Pins(folder, cache=self.cache)
        except asset_pins.PinError as error:
            raise BuildError(str(error))
        self.pins_folder = folder
        rows = self.pins.rows
        if rows:
            self.echo('assets: %s' % '; '.join(
                '%s %s revision %s' % (r['kind'], r['id'], r['revision']) if r['state'] == 'ok'
                else '%s %s %s' % (r['kind'], r['id'], r['state']) for r in rows))

    def weigh_assets(self, package):
        """The weight table of the placed models in the built map `package` (model_weight.measure, with the copy
        tool's record of what it wrote), echoed in one line; None where the build placed none."""
        report = self.compile_report or {}
        # (a placed model, or a made piece's zone in a material made from pictures: custom_zones.py)
        if not report.get('models') and not any(r.get('status') == 'named' and isinstance(r.get('material'), dict)
                                                for r in report.get('namedMaterials') or []):
            return None
        try:
            fixture = self.fixture()
        except (OSError, ValueError):
            return None
        import model_weight
        try:
            table = model_weight.measure(package, fixture, self.install_base, self.breaks_brought)
        except (OSError, ValueError, KeyError) as error:
            self.echo('note: what the assets add to the map could not be read (%s)' % error)
            return None
        if model_weight.line(table):
            self.echo(model_weight.line(table))
        return table

    def copy_args(self):
        """Base and captured asset options common to every native_copy.py invocation."""
        # snapshot checked the starter recipe against the source before any donor staging.
        args = ['--new-map'] if self.doc.get('blankBase') else []
        if self.package_options.get('paint256'):
            args.append('--paint-256')
        if any(s.get('palette', {}).get('recipe', {}).get('id') == 'texture-ground'
               for r in self.doc.get('added', []) for s in r.get('surfacePaint', {}).get('surfaces', [])):
            args += ['--paint-game', str(self.lwr), '--paint-cache', str(self.cache)]
            if self.imported:
                args += ['--paint-imported', str(self.imported)]
        if self.pins and self.pins.rows:
            args += ['--assets', str(self.pins_folder), '--asset-cache', str(self.cache)]
        return args

    def work_folder(self):
        """Where the build works (its logs, records, the lit map, the package before it goes in place): the folder
        it is given (BuildInputs.work), else a prefab test's own folder's `w` (PREFAB_TEST_WORK, beside the test's
        project file, which the test writes in its folder: prefab_tests.py), else <output>/.work/<Variant>-<stamp>. A
        prefab test's builds folder is <builds>/.prefab-tests/<test>/artifacts: a work folder under it as any build's
        added about 60 characters to each path, which with a long builds folder passed Windows' 260 (KB-12)."""
        if self.work_given:
            return self.work_given
        if 'prefabTest' in self.doc:
            return self.project_path.parent / PREFAB_TEST_WORK
        return self.output / '.work' / ('%s-%s' % (self.variant, self.stamp))

    def library_base(self):
        """A base map of the library of imported maps copied into the work folder, <work>/base/<Map>.upk, with the
        texture caches' link beside it (package.link_caches): the map's own folder first (a cache it keeps there), then
        the install's cooked folder (the game's caches). Every stage after reads the copy, and every map they write
        follows its link; nothing is written in the library's folder (map_sources.py)."""
        from package import link_caches
        folder = self.work / 'base'
        folder.mkdir(parents=True, exist_ok=True)
        copy = folder / Path(self.install_base).name
        if (self.doc.get('blankBase') or {}).get('version') == 1 and self.library.get('generated'):
            # Reproduce the prepared layout in scratch, keeping the manifest and project
            # pinned to the original package (which lacks the new landing).
            import blank_source
            with tempfile.TemporaryDirectory(dir=folder) as stage:
                upgraded = Path(stage) / copy.name
                try:
                    blank_source.equip(self.install_base, upgraded, self.install_cooked)
                except ProjectError as error:
                    raise BuildError(error.message) from None
                if sha256(upgraded) != self.scene['source'].get('layoutSha256'):
                    raise BuildError('The landing differs from the prepared starting layout. Prepare the map again.')
                atomic_files.replace(upgraded, copy)
        else:
            shutil.copyfile(self.install_base, copy)
        link_caches(folder, Path(self.install_base).parent, self.install_cooked)
        self.separate_ground_lighting(copy)
        return copy

    def separate_ground_lighting(self, copy):
        """The starter and any added ground planes must receive their own shadows in a baked build."""
        if self.doc.get('blankBase') and not self.quick:
            paths.use('bake')
            import starter_lighting
            try:
                separated = copy.parent / 'ground-lighting.upk'
                count = starter_lighting.separate(copy, separated)
                if count:
                    atomic_files.replace(separated, copy)
                    self.echo('New map: separate lightmaps for %d repeated ground planes' % count)
            except (OSError, ValueError, KeyError, struct.error) as error:
                raise BuildError('Could not separate starter ground lightmaps: %s' % error) from None

    def maps_lines(self):
        """The DefaultMaps.ini lines the Build reads: the install's as it has it (installs.maps_text: the editor's lines
        taken out), with the base map's own records after them where it is a map of the library of imported maps
        that the install has no record of (map_sources.py)."""
        maps = installs.maps_text(self.lwr).replace('\r\n', '\n').split('\n')
        if self.library and not any(installs.same_map(mapsini.field(l, 'Name'), self.map)
                                    for l in maplist.records('\n'.join(maps))):
            maps += list(self.library['records'])
        return maps

    def config_lines_of(self, name):
        """A Long War config file's lines as the Build reads them (DefaultLZMutator.ini, DefaultMiniMods.ini), None
        where the install has no such file (plain EW), with a map of the library of imported maps' own lines for the
        base after them where the install has none for it (map_sources.landing_zones_of, mini_mods_of)."""
        path = lwr_file(self.lwr, 'Config', name)
        if not path.is_file():
            return None
        lines = config_text(path)
        if self.library:
            own = (map_sources.landing_zones_of if name == 'DefaultLZMutator.ini' else map_sources.mini_mods_of)(
                self.lwr, self.imported, self.map)
            lines += [l for l in own if l not in lines]
        return lines

    def stream_file(self, stream):
        """A package the base map's records stream: the install's (its EW folder, then the base game's), else a map of
        the library of imported maps' own (its folder: map_sources.stream_file). A BuildError where none has it."""
        src = map_sources.stream_file(self.lwr, self.imported if self.library else None, self.map, stream)
        if src is None:
            raise BuildError('the game install has no %s' % lwr_file(self.lwr, 'CookedPCConsole', '%s.upk' % stream)
                             + (', and the imported map %s has none beside it' % self.map if self.library else ''))
        return src

    def own(self):
        """The base map's name where it is a map of the library of imported maps (its own copies of streams are named
        for it: outputnames.copy_name), else None."""
        return self.map if self.library else None

    def copy_name(self, stream):
        """The name of the variant's copy of a stream of the base map (outputnames.copy_name)."""
        if rope_intro.renames(self.doc.get('skyranger'), intro_kind(stream, self.own())):
            return rope_intro.copy_name(self.variant, self.initial_records(), self.own())
        return outputnames.copy_name(stream, self.variant, self.own())

    def initial_records(self):
        """Base records for path and export checks. Later stages report any unreadable configuration."""
        try:
            return base_records(self.maps_lines(), self.map)
        except (BuildError, OSError, ValueError, installs.InstallError):
            return []

    def intro_names(self, records=None):
        """Copies of the intros used by the base map's records."""
        if records is None:
            records = self.initial_records()
        return [self.copy_name(s) for s in intro_streams(records, self.own())]

    def library_streams(self, records):
        """The streams of the base map's `records` that the install has no file of, which a base of the library of
        imported maps keeps in its folder (its landing copy, a build's stream copies): each ships with the build as a
        copy of the variant's (library_stream_copies, the intro copies). [] for a map of the install."""
        if not self.library:
            return []
        cooked = settings_module.cooked_folders(self.lwr)
        streams = dict.fromkeys(s for r in records for s in mapsini.slot_streams(r))
        return [s for s in streams if not any((folder / ('%s.upk' % s)).is_file() for folder in cooked)]

    def deepest_files(self, names):
        """The files of the build that lie deepest, each (path, what it is): in the work folder, its compile report,
        the edited map's temporary file (package_grow.py writes <map>.grow-tmp beside the map it writes), the map
        with the pieces of other maps staged in it (transplant.py), and in a full build the relight's previews
        (<variant>-<actor>-shadow.png, the actor's name up to PREVIEW_ACTOR characters); and each of `names` (the
        package's maps: the variant, its patch, its intro and stream copies) in the package as it is made in the work
        folder and where it goes."""
        w, v = self.work, self.variant
        files = [(w / 'compile-report.json', 'the compile report'),
                 (w / 'lit' / ('%s.upk.grow-tmp' % v), 'the edited map\'s temporary file'),
                 (w / 'transplant' / 'staged' / ('%s.upk.grow-tmp' % self.map), 'the staged map\'s temporary file')]
        if not self.quick:
            files.append((w / 'lit' / ('%s-%s-shadow.png' % (v, 'X' * PREVIEW_ACTOR)), 'a preview of the relight'))
        for name in names:
            files += [(w / 'package' / 'CookedPCConsole' / ('%s.upk' % name), 'the package\'s %s.upk' % name),
                      (self.output / v / 'CookedPCConsole' / ('%s.upk' % name), 'the package\'s %s.upk' % name)]
        return files

    def check_paths(self, names):
        """Before the costly stages (the snapshot's first step, and preflight with the names the compile adds): a
        BuildError with the code path-too-long when a file the build writes (deepest_files, `names` its package's
        maps) would pass Windows' path limit (PATH_LIMIT, FOLDER_LIMIT for its folder), saying by how many characters,
        on a system where long paths are off (long_paths). It replaces a FileNotFoundError in the middle of the build
        (KB-12); it is no limit of the editor's own. The decoded maps the build keeps in its work folder (decomp.py)
        are not counted: one that can't be written is decoded again by each tool that reads it, which is slower and
        stops nothing (the snapshot stage says so: unpacked)."""
        if long_paths():
            return
        worst = None
        for path, what in self.deepest_files(names):
            full = os.path.abspath(path)
            over = max(len(full) - PATH_LIMIT, len(os.path.dirname(full)) - FOLDER_LIMIT)
            if over > 0 and (worst is None or over > worst[0]):
                worst = (over, full, what)
        if worst:
            over, full, what = worst
            raise BuildError('the builds folder\'s path is too long for this build by %d character%s: %s would be '
                             'written at %s (%d characters), and Windows takes paths of at most %d characters (%d for a '
                             'folder). Put the builds folder on a path at least %d characters shorter: install the editor '
                             'in a shorter folder (Setup), or set the output folder (viewer.py settings --output <folder>)'
                             % (over, '' if over == 1 else 's', what, full, len(full), PATH_LIMIT, FOLDER_LIMIT, over),
                             code='path-too-long')

    def find_picture(self):
        """The picture file the project names (pictures.named), or None, looked up once as the build starts. A build
        of a snapshot (the server's: --saved-file) takes the copy the server captured beside it
        (pictures.beside: <snapshot>.picture.png) when its SHA-256 is the one named, and nothing else, so its picture
        is the one saved with the bytes it was handed, whatever was chosen since; any other build takes the one kept
        with the project (pictures.picture_file)."""
        named = pictures.named(self.doc)
        if not named:
            return None
        if self.saved_file:
            beside = pictures.beside(self.project_path)
            try:
                return beside if beside.is_file() and pictures.sha256(beside.read_bytes()) == named else None
            except OSError:
                return None
        return pictures.picture_file(self.projects, self.doc.get('id'), named)

    def donor_hints(self, library):
        """Start installed donors while the compiler and shell work. A name
        is only a hint. Resolve it from the install, check the scan digest
        and bound work on projects that the compiler may reject.
        """
        added = self.doc.get('added')
        if not isinstance(added, list):
            return []
        names = {c['from']['package'].casefold() for c in added
                 if isinstance(c, dict) and isinstance(c.get('from'), dict)
                 and isinstance(c['from'].get('package'), str)}
        names.discard(self.map.casefold())
        if len(names) < 3:
            return []
        try:
            _, _, donors = library.load()
            wanted = {name + '.upk': donors[name]['sha256'] for name in names if name in donors}
            files = []
            for path in self.install_cooked.iterdir():
                expected = wanted.get(path.name.casefold())
                if expected and sha256(path) == expected:
                    files.append((path.stat().st_size, path))
                    if len(files) == 32:
                        break
            return [p for _, p in sorted(files, reverse=True)]
        except (OSError, KeyError, ValueError):
            return []  # the compiler checks the index and reports the error

    def compile(self, preparing=None):
        # pieces of other maps come from the library in the cache, read from this install
        library = compiler.Library(self.cache, self.lwr, self.imported)
        if preparing is not None:
            import build_shapes
            preparing.enter_context(decomp.warming(self.donor_hints(library)))
            build_shapes.prepare(self.doc.get('added'))
        # (the captured assets, where the project names any: its placed models are made from them alone)
        spec, report = compiler.compile_project(self.doc, self.scene, self.enable, library, self.foreign,
                                                **({'assets': self.pins} if self.pins and self.pins.rows else {}),
                                                **({'materials': self.named} if self.named is not None else {}))
        report['export'] = str(self.export)
        if self.quick:
            # a quick Build that turns the sun or moon keeps the map's shadows of it (light_edits.stale_sun)
            compiler.stale_sun(report)
        self.compile_report = report
        compiler.write_json(self.work / 'compile-report.json', report)
        if report.get('models'):
            self.echo('models: %s' % '; '.join('%s (%s revision %d%s)' % (r['actor'], r['asset'], r['revision'],
                                                                     ', %d meshes' % len(r['cuts']) if len(r['cuts']) > 1 else '')
                                               for r in report['models']))
            if self.quick:
                # (KNOWN-BUGS.md KB-41: a quick build's made pieces take one even light each)
                self.echo('note: a quick build lights each placed model evenly, with no shadows of its own (KB-41); a '
                          'full build bakes its light')
        if spec is None:
            raise BuildError('the project does not compile: %s' % '; '.join(e['message'] for e in report['errors']))
        # the pieces the compiler left out (plan "sturdier prefabs", R4): the build goes on without them, and the
        # Build's window and the manifest name them (the first LEFT_OUT_SHOWN; compile-report.json has them all)
        self.left_out = [dict(actor=e.get('entity') or e.get('target') or '', code=e['code'], message=e['message'])
                         for e in report.get('leftOut') or []]
        # the parts of the document the compiler left out are not read here either: the map size (shell), and the
        # missions list, whose entries the Build can write are the compiler's (report `missions`; None: every record)
        self.stage_kept = not any(e.get('record') == 'stage' for e in report.get('leftOut') or [])
        listed = self.doc.get('missions')
        self.missions_listed = report['missions'] if 'missions' in report else listed if isinstance(listed, list) else None
        # what Long War Rebalance is told of the map (schema 6; the compiler's reading of `lwrMapInfo`): the variant's
        # MapInfo lines, a change of their own that changes nothing in the map
        self.map_info = report.get('lwrMapInfo') or None
        patch_spec, self.native = compiler.native_split(compiler.stream_only(spec))
        if self.native.get('breakAssets'):
            # (the effects and sounds breaking models play: those the base map holds are played from it, the others
            # brought by the staging step: model_breaks.py, transplant.stage_edit)
            self.native['breakAssets'] = self.break_assets_lacking(self.native['breakAssets'])
        self.natives = self.native['copies']
        self.covers = self.native.get('covers') or []
        # invisible ladders (tools/bake/hidden_ladders.py): made in the map by native_copy.py, as cover blocks are
        self.ladder_paths = self.native.get('hiddenLadders') or []
        self.hidden_pieces = bool(self.covers or self.ladder_paths)
        # buildings made from nothing (tools/bake/buildings.py): made in the map by native_copy.py, as cover blocks are
        self.buildings = self.native.get('buildings') or []
        # the map's own buildings changed or deleted (buildings.edit): edited in place by native_copy.py too
        self.building_edits = self.native.get('buildingEdits') or []
        self.any_buildings = bool(self.buildings or self.building_edits)
        # pieces' flags (piece flags plan): the map's own pieces whose flags change where they stand, written in the map
        # by native_copy.py (a copy's flags go with the copy); flags alone change no light
        self.piece_flags = self.native.get('pieceFlags') or []
        # (the map's own pieces broken where they stand go with the flags' step: E6)
        self.piece_blasts = self.native.get('pieceBlasts') or []
        # (and the map's own pieces listed with their building's floor where they stand, F-148: a floor's list grows,
        # no light changes)
        # (the map's own landings tagged for an added EXALT kind's level to remove are settings too: the native edit's
        # retag, the EXALT missions plan, D1)
        # Durability by itself also needs the native writer and leaves the lighting unchanged.
        self.flags_edit = bool(self.piece_flags or self.piece_blasts or self.native.get('pieceDurability')
                               or self.native.get('floorListings') or self.native.get('retag'))
        # the map's own props built broken where they stand (the broken props plan, S21): a mesh changes, so it is an
        # edit of the light as a copy is (the relight takes the old mesh's shadow out and the new one's in), made in
        # the map by native_copy.py (tools/bake/prop_state.py)
        self.states_edit = bool(self.native.get('pieceStates'))
        # effects and ambient sounds moved, copied or deleted (the effects and sounds plan, Part D): made in the map by
        # native_copy.py in both kinds of build; on their own they change no baked light (an effect and a sound are
        # dynamic), so a full build makes them as cover blocks are made, with the map's lighting kept. Lens flares
        # (stage FX6b) are the same: a glare drawn over the picture, no baked light
        # the base map's spawn points moved or given values (the editor spawns plan, SP6) are the same: settings and
        # places the game reads, no light, so they go with the effects (made by native_copy.py, lighting kept)
        self.spawn_edits = {op: len((self.native.get('spawns') or {}).get(op) or []) for op in ('moves', 'values', 'copies', 'deletes')}
        # the map's background sound given another cue, none or another volume (native_sounds.background): a setting
        # of its script, no light, so it goes with the effects too
        self.background_sound = self.native.get('backgroundSound')
        # the diagonal cover the project marks (schema 7; native_copy.diagonal_edit, diagonal_keep.write): tiles the
        # writer works out, no light, so it goes with the effects
        marks = self.native.get('diagonalCover') or {}
        self.marks_edit = bool(marks.get('marks') or marks.get('removed'))
        # the map's fog and post-process members the project changes (game-likeness plan, C5; native_world.apply): its
        # WorldInfo's settings, no baked light, so they go with the effects too
        self.atmosphere = self.native.get('atmosphere')
        # the project's time of day (game-likeness plan, T-S2; native_lights.apply_sun): the map's sun or moon and sky
        # light set in place, drawn live by the game, so it goes with the effects too; the TimeOfDay its records get is
        # the report's (config_lines)
        self.sun = self.native.get('sun')
        self.time_of_day = (report.get('sun') or {}).get('timeOfDay') if self.sun else None
        # turned (its directionChanged), a baked build traces its shadows again for the whole map, with its map of the
        # level and the lighting samples' marks (relight.py --sun-turned, sun_bake.py; T-S4)
        self.sun_turned = bool((self.sun or {}).get('directionChanged') and not self.sun.get('static'))
        # A group of original actors can change a prop's destruction list without any other edit.
        self.effects_edit = bool(self.native.get('breakEffects') or self.background_sound or self.atmosphere or self.sun) or any(
            (self.native.get(k) or {}).get(op) for k in EFFECT_LANES + ('spawns',) for op in ('moves', 'deletes', 'copies', 'values'))
        self.has_patch = bool(patch_spec['objects'])
        # light edits (editor lights plan, 4.5): made in the map by native_copy.py, in both kinds of build
        self.has_lights = has_light_edits(self.native)
        self.lights = light_counts(self.native)
        self.resizes = bool(report.get('stageGrid'))
        # the parts the project cleared (the clear-by-parts plan, section 4): native_copy.py's clear_level, and with the
        # pieces the shell stage's cursor storeys
        self.cleared = self.native.get('cleared')
        # a clear of the lights: the baked lights it takes out by their class go to the relight as taken away
        # (native_copy.cleared_lights; KNOWN-BUGS.md KB-24), so it is a change of the lighting as a light edit is
        self.clears_lights = 'lights' in ((self.cleared or {}).get('parts') or {})
        # the project's landing zones (Clear map plan, section 4): its own lines, and the map's own landings moved in
        # the map (native_spawns.py, run by native_copy.py) where a zone that is also theirs moves them
        self.landing_zones = self.native.get('landingZones')
        # the project's spawn rule (spawns plan, SP8): the variant's ExcludeMaps line, a change of its own
        self.spawn_rules = self.native.get('spawnRules')
        self.moves_landings = bool(self.landing_zones and self.landing_zones.get('own'))
        self.skyranger = self.native.get('skyranger')
        self.skyranger_edit = bool(self.skyranger and (self.skyranger.get('takenOut')
                                                       or (self.skyranger.get('shown') and self.skyranger.get('place'))))
        # a mission's objects moved in their streams (mission types plan, Part E): moved in place in the variant's
        # copies of the streams (stream_copies), and the base map's tiles under a moved solid piece rebuilt
        self.stream_moves = self.native.get('streamMoves') or {}
        if self.stream_moves or self.native.get('streamAdds') or self.deleted_arrays() or self.deleted_patch_parts():
            self.native['streamTiles'] = self.stream_tile_boxes()
        self.stream_tiles = bool(self.native.get('streamTiles'))
        # a clear of the triggers takes what only speaks in the map's own level by the talk rule (the fixes batch plan,
        # C3; F-165): its events that only speak switched off (the alien bases' closing line), and its sight points but
        # those whose remote events start more than talk (native_copy.clear_level's `talk`). With the pieces cleared
        # too, none is kept for what it starts (F-285): what it watches for is gone with the pieces, and its script
        # would still run where nothing stands (the Chryssalid Hive's speaks of the shark, then spawns a Chryssalid)
        parts = (self.cleared or {}).get('parts') or {}
        if 'triggers' in parts:
            own = self.talk_plan().get(Path(self.install_base).stem)
            if own:
                self.cleared['talk'] = dict(events=own['events'], keepSight=[] if 'pieces' in parts else own['keepSight'])
        if not self.has_work():
            if self.left_out:
                raise BuildError('nothing of the project can be built: %s left out (%s)' % (
                    'its one edit is' if len(self.left_out) == 1 else 'its %d edits are' % len(self.left_out),
                    '; '.join(row['message'] for row in self.left_out[:3]) + ('; ...' if len(self.left_out) > 3 else '')))
            raise BuildError('the project changes nothing in the map: no piece, effect, sound, lens flare or spawn point is moved, deleted or '
                             'added, no light or flag is changed, no building is made, the map keeps its size and its '
                             'background sound, no spawn rule is set, Long War Rebalance is told nothing of it, the missions '
                             'are the map\'s and it has no map picture')
        self.spec = self.work / ('%s.json' % self.patch)
        compiler.write_json(self.spec, patch_spec)
        self.copies = self.work / 'native-edit.json'
        compiler.write_json(self.copies, self.native)
        # pieces, effects and sounds of other maps (the effects and sounds plan, FX4): the transplant stage's step
        foreign = sum(1 for c in self.natives if c.get('donor')) + sum(
            1 for k in EFFECT_LANES for c in (self.native.get(k) or {}).get('copies') or [] if c.get('donor'))
        for row in self.left_out[:LEFT_OUT_SHOWN]:
            self.echo('left out: %s' % row['message'])
        # what the edit does to the missions the variant keeps (mission types plan, C3): the build window lists them by
        # mission; the build goes on
        # (a landing warning of an EXALT mission, landing-exalt, is the mission's too; a warning that names its mission by
        # its index or kind only says it first in its words, "<mission>: ...")
        mission_rows = [dict(mission=mission_of(w), message=w['message'], **({'actor': w['actor']} if w.get('actor') else {}))
                        for w in report.get('warnings') or []
                        if str(w.get('code', '')).startswith(('mission-', 'spawn-', 'landing-exalt'))]
        for row in mission_rows[:LEFT_OUT_SHOWN]:
            self.echo('mission: %s' % row['message'])
        # These have no mission marker to select. Keep them out of the Kismet group.
        map_warnings = [w['message'] for w in report.get('warnings') or []
                        if w.get('code') in ('fog-zero-falloff', 'landing-blocked')]
        self.stage('compile', spec=str(self.spec), nativeCopies=len(self.natives), families=list(self.enable),
                   **({'mapWarnings': map_warnings[:LEFT_OUT_SHOWN]} if map_warnings else {}),
                   **({'leftOutPieces': self.left_out[:LEFT_OUT_SHOWN]} if self.left_out else {}),
                   **({'missionWarnings': mission_rows[:LEFT_OUT_SHOWN], 'missionWarningCount': len(mission_rows)}
                      if mission_rows else {}),
                   **({'foreignCopies': foreign} if foreign else {}),
                   **({'coverBlocks': len(self.covers)} if self.covers else {}),
                   **({'hiddenLadders': len(self.ladder_paths)} if self.ladder_paths else {}),
                   **({'pieceFlags': len(self.piece_flags)} if self.piece_flags else {}),
                   **({'flagCopies': n} if (n := sum(1 for c in self.natives if c.get('flags'))) else {}),
                   # props built broken (the broken props plan, S21): where they stand, and copies
                   **({'pieceStates': len(self.native['pieceStates'])} if self.native.get('pieceStates') else {}),
                   **({'stateCopies': n} if (n := sum(1 for c in self.natives if c.get('state'))) else {}),
                   **({'pieceDurability': len(self.native['pieceDurability'])} if self.native.get('pieceDurability') else {}),
                   **({'durabilityCopies': n} if (n := sum(1 for c in self.natives if 'durability' in c)) else {}),
                   **({'buildings': len(self.buildings)} if self.buildings else {}),
                   **({'buildingEdits': len(self.building_edits)} if self.building_edits else {}),
                   **({'cleared': self.cleared} if self.cleared else {}),
                   streamHides=self.native.get('streamHides') or {},
                   nativeBreakGroups=len({c['breakGroup'] for c in self.natives + self.covers if c.get('breakGroup')}),
                   copierCopies=sum(len(o['from']) for o in patch_spec['objects'] if o['type'] == 'copy'),
                   hides=len(self.native['hides']),
                   patchHides=sum(len(o['alsoHide']) for o in patch_spec['objects'] if o['type'] == 'hide'),
                   # the compiler's own light counts give way to the native edit's (light_counts)
                   **({'lights': self.lights} if self.lights else {}),
                   **{k: v for k, v in report['counts'].items() if k != 'lights'})

    def has_work(self):
        """Whether the edit leaves the Build something to make: a piece, light, flag, effect, sound, flare or spawn
        point changed, a building, a size, a clear, landing zones, a mission's objects moved, a spawn rule, what Long
        War Rebalance is told of the map, the project's own list of missions (the records the variant gets are a
        change of their own), Long War's patch levels dropped (their part of a clear alone: KB-39) or a map picture (a
        project that only gives its map a picture builds: LWR map packs plan). The compile step's test, and the one
        drop_untried asks again after it drops copies."""
        return bool(self.natives or self.native['hides'] or self.hidden_pieces or self.has_patch or self.has_lights
                    or self.resizes or self.any_buildings or self.cleared or self.landing_zones is not None
                    or self.native.get('dropPatches') or self.native.get('dropStreams') or self.native.get('streamAreas')
                    or self.native.get('streamScripts') or self.native.get('baseCues')
                    or self.stream_moves or self.native.get('streamHides') or self.native.get('streamValues')
                    or self.native.get('streamAdds') or self.native.get('streamWaves') or self.native.get('streamRemoves')
                    or self.flags_edit or self.effects_edit
                    or self.states_edit or self.marks_edit or self.spawn_rules or self.map_info or self.missions_listed is not None or pictures.named(self.doc)
                    or self.doc.get('mapIdentity') or self.doc.get('blankBase') or self.doc.get('skyranger')
                    or 'loadoutArea' in self.doc)

    def claims(self):
        """Who holds which names now (outputnames.Claims), this project's own left out."""
        games = [self.lwr] + [g for g in self.games if not outputnames.same(g, self.lwr)]
        try:
            return outputnames.Claims(self.projects, self.output, games, self.doc.get('id'), imported=self.imported)
        except outputnames.NamesError as error:
            raise BuildError('the names the build writes can\'t be checked: %s' % error)

    def output_names(self):
        """Every name this build may write: the map, its patch (only when the edit makes one, which the compile has
        said by now: a file of the patch's name that the build never writes doesn't stop it), and its copies of the
        intros its base map's records stream and of the streams the edit changes. (Its texture cache never leaves the
        work folder: its lightmaps go inside the map.)"""
        names = [self.variant] + ([self.patch] if self.has_patch else [])
        records = base_records(self.maps_lines(), self.map)
        names += [self.copy_name(s) for s in intro_streams(records, self.own())]
        if self.council_flight():
            names.append(council_pairs.intro_name(self.variant))
        if self.native.get('councilRope'):
            names.append(council_pairs.rope_name(self.variant))
        streams = set(self.native.get('streamHides') or {}) | set(self.native.get('streamMoves') or {}) | set(self.talk_clears()) \
            | set(self.native.get('streamValues') or {}) | set(self.native.get('streamAdds') or {}) \
            | set(self.native.get('streamAreas') or {}) | set(self.native.get('streamScripts') or {}) \
            | set(self.native.get('streamWaves') or {}) | set(self.native.get('streamRemoves') or {}) \
            | set(self.library_streams(records))
        names += [self.copy_name(s) for s in sorted(streams)]
        return list(dict.fromkeys(names))

    def check_names(self, names):
        """A BuildError naming what holds each of `names` that anything but this project holds (another project's
        output names, another build, a package of the game install...): a build never writes over them."""
        clash = self.claims().conflicts(names)
        if clash:
            raise BuildError('the build would write names that are taken: %s. Save the project under a new name '
                             '(Save as) to give it names of its own, or take away what holds them'
                             % '; '.join('%s (%s)' % (n, what) for n, what in clash))

    def preflight(self):
        """Before the costly stages: every name the build may write is free for this project (check_names), and its
        files with those names fit Windows' path limit (check_paths: the stream copies are known from the compile)."""
        names = self.output_names()
        self.check_names(names)
        self.check_paths(names)

    def patch_and_cook(self):
        if not self.has_patch:
            self.cooked = self.seed_plan = None
            self.stage('patch', skipped='nothing for a patch: the edit is made in the map itself')
            return
        if self.udk is None or not PATCHTOOL.is_file():
            raise BuildError('this edit needs a patch cooked in UDK, %s: set the udk setting to UDK 2011-09 with the '
                             'XComGame stubs (viewer.py settings --udk <folder>), or leave out the pieces the compile '
                             'report lists for the patch' % ('which this copy of the editor does not ship' if self.udk
                                                            else 'and the udk setting is not set'))
        common = ['-Udk', self.udk, '-Work', self.patch_work, '-Lwr', self.lwr]
        ps = ['pwsh', '-NoProfile', '-File', PATCHTOOL]
        self.tool('patch and cook', ps + ['build', self.spec, '-Force'] + common, self.work / 'logs' / 'patchtool-build.log')
        self.tool('patch and cook', ps + ['cook', self.spec] + common, self.work / 'logs' / 'patchtool-cook.log')
        self.cooked = self.udk / 'UDKGame' / 'CookedPC' / 'Maps' / 'patches' / ('%s.udk' % self.patch)
        if not self.cooked.is_file():
            raise BuildError('no cooked patch %s' % self.cooked)
        plan = self.patch_work / self.patch / 'seed-plan-built.tsv'
        self.seed_plan = plan if plan.is_file() and plan.stat().st_size else None
        self.stage('patch', cooked=str(self.cooked), bytes=self.cooked.stat().st_size,
                   seedPlan=str(self.seed_plan) if self.seed_plan else None)

    def shell(self):
        """A base map that is little more than a level and a tile grid (the game's blank map) gets what a battle and
        the later stages need of it, from another map of the install (tools/bake/shell.py): soldier spawn points,
        cursor volumes, a volume to clone rebuild volumes from. The equipped map is the base from here on. A map that
        lacks none of them, which is every other map, is left alone and the stage says nothing.
        A project can also ask for a larger tile grid (`stage: {grid: [nx, ny]}`, tiles, from the map's own corner,
        or [nx, ny, nz] with the levels, from its own bottom): the same tool lays ground over the new area and writes
        the map's tile data for it (prefab plan 5.11, 5.6b)."""
        # (a size the compiler left out is not read: the map keeps its own)
        stage = new_map_ground.stage_for(self.doc, self.doc.get('stage')) if self.stage_kept else None
        stage = stage or {}
        grid = stage.get('grid')    # the compiler has checked it against the map's own
        # (the map's pieces cleared: its own cursor volumes go, and no ground is laid; the other parts change neither)
        cleared = 'pieces' in ((self.cleared or {}).get('parts') or {})
        # Lowering a generated map replaces only the cursor stack. Keep its ground and the authored edits.
        lower = grid and len(grid) == 3 and self.doc.get('blankBase') and grid[2] < self.doc['blankBase']['grid'][2]
        ambient = self.doc.get('prefabTest') and self.map in compiler.STAGE_MAPS
        paths.use('bake')
        import shell
        from package import Package
        try:
            lacking = shell.needs(Package(self.base), building=self.needs_templates())
        except (OSError, ValueError, KeyError, struct.error):
            return      # not a package this stage can read: the stages after it say so
        if not (lacking or grid or stage.get('lines') or stage.get('hideGround') or ambient or cleared):
            return
        out = self.work / 'shell'
        self.tool(None, [sys.executable, '-B', '-u', SHELL, self.base, out, '--cooked', self.install_cooked]
                        + (['--grid', grid[0], grid[1]] if grid else [])
                        + (['--levels', grid[2]] if grid and len(grid) == 3 else [])
                        + (['--grid-lines'] if stage.get('lines') else ['--hide-ground'] if stage.get('hideGround') else [])
                        + (['--ambient-light'] if ambient else [])
                        # a cleared map lays no ground: the user lays floor pieces (Clear map plan, section 7)
                        + (['--no-ground'] if grid and (stage.get('ground') is False or cleared) else [])
                        + (['--clear'] if cleared else ['--refit-cursors'] if lower else [])
                        + self.args_file('shell-floor-off.txt', [x for e in self.piece_flags if e['flags'].get('floor') is False
                                                                 for x in ('--floor-off', e['name'])])
                        + (['--building'] if self.needs_templates() else []),
                  self.work / 'logs' / 'shell.log')
        try:
            report = json.loads((out / 'shell.json').read_text(encoding='utf-8'))
            if not report.get('shelled'):
                return      # it lacks nothing and has that grid already
            self.base = Path(report['shelled'])
            if not self.base.is_file():
                raise ValueError('no equipped map')
        except (OSError, ValueError, KeyError) as error:
            raise BuildError('shell.py equipped no map (%s); see %s' % (error, self.work / 'logs' / 'shell.log'))
        donor = report.get('donor') or {}
        self.shelled = dict(lacked=lacking, donor=donor.get('map'), sha256=donor.get('sha256'),
                            brought=report['brought'])
        if report.get('resized'):
            r = report['resized']
            if r['planesLaid']:
                self.separate_ground_lighting(self.base)
            self.shelled['grid'] = dict(before=r['before'], now=r['grid'], ground=r['ground'], planesLaid=r['planesLaid'],
                                        # the map's own low scenery in the new area: made walkable, or a floor
                                        # already, and the tiles they give floor on queued (F-100)
                                        walkableScenery=len(r.get('walkableScenery') or []),
                                        sceneryFloors=len(r.get('sceneryFloors') or []),
                                        sceneryTilesQueued=r.get('sceneryTilesSeeded', 0),
                                        blocksUnderScenery=len(r.get('blocksUnderScenery') or []),
                                        # the map's camera blocking volumes the new area reaches into, taken out
                                        # (F-252: the camera turned straight down inside them)
                                        cameraVolumesOut=[v['actor'] for v in r.get('cameraVolumesOut') or []],
                                        # the pieces whose Floor the project's flags turn off: left as they are
                                        **({'floorKeptOff': r['floorKeptOff']} if r.get('floorKeptOff') else {}))
        if report.get('gridLines'):
            self.shelled['gridLines'] = report['gridLines']
        if report.get('hiddenGround'):
            self.shelled['hiddenGround'] = report['hiddenGround']
        if report.get('ambientLight'):
            self.shelled['ambientLight'] = report['ambientLight']
        if 'clearedCursors' in report:
            self.shelled['clearedCursors'] = report['clearedCursors']
        self.stage('shell', equipped=str(self.base), **self.shelled)

    def drop_untried(self, error):
        """After a failed transplant or copy stage: the copies marked untried (compiler.Compiler.untried: a class the
        Build has not made before, an assembly's part on its own, a piece the library held back) that the failure names
        (untried_named) are taken out of the native edit with what depends on them: the hide of a moved one (it stays
        where the map has it), the glow lights that would follow them (area-light ops owned by them), an assembly left
        with no part, and a group they broke with that no longer can (unlinked_groups). They are named as left out,
        and the caller runs the stages again. False when the failure names none: it is the build's own, and nothing
        is run again."""
        gone = self.untried_named(error)
        if not gone:
            return False
        labels = {c['label'] for c in gone}
        names = {c['label'].split(':', 1)[-1] for c in gone}
        why = str(error).splitlines()[0][:300]
        self.echo('the Build could not make the edit with %d piece%s of kinds it has not made before (%s): building '
                  'without them' % (len(gone), '' if len(gone) == 1 else 's', why))
        self.native['copies'] = self.natives = [c for c in self.natives if c['label'] not in labels]
        if self.native.get('breakEffects'):
            self.native['breakEffects'] = [a for a in self.native['breakEffects'] if a['parent'] not in labels]
        if self.native.get('effectCopyGroups'):
            self.native['effectCopyGroups'] = [[n for n in group if n not in labels]
                                               for group in self.native['effectCopyGroups']]
        self.native['hides'] = [h for h in self.native['hides'] if h['label'] not in labels]
        made = {c.get('assembly') for c in self.natives}
        if self.native.get('assemblies'):
            self.native['assemblies'] = [m for m in self.native['assemblies'] if m['id'] in made]
        # a dropped copy's copied glow light, a dropped move's moved one: the piece isn't made, or stays where it is
        lights = self.native.get('lights')
        if lights and lights.get('area'):
            lights['area'] = [a for a in lights['area']
                              if not (a.get('op') in ('copy', 'move') and str(a.get('ownerEntity')) in names)]
            self.has_lights, self.lights = has_light_edits(self.native), light_counts(self.native)
        unlinked = self.unlinked_groups(gone)
        dropped = [dict(actor=c['label'].split(':', 1)[-1], code='untried-failed',
                        message='making %s failed: left out%s'
                        % (c['label'].split(':', 1)[-1], ' (it stays where the map has it)' if c['label'].startswith('move:') else ''))
                   for c in gone]
        self.left_out += dropped
        self.untried_dropped = self.untried_dropped + dropped
        # compile-report.json has every piece left out, the Build's own too (its stage and the window show the first
        # LEFT_OUT_SHOWN), each marked by the stage that left it out
        if self.compile_report is not None:
            rows = self.compile_report.setdefault('leftOut', [])
            rows += [dict(record='build', entity=row['actor'], code=row['code'], message=row['message'], stage='leftout')
                     for row in dropped]
            if isinstance(self.compile_report.get('counts'), dict):
                self.compile_report['counts'] = dict(self.compile_report['counts'], leftOut=len(rows))
            compiler.write_json(self.work / 'compile-report.json', self.compile_report)
        for g in unlinked:
            self.echo('break group %d no longer breaks together: a piece of it could not be made' % g)
        self.copies = self.work / 'native-edit.json'
        compiler.write_json(self.copies, self.native)
        for folder in (self.work / 'transplant', self.work / 'lit'):
            if folder.exists():
                shutil.rmtree(folder)
        # (cumulative: a second failure that names another untried piece drops it too, and the stage lists both)
        self.stage('leftout', pieces=self.untried_dropped[:LEFT_OUT_SHOWN], count=len(self.untried_dropped), reason=why,
                   **({'groupsUnlinked': unlinked} if unlinked else {}))
        if not self.has_work():
            raise BuildError('nothing of the project can be built: its %d piece%s could not be made (%s)'
                             % (len(self.untried_dropped), '' if len(self.untried_dropped) == 1 else 's', why))
        return True

    def untried_named(self, error):
        """The untried copies a failure is about: those whose name (the copy's, or the moved piece's) or whose source
        actor its message names, or the last LOG_TAIL lines of the failing tool's log (the "see <log>" of _run's
        error, where a tool's traceback ends). [] when it names none."""
        untried = [c for c in self.natives if c.get('untried')]
        if not untried:
            return []
        text = str(error)
        log = re.search(r'; see (.+?)\s*$', text)
        if log:
            try:
                text += '\n' + '\n'.join(Path(log.group(1)).read_text(encoding='utf-8', errors='replace').splitlines()[-LOG_TAIL:])
            except OSError:
                pass

        def named(c):
            return any(n and re.search(r'(?<!\w)%s(?!\w)' % re.escape(n), text)
                       for n in (c['label'].split(':', 1)[-1], str(c.get('actor') or '')))
        return [c for c in untried if named(c)]

    def unlinked_groups(self, gone):
        """The break groups a dropped copy broke with that can't break together without it, by the compiler's rule
        (Compiler.groups): two breakable pieces, or one and a cover block, with one of them made in the map, or a made
        wall with a prop or a block. Their numbers are taken off the copies, cover blocks and made walls left, and their
        map pieces out of breakOriginals, so the edit links no group short of its pieces (native_copy.py refuses one).
        Returns those numbers."""
        touched = sorted({g for c in gone for g in (c.get('breakGroup'), c.get('wallGroup')) if g})
        undone = []
        for g in touched:
            copies = [c for c in self.natives if c.get('breakGroup') == g]
            originals = [o for o in self.native.get('breakOriginals') or [] if o.get('group') == g]
            blocks = [c for c in self.covers if c.get('breakGroup') == g]
            walls = [c for c in self.natives if c.get('wallGroup') == g]
            links = len(copies) + len(originals)
            if (walls and (links or blocks)) or (links >= (1 if blocks else 2) and (blocks or copies)):
                continue
            undone.append(g)
            for c in copies + blocks:
                c.pop('breakGroup', None)
            for c in walls:
                c.pop('wallGroup', None)
            if 'breakOriginals' in self.native:
                self.native['breakOriginals'] = [o for o in self.native['breakOriginals'] if o.get('group') != g]
        return undone

    def break_assets_lacking(self, wanted):
        """The native edit's `breakAssets` ([{path, donor}]) the base map does not hold by path, each as a particle
        system or a sound cue: what the staging step must bring (none: no staging for them)."""
        from package import Package
        p = Package(str(self.base))
        return [a for a in wanted if not ((p.by_name.get(a['path']) or 0) > 0
                                          and p.cls(p.by_name[a['path']]) in ('ParticleSystem', 'SoundCue'))]

    def transplant(self):
        """Pieces of other maps (the native edit's copies with a donor), and effects and sounds of other maps (its
        `effects`, `sounds` and `flares` lanes' copies with a donor: the effects and sounds plan, stage FX4): each staged in a
        copy of the base map, with what it depends on (tools/bake/transplant.py). The copier then reads the staged map
        and the edit naming the staged actors. Without such a piece nothing is done."""
        self.source, self.donors, self.sound_brought = self.base, [], None
        foreign_effects = any(c.get('donor') for k in EFFECT_LANES
                              for c in (self.native.get(k) or {}).get('copies') or [])
        # the background sound's cue from another map (its `donor`): brought as an asset into the staged map
        foreign_sound = bool((self.background_sound or {}).get('donor'))
        # a made wall's face that shows a look of another map (the compiler's faceDonors): its materials brought
        foreign_faces = any(d['map'].lower() != str(self.map).lower() for c in self.natives for d in c.get('faceDonors') or [])
        # (and a made shape's skin whose look names another map: its material brought the same way)
        if not foreign_faces and any((c.get('generated') or {}).get('kind') == 'shell' for c in self.natives):
            import made_shell
            foreign_faces = any(made_shell.skin_looks(c.get('generated'), self.map) for c in self.natives)
        # (and a placed model on a map other than its material's control's: the control brought the same way,
        # wall_faces.skin_donors)
        # (and a made piece's zone in a material made from pictures: its base's master and physical material,
        # custom_materials.donors and phys_donors)
        import custom_materials
        if not foreign_faces and any((c.get('generated') or {}).get('kind') == 'model' or custom_materials.custom_rows([c])
                                     for c in self.natives):
            import wall_faces
            foreign_faces = bool(wall_faces.skin_donors(self.natives, self.map))
        # (and the effects and sounds a breaking model plays, from the map that holds them: model_breaks.py)
        foreign_breaks = any(a.get('donor') for a in self.native.get('breakAssets') or [])
        # (and the game materials named on made pieces' zones: their sources chosen now, in the native edit's rows, and
        # brought where the map lacks them: build_materials.py)
        named = self.choose_named()
        if not (any(c.get('donor') for c in self.natives) or foreign_effects or foreign_sound or foreign_faces
                or foreign_breaks or named):
            return
        out = self.work / 'transplant'
        self.tool(None, [sys.executable, '-B', '-u', TRANSPLANT, self.base, out, '--edit', self.copies, '--cooked',
                         self.install_cooked] + (['--imported', self.imported] if self.imported else []),
                  self.work / 'logs' / 'transplant.log')
        try:
            report = json.loads((out / 'transplant.json').read_text(encoding='utf-8'))
            self.source, self.copies = Path(report['staged']), out / 'native-edit.staged.json'
            if not (self.source.is_file() and self.copies.is_file()):
                raise ValueError('no staged map')
        except (OSError, ValueError, KeyError) as error:
            raise BuildError('transplant.py staged no map (%s); see %s' % (error, self.work / 'logs' / 'transplant.log'))
        self.donors = [dict(map=d['map'], sha256=d['sha256'], file=d['file'], pieces=d['pieces'],
                            effects=d.get('effects', 0), flares=d.get('flares', 0), objectsBrought=d['objectsBrought'],
                            objectsReused=d['objectsReused'], cut=d['cut'], sizes=d.get('sizes', []),
                            bytes=d['bytes']) for d in report['donors']]
        sound = report.get('backgroundSound')
        self.sound_brought = sound and dict(cue=sound['cue'], map=sound['map'], objectsBrought=sound['objectsBrought'],
                                            **({'bytes': sound['bytes']} if 'bytes' in sound else {}))
        self.named_brought = report.get('namedMaterials') or self.named_brought
        # (the effects and sounds brought for breaking models, with what each brought: the weight's `effect` rows)
        self.breaks_brought = report.get('breakAssets') or None
        # (the materials of the looks of other maps that made walls' faces show: tools/bake/wall_faces.py)
        faces = [dict(map=d['map'], materials=d['materials'], objectsBrought=d['objectsBrought'], bytes=d['bytes'])
                 for d in report.get('faceMaterials') or []]
        self.stage('transplant', staged=str(self.source), foreignPieces=report['foreignPieces'],
                   donors=[dict(map=d['map'], pieces=d['pieces'], effects=d['effects'], flares=d['flares'],
                                objectsBrought=d['objectsBrought'],
                                bytes=d['bytes'], cut=len(d['cut']), otherSizes=len(d['sizes'])) for d in self.donors],
                   **({'backgroundSound': self.sound_brought} if self.sound_brought else {}),
                   **({'faceMaterials': faces} if faces else {}))

    def choose_named(self):
        """The sources of the game materials the native edit's copies name on their slots (build_materials.choose, on
        the attempt's capture), written into the edit; True where one is to be brought into the map (the staging step
        must run). A material no source is had for is taken off its slots, said in the log and the manifest."""
        if not self.starter_source and not any(c.get('materialSlots') for c in self.natives or []):
            return False
        if self.named_chosen is not None:
            # (a try after a copy was dropped: the sources stay as chosen, in the rows)
            return bool(self.starter_source) or build_materials.brings(self.natives)
        self.named_chosen = build_materials.choose(self.natives, self.named, self.base, self.install_cooked, self.lwr,
                                                   self.imported, starter=self.starter_source)
        if self.starter_source:
            import surface_paint
            source = {k: self.starter_source[k] for k in build_materials.SOURCE_KEYS}
            slot = dict(slot=1, material=dict(path=surface_paint.MATERIAL, source=source))
            self.native['starterGround'] = dict(materialSlots=[slot])
        for row in self.named_chosen['left']:
            self.echo('warning: %s%s is left off (the pieces keep their look\'s own material there): %s'
                      % (row['path'], ', the destroyed twin of %s,' % row['twinOf'] if row.get('twinOf') else '', row['words']))
        compiler.write_json(self.copies, self.native)
        return self.named_chosen['bring']

    def apply_starter(self):
        """After the shell and donor staging, before any native edit or light calculation."""
        if not self.starter_layout or not self.starter_layout['blocks']:
            return
        import starter_draw
        target = self.work / 'starter' / self.source.name
        try:
            result = starter_draw.write(self.source, target, self.doc, self.starter_layout, quick=self.quick)
            if result is None:
                self.echo('Keeping the original ground chart. No matching clear Quick lightmap rectangle.')
                return
            edit = json.loads(self.copies.read_bytes())
            edit.setdefault('starterGround', {})['actors'] = [row['actor'] for row in result['placements']]
            compiler.write_json(self.copies, edit)
        except (OSError, ValueError, KeyError, struct.error, RuntimeError) as error:
            raise BuildError(f'Cannot prepare starter ground. {error}') from None
        self.source, self.starter_result = target, result
        if result.get('stock'):
            self.echo('Starter lightmap edges inset on %d original planes' % result['blocks'])
        else:
            self.echo('Starter ground painted on %d planes with %d drawing meshes' % (result['blocks'], result['meshes']))

    def relight_result(self, failed=0):
        """Check the child report even after a successful exit. A failed receiver cannot be retried as a bad copy."""
        path = self.lit / ('%s.relight.json' % self.variant)
        try:
            rec = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as error:
            raise BuildError(f'Could not read the lighting report {path}: {error}', code='relight-failed') from None
        omitted = (rec.get('skipped') or []) + [s for s in rec.get('shadowMaps') or [] if 'skipped' in s]
        errors = [s for s in omitted if s.get('failed')]
        excluded = len(omitted) - len(errors)
        failed = max(failed, rec.get('failed', 0), len(errors))
        if failed:
            self.stage('light', cache=None, baked=True, written=0, failed=failed, excluded=excluded)
            examples = '; '.join(f"{s['component']}: {s.get('reason') or s.get('skipped')}" for s in errors[:5])
            raise BuildError(f'{failed} lighting receivers failed, {excluded} excluded by rule. {examples} See {path}',
                             code='relight-failed')
        return rec, excluded

    def light(self):
        self._fixture = None       # another attempt can rewrite the same file, even within a clock tick
        self.lit = self.work / 'lit'
        if self.quick:
            return self.edit_unbaked()
        # New map's static sun is in the lightmaps. Changing its colour or intensity
        # also needs a relight. Only dominant lights have separate sun shadow maps.
        relight_sun = self.sun_turned or (self.sun or {}).get('static')
        if not (self.starter_result or self.natives or self.native['hides'] or self.hidden_pieces or self.has_lights or self.any_buildings or self.cleared
                or self.moves_landings or self.skyranger_edit or self.has_patch or self.flags_edit or self.effects_edit
                or self.marks_edit or relight_sun or self.states_edit):
            # landing-zone lines alone (Clear map plan, section 4), a spawn rule (spawns plan, SP8), or a larger grid
            # (the shell stage's, with a mission's objects moved in their stream or not): nothing in the map's light
            # changes, so nothing is relit, and the variant reads the map's own lightmaps (lighting unchanged; the
            # stage says so as cover blocks alone do, not as a quick build's). A grown grid sent to the relight had
            # no edit for it, and the relight refused (KB-2, T-37)
            return self.edit_unbaked(unchanged=True)
        if (self.hidden_pieces or self.any_buildings or self.cleared or self.flags_edit or self.effects_edit
                or self.marks_edit) and not (
                self.starter_result or self.natives or self.native['hides'] or self.has_lights or self.clears_lights or self.has_patch
                or self.moves_landings or self.skyranger_edit or relight_sun or self.states_edit):
            # cover blocks alone: hidden pieces change no baked light (a hidden actor casts no baked shadow,
            # shadows.py), so there is nothing to relight. The map is made as a quick build makes it and keeps the
            # original's lightmaps: lighting unchanged, no texture cache. The same for buildings made from nothing:
            # volumes and lists, no light. A landing moved in place is relit: its grounded Skyranger casts a shadow,
            # which goes with it (F-98). Pieces' flags alone are settings the game reads, not light: the same. So are
            # effects and sounds moved, copied or deleted (the effects and sounds plan). The map is the base map, or
            # the staged one with the effects and sounds of other maps in it (transplant)
            self.cache_name, self.unchanged = None, True
            self.tool('making the edit in the map', [sys.executable, '-B', '-u', NATIVE_COPY, self.source, self.lit,
                                                    self.variant, '--copies', self.copies] + self.copy_args(),
                      self.work / 'logs' / 'native-copy.log')
            self.relit = dict(written=0, unchanged=0, skipped=0, shadowMaps=0, copies=[], nativeCopies=[], hidden=0,
                              lightingUnchanged=True, coverBlocks=len(self.covers),
                              **({'hiddenLadders': len(self.ladder_paths)} if self.ladder_paths else {}),
                              **self.building_record(),
                              **self.flag_record(), **self.diagonal_record(), **self.size_record())
            self.stage('light', cache=None, baked=True, **self.relit)
            return
        self.cache_name = cache_name(self.variant)
        # the relit pieces of this project's last baked build are kept, and taken again where the new edit leaves a
        # piece's lights and reaching edits as they were (relight.py PieceCache; faster-bake plan, 3.7)
        pieces = ['--piece-cache', self.output / '.work' / 'pieces' / self.variant, '--base',
                  sha256(self.source if self.starter_result else self.base)]
        if (self.starter_result or self.natives or self.native['hides'] or self.hidden_pieces or self.has_lights or self.clears_lights or self.any_buildings
                or self.moves_landings or self.skyranger_edit or self.stream_tiles or self.flags_edit or relight_sun or self.states_edit):
            # the edit made in the map (copies, hides, light edits), lit there; anything left in the patch modelled
            # as an edit
            # (the map is the base map, or the staged one with the pieces of other maps in it: those are lit from
            # nothing where they stand; a turned sun is turned there, and its shadows traced again: --sun-turned)
            self.tool('copying and relighting',
                      [sys.executable, '-B', '-u', NATIVE_COPY, self.source, self.lit, self.variant, '--copies',
                       self.copies, '--bake', '--cache', self.cache_name, '--receivers-near', '%g' % self.radius]
                      + pieces + (['--edit-spec', self.spec] if self.has_patch else [])
                      + (['--sun-turned'] if self.sun_turned else []) + self.copy_args()
                      + (['--preview-environment', *self.preview_environment] if self.preview_environment is not None else []),
                      self.work / 'logs' / 'native-copy.log')
        else:
            # the relight alone, on a copy of the map whose name table holds the cache's name (named_base)
            self.tool('relighting', [sys.executable, '-B', '-u', RELIGHT, self.named_base(), self.lit, self.variant,
                                     '--cache', self.cache_name, '--edit-spec', self.spec, '--receivers-near',
                                     '%g' % self.radius] + pieces,
                      self.work / 'logs' / 'relight.log')
        rec, excluded = self.relight_result()
        # a completed calculation that changes no texel (plan 4.4): the map keeps the original's lightmaps, and there
        # is no texture cache to ship
        self.unchanged = bool(rec.get('lightingUnchanged'))
        if self.unchanged:
            self.cache_name = None
        # the components the relight wrote a lightmap or a sun shadow map for (the manifest's relitComponents, by
        # which the server exports the Build's own light: tools/viewer/build_light.py)
        self.relit_components = sorted({r['component'] for r in (rec.get('components') or []) + (rec.get('shadowMaps') or [])
                                        if isinstance(r, dict) and isinstance(r.get('component'), str) and 'skipped' not in r})
        self.relit = dict(written=len(rec['components']), unchanged=len(rec.get('unchanged') or []),
                          skipped=len(rec.get('skipped') or []), failed=0, excluded=excluded,
                          shadowMaps=sum(1 for s in rec.get('shadowMaps') or [] if 'skipped' not in s),
                          copies=[(c['source'], c['triangles']) for c in rec.get('copies') or []],
                          nativeCopies=[(c['copy'], c['source']) for c in rec.get('nativeCopies') or []],
                          # pieces of other maps, lit from nothing where they stand (relight.py --foreign-copy)
                          **({'foreignCopies': [c['copy'] for c in rec['foreignCopies']]} if rec.get('foreignCopies') else {}),
                          hidden=len(self.native['hides']), lightingUnchanged=self.unchanged)
        # texels the relight's writes changed in the lightmaps of pieces it was not relighting (relight.py's warning):
        # carried as a record of its own, so the build window says it once the log has scrolled past
        other = other_pieces_changed(rec.get('otherPiecesChanged'))
        if other:
            self.relit['otherPiecesChanged'] = other
        if rec.get('sun'):
            # the turned sun's map of the level and lighting samples made again (the shadow maps are counted above),
            # and the pieces wholly in its old shadow given shadow maps of the new one (the writer's record)
            sun = rec['sun']
            try:
                fixture = self.fixture()
                given = len(((fixture.get('nativeCopies') or {}).get('sunShadowMaps') or {}).get('given') or [])
            except (OSError, ValueError, AttributeError):
                given = 0
            self.relit['sunTurned'] = dict(levelMaps=len(sun.get('maps') or []), notes=sun.get('notes') or [],
                                           samplesChanged=(sun.get('samples') or {}).get('changed'),
                                           piecesGivenShadowMaps=given)
        if self.lights:
            self.relit['lights'] = dict(self.lights, **self.light_record())
        self.relit.update(self.building_record())
        self.relit.update(self.flag_record())
        self.relit.update(self.diagonal_record())
        self.relit.update(self.size_record())
        self.stage('light', cache=self.cache_name, baked=True, **self.relit)

    def named_base(self):
        """The map the relight alone reads (an edit only the patch makes): a copy of it in the work folder, written by
        the growing writer (package_grow.py) with the variant cache's name added to its name table, so the relight can
        write that name into the textures it moves there (lightmap_writer.cache_fname). The game install's file is
        never written; the copy reads the texture caches where the map does (tfc-folder.txt)."""
        paths.use('bake')
        import lightmap_writer
        from package import link_caches
        folder = self.work / 'named'
        folder.mkdir(parents=True, exist_ok=True)
        named = folder / Path(self.base).name
        self.name_tool(self.base, named, lightmap_writer.cache_table_name(self.cache_name))
        link_caches(folder, Path(self.base).parent)
        return named

    @staticmethod
    def _name_copy(src, dst, text):
        """`src` written to `dst` by the growing writer with `text` added to its name table (nothing else changes:
        the tables move to the end, test_package_grow)."""
        import package_grow
        g = package_grow.Grower(str(src))
        g.name(text)
        g.write(str(dst))

    def needs_templates(self):
        """Whether the map must have a building and a plain floor volume to clone: a building made from nothing, or a
        new box in one of the map's own buildings."""
        return bool(self.buildings) or any(v is None for e in self.building_edits if not e.get('deleted')
                                           for f in e['floors'] for v in f['volumes'])

    def fixture(self):
        """The native writer's finished JSON, read only. Each projection keeps its own failure policy."""
        path = self.lit / ('%s.fixture.json' % self.variant)
        stamp = path.stat()
        key = (path, stamp.st_ino, stamp.st_size, stamp.st_mtime_ns)
        if self._fixture is None or self._fixture[0] != key:
            self._fixture = key, json.loads(path.read_text(encoding='utf-8'))
        return self._fixture[1]

    def wall_debris_record(self):
        """Native generated walls that acquired brick decorations, in both quick and baked builds."""
        path = self.lit / ('%s.fixture.json' % self.variant)
        if not path.is_file():
            return {}
        fixture = self.fixture()
        rows = [dict(actor=w['copy'], brickChunks=w['brickChunks'], rubblePiles=w.get('rubblePiles', 0))
                for w in (fixture.get('nativeCopies') or {}).get('generatedWalls', []) if w.get('brickChunks')]
        return {'wallDebris': rows} if rows else {}

    def quick_light_record(self):
        """Count sampled and inherited lightmaps separately for unbaked generated geometry."""
        if not self.quick or not (self.lit / (self.variant + '.fixture.json')).is_file():
            return {}
        rows = (self.fixture().get('nativeCopies') or {}).get('generatedWalls') or []
        made = [w for w in rows if w.get('kind') in ('fracWall', 'fracSlab', 'ground', 'shell', 'model')]
        if not made:
            return {}
        fallback = [w['label'] for w in made if not w.get('light')]
        return dict(quickLighting=dict(sampled=len(made) - len(fallback), inherited=len(fallback),
                                       examples=fallback[:10]))

    def building_record(self):
        """What the writer's record says of the buildings made from nothing and of the map's own edited in place (the
        fixture manifest's nativeCopies `buildings` and `buildingEdits`): each one's volumes and how many pieces each
        floor lists. {} without any."""
        if not self.any_buildings:
            return {}
        try:
            m = self.fixture()
            made = m['nativeCopies']['buildings']
            edited = m['nativeCopies'].get('buildingEdits') or []
        except (OSError, ValueError, KeyError):
            return {}
        return dict(**({'buildingEdits': [dict(id=e['id'], actor=e['actor'], deleted=e['deleted'],
                                               **({} if e['deleted'] else dict(moved=e['moved'], volumes=e['volumes'],
                                                                               pieces=e['pieces']))) for e in edited]}
                       if edited else {}),
                    buildings=[dict(id=b['id'], name=b['name'], kind=b['kind'], volume=b['copy'],
                                    floors=[dict(volumes=f['volumes'], pieces=len(f['members']),
                                                 cutDown=sum(1 for x in f['members'] if x['cutdown']))
                                            for f in b['floors']], unread=b['unread']) for b in made])

    def flag_record(self):
        """What the writer's record says of the pieces' flags (the fixture manifest's nativeCopies `pieceFlags`): how
        many pieces had flags written in place and on copies, the properties written, the tile regions worked out
        again, and the pieces whose request the writer refused (named in the log too); and the pieces listed with
        their building's floor though they collide with nothing (`forcedListings`, F-148). {} without any."""
        if not (self.flags_edit or any(c.get('flags') or c.get('hidesWithFloor') for c in self.natives)):
            return {}
        try:
            m = self.fixture()
            f = m['nativeCopies'].get('pieceFlags')
            listed = m['nativeCopies'].get('forcedListings') or []
        except (OSError, ValueError, KeyError, AttributeError):
            return {}
        out = {'forcedListings': listed} if listed else {}
        if not f:
            return out
        for name in f.get('refused') or []:
            self.echo('flags not written: %s (the writer found its settings ambiguous; see native-copy.log)' % name)
        tiles = f.get('tiles') or {}
        return dict(out, pieceFlags=dict(inPlace=len(f.get('inPlace') or []), onCopies=len(f.get('onCopies') or []),
                                         written=f.get('written', 0), refused=f.get('refused') or [],
                                         regions=len(tiles.get('regions') or []), seeded=tiles.get('seeded', 0),
                                         ladders=sum(1 for l in m['nativeCopies'].get('ladders') or [] if l.get('inPlace'))))

    def size_record(self):
        """What the writer's record says of the copies sized or mirrored (the fixture manifest's nativeCopies `copies`
        with a `sizeBy`): how many, and those sized unevenly whose mesh's collision is a box, sphere or capsule
        (`collisionLost`, native_copy.collision_lost), each said in the log as a warning: the game cannot size those
        shapes unevenly, so such a piece collides with nothing in the battle (EXP-117, F-319). {} without any."""
        try:
            m = self.fixture()
            copies = [c for c in m['nativeCopies'].get('copies') or [] if c.get('sizeBy')]
        except (OSError, ValueError, KeyError, AttributeError):
            return {}
        if not copies:
            return {}
        lost = [dict(copy=c.get('label') or c.get('actor'), sizeBy=c['sizeBy'], meshes=c['collisionLost'])
                for c in copies if c.get('collisionLost')]
        for r in lost:
            self.echo('warning: %s is sized unevenly (%s) and its collision is a box, sphere or capsule (%s), which the '
                      'game cannot size so: it collides with nothing in the battle (units walk through it, it gives no '
                      'cover, shots pass through). The same size on each axis keeps its collision'
                      % (r['copy'], ' x '.join('%g' % abs(v) for v in r['sizeBy']), ', '.join(n.split('.')[-1] for n in r['meshes'])))
        return dict(sizes=dict(copies=len(copies), **({'collisionLost': lost} if lost else {})))

    def diagonal_record(self):
        """What the writer's record says of the diagonal cover (the fixture manifest's nativeCopies `diagonalCover`,
        diagonal_keep.write): the project's marks as written (each mark's place, its corners, its cover flags, the
        corners with no wall toward them and whether its tile has no floor), how many of the map's marked tiles the
        project took it from, how many corners copies carried, and the marks off the grid. A corner with no wall and a
        mark with no floor are said in the log as warnings: the game gives a unit there cover against nothing, or no
        cover. Kept for the manifest (self.diagonal), where the Diagonal cover view's panel reads it (builds.py's
        package summary). {} without any."""
        try:
            m = self.fixture()
            d = m['nativeCopies'].get('diagonalCover') or {}
        except (OSError, ValueError, KeyError, AttributeError):
            return {}
        whole = d.get('whole') or []
        marks = [dict(at=r.get('at'), tile=r['tile'], toward=r['mark'], cover=r['cover'], **({'half': r['half']} if r.get('half') else {}),
                      **({'noWall': r['noWall']} if r.get('noWall') else {}), **({'noFloor': True} if r.get('noFloor') else {}))
                 for r in whole if r.get('mark')]
        record = dict(marks=marks, removed=sum(1 for r in whole if r.get('removed')),
                      carried=sum(1 for r in whole if r.get('newCorner')),
                      **({'outside': d['outside']} if d.get('outside') else {}))
        if not (marks or record['removed'] or record['carried'] or d.get('outside')):
            return {}
        for r in marks:
            if r.get('noWall'):
                self.echo('warning: diagonal cover on tile %s toward %s, where no wall stands: the game gives a unit there '
                          'cover against nothing that way' % (tuple(r['tile']), ' and '.join(str(tuple(c)) for c in r['noWall'])))
            if r.get('noFloor'):
                self.echo('warning: diagonal cover marked on tile %s, which has no floor of its own: the game gives it no '
                          'cover' % (tuple(r['tile']),))
        for at in d.get('outside') or []:
            self.echo('warning: a diagonal cover mark at %s is off the map\'s tile grid: left out' % ([round(v) for v in at],))
        self.diagonal = record
        return dict(diagonalCover=dict(marks=len(marks), noWall=sum(1 for r in marks if r.get('noWall')),
                                       noFloor=sum(1 for r in marks if r.get('noFloor')), removed=record['removed'],
                                       carried=record['carried']))

    def built_actors(self):
        """Which built actor each project piece made as a new actor of the map became (the fixture manifest's
        nativeCopies `copies`, each with its label and copy): {the project's name for the piece: the built actor's
        path}. The project's name is a moved original's actor (its copy's label `move:<name>`) or an added piece's output
        name (`added[].actor`, whose last part is its copy's label); a made piece the compiler cut into parts
        (`<name>_part<k>`) has its parts' actors, in order. Quick and baked manifests carry these paths for the
        build checks. Only a relit map also includes asBuilt, for the editor's lighting preview."""
        try:
            m = self.fixture()
            copies = (m.get('nativeCopies') or {}).get('copies') or []
        except (OSError, ValueError, AttributeError):
            return {}
        added = {a['actor'].split('.')[-1]: a['actor'] for a in self.doc.get('added') or []
                 if isinstance(a, dict) and isinstance(a.get('actor'), str)}
        out, parts = {}, {}
        for c in copies:
            label, copy = c.get('label'), c.get('copy')
            if not (isinstance(label, str) and isinstance(copy, str)):
                continue
            if label.startswith('move:'):
                out['TheWorld.PersistentLevel.' + label[len('move:'):]] = copy
            elif label in added:
                out[added[label]] = copy
            elif re.fullmatch(r'SkyDome_time[1-9]\d*', label):
                # light_edits synthesises these project pieces from the time-of-day selection.
                out['TheWorld.PersistentLevel.' + label] = copy
            elif (part := re.fullmatch(r'(.+)_part(\d+)', label)) and part.group(1) in added:
                parts.setdefault(added[part.group(1)], []).append((int(part.group(2)), copy))
        out.update({actor: [copy for _, copy in sorted(found)] for actor, found in parts.items()})
        return dict(sorted(out.items()))

    def model_light(self, actors):
        """A baked Build's placed models' light as built (the manifest's `modelLight`, stage L3a of the asset library
        plan; research/editor-contracts.md 26.6): for each placement the compile placed, the actor `builtActors`
        (`actors`) names for each of its meshes in cut order, each mesh's light key, layout digest, rectangle and
        triangles from the copy tool's record of it (frac_walls.model_record's `layout`), by which the editor binds
        each part's lightmap to the page's mesh of that placement. None where the build placed no model; a placement
        whose meshes the record or the actors don't name in full is left out (the editor lights it live)."""
        rows = (self.compile_report or {}).get('models') or []
        if not rows:
            return None
        try:
            m = self.fixture()
            walls = [w for w in (m.get('nativeCopies') or {}).get('generatedWalls') or [] if w.get('kind') == 'model']
        except (OSError, ValueError, AttributeError):
            return None
        by_id = {a.get('id'): a['actor'] for a in self.doc.get('added') or []
                 if isinstance(a, dict) and isinstance(a.get('actor'), str)}
        by_short = {a.split('.')[-1]: a for a in by_id.values()}
        placements = []
        for row in rows:
            actor = by_id.get(row['placement']) or by_short.get(row['actor'])
            built = actors.get(actor) if actor else None
            built = [built] if isinstance(built, str) else built
            mine = sorted((w for w in walls if w.get('placement') == row['placement'] and isinstance(w.get('layout'), dict)),
                          key=lambda w: w['cut'][0])
            n = len(row.get('cuts') or [])
            if not built or len(built) != n or len(mine) != n or [w['cut'] for w in mine] != [[k, n] for k in range(n)] \
                    or any(b.split('.')[-1] != w.get('copy') for b, w in zip(built, mine)):
                continue
            placements.append(dict(placement=row['placement'], actor=actor, asset=row['asset'], digest=row['digest'],
                                   scale=row['scale'], key=mine[0]['layout']['key'],
                                   parts=[dict(cut=k, actor=b, layout=w['layout']['layout'], rect=w['layout']['rect'],
                                               triangles=w['layout']['triangles'])
                                          for k, (b, w) in enumerate(zip(built, mine))]))
        return dict(version=MODEL_LIGHT_VERSION, placements=placements) if placements else None

    def light_record(self):
        """What the writer's record says of the light edits (the fixture manifest's `lights`): the receivers each
        light was listed in, those in reach without a texture lightmap, the recipe imports, and which project
        lights the game still draws live. The writer can discover a copied lamp's switch after compilation."""
        try:
            m = self.fixture()
        except (OSError, ValueError):
            return {}
        lights = m.get('lights') or {}
        live = sorted(e['name'] for e in lights.get('edits') or [] if e.get('breakable') and e.get('name'))
        shadows = {e['name']: e['shadows'] for e in lights.get('edits') or []
                   if e.get('breakable') and e.get('name') and e.get('shadows')}
        return dict(policy=lights.get('policy'), registered=len(lights.get('registered') or {}),
                    unregistered=len(lights.get('unregistered') or []),
                    **({'live': live} if live else {}),
                     **({'liveShadows': shadows} if shadows else {}),
                    createdImports=sorted({str(i) for e in lights.get('edits') or [] for i in e.get('created') or []}))

    def edit_unbaked(self, unchanged=False):
        """A quick build's light stage: the edit made in the map as a full build makes it (the copies as new actors
        in their tiles, the hidden pieces taken out, ladders, doors, columns, floors and vans), by the same
        native_copy.py without --bake. Nothing is relit: the copies read their originals' lightmaps and shadow maps
        (EXP-20 run 2), and there is no texture cache. Only the lighting differs from a full build's map.
        `unchanged`: a full build whose edit changes no light (light's first case): the same map, the stage recorded
        as baked with the lighting unchanged, as a full build of cover blocks alone records it."""
        self.cache_name = None
        self.unchanged = unchanged
        if (self.starter_result or self.natives or self.native['hides'] or self.hidden_pieces or self.has_lights or self.any_buildings or self.cleared
                or self.moves_landings or self.skyranger_edit or self.stream_tiles or self.flags_edit or self.effects_edit or self.marks_edit
                or self.states_edit):
            # light edits too: the same actor and component changes as a full build's, receivers' lightmap lists left
            # as they are (editor lights plan, 4.3). The map is the base map, or the staged one with the pieces of
            # other maps in it (transplant)
            self.tool('making the edit in the map', [sys.executable, '-B', '-u', NATIVE_COPY, self.source, self.lit,
                                                    self.variant, '--copies', self.copies] + self.copy_args(),
                      self.work / 'logs' / 'native-copy.log')
            if not (self.lit / ('%s.upk' % self.variant)).is_file():
                raise BuildError('native_copy.py made no %s.upk' % self.variant)
        else:
            # an edit only a patch makes: the variant is the base map under its name
            self.lit.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.base, self.lit / ('%s.upk' % self.variant))
        self.stage('light', cache=None, baked=unchanged, nativeCopies=len(self.natives), hidden=len(self.native['hides']),
                   **({'lightingUnchanged': True} if unchanged else {}),
                   **({'coverBlocks': len(self.covers)} if self.covers else {}),
                   **({'hiddenLadders': len(self.ladder_paths)} if self.ladder_paths else {}), **self.building_record(),
                   **self.flag_record(), **self.diagonal_record(), **self.size_record(), **self.quick_light_record(),
                   **({'lights': dict(self.lights, **self.light_record())} if self.lights else {}))

    def seed(self, cooked_dir):
        lit_map = self.lit / ('%s.upk' % self.variant)
        dst = cooked_dir / ('%s.upk' % self.variant)
        if self.seed_plan:
            shutil.copyfile(self.seed_plan, self.work / 'seed-plan.tsv')
            self.seeded = self.seed_tool(lit_map, dst, self.seed_plan)
            # the seeder's own notes beside the map (<map>.seeded.txt) belong with the build's work, not the package
            for note in cooked_dir.glob(dst.name + '.*'):
                shutil.move(str(note), str(self.work / note.name))
        else:
            shutil.copyfile(lit_map, dst)
            self.seeded = ('no seed plan from the patch: the copies made in the map seeded their own tiles'
                           if self.natives or self.hidden_pieces else 'no seed plan: the edit puts nothing on new tiles')
        self.stage('seeds', report=self.seeded)

    @staticmethod
    def _picture(src, dst, png):
        """The map `src` written to `dst` with the picture file `png` (512 x 256) as its MapPicture
        (tools/bake/map_frame.py): dict(export, how)."""
        paths.use('bake')
        import map_frame
        return map_frame.write_picture(src, dst, map_frame.encode_file(png))

    def picture(self, cooked_dir):
        """The project's map picture written into the variant map, after the seeds (which want nothing written after
        the world data before them; the picture's writer appends, as the edit's own writer does) and before the
        lightmaps go inside it (lighting_inside, which appends too). The picture is the file the project's document
        names by its SHA-256 (find_picture, looked up as the build starts); one that is missing, or that can't be
        written into the map, is a note, and the map is built without a picture of its own: a picture is no reason to
        lose a finished bake."""
        self.pictured = self.picture_note = None
        if self.doc.get('picture') is None:
            return
        named = pictures.named(self.doc)
        png = self.picture_png if named else None
        if png is None:
            self.picture_note = PICTURE_MISSING % (named[:12] if named else 'its record is malformed')
            self.echo('note: %s' % self.picture_note)
            self.stage('picture', written=False, note=self.picture_note)
            return
        built = cooked_dir / ('%s.upk' % self.variant)
        out = self.work / 'pictured' / built.name
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            report = self.picture_tool(built, out, png) or {}
        except (OSError, ValueError, KeyError, struct.error) as error:
            self.picture_note = PICTURE_FAILED % (built.name, error)
            self.echo('note: %s' % self.picture_note)
            self.stage('picture', written=False, note=self.picture_note)
            return
        atomic_files.replace(out, built)        # (tried again while another program holds the map a moment)
        self.pictured = dict(sha256=named, format=PICTURE_FORMAT)
        self.stage('picture', written=True, export=report.get('export'), how=report.get('how'), **self.pictured)

    def council_flight(self):
        """Check the chosen scripts against their prepared layers. Return the source of a separate flight, if any."""
        requested = council_pairs.selected(self.missions_listed)
        if not requested:
            return None
        rows = council_pairs.records(self.map, self.maps_lines())
        donor = None
        for kind in requested:
            mission = (self.scene.get('councilMissions') or {}).get(kind)
            if self.library or kind not in rows or not mission or mission != council_pairs.describe(self.map, kind, rows[kind]):
                raise BuildError('The paired Council mission changed. Prepare the stock layout and check Missions.')
            for stream in mission['streams']:
                if sha256(self.stream_file(stream)) != self.scene['streams'][stream].get('sha256'):
                    raise BuildError(f'{stream} changed. Prepare the stock layout again and check Missions.')
            if mission['landing'] and intro_stream(rows[kind]):
                donor = mission['source']
        return donor

    def council_intro(self, cooked_dir):
        donor = self.council_flight()
        if plan := self.native.get('councilRope'):
            rope_intro.write(self, cooked_dir, 'CouncilRope', INTRO_COPY, BuildError,
                             plan=plan, copy=council_pairs.rope_name(self.variant))
        if not donor:
            return
        name = council_pairs.intro_name(self.variant)
        report = self.work / 'council-intro.json'
        dst = cooked_dir / (name + '.upk')
        extra = []
        if frame := self.native.get('councilLanding'):
            moves = self.work / 'council-landing.json'
            moves.write_text(json.dumps([dict(index=0, frame=frame, level=True)]), encoding='utf-8', newline='\n')
            extra = ['--landing-moves', moves]
        self.tool(None, [sys.executable, '-B', '-u', INTRO_COPY, self.stream_file(council_pairs.DROPSHIP),
                         dst, donor, self.variant, '--report', report, '--map', self.stream_file(donor)] + extra,
                  self.work / 'logs' / 'council-intro.log')
        if not dst.is_file():
            raise BuildError(f'No dropship intro for {donor}. Check the Council mission in the game install.')
        self.stage('council-intro', source=donor, copy=name)

    def intro_copies(self, cooked_dir, records):
        """The variant's own intros (F-45, F-76), one per intro its base records stream (an imported base's own copy
        among them): {stream: copy}."""
        copies = {}
        for stream in intro_streams(records, self.own()):
            copy = self.intro_copy(cooked_dir, stream)
            if copy:
                copies[stream] = copy
        return copies

    def intro_copy(self, cooked_dir, stream):
        """An intro stream copied with the base map's landing under the variant's name (tools/bake/intro_copy.py):
        the copy's name, or None when the intro has no landing of its own for the base map (then the variant streams
        it unchanged; an imported base's own copy, which the install lacks, then ships as it is: library_stream_copies).
        An imported base's own copy (<intro>_<base>) is copied as its intro is, its case for the base named for the
        variant and its level actions naming the copy."""
        kind = intro_kind(stream, self.own())
        levels = self.native.get('levelLandings') or {}
        # A native fast-rope stream already has the right name, but still needs the project's
        # squad frames and evac routing. A mission level's own landing keeps its separate case.
        sky = self.skyranger or {}
        mission_rope = kind == rope_intro.FASTROPE and (levels or sky.get('keepFastRope'))
        if sky.get('flight') == 'rope' and kind in LANDINGS and not mission_rope:
            return rope_intro.write(self, cooked_dir, stream, INTRO_COPY, BuildError)
        src = self.stream_file(stream)
        copy = self.copy_name(stream)
        donor = self.map
        if self.doc.get('blankBase'):
            # A generated map has no case of its own. The compiler already placed the
            # donor's flight relative to the current frame, including any project move.
            import blank_source
            donor, moves = blank_source.DONOR, []
        elif mission_rope:
            # a map whose mission level brings its own landing: the fast-rope intro's place for the map stands at that
            # landing (F-328), which a zone for it moves (the EXALT missions plan, B2), never the map's own landings
            moves = [dict(index=0, frame=v['frame'], level=True) for _, v in sorted(levels.items()) if v.get('frame')][:1]
        else:
            moves = self.landing_moves()
        extra = []
        if moves:
            path = self.work / ('landing-moves-%s.json' % stream)
            path.write_text(json.dumps(moves, indent=1) + '\n', encoding='utf-8', newline='\n')
            extra = ['--landing-moves', path]
        report = self.work / ('intro-copy-%s.json' % stream)
        # the base map, whose grounded Skyrangers give a place to an entry of the intro that saves none (F-106)
        if Path(self.install_base).is_file():
            extra += ['--map', self.install_base]
        # the map's one Skyranger (the Skyranger place plan, S6, S9, S10), on the dropship intro only (the fast-rope
        # intro has no landed ship: its end always unloads it): where it stands into every flight place where it is set
        # by hand or kept (one ship), else into the first group's alone (the editor draws it there; the Codex review),
        # the flight picked, and its end leaving the intro loaded where the Skyranger stays on the map
        if kind == 'CIN_DropshipIntros':
            land = sky.get('intro') or (dict(sky['place'], every=True) if sky.get('place') else None)
            if land:
                # (one word, `--place=`: a place west of the origin starts with a minus, which argparse takes for an
                # option: F-351)
                extra += [('--place=' if land.get('every') else '--first-place=')
                          + ','.join('%r' % float(v) for v in list(land['location']) + [land['yaw']])]
            if sky.get('flight'):
                extra += ['--flight', sky['flight']]
            if sky.get('shown'):
                extra += ['--keep-ship']
            # stage 2: the chain that lands the flight behind the zone the squad is at, and (kept) the ship put at the
            # Skyranger place at the intro's end
            if sky.get('chain'):
                path = self.work / 'intro-chain.json'
                path.write_text(json.dumps(sky['chain'], indent=1) + '\n', encoding='utf-8', newline='\n')
                extra += ['--chain', path]
                if sky.get('end'):
                    extra += ['--end=' + ','.join('%r' % float(v) for v in list(sky['end']['location']) + [sky['end']['yaw']])]
        self.tool(None, [sys.executable, '-B', '-u', INTRO_COPY, src, cooked_dir / ('%s.upk' % copy), donor,
                         self.variant, '--report', report] + extra,
                  self.work / 'logs' / ('intro-copy-%s.log' % stream))
        r = json.loads(report.read_text(encoding='utf-8')) if report.is_file() else {}
        if self.doc.get('blankBase') and (not r.get('placed') or not (cooked_dir / ('%s.upk' % copy)).is_file()):
            raise BuildError('The Skyranger intro could not be placed at the starting landing. Check Landing zones.')
        if r.get('moved') or r.get('notFound') or r.get('filled') or r.get('placed') or r.get('flights') or r.get('levels'):
            self.stage('intro', stream=stream, moved=r.get('moved') or [],
                       **({'donor': donor} if donor != self.map else {}),
                       **({'filled': r['filled']} if r.get('filled') else {}),
                       **({'placed': r['placed']} if r.get('placed') else {}),
                       **({'flights': r['flights']} if r.get('flights') else {}),
                       **({'chain': r['chain']} if r.get('chain') else {}),
                       **({'end': r['end']} if r.get('end') else {}),
                       **({'levels': r['levels']} if r.get('levels') else {}),
                       **({'warning': 'no flight place found for landing %s: the intro flies to the old place'
                           % ', '.join(map(str, r['notFound']))} if r.get('notFound') else {}))
        return copy if (cooked_dir / ('%s.upk' % copy)).is_file() else None

    def own_landing_groups(self):
        """[{zone, index, group}] for the zones that are the map's own landings: the spawn group the game knows each
        by (`?SpawnGroup=Group<N>`: its points' tag where it is Group<N>, else Group<index>; F-96)."""
        paths.use('bake')
        import scene_metadata
        from package import Package
        try:
            landings = (self.scene['landings'] if self.doc.get('blankBase') else
                        scene_metadata.landing_metadata(Package(self.install_base)))
        except (OSError, ValueError, struct.error):
            landings = []
        out = []
        for k, slot in enumerate(self.landing_zones['own']):
            tag = landings[k].get('group') if k < len(landings) else None
            group = tag if tag and re.fullmatch(r'Group\d+', tag) else 'Group%d' % k
            out.append(dict(zone=self.landing_zones['zones'][slot]['id'], index=k, group=group))
        return out

    def landing_moves(self):
        """The map's own landings the project moves (native_spawns.plan on the base map): [{index, frame}], or []."""
        if not self.moves_landings:
            return []
        if self._landing_moves is None:
            paths.use('bake')
            import native_spawns
            import scene_metadata
            from package import Package
            moves = native_spawns.plan(scene_metadata.landing_metadata(Package(self.install_base)), self.landing_zones)
            self._landing_moves = [dict(index=m['index'], frame=m['frame']) for m in moves]
        return self._landing_moves

    def stream_tile_boxes(self):
        """The moved, added and deleted mission objects that touch the game's tiles (stream_copy.tile_boxes on the
        install's streams): [{stream, actor, old, new}], for native_copy.py to rebuild the base map's tiles where each
        stood and stands (an added array has no old place, a deleted one no new place)."""
        paths.use('bake')
        import stream_copy
        out = []
        adds = self.native.get('streamAdds') or {}
        hides = dict(self.deleted_arrays())
        for level, names in self.deleted_patch_parts().items():
            hides[level] = sorted(set(hides.get(level) or []) | set(names))
        # an added kind's donor level that none of the base map's records streams (the EXALT missions plan, Part E):
        # its objects' old places are on the donor's own map, so nothing of this map is rebuilt there
        own = {s for r in base_records(self.maps_lines(), self.map) for s in mapsini.slot_streams(r)}
        donors = set(mission_kinds.donor_streams().values()) - own
        for stream in sorted(set(self.stream_moves) | set(adds) | set(hides)):
            src = self.stream_file(stream)
            try:
                boxes = stream_copy.tile_boxes(src, self.stream_moves.get(stream) or [], adds.get(stream) or [],
                                               [] if stream in donors else hides.get(stream) or [])
            except ValueError as error:
                raise BuildError('%s: %s' % (stream, error))
            if stream in donors:
                boxes = [dict(b, old=None) for b in boxes if b.get('new')]
            out += [dict(stream=stream, **b) for b in boxes]
        return out

    def deleted_arrays(self):
        """{stream: [actor]}: the radar arrays the project deletes from a mission level (the compiler's streamHides that
        the export reads as arrays, in the level's objects or an added kind's donor's), whose tiles the base map saved
        as filled (stream_copy.CLASS_FOOTPRINTS). A ladder's helper hidden in a patch level is none of them."""
        levels = {}
        for name, info in ((self.scene or {}).get('streams') or {}).items():
            levels[name] = (info or {}).get('missionObjects') or []
        for donor in ((self.scene or {}).get('donors') or {}).values():
            if isinstance(donor, dict) and donor.get('stream'):
                levels.setdefault(donor['stream'], donor.get('missionObjects') or [])
        out = {}
        for stream, names in sorted((self.native.get('streamHides') or {}).items()):
            arrays = {str(o.get('actor')).rsplit('.', 1)[-1] for o in levels.get(stream) or [] if o.get('kind') == 'radar'}
            found = [n for n in names if n in arrays]
            if found:
                out[stream] = found
        return out

    def deleted_patch_parts(self):
        """{level: [actor]}: the parts of Long War's patch levels the project deletes by records of its own (the native
        edit's streamHides of a level of kind `lwr` that one of the project's overrides deletes: the patch levels plan,
        D4), whose tiles the base map rebuilds without them (stream_copy.tile_boxes: those with a mesh that touches the
        tiles). The helpers the compiler takes out by itself (a ladder's, a cover block's) are left to their level's
        areas, as before."""
        levels = {k for k, v in ((self.scene or {}).get('streams') or {}).items() if isinstance(v, dict) and v.get('kind') == 'lwr'}
        hidden = {k: set(v) for k, v in (self.native.get('streamHides') or {}).items() if k in levels}
        out = {}
        for rec in self.doc.get('overrides') or []:
            t = rec.get('target') if isinstance(rec, dict) else None
            if not (isinstance(t, dict) and rec.get('deleted') is True and t.get('level') == 'stream'
                    and t.get('package') in hidden and isinstance(t.get('actor'), str)):
                continue
            name = t['actor'].rsplit('.', 1)[-1]
            if name in hidden[t['package']]:
                out.setdefault(t['package'], []).append(name)
        return {k: sorted(set(v)) for k, v in sorted(out.items())}

    def talk_plan(self):
        """The talk rule over the base map and every level loaded with it (kismet_talk.read_world: the map's own level,
        every level its records stream, and the bomb's donor stream), read from the install once, when first asked:
        {level: its plan}. {} where a level can't be read, said in the log: no level is then left out of a record and
        no voice line is switched off by the rule."""
        if self._talk is None:
            donors = set(mission_kinds.donor_streams().values())
            names = {s for r in base_records(self.maps_lines(), self.map) for s in mapsini.slot_streams(r)} | donors
            names.update(s for m in self.scene.get('councilMissions', {}).values() for s in m['streams'])
            found = {n: map_sources.stream_file(self.lwr, self.imported if self.library else None, self.map, n)
                     for n in names}
            try:
                self._talk, _, missing = kismet_talk.read_world(Path(self.install_base), found)
            except (OSError, ValueError, struct.error, IndexError) as error:
                self.echo('warning: the map\'s script could not be read for the voice lines it plays (%s): no level is '
                          'left out of a record and no voice line is switched off' % error)
                self._talk = {}
            else:
                missing = [n for n in missing if n not in donors]
                if missing:
                    self.echo('note: the voice lines were read without %s, which the game install lacks' % ', '.join(missing))
        return self._talk

    def talk_left_out(self, records):
        """The levels of the template record (template_record) that hold nothing but talk (kismet_talk.talk_only_level:
        EXALT HQ's raid stream), which an added kind's record leaves out (config_lines, the fixes batch plan, C1)."""
        plan = self.talk_plan()
        return [s for s in mapsini.slot_streams(template_record(records))
                if mission_level(s) and kismet_talk.talk_only_level(plan.get(s))]

    def talk_clears(self):
        """{stream: what a clear of the triggers takes of it}: the compiler's streamClears (the missions' levels the
        variant streams, where the export finds talk to clear) with the talk rule's plan of each that takes something
        (talk_plan; the fixes batch plan, C2)."""
        listed = self.native.get('streamClears') or [] if self.native else []
        if not listed:
            return {}
        plan = self.talk_plan()
        return {s: plan[s] for s in listed if kismet_talk.clears(plan.get(s))}

    def stream_copies(self, cooked_dir):
        """The streamed patches with pieces taken out (the compiler's streamHides: a moved or deleted ladder's
        helpers, Long War's hidden cover blocks whose pieces are all deleted or moved), the mission streams whose objects the project moves (streamMoves, Part E: moved in place, the
        map switches naming the variant), the mission levels whose hold areas and arrays get values, whose arrays and
        drop-in points are added and whose wave sets get the project's points (streamValues, streamAdds, streamWaves:
        the EXALT plans), an added EXALT kind's level that removes the map's own landings as it loads (streamRemoves:
        KB-72, tools/bake/landing_removals.py), the missions' levels a clear of the triggers takes what only speaks from (talk_clears:
        its events off, its sight points and touch triggers out), and Long War's patch levels whose parts and areas the
        project edits (streamMoves of kind patch, streamHides, streamAreas) and whose script or changes it switches
        off (streamScripts: --script, tools/bake/kismet_skip.py; the patch levels plan, Parts D and E), each copied under
        the variant's name (tools/bake/stream_copy.py): {stream: copy}."""
        copies = {}
        hides, moves = self.native.get('streamHides') or {}, dict(self.native.get('streamMoves') or {})
        values, adds = self.native.get('streamValues') or {}, self.native.get('streamAdds') or {}
        waves = self.native.get('streamWaves') or {}
        removes = self.native.get('streamRemoves') or {}
        areas = self.native.get('streamAreas') or {}
        scripts = self.native.get('streamScripts') or {}
        clears = self.talk_clears()
        for stream, plan in clears.items():
            # (an evac's trigger volume the clear takes out goes, rather than following its landing: B1)
            gone = set(plan.get('volumes') or []) | set(plan.get('sight') or [])
            if moves.get(stream) and gone & {m['actor'] for m in moves[stream]}:
                self.echo('note: %s: %s taken out by the clear of the triggers, not moved' % (
                    stream, ', '.join(sorted(gone & {m['actor'] for m in moves[stream]}))))
                moves[stream] = [m for m in moves[stream] if m['actor'] not in gone]
        for stream in sorted(set(hides) | set(moves) | set(clears) | set(values) | set(adds) | set(waves) | set(areas)
                             | set(scripts) | set(removes)):
            src = self.stream_file(stream)
            copy = self.copy_name(stream)
            self.same_level(stream, src)
            extra = []
            if moves.get(stream):
                listed = self.work / ('stream-moves-%s.json' % stream)
                listed.write_text(json.dumps([dict(actor=m['actor'], location=m['location'], rotation=m['rotation'],
                                                   **({'box': m['box']} if m.get('box') else {}))
                                              for m in moves[stream]], indent=1) + '\n', encoding='utf-8', newline='\n')
                extra = ['--moves', listed]
            # a mission level's values and added arrays (the EXALT missions plan, Part F), its added drop-in points and
            # the wave sets whose points the project gives (the EXALT stages plan, Part D)
            # (and a patch level's rework areas placed and sized: the patch levels plan, D3; and its script switched off
            # or its changes cut: E3)
            # (and an added EXALT kind's level the tags of the map's own landings it removes: KB-72)
            for key, rows in (('values', values.get(stream)), ('adds', adds.get(stream)), ('waves', waves.get(stream)),
                              ('areas', areas.get(stream)), ('script', scripts.get(stream)), ('removes', removes.get(stream))):
                if rows:
                    listed = self.work / ('stream-%s-%s.json' % (key, stream))
                    listed.write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8', newline='\n')
                    extra += ['--' + key, listed]
            if moves.get(stream) or adds.get(stream) or waves.get(stream):
                extra += ['--base', self.map, '--variant', self.variant]
            if stream in clears:
                talk = self.work / ('stream-talk-%s.json' % stream)
                talk.write_text(json.dumps({k: clears[stream][k] for k in ('events', 'sight', 'volumes')}, indent=1) + '\n',
                                encoding='utf-8', newline='\n')
                extra += ['--clear-talk', talk]
            self.tool(None, [sys.executable, '-B', '-u', STREAM_COPY, src, cooked_dir / ('%s.upk' % copy)]
                            + self.args_file('stream-hide-%s.txt' % stream, [x for n in hides.get(stream) or [] for x in ('--hide', n)])
                            + extra
                            + ['--report', self.work / ('stream-copy-%s.json' % stream)],
                      self.work / 'logs' / ('stream-copy-%s.log' % stream))
            if not (cooked_dir / ('%s.upk' % copy)).is_file():
                raise BuildError('stream_copy.py made no %s' % copy)
            copies[stream] = copy
        if copies:
            self.stage('streams', copies=copies, hidden=hides, **({'moved': {s: len(v) for s, v in moves.items()}} if moves else {}),
                       **({'areas': {s: len(v) for s, v in areas.items()}} if areas else {}),
                       **({'scripts': {s: 'off' if v.get('off') else script_cut(v) for s, v in scripts.items()}} if scripts else {}),
                       **({'tiles': len(self.native.get('streamTiles') or [])} if moves else {}),
                       **({'cleared': {s: kismet_talk.counts(v) for s, v in clears.items()}} if clears else {}))
        return copies

    def same_level(self, stream, src):
        """A warning where the install's file of a level the Build copies is not the one the export read (export 59's
        streams[].sha256; the patch levels plan, section 9): a project carried to another install edits the level its
        export read, and an actor or a change the file lacks fails its copy by name."""
        want = (((self.scene or {}).get('streams') or {}).get(stream) or {}).get('sha256')
        if want and sha256(src) != want:
            self.echo('warning: %s in the game install is not the file the map\'s export read (SHA-256 %s..., the export '
                      'read %s...): the edits of it are made on the install\'s file; export the map again to see that one'
                      % (stream, sha256(src)[:12], want[:12]))

    def library_stream_copies(self, cooked_dir, records, replaced):
        """The streams of an imported base's records that the install lacks (library_streams) and no other copy
        replaces (`replaced`: {stream: copy}), each shipped as the variant's copy (copy_name): tools/bake/intro_copy.py
        gives its switches naming the base the variant's name and its level actions naming itself the copy's; one with
        none is copied as it is. {stream: copy}."""
        copies = {}
        for stream in self.library_streams(records):
            if stream in replaced:
                continue
            src, copy = self.stream_file(stream), self.copy_name(stream)
            dst = cooked_dir / ('%s.upk' % copy)
            self.tool(None, [sys.executable, '-B', '-u', INTRO_COPY, src, dst, self.map, self.variant],
                      self.work / 'logs' / ('library-stream-%s.log' % stream))
            if not dst.is_file():
                shutil.copyfile(src, dst)
            copies[stream] = copy
        if copies:
            self.stage('libraryStreams', copies=copies)
        return copies

    def lighting_inside(self, cooked_dir):
        """The relight's lightmaps put inside the variant's map, its last change (tools/bake/inline_lighting.py; EXP-86,
        F-140): every texture that names the build's cache holds all its mips inline, NeverStream, so the package has no
        texture cache to go beside the map, in CookedPCConsole or in a map pack's folder. A map that can't take them in
        fails the build, saying why: no build ships a texture cache. Sets self.inside ({cache, textures, mips, bytes:
        what was moved; held: the map's lightmaps inside it, lighting_held}) or None.

        Where every texture the relight wrote is in the map already (a copy's own, sized to what it reads, F-151, or
        the map's own small ones), no cache was written, or none of the map's textures names it: the lightmaps are
        inside all the same, none moved."""
        self.inside = None
        if not self.cache_name:     # a quick build, or the lighting unchanged: no cache
            return
        tfc = self.lit / ('%s.tfc' % self.cache_name)
        target = cooked_dir / ('%s.upk' % self.variant)
        out = self.work / 'inside' / target.name
        done = dict(cache=self.cache_name, textures=0, mips=0, bytes=0)
        if tfc.is_file():
            try:
                done = inline_map(target, out, self.cache_name, tfc)
                atomic_files.replace(out, target)       # (tried again while another program holds the map a moment)
            except NotNamed:
                pass
            except Exception as error:      # any failure fails the build: no build ships a texture cache
                raise BuildError('the baked lightmaps could not be put inside the map (%s)' % error) from None
        self.inside = dict({k: done[k] for k in ('cache', 'textures', 'mips', 'bytes')}, held=self.lighting_held(target))
        self.stage('inside', **self.inside)

    def lighting_held(self, target):
        """What the built map `target` holds of lightmaps inside it (tools/bake/lighting_size.py inside: textures,
        bytes, whole), said in the log; a warning where it passes LARGE_LIGHTMAPS (decision D4 of the smaller built
        maps plan): the game keeps those in memory for the whole battle. None where it can't be read (said too)."""
        try:
            held = lightmaps_held(target)
        except Exception as error:      # the count is a report: a map it can't read builds all the same
            self.echo('note: the lightmaps inside the map could not be counted (%s)' % error)
            return None
        held = {k: held[k] for k in ('textures', 'bytes', 'whole')}
        self.echo('lightmaps inside the map: %.1f MB in %d textures' % (held['bytes'] / 1e6, held['textures']))
        if held['bytes'] > LARGE_LIGHTMAPS:
            self.echo('warning: the map holds %.0f MB of lightmaps (%d whole 1,024-texel atlases): the game loads them '
                      'with the map and keeps them in memory for the whole battle, so it loads slower and needs that '
                      'much more video memory' % (held['bytes'] / 1e6, held['whole']))
        return held

    def texels(self, built):
        """The lighting texels no record reads in the variant's map `built`, to be set to zero by the compress pass
        (unread_texels; the compressed builds plan, S7): ([(logical offset, bytes)], report {textures, whole, bytes}),
        or ([], None). Only a baked build that put lightmaps inside the map (self.inside) has any of its own: a quick
        build's copies read their originals' lighting. A map the planner can't read is compressed with its texels as
        they are, said in a note: the texels are no reason to lose a build."""
        if not self.inside or not built.is_file():
            return [], None
        try:
            return unread_texels(built)
        except Exception as error:      # (a report of what could not be read; the pass goes on without it)
            self.echo('note: the lighting texels no record reads were left as they are (%s)' % error)
            return [], None

    def compress(self, cooked_dir):
        """The last stage: every package of the folder (the map, its intro and stream copies, a cooked patch) with its
        literal blocks compressed (compress_package, package_edit.compress_package; F-266), before the files are
        hashed for the manifest. Every block an edit wrote is a literal run until here, so a built map was several
        times the game's. First the bytes no export and no table covers are set to zero (old tables and old copies of
        objects a stage wrote again, F-274): they then compress to almost nothing, and nothing moves; so are, in a
        baked build's map, the lighting texels no record reads (texels, S7). Quick builds
        too; --no-compress (inputs.compress) leaves it out. A failure fails the build, saying why: it can only be a
        round trip that does not match, a fault in the compressor, which an uncompressed map shipped quietly would
        hide. Sets self.compressed ({files, before, after, seconds, unread}: the folder's packages' sizes before and
        after, the pass's own seconds, the bytes nothing reads set to zero) or None."""
        self.compressed = None
        if not self.compress_packages:
            return
        # (the stage's seconds are the pass's: the intro and stream copies before it are in no stage's, as before)
        self.stage_started = time.monotonic()
        self.echo('running: compressing the packages')      # (what the server's build step shows meanwhile)
        files, before, after, seconds, unread = 0, 0, 0, 0.0, 0
        compact = self.package_options.get('compact', False)
        saved, parts = 0, []
        out = self.work / 'compressed'
        out.mkdir(parents=True, exist_ok=True)
        texels, texel_report = self.texels(cooked_dir / ('%s.upk' % self.variant))
        for path in sorted(cooked_dir.glob('*.upk')):
            try:
                done = compress_package(path, out / path.name, texels if path.stem == self.variant else (),
                                        compact=compact)
            except Exception as error:      # any failure fails the build (see above)
                raise BuildError('%s could not be compressed (%s)' % (path.name, error)) from None
            if done['written']:
                atomic_files.replace(out / path.name, path)     # (tried again while another program holds it a moment)
            if done.get('unreadNote'):
                self.echo('note: the bytes nothing reads in %s were left as they are: %s' % (path.name, done['unreadNote']))
            files += 1
            before, after, seconds = before + done['before'], after + done['after'], seconds + done['seconds']
            unread += done.get('unread', 0)
            if compact:
                saved += done['savedBytes']
                parts.append(dict(name=path.name, bytes=done['after'], savedBytes=done['savedBytes'],
                                  blocks=done['compactBlocks']))
        # unread: the bytes written with what nothing reads at zero (F-274): those no export or table covers, and the
        # mips holding lighting texels no record reads; texels: unread_texels' report
        self.compressed = dict(files=files, before=before, after=after, seconds=round(seconds, 1), unread=unread,
                               **({'texels': texel_report} if texel_report else {}))
        if compact:
            self.compressed.update(compact=True, savedBytes=saved, packages=parts)
            self.echo('Compact LZO saved %.2f MB beyond standard compression' % (saved / 1e6))
        self.echo('compressed: %.1f MB to %.1f MB in %.1f s (%.1f MB nothing reads set to zero%s)'
                  % (before / 1e6, after / 1e6, seconds, unread / 1e6,
                     ', lighting texels no record reads among them in %d textures' % texel_report['textures']
                     if texel_report else ''))
        self.stage('compress', **{k: v for k, v in self.compressed.items() if k != 'seconds'})

    def translate_cues(self, cooked_dir):
        """Write a fresh package only after the scene, lighting and script edits are in place."""
        moves = self.native.get('baseCues')
        if not moves:
            return None
        paths.use('bake')
        import base_cues
        built = cooked_dir / (self.variant + '.upk')
        out = self.work / 'cues' / built.name
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            if sha256(self.install_base) != self.sha:
                raise ValueError('The original package changed during the build.')
            rows, wanted = base_cues.apply(self.install_base, built, out, self.sha, moves)
            atomic_files.replace(out, built)
        except Exception as error:
            raise BuildError('Could not translate the base script cues (%s)' % error) from None
        self.stage('baseCues', moved=len(rows))
        return wanted

    def add_rain(self, cooked_dir):
        """Activate the game's weather after lighting and before compression and package hashes."""
        if 'rain' not in self.doc:
            return None
        if self.doc['rain'] is not True or not self.doc.get('blankBase'):
            raise BuildError('Continuous rain requires a New map with rain set to true.')
        import native_rain
        built = cooked_dir / ('%s.upk' % self.variant)
        out = self.work / 'rain' / built.name
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            report = native_rain.apply(built, out, self.install_cooked)
            atomic_files.replace(out, built)
        except Exception as error:
            raise BuildError('Could not add continuous rain from %s (%s)' % (native_rain.DONOR, error)) from None
        self.stage('rain', **report)
        return report

    def playable_border(self, path):
        """Keep the final map's perimeter after the battle rebuild, including a resize alone."""
        # A New map's source was resized during generation. Earlier starters can still carry
        # interior stripes and incomplete corner flags, even with no further project resize (KB-224).
        resized = bool((self.shelled or {}).get('grid') or self.doc.get('blankBase'))
        if not (resized or self.cleared or self.natives or self.native['hides']
                or self.hidden_pieces or self.flags_edit or self.states_edit or self.marks_edit or self.stream_tiles):
            return {}
        paths.use('bake')
        import playable_border
        try:
            native = self.fixture().get('nativeCopies', {}) if (self.lit / (self.variant + '.fixture.json')).is_file() else {}
            return playable_border.preserve(path, self.install_cooked, native, resized=resized)
        except (OSError, ValueError, KeyError, struct.error) as error:
            raise BuildError('Could not preserve the playable boundary: %s' % error) from None

    def package(self):
        staging = self.work / 'package'
        if staging.exists():
            shutil.rmtree(staging)
        cooked_dir = staging / 'CookedPCConsole'
        cooked_dir.mkdir(parents=True)
        self.seed(cooked_dir)
        self.picture(cooked_dir)
        self.lighting_inside(cooked_dir)
        if self.cooked:
            shutil.copyfile(self.cooked, cooked_dir / ('%s.upk' % self.patch))
        patch = self.patch if self.cooked else None
        # the install's own config: what the editor installed (installs.py) taken out; Long War's files
        # (DefaultLZMutator.ini, DefaultMiniMods.ini) None where the install has none; a map of the library of imported
        # maps' own lines added (maps_lines, config_lines_of)
        cfg = lambda name: self.maps_lines() if name == 'DefaultMaps.ini' else self.config_lines_of(name)  # noqa: E731
        maps = cfg('DefaultMaps.ini')
        records = base_records(maps, self.map)
        intros = self.intro_copies(cooked_dir, records)
        self.council_intro(cooked_dir)
        streams = self.stream_copies(cooked_dir)
        clears = self.talk_clears()
        replace = dict(intros, **streams)
        # an imported base's streams the install lacks ship with the build, under the variant's names
        replace.update(self.library_stream_copies(cooked_dir, records, replace))
        rain = self.add_rain(cooked_dir)
        border = self.playable_border(cooked_dir / (self.variant + '.upk'))
        if border:
            self.stage('playableBorder', **border)
        routes = None
        if self.doc.get('blankBase'):
            paths.use('bake')
            import starter_routes
            try:
                routes = starter_routes.repair(self.install_base, cooked_dir / (self.variant + '.upk'), self.doc,
                                                (self.diagonal or {}).get('marks', []), self.install_cooked)
            except (OSError, ValueError, KeyError, struct.error) as error:
                raise BuildError('Could not check starter routes: %s' % error) from None
            self.stage('starterRoutes', **routes)
        cues = self.translate_cues(cooked_dir)
        self.compress(cooked_dir)
        if cues:
            import base_cues
            from package import Package
            try:
                base_cues.check(Package(cooked_dir / (self.variant + '.upk')), cues, self.sha)
            except Exception as error:
                raise BuildError('Could not verify the packaged script cues (%s)' % error) from None
        # what the user's assets add to the map, read from the final package (model_weight.py; the plan's 10.8)
        self.asset_weight = self.weigh_assets(cooked_dir / ('%s.upk' % self.variant))
        files = {'CookedPCConsole/%s' % f.name: sha256(f) for f in sorted(cooked_dir.iterdir())}
        name = re.sub(r'[^\x20-\x7E]|"|\|', '', self.doc.get('name') or '').strip() or 'variant'
        # LWR's display names end in " |<n>", plain EW's don't: a record without an ending follows the install's
        tail = ' |0' if any(re.search(r'\|\d+$', mapsini.field(r, 'DisplayName') or '') for r in records) else ''
        listed = self.missions_listed     # the compiler's: the entries it can write, or None (every record)
        display = dict(tail=tail)       # each record keeps its base record's own words (config_lines)
        # an added kind leaves out a level of its template that holds nothing but talk (the fixes batch plan, C1)
        leave = self.talk_left_out(records) if any('kind' in e for e in listed or []) else []
        lines = config_lines(maps, cfg('DefaultLZMutator.ini'), cfg('DefaultMiniMods.ini'), self.map, self.variant,
                             patch, display, intros=replace, missions_list=listed,
                             zones=(self.native.get('landingZones') or {}).get('zones') if 'landingZones' in self.native else None,
                             drop_patches=bool(self.native.get('dropPatches')), time_of_day=self.time_of_day,
                             leave_out=leave, drop_streams=self.native.get('dropStreams') or (),
                             identity=self.doc.get('mapIdentity'), blank='blankBase' in self.doc,
                             council_rope=bool(self.native.get('councilRope')),
                             lwr=settings_module.game_kind(self.lwr) == 'lwr', loadout_area=self.doc.get('loadoutArea'))
        if checked := self.compile_report.get('mapIdentity'):
            if checked['recordsSha256'] != lines['identity']['recordsSha256']:
                raise BuildError('Mission records changed during the build. Check Missions and build again.')
        if lines.get('droppedStreams'):
            self.echo('records: stream none of %s: %s' % (
                'the map\'s patch levels (its pieces or its patch levels cleared)' if self.native.get('dropPatches')
                else 'the patch levels the project switches off', ', '.join(lines['droppedStreams'])))
        if lines.get('leftOutStreams'):
            self.echo('records: the added missions stream none of %s, which holds nothing the battle needs'
                      % ', '.join(lines['leftOutStreams']))
        if self.spawn_rules:
            lines['dropInExclusion'] = drop_in_exclusion(self.lwr, self.variant)
            if lines['dropInExclusion'].get('why'):
                self.echo('spawn rule: nothing to write on this install: %s' % lines['dropInExclusion']['why'])
        if self.map_info:
            # what Long War Rebalance is told of the map: lines for a map pack's XComLWRMapPacks.ini
            lines['mapInfo'] = mission_kinds.map_info_lines(self.variant, self.map_info)
        if self.landing_zones and self.landing_zones.get('own'):
            # Land here on a plain install (Play in game with one zone): the spawn group each own zone's landing is
            lines['ownLandingGroups'] = self.own_landing_groups()
        # the code that made the package: tools/editor's modules, patchtool, and tools/bake's and tools/upk's
        tools = {str(p.relative_to(TOOLS.parent)).replace('\\', '/'): sha256(p)
                 for p in (*editor_modules(), PATCHTOOL, *tool_modules()) if p.is_file()}
        final = self.output / self.variant
        seconds = round(time.monotonic() - self.started)
        import build_sizes
        previous = _previous_manifest(final / 'manifest.json', self.doc.get('id'))
        times = dict(last_times(previous, self.doc.get('id')), **{'quick' if self.quick else 'full': seconds})
        weight_before = last_weight(previous, self.doc.get('id')) if self.asset_weight else None
        sizes = build_sizes.previous(final, previous, self.quick, self.package_options)
        # (the game materials named on its made pieces' zones, and what they brought into the map: build_materials.py)
        named = (build_materials.table(self.named, self.named_chosen, self.named_brought, self.compile_report)
                 if self.named_chosen else None)
        if build_materials.line(named):
            self.echo(build_materials.line(named))
        m = dict(schema=SCHEMA, schemaVersion=SCHEMA_VERSION, editorVersion=VERSION, buildId='%s-%s' % (self.variant, self.stamp),
                 builtAt=self.now.isoformat(timespec='seconds'), quick=self.quick,
                 **({'packageOptions': self.package_options} if self.package_options else {}),
                 **({'attempt': self.attempt} if self.attempt else {}),
                 project=dict(id=self.doc.get('id'), name=self.doc.get('name'), revision=self.doc.get('revision'),
                              savedAt=self.doc.get('savedAt'), file=str(self.saved_file or self.project_path),
                              sha256=self.project_sha),
                 source=dict(map=self.map, sha256=self.sha, file=str(self.install_base),
                             exporterVersion=self.scene.get('exporterVersion'),
                             # a base of the library of imported maps: its records, which an install lacks (installs.py
                             # base_records takes them from here)
                             **({'imported': True, 'records': list(self.library['records'])} if self.library else {})),
                 variant=self.variant,
                 **({key: self.doc[key] for key in ('mapIdentity', 'blankBase', 'loadoutArea') if key in self.doc}),
                 **({'rain': rain} if rain else {}),
                 **({'baseCues': list(cues.values())} if cues else {}),
                 **({'prefabTest': self.doc['prefabTest']} if 'prefabTest' in self.doc else {}),
                 **({'leftOut': self.left_out} if self.left_out else {}),
                 # the user's assets it was made from (asset_pins: by kind and id, the revision and content taken, the
                 # tools' versions; asset_pins.changes reads it against the store) and its placed models
                 **({'assets': self.pins.table()} if self.pins and self.pins.rows else {}),
                 **({'models': self.compile_report['models']} if (self.compile_report or {}).get('models') else {}),
                 # what they add to the map on disk and in the game's memory (model_weight.py)
                 **({'assetWeight': self.asset_weight} if self.asset_weight else {}),
                 # the game materials named on its made pieces' zones: where each came from, what it brought
                 # (build_materials.py; asset_pins.build_changes reads its maps' digests)
                 **({'namedMaterials': named} if named else {}),
                 **({'starterRoutes': routes} if routes else {}),
                 **({'playableBorder': border} if border else {}),
                 **({('starterCharts' if self.starter_result.get('stock') else 'starterSurface'): self.starter_result}
                    if self.starter_result else {}),
                 # (and what they added to the package this one replaces: the Build window's change since the last build)
                 **({'assetWeightBefore': weight_before} if weight_before is not None else {}),
                 **({'shell': self.shelled} if self.shelled else {}),
                 # cache: the texture cache a package ships, None since every build keeps its lightmaps inside the map
                 # (a package from before names its own; installs.read_package refuses it)
                 patch=patch, cache=None,
                 **({'lightingInside': self.inside} if self.inside else {}),
                 # the packages' literal blocks compressed (absent: a build with --no-compress, or one from before 29
                 # November 2026; Export map pack compresses its copies of those)
                 **({'compressed': self.compressed} if self.compressed else {}),
                 files=files, streams=[patch] if patch else [], config=lines,
                 # a cleared map: its records stream none of LWR's patch levels (config.droppedStreams names them), and
                 # a record an install makes from the game's own (installs.plan_record) leaves them out too
                 **({'dropPatches': True} if self.native.get('dropPatches') else {}),
                 # the patch levels the project switches off (the patch levels plan, Part D): its records stream none of
                 # them, and a record an install makes from the game's own leaves them out too (mapsini.drop_for)
                 **({'dropStreams': list(self.native['dropStreams'])}
                    if self.native.get('dropStreams') and not self.native.get('dropPatches') else {}),
                 intros=[dict(stream=s, copy=c) for s, c in intros.items()], replaceStreams=replace,
                 streamCopies=[dict(stream=s, copy=c, hidden=(self.native.get('streamHides') or {}).get(s) or [],
                                    # (less what the clear takes out rather than moves: stream_copies)
                                    **({'moved': [m['actor'] for m in self.stream_moves[s]
                                                  if m['actor'] not in set((clears.get(s) or {}).get('volumes') or [])
                                                  | set((clears.get(s) or {}).get('sight') or [])]}
                                       if self.stream_moves.get(s) else {}),
                                    **({'valued': [v['actor'] for v in (self.native.get('streamValues') or {})[s]]}
                                       if (self.native.get('streamValues') or {}).get(s) else {}),
                                    **({'added': [a['name'] for a in (self.native.get('streamAdds') or {})[s]]}
                                       if (self.native.get('streamAdds') or {}).get(s) else {}),
                                    # a patch level's rework areas placed and sized (the patch levels plan, D3)
                                    **({'areas': [a['actor'] for a in (self.native.get('streamAreas') or {})[s]]}
                                       if (self.native.get('streamAreas') or {}).get(s) else {}),
                                    # its script switched off, or the changes cut out of it (E3)
                                    **({'script': 'off'} if ((self.native.get('streamScripts') or {}).get(s) or {}).get('off') else
                                       {'skipped': script_cut((self.native.get('streamScripts') or {})[s])}
                                       if (self.native.get('streamScripts') or {}).get(s) else {}),
                                    # the tags of the map's own landings it removes as it loads (KB-72)
                                    **({'removes': list((self.native.get('streamRemoves') or {})[s])}
                                       if (self.native.get('streamRemoves') or {}).get(s) else {}),
                                    # the wave sets whose points it rewrote, and how many points each got
                                    **({'waves': [dict(system=w['system'], set=w['set'], points=len(w['points']))
                                                  for w in (self.native.get('streamWaves') or {})[s]]}
                                       if (self.native.get('streamWaves') or {}).get(s) else {}),
                                    # what a clear of the triggers took of it by the talk rule (the fixes batch plan, C2)
                                    **({'cleared': kismet_talk.counts(clears[s])} if s in clears else {}))
                               for s, c in streams.items()],
                 families=list(self.enable),
                 nativeCopies=len(self.natives), nativeHides=len(self.native['hides']), coverBlocks=len(self.covers),
                 **({'hiddenLadders': len(self.ladder_paths)} if self.ladder_paths else {}),
                 **({'pieceFlags': len(self.piece_flags)} if self.piece_flags else {}),
                 **({'pieceStates': n} if (n := len(self.native.get('pieceStates') or [])
                                                + sum(1 for c in self.natives if c.get('state'))) else {}),
                 **({'pieceDurability': n} if (n := len(self.native.get('pieceDurability') or [])
                                                    + sum(1 for c in self.natives if 'durability' in c)) else {}),
                 **({'spawnEdits': dict(moved=self.spawn_edits['moves'], valued=self.spawn_edits['values'],
                                        added=self.spawn_edits['copies'], deleted=self.spawn_edits['deletes'])}
                    if any(self.spawn_edits.values()) else {}),
                 # the map's background sound as the variant plays it (cue None: none), and the map its cue came from
                 **({'backgroundSound': dict(cue=self.background_sound.get('cue'),
                                             **({'volume': self.background_sound['volume']} if 'volume' in self.background_sound else {}),
                                             **({'from': self.sound_brought['map']} if self.sound_brought else {}))}
                    if self.background_sound else {}),
                 buildings=len(self.buildings), buildingEdits=len(self.building_edits),
                 # the diagonal cover the writer wrote (diagonal_record): the project's marks, each as written
                 **({'diagonalCover': self.diagonal} if self.diagonal else {}),
                 donors=self.donors, foreignPieces=sum(d['pieces'] for d in self.donors),
                 foreignEffects=sum(d.get('effects', 0) for d in self.donors),
                 lights=self.lights,
                 lightingUnchanged=self.unchanged,
                 **self.wall_debris_record(),
                 # The checks need copy identities even on Quick builds. Lighting previews also need the relit project.
                 builtActors=(actors := self.built_actors()),
                 **(dict(relitComponents=self.relit_components or [],
                         asBuilt=self.doc, **({'modelLight': ml} if (ml := self.model_light(actors)) else {}))
                    if not (self.quick or self.unchanged) else {}),
                 # the map's own picture (its file's SHA-256, as the project names it); absent: the map has none
                 **({'picture': self.pictured} if self.pictured else {}),
                 **({'pictureNote': self.picture_note} if self.picture_note else {}),
                 **({'previousSizes': sizes} if sizes else {}),
                 stages=self.stages, seconds=seconds, times=times, work=str(self.work), tools=tools)
        # the package's manifest names no folder of this computer (a user may zip the folder and pass it on): each
        # folder the build knows by a placeholder, any other by <folder> (folder_scrub; smaller built maps plan, P2).
        # The record with its folders stays in the work folder, build-log.json, and is what the build returns
        scrub = folder_scrub.scrubber(dict(builds=self.output, projects=self.projects, project=self.project_path.parent,
                                           install=self.lwr, cache=self.cache, udk=self.udk, temp=tempfile.gettempdir(),
                                           home=Path.home()))
        (staging / 'manifest.json').write_text(json.dumps(folder_scrub.scrubbed(m, scrub), indent=1) + '\n',
                                               encoding='utf-8', newline='\n')
        if self.phase_times['attempts']:
            self.phase_times.update(quick=self.quick, seconds=seconds, buildId=m['buildId'],
                                    stages={s['stage']: s.get('seconds') for s in self.stages})
            self.save_timing()
            m['phaseTimes'] = self.phase_times
        (self.work / 'build-log.json').write_text(json.dumps(m, indent=1) + '\n', encoding='utf-8', newline='\n')
        (staging / 'README.txt').write_bytes(readme(m).encode('latin-1', 'replace'))
        with publish_lock(self.output, self.variant):
            # checked again as the package goes in: the folder is this project's, and no name it holds is taken now
            existing = owned_folder(self.output, self.variant, self.doc.get('id'))
            self.check_names(outputnames.build_names(m, self.variant))
            # the swap keeps a journal, so a build killed between its renames leaves the last package or this one
            # after reconciliation (publication.py)
            try:
                warnings = publication.publish(self.output, self.variant, staging, existing,
                                               dict(buildId=m['buildId'], attempt=self.attempt, project=self.doc.get('id')),
                                               boundary=self.boundary)
            except publication.PublishError as error:
                raise BuildError(str(error))
        for warning in warnings:
            self.echo('warning: %s' % warning)
        # an earlier build's zip of the folder (builds made one until 10 November 2026): out of date now
        stale = self.output / ('%s.zip' % self.variant)
        if stale.is_file():
            stale.unlink()
        self.manifest, self.folder = m, final
        return m

    def prune_work(self):
        """Old work out of the builds folder after every build, built or failed (builds.prune_work; faster-bake plan
        6.1, review finding 49): of every variant the KEEP_WORK newest work folders stay whole (a bug report reads the
        newest) and older ones keep their logs and small records; kept pieces unused for PIECE_DAYS are deleted. This
        build's own work folder and kept pieces are left. Variants no project ships as are left to the server's prune
        as it starts (BuildRunner.prune), which knows the projects of its builds folder."""
        variant = self.variant
        spare = [self.work, self.output / '.work' / 'pieces' / variant if variant else None]
        try:
            result = build_runs.prune_work(self.output, spare=spare)
        except Exception as error:      # never the build's own outcome
            self.echo('old build work was not pruned (%s)' % error)
            return
        if result['freed']:
            self.echo('old build work pruned: %.0f MB freed (%d work folders, %d sets of kept pieces)'
                      % (result['freed'] / 2 ** 20, result['folders'], result['pieces']))

    def run(self):
        try:
            from contextlib import ExitStack
            self.snapshot()
            with ExitStack() as preparing:
                self.compile(preparing)
                self.preflight()
                self.patch_and_cook()
                self.shell()
            while True:
                try:
                    self.transplant()
                    self.apply_starter()
                    self.light()
                    break
                except BuildError as error:
                    # a copy the Build has not been tried on (the compiler's `untried`) may be one it can't make: those
                    # the failure names are left out, named, and the rest is built (each try drops at least one)
                    if error.code == 'relight-failed' or not self.drop_untried(error):
                        raise
            m = self.package()
        finally:
            self._fixture = None
            if self.unpacked_work:
                shutil.rmtree(self.unpacked_work, ignore_errors=True)
            self.prune_work()
        self.echo('built %s: %s (%s)' % (m['buildId'], self.folder, ', '.join('%s %s' % (Path(f).name, h[:12]) for f, h in m['files'].items())))
        return m


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('project', help='a project file (.json), or a project\'s id or name in the settings\' projects folder')
    a.add_argument('--cache', type=Path, help='the viewer cache (default: the settings\' cache)')
    a.add_argument('--output', type=Path, help='the builds folder (default: the settings\' output folder)')
    a.add_argument('--game', '--lwr', dest='lwr', type=Path,
                   help='the game install (LWR or plain EW), read only (default: the settings\' game)')
    a.add_argument('--udk', type=Path, help='UDK 2011-09, only for an edit that needs a patch (default: the settings\' udk)')
    a.add_argument('--radius', type=float, default=RADIUS,
                   help='relight receivers within this many units of the edit (default %(default)g)')
    a.add_argument('--family', action='append', default=[], choices=sorted(f for f in compiler.FAMILIES if not compiler.FAMILIES[f]['builds']),
                   help='build this family although the compiler doesn\'t for every project: an experiment\'s build '
                        '(repeatable; the choices are the families still switched off)')
    a.add_argument('--foreign-family', action='append', default=[], choices=sorted(compiler.FAMILIES) + ['check'],
                   help='build this family\'s pieces from other maps although that isn\'t switched on yet: an '
                        'experiment\'s build (repeatable)')
    a.add_argument('--quick', action='store_true',
                   help='make the edit in the map without baking its lighting: seconds instead of minutes, to check '
                        'pathing and cover in the game; the lighting is not right')
    # the server's launches (tools/viewer/builds.py, buildqueue.py)
    a.add_argument('--attempt', help='the server\'s id for this launch (a UUID): carried into the manifest and the '
                                     'build\'s id')
    a.add_argument('--projects', type=Path, help='the projects folder whose names the build\'s are checked against '
                                                  '(default: the project file\'s folder)')
    a.add_argument('--check-game', action='append', default=[], type=Path,
                   help='another game install whose names the build\'s are checked against (repeatable; default: the '
                        'install Play in game uses, from the settings)')
    a.add_argument('--saved-file', type=Path, help='the project\'s own file, written in the manifest, when the build '
                                                    'reads a snapshot of it (its map picture is then the one captured '
                                                    'beside the snapshot)')
    a.add_argument('--pinned', action='store_true',
                   help='take nothing from the settings: every folder comes from the arguments (no --udk: no UDK)')
    a.add_argument('--work', type=Path, help='the build\'s work folder (default: <output>/.work/<Variant>-<stamp>; a '
                                              'prefab test\'s, w beside its project file)')
    compression = a.add_mutually_exclusive_group()
    compression.add_argument('--compact', action='store_true', default=None,
                             help='use denser lossless compression (default for all maps)')
    compression.add_argument('--no-compact', dest='compact', action='store_false', default=None,
                             help='use standard compression for comparison or historical builds')
    paint = a.add_mutually_exclusive_group()
    paint.add_argument('--paint-256', dest='paint256', action='store_true', default=None,
                       help='limit painted ground to 256 pixels per page, losing close-up detail (default for full builds)')
    paint.add_argument('--no-paint-256', dest='paint256', action='store_false', default=None,
                       help='keep full painted-ground detail up to 512 pixels per page (default for Quick builds)')
    compression.add_argument('--no-compress', dest='compress', action='store_false',
                   help='leave the packages\' literal blocks uncompressed (every build compresses them as its last '
                        'stage): a larger package, the same content')
    a.add_argument('--imported', type=Path, help='the library of imported maps (default: the settings\' imported '
                                                  'folder; with --pinned, none unless given)')
    a.add_argument('--assets', type=Path, help="the user's assets its placed models are made from: an assets folder "
                                                "(default: the settings' assets folder; with --pinned, none unless given), "
                                                'or a capture of one (a folder holding pins.json)')
    a.add_argument('--preview-environment', nargs=4, help=argparse.SUPPRESS)
    args = a.parse_args(argv)
    if args.attempt and not PROJECT_ID.fullmatch(args.attempt):
        a.error('--attempt takes a UUID')
    if args.pinned:
        if not (args.lwr and args.cache and args.output and Path(args.project).suffix.lower() == '.json'):
            a.error('--pinned needs the project file, --game, --cache and --output')
        s = dict(projects=None, cache=None, output=None, udk=None)
        lwr, udk, imported, assets = args.lwr, args.udk, args.imported, args.assets
    else:
        s = settings_module.load_settings()
        lwr = args.lwr or (settings_module.resolve_game(s['game'])[0] if s['game'] else None)
        udk = args.udk or s['udk']
        imported = args.imported or s.get('imported')
        assets = args.assets or s.get('assets')
    if not lwr:
        a.error('set the game install (viewer.py settings, or --lwr)')
    try:
        project = find_project(args.project, args.projects or s['projects'])
        # the install Play in game uses, where it is another: the build's names are checked against it too
        if args.check_game or args.pinned:
            games = list(args.check_game)
        else:
            try:
                play = settings_module.install_game(s)[0]
            except (OSError, ValueError):
                play = None
            games = [play] if play else []
        Build(BuildInputs(project, args.cache or s['cache'], args.output or s['output'], lwr, udk, radius=args.radius,
                          enable=args.family, quick=args.quick, foreign=args.foreign_family, games=games,
                          projects=args.projects, attempt=args.attempt, saved_file=args.saved_file,
                          work=args.work, compress=args.compress, compact=args.compact, paint256=args.paint256,
                          imported=imported, assets=assets,
                          preview_environment=args.preview_environment)).run()
    except BuildError as error:
        if error.code:
            print('build failed code: %s' % error.code)
        print('build failed: %s' % error)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
