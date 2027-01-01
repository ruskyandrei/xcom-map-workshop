"""The editor's page in a headless browser (Playwright with the map maker’s browser selection), against a test server, never the main one (8768).

  python tools/viewer/tests/browser_smoke.py --url http://127.0.0.1:<port>/?map=URB_Bar --screenshot <png>
         [--projects] [--squad] [--play [--play-project <id>]] [--only <checks>]
  python tools/viewer/tests/browser_smoke.py --all [--scratch <folder>] [--cache <scratch cache>] [--play-install <a scratch game folder>]
         [--ports a,b,c,d] [--runs <names>]
  python tools/viewer/tests/browser_smoke.py --url http://127.0.0.1:<port>/ --write-api-names

The checks are one table (CHECKS, listed by --help): each one's name, what it does, what the server must be started
with and the maps it can run on. With no --only, the whole run does the table's checks in order; --only names some
(those run only when named too) and refuses a name it doesn't know. The report (printed, and written beside the
screenshot as .json) lists what ran and what was skipped, with why (a check that skipped itself whole is listed as
skipped only), and the server's answers of status 500 and above that any check's page met, with their address (a
failure prints them too). A check --only asked for that did nothing (skipped whole, or its server or map can't have
it) fails the run; a part of a check that skipped is listed and fails nothing. What the checks save is named after
the run, so a check runs again against the same projects folder. --all runs every check on fresh test servers of its
own (ports 8795-8798, or --ports, scratch folders, a scratch cache and a scratch settings file, --dry-play), one after
another, each stopped after its run, and reports each run's lists; --runs names some of its runs (ALL_RUNS), to run
again those a change reaches. --write-api-names writes the test hooks' names that the check api-names compares
(api_names.py).

--all's Play run (and --play on a server of your own) installs into a scratch game folder, never a real install
(--play-install, the server's --install; without it --all makes one in its scratch folder, copying these files of the
game install the settings name when they come to less than 300 MB, else it skips Play). It holds copies of an LWR
install's files at the same places under XEW:
  XEW\\XComGame\\Config\\Default*.ini            (DefaultMaps.ini and DefaultLZMutator.ini take the play's record; the
                                              test squad reads DefaultGameCore.ini and DefaultEngine.ini)
  XEW\\XComGame\\CookedPCConsole\\XComGame.upk   (the test squad's game data)
  XEW\\XComGame\\CookedPCConsole\\<map>.upk      (the map played: URB_Bar.upk for --all)
  XEW\\XComGame\\Localization\\INT\\XCom*.int     (the test squad's words)
  XEW\\Binaries\\                               (empty: a play writes its commands file there)
No game is started.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from typing import Callable, NamedTuple
import urllib.request
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'mapmaking'))
import browser_choice  # noqa: E402
from browser_common import (
    CURRENT, EXPECTED, MAIN_PORT, RUN, SERVER_ERRORS, SKIPPED, WHOLE, camera_delta, check_option, choose,
    drag_handle, look_down, open_view_options, open_viewer, print_server_errors, project_url, save_dialog, set_snap,
    settled, skip, type_pose, type_project_name, value, wait_opened, wait_recovery, watch_answers,
)
from browser_lights import check_light_bar, check_light_grid, check_lights, check_map_lights
from browser_effects import (
    check_effect_values, check_effects_box, check_effects_editing, check_effects_view, check_flares, check_likeness,
)
from browser_library import (
    check_library, check_library_all, check_library_assembly, check_library_effects, check_library_flares,
)
from browser_buildings import (
    check_cursor_floors, check_floor_boxes, check_floor_placing, check_floor_tiles, check_floors_cut,
    check_map_buildings,
)
from browser_projects import (
    check_output_names, check_play, check_prepare, check_prepare_routes, check_project_menu, check_projects,
    check_squad_run,
)
from browser_prefabs import check_prefab_effects, check_prefabs
from browser_clear import check_clear_map, check_map_settings
from browser_atmosphere import (
    check_sky_choice, check_sky_ground, check_temple_interior, check_temple_look, check_time_of_day,
)
from browser_camera import (
    check_arrow_pan, check_camera_speeds, check_frame_bounds, check_interior_whole, check_pivot, check_play_area,
    check_text_select, check_zoom,
)
from browser_editing_tools import (
    check_adding, check_align, check_box_select, check_copy_drag, check_cover, check_destruction, check_groups,
    check_recipe, check_typed_pose,
)
from browser_mission import check_council_pairs, check_spawn_edits, check_spawns_view, check_streams
from browser_view import (
    check_dense, check_footprints, check_header, check_previews, check_skins, check_tile_grid_view, check_wire,
)


def editing(name, *more):
    """A check of browser_editing.py: run(browser, url, open_viewer, *more)."""
    def run(ctx):
        import browser_editing
        extra = [dict(save_dialog=save_dialog)[m] for m in more]
        return getattr(browser_editing, f'check_{name}')(ctx.browser, ctx.page.url, *([] if name == 'failed_reads' else [open_viewer]), *extra)
    return run


def run_builder(ctx):
    from browser_builder import (check_builder, check_real_sources, check_navigation, check_recovery_edges, check_recipe_recovery,
                                 check_this_prefab)
    url = ctx.page.url
    result = check_builder(ctx.browser, url, ctx.args.screenshot)
    result['realSources'] = check_real_sources(ctx.browser, url, result['buildingOnly'], ctx.args.screenshot)
    result['navigation'] = check_navigation(ctx.browser, url, result['buildingOnly'], result['realSources']['project'])
    result['recoveryEdges'] = check_recovery_edges(ctx.browser, url, result['buildingOnly'])
    result['recipeRecovery'] = check_recipe_recovery(ctx.browser, url)
    result['thisPrefab'] = check_this_prefab(ctx.browser, url)
    return result


def run_output_names(ctx):
    found = []
    result = check_output_names(ctx.browser, ctx.page.url, found)
    ctx.errors.update(found)
    return result


def on_page(*checks):
    """A run that does each check(page) on the main page; skipped whole (WHOLE) when each of them skipped itself whole."""
    def run(ctx):
        done = [check(ctx.page) for check in checks]
        return WHOLE if all(d is WHOLE for d in done) else None
    return run


def version(n):
    return lambda c: None if c.version >= n else f'needs export {n} or later (this map is export {c.version})'


def all_of(*tests):
    return lambda c: next((why for test in tests if (why := test(c))), None)


ON_MAP = lambda c: None if c.scope == 'map' else f'needs a map, not a {c.scope}'                       # noqa: E731
ON_BAR = lambda c: None if c.is_bar else 'URB_Bar only (it checks the Bar\'s own pieces)'               # noqa: E731
ON_POLICE = lambda c: None if c.is_police else 'URB_PoliceStation only'                                # noqa: E731
ON_TEMPLE = lambda c: None if c.is_temple else 'TempleShip only'                                       # noqa: E731
WITH_TILE_GRID = lambda c: None if c.tile_grid else 'the map has no tile grid'                         # noqa: E731


class Check(NamedTuple):
    """A check the run can do. run(ctx) returns a result for the report, or None. needs: what the server must be
    started with (NEEDS). when(ctx): None, or why this map can't have the check. full: the whole run does it (the rest
    only when --only names them)."""
    name: str
    run: Callable
    words: str
    needs: tuple = ()
    when: Callable = None
    full: bool = True


# What a check can need of the server: the flag that says so (None: asked of the server itself), and the words.
NEEDS = {
    'projects': ('projects', 'needs --projects: a test server started with --projects and --builds in scratch folders (it saves)'),
    'play': ('play', 'needs --play: a test server started with --install <a scratch game folder> --dry-play'),
    'settings': (None, 'needs a test server whose settings file is a scratch one (XCOM_MAP_WORKSHOP_SETTINGS): it writes '
                       'the favourites and recently used pieces beside it'),
}

# Every check, in the order the whole run does them (the view is set to Full after temple-interior; the picture and
# the report's numbers are taken before previews, which leaves the map).
CHECKS = (
    Check('temple-interior', check_temple_interior, 'TempleShip opens in Interior, its backdrop, roof and helpers hidden',
          when=all_of(ON_TEMPLE, version(11))),
    Check('api-names', lambda c: __import__('api_names').check(c), 'window.viewer\'s names on the Bar, the blank map and in the '
          'builder, as viewer_api_names.json records them (pages of its own)'),
    Check('tactical', on_page(__import__('browser_tactical').check_tactical), 'Tactical Preview on the rail, read-only keys and exit'),
    Check('streams', on_page(check_streams), 'the missions\' streamed packages, their mission select and pieces'),
    Check('council-pairs', on_page(check_council_pairs), 'Research Outpost Redux Council missions, level switches and project reopen',
          needs=('projects',), when=version(63), full=False),
    Check('spawns', on_page(check_spawns_view, check_spawn_edits), 'the Spawns view and spawn edits'),
    Check('skins', check_skins, 'skinned meshes posed by their own skeletons; a door and a prop pictured', when=version(7)),
    Check('map-lights', check_map_lights, 'the map\'s own lights: neutral by default, the map\'s switchable, the shader\'s grid',
          when=all_of(version(9), ON_MAP)),
    Check('typed-pose', check_typed_pose, 'a picked piece\'s panel; a typed position and yaw, each one undo step'),
    Check('pivot', on_page(check_pivot), 'the orbit pivot'),
    Check('text-select', on_page(check_text_select), 'text is selectable only where it is meant to be'),
    Check('recipe', on_page(check_recipe), 'doors, ladders, cars and vans: linked pieces and the recipe snap',
          when=all_of(ON_BAR, version(12))),
    Check('light-bar', on_page(check_light_bar), 'the police station\'s light bar', when=all_of(ON_POLICE, version(16))),
    Check('destruction', lambda c: check_destruction(c.page, c.is_bar), 'what breaks and what it leaves; a prop built broken (export 52)', when=version(17)),
    Check('adding', lambda c: check_adding(c.page, c.is_bar), 'the Add panel\'s pieces placed'),
    Check('zoom', on_page(check_zoom), 'the wheel zooms to the point under the cursor'),
    Check('groups', on_page(check_groups), 'groups: Group, Ungroup, nested, the panel'),
    Check('copy-drag', on_page(check_copy_drag), 'a copy dragged off with Alt'),
    Check('box-select', on_page(check_box_select), 'box select'),
    Check('floor-boxes', on_page(check_floor_boxes), 'buildings\' floor boxes'),
    Check('cursor-floors', on_page(check_cursor_floors), 'a building\'s floors as the cursor\'s'),
    Check('map-buildings', on_page(check_map_buildings), 'the map\'s own buildings edited'),
    Check('clear-map', on_page(check_clear_map), 'Clear map, the map grid and the landing zones'),
    Check('map-settings', on_page(check_map_settings), 'Map settings: the sun and sky listed, the background sound and its volume, what '
                                                             'Long War Rebalance is told of the map'),
    Check('time-of-day', on_page(check_time_of_day), 'the time of day: the bar at the map\'s own time, a drag of it and '
          'of the sun or moon\'s marker, the view\'s light, one undo step each', when=all_of(ON_BAR, version(43))),
    Check('sky-choice', on_page(check_sky_choice), 'the Sky row: another map\'s sky drawn in place of the map\'s own domes '
          'in the Game look, following the light as the bar moves, one undo step each', when=all_of(ON_BAR, version(43))),
    Check('sky-ground', on_page(check_sky_ground), 'the map\'s sky domes are no ground in the Game look: the ground under a '
          'point, and a wall drawn there', when=all_of(ON_BAR, version(43))),
    Check('align', on_page(check_align), 'Align'),
    Check('drop-surface', lambda c: __import__('browser_drop_surface').check_drop_surface(c),
          'Align to Floor and Ceiling on a ramp, with End and the menu, on a map and in the prefab builder', when=ON_BAR, full=False),
    Check('models', lambda c: __import__('browser_models').check_models(c),
          'a model of the user\'s assets placed from the Models tab on the Bar and in the builder, sized, mirrored, saved '
          'and opened again; a missing one kept as its box; one on the bar\'s deck in the cutaway by its own box', needs=('projects',),
          when=ON_BAR, full=False),
    Check('assets', lambda c: __import__('browser_assets').check_assets(c),
          'the user\'s asset library: a model imported on the Assets side, opened in the asset view, sized and its pivot '
          'moved by handles, saved, placed, built with what it adds shown; a refused file; delete and restore; a reimport '
          'previewed and saved, the Tiles view drawn and redrawn, a bundle exported and imported into a second library '
          '(--second-port), Replace counting an unsaved placement that leaves it as its wreck, a conflict kept as both',
          needs=('projects',), when=ON_BAR, full=False),
    Check('asset-packs', lambda c: __import__('browser_assets').check_asset_packs(c),
          'select assets across filters, review and export a pack, import it into a fresh library and place a model',
          needs=('projects',), when=ON_BAR, full=False),
    Check('asset-light', lambda c: __import__('browser_assets').check_asset_light(c),
          'the asset view\'s light and looks (stage L3b): Source look and Compare\'s divider, Game camera, the Lightmap '
          'view, the stage\'s sun and test light by their gizmos (Snap off and on), and where an install is set a Bake '
          'preview run to its end, made stale, cancelled and left behind by opening another model; a plain box\'s '
          'sun-facing faces in the Game look\'s live light read the same from two turns, near the Neutral look\'s and a '
          'Bake preview\'s (KB-123)',
          needs=('projects',), when=ON_BAR, full=False),
    Check('asset-boxes', lambda c: __import__('browser_asset_boxes').check_asset_boxes(c),
          'a model\'s own collision boxes (stage C1): My boxes in the asset view\'s Collision fold, a box added, moved by the '
          'gizmo and turned by its ring Snap off and on, sized by a face\'s handle, typed, copied, deleted, undone; the '
          'forecast following; saved and reopened, Start from the filled boxes; where an install is set a quick Build read back',
          needs=('projects',), when=ON_BAR, full=False),
    Check('breaking', lambda c: __import__('browser_breaking').check_breaking(c),
          'a model that breaks (stage B2): the asset view\'s Breaking section (its wreck from the pop-over, refusals said, '
          'hit points, only the offered presets picked, the blast\'s ring, the baked shadow, Play), the Wreck view (its '
          'tiles, the wreck moved by the gizmo Snap off and on, undone, sized), saved and reopened; a placement\'s words, '
          'Durability row, ring and Show the wreck in the map and the builder; where an install is set a quick Build read back',
          needs=('projects',), when=ON_BAR, full=False),
    Check('material-view', lambda c: __import__('browser_material_view').check_material_view(c),
          'materials made from pictures (stage L4b): a refused picture with its remedy, two pictures dropped opening a '
          'draft (its reading, the normal\'s green, a size and its cost), the repeat\'s dot dragged Snap off and on, a '
          'draft\'s close asked, saved and saved as new Along; the Assets side\'s Materials and In this map; a wall\'s '
          'face and band given them under Mine (the band\'s handles on the band), Update to revision 2; a ground on the '
          'Bar\'s floor look drawn, its top given one; a model\'s slot bound, Reset and saved; the material deleted from '
          'its card and restored, what names it drawn without it and with it again; `shots asset`\'s steps; '
          'where an install is set a quick Build read back',
          needs=('projects',), when=ON_BAR, full=False),
    Check('saved-looks', lambda c: __import__('browser_saved_looks').check_saved_looks(c),
          'saved looks (stage M6): a made wall dressed on its face, band and trims saved through Save as look…, given '
          'from the picker\'s Yours to a second wall and to two at once (one undo step each, undone and redone), the '
          'Assets side\'s Looks card and In this map, renamed, exported, imported into a second library (--second-port) '
          'and deleted with the walls unchanged; where an install is set a quick Build read back',
          needs=('projects',), when=ON_BAR, full=False),
    Check('library', lambda c: check_library(c.page, c.is_bar), 'the Add panel: this map\'s pieces'),
    Check('cover', on_page(check_cover), 'cover blocks and invisible floors'),
    Check('floor-placing', lambda c: check_floor_placing(c.page, c.is_bar), 'floor pieces placed and stacked'),
    Check('floor-tiles', lambda c: check_floor_tiles(c.page, c.is_bar), 'View options\' Floor tiles'),
    Check('lights', lambda c: check_lights(c.page, c.is_bar), 'lights edited, Solo, copied and deleted', when=ON_MAP),
    Check('effects', on_page(check_effects_view, check_effects_editing, check_effects_box), 'the Effects view and effect edits'),
    Check('flares', on_page(check_flares), 'lens flares'),
    Check('likeness', lambda c: check_likeness(c.page), 'effects drawn by their likeness'),
    Check('project-menu', on_page(check_project_menu), 'the Project menu'),
    Check('find-defaults', lambda c: __import__('browser_documents').check_find_defaults(c.browser, c.page.url),
          'map actor lookup, finished log and browser defaults', needs=('projects',), full=False),
    Check('squad', check_squad_run, 'the test squad (it saves only with --squad)'),
    Check('projects', lambda c: check_projects(c.browser, c.page.url), 'projects saved, reopened and recovered', needs=('projects',)),
    Check('prefabs', lambda c: check_prefabs(c.browser, c.page.url), 'the prefab library', needs=('projects',)),
    Check('prefab-effects', lambda c: check_prefab_effects(c.browser, c.page.url), 'a prefab with an effect and a sound',
          needs=('projects',)),
    Check('play', lambda c: check_play(c.browser, c.page.url, c.args.play_project, c.args.screenshot),
          'Play in game, Game maps\' Undo everything, Installs', needs=('play',)),
    Check('prepare', lambda c: check_prepare(c.browser, c.page.url, c.args.play_project if c.args.play else None),
          'the prepare-again dialog'),
    Check('header', check_header, 'the header\'s Selected and Frame; View options\' grid; a long edit summary 1024 wide'),
    Check('floors-cut', check_floors_cut, 'the floor picker cuts the buildings'),
    Check('dense-lighting', check_dense, 'lights past 128 reach the GPU; the light grid packs 300', when=version(10)),
    Check('light-grid', on_page(check_light_grid), 'the light grid covers only the map\'s pieces'),
    Check('frame-bounds', check_frame_bounds, 'Frame shows the visible bounds whole', when=version(10)),
    Check('pan', on_page(check_arrow_pan), 'the arrow keys pan, but not in a text field'),
    Check('play-area', on_page(check_play_area, check_interior_whole), 'the play area\'s walls; Interior draws whole pieces'),
    Check('tile-grid', check_tile_grid_view, 'the tile grid', when=WITH_TILE_GRID),
    Check('wire', check_wire, 'View options\' Wire', when=version(10)),
    Check('tile-footprints', check_footprints, 'the tile footprints; Interior\'s cuts', when=version(11)),
    Check('temple-look', check_temple_look, 'TempleShip\'s alien materials', when=all_of(ON_TEMPLE, version(10))),
    Check('previews', check_previews, 'the map\'s patch previews (it leaves the map, so it is last)'),
    # only when named (--all runs them on servers of their own)
    Check('speeds', on_page(check_camera_speeds), 'the camera\'s speeds', full=False),
    Check('library-all', lambda c: check_library_all(c.browser, c.page.url), 'the Add panel\'s All maps', needs=('settings',),
          full=False),
    Check('library-effects', lambda c: check_library_effects(c.browser, c.page.url), 'effects and sounds from All maps',
          needs=('settings',), full=False),
    Check('effect-values', lambda c: check_effect_values(c.browser, c.page.url), 'an effect\'s and a sound\'s values', full=False),
    Check('library-flares', lambda c: check_library_flares(c.browser, c.page.url), 'lens flares from All maps',
          needs=('settings',), full=False),
    Check('library-assembly', lambda c: check_library_assembly(c.browser, c.page.url), 'assemblies from All maps',
          needs=('settings',), full=False),
    Check('output-names', run_output_names, 'maps named after the project', needs=('projects',), full=False),
    Check('build-light', lambda c: __import__('browser_build_light').check_build_light(
              c.browser, c.page.url, open_viewer, type_project_name, choose, skip, RUN),
          "a baked Build's own light: a made-up Build's added piece and the map's pieces as built lit by its lightmaps, "
          'one changed since lit live (saves a project)', needs=('projects',), when=all_of(ON_MAP, version(45))),
    Check('builder', run_builder, 'the prefab builder and its This prefab tab', needs=('projects',), full=False),
    Check('prefab-test', lambda c: __import__('browser_prefab_test').check_prefab_test(c.browser, c.page.url, c.args.screenshot),
          'the builder\'s Test in game', needs=('projects',), full=False),
    Check('walls', lambda c: __import__('browser_walls').check_walls(c.browser, c.page.url, open_viewer, type_project_name, project_url),
          'made walls, floors and ground drawn, edited, saved and built (on the police station)', needs=('projects',), full=False),
    Check('looks', lambda c: __import__('browser_looks').check_looks(c.browser, c.page.url, open_viewer),
          'the look picker (on the police station)', full=False),
    Check('ground-paint', lambda c: __import__('browser_ground_paint').check_ground_paint(c.browser, c.page.url, open_viewer),
          'draw, paint and erase a patch on flat ground with the GroundForest donor cached', full=False),
    Check('precache-pictures', lambda c: __import__('browser_precache').check_precache_pictures(c.browser, c.page.url, open_viewer),
          "Cache everything's pictures: a few drawn in the page and kept, what they loaded let go; Start and Cancel with only "
          'them ticked (it puts pictures into the cache it serves)', full=False),
    Check('made-break', lambda c: __import__('browser_walls').check_made_break(c.browser, c.page.url, open_viewer, skip),
          'Break, Breaks further and Repair on a made wall, floor and roof', when=ON_MAP, full=False),
    Check('made-openings', lambda c: __import__('browser_walls').check_made_openings(c.browser, c.page.url, open_viewer),
          'Delete takes out the gap or hole last touched; a free floor\'s tiles and a turned one\'s cursor steps; a wall in '
          'a tile row', when=ON_MAP, full=False),
    Check('rock-corner', lambda c: __import__('browser_walls').check_rock_corner(c.browser, c.page.url, open_viewer),
          'a rock\'s corner moved with the point gizmo', when=ON_MAP, full=False),
    Check('room-buttons', lambda c: __import__('browser_walls').check_room_buttons(c.browser, c.page.url, open_viewer),
          'a room\'s Lower, Taller, Choose... and Plain (on the police station)', when=ON_POLICE, full=False),
    Check('free-handles', lambda c: __import__('browser_walls').check_free_handles(c.browser, c.page.url, open_viewer),
          "a made wall's thickness and bottom handles, its gaps a set at a time, Pivot to corner, Stretch and Join ends",
          when=ON_POLICE, full=False),
    Check('texture-mapping', lambda c: __import__('browser_walls').check_texture_mapping(c.browser, c.page.url, open_viewer),
          "a made wall's and floor's Texture mapping: surfaces picked, Size, its slide, turn and size handles, the fields, "
          'world alignment, Original and Reset surface', when=ON_POLICE, full=False),
    Check('wall-faces', lambda c: __import__('browser_walls').check_wall_faces(c.browser, c.page.url, open_viewer),
          "a made wall's and a room's face rows: each face any side of any look, Match, the picker in face mode (on the police station)",
          when=ON_POLICE, full=False),
    Check('sized-pieces', lambda c: __import__('browser_size').check_sized(c.browser, c.page.url, open_viewer),
          'a piece sized and mirrored: its pose kept, its record, a move, a copy, the state read back, Reset pose, undo',
          when=ON_MAP, full=False),
    Check('mirror', lambda c: __import__('browser_size').check_mirror(c.browser, c.page.url, open_viewer),
          "Mirror: a prop on the world's and its own axes, twice each; a door by place only; a mirrored copy; undo",
          when=ON_MAP, full=False),
    Check('mirror-made', lambda c: __import__('browser_size').check_mirror_made(c.browser, c.page.url, open_viewer),
          'Mirror on a made wall with a gap and a floor with a hole: their cuts at their mirror images; a wall refused upside down',
          when=ON_MAP, full=False),
    Check('material-pick', lambda c: __import__('browser_material_pick').check_material_pick(c.browser, c.page.url, open_viewer),
          "the material picker and the zone rows: a wall face's Materials side, a card chosen and drawn, undo, redo, Reset; a band, "
          "the trims, a floor's and a ground shape's top; the eyedropper on an offered and a refused game piece; Mirror keeps them",
          when=ON_MAP, full=False),
    Check('material-direct', lambda c: __import__('browser_material_pick').check_direct(c.browser, c.page.url, open_viewer),
          "preview materials on plain pieces, change face scope, cancel, apply and undo", needs=('projects',), full=False),
    Check('material-builder', lambda c: __import__('browser_material_pick').check_material_builder(c.browser, c.page.url, open_viewer),
          "the zone rows in the prefab builder: a made wall's face given a game material", needs=('projects',), full=False),
    Check('wall-body', lambda c: __import__('browser_wall_body').check_wall_body(c.browser, c.page.url, open_viewer),
          "a made wall's Trims lines (None drawn, another look's trims, a material on them and Reset, As the look) and its "
          "Body fold's Fragments, one undo step each; copy, paste and Mirror keep them; Select all of a kind; a room's Inside row",
          when=ON_MAP, full=False),
    Check('mirror-building', lambda c: __import__('browser_size').check_mirror_building(c.browser, c.page.url, open_viewer),
          "Mirror on a building picked whole: its boxes and its pieces by the boxes' panel's Mirror X, across one tile plane, one undo step",
          when=ON_MAP, full=False),
    Check('mirror-builder', lambda c: __import__('browser_size').check_builder_mirror(c.browser, c.page.url, open_viewer),
          'Mirror and Size in the prefab builder: a made wall mirrored and copied mirrored by the keys, the Size button dimmed for it',
          needs=('projects',), full=False),
    Check('mirror-tiles', lambda c: __import__('browser_size').check_mirror_tiles(c.browser, c.page.url, open_viewer),
          'Mirror on what the game keeps per tile: two diagonal cover marks changing tiles; Shift: mirrored copies of marks and '
          'a landing zone, none of a spawn point; a deleted pod and a mission object left, saying why; one thing picked at a time',
          when=ON_MAP, full=False),
    Check('size-tool', lambda c: __import__('browser_size').check_size_tool(c.browser, c.page.url, open_viewer),
          'the Size tool: its mode and handles, a face dragged smoothly and by tiles, a typed size, Reset size, shear refused, '
          'Link axes, the button dimmed for a light', when=ON_MAP, full=False),
    Check('ladders', lambda c: __import__('browser_ladders').check_ladders(c.browser, c.page.url, open_viewer),
          "invisible ladders (on the Bar): the Add panel's, placed at a tile's middle; its section; beside the Bar's ladder it "
          "climbs, its top handle in Snap's steps from one storey up; the animations, a turn, Mirror, copy and paste, Select "
          'all of a kind, a group, Delete, the state read back; its ends red off the floor', when=ON_MAP, full=False),
    Check('ladder-prefab', lambda c: __import__('browser_ladders').check_ladder_prefab(c.browser, c.page.url, open_viewer),
          'invisible ladders kept through a prefab: saved as ladder records, placed again as they were, a mirrored copy of the '
          'placed prefab at the mirrored places and facings, the builder changing one\'s animation, one carried to the Police '
          'Station', needs=('projects',), full=False),
    Check('exalt', lambda c: __import__('browser_exalt').check_exalt(c.browser, c.page.url, open_viewer),
          'the EXALT view (Bar, the Police Station and the Liquor Store): its row and Shift+T where a data recovery or covert '
          'extraction is served; hold areas as boxes, picked inside, their face handles by Snap, floor tiles, turns and order; '
          "the evac read-only; several markers picked, moved as one, box select; the list (the parts needed, the stages as waves) "
          "and its place modes on an added mission; an array's reinforcements, number, copy, delete and the Add panel's",
          needs=('projects',), full=False),
    Check('skyranger', lambda c: __import__('browser_skyranger').check_skyranger(c.browser, c.page.url, open_viewer),
          "the map's one Skyranger (the Bar): drawn where landing 1's grounded Skyranger stands, its pieces hidden while it "
          "leaves after the landing; picked with a click; its panel (the chip, Put back, the flights with the map's own, "
          'Stays on the map); its gizmo smooth with Snap off and by tiles with tile snap; [ and ]; no copy or delete; '
          'saved and read back', needs=('projects',), full=False),
    Check('made-prefab', editing('made_prefab'), 'made pieces kept through a prefab', needs=('projects',), full=False),
    Check('durability', editing('durability'), 'per-piece HP and indestructible pieces', needs=('projects',), when=ON_BAR, full=False),
    Check('modals', editing('modals'), 'dialogs keep the focus and the keys', full=False),
    Check('reset-all', editing('reset_all'), 'Reset all mends a broken piece', full=False),
    Check('draw-errors', editing('draw_errors', 'save_dialog'), 'a piece the browser can\'t draw', needs=('projects',), full=False),
    Check('look-undo', editing('look_undo'), 'a look change is one undo step', full=False),
    Check('failed-reads', editing('failed_reads'), 'reads that fail once are said and asked again', full=False),
    Check('let-go', editing('let_go'), 'controls give the keys back', full=False),
    Check('paste-buildings', editing('paste_buildings'), 'pasted buildings\' names', full=False),
    Check('squad-read', editing('squad_read'), 'the squad read again', full=False),
    Check('ladder-floor', editing('ladder_floor'), 'a ladder\'s floor count', full=False),
    Check('small-defects', editing('small_defects'), 'small page defects', full=False),
    Check('grid-panel', editing('grid_panel'), 'the Map grid\'s panel beside each right-hand panel (1280, 1024 and 800 wide)', full=False),
    Check('step-pick', lambda c: __import__('browser_controls').check_step_pick(c.browser, c.page.url, open_viewer),
          'Ctrl and the wheel step through what is under the cursor, a piece of a group picked alone (in the prefab builder, '
          "with Bar's and Police Station's pieces; and on Bar)", full=False),
    Check('step-views', lambda c: __import__('browser_controls').check_step_views(c.browser, c.page.url, open_viewer),
          'Ctrl and the wheel in the Lights, Effects, Buildings, Spawns and Landing zones views (on Bar)', full=False),
    Check('carried-copy', lambda c: __import__('browser_controls').check_carried_copy(c.browser, c.page.url, open_viewer),
          'a copy carried to another map and to the prefab builder (Bar and Police Station), the project there compiled',
          needs=('projects',), full=False),
    Check('same-controls', lambda c: __import__('browser_controls').check_same_controls(c.browser, c.page.url, open_viewer),
          'the same controls on a landing zone, a spawn point, a floor box and a piece (Bar) and a diagonal cover mark (the farm)', full=False),
    Check('car-parts', lambda c: __import__('browser_controls').check_car_parts(c.browser, c.page.url, open_viewer),
          "a car's parts apart: with Linked pieces off a click picks a car's door alone, a door's leaf or frame alone, the "
          'body with its glass; with it on the whole car (Bar)', full=False),
    Check('open-window', lambda c: __import__('browser_open_window').check_open_window(c.browser, c.page.url, open_viewer),
          "the button for the map or the prefab, its menu and the Open window's Maps and Prefabs sides", needs=('projects',), full=False),
    Check('new-map', lambda c: __import__('browser_new_map').check_new_map(c.browser, c.page.url),
          'Map identity on an existing layout, New map, unsaved work, Reset, Save as and reopen',
          needs=('projects',), when=ON_BAR, full=False),
    Check('import-map', lambda c: __import__('browser_import').check_import_map(c.browser, c.page.url, open_viewer, RUN, skip),
          "Import a map: a copy of the install's Bar read and imported from the Open window's Maps side, listed, filtered, "
          'taken out and opened (it imports into the server\'s library, beside its scratch projects)', needs=('projects',),
          full=False),
    Check('imported-pieces', lambda c: __import__('browser_lending').check_imported_pieces(c.browser, c.page.url, open_viewer, RUN, skip),
          "Imported maps' pieces: All maps' Imported tag and labels, Remove…'s question naming what uses a map's pieces, and "
          'an import merged into the library in the background and taken out again (it imports into the server\'s '
          'library, beside its scratch projects)', needs=('projects',), full=False),
    Check('rail-lists', lambda c: __import__('browser_controls').check_rail_lists(c.browser, c.page.url, open_viewer),
          'the Views list beside its button and over the dock; the Add panel made large, cards with large pictures', needs=('settings',), full=False),
    Check('diagonal', lambda c: __import__('browser_diagonal').check_diagonal(c.browser, c.page.url, open_viewer),
          'the Diagonal cover view on the farm: corners switched, a mark moved, deleted, reset and added', full=False),
    Check('patches', lambda c: __import__('browser_patches').check_patches(c.browser, c.page.url, open_viewer),
          "the Patches view (the blank map, the Bar and the Barrens): no row where no patch level is streamed; the Bar's list "
          '(its levels, parts, lights line, changes in words and counts, the landing intro), the level isolated, a hidden '
          "cover block picked through its dumpster with its section's words, the fences' change outlining nine fences with "
          'its panel, an area, the whole script as one row, the view left for a map piece; Show in the Patches view; the '
          "Barrens' removed pieces as ghosts, Nuked City's patch selection across mission changes", full=False),
    Check('select-kind', editing('select_kind'), 'Select all of a kind on pieces, and their flags set together', when=ON_MAP, full=False),
    Check('car-part-delete', editing('car_part_delete'), "a car's door deleted alone with Linked pieces off, the project compiled "
          'with one delete and no warning; the whole car with it on (Bar)', needs=('projects',), full=False),
    Check('flags-gate', editing('flags_gate'), 'the Flags group asks before opening a prop\'s pathing gate', when=ON_MAP, full=False),
    Check('flags-closes-tile', editing('flags_closes_tile'), 'a piece that closes its tile: its Floor row says so, and a '
          'click saves Floor off (F-363)', when=ON_MAP, full=False),
    Check('floor-listing', editing('floor_listing'), 'Hides with its building\'s floor: a piece that collides with nothing ticked, '
          'its record, one undo step, the cutaway\'s listing; a colliding one ticked and greyed (F-148)', when=ON_MAP, full=False),
    Check('flags-scenery-floor', editing('flags_scenery_floor'), 'low scenery that collides with nothing, moved in the grid: '
          'its Floor shown on as the Build makes it, turned off and on again, its other rows taking effect (F-289; the '
          'police station)', when=ON_MAP, full=False),
    Check('prepare-routes', lambda c: check_prepare_routes(c.browser, c.page.url), 'Build\'s routes into Prepare, the build\'s '
          'status answered by the check (no Build runs)', needs=('projects',), when=ON_MAP, full=False),
    Check('documents', lambda c: __import__('browser_documents').check_all(c.browser, c.page.url),
          'two windows, replacing, failed saves, builds and first opens', needs=('projects',), full=False),
    Check('editor-log', lambda c: __import__('browser_editor_log').check_editor_log(c.browser, c.page.url, open_viewer),
          "the editor log: the page's events in the session's file, Record in detail, Save a bug report (Bar)",
          needs=('settings',), full=False),
)
CHECK = {c.name: c for c in CHECKS}


def scratch_settings(page):
    """Why the server's settings file is the user's own (None when it is a scratch one): /setup.json names it."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from settings import APP, documents
    named = page.evaluate("fetch('/setup.json?checks=0').then(r => r.json()).then(s => s.settingsFile)")
    own = documents() / APP / 'settings.json'
    if os.path.normcase(os.path.abspath(named)) == os.path.normcase(os.path.abspath(own)):
        return f'the server reads the user\'s own settings ({own.name} in Documents\\{APP})'
    return None


def refuse_main_server(url):
    if urlsplit(url).port == MAIN_PORT:
        raise SystemExit(f'refusing {url}: {MAIN_PORT} is the main server, the one the user keeps open; check a test server (8790-8799)')


def run_checks(ctx, names):
    """Each check of the table that `names` holds, in the table's order: those whose server or map can't have them
    are skipped with why; a result goes in the report."""
    for check in CHECKS:
        if check.name not in names or (check.name == 'temple-interior') != ctx.opening: continue
        if check.name == 'previews': closing(ctx)
        why = next((NEEDS[n][1] for n in check.needs if NEEDS[n][0] and not getattr(ctx.args, NEEDS[n][0])), None)
        if not why and 'settings' in check.needs and (own := scratch_settings(ctx.page)):
            if ctx.args.only: raise SystemExit(f'refusing {check.name}: {own}. {NEEDS["settings"][1]}')
            why = f'{NEEDS["settings"][1]} ({own})'
        why = why or (check.when(ctx) if check.when else None)
        if why:
            skip(check.name, why)
            continue
        CURRENT['check'] = check.name
        try:
            result = check.run(ctx)
        except BaseException as error:
            ctx.failed = dict(check=check.name, error=(str(error).strip().splitlines() or [type(error).__name__])[0][:500])
            raise
        if result is WHOLE: continue        # (it skipped itself whole, with why: listed as skipped only)
        ctx.ran.append(check.name)
        if result is not None: ctx.results[check.name] = result


def closing(ctx):
    """The screenshot and the report's numbers, once, before the previews leave the map (or at the end)."""
    if ctx.closed: return
    ctx.closed = True
    page = ctx.page
    page.wait_for_timeout(500)      # (a frame drawn for the picture)
    page.screenshot(path=str(ctx.args.screenshot))
    ctx.report.update(page.evaluate("""() => ({status:document.querySelector('#status').textContent,
      objects:viewer.roots.size, calls:viewer.renderer.info.render.calls,
      triangles:viewer.renderer.info.render.triangles})"""))


def smoke(args):
    """One run against the server args.url names: the checks --only names, or the whole run's."""
    names = {k.strip() for k in args.only.split(',') if k.strip()} if args.only else {c.name for c in CHECKS if c.full}
    args.screenshot.parent.mkdir(parents=True,exist_ok=True)
    errors = set()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = browser_choice.launch(pw)
        # every page a check opens (through this browser, in any check module) records its answers of 500 and above
        new_page = browser.new_page
        browser.new_page = lambda *a, **k: watch_answers(new_page(*a, **k))
        page = browser.new_page(viewport=dict(width=1600,height=1000),device_scale_factor=1)
        page.on("pageerror",lambda e: errors.add(str(e)))
        page.on("console",lambda msg: errors.add(msg.text) if msg.type == "error" else None)
        page.on('requestfailed',lambda req:errors.add(f'{req.url}: {req.failure}'))
        page.on('response',lambda response:errors.add(f'HTTP {response.status}: {response.url}') if response.status >= 400 else None)
        page.goto(args.url)
        page.wait_for_function("window.viewer && document.querySelector('#loading').hidden",timeout=120000)
        assert page.evaluate("document.getElementById('mapTitle').textContent") not in ('','…','None')
        if page.locator('#prepareModal').is_visible():      # an export older than building needs: the dialog, then its banner
            page.locator('#prepareLater').click()
            assert 'Prepare now' in page.locator('#projectBanner').inner_text()
        source = page.evaluate("viewer.data.source.file.toLowerCase()")
        ctx = SimpleNamespace(page=page, browser=browser, args=args, errors=errors, ran=[], results={}, closed=False, opening=True, failed=None,
                              is_bar=source.endswith('urb_bar.upk'), is_temple=source.endswith('templeship.upk'),
                              is_police=source.endswith('urb_policestation.upk'),
                              version=page.evaluate('viewer.data.exporterVersion ?? 0'), scope=page.evaluate('viewer.data.scope'),
                              tile_grid=page.evaluate('Boolean(viewer.data.tileGrid)'),
                              report=dict(initialView=value(page,'scenery'), interiorPieces=None),
                              shot=lambda label: args.screenshot.with_stem(args.screenshot.stem + '-' + label))
        try:
            run_checks(ctx, names)          # (temple-interior: the map as it opened)
            ctx.opening = False
            if page.locator('#scenery').is_visible(): choose(page,'scenery','full')
            # the map's pieces, and its missions' streamed packages' (export 13)
            assert page.evaluate('viewer.roots.size === viewer.data.objects.length + viewer.streamPieces')
            run_checks(ctx, names)
            closing(ctx)
        except BaseException:
            print_server_errors()
            raise
        finally:
            # the report, a check's failure too: what ran before it, what was skipped, and which failed and why
            errors -= EXPECTED
            result = dict(**({'only': sorted(names)} if args.only else {}), **ctx.report, ran=ctx.ran, skipped=SKIPPED,
                          **({'failed': ctx.failed} if ctx.failed else {}), results=ctx.results, errors=sorted(errors),
                          serverErrors=SERVER_ERRORS, screenshot=str(args.screenshot))
            args.screenshot.with_suffix('.json').write_text(json.dumps(result,indent=2),encoding='utf8',newline='\n')
            print(json.dumps(result,indent=2))
        browser.close()
    if errors:
        print_server_errors()
        raise SystemExit(1)
    # under --only, a check asked for that did nothing (skipped whole, or its server or map can't have it) fails the
    # run, and so a run in which everything skipped does; a part of a check that skipped is listed, and fails nothing
    if args.only:
        parts = [s for s in SKIPPED if s['check'] in ctx.ran]
        if parts: print('skipped in part: ' + '; '.join(f"{s['check']}: {s['reason']}" for s in parts), flush=True)
        left = [n for n in sorted(names) if n not in ctx.ran]
        if left: raise SystemExit('asked for and skipped: ' + '; '.join(
            f"{n}: {'; '.join(s['reason'] for s in SKIPPED if s['check'] == n) or 'not run'}" for n in left))


# --all: everything, on fresh test servers of its own -------------------------------------------------------------------
REPO = Path(__file__).resolve().parents[3]
ALL_PORTS = (8795, 8796, 8797, 8798)        # (--ports gives others: two whole runs from two worktrees at once)


def ports(text):
    """--ports a,b,c,d: test servers' ports (8790-8799), never the main server's."""
    got = tuple(int(p) for p in text.split(',') if p.strip()) if re.fullmatch(r'[\d, ]+', text) else ()
    if MAIN_PORT in got: raise argparse.ArgumentTypeError(f'{MAIN_PORT} is the main server, the one the user keeps open')
    if not got or len(set(got)) != len(got) or not all(8790 <= p <= 8799 for p in got):
        raise argparse.ArgumentTypeError(f'{text!r}: distinct test server ports (8790-8799), comma-separated')
    return got


# Each run: the map it opens, this script's arguments (or another script of this folder), and whether it plays.
ALL_RUNS = (
    dict(name='whole', map='URB_Bar', smoke=['--projects', '--squad']),
    dict(name='durability', map='URB_Bar', smoke=['--projects', '--only', 'api-names,destruction,durability,made-prefab']),
    dict(name='named', map='URB_Bar', smoke=['--projects', '--only', 'speeds,library-all,library-effects,effect-values,library-flares,'
                                                                      'library-assembly,output-names']),
    dict(name='builder', map='URB_Bar', smoke=['--projects', '--only', 'builder,prefab-test,drop-surface']),
    # (its server's scratch assets folder holds a generated model: browser_models.fixture_assets)
    dict(name='models', map='URB_Bar', smoke=['--projects', '--only', 'models,asset-boxes'], assets=True),
    # (its server's scratch assets folder starts empty: the library's first import)
    dict(name='assets', map='URB_Bar', smoke=['--projects', '--only', 'assets']),
    dict(name='asset-packs', map='URB_Bar', smoke=['--projects', '--only', 'asset-packs,api-names']),
    dict(name='asset-light', map='URB_Bar', smoke=['--projects', '--only', 'asset-light'], assets=True),
    # (its server's scratch assets folder holds the fixture model, which the check copies into the models it breaks)
    dict(name='breaking', map='URB_Bar', smoke=['--projects', '--only', 'breaking'], assets=True),
    # (the asset library's stage L4b: the fixture model for a slot's binding, the settings' game install read only for
    # the zones and the quick Build, the scratch cache's material index for the picker)
    dict(name='material-view', map='URB_Bar', smoke=['--projects', '--only', 'material-view'], assets=True, install=True),
    # (the asset library's stage M6: the settings' game install read only, for the game's materials and the quick Build)
    dict(name='looks', map='URB_Bar', smoke=['--projects', '--only', 'saved-looks'], install=True),
    dict(name='editing', map='URB_Bar', smoke=['--projects', '--only', 'made-prefab,modals,reset-all,draw-errors,look-undo,failed-reads,'
                                                                        'let-go,paste-buildings,squad-read,ladder-floor,small-defects,'
                                                                        'grid-panel,made-break,made-openings,rock-corner,select-kind,diagonal,'
                                                                        'flags-gate,flags-closes-tile,prepare-routes,car-part-delete,ladders,ladder-prefab']),
    dict(name='documents', map='URB_Bar', smoke=['--projects', '--only', 'find-defaults,documents']),
    dict(name='council-pairs', map='URB_ResearchOutpost_EWI', smoke=['--projects', '--only', 'council-pairs']),
    dict(name='controls', map='URB_Bar', smoke=['--projects', '--only', 'step-pick,step-views,carried-copy,same-controls,rail-lists,'
                                                                         'open-window,precache-pictures,car-parts,exalt']),
    dict(name='police', map='URB_PoliceStation', smoke=['--projects', '--only', 'walls,looks,room-buttons,light-bar,free-handles,texture-mapping,'
                                                                          'floor-listing,wall-faces,flags-scenery-floor']),
    dict(name='temple', map='TempleShip', smoke=['--only', 'temple-interior,temple-look']),
    # (the size tool plan's: mirror-builder saves in the builder, mirror-tiles opens the Police Station too)
    dict(name='size', map='URB_Bar', smoke=['--projects', '--only', 'sized-pieces,mirror,mirror-made,mirror-building,mirror-builder,'
                                                                     'mirror-tiles,size-tool']),
    # (the asset library's stage M4: its server given the settings' game install, read only, so made pieces' zones are
    # lowered and drawn; the scratch cache holds the game's material index, scratch_cache)
    dict(name='materials', map='URB_Bar', smoke=['--projects', '--only', 'material-pick,material-direct,material-builder,wall-body'], install=True),
    # The flat stage hosts the patch. Stonewall supplies the GroundForest dirt look selected in the picker.
    dict(name='ground-paint', map='CB2_MP_Blank', donors=('CLrgScout_Stonewall',), smoke=['--only', 'ground-paint']),
    # (they import a copy of the install's Bar into the server's library of imported maps, kept beside its scratch
    # projects: a run of their own, so no other check meets the imported map)
    dict(name='imports', map='URB_Bar', smoke=['--projects', '--only', 'import-map,imported-pieces']),
    # (patches opens the blank map, the Barrens and the Police Station too, and saves Part D's project; skyranger saves)
    dict(name='patches', map='URB_Bar', smoke=['--projects', '--only', 'patches,skyranger']),
    # (it writes the session's log and a bug report's zip beside the run's scratch settings file)
    dict(name='editor-log', map='URB_Bar', smoke=['--only', 'editor-log']),
    dict(name='map-picture', map='URB_Bar', script='browser_map_picture.py'),
    dict(name='maps', map='URB_Bar', script='browser_maps_smoke.py'),
    dict(name='play', map='URB_Bar', smoke=['--play', '--only', 'play'], play=True),
    # A newly prepared local source is deliberately the last addition to the shared scratch cache.
    dict(name='new-map', map='URB_Bar', smoke=['--projects', '--only', 'new-map']),
)


def all_covered():
    """Every check of the table is in one of --all's runs."""
    named = {n for run in ALL_RUNS if '--only' in run.get('smoke', ()) for n in run['smoke'][run['smoke'].index('--only') + 1].split(',')}
    whole = {c.name for c in CHECKS if c.full} if any('--only' not in run.get('smoke', ['--only']) for run in ALL_RUNS) else set()
    return sorted(set(CHECK) - named - whole)


def port_taken(port):
    import socket
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=1): return True
    except OSError:
        return False


def own_game():
    """The game install the user's settings name (read only), or None."""
    sys.path.insert(0, str(REPO / 'tools' / 'viewer'))
    from settings import load_settings
    return load_settings().get('game')


def own_install():
    """The game install the user's settings name for builds (read only), or None."""
    sys.path.insert(0, str(REPO / 'tools' / 'viewer'))
    from settings import load_settings
    return load_settings().get('install')


def scratch_cache(root, cache, runs):
    """The cache --all serves: `cache` when given, else <root>/cache with the maps its runs open exported into it
    (viewer.py export, about half a minute a map) and the whole game's library scanned (library scan: the library
    checks count every map's pieces and effects). Never the user's cache: a test server writes into the cache it
    serves (a map exported on first open or again when outdated, the library's pieces and pictures)."""
    if cache: return Path(cache)
    cache = root / 'cache'
    sys.path.insert(0, str(REPO / 'tools' / 'viewer'))
    from installs import cooked
    from settings import resolve_game
    game = own_game()
    if not game: raise SystemExit('the settings name no game install to export the maps from: give --cache <a prepared scratch cache>')
    folder = cooked(resolve_game(game)[0])
    viewer = [sys.executable, '-B', str(REPO / 'tools' / 'viewer' / 'viewer.py')]
    maps = {run['map'] for run in ALL_RUNS} | set(__import__('api_names').MAPS)
    for run in runs:
        maps.update(run.get('donors', ()))
    for name in sorted(maps):
        print(f'exporting {name} into {cache}', flush=True)
        subprocess.run([*viewer, 'export', str(folder / f'{name}.upk'), '--cache', str(cache)], cwd=REPO, check=True, capture_output=True)
    print(f'scanning the library into {cache}', flush=True)
    # (the game's maps alone, none of the user's imported maps: each test server's imported maps are a scratch folder
    # of its own, empty until a check imports one, and a library listing others names maps the server hasn't got)
    no_imports = root / 'no-imported-maps'
    no_imports.mkdir(parents=True, exist_ok=True)
    subprocess.run([*viewer, 'library', 'scan', '--cache', str(cache), '--imported', str(no_imports)], cwd=REPO, check=True,
                   capture_output=True)
    # (the game's material index: the material picker's run lists and judges its materials, stage M4)
    print(f'scanning the game\'s materials into {cache}', flush=True)
    subprocess.run([*viewer, 'materials', 'scan', '--cache', str(cache), '--game', str(game), '--imported', str(no_imports)], cwd=REPO,
                   check=True, capture_output=True)
    return cache


# What a scratch game folder for the Play check holds (the module docstring and --play-install's help list them), at
# their places under the install, and the most --all copies of the settings' install to make one itself.
PLAY_FILES = (('XEW/XComGame/Config', 'Default*.ini'), ('XEW/XComGame/CookedPCConsole', 'XComGame.upk'),
              ('XEW/XComGame/CookedPCConsole', '{map}.upk'), ('XEW/XComGame/Localization/INT', 'XCom*.int'))
PLAY_COPY_LIMIT = 300 * 2 ** 20


def scratch_play_install(root, map_name):
    """--all's Play run without --play-install: (a scratch game folder in `root`, None) made of copies of the files
    PLAY_FILES names from the game install the settings name, which is only read; or (None, why not), when they can't
    be found or come to PLAY_COPY_LIMIT or more."""
    game = own_game()
    if not game: return None, 'the settings name no game install to copy the Play check\'s files from'
    from settings import resolve_game
    source, note = resolve_game(game)
    if source is None: return None, f'no game install to copy the Play check\'s files from: {note}'
    files, missing = [], []
    for folder, pattern in PLAY_FILES:
        found = sorted(f for f in (source / folder).glob(pattern.format(map=map_name)) if f.is_file())
        files += found
        if not found: missing.append(f'{folder}/{pattern.format(map=map_name)}')
    if missing: return None, f'{source} has no {", ".join(missing)}'
    size = sum(f.stat().st_size for f in files)
    if size >= PLAY_COPY_LIMIT:
        return None, f'the Play check\'s files of {source} come to {size // 2 ** 20} MB, too many to copy: give --play-install'
    target = root / 'play-install'
    for f in files:
        to = target / f.relative_to(source)
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, to)
    (target / 'XEW' / 'Binaries').mkdir(parents=True, exist_ok=True)
    print(f'made the Play check\'s scratch install in {target}: {len(files)} files ({size // 2 ** 20} MB) copied from {source}', flush=True)
    return target, None


def start_server(port, folder, cache, extra=()):
    """A test server on `port` with scratch projects, builds, squad and settings in `folder` (the settings name the
    scratch cache and the user's game install, read only) and --dry-play, so that nothing starts the game."""
    if port_taken(port): raise SystemExit(f'port {port} is taken: --all starts servers of its own there; free it first, or give --ports')
    game = own_game()
    # (the user's assets a scratch folder too: a run never reads the owner's, settings.py's default)
    (folder / 'settings.json').write_text(json.dumps(dict(cache=str(cache), assets=str(folder / 'assets'),
                                                          **({'game': str(game)} if game else {})), indent=1),
                                          encoding='utf-8', newline='\n')
    log = open(folder / 'server.log', 'wb')
    proc = subprocess.Popen([sys.executable, '-B', str(REPO / 'tools' / 'viewer' / 'viewer.py'), 'serve', '--port', str(port), '--no-open',
                             '--projects', str(folder / 'projects'), '--builds', str(folder / 'builds'), '--squad', str(folder / 'squad.json'),
                             '--dry-play', *extra],
                            cwd=REPO, env=dict(os.environ, XCOM_MAP_WORKSHOP_SETTINGS=str(folder / 'settings.json')), stdout=log,
                            stderr=subprocess.STDOUT)
    end = time.time() + 120
    while time.time() < end and proc.poll() is None:
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/maps.json', timeout=3): return proc, log
        except OSError:
            time.sleep(0.5)
    stop_server(proc, log, port)
    raise SystemExit(f'the test server on {port} did not answer: {folder / "server.log"}')


def stop_server(proc, log, port):
    proc.terminate()
    try: proc.wait(15)
    except subprocess.TimeoutExpired: proc.kill()
    if sys.platform == 'win32':     # (the Store's Python runs the server as a child of what was started: stop the port's owner)
        subprocess.run(['powershell', '-NoProfile', '-Command', f'Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction '
                        'SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }'], capture_output=True)
    for _ in range(60):
        if not port_taken(port): break
        time.sleep(0.5)
    log.close()


def chosen_runs(names):
    """ALL_RUNS, or those `names` (--runs: comma-separated) names, in their order; a name it lacks is refused."""
    if not names: return ALL_RUNS
    asked = [n.strip() for n in names.split(',') if n.strip()]
    unknown = [n for n in asked if n not in {run['name'] for run in ALL_RUNS}]
    if unknown or not asked:
        raise SystemExit('--runs: no run called %s (they are %s)' % (', '.join(unknown) or "''", ', '.join(r['name'] for r in ALL_RUNS)))
    return tuple(run for run in ALL_RUNS if run['name'] in asked)


def run_all(args):
    """Each of ALL_RUNS (or those --runs names) on a fresh test server, one after another, each stopped after; the
    report lists each run's checks ran and skipped, with why, and its errors (all.json in the scratch folder)."""
    left = all_covered()
    assert not left, f'--all runs no check called {", ".join(left)}: add it to ALL_RUNS'
    runs = chosen_runs(args.runs)
    # (a run's last line may hold any character, a failed check's words: printed into a file, Windows' code page stopped
    # the whole of --all at the first one it lacked)
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    # (whole: the servers run from the repository, and take their folders and the Play install from here)
    root = (Path(args.scratch) if args.scratch else Path(tempfile.mkdtemp(prefix='workshop-smoke-'))).resolve()
    root.mkdir(parents=True, exist_ok=True)
    print(f'scratch folder: {root}', flush=True)
    cache = scratch_cache(root, args.cache, runs)
    report, failed = [], False
    play_install = args.play_install
    for k, run in enumerate(runs):
        port, folder = args.ports[k % len(args.ports)], root / run['name']
        if run.get('play') and not play_install:
            play_install, why = scratch_play_install(root, run['map'])
            if not play_install:
                report.append(dict(name=run['name'], skipped=f'{why} (Play installs into a scratch game folder: --play-install)'))
                print(f"SKIP {run['name']}: {report[-1]['skipped']}", flush=True)
                continue
        folder.mkdir(parents=True, exist_ok=False)
        url = f"http://127.0.0.1:{port}/?map={run['map']}"
        if 'script' in run:
            command = [sys.executable, '-B', str(Path(__file__).with_name(run['script'])), '--url', f'http://127.0.0.1:{port}']     # (the server alone: each script opens its map)
            command += ['--screenshot', str(folder / 'maps.png')] if run['script'] == 'browser_maps_smoke.py' else ['--map', run['map']]
        else:
            command = [sys.executable, '-B', __file__, '--url', url, '--screenshot', str(folder / 'smoke.png'), *run['smoke']]
            # (a second server's port, for a check that starts one: the next port of the list, free while this run runs)
            if len(args.ports) > 1: command += ['--second-port', str(args.ports[(k + 1) % len(args.ports)])]
        if run.get('assets'): __import__('browser_models').fixture_assets(folder / 'assets')
        if run['name'] == 'asset-packs':
            __import__('browser_assets').pack_fixture(folder / 'assets')
        install = play_install if run.get('play') else own_install() if run.get('install') else None
        proc, log = start_server(port, folder, cache, ['--install', str(install)] if install else [])
        started = time.time()
        try:
            done = subprocess.run(command, cwd=REPO, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=3600)
            code, out = done.returncode, done.stdout + done.stderr
        except subprocess.TimeoutExpired as e:
            code, out = 'timeout', str(e)
        finally:
            stop_server(proc, log, port)
        (folder / 'run.log').write_text(out, encoding='utf-8', newline='\n')
        entry = dict(name=run['name'], port=port, map=run['map'], exit=code, seconds=round(time.time() - started))
        shown = folder / 'smoke.json'
        if shown.is_file():
            got = json.loads(shown.read_text(encoding='utf-8'))
            entry.update(ran=got['ran'], skipped=got['skipped'], errors=got['errors'], **({'failed': got['failed']} if 'failed' in got else {}),
                         **({'serverErrors': got['serverErrors']} if got.get('serverErrors') else {}))
        if code != 0:
            failed = True
            entry['last'] = (out.strip().splitlines() or [''])[-1]
        report.append(entry)
        print(f"{'PASS' if code == 0 else 'FAIL'} {run['name']} ({port}, {entry['seconds']} s): {len(entry.get('ran', []))} ran, "
              f"{len(entry.get('skipped', []))} skipped" + (f"; {entry['failed']['check']} failed" if entry.get('failed') else '')
              + (f": {entry['last']}" if code != 0 else ''), flush=True)
        for s in entry.get('skipped', []): print(f"    skipped {s['check']}: {s['reason']}", flush=True)
        if code != 0:
            for e in entry.get('serverErrors', []): print(f"    answered {e['status']}: {e['method']} {e['url']} ({e['check']})", flush=True)
    (root / 'all.json').write_text(json.dumps(report, indent=2), encoding='utf-8', newline='\n')
    print(f'report: {root / "all.json"}')
    if failed: raise SystemExit(1)


def main():
    words = '\n'.join(f'  {c.name:<17}{c.words}' + (f' [{", ".join(c.needs)}]' if c.needs else '') + ('' if c.full else ' (only when named)')
                      for c in CHECKS)
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], epilog='checks:\n' + words, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url",help="the test server and map, as http://127.0.0.1:<port>/?map=URB_Bar (never 8768, the main server)")
    ap.add_argument("--screenshot",type=Path,help="the picture; the report is written beside it as .json")
    ap.add_argument("--projects",action="store_true",help="Also check projects: saves into the server's projects folder, so "
                    "use a test server started with --projects <scratch folder>, never the main one")
    ap.add_argument("--play",action="store_true",help="Also check Play in game and Game maps' Undo everything: changes the server's "
                    "install, so only for a test server started with --install <a scratch game folder> --dry-play (--play-install "
                    "says what that folder holds)")
    ap.add_argument("--play-project",help="With --play: also play this project's build (it must be of its saved revision)")
    ap.add_argument("--squad",action="store_true",help="The server's --squad is a scratch file: the squad check also saves (and puts the squad back)")
    ap.add_argument("--only",help="Run only these checks (the names below, comma-separated), in the table's order, and stop: "
                    "for working on them")
    ap.add_argument("--all",action="store_true",help="Run every check on fresh test servers of its own (ports 8795-8798), one after another")
    ap.add_argument("--ports",type=ports,default=ALL_PORTS,help="With --all: the test servers' ports instead, as a,b,c,d (8790-8799)")
    ap.add_argument("--runs",help="With --all: only these of its runs, by name, comma-separated (%s)" % ', '.join(r['name'] for r in ALL_RUNS))
    ap.add_argument("--second-port",type=int,help="A free test server port (8790-8799) a check may start a second server on (the assets "
                    "check's second library); --all gives each run the other port of its list")
    ap.add_argument("--write-api-names",action="store_true",help="Write window.viewer's names on the Bar, the blank map and in the "
                    "builder, read from the test server --url names, into viewer_api_names.json (what api-names compares), and stop")
    ap.add_argument("--scratch",help="With --all: the folder for the servers' scratch folders and the report (default: a new temporary one)")
    ap.add_argument("--play-install",help="With --all: a scratch game folder for the Play check, never a real install. It holds copies "
                    "of an LWR install's XEW\\XComGame\\Config\\Default*.ini, XEW\\XComGame\\CookedPCConsole\\XComGame.upk and "
                    "URB_Bar.upk, XEW\\XComGame\\Localization\\INT\\XCom*.int, and an empty XEW\\Binaries folder (where a play "
                    "writes its commands file). Without it, --all makes one in its scratch folder from the game install the "
                    "settings name (only read), when those files come to less than 300 MB; else Play is skipped")
    ap.add_argument("--cache",help="With --all: a scratch cache with the game's library scanned and exports of URB_Bar, URB_PoliceStation, "
                    "URB_ResearchOutpost_EWI, TempleShip and CB2_MP_Blank, plus CLrgScout_Stonewall for ground-paint "
                    "(default: made in the scratch folder); never the user's own")
    args = ap.parse_args()
    if args.write_api_names:
        if not args.url or args.all or args.only: ap.error('--write-api-names reads the server --url names, and runs no check')
        refuse_main_server(args.url)
        return __import__('api_names').write(args.url)
    if args.all:
        if args.url or args.only: ap.error('--all starts its own servers and runs every check: no --url or --only with it')
        return run_all(args)
    if args.ports != ALL_PORTS: ap.error('--ports is for --all (with --url, the server is the one it names)')
    if args.second_port is not None and (not 8790 <= args.second_port <= 8799 or args.second_port == urlsplit(args.url or '').port):
        ap.error('--second-port is a test server port (8790-8799) other than --url\'s')
    if args.runs: ap.error('--runs is for --all')
    if not args.url or not args.screenshot: ap.error('--url and --screenshot are needed (or --all)')
    refuse_main_server(args.url)
    if args.only:
        names = [k.strip() for k in args.only.split(',') if k.strip()]
        unknown = [n for n in names if n not in CHECK]
        if unknown or not names: ap.error('no check called %s (they are %s)' % (', '.join(unknown) or "''", ', '.join(CHECK)))
        for name in names:
            missing = [NEEDS[n][1] for n in CHECK[name].needs if NEEDS[n][0] and not getattr(args, NEEDS[n][0])]
            if missing: ap.error(f'{name} {missing[0]}')
    smoke(args)


if __name__ == "__main__": main()
