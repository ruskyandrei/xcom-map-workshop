"""The editor's compiler for static pieces (first-editor plan, slice E3).

Turns a saved project (research/editor-contracts.md, schema 1 to 6: READ_VERSIONS) and the viewer export of its source map into a
patchtool spec (tools/patch/README.md) plus a report. The spec is a snapshot of one project revision: the same
project and export always give the same spec, byte for byte.

  python tools/editor/compiler.py <project.json> --cache <viewer cache> --out <spec.json> [--report <report.json>]
  python tools/editor/compiler.py <project.json> --export <scene.json> --out <spec.json>

With --stream-only, the spec has no `map.shipAs`: the patch streams into a map someone else ships, a relit variant of
the base map (tools/bake/deploy_fixture.py --stream), which also takes the patch's tile seeds (`map.seedExternally`,
deploy_fixture.py --seed-plan).

What it builds (milestone M1: static scenery and props, XComLevelActor and StaticMeshActor, and destructible props,
XComDestructibleActor, of the base map; a destructible's copy keeps its toughness, cover and damage and destruction
events, as XComMapEdDestructible. Collectibles, XComCollectible, such as the UFO power cores, build as destructible
props too. The editor's Build makes every M1 copy in the map itself (native_split), where a collectible's copy is a
collectible and counts as loot, and takes hidden pieces out of the map, so a deleted collectible no longer counts; the
report says what each edit does to the loot):
- an original moved or turned: hidden exactly where it stood, and copied to its new pose;
- an original deleted: hidden exactly;
- an added piece: a copy of its template at its pose.
All copies go in one XComMapEdCopier with absolute poses (a location and a full rotator each), listed before one
XComMapEdHider with exact targets, so every source is read before anything is hidden (plan section 6, item 7).
The user's groups reach the game through their "break together" option only: the copier links each such group's
breakable pieces (its copies, and the map's own pieces of it left in place), so that damage to one takes the others
with it. A group's lock is the editor's alone.

Every piece is in a family (FAMILIES; private/plans/done/cars-doors-ladders-plan.md, section 3.4). Ladders, doors, cars and vans
are assemblies (assemblies(): a car's parts, a door's leaf and its frame, a ladder alone): an edit moves or deletes
an assembly's core (a car's body and its glass, a door's leaf, the ladder) as one, with the parts it takes along by
the same move or delete; a part edited on its own is a piece of its own (since 28 November 2026, S22). On the grid (grid_move: whole tiles, whole storeys and quarter turns from the
original) everything the map saves per tile maps exactly; since 10 November 2026 any other pose builds too, with an
off-grid warning naming the nearest pose on the grid (the user took the editor's snapping limits away; the Build
carries the per-tile data by the exact move). A family builds once it has passed in the game (ladders, doors with a
frame, cars and vans did on 8 November; lights were switched on on 9 November, see below); `enable` (--family) builds
one that doesn't (FAMILIES' `builds`) for an experiment. A door's frame edited without its leaf is
a destructible prop of its own. Copies of an assembly carry its family, its id and its grid move to the Build.

Fracturing pieces (walls, storey floors, roof slabs: XComFracLevelActor, XComDecoFracLevelActor) and physics props
(KAsset) build for every project since 9 November 2026: both were switched on before any game run of them
(research/experiments/EXP-28-fracturing-physics.md: its run 1 passed the same day), so that issues are fixed as they
are found. A fracturing piece is no assembly, but it is checked against the grid move (single_grid_rule): its fragment
columns are saved one to a tile and the Build carries them with the copy, which is exact only for whole tiles, whole
storeys and quarter turns (off the grid: the off-grid warning). A physics prop takes any pose. The Build makes both in the map itself (NATIVE_CLASSES).

Anything else is never built partly or approximately: families not built yet (they name their milestone),
pieces of other levels than the base map's, components offset from their actor, and
records the export lacks. A record of that kind, or one that is malformed, is left out and named (the report's
`leftOut`) and the rest builds; an error (a document or export the compiler can't read, a project that would build
nothing) stops the build: the Build goes on only when the report has no errors.

Lights (private/plans/done/editor-lights-plan.md, L6) are the `light` family: an original placed light moved, turned, changed,
switched off or deleted, a copy of one, or a spot light made from the built-in recipe; and the generated area lights a
moved, copied or deleted glowing piece takes along (its association: export 18's `emitterAttachment`, or the project's
`areaLightBindings`). They go into one `lights` object of the spec, which native_split hands to the Build's writer.
light_rule says which lights may be edited. The family's checks are in light_edits.py, its own module. The family builds for every project since 9 November: it was switched
on after EXP-26 run 1 (a full build on Bar), before its runs 2 to 6, so that issues are fixed as they are found
(FAMILIES['light']['builds'] off again brings back the refusal with its note). Every project with edits needs an export with the light data (export 18 and its area-light
matcher: light_metadata_problem), since moving a piece can move the light its glow makes. The project's time of day
(`sun`) is the family's too: its own `sun` object of the spec (light_edits.sun_mark), which native_split hands to the
Build's writer, and the report's `sun`, the records' TimeOfDay.

Cover blocks (since 10 November 2026) are added pieces made from the editor's own recipe (`template` {kind: cover,
version}, `cover` {type, size: [x, y], heights: [z0, z1]}): invisible pieces that give high or low cover (`type`
'high' or 'low'), `size` units across from their corner `location` and from `z0` to `z1` over it, as the editor's
handles size them (since 15 November; private/plans/done/cover-block-handles-plan.md; cover_shape). An invisible
floor is one of `type` 'floor', {type, size}: a thin walkable plate whose top is at `location` (EXP-32); a blocker
(`type` 'block', recipe version 2) blocks movement and gives no cover. Older records give whole tiles, {width,
length, type, height}, as LWR's patches place them (COVER_RECIPES), and the first ones {width, length, height: 'high'
| 'low'}, one tile tall. They go into one `covers`
object of the spec (each block's corner, rotation, size, heights and world box), which native_split hands to the
Build's writer (tools/bake/cover_blocks.py: hidden level actors on box meshes, made from a recipe as LWR's own helpers
are, on any install).

Invisible ladders (since 5 December 2026; private/plans/todo/invisible-ladder-plan.md) are added pieces made from a
recipe too (`template` {kind: ladder, version}, `ladder` {type: ladder | pipe | lift, height}): a climb between two
floors with no ladder to see, the soldier climbing with the type's animation. Their own family checks them and gives
the spec's `ladders` object (ladder_edits.py), whose climbs the floors family works out with the ladder copies'; the
Build makes each a hidden ladder of its own (tools/bake/hidden_ladders.py).

Effects and sounds (the effects and sounds plan, stage FX3; project schema 3) are the `effect` and `sound` families:
an original Emitter or ambient sound moved, turned or deleted in place (an override of its actor), a copy of one (an
added record with `kind` and `from`), and an effect a piece carries kept where it is (`effect.follow: none`).
effect_override and effect_add (effect_edits.py, the family's own module) check each against the export's `can` and
`why` (export 28) and write the spec's
`effects` and `sounds` objects (moves, deletes, copies), which native_split hands to the Build's writer
(tools/bake/native_effects.py, native_sounds.py); a copy of another map's comes from the library (foreign_effect,
stage FX4) and the Build stages it as a piece of another map. An effect's own pose, delete or follow none takes it out of its
piece's carrying (`carriedEffects`). Both families build for every project since EXP-68 passed (17 November 2026);
a stream's are view only.

Lens flares (LensFlareSource actors; stage FX6b) are the `flare` family, made the same way: an override moves, turns
or deletes one in place, an added record with `kind: flare` copies one (this map's, or another map's through the
library), and they go into the spec's `flares` object, which the Build's tools/bake/native_flares.py makes. A flare
has no values object (its template and colour stay as the map has them). The family builds for every project since
EXP-71 (17 November 2026).

Rotators are rounded to whole rotation units half away from zero, as the viewer's resolver rounds (game_round); the
report gives each pose's rounding. Each copy's world box (its mesh bounds, turned by the full rotation and scaled) is
in the spec for seed planning; each target's box before the edit is in the report.
"""
import argparse
import copy
import json
import math
import re
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'viewer'))
from export_math import made_component, multiply, transform  # noqa: E402
import cover_helpers  # noqa: E402
import ladders  # noqa: E402
import mapsini  # noqa: E402
import missions  # noqa: E402
import piece_flags  # noqa: E402
# (the Build's looks, after the viewer's and editor's own modules, so no module of the Build's stands in for one of them)
if str(HERE.parent / 'bake') not in sys.path:
    sys.path.append(str(HERE.parent / 'bake'))
import looks  # noqa: E402,F401  (the made family's; read through the compiler by its tests: compiler.looks)
import made_shell  # noqa: E402  (a made shape's box and words: tools/bake/made_shell.py)
import spawns  # noqa: E402
# the tables and helpers the compiler shares with its edit families: compiler_tables.__all__ (compiler.FAMILIES
# and the rest are its objects); the spawn family, and its table the compiler reads; the effects family, and its
# tables others read through the compiler (prefab_stage, the viewer's twin constants test)
from compiler_tables import *  # noqa: E402,F401,F403
from spawn_edits import SPAWN_COPY_KINDS, SpawnEdits  # noqa: E402
from effect_edits import (EFFECT_SCALE, EFFECT_WORDS, PARAMETER_MAX, SOUND_PITCH, SOUND_RADIUS_MAX,  # noqa: E402,F401
                          SOUND_VOLUME_MAX, EffectEdits)
# the lights family, and its tables and helpers others read through the compiler (prefab_stage, the viewer's
# families and twin constants, the tests; the Build's quick report of a turned sun, stale_sun)
from light_edits import (LIGHT_RANGES, LIGHT_RECIPES, light_rule, light_value_problem, rotator_of,  # noqa: E402,F401
                         stale_sun, LightEdits)
# the pieces' flags family (nothing reads its tables through the compiler)
from flag_edits import FlagEdits
from state_edits import StateEdits  # noqa: E402
# a placed model of the user's assets (the asset library plan, 7.1): its own family
from model_edits import ModelEdits  # noqa: E402
from zone_edits import ZoneEdits  # noqa: E402
# the diagonal cover the project marks (schema 7; nothing reads its tables through the compiler)
from diagonal_edits import DiagonalEdits  # noqa: E402
from atmosphere_edits import AtmosphereEdits  # noqa: E402
from skyranger_edits import SkyrangerEdits  # noqa: E402
# the made walls, floors, roofs and ground shapes family, and its tables and helpers others read through the compiler
# (the tests, the bake suite's agreement test, an example)
from made_edits import (FRAC_SLAB_MAX_TILES, FRAC_WALL_LOOKS, FRAC_WALL_MIN_LENGTH, WALL_SWEEPS,  # noqa: E402,F401
                        MadeEdits, opening_play, wall_joins)
# the buildings family (made from nothing, and the map's own changed or deleted), and its tables and helpers others
# read through the compiler (the tests, the viewer's prefab builder test)
from building_edits import BUILDING_FLOORS_MAX, BuildingEdits, moved_whole, source_floor_match  # noqa: E402,F401
# the map grid, the clear, landing zones, missions and spawn places, and the tables others read through the compiler
# (the tests, the viewer's prefab builder test)
from mission_edits import CLEAR_PARTS, STAGE_GRID_MAX, STAGE_LEVELS_MAX, MissionEdits, stage_max  # noqa: E402,F401
# a mission level's volumes sized, its objects' values, its arrays added and counted (the EXALT missions plan)
from stream_edits import StreamEdits  # noqa: E402
# Long War's patch levels switched off and their parts edited (the patch levels plan, Part D): their own module
from patch_edits import PatchEdits  # noqa: E402
# the user's groups (which of them break together), and its helper others read through the compiler (the tests)
from group_edits import GroupEdits, member_key  # noqa: E402,F401
# the floors (the cursor's, the floor the copies give, ladders' climbs, building floors, the map's floor tiles
# still there; nothing reads its tables through the compiler)
from floor_edits import FloorEdits  # noqa: E402
# the invisible ladders (nothing reads its tables through the compiler)
from ladder_edits import LadderEdits  # noqa: E402
# the native edit (native_split, a function of the spec alone, and the classes whose copies it makes in the map)
# and the library of other maps' pieces as the compiler asks it (Library): modules of their own, named again here
# for what reads them through the compiler (the Build, the prefab stage, the tests, the examples' generators and
# the compile recorder, which records each native_split through this name)
from native_edit import NATIVE_CLASSES, native_split  # noqa: E402,F401
from piece_lookup import Library  # noqa: E402

COMPILER_VERSION = 3
# a floor or roof slab made from numbers (custom geometry plan, M5: tools/bake/frac_slab.py, slab_looks.json): the
# look of one that names none; its looks are FRAC_SLAB_LOOKS (compiler_tables), its sizes the made family's
FRAC_SLAB_DEFAULT_LOOK = 'roof'


# ground shapes made from numbers (M6: tools/bake/ground.py), copying a plain piece (GROUND_CLASSES); a slope steeper
# than about 10 degrees is sloped (F-81: no cover on it) and past 45 no floor; their shapes and sizes are the made
# family's
GROUND_DEFAULT_LOOK = next(iter(GROUND_LOOKS))
GROUND_CLASSES = ('XComLevelActor', 'StaticMeshActor', 'XComOpacityFadeLevelActor')
GROUND_SLOPED, GROUND_STEEP = math.degrees(math.acos(0.9848)), 45.0


def slab_heights(slab):
    """A made slab's bottom and top in its donor's frame: its look's, or a free-form slab's own (z0, z1)."""
    if slab.get('free') == 1:
        return float(slab['z0']), float(slab['z1'])
    R = donor_shape('slab', slab)
    if R:
        return float(R['bottom']), float(R['top'])
    look = slab.get('look', FRAC_SLAB_DEFAULT_LOOK)
    return FRAC_SLAB_LOOKS[look if isinstance(look, str) else FRAC_SLAB_DEFAULT_LOOK]


PATCH_LIFT = 3.0    # a patch's top over the ground it lies on (ground.PATCH_LIFT; F-137)


def ground_thickness(g):
    """A ground patch's thickness: its look's."""
    R = donor_shape('ground', g)
    if R:
        return float(R.get('thickness', 8.0))
    look = g.get('look', GROUND_DEFAULT_LOOK)
    return GROUND_LOOKS.get(look if isinstance(look, str) else GROUND_DEFAULT_LOOK, 8.0)


def ground_box(g):
    """A ground shape's box in its mesh's frame (ground.local_box): a free-form shape's its own numbers'."""
    if g.get('free') == 1:
        return tuple(float(g[k]) for k in ('x0', 'x1', 'y0', 'y1', 'z0', 'z1'))
    if g['shape'] == 'patch':
        z = (PATCH_LIFT - ground_thickness(g), PATCH_LIFT)     # (a little over the ground it lies on)
    else:
        z = (0.0, float(g['height']))
    return (float(g['x0']), float(g['x1']), float(g['y0']), float(g['y1'])) + z


def ground_slope(g):
    """A ramp's slope in degrees (ground.slope): its rise (its height, or a free-form ramp's z1 - z0) over its run."""
    if g.get('shape') != 'ramp':
        return 0.0
    rise = float(g['z1']) - float(g['z0']) if g.get('free') == 1 else float(g['height'])
    return math.degrees(math.atan2(rise, float(g['x1']) - float(g['x0'])))
SCHEMA = 'xcom-map-workshop/project'
# 2: pieces' flags (piece flags plan); 3: effects and sounds (overrides and added records of their own: the effects and
# sounds plan, Part C); 4: the spawns plan's (`spawnRules`, SP8; the base map's spawn points' records, SP6 and SP7);
# 5: the map's background sound (`backgroundSound`) and a clear that keeps the map's triggers (`clearKeepsTriggers`;
# a cleared project of schema 1 to 4 now has its triggers taken out, F-159). A project of schema 1 to 4 builds as it did;
# 6: what Long War Rebalance is told of the map (`lwrMapInfo`: the largest abduction it suits, Hold the Line kept off
# it). A project of schema 5 builds as it did. 7: the diagonal cover the project marks (`diagonalCover`; KB-20: the
# Build no longer finds diagonal cover by itself, so a project of schema 1 to 6 with a made wall or cover block at 45
# degrees builds without the corners 0.7.0 found there). 8: a building's floors as the cursor's
# (`buildings[].cursorFloors`: the building cursor floors plan); a project of schema 7 builds as it did. 9: the parts
# the project cleared (`cleared`: {part: {keepOutside?}}, the clear-by-parts plan); `cleared: true` of schema 1 to 8 is
# every part, so it builds as it did. 10: the map's fog and colour the project changes (`atmosphere`: atmosphere_edits.py)
# and its time of day (`sun`: light_edits.sun_mark, the native edit's `sun` lane and the records' TimeOfDay since stage
# T-S2); a project of schema 9 builds as it did. 11: a piece listed with its building's floor though it collides with
# nothing (`hidesWithFloor` on an override or an added record: FloorEdits.floor_listing, the native edit's
# `floorListings` lane and a copy's mark; F-148); a project of schema 10 builds as it did. 12: a prop built already
# broken (`state` on an override or an added record: state_edits.py, the native edit's `pieceStates` lane and a copy's
# `state`; the broken props plan, S21); a project of schema 11 builds as it did. 13: Long War's patch levels cleared on
# their own (`cleared.patches`: mission_edits.cleared_mark, the records' dropPatches; KB-39); a project of schema 12
# builds as it did. 14: a piece sized or mirrored (`sizeBy` on an override or an added piece's record: the size
# tool plan); a project of schema 13 builds as it did. 15: an invisible ladder (an added record of `template` {kind:
# 'ladder', version}: ladder_edits.py, the native edit's `hiddenLadders` lane; the invisible ladder plan); a project of
# schema 14 builds as it did. 16: a mission level's objects edited further (the EXALT missions plan: a stream
# override's `box` and `values` and an added record of kind `radar` copying a level's array: stream_edits.py, the native
# edit's `streamValues` and `streamAdds` lanes; a landing zone's `mission` standing for a mission level's own landing);
# a project of schema 15 builds as it did. 17: a reinforcement point added to one of an EXALT level's wave sets (an added
# record of kind `dropIn` with its `stage`: stream_edits.py, the EXALT stages plan; the native edit's `streamWaves` lane);
# a project of schema 16 builds as it did. 18: a landing zone's `mission` a list of the mission levels that land at it,
# beside its other marks (spawns.py ticked reads a zone of before, one level's name, as that tick alone; the Skyranger
# place plan, E1); a project of schema 17 builds as it did. 19: Long War's patch levels switched and their parts edited
# (`patches` and an override's `area`: patch_edits.py, the native edit's `streamAreas`, `streamScripts` and
# `dropStreams` lanes; the patch levels plan, Part D). 20 adds EXALT cleanup (stream_edits.py).
# 21 adds an independent game identity and the provenance of a locally prepared blank map.
# 22 adds durability on original and added pieces, including made walls, floors and roofs.
# 23 adds a placed model of the user's assets (an added piece's `generated` of kind `model`: model_edits.py, the asset
# library plan, 7.1); a project of schema 22 builds as it did. 24 adds game materials named on a made piece's zones (a
# free-form wall's face entries in `sides`, {base?, surface?, band?}, and `materials` on a wall, a slab and a ground
# shape: tools/viewer/made_materials.py, made_zones.py; the asset library plan, 11.1); a project of schema 23 builds
# as it did. 25 adds optional surfacePaint beside generated on a free ground patch.
# 26 adds starterSurface and optional continuous rain on New maps.
SCHEMA_VERSION = 26
READ_VERSIONS = tuple(range(1, SCHEMA_VERSION + 1))
# The families whose pieces can come from another map (private/plans/done/cross-map-assets-implementation-plan.md): plain
# scenery since EXP-37; destructible props, collectibles, fracturing pieces, doors (one actor: a leaf, or a door
# without a frame) and physics props since EXP-39 (11 November 2026); ladders since EXP-40 run 2 the same day; effects
# and ambient sounds since EXP-69 (17 November 2026; the effects and sounds plan's FX4).
FOREIGN_FAMILIES = ('scenery', 'destructible', 'collectible', 'fracturing', 'door', 'frameless-door', 'physics', 'ladder',
                    'effect', 'sound', 'flare')
# The assemblies that can come whole from another map (the library lists each as one entry: a car's body, glass and
# parts; a door's leaf and frame), since EXP-40 run 1 (11 November 2026), and a van (its parts, with its own building
# and floor volumes, which the transplanter stages with them) since EXP-42 the same day.
FOREIGN_ASSEMBLIES = ('car', 'door', 'van')
# Ways of bringing a piece that wait for their game check; the library marks such an entry `held` and blocked
# 'check', and a build lifts it with --foreign-family check. None today: both passed EXP-41 (11 November 2026):
# - 'links': a prop that lists other pieces it takes down with it (AffectedChildren) comes with the list emptied;
# - 'prefab': a piece whose archetype is in a Prefab comes with the Prefab as a shell (transplant.SHELLS).
FOREIGN_UNCHECKED = ()
# the library's verdicts on a piece of another map that the compiler builds all the same (14 November 2026:
# don't leave out): hidden in its own map, linked to other pieces, of a family not brought before, waiting for a game
# test. 'closure' (it needs something that can't be brought) stays a piece left out. FOREIGN_WORDS: the ones that can
# show in the game, warned of (foreign-held); none says it is untried (16 November 2026).
FOREIGN_SOFT = ('hidden', 'assembly', 'family', 'check')
FOREIGN_WORDS = {'hidden': '%s of %s is hidden in its own map (a helper, not something to see)',
                 'assembly': '%s of %s is linked to other pieces in its own map (a car\'s body and its glass, a prop and '
                             'what it turns into)'}
# The export a project's edits build from (plan 4.1): export 18 has each light's GUIDs and bake membership and the
# area lights' glowing pieces, without which a moved piece could leave its glow's light behind.
EXPORT_MINIMUM = 18
# each kind of effect record's object of the spec and of the native edit (its lane); the effects family's own tables
# are in effect_edits.py
EFFECT_LANES = (('effect', 'effects'), ('sound', 'sounds'), ('flare', 'flares'))
# the version of the export's light metadata a project's edits need (light_metadata_problem)
LIGHT_METADATA = 1
# Cover blocks (tools/bake/cover_blocks.py): whole tiles across, `width` along the block's X and `length` along its Y
# from its corner (the record's location, on the floor), and from 12 units below that floor to 96 above it (high
# cover) or 84 (low cover), as LWR's own CoverPatch.highcover and Cover2x4 helpers stand (URB_PoliceStation's patch),
# each tile of `height` past the first adding `heightStep` to the top (a block two tiles tall stands 192 high, as the
# user's block stood on end did). An invisible floor ('floor', EXP-32) is a plate two units thin under its location
# (its top), one tile tall only ('flat'): under 4 units thick, the tile rebuild's occupancy test skips it, so it carries
# a floor without filling its tiles (research/native-code-notes.md). Version 2 (15 November 2026, Discord feedback S6)
# adds the blocker ('block'): the high block's box, which blocks movement and gives no cover (cover_blocks.py).
# A version only ever adds types; a block keeps the version it was saved with. The sizes are checks on the record, not
# a version (28 November 2026, Discord S26): a block up to `maxTiles` across each way (the made walls' and floors' own
# bound; it was 16, a bound chosen with the first records: the Build's box mesh, hull and rebuild volume take any
# size), an invisible floor up to `flatMaxTiles` (the Build makes it one actor a tile), a block's heights within
# `heightReach` of its floor (16 tiles, as before).
COVER_RECIPES = {1: dict(heights={'high': [-12.0, 96.0], 'low': [-12.0, 84.0], 'floor': [-2.0, 0.0]}, maxTiles=128,
                         flatMaxTiles=16, heightReach=16 * TILE, maxHeight=8, heightStep=96.0, flat=['floor'])}
COVER_RECIPES[2] = dict(COVER_RECIPES[1], heights=dict(COVER_RECIPES[1]['heights'], block=[-12.0, 96.0]))
COVER_KEYS = ('width', 'length', 'type', 'height')
# Since 15 November 2026 (private/plans/done/cover-block-handles-plan.md) a record may give its size in units, as the
# editor's handles make it: {type, size: [x, y], heights: [z0, z1]} (below and above its floor), or an invisible
# floor's {type: 'floor', size: [x, y]} (its plate is the recipe's). Any recipe version reads it: the Build's box mesh
# is made at any size.
COVER_SIZE_KEYS = ('type', 'size', 'heights')
# The game's tile rebuild (research/native/cover-build.md, sections 2 and 4): its occupancy test skips a piece under
# THIN_COVER through any way unless it is THIN_WIDE across; its cover sweep runs COVER_SWEEP over a tile's floor.
THIN_COVER, THIN_WIDE = 4.0, 384.0
COVER_SWEEP = (44.0, 60.0)


def cover_span(recipe):
    """The most a block's heights may be apart: the tallest block of whole tiles (the recipe's bottom to its high top
    and seven more tiles)."""
    z0, z1 = recipe['heights']['high']
    return int(z1 - z0 + recipe['heightStep'] * (recipe['maxHeight'] - 1))


def cover_shape(cover, recipe):
    """A cover record's (type, [x, y] units, [z0, z1] below and above its floor), or None when it is malformed: a record
    of whole tiles ({width, length, type, height}) or of units ({type, size, heights}; a floor's {type, size})."""
    def number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    if not isinstance(cover, dict) or cover.get('type') not in recipe['heights']:
        return None
    kind, flat = cover['type'], cover['type'] in recipe['flat']
    tiles = recipe['flatMaxTiles'] if flat else recipe['maxTiles']
    across = tiles * TILE
    if set(cover) == set(COVER_KEYS):
        def whole(v, top):
            return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= top
        if not (whole(cover['width'], tiles) and whole(cover['length'], tiles)
                and whole(cover['height'], 1 if flat else recipe['maxHeight'])):
            return None
        z0, z1 = recipe['heights'][kind]
        return kind, [cover['width'] * TILE, cover['length'] * TILE], [z0, z1 + recipe['heightStep'] * (cover['height'] - 1)]
    if set(cover) != ({'type', 'size'} if flat else set(COVER_SIZE_KEYS)):
        return None
    size = cover['size']
    if not (isinstance(size, list) and len(size) == 2 and all(number(v) and 0 < v <= across for v in size)):
        return None
    if flat:
        return kind, [float(v) for v in size], [float(v) for v in recipe['heights'][kind]]
    heights = cover['heights']
    if not (isinstance(heights, list) and len(heights) == 2 and all(number(v) and abs(v) <= recipe['heightReach'] for v in heights)
            and 0 < heights[1] - heights[0] <= cover_span(recipe)):
        return None
    return kind, [float(v) for v in size], [float(v) for v in heights]
FRAME_MATCH = 1.0        # how far a door's frame stands from its leaf (units): they stand at one place
# what an assembly's core is, for the warning of a core edited in part (assembly_core; only a car's or van's has two
# pieces)
CORE_WORDS = {'car': "a car's body and its glass", 'van': "a van's cab and its glass"}
PART_AT = 8.0            # how far a car's part its glass names stands from the body (units; Police Station's light bars: 2)
INSTANCE_MATCH = 1.0     # how far apart two parts' moves may be and still be one copy of an assembly (units)
# The game counts every collectible in the level's actor list at the end of a mission as loot, an intact one as its
# item and a damaged or destroyed one as the damaged item (XGBattle.CollectLoot, the native CollectCollectibles). The
# Build's copy is a collectible in that list; a piece it hides is taken out of the list.
COLLECTIBLE = 'XComCollectible'
LOOT_NOTES = {
    'add': '%s copies a collectible: the copy counts as mission loot too, as the original does',
    'move': '%s is a collectible (mission loot): moved, it still counts once',
    'delete': '%s is a collectible (mission loot): deleted, it no longer counts',
}
NAME_BASE = 900
# UDK's Save As stops at a warning for package names over 30 characters (findings register T-09).
NAME_LIMIT = 30
# the names Windows keeps for devices (CON, NUL, COM1...): no file can have one, with any extension
DEVICE_NAMES = {'CON', 'PRN', 'AUX', 'NUL', *('COM%d' % i for i in range(1, 10)), *('LPT%d' % i for i in range(1, 10))}
# The landing zone's pieces (F-45): LWR's landing-zone mutator (XComLZMutator.RespawnLZObjects) spawns the landing zone
# with the map's own pieces of these prefabs as templates (the dropship's soldier-spawn markers, the grounded Skyranger),
# so a moved or deleted one (hidden in the variant) breaks the landing. They are gameplay pieces, not scenery: they can
# be copied, never moved or deleted, and the editor's floor brush leaves them alone (private/plans/done/floor-brush-plan.md,
# 3.4 and 4.4). Told by archetype, the prefab the piece was placed from.
LANDING_PREFIXES = ('dgn_dropshipsoldierspawn.', 'veh_lv1skyranger_mod.prefabs.')


def blast_words(n):
    """'its blast (Break in its panel) knocks out' or 'its N blasts (...) knock out', for the notes on broken pieces
    (custom geometry editing plan, E5 and E6)."""
    return ('its blast (Break in its panel) knocks out' if n == 1
            else 'its %d blasts (Break in its panel) knock out' % n)


def battle_words(keeps, further, durability=None):
    """What a broken piece does in battle, for its note: a piece the game keeps whole (`keepsPieces`, the export's:
    most roofs and floors) stays whole, its hole cut into a copy of its mesh (F-139), unless its `breaksFurther` asks
    it to break further (F-138); any other breaks further, as the game's walls do."""
    if durability == 'indestructible':
        return '. The remaining fragments are indestructible'
    if durability is not None:
        return '. Each remaining fragment has %d health' % durability
    if keeps and further:
        return "; it breaks further in battle (Breaks further in battle), which the game's own roofs and floors don't"
    if keeps:
        return ("; it stays whole in battle, as the game keeps its roofs and floors: the Build cuts the hole into a copy "
                "of its mesh (Breaks further in battle lets it break)")
    return ''


def slab_battle_words(breaks, durability=None):
    """What a made floor or roof does in battle, for its note (the holding floors plan, B5): it holds, blasts passing
    it by, unless its `breaksInBattle` lets them break it."""
    if durability == 'indestructible':
        return 'it is indestructible in battle'
    if durability is not None:
        return 'each fragment has %d health in battle' % durability
    if breaks:
        return ('blasts break it in battle (Breaks in battle): it breaks in parts, the tiles over its broken parts '
                'open, and a break passes to the fracturing pieces it touches and from them to it')
    return 'it holds in battle: no blast breaks it (Breaks in battle in its panel lets them)'


def made_broken_words(breaks):
    """battle_words for a made floor or roof built broken: one that holds keeps its hole as built, cut into its mesh;
    one that breaks in battle breaks further there."""
    if breaks:
        return '; it breaks further in battle (Breaks in battle)'
    return '; the rest of it holds in battle: the Build cuts the hole into its mesh'


def is_landing(obj):
    """Whether an export's piece is one of the map's landing-zone pieces (LANDING_PREFIXES, by its archetype)."""
    return str(obj.get('archetype') or '').casefold().startswith(LANDING_PREFIXES)


def landing_actors(scene):
    """The actors (paths) of the map's own landing-zone pieces: its base level's pieces is_landing tells."""
    return sorted({o['actor'] for o in scene.get('objects') or [] if o.get('layer') == 'base' and is_landing(o)})


def is_identity(m):
    return all(abs(m[i][j] - IDENTITY[i][j]) < 1e-6 for i in range(4) for j in range(4))


# ---------------------------------------------------------------- the pose rule (plan section 3.2)
def grid_move(src_location, src_rotation, location, rotation, origin, size=None):
    """How a pose moves its original: dict(turns, translation, valid, why). The move takes a point x of the original to
    R(x) + translation, R the nearest whole number of quarter turns of yaw (`turns`, 0 to 3). It is valid (`why`
    empty) when pitch and roll are unchanged, the yaw changes by whole quarter turns, Z by whole storeys, and in X and Y
    the move maps the tile grid (corner `origin`) onto itself: a whole-tile move combined with a quarter turn about a
    tile corner. Everything the map saves per tile then maps exactly.

    With a size (size_of's: none, or not 1 each way) the move is the full one, M = A(pose) · K · A(source)⁻¹, x going
    to L(x) + translation: valid when the size is a mirror (each factor 1 or -1) and L keeps up up and maps the tile
    grid onto itself (quarter turns and mirrors across tile lines or tile middles), Z by whole storeys. `why` says 'its
    size' for any other size, 'upside down' for a mirror across a level plane. `turns` is then the yaw's, for the
    record only."""
    if size is not None:
        return sized_grid_move(src_location, src_rotation, location, rotation, origin, size)
    dyaw = rotation[1] - src_rotation[1]
    turns = game_round(dyaw / QUARTER)
    why = []
    if abs(rotation[0] - src_rotation[0]) > POSE_SLACK or abs(rotation[2] - src_rotation[2]) > POSE_SLACK:
        why.append('pitch or roll')
    if abs(dyaw - turns * QUARTER) > POSE_SLACK:
        why.append('quarter turns')
    r, o = turned(src_location, turns), turned(origin, turns)
    t = [location[0] - r[0], location[1] - r[1], location[2] - src_location[2]]
    if any(abs(v - game_round(v)) * TILE > POSE_SLACK for v in ((o[0] + t[0] - origin[0]) / TILE, (o[1] + t[1] - origin[1]) / TILE)):
        why.append('whole tiles')
    if abs(t[2] / STOREY - game_round(t[2] / STOREY)) * STOREY > POSE_SLACK:
        why.append('whole storeys')
    return dict(turns=turns % 4, translation=t, valid=not why, why=why)


def nearest_grid_pose(src_location, src_rotation, location, rotation, origin, size=None):
    """The valid pose (grid_move) nearest a proposed one, as (location, rotation): the nearest quarter turn, the
    nearest storey, and in X and Y the nearest of the places c + 96·(i, j), c = o − R(o − L0). The editor's recipe snap
    is the same function. With a mirror (`size` each way 1 or -1) the yaw that makes the move's turn whole and the
    place that puts the grid's corner on a corner; with another size, or a mirror across a level plane, None: no pose
    puts it on the grid."""
    if size is not None:
        return sized_nearest_pose(src_location, src_rotation, location, rotation, origin, size)
    turns = game_round((rotation[1] - src_rotation[1]) / QUARTER)
    ro = turned((origin[0] - src_location[0], origin[1] - src_location[1]), turns)
    c = (origin[0] - ro[0], origin[1] - ro[1])
    xy = [c[k] + TILE * game_round((location[k] - c[k]) / TILE) for k in range(2)]
    z = src_location[2] + STOREY * game_round((location[2] - src_location[2]) / STOREY)
    return ([tidy(xy[0]), tidy(xy[1]), tidy(z)],
            [int(src_rotation[0]), int(src_rotation[1]) + turns * QUARTER, int(src_rotation[2])])


# The game's tile rebuild (research/native/cover-build.md, as cover.js coverTiles has it): a tile is filled, with
# nowhere to stand, when a piece reaches at least 4 units into its middle (40 across, 28 in from its edge), so 32 units
# in; a tile finds cover with sweeps from its middle, 44 to 60 over its floor, that meet a piece within 88 of the middle.
# A face that ends more than 32 and less than 56 units into a tile therefore fills that tile and is too far from the next
# tile's middle to give it cover: a gap in the cover all along that side, whatever the piece's width (EXP-117: the 1.5
# pod and dumpster, 40 and 51 in; EXP-118: a wall 80 thick across a tile line, 42 and 38 in; a wall 30 in left its tile
# standing with high cover).
COVER_GAP = (32.0, 56.0)
COVER_SWEEP = (44.0, 60.0)


def cover_gaps(box, origin, floor=0.0):
    """The faces of a world box [x0, x1, y0, y1, z0, z1] that end in the cover gap (COVER_GAP) of the tile grid with
    corner `origin` (x, y) and levels from `floor`: [(side, units into the tile)], side '-X', '+X', '-Y' or '+Y'. None
    where the box misses the height cover is looked for at over the level it stands on, or is thinner than the 4 units
    a tile is filled by."""
    base = floor + STOREY * game_round((box[4] - floor) / STOREY)
    if box[4] > base + COVER_SWEEP[0] or box[5] < base + COVER_SWEEP[1]:
        return []
    out = []
    for k, axis in enumerate('XY'):
        lo, hi = box[2 * k], box[2 * k + 1]
        if hi - lo < 4:
            continue
        for side, d in (('-' + axis, TILE - (lo - origin[k]) % TILE), ('+' + axis, (hi - origin[k]) % TILE)):
            if COVER_GAP[0] + 0.5 < d < COVER_GAP[1] - 0.5:
                out.append((side, round(d)))
    return out


def is_mirror(size):
    """Whether a size (size_of's) only mirrors: each factor 1 or -1."""
    return all(abs(abs(k) - 1) <= 1e-6 for k in size)


def move_parts(src_location, src_rotation, location, rotation, size):
    """The full move's linear part (3 × 3) and translation."""
    m = full_move(src_location, src_rotation, location, rotation, size)
    return [row[:3] for row in m[:3]], [m[i][3] for i in range(3)]


def on_grid(linear, translation, origin):
    """What keeps a move (linear part, translation) from mapping the tile grid (corner `origin`) onto itself: [] when
    it does, else 'quarter turns' (its turn is no whole quarter turn about the vertical, with up kept up) and the
    first of 'whole tiles' and 'whole storeys' it misses."""
    why = []
    rows = [[abs(v) for v in row] for row in linear]
    if (abs(linear[2][2] - 1) > 1e-3 or rows[2][0] > 1e-3 or rows[2][1] > 1e-3 or rows[0][2] > 1e-3 or rows[1][2] > 1e-3
            or any(min(abs(v), abs(v - 1)) > 1e-3 for row in rows[:2] for v in row[:2])):
        return ['quarter turns']
    corner = [sum(linear[k][j] * [origin[0], origin[1], 0.0][j] for j in range(3)) + translation[k] for k in range(2)]
    if any(abs(v - game_round(v)) * TILE > POSE_SLACK for v in ((corner[k] - origin[k]) / TILE for k in range(2))):
        why.append('whole tiles')
    if abs(translation[2] / STOREY - game_round(translation[2] / STOREY)) * STOREY > POSE_SLACK:
        why.append('whole storeys')
    return why


def sized_grid_move(src_location, src_rotation, location, rotation, origin, size):
    """grid_move with a size."""
    turns = game_round((rotation[1] - src_rotation[1]) / QUARTER)
    linear, t = move_parts(src_location, src_rotation, location, rotation, size)
    if not is_mirror(size):
        why = ['its size']
    elif linear[2][2] < -1 + 1e-3:
        why = ['upside down']
    else:
        why = on_grid(linear, t, origin)
        if why[:1] == ['quarter turns'] and (abs(rotation[0] - src_rotation[0]) > POSE_SLACK
                                             or abs(rotation[2] - src_rotation[2]) > POSE_SLACK):
            why = ['pitch or roll']
    return dict(turns=turns % 4, translation=t, valid=not why, why=why)


def sized_nearest_pose(src_location, src_rotation, location, rotation, origin, size):
    """nearest_grid_pose with a size."""
    if not is_mirror(size) or sized_grid_move(src_location, src_rotation, location, rotation, origin, size)['why'][:1] in (
            ['upside down'], ['pitch or roll']):
        return None
    # the yaw that makes the move's turn whole: its turn about the vertical (a turn or a turn and a mirror) moves with
    # the yaw one for one
    linear, _ = move_parts(src_location, src_rotation, location, rotation, size)
    angle = math.atan2(linear[1][0], linear[0][0]) * 65536 / math.tau
    yaw = int(rotation[1]) + game_round((QUARTER * game_round(angle / QUARTER) - angle))
    rot = [int(rotation[0]), yaw, int(rotation[2])]
    linear, t = move_parts(src_location, src_rotation, location, rot, size)
    corner = [sum(linear[k][j] * [origin[0], origin[1], 0.0][j] for j in range(3)) + t[k] for k in range(2)]
    xy = [location[k] + origin[k] + TILE * game_round((corner[k] - origin[k]) / TILE) - corner[k] for k in range(2)]
    z = location[2] - t[2] + STOREY * game_round(t[2] / STOREY)
    return [tidy(xy[0]), tidy(xy[1]), tidy(z)], rot


def same_moves(moves, slack=INSTANCE_MATCH):
    """Whether moves (full_move's) are one: the same linear part (a turn within about ten rotation units, with any size)
    and translations within `slack`."""
    return all(all(abs(m[i][j] - moves[0][i][j]) < 1e-3 for i in range(3) for j in range(3))
               and all(abs(m[i][3] - moves[0][i][3]) <= slack for i in range(3)) for m in moves[1:])


# ---------------------------------------------------------------- assemblies (plan section 3.3)
def assembly_core(assembly, partner_of):
    """An assembly's core (the broken props and car parts plan, S22): the members that always go together, sorted. A
    car's or van's is each body and the glass it names (its HidingPartner, `partner_of(member)`), a door's its leaves,
    a ladder itself. Every other member is a part (a car's door or light bar, a flat-bed's side cover, a van's walls,
    base and roof, a door's frame): the page's Linked pieces switch takes it along or leaves it, and the compiler
    builds it with its core when the same edit moves or deletes them, else as a piece of its own."""
    members = set(assembly['members'])
    core = set()
    if assembly['family'] in ('car', 'van'):
        for m in members:
            if partner_of(m) in members:
                core |= {m, partner_of(m)}
    elif assembly.get('leaves'):
        core = set(assembly['leaves']) & members
    return sorted(core | {assembly['pivot']})


def assemblies(scene, package):
    """The map's assemblies: {actor path: assembly}, each a dict of family, members (actor paths, sorted), pivot (the
    piece that names it: a car's body, a door's leaf, the ladder), leaves (a door's leaves) and core (assembly_core:
    a car's body and glass, a door's leaf, the ladder). Pieces of the base level
    of `package` are joined by their prefab instance, their partner (a car's body names its glass), a car's parts
    (an XComDestructibleActor standing at the body's place, within PART_AT, that the glass's fragment columns break:
    export 16's `breaks`; Police Station's standalone light bars, which no prefab places) and a door's leaf to its
    frame: the XComDestructibleActor standing at the leaf's place whose mesh is named after the leaf's plus `_Frame`
    (they reference each other nowhere). A group with a door leaf is a door ('frameless-door' with no frame),
    one with a partner a car ('van' when most of the pieces a building's floors list are its own). A ladder is an
    assembly of its own unless it is in one of those. Other groups (a pool table's prefab) are no assembly: their pieces
    build one by one."""
    objs = {}
    for o in scene.get('objects', []):
        if o.get('sourcePackage') == package and o.get('layer') == 'base':
            objs.setdefault(o['actor'], o)
    parent = {a: a for a in objs}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def join(a, b):
        parent[find(a)] = find(b)

    prefabs = {}
    for a, o in sorted(objs.items()):
        if o.get('prefab'):
            prefabs.setdefault(o['prefab'], []).append(a)
        if o.get('partner') in objs:
            join(a, o['partner'])
            for n in objs[o['partner']].get('breaks') or []:
                part = objs.get(n)
                if (n != a and part and part['actorClass'] == 'XComDestructibleActor'
                        and all(abs(x - y) <= PART_AT for x, y in zip(part['location'], o['location']))):
                    join(n, a)
    for members in prefabs.values():
        for m in members[1:]:
            join(members[0], m)
    meshes = scene.get('meshes') or {}
    mesh_name = lambda o: short((meshes.get(o.get('mesh')) or {}).get('name') or '')
    frames = {}
    for a, o in sorted(objs.items()):
        if o['actorClass'] == 'XComDestructibleActor' and mesh_name(o).endswith('_Frame'):
            frames.setdefault(mesh_name(o)[:-len('_Frame')], []).append(a)
    for a, o in sorted(objs.items()):
        if o['actorClass'] == 'XComInteractiveLevelActor':
            for f in frames.get(mesh_name(o), []):
                if all(abs(p - q) <= FRAME_MATCH for p, q in zip(objs[f]['location'], o['location'])):
                    join(a, f)
    groups = {}
    for a in sorted(objs):
        groups.setdefault(find(a), []).append(a)
    owned = [{m['actor'] for f in b.get('floors') or [] for m in f.get('members') or []} for b in scene.get('buildings') or []]
    out = {}
    for members in groups.values():
        leaves = [a for a in members if objs[a]['actorClass'] == 'XComInteractiveLevelActor']
        bodies = [a for a in members if objs[a].get('partner') in objs]
        if leaves:
            frameless = not any(objs[a]['actorClass'] == 'XComDestructibleActor' for a in members)
            entry = dict(family='frameless-door' if frameless else 'door', members=members, pivot=leaves[0], leaves=leaves)
        elif bodies:
            van = any(piece_flags.van_building(m, members) for m in owned)
            entry = dict(family='van' if van else 'car', members=members, pivot=bodies[0], leaves=[])
        else:
            for a in members:
                if objs[a]['actorClass'] == 'XComLadder':
                    out[a] = dict(family='ladder', members=[a], pivot=a, leaves=[], core=[a])
            continue
        entry['core'] = assembly_core(entry, lambda m: objs[m].get('partner'))
        for a in members:
            out[a] = entry
    return out


def van_buildings(scene, package=None):
    """The ids of the export's buildings that are vans' own (assemblies' rule: most of the pieces its floors list are
    one van's), which go with the van when it is moved or deleted and are never edited on their own."""
    package = package or scene.get('name')
    vans = {}
    for assembly in assemblies(scene, package).values():
        if assembly['family'] == 'van':
            vans[assembly['pivot']] = set(assembly['members'])
    out = set()
    for b in scene.get('buildings') or []:
        owned = {m['actor'] for f in b.get('floors') or [] for m in f.get('members') or []}
        if any(piece_flags.van_building(owned, members) for members in vans.values()):
            out.add(b['id'])
    return out


def light_metadata_problem(scene):
    """Why an export can't build a project's edits (plan 4.1), or None: older than export 18, without its light
    metadata, or without the area-light matcher's associations."""
    version = scene.get('exporterVersion') or 0
    how = ('re-export it (the map browser\'s Prepare, or python tools/viewer/viewer.py export '
           '"<game>/XEW/XComGame/CookedPCConsole/%s.upk" --scope map) and restart the editor' % scene.get('name'))
    if version < EXPORT_MINIMUM:
        return 'the export of %s is version %s, older than export %d, which has the light data edits need: %s' % (
            scene.get('name'), version, EXPORT_MINIMUM, how)
    meta = scene.get('lightMetadata')
    if not isinstance(meta, dict) or (meta.get('version') or 0) < LIGHT_METADATA:
        return 'the export of %s has no light metadata: %s' % (scene.get('name'), how)
    if not meta.get('areaMatcher'):
        # (review finding 31: the matcher is missing from the exporter itself, so exporting again alone gives the same)
        why = next((d.get('message') for d in scene.get('diagnostics') or ()
                    if isinstance(d, dict) and d.get('source') == 'area lights'), None)
        return ('the export of %s has no area-light associations (which glowing piece made each generated light): %s. '
                'Exporting it again gives the same until the editor\'s Python packages are mended (install the editor '
                'again); then %s' % (scene.get('name'), why or 'the area-light matcher could not be loaded when it was '
                                     'made', how))
    return None


# an error's `record` when it is one piece's: that piece is left out, the build goes on (Compiler.error); the
# project's sky (`sun.dome`, light_edits.dome_mark) is one piece's too
PIECE_RECORD = re.compile(r'^((overrides|added)\[\d+\]|sun\.dome)$')


class Compiler:
    def __init__(self, doc, scene, enable=(), library=None, foreign=(), assets=None, materials=None):
        """`enable`: families built although FAMILIES doesn't build them yet (an experiment's build of a family before
        it is switched on). `library`: where a piece of another map is looked up (Library; None: such a piece is an
        error). `foreign`: families whose pieces from other maps build although FOREIGN_FAMILIES doesn't list them
        yet. `assets`: the build's captured assets (tools/viewer/asset_pins.py Pins), which its placed models are made
        from; None, every placed model is left out saying so. `materials`: the build's capture of the game materials
        its made pieces name on their zones (tools/bake/material_source.py capture); None, taken from the library's
        cache and install when there is a library (zone_edits.py)."""
        self.doc, self.scene = doc, scene
        self.enable = set(enable)
        self.library, self.foreign = library, set(foreign)
        self.donors = {}            # (package folded, actor path) -> the copy's donor {package, sha256}
        self.donor_area_lights = {}
        self.donor_report = {}      # package -> dict(package, sha256, pieces)
        unknown = self.enable - set(FAMILIES)
        if unknown:
            raise ValueError('no families %s (they are %s)' % (sorted(unknown), ', '.join(FAMILIES)))
        self.errors, self.warnings, self.notes, self.entities = [], [], [], []
        # the pieces left out of the build (plan "sturdier prefabs", R4): an error that names one piece's record
        # (an override or an added piece) leaves that piece out and the build goes on; `errors` are the document's
        self.left_out = []
        self.copies, self.hides = [], []
        self.moved_from = {}        # a moved piece's copy (its label) -> its box where the map has it
        self.full_tiles = None      # the map's fully occupied tiles (index_export; F-71)
        self.pending_listed = {}    # added pieces asked to be listed with their floor: {label: where}, taken as each copy is made
        self.kismet_cuts = []       # the deleted pieces the map's Kismet names, which it lets go of (kismet_named)
        # walls, floors, roofs and ground shapes made from numbers (custom geometry plan): the made copies add records
        # for the family's checks, and the blasts of each cut piece's whole: their own module (review finding 23)
        self.made_edits = MadeEdits(self)
        # placed models of the user's assets (the asset library plan, 7.1): their own module
        self.model_edits = ModelEdits(self, assets)
        # game materials named on the made pieces' zones (the asset library plan, 11.1): their own module
        self.zone_edits = ZoneEdits(self, materials)
        self.blast_edits = []       # the map's own pieces broken where they stand: [dict(name, target, blasts)] (E6)
        # the user's groups that break together: the break group of each copy, of each of the map's own pieces left
        # in place and of each made wall, and the report's groups: their own module (review finding 23)
        self.group_edits = GroupEdits(self)
        self.moves = []          # each assembly's copy: id, family, members (labels), turns, translation
        # light edits (plan 9.5): the spec's `lights` object, what each piece edit does to the area lights, and the
        # group member keys of the lights the project adds: their own module (review finding 23)
        self.light_edits = LightEdits(self)
        self.covers = []         # cover blocks: the spec's `covers` object (cover_add)
        # the floors: the cursor's, the floor the copies give, the moved and copied ladders whose climb is still to
        # be checked, the building floor a copy stands in and the map's floor tiles still there: their own module
        # (review finding 23)
        self.floor_edits = FloorEdits(self)
        # invisible ladders: the spec's `ladders` object, their climbs checked with the ladder copies': their own module
        self.ladder_edits = LadderEdits(self)
        self.cover_members = set()   # their group member keys ('added|' and the output name)
        self.cover_by_member = {}    # member key -> its block in self.covers
        # effects, sounds and lens flares (the effects and sounds plan, Part C): the spec's `effects`, `sounds` and
        # `flares` objects, the group member keys of the ones the project adds, and the effects a record of the
        # project's own takes from the piece that carries them: their own module (review finding 23)
        self.effect_edits = EffectEdits(self)
        # the base map's spawn points moved, given values, copied and deleted (the editor spawns plan, SP6 and SP7):
        # their own module (review finding 23)
        self.spawn_edits = SpawnEdits(self)
        # buildings made from nothing and the map's own changed or deleted (the spec's `buildings` and `buildingEdits`
        # objects), with the sources of the copies whose floors they read: their own module (review finding 23)
        self.building_edits = BuildingEdits(self)
        self.untried_foreign = {}    # (package folded, actor path) of the pieces of other maps built untried
        # pieces' flags (piece flags plan): the map's own pieces whose flags change where they stand (the spec's
        # `pieceFlags` object), the actors whose floor such an edit takes away or gives, and the report's counts:
        # their own module (review finding 23)
        self.flag_edits = FlagEdits(self)
        # props built already broken (the broken props plan, S21): the map's own pieces built in a state where they
        # stand (the spec's `pieceStates` object), a copy's state on the copy: their own module
        self.state_edits = StateEdits(self)
        # the diagonal cover the project marks (schema 7): the spec's `diagonalCover`, its own module
        self.diagonal_edits = DiagonalEdits(self)
        # the map's fog and post-process settings the project changes (game-likeness plan, C5): the spec's `atmosphere`
        self.atmosphere_edits = AtmosphereEdits(self)
        self.skyranger_edits = SkyrangerEdits(self)
        # what run()'s stages work out, in its order (review finding 23): check_document the map's package (it keeps
        # this value when the stage doesn't run: a document that stops earlier). The map grid, the clear, the drop-in
        # rule, the landing zones and the missions: their own module, which keeps what its stages work out
        self.package = ''
        self.mission_edits = MissionEdits(self)
        self.stream_edits = StreamEdits(self)
        # Long War's patch levels the project switches off, and their parts it moves, deletes and sizes (schema 19)
        self.patch_edits = PatchEdits(self)

    # ---------------------------------------------------------------- diagnostics
    def error(self, code, message, **where):
        row = dict(code=code, message=message, **where)
        (self.left_out if PIECE_RECORD.match(str(where.get('record') or '')) else self.errors).append(row)

    def leave_out(self, code, message, **where):
        """A part of the document this compiler can't read or build (a binding, a group, a building, the map size, the
        spawn rule, the cleared mark, a landing zone, the missions list or an entry of it): left out with a row that
        says what the Build does instead, and the rest of the project builds. Only what leaves nothing to build from
        is an error (error(): the schema, the source, the names, an export without the data the Build needs)."""
        self.left_out.append(dict(code=code, message=message, **where))

    def warn(self, code, message, **where):
        """Something that can cause a problem in the game: a piece that can't be walked on, climbed or hidden as it
        should, a landing on nothing, a mission script acting on the wrong actor. Never that a thing is untried (16 November
        2026: what ships is usable)."""
        self.warnings.append(dict(code=code, message=message, **where))

    def note(self, code, message, **where):
        """Something the report keeps that can cause no problem in the game (14 November 2026: warnings only
        for what can): how a piece looks (its light, its tint), loot counts, a field ignored, an edit that changes
        nothing. The report's `notes`; the editor shows only the warnings."""
        self.notes.append(dict(code=code, message=message, **where))

    def loot(self, src, name, kind, where):
        """Warns when an edit touches a collectible: what happens to its loot (LOOT_NOTES)."""
        if src['actorClass'] == COLLECTIBLE:
            self.note('collectible', LOOT_NOTES[kind] % name, **where)

    # ---------------------------------------------------------------- the source
    def check_document(self):
        d = self.doc
        self.map = None
        if d.get('schema') != SCHEMA or d.get('schemaVersion') not in READ_VERSIONS:
            self.error('schema', 'not a project of schema %s version %s (it says %r version %r)'
                       % (SCHEMA, ' or '.join(map(str, READ_VERSIONS)), d.get('schema'), d.get('schemaVersion')))
            return False
        import projects
        try:
            projects.check_paint(d, 'added', 25)
            if 'starterSurface' in d:
                import starter_surface
                self.starter_layout = starter_surface.layout(d, self.scene)
                if self.starter_layout['skipped']:
                    self.warn('starter-inactive', 'Paint stays inactive on %d starter blocks. %s' % (
                        len(self.starter_layout['skipped']), self.starter_layout['skipped'][0]['reason']))
        except ValueError as error:
            self.error('starter-surface', str(error))
            return False
        except projects.ProjectError as error:
            self.error('surface-paint', str(error))
            return False
        if issue := projects.rain_problem(d):
            self.error('rain', issue)
        if not projects.valid_cleanup(d.get('exaltCleanup')):
            self.error('exalt-cleanup', 'Invalid EXALT cleanup mode or actor choices.')
        if d.get('mode') != 'edit':
            self.error('mode', 'only edit projects build (mode %r)' % d.get('mode'))
        src, out = d.get('source') or {}, d.get('output') or {}
        self.map = src.get('map')
        if not isinstance(self.map, str) or not ACTOR_NAME.match(self.map):
            self.error('source', 'the project names no source map')
            self.map = None
            return False
        have = (self.scene.get('source') or {}).get('sha256')
        if src.get('sha256') != have:
            self.error('source-mismatch', 'the export is of another %s package (SHA-256 %s, the project was made on %s); '
                       'rebind the project before building' % (self.map, have, src.get('sha256')))
            return False
        # A map's package and its records can name it in two cases (CsmallScout_Farm.upk, Name="CSmallScout_Farm"):
        # the project takes the record's (the map browser's id), the export and its pieces the package's.
        if str(self.scene.get('name') or '').casefold() != self.map.casefold():
            self.error('source-mismatch', 'the export is of %s, not %s' % (self.scene.get('name'), self.map))
            return False
        self.package = self.scene['name']
        # names of any length up to UDK's limit (a new project's map name keeps to 24, so that its patch fits: the
        # Save dialog's allocation, tools/viewer/outputnames.py; a project from before 16 November may have up to 30)
        for key in ('shipAs', 'patch'):
            if not isinstance(out.get(key), str) or not re.match(r'^[A-Za-z][A-Za-z0-9_]*$', out[key]):
                self.error('output', 'output.%s must be a package name (letters, digits and _, starting with a letter)' % key)
            elif len(out[key]) > NAME_LIMIT:
                self.error('output', 'output.%s %s is longer than %d characters, which UDK cannot save; '
                           'save the project as a new one to get shorter names' % (key, out[key], NAME_LIMIT))
            elif out[key].upper() in DEVICE_NAMES:
                self.error('output', 'output.%s %s is a name Windows keeps for a device; save the project as a new '
                           'one under another name' % (key, out[key]))
        if self.errors:
            return False
        names = [out['shipAs'].lower(), out['patch'].lower(), self.map.lower()]
        if len(set(names)) < 3:
            self.error('output', 'the variant, its patch and the base map need three different names')
            return False
        self.out = out
        return True

    def index_export(self):
        self.actors = {}
        for obj in self.scene.get('objects', []):
            key = (obj.get('sourcePackage'), obj.get('layer'), obj.get('actor'))
            self.actors.setdefault(key, []).append(obj)
        grid = self.scene.get('tileGrid') or {}
        o = grid.get('origin') or [0, 0, 0]
        self.origin = [game_round(o[0]), game_round(o[1])]
        self.grid_origin = [float(o[0]), float(o[1])] if grid.get('origin') else None
        self.grid_floor = float(o[2]) if len(o) > 2 else 0.0
        self.assemblies = assemblies(self.scene, self.package)
        # ladders (plan section 5): the original floor tiles their ends are checked against, and the streamed patches'
        # hidden ladders that stand in for the map's own (ladders.helpers), hidden with them (stream copies, G6)
        self.floors = ladders.floor_tiles(self.scene)
        # the map's fully occupied tiles (export 51's tactical.fullTiles; None before): no floor under them (F-71)
        self.full_tiles = ladders.full_tiles(self.scene)
        # the building floors' volume boxes (export 15; None before): the floor a copy stands in (floor_note)
        self.floor_boxes = None
        if (self.scene.get('exporterVersion') or 0) >= 15:
            self.floor_boxes = [(b['name'], f.get('index', k), f.get('boxes') or []) for b in self.scene.get('buildings') or []
                                for k, f in enumerate(b.get('floors') or [])]
        self.ladder_helpers = ladders.helpers(self.scene)
        # Long War's hidden cover blocks standing in the map's pieces (cover_helpers.blocks, KB-39), hidden with them
        # (hide_cover_helpers), and the map's own pieces the project deletes or moves ({actor: 'deleted' or 'moved'})
        self.cover_blocks = cover_helpers.blocks(self.scene)
        self.originals_gone = {}
        self.stream_hides = {}
        # a mission's objects moved in their stream (mission types plan, Part E): {stream: [{actor, location, rotation,
        # old, kind, group}]}, moved in place in the variant's copy of the stream (tools/bake/stream_copy.py --moves)
        self.stream_moves = {}
        # the map's lights by the key pieces use (plan 4.2), and the scene's objects by id (area-light owners)
        self.lights = {}
        for light in self.scene.get('lights') or []:
            self.lights.setdefault((light.get('sourcePackage'), light.get('layer'), light.get('actor')), light)
        self.by_id = {o.get('id'): o for o in self.scene.get('objects') or []}
        # the map's effects, sounds and lens flares by the key pieces use (export 28), the streams' too (view only)
        self.effect_actors = {}
        for kind, key in (('effect', 'effects'), ('sound', 'sounds'), ('flare', 'flares')):
            layers = [self.scene.get(key) or []] + [(s or {}).get(key) or [] for s in (self.scene.get('streams') or {}).values()]
            for rec in (r for layer in layers for r in layer):
                self.effect_actors.setdefault((rec.get('sourcePackage'), rec.get('layer'), rec.get('actor')), dict(rec, kind=kind))
        # the base map's spawn points by actor path (export 33's `spawns`)
        self.spawn_edits.index(self.scene)
        self.building_names = {b.get('id'): b.get('name') for b in self.scene.get('buildings') or []}
        # the map's meshes, and those of the pieces of other maps as they are looked up (foreign_piece)
        self.meshes = dict(self.scene.get('meshes') or {})
        # the assemblies of other maps' pieces: (package, actor) -> assembly, one dict for all its parts
        self.foreign_assemblies = {}

    # ---------------------------------------------------------------- families
    def builds(self, family):
        return FAMILIES[family]['builds'] or family in self.enable

    def family_of(self, actor, parts):
        """(family, assembly or None) of a base-map actor."""
        a = self.assemblies.get(actor)
        if a:
            return a['family'], a
        if parts[0].get('partner'):      # naming a partner the export lacks: a car all the same
            return 'car', None
        return CLASS_FAMILY.get(parts[0]['actorClass'], 'other'), None

    def untried(self, code=None, message=None, **where):
        """The extra a copy carries when the Build has not made its kind before (14 November 2026: build,
        don't leave out). It is built as any copy; if making it fails, the Build leaves these copies out and builds
        the rest (build.py drop_untried). A warning goes with it only for what can go wrong in the game (`message`):
        never one that says it is untried (16 November 2026: what ships is usable)."""
        if message:
            self.warn(code, message, **where)
        return dict(untried=True)

    def class_untried(self, actor, parts, where):
        """The extra for a move or a copy of a class with no family of its own, or None (with an error) for one that
        is no piece at all: a volume. A map's level volume draws some of its meshes and holds its tile data; a copy
        of it would be a second level volume, and its hide would take the map's own out."""
        if self.not_a_piece(actor, parts, where, 'moved or copied'):
            return None
        return self.untried()

    def not_a_piece(self, actor, parts, where, what):
        """True (with the error that leaves the record out) for a mesh of a volume, which is no piece: it is never
        `what` (moved or copied; deleted, which would hide the map's level volume and its tile data with it)."""
        cls = parts[0]['actorClass']
        if not cls.endswith('Volume'):
            return False
        self.error('not-a-piece', '%s is a mesh of the map\'s %s, which is no piece: a volume is not %s (the level '
                   'volume holds the map\'s tile data)' % (short(actor), cls, what), actorClass=cls, **where)
        return True

    def refuse(self, family, actor, parts, where, assembly=None):
        """The error for a piece (or an assembly) of a family that isn't built yet."""
        m = FAMILIES[family]['milestone']
        if family == 'car' and not assembly:
            text = '%s names %s as its partner (a car\'s body and its glass), which builds from milestone M%d' % (
                short(actor), short(parts[0]['partner']), m)
        elif assembly:
            others = [short(x) for x in assembly['members'] if x != actor]
            text = '%s is %s%s, which builds from milestone M%d' % (
                short(actor), 'part of ' if others else '', FAMILIES[family]['what'], m)
            if others:
                text += ' (with %s)' % ', '.join(others)
        else:
            cls = parts[0]['actorClass']
            text = '%s is %s %s, which builds from milestone M%d' % (short(actor), 'an' if cls[0] in 'AEIOUX' else 'a', cls, m)
        self.error('milestone', text, milestone=m, family=family, **where)

    def piece(self, target, where, foreign=False, native=False):
        """The export's components of a target {package, level, actor} of the base map, or None (with an error).
        With `foreign` (an added piece's template), a piece of another map's level is taken from the library. With
        `native`, a component offset from its actor is no matter. A delete takes the actor out whole and a durability
        edit always uses the native writer, even for an interactive door."""
        if not isinstance(target, dict) or not all(isinstance(target.get(k), str) for k in ('package', 'level', 'actor')):
            self.error('malformed', 'the record names no {package, level, actor}', **where)
            return None
        if target['package'].casefold() != self.map.casefold() and target['level'] == 'base' and foreign:
            parts = self.foreign_piece(target, where)
            if parts is None:
                return None
        elif target['package'].casefold() != self.map.casefold() or target['level'] != 'base':
            self.error('level', '%s is in %s level %s; M1 builds only the base map\'s own pieces'
                       % (short(target['actor']), target['package'], target['level']), **where)
            return None
        else:
            parts = self.actors.get((target['package'], target['level'], target['actor']))
        if not parts:
            self.error('missing', '%s is not in the export of %s' % (target['actor'], self.map), **where)
            return None
        if not ACTOR_NAME.match(short(target['actor'])):
            self.error('name', '%s is not a name patchtool can give' % target['actor'], **where)
            return None
        for p in parts:
            # a component turned or shifted apart from its actor: a copy made in the map itself is a clone of the
            # actor with its components, so it keeps the offset (plan R2); the patch's copier can't set one
            if (not native and p.get('actorClass') not in NATIVE_CLASSES and not self.is_foreign(target)
                    and not is_identity(p.get('componentTransform') or IDENTITY)):
                self.error('component-offset', '%s has a component offset from its actor, which a copy of %s %s '
                           'doesn\'t take yet' % (p['component'], 'an' if p['actorClass'][0] in 'AEIOUX' else 'a',
                                                  p['actorClass']), **where)
                return None
            if p['mesh'] not in self.meshes:
                self.error('missing', '%s has no mesh in the export' % p['component'], **where)
                return None
        return parts

    def is_foreign(self, target):
        return isinstance(target, dict) and isinstance(target.get('package'), str) \
            and target['package'].casefold() != self.map.casefold()

    def foreign_piece(self, target, where):
        """The components of a piece of another map, from the library's record of it (its meshes join self.meshes),
        or None (with an error). The copy's donor is kept for add()."""
        if self.library is None:
            self.error('no-library', '%s is a piece of %s, and this build has no library of other maps\' pieces'
                       % (short(target['actor']), target['package']), **where)
            return None
        try:
            # (a sky dome, which the library lists no entry for: a test stage's backdrop, or the project's sky)
            sky = (self.doc.get('stage') is not None and self.map in STAGE_MAPS) or self.light_edits.is_dome(target)
            record, entry = self.library.record(target, sky=sky)
        except LibraryError as error:
            self.error(error.code, str(error), **where)
            return None
        # (an entry only the family gate holds back is checked against this build's gate below)
        soft, held = None, False
        if not entry['placeable'] and entry.get('blocked') == 'check' and 'check' in self.foreign:
            pass        # held for a game check only, and this build is that check's
        elif not entry['placeable'] and entry.get('blocked') in FOREIGN_SOFT and entry['blocked'] != 'family':
            # the library's own verdicts (hidden in its map, linked to other pieces, waiting for a game test): a
            # refusal until 14 November 2026, built since; a warning only for what the game shows (FOREIGN_WORDS)
            held = True
            if entry['blocked'] in FOREIGN_WORDS:
                soft = FOREIGN_WORDS[entry['blocked']] % (short(target['actor']), record['source']['package'])
        elif not entry['placeable'] and entry.get('blocked') != 'family':
            self.error('not-placeable', '%s of %s can\'t be placed in another map: %s'
                       % (short(target['actor']), record['source']['package'], entry['reason']), **where)
            return None
        whole = record.get('assembly')
        family = whole['family'] if whole else CLASS_FAMILY.get(entry['actorClass'], 'other')
        if not (FAMILIES[family]['builds']
                and (family in (FOREIGN_ASSEMBLIES if whole else FOREIGN_FAMILIES) or family in self.foreign)):
            held = True         # a kind of piece not brought from another map before
        if held:
            self.untried_foreign[(target['package'].casefold(), target['actor'])] = self.untried(
                'foreign-held', soft, **where)
        self.meshes.update(record['meshes'])
        # where the piece stands on its home map's tile grid, said on this map's: the pose rule (whole tiles, storeys
        # and quarter turns from the original) then reads as for one of the map's own pieces
        parts = record['objects']
        donor_key = target['package'].casefold()
        self.building_edits.donor_buildings[donor_key] = record.get('buildings', [])
        if record.get('grid') and self.grid_origin is not None:
            shift = [float(a) - b for a, b in zip(self.scene['tileGrid']['origin'][:3], record['grid'])]
            parts = [dict(o, floorLocation=o['location'], location=[v + d for v, d in zip(o['location'], shift)]) for o in parts]
        elif FAMILIES[family]['grid']:
            self.error('pose', '%s of %s keeps to the tile grid, and %s has no grid to place it on'
                       % (short(target['actor']), record['source']['package'],
                          self.map if self.grid_origin is None else record['source']['package']), **where)
            return None
        package = record['source']['package']
        self.donors[(target['package'].casefold(), target['actor'])] = dict(package=package,
                                                                             sha256=record['source']['sha256'])
        self.donor_area_lights[donor_key, target['actor']] = (record.get('areaLights') or {}).get(target['actor'], {})
        # an assembly's parts are edited as one, as the map's own are (assembly_added); a ladder is one of its own
        if whole or family == 'ladder':
            a = whole or dict(family='ladder', members=[target['actor']], pivot=target['actor'], leaves=[])
            if not a.get('core'):
                # (a record the library wrote before S22 names no core: worked out from its parts' partners)
                partners = {o['actor']: o.get('partner') for o in record['objects']}
                a = dict(a, core=assembly_core(a, partners.get))
            kept = self.foreign_assemblies.setdefault((package.casefold(), a['pivot']), dict(a))
            self.foreign_assemblies[(target['package'].casefold(), target['actor'])] = kept
        return [o for o in parts if short(o['actor']) == short(target['actor'])]

    # ---------------------------------------------------------------- poses
    def pose(self, rec, where):
        loc, rot = rec.get('location'), rec.get('rotation')
        if not finite(loc, 3) or not finite(rot, 3):
            self.error('malformed', 'the pose needs location [x, y, z] and rotation [pitch, yaw, roll]', **where)
            return None
        whole = [game_round(r) for r in rot]
        if any(abs(v) > 2 ** 31 - 1 for v in whole):
            self.error('malformed', 'the rotation is out of range', **where)
            return None
        return [tidy(v) for v in loc], whole, max(abs(w - r) for w, r in zip(whole, rot))

    def boxes(self, parts, loc, rot, along=None, size=None):
        return union([world_box(p, self.meshes, loc, rot, along, size) for p in parts])

    def cover_gap_warning(self, name, src, copy, size, where):
        """A sized piece that gives cover whose box (its copy's `box`) ends in a tile's cover gap on a side
        (cover_gaps): a warning, said once a piece. A mirror changes no extent; a piece that collides with nothing or
        gives no cover gives none to lose: its Cover after the project's flags edit where it has one (the copy's
        flagPlan, flag_edits.copy_flags, run first), else its own."""
        if size is None or is_mirror(size) or self.grid_origin is None:
            return
        flags = src.get('pieceFlags') or {}
        plan = copy.get('flagPlan')
        cover = plan['after'].get('cover') if plan else (flags.get('roles') or {}).get('cover')
        if not flags.get('collides') or cover != 'on':
            return
        box = copy['box']
        gaps = cover_gaps(box, self.grid_origin, self.grid_floor)
        if gaps:
            self.warn('cover-gap', '%s, sized, ends %s: the game fills that tile, so no one stands there, and the tile '
                      'beyond is too far from it for cover (a tile finds cover within 88 units of its middle). A face '
                      'within 32 units of a tile line, or 56 or more into the tile, keeps cover on that side'
                      % (name, ' and '.join('%d units into the tile past its %s side' % (d, side) for side, d in gaps)),
                      sides=[side for side, _ in gaps], **where)

    def size_checked(self, rec, where, kind=None):
        """Whether a record's `sizeBy` (research/editor-contracts.md section 19) can be read: absent, or three finite
        numbers none of which is zero (error `size` otherwise); `kind`, when given, names what the record is when it
        is of a kind that takes no size (a light, an effect, a sound, a spawn point, a box, a cover block, a piece
        made from numbers: error `size-kind`, as the page's validators refuse it). The record is left out either
        way."""
        if 'sizeBy' not in rec:
            return True
        target = rec.get('target') if isinstance(rec.get('target'), dict) else {}
        name = short(str(rec.get('actor') or target.get('actor') or 'the record'))
        if kind:
            self.error('size-kind', '%s is %s, which keeps its own size: it is never sized by sizeBy (the Mirror '
                       'command mirrors it in its own numbers)' % (name, kind), **where)
            return False
        if not valid_size(rec['sizeBy']):
            self.error('size', '%s: sizeBy must be three finite numbers, none of them zero (%s)'
                       % (name, json.dumps(rec['sizeBy'])[:80]), **where)
            return False
        return True

    # ---------------------------------------------------------------- ladders (plan section 5)
    def hide_helpers(self, actor, where):
        """The streamed patches' hidden ladders that stand in for a map ladder moved or deleted (ladders.helpers): each
        goes into its stream's hides, so the old place doesn't climb. A near one (not at the ladder's own ends) is a
        warning, so a wrong match shows. A helper the project moves or deletes by a record of its own is the project's,
        and one of a level the project switches off goes with its level (the patch levels plan, rule 7): left alone."""
        found = []
        for h in self.ladder_helpers.get(actor) or []:
            own = self.patch_edits.owned_by_project(h['stream'], h['actor'])
            if own or h['stream'] in self.patch_edits.off:
                if own == 'moved':
                    self.note('patch-helper-kept', "%s's helper %s in Long War's %s is moved by the project, so it stays where "
                              "it was put: the map's ladder no longer takes it along" % (
                                  short(actor), short(h['actor']), h['stream']), stream=h['stream'], **where)
                continue
            found.append(h)
        for h in found:
            self.stream_hides.setdefault(h['stream'], set()).add(short(h['actor']))
            if h['match'] == 'near':
                self.warn('ladder-helper', '%s goes with %s\'s helper %s in %s, the hidden ladder %g units from it with other '
                          'ends: check its old place in the game' % (short(actor), short(actor), short(h['actor']),
                          h['stream'], h['distance']), **where)
        return ['%s.%s' % (h['stream'], short(h['actor'])) for h in found]

    def hide_cover_helpers(self):
        """Long War's hidden cover blocks (cover_helpers.blocks; KNOWN-BUGS.md KB-39, F-265) whose every piece the
        project deletes or moves: each goes into its level's stream hides, so its cover goes with its pieces (a note, one
        for the blocks of each set of pieces); its tiles are reworked by its level's own rebuild volumes at the battle's
        start, as they always were. A block only part of whose pieces go stays, its cover with the pieces left (a note
        saying which). A moved piece's block goes too (the plan's D1): the piece gives the cover its own collision
        gives where it stands, as its copies do. Nothing when the records stream none of Long War's patch levels: those
        hides would go with them (spec, drop). A block the project moves or deletes by a record of its own is the
        project's, and one of a level it switches off goes with its level (the patch levels plan, rule 7): left alone,
        a moved one with a note that it stays where it was put."""
        if not self.originals_gone or self.mission_edits.drop_patches:
            return
        blocks = []
        for b in self.cover_blocks:
            own = self.patch_edits.owned_by_project(b['stream'], b['actor'])
            if own or b['stream'] in self.patch_edits.off:
                gone = [a for a in b['pieces'] if a in self.originals_gone]
                if own == 'moved' and gone:
                    self.note('patch-helper-kept', "Long War's hidden cover block %s in %s stands in %s, which %s %s; the "
                              "project moves the block, so it stays where it was put" % (
                                  short(b['actor']), b['stream'], ', '.join(short(a) for a in gone),
                                  'is' if len(gone) == 1 else 'are',
                                  ' or '.join(sorted({self.originals_gone[a] for a in gone}, key=('deleted', 'moved').index))),
                              stream=b['stream'], blocks=[short(b['actor'])])
                continue
            blocks.append(b)
        out, held = cover_helpers.stale(blocks, self.originals_gone)
        done = lambda actors: ' or '.join(sorted({self.originals_gone[a] for a in actors}, key=('deleted', 'moved').index))  # noqa: E731
        joined = lambda names: ', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else names[0]  # noqa: E731
        sets = {}
        for b in out:
            sets.setdefault((b['stream'], tuple(b['pieces'])), []).append(b)
            self.stream_hides.setdefault(b['stream'], set()).add(short(b['actor']))
        for (stream, pieces), found in sorted(sets.items()):
            names = [short(b['actor']) for b in found]
            kinds = sorted({cover_helpers.words(b) for b in found})
            kinds = [kinds[0] + ' each'] if len(kinds) == 1 and len(names) > 1 else kinds
            self.note('cover-helper', "%s %s %s, so Long War's hidden cover block%s %s in %s (%s) go%s with %s: the Build "
                      "takes %s out of the variant's copy of %s" % (
                          joined([short(a) for a in pieces]), 'is' if len(pieces) == 1 else 'are', done(pieces),
                          '' if len(names) == 1 else 's', joined(names), stream, '; '.join(kinds),
                          'es' if len(names) == 1 else '', 'it' if len(pieces) == 1 else 'them',
                          'it' if len(names) == 1 else 'them', stream),
                      stream=stream, blocks=names, pieces=[short(a) for a in pieces])
        stays = {}
        for b, lost, kept in held:
            stays.setdefault((b['stream'], tuple(lost), tuple(kept)), []).append(b)
        for (stream, lost, kept), found in sorted(stays.items()):
            names = [short(b['actor']) for b in found]
            kinds = sorted({cover_helpers.words(b) for b in found})
            self.note('cover-helper', "%s %s %s, but Long War's hidden cover block%s %s in %s (%s) also stand%s in %s, "
                      "which stay%s: the block%s keep%s %s cover there" % (
                          joined([short(a) for a in lost]), 'is' if len(lost) == 1 else 'are', done(lost),
                          '' if len(names) == 1 else 's', joined(names), stream,
                          '; '.join(kinds) + (' each' if len(kinds) == 1 and len(names) > 1 else ''),
                          's' if len(names) == 1 else '',
                          joined([short(a) for a in kept]), 's' if len(kept) == 1 else '', '' if len(names) == 1 else 's',
                          's' if len(names) == 1 else '', 'its' if len(names) == 1 else 'their'),
                      stream=stream, blocks=names, pieces=[short(a) for a in lost], kept=[short(a) for a in kept])

    # ---------------------------------------------------------------- records
    def overrides(self):
        known = {'target', 'location', 'rotation', 'deleted', 'flags', 'blasts', 'breaksFurther', 'hidesWithFloor',
                 'state', 'sizeBy', 'durability'}
        gated = {}      # an assembly's records: id -> (assembly, {actor: (target, record, where, parts)})
        for k, rec in enumerate(self.doc.get('overrides') or []):
            where = dict(record='overrides[%d]' % k)
            if not isinstance(rec, dict):
                self.error('malformed', 'not a record', **where)
                continue
            target = rec.get('target')
            if isinstance(target, dict) and isinstance(target.get('actor'), str):
                where['target'] = target['actor']
            if 'cue' in rec:
                self.mission_edits.cue_override(rec, where)
                continue
            # a part of one of Long War's patch levels (the patch levels plan, Part D): its own family, before the lights'
            # (its working lights are none of the map's: D10); its effects and sounds stay the effects' (view only)
            if self.patch_edits.owns(target) and self.effect_edits.effect_of(target) is None:
                if self.state_edits.durability_valid(rec, where):
                    self.patch_edits.override(target, rec, where)
                continue
            # (a size is a piece's: never a light's, an effect's, a sound's, a spawn point's or a mission object's)
            kind = ('an effect, a sound or a lens flare' if self.effect_edits.effect_of(target) is not None
                    else 'a light' if self.light_edits.light_of(target) is not None
                    else 'a spawn point or a box' if self.spawn_edits.spawn_of(target) is not None
                    else 'a mission object' if isinstance(target, dict) and target.get('level') == 'stream'
                    else 'a light' if 'light' in rec
                    else 'a spawn point or a box' if 'spawn' in rec or 'box' in rec
                    else 'an effect, a sound or a lens flare' if any(k in rec for k in EFFECT_KINDS) else None)
            if not self.size_checked(rec, where, kind) or (kind and not self.state_edits.durability_valid(rec, where)):
                continue
            effect = self.effect_edits.effect_of(target)
            if effect is not None:
                self.effect_edits.effect_override(target, rec, where, effect)
                continue
            light = self.light_edits.light_of(target)
            if light is not None:
                self.light_edits.light_override(target, rec, where, light)
                continue
            spawn = self.spawn_edits.spawn_of(target)
            if spawn is not None:
                self.spawn_edits.spawn_override(target, rec, where, spawn)
                continue
            if isinstance(target, dict) and target.get('level') == 'stream':
                self.stream_override(target, rec, where)
                continue
            if 'light' in rec:
                self.error('malformed', '%s is not a light of the export, so it has no light values' % short(
                    str((target or {}).get('actor'))), **where)
                continue
            if 'spawn' in rec:
                self.error('malformed', '%s is no spawn point of the base map, so it has no spawn values' % short(
                    str((target or {}).get('actor'))), **where)
                continue
            if 'effect' in rec or 'sound' in rec or 'flare' in rec:
                self.error('malformed', '%s is no effect, sound or lens flare of the export, so it has no %s values' % (
                    short(str((target or {}).get('actor'))), next(k for k in EFFECT_KINDS if k in rec)), **where)
                continue
            for f in sorted(set(rec) - known):
                self.note('unknown-field', 'field %r is not part of an override and is ignored' % f, **where)
            if not self.flag_edits.flags_valid(rec, where) or not self.state_edits.state_valid(rec, where):
                continue
            parts = self.piece(target, where, native=rec.get('deleted') is True or 'durability' in rec)
            if not parts or not self.state_edits.durability_valid(rec, where, parts):
                continue
            if self.floor_edits.hides_with_floor(rec, short(target['actor']), where):
                # listed with the floor it stands in (F-148): where the map has it, a lane of its own; moved, its copy
                if rec.get('deleted') is True:
                    self.note('floor-listing-deleted', '%s is deleted, so it is listed with no floor' % short(target['actor']), **where)
                elif not self.pose_moves(rec, parts[0]):
                    self.floor_edits.floor_listing(target, parts, where)
                    if not any(k in rec for k in ('flags', 'blasts', 'state', 'durability')):
                        continue
                else:
                    loc, rot = rec.get('location', parts[0]['location']), rec.get('rotation', parts[0]['rotation'])
                    self.floor_edits.listed_copy('move:' + short(target['actor']), short(target['actor']),
                                                 self.boxes(parts, loc, rot, size=size_of(rec)), parts[0], where)
            if 'breaksFurther' in rec and 'blasts' not in rec:
                self.note('unknown-field', '%s: breaksFurther goes with blasts; with none it is ignored'
                          % short(target['actor']), **where)
            if 'sizeBy' in rec and rec.get('deleted') is True:
                self.note('size-deleted', '%s is deleted, so its size is not built' % short(target['actor']), **where)
            if 'state' in rec:
                # one of the map's props built broken (the broken props plan, S21): where it stands, its own lane; moved,
                # on its copy (override)
                if rec.get('deleted') is True:
                    self.note('state-deleted', '%s is deleted, so its state is not built' % short(target['actor']), **where)
                elif not self.pose_moves(rec, parts[0]):
                    family, assembly = self.family_of(target['actor'], parts)
                    if assembly and family in ('car', 'van'):
                        # (a car or van takes its state whole, every part by its own looks: state_edits)
                        self.state_edits.assembly_in_place(assembly, target, parts, rec['state'], where)
                    else:
                        self.state_edits.in_place(target, parts, rec['state'], where, rec.get('durability'))
                    if not any(k in rec for k in ('flags', 'blasts', 'durability')):
                        continue
            if 'blasts' in rec:
                # one of the map's fracturing pieces broken (custom geometry editing plan, E6)
                if not self.made_edits.blasts_valid(rec, parts, where):
                    continue
                if rec.get('deleted') is True:
                    self.note('blasts-deleted', '%s is deleted, so its blasts are not built' % short(target['actor']), **where)
                elif not self.pose_moves(rec, parts[0]):
                    self.blast_edits.append(dict(name=short(target['actor']), target=target['actor'], blasts=rec['blasts'],
                                                 **({'breaksFurther': True} if rec.get('breaksFurther') else {})))
                    self.note('map-broken', "%s is built broken: %s the fragments "
                              "they reach, saved with those the map paints out, as the game's maps save them%s"
                              % (short(target['actor']), blast_words(len(rec['blasts'])),
                                 battle_words(parts[0].get('keepsPieces'), rec.get('breaksFurther'), rec.get('durability'))),
                              **where)
                    if not any(k in rec for k in ('flags', 'durability')):
                        continue
            if 'durability' in rec:
                if rec.get('deleted') is True:
                    self.note('durability-deleted', '%s is deleted, so its durability is ignored' % short(target['actor']), **where)
                elif not self.pose_moves(rec, parts[0]):
                    self.state_edits.durability[target['actor']] = rec['durability']
                    if 'flags' not in rec:
                        continue
            if 'flags' in rec:
                if rec.get('deleted') is True:
                    self.note('flags-deleted', '%s is deleted, so its flags are not built' % short(target['actor']), **where)
                elif not self.pose_moves(rec, parts[0]):
                    # the piece where the map has it (flags alone, or its own pose): its flags written in place, and
                    # nothing else to build for the record (its assembly's move rule doesn't apply to flags)
                    self.flag_edits.stationary_flags(target, parts, rec['flags'], where)
                    continue
            family, assembly = self.family_of(target['actor'], parts)
            if assembly and family in ASSEMBLY_FAMILIES:
                gated.setdefault(id(assembly), (assembly, {}))[1][target['actor']] = (target, rec, where, parts)
            elif not self.builds(family) and rec.get('deleted') is True:
                # a delete empties the piece's slot in the level's list and needs nothing of its family (Clear map
                # plan, section 6); a volume's mesh is no piece, and its delete is left out as its move is
                if family != 'other' or not self.not_a_piece(target['actor'], parts, where, 'deleted'):
                    self.override(target, rec, where, parts)
            elif not self.builds(family) and family == 'other':
                extra = self.class_untried(target['actor'], parts, where)
                if extra:
                    self.override(target, rec, where, parts, extra=extra)
            elif not self.builds(family):
                self.refuse(family, target['actor'], parts, where)
            else:
                self.override(target, rec, where, parts)
        for assembly, recs in sorted(gated.values(), key=lambda e: e[0]['pivot']):
            # (a car or van moved with a state: its gone parts out of the move, the state on the rest: state_edits)
            recs = self.state_edits.moved_assembly(assembly, recs)
            if recs:
                self.assembly_overrides(assembly, recs)
        self.state_edits.finish_in_place()
        self.stream_groups()

    def pose_moves(self, rec, src):
        """Whether an override's pose (if it gives one) moves the piece from where the export has it, or its size
        (size_of: not 1 each way) changes it: either way the piece is built as a copy and an exact hide."""
        if size_of(rec) is not None:
            return True
        if 'location' not in rec and 'rotation' not in rec:
            return False
        loc, rot = rec.get('location', src['location']), rec.get('rotation', src['rotation'])
        if not finite(loc, 3) or not finite(rot, 3):
            return True         # malformed: the move path says so
        return not (all(abs(tidy(a) - b) < EPS_LOCATION for a, b in zip(loc, src['location']))
                    and [game_round(r) for r in rot] == [int(v) for v in src['rotation']])

    def stream_override(self, target, rec, where):
        """A mission object moved in its stream (mission types plan, Part E): the target names the stream as its
        package, `level: "stream"`, and one of the stream's mission objects (export 24's missionObjects). It is moved in
        place in the variant's copy of the stream, so every reference to it holds (Kismet variables, wave groups, the
        handlers' lists). A delete takes it out of the copy's level as a ladder's helper is taken out (stream_copy.py
        --hide), with a warning: the mission's script counts on it."""
        stream, actor = target.get('package'), target.get('actor')
        info, donor = self.stream_info(stream)
        if donor is not None and donor not in self.added_kinds():
            # (the mission taken out of the project's list: its edits are kept, and used again when it is added back)
            self.leave_out('stream-donor', '%s names %s, the stream an added %s takes its objects from, and the project no '
                           'longer adds that mission: the edit is left out, and used again when the mission is added '
                           'back (the Missions item of the Map menu)' % (short(str(actor)), stream, missions.label(donor).lower()),
                           **where)
            return
        if not isinstance(info, dict) or info.get('kind') != 'mission':
            self.error('stream', '%s names %s, which is no mission stream of %s in the export' % (
                short(str(actor)), stream, self.map), **where)
            return
        found = next((o for o in info.get('missionObjects') or [] if o.get('actor') == actor), None)
        if found is None or not ACTOR_NAME.match(short(str(actor))):
            self.error('stream-actor', '%s is not one of the mission objects of %s: only those are moved in a stream'
                       % (short(str(actor)), stream), stream=stream, **where)
            return
        name = short(actor)
        if rec.get('deleted') is True:
            # (an array: the stream family counts what is left against what the kind needs; a reinforcement point: its
            # wave sets' lists are written anew without it, and each needs one left: exalt_needs)
            if found.get('kind') not in ('radar', 'dropIn'):
                self.warn('mission-object-deleted', '%s (%s) is taken out of the variant\'s copy of %s: the mission\'s '
                          'script counts on it, so the mission may not end as it should' % (
                              missions.object_words(found), name, stream), stream=stream, actor=actor, **where)
            self.stream_hides.setdefault(stream, set()).add(name)
            self.entities.append(dict(kind='delete', target=actor, op='stream', stream=stream))
            return
        # a volume's box and an object's values (the EXALT missions plan, Parts C and F: stream_edits); with either,
        # a record moves the object only where it gives a place
        box = self.stream_edits.box_of(rec, found, stream, name, where) if 'box' in rec else None
        values = self.stream_edits.values_of(rec, found, stream, info, name, where) if 'values' in rec else None
        if box is False or values is False:
            return
        location, rotation = rec.get('location'), rec.get('rotation')
        placed = 'location' in rec or 'rotation' in rec or box is not None
        if box is not None and not ('location' in rec or 'rotation' in rec):
            # (a box alone: the volume's place is its box's middle, its turn none)
            location, rotation = [(box[k] + box[k + 3]) / 2 for k in range(3)], [0, 0, 0]
        if placed and not (finite(location, 3) and isinstance(rotation, list) and len(rotation) == 3
                           and all(isinstance(v, int) and not isinstance(v, bool) for v in rotation)):
            self.error('malformed', 'a mission object\'s move needs a location of three numbers and a rotation of '
                       'three whole numbers', stream=stream, **where)
            return
        if not placed and values is None:
            self.error('malformed', 'a mission object\'s record needs a location and rotation, a box or values',
                       stream=stream, **where)
            return
        for f in sorted(set(rec) - {'target', 'location', 'rotation', 'box', 'values'}):
            self.note('unknown-field', 'field %r is not part of a mission object\'s move and is ignored' % f, **where)
        if values:
            self.stream_edits.keep_values(stream, name, values)
            self.entities.append(dict(kind='values', target=actor, op='stream', stream=stream, values=values))
        if not placed:
            return
        self.stream_moves.setdefault(stream, []).append(dict(
            actor=name, location=[float(v) for v in location], rotation=[int(v) for v in rotation],
            old=dict(location=list(found.get('location') or [0, 0, 0]), rotation=list(found.get('rotation') or [0, 0, 0])),
            kind=found.get('kind'), group=found.get('group'), **({'box': box} if box is not None else {})))
        self.entities.append(dict(kind='move', target=actor, op='stream', stream=stream,
                                  **({'box': box} if box is not None else {})))

    def added_kinds(self):
        """The kinds of mission the project adds (its `missions` entries that name a kind; missions_kept)."""
        listed = self.mission_edits.missions_kept()[0]
        # Paired Council levels are checked alongside kept missions, with their original streamed objects.
        council = self.scene.get('councilMissions') or {}
        return {e['kind'] for e in listed if 'kind' in e and e['kind'] not in council} if isinstance(listed, list) else set()

    def stream_info(self, stream):
        """(a stream's export entry, None) for one of the export's mission streams; for the stream an added kind takes
        its objects from (export 33: scene.json's `donors`, the bomb's Slaughterhouse stream) where the export streams
        no such package itself, (an entry of its objects, the kind); else (what the export has, None)."""
        info = (self.scene.get('streams') or {}).get(stream) if isinstance(stream, str) else None
        if isinstance(info, dict) and info.get('kind') == 'mission':
            return info, None
        for kind, donor in sorted((self.scene.get('donors') or {}).items()):
            if isinstance(donor, dict) and donor.get('stream') == stream:
                return dict(kind='mission', missionObjects=donor.get('missionObjects') or [],
                            landings=donor.get('landings') or [], waveSets=donor.get('waveSets') or []), kind
        return info, None

    def stream_groups(self):
        """A warning (mission-group-split) for a mission object's group (a capture point with its camera point, a bomb
        or a power node with its button, emitters and rebuild volume) whose members were not all moved by one offset:
        LWR's handlers and the mission's script expect them together. A hold area's volume is left out: its capture
        point moves within it by itself (8 December 2026), and mission-capture-outside warns when it stands outside."""
        for stream, moves in sorted(self.stream_moves.items()):
            objects = (self.stream_info(stream)[0] or {}).get('missionObjects') or []
            by = {m['actor']: m for m in moves}
            for group in sorted({m['group'] for m in moves if m.get('group')}):
                members = [o for o in objects if o.get('group') == group]
                offsets = set()
                for o in members:
                    m = by.get(short(o['actor']))
                    if group.startswith('capture:') and o.get('role') == 'volume':
                        continue        # (the area itself: its point moves within it)
                    if m and m.get('box'):
                        continue        # (a sized volume: its place is its box's, sized round its actor, Part C)
                    old = o.get('location') or [0, 0, 0]
                    offsets.add(tuple(round(m['location'][k] - old[k], 1) for k in range(3)) if m else (0.0, 0.0, 0.0))
                if len(offsets) > 1:
                    report = self.error if self.doc.get('blankBase') and stream == missions.BOMB_STREAM else self.warn
                    report('mission-group-split', '%s of %s was not moved as one: its %d parts stand apart now, which '
                              'the mission\'s script and Long War\'s handlers don\'t expect' % (
                                  missions.group_words(group), stream, len(members)), stream=stream, group=group)

    def kismet_named(self, target, rec, name, named, where):
        """A moved or deleted original the map's Kismet names (`named`: the export's referencedBy, F-63). Said (map
        buildings plan, section 3: never refused):
        - moved: a warning, the Build removes the original from the script and the copy has no script links;
        - deleted: the Build empties the script's references to it (`kismet_cuts`, the spec's `kismetCuts`:
          tools/bake/kismet_cut.py), so the script acts on nothing in its place and a copy of it is a piece like any
          other: a note. Where the script waits on it (an event's or a condition's) that will never come: a warning on a
          map as it is, a note on one whose triggers are cleared, its mission script already cut off from them (23
          November 2026: on such a map these scripts need not do anything)."""
        said = '; '.join(named)
        if rec.get('deleted') is not True:
            self.warn('mission-linked', "%s is moved. The Build removes the original from the mission script (%s). "
                      "The script will not control the copy at its new position." % (name, said), **where)
            return
        self.kismet_cuts.append(name)
        waits = [r for r in named if r.split(' ', 1)[0].startswith(('SeqEvent', 'SeqCond', 'XComSeqEvent', 'XComSeqCond'))]
        if waits and not self.mission_edits.triggers_cleared:
            self.warn('mission-linked', "%s is deleted, and the map's Kismet waits on it (%s): the Build takes it out of the "
                      "script, so what the script waits for will not come" % (name, '; '.join(waits)), **where)
            return
        self.note('mission-linked', "%s is deleted, and the Build takes it out of the map's Kismet too (%s): the script "
                  "acts on nothing in its place" % (name, said), **where)

    def moved_object(self, stream, o):
        """Where a mission object stands with the project's moves: (location, its offset from the export's place, or
        None when it isn't moved)."""
        m = next((x for x in self.stream_moves.get(stream) or [] if x['actor'] == short(str(o.get('actor')))), None)
        old = o.get('location') or [0, 0, 0]
        if not m:
            return old, None
        return m['location'], [m['location'][k] - old[k] for k in range(3)]

    def override(self, target, rec, where, parts, extra=None):
        """An original moved (a copy at its new pose and an exact hide) or deleted (an exact hide). `extra`: the
        family and assembly of a piece edited with its assembly."""
        extra = extra or {}
        src = parts[0]
        name = short(target['actor'])
        # The LWR mutator needs the original drop frame even for a different selected line.
        # Keep the saved override intact. Only the landing plan can move or retire a held frame.
        if (self.doc.get('landingZones') and spawns.frame_archetype(src.get('archetype'))
                and target['actor'] not in self.mission_edits.unheld_paths()
                and any(l.get('frame') == target['actor'] for l in spawns.own_landings(self.scene))):
            self.warn('landing-zone', "%s is a required landing frame. The Build keeps it so Long War can use "
                      "the selected landing. Move the zone in Landing zones instead." % name, **where)
            return
        named = sorted({r for o in parts for r in o.get('referencedBy') or []})
        if named:
            self.kismet_named(target, rec, name, named, where)
        # (a piece of a landing no zone holds goes with its landing: the Build takes it out whole, KB-38)
        if any(is_landing(o) for o in parts) and target['actor'] not in self.mission_edits.unheld_paths():
            self.warn('landing-zone', "%s is one of the map's landing-zone pieces (%s): LWR's landing-zone mutator spawns "
                      "the landing from the original pieces, so moved or deleted the dropship's landing breaks (F-45)"
                      % (name, src.get('archetype')), **where)
        old = self.boxes(parts, src['location'], src['rotation'])
        ladder = extra.get('family') == 'ladder'
        if rec.get('deleted') is True:
            self.loot(src, name, 'delete', where)
            self.originals_gone[target['actor']] = 'deleted'
            if ladder:
                extra = dict(extra, helpers=self.hide_helpers(target['actor'], where))
            self.light_edits.owner_edits.append(('delete', target['actor'], target['actor'], None, where))
            self.hides.append(dict(name=name, label='delete:' + name, box=old))
            self.entities.append(dict(kind='delete', target=target['actor'], actorClass=src['actorClass'],
                                      oldBox=[tidy(v, 3) for v in old], **extra))
            return
        # (a size alone keeps the piece where the map has it, built as a copy and a hide as a moved piece is)
        size = size_of(rec)
        if 'location' not in rec and 'rotation' not in rec and 'sizeBy' not in rec:
            self.error('malformed', 'an override is either deleted or gives a pose or a size', **where)
            return
        p = self.pose(dict(location=rec.get('location', src['location']), rotation=rec.get('rotation', src['rotation'])), where)
        if not p:
            return
        loc, rot, rounding = p
        same = all(abs(a - b) < EPS_LOCATION for a, b in zip(loc, src['location'])) and rot == [int(v) for v in src['rotation']]
        if same and size is None:
            self.note('unchanged', '%s is at its own pose%s; nothing to build for it'
                      % (name, ' and size' if 'sizeBy' in rec else ''), **where)
            return
        self.loot(src, name, 'move', where)
        if ladder:
            extra = dict(extra, helpers=self.hide_helpers(target['actor'], where))
        if not extra.get('assembly') and self.single_grid_rule(name, src, loc, rot, where, size) is None:
            return
        self.originals_gone[target['actor']] = 'moved'
        new = self.boxes(parts, loc, rot, size=size)
        self.floor_edits.floor_note(name, src, new, where, old, family=extra.get('family'), label='move:' + name)
        self.light_edits.owner_edits.append(('move', target['actor'], target['actor'],
                                 full_move(src['location'], src['rotation'], loc, rot, size), where))
        self.copies.append(dict(order=(0, target['actor']), source=name, label='move:' + name, location=loc, rotation=rot, box=new,
                                member=original_key(target), actorClass=src['actorClass'], ladder=None,
                                **({'sizeBy': size} if size else {}),
                                **{k: v for k, v in extra.items() if k != 'helpers'}))
        self.moved_from['move:' + name] = old
        if 'durability' in rec:
            self.copies[-1]['durability'] = rec['durability']
        self.flag_edits.copy_flags(self.copies[-1], src, rec.get('flags'), name, where)
        self.cover_gap_warning(name, src, self.copies[-1], size, where)
        if rec.get('state'):
            # (a moved prop built broken: its copy carries its state)
            self.state_edits.on_copy(self.copies[-1], parts, rec['state'], name, where)
        if rec.get('blasts'):
            # (a moved piece broken: its copy made in the map carries the blasts, in its own frame: E6)
            self.copies[-1]['blasts'] = rec['blasts']
            if rec.get('breaksFurther'):
                self.copies[-1]['breaksFurther'] = True
            self.note('map-broken', "%s is built broken: %s the fragments they "
                      "reach, saved with those the map paints out, as the game's maps save them%s"
                      % (name, blast_words(len(rec['blasts'])),
                         battle_words(src.get('keepsPieces'), rec.get('breaksFurther'), rec.get('durability'))),
                      **where)
        if ladder:
            self.floor_edits.ladder_jobs.append((self.copies[-1], name, src, loc, rot, where))
        self.hides.append(dict(name=name, label='move:' + name, box=old))
        self.entities.append(dict(kind='move', target=target['actor'], actorClass=src['actorClass'], location=loc,
                                  rotation=rot, rotationRounding=tidy(rounding, 6), oldBox=[tidy(v, 3) for v in old],
                                  newBox=[tidy(v, 3) for v in new], **({'sizeBy': size} if size else {}), **extra))

    def assembly_overrides(self, assembly, recs):
        """The records of one assembly's originals (plan section 3.3; the broken props and car parts plan, S22). Its
        core (assembly_core: a car's body and glass, a door's leaf, the ladder) all deleted, or all moved by one grid
        move, builds as one assembly with the parts the same edit takes along: the parts deleted with a deleted core,
        the parts moved by the core's move. A part deleted or moved on its own, with or without its core, is a piece
        of its own (a flat-bed's side cover deleted, a car's door moved away, a door's frame without its leaf: an open
        doorway), and a part with no record stays where it stands. A core edited in part (a body without its glass)
        is warned of, and each record built as a piece of its own."""
        family, pivot, members = assembly['family'], assembly['pivot'], assembly['members']
        core = assembly.get('core') or [pivot]
        first = sorted(recs)[0]
        where = recs[first][2]
        alone = lambda actors: [self.override(*recs[a]) for a in sorted(actors)]   # noqa: E731
        edited = [a for a in core if a in recs]
        if not edited:
            alone(recs)
            return
        if not self.builds(family):
            self.refuse(family, pivot if pivot in recs else first, recs[first][3], where, assembly)
            return
        if len(edited) < len(core):
            self.split_overrides(recs, '%s %s without %s: %s always go together, as the editor moves them. Each is '
                                 'edited on its own, and still names the other where it was'
                                 % (short(edited[0]), 'is deleted' if recs[edited[0]][1].get('deleted') is True else 'moves',
                                    ', '.join(short(a) for a in core if a not in recs), CORE_WORDS.get(family, 'they')),
                                 family, where)
            return
        deleted = [a for a in core if recs[a][1].get('deleted') is True]
        if deleted and len(deleted) != len(core):
            self.split_overrides(recs, '%s: %s is deleted and %s moved, though they always go together. Each is '
                                 'edited on its own' % (short(pivot), ', '.join(short(a) for a in deleted),
                                                        ', '.join(short(a) for a in core if a not in deleted)), family, where)
            return
        if deleted:
            aid = 'delete:%s' % short(pivot)
            together = [a for a in members if a in recs and recs[a][1].get('deleted') is True]
            for actor in together:
                self.override(*recs[actor], extra=dict(family=family, assembly=aid))
            alone(set(recs) - set(together))
            return
        poses, sizes = {}, {}
        for actor in core:
            target, rec, w, parts = recs[actor]
            if 'location' not in rec and 'rotation' not in rec and 'sizeBy' not in rec:
                self.error('malformed', 'an override is either deleted or gives a pose or a size', **w)
                return
            src = parts[0]
            p = self.pose(dict(location=rec.get('location', src['location']), rotation=rec.get('rotation', src['rotation'])), w)
            if not p:
                return
            poses[actor], sizes[actor] = (src, p[0], p[1]), size_of(rec)
        if all(all(abs(a - b) < EPS_LOCATION for a, b in zip(loc, src['location'])) and rot == [int(v) for v in src['rotation']]
               and sizes[actor] is None for actor, (src, loc, rot) in poses.items()):
            # (its parts at their own pose too are said with it; a part deleted or moved is a piece of its own)
            self.note('unchanged', '%s is at its own pose; nothing to build for it' % short(pivot), family=family, **where)
            alone(a for a in recs if a not in core and (recs[a][1].get('deleted') is True
                                                        or self.pose_moves(recs[a][1], recs[a][3][0])))
            return
        # (the parts of an assembly sized or mirrored together share one move with the multiplier in it: full_move)
        moves = [full_move(src['location'], src['rotation'], loc, rot, sizes[actor])
                 for actor, (src, loc, rot) in poses.items()]
        if not same_moves(moves):
            self.split_overrides(recs, '%s and %s don\'t move together: %s always go together, as the editor moves '
                                 'them. Each is moved on its own' % (short(pivot), ', '.join(short(a) for a in core if a != pivot),
                                                                     CORE_WORDS.get(family, 'they')), family, where)
            return
        together = [a for a in members if a in core or (a in recs and self.moved_with(recs[a], moves[0]))]
        move = self.grid_rule(family, pivot, *poses[pivot], where, sizes[pivot])
        if move is None:
            return
        aid = 'move:%s' % short(pivot)
        self.moves.append(dict(id=aid, family=family, members=['move:' + short(a) for a in together], turns=move['turns'],
                               translation=[tidy(v) for v in move['translation']],
                               **({'grid': False} if move.get('grid') is False else {})))
        for actor in together:
            self.override(*recs[actor], extra=dict(family=family, assembly=aid))
        alone(set(recs) - set(together))

    def moved_with(self, record, move):
        """Whether an assembly part's record (target, record, where, parts) moves it by the rigid move `move` (its
        core's): such a part goes with its core. A part deleted, at its own pose or moved otherwise does not."""
        _, rec, _, parts = record
        if rec.get('deleted') is True or ('location' not in rec and 'rotation' not in rec and size_of(rec) is None):
            return False
        src = parts[0]
        loc, rot = rec.get('location', src['location']), rec.get('rotation', src['rotation'])
        if not finite(loc, 3) or not finite(rot, 3) or any(abs(game_round(r)) > 2 ** 31 - 1 for r in rot):
            return False        # (malformed: its own record's path says so)
        return same_moves([move, full_move(src['location'], src['rotation'], [tidy(v) for v in loc],
                                           [game_round(r) for r in rot], size_of(rec))])

    def split_overrides(self, recs, message, family, where):
        """An assembly whose core is edited in part (a refusal until 14 November 2026): a warning, and each record
        built as a piece of its own."""
        extra = self.untried('assembly-split', message, family=family, **where)
        for actor in sorted(recs):
            self.override(*recs[actor], extra=dict(extra))

    def grid_rule(self, family, actor, src, loc, rot, where, size=None):
        """The grid move of a piece of a grid family (plan section 3.2), at its size (size_of's); off the grid, with
        grid False and an off-grid warning naming the nearest pose on the grid where there is one. None (with an error)
        when the export has no tile grid."""
        if not FAMILIES[family]['grid']:
            return dict(turns=0, translation=[0, 0, 0])
        if self.grid_origin is None:
            self.error('pose', 'the export of %s has no tile grid, which %s needs' % (self.map, FAMILIES[family]['what']),
                       family=family, **where)
            return None
        move = grid_move(src['location'], src['rotation'], loc, rot, self.grid_origin, size)
        if not move['valid']:
            near = nearest_grid_pose(src['location'], src['rotation'], loc, rot, self.grid_origin, size)
            what = ('%s stands off the tile grid (this pose misses %s from where its original stands)' % (short(actor), ', '.join(move['why']))
                    if near else '%s is %s' % (short(actor), 'sized' if move['why'] == ['its size'] else 'mirrored upside down'))
            self.warn('off-grid', '%s. It builds where it stands, but what the map saves per tile for %s (its cover and '
                      'floor, fracture columns, a ladder\'s climb) maps exactly only for whole tiles, whole storeys and '
                      'quarter turns, with its pitch and roll, and for mirrors across a tile line or tile middle%s'
                      % (what, FAMILIES[family]['what'], '. The nearest pose on the grid is %s, turned %s' % tuple(near) if near else ''),
                      family=family, **({'nearest': dict(location=near[0], rotation=near[1])} if near else {}), **where)
            move = dict(move, grid=False)
        return move

    def single_grid_rule(self, name, src, loc, rot, where, size=None):
        """The grid move of a piece that is no assembly but whose class's family keeps the pose rule (a fracturing
        piece: its fragment columns are saved one to a tile, and the Build carries them with the copy), as grid_rule
        gives it. A piece of a family without the rule takes any pose. The family is the class's: a door's
        frame edited without its leaf is a destructible prop of its own."""
        return self.grid_rule(CLASS_FAMILY.get(src['actorClass'], 'other'), name, src, loc, rot, where, size)

    def added(self):
        known = {'id', 'actor', 'from', 'components', 'location', 'rotation', 'prefab', 'partner', 'tinted', 'light',
                 'template', 'cover', 'flags', 'kind', 'effect', 'sound', 'generated', 'blasts', 'breaksFurther',
                 'hidesWithFloor', 'state', 'sizeBy', 'ladder', 'durability', 'surfacePaint'}
        gated = {}      # an assembly's copies: id -> (assembly, [(source actor, record, where, parts, pose)])
        for k, rec in enumerate(self.doc.get('added') or []):
            where = dict(record='added[%d]' % k)
            if not isinstance(rec, dict):
                self.error('malformed', 'not a record', **where)
                continue
            out = rec.get('actor')
            if not isinstance(out, str) or not ACTOR_NAME.match(short(out)):
                self.error('malformed', 'the added piece has no output name', **where)
                continue
            where['entity'] = out
            # (a size is a copied piece's: never a spawn point's, an effect's, a sound's, a light's, a cover block's or
            # a piece made from numbers, which keep sizes of their own)
            kind = ('a spawn point or a box' if rec.get('kind') in SPAWN_COPY_KINDS
                    else 'a mission object' if rec.get('kind') == 'radar' or (rec.get('kind') == 'dropIn' and isinstance(
                        rec.get('from'), dict) and rec['from'].get('level') == 'stream')
                    else 'an effect, a sound or a lens flare' if 'kind' in rec or 'effect' in rec or 'sound' in rec
                    else 'a cover block' if 'cover' in rec or (isinstance(rec.get('template'), dict)
                                                               and rec['template'].get('kind') == 'cover')
                    else 'an invisible ladder' if 'ladder' in rec or (isinstance(rec.get('template'), dict)
                                                                      and rec['template'].get('kind') == 'ladder')
                    else 'a light' if 'template' in rec or 'light' in rec
                    or self.light_edits.light_of(rec.get('from')) is not None else None)
            size_kind = kind or ('a piece made from numbers' if 'generated' in rec else None)
            if not self.size_checked(rec, where, size_kind) or (kind and not self.state_edits.durability_valid(rec, where)):
                continue
            if rec.get('kind') in SPAWN_COPY_KINDS:
                # a pod, a Meld point or a no-spawn volume copied (the editor spawns plan, SP7)
                self.spawn_edits.spawn_add(rec, where)
                continue
            if rec.get('kind') == 'radar' or (rec.get('kind') == 'dropIn' and isinstance(rec.get('from'), dict)
                                              and rec['from'].get('level') == 'stream'):
                # an array or a reinforcement point added to a mission's level (the EXALT missions plan, F1; the EXALT
                # stages plan, A2)
                self.stream_edits.stream_add(rec, where)
                continue
            if 'kind' in rec:
                # an effect, a sound or a flare copied (the effects and sounds plan, Part C)
                self.effect_edits.effect_add(rec, where)
                continue
            if 'effect' in rec or 'sound' in rec:
                self.error('malformed', '%s copies a piece, so it has no effect or sound values' % short(out), **where)
                continue
            for f in sorted(set(rec) - known):
                self.note('unknown-field', 'field %r is not part of an added piece and is ignored' % f, **where)
            if 'breaksFurther' in rec and 'blasts' not in rec:
                # (as an override's: a copy's breaksFurther goes with its blasts; a made piece's is in `generated`)
                self.note('unknown-field', '%s: breaksFurther goes with blasts; with none it is ignored' % short(out),
                          **where)
            if not self.flag_edits.flags_valid(rec, where) or not self.made_edits.generated_valid(rec, where):
                continue
            if (rec.get('generated') or {}).get('kind') == 'model':
                # a placed model of the user's assets, on a donor the map lends it (model_edits; the asset library plan),
                # in the building floors' cutaway as a made shape is (made_floors, KB-170)
                listed = self.floor_edits.hides_with_floor(rec, short(out), where)
                first = len(self.copies)
                self.model_edits.model_add(rec, where)
                self.made_floors(self.copies[first:], short(out), listed, where)
                continue
            if not self.state_edits.state_valid(rec, where, short(out)):
                continue
            if 'flags' in rec and ('template' in rec or 'cover' in rec or 'ladder' in rec
                                   or self.light_edits.light_of(rec.get('from')) is not None):
                self.error('malformed', '%s is a cover block, a floor, an invisible ladder or a light, whose flags are its '
                           'own: a record of one has no flags' % short(out), **where)
                continue
            if self.floor_edits.hides_with_floor(rec, short(out), where):
                # listed with the floor it stands in (F-148): the copy carries it (mark_listed_copies), once it is made
                if 'template' in rec or 'cover' in rec or 'ladder' in rec \
                        or self.light_edits.light_of(rec.get('from')) is not None:
                    self.note('unknown-field', '%s is a cover block, a floor, an invisible ladder or a light: no floor lists '
                              'it, so hidesWithFloor is ignored' % short(out), **where)
                else:
                    self.pending_listed[short(out)] = where
            if 'template' in rec and not isinstance(rec['template'], dict):
                # a recipe is {kind, version}: anything else (null, a list, a name) names none, and the record is left
                # out, its `from` too, if it has one
                self.error('malformed', '%s names its recipe as %s, not {kind, version}' % (short(out), json.dumps(rec['template'])[:80]),
                           **where)
                continue
            if isinstance(rec.get('template'), dict) and rec['template'].get('kind') == 'cover':
                self.cover_add(rec, where)
                continue
            if 'cover' in rec:
                self.error('malformed', '%s has cover values but is not a cover block' % short(out), **where)
                continue
            if isinstance(rec.get('template'), dict) and rec['template'].get('kind') == 'ladder':
                self.ladder_edits.ladder_add(rec, where)
                continue
            if 'ladder' in rec:
                self.error('malformed', '%s has invisible ladder values but is not an invisible ladder' % short(out),
                           **where)
                continue
            if 'template' in rec or self.light_edits.light_of(rec.get('from')) is not None:
                self.light_edits.light_add(rec, where)
                continue
            if 'light' in rec:
                self.error('malformed', '%s copies a piece, not a light, so it has no light values' % short(out), **where)
                continue
            if rec.get('tinted'):
                # (a refusal until 14 November 2026: the copy is made, in its template's own colours)
                self.note('tint-dropped', '%s is a tinted copy: the Build makes no tint yet, so it is built in its '
                          'template\'s own colours' % short(out), **where)
            parts = self.piece(rec.get('from'), where, foreign=True, native='durability' in rec)
            if not parts or not self.state_edits.durability_valid(rec, where, parts):
                continue
            comps = sorted(p['component'] for p in parts)
            if sorted(rec.get('components') or []) != comps:
                self.error('template-changed', '%s names components %s, but its template now has %s'
                           % (short(out), rec.get('components'), comps), **where)
                continue
            if self.is_foreign(rec['from']):
                # a piece of another map, always made in the map; a part of an assembly goes with its assembly
                p = self.pose(rec, where)
                assembly = self.foreign_assemblies.get((rec['from']['package'].casefold(), rec['from']['actor']))
                if p and assembly:
                    gated.setdefault(id(assembly), (assembly, []))[1].append((rec['from']['actor'], rec, where, parts, p))
                elif p:
                    self.add(rec, where, parts, p)
                continue
            family, assembly = self.family_of(rec['from']['actor'], parts)
            if assembly and family in ASSEMBLY_FAMILIES:
                p = self.pose(rec, where)
                if p:
                    gated.setdefault(id(assembly), (assembly, []))[1].append((rec['from']['actor'], rec, where, parts, p))
                continue
            extra = None
            if not self.builds(family) and family == 'other':
                extra = self.class_untried(rec['from']['actor'], parts, where)
                if extra is None:
                    continue
            elif not self.builds(family):
                self.refuse(family, rec['from']['actor'], parts, where)
                continue
            if rec.get('partner'):
                extra = self.untried('partner-dropped', '%s names a partner but its template is no assembly the Build '
                                     'knows: it is copied as a piece of its own' % short(out), **where)
            p = self.pose(rec, where)
            if p:
                self.add(rec, where, parts, p, extra=extra)
        for assembly, items in sorted(gated.values(), key=lambda e: e[0]['pivot']):
            # (a copy of a car or van with a state: its gone parts left out, the state on the rest: state_edits)
            items = self.state_edits.copied_assembly(assembly, items, self.item_move, same_moves)
            if items:
                self.assembly_added(assembly, items)

    def made_floors(self, made, name, listed, where):
        """A model or made shape in the cutaway (KB-170, KB-201). The Build judges each mesh by its own box
        and collision. Carry a request to hide with the floor to every mesh and check the whole placement once.
        Warn when a non-colliding structure will stay visible in a map or project building (F-982)."""
        if not made:
            return
        g = made[0]['generated']
        if g['kind'] == 'shell' and made_shell.role_of(g['shell']) == 'ground':
            if listed:
                self.note('floor-listing-none', '%s has the ground role, so it stays off building floor lists' % name, **where)
            return
        box = [f(c['box'][k] for c in made) for k, f in zip(range(6), (min, max) * 3)]
        collides = piece_flags.shell_collides(g['shell']) if g['kind'] == 'shell' else bool(g['build']['collides'])
        if listed:
            self.floor_edits.listed_copy(made[0]['label'], name, box, dict(collides=collides), where)
            self.floor_edits.listed_labels.update(c['label'] for c in made[1:])
            return
        there = self.floor_edits.floor_at(box) if not collides and self.floor_boxes is not None else None
        if there is None and not collides:
            there = self.floor_edits.own_floor_at(box)
        if there is not None:
            self.warn('building-floor', "%s collides with nothing, so no building floor lists it: it stands in floor %d "
                      "of %s but won't hide or cut down with it. Hides with its building's floor lists it there "
                      "(hidesWithFloor)" % (name, there[1] + 1, short(there[0])), **where)

    def add(self, rec, where, parts, pose, extra=None):
        """A copy of a template at its pose. A made wall or floor past the sizes the game is known to take is cut
        into pieces (split_made), each added here as a copy of its own (`piece` its number, `member` and `whole` the
        whole's)."""
        extra = dict(extra or {})
        piece, member, whole = extra.pop('piece', None), extra.pop('member', None), extra.pop('whole', None)
        out = rec['actor']
        loc, rot, rounding = pose
        src = parts[0]
        made = rec.get('generated')
        plain_made = bool(made) and made['kind'] in ('ground', 'shell', 'model')
        model = bool(made) and made['kind'] == 'model'
        if plain_made and src['actorClass'] not in GROUND_CLASSES:
            self.error('malformed', "%s copies a %s: a %s is made on a plain piece's copy (%s)"
                       % (short(out), src['actorClass'], 'ground shape' if made['kind'] == 'ground'
                          else 'model' if model else 'made shape',
                          ', '.join(GROUND_CLASSES)), **where)
            return
        if made and not plain_made and src['actorClass'] not in ('XComFracLevelActor', 'XComDecoFracLevelActor'):
            self.error('malformed', "%s copies a %s: only a fracturing piece's copy is made from numbers"
                       % (short(out), src['actorClass']), **where)
            return
        if not piece and not model:
            self.loot(src, short(out), 'add', where)
        # (a made wall's height is free: its columns are made for where it stands, so only its tiles and quarter turns
        # follow its template's)
        ruled = [loc[0], loc[1], src['location'][2]] if made and made['kind'] in MADE_KINDS else loc
        # (a ground shape keeps to the map's tiles by its numbers, not to its donor's place: the game's ground planes
        # stand off the tile grid, scaled, and are no rule for it)
        # (a piece of a made wall or floor stands where the whole's place puts it)
        # (a free-form piece is drawn to stand anywhere at any angle: the Build seeds and rebuilds the tiles over its box
        # and makes its fracture columns where it stands, so its template's pose rule is no rule for it)
        free = bool(made) and made.get('version') == self.made_edits.BUILD_FREE_VERSION.get(made['kind'])             and (made.get('wall') or made.get('slab') or made.get('ground') or {}).get('free') == 1
        # (a made shape stands anywhere at any angle, as a free-form piece does)
        if plain_made or piece or free:
            pass
        elif not extra.get('assembly') and self.single_grid_rule(short(out), src, ruled, rot, where, size_of(rec)) is None:
            return
        if made and made['kind'] in MADE_KINDS and not piece:
            pieces = self.made_edits.made_pieces(made)
            if len(pieces) > 1:
                self.made_edits.split_made(rec, where, parts, pose, extra, pieces)
                return
        if made and made['kind'] == 'shell' and not piece:
            # (a made shape too large for one mesh is made as several, a copy each: made shells plan, 6.6)
            listed = self.pending_listed.pop(short(out), None) is not None
            try:
                meshes = made_shell.cut_count(made['shell'])
            except made_shell.ShellError as error:
                self.error('malformed', '%s: %s, so it is left out of the build' % (short(out), error), shape=error.code,
                           **where)
                return
            if meshes > 1:
                first = len(self.copies)
                self.made_edits.split_shell(rec, where, parts, pose, extra, meshes)
                self.made_floors(self.copies[first:], short(out), listed, where)
                return
        # a wall made from numbers stands in its own box, not its template's: its solid, its ends in from its tile edges
        along = made_wall_along(made['wall']) if made and made['kind'] == 'fracWall' else None
        if made and made['kind'] == 'fracSlab':
            # (a slab made from numbers stands in its footprint, between its look's heights)
            s = made['slab']
            along = (s['x0'], s['x1'], s['y0'], s['y1']) + slab_heights(s)
        if made and made['kind'] == 'ground':
            along = ground_box(made['ground'])
        if made and made['kind'] == 'shell':
            along = tuple(made_shell.local_box(made['shell']))
        if model:
            # (a model stands in its own geometry's box at its placement's scale, never its donor's: model_edits.box)
            along = self.model_edits.box(made)
        # Keep the donor's component offset and turn, removing both scales as the writer does.
        # Joined walls reuse these components when the compiler recalculates their bounds.
        drawn = parts
        if made and (plain_made or made['kind'] in MADE_KINDS):
            drawn = [dict(p, scale=[1, 1, 1], componentTransform=made_component(p)
                          if p.get('componentTransform') or p.get('matrix') else IDENTITY) for p in parts]
        # (a copy sized or mirrored: its multiplier over its donor's scale, section 19; a made piece takes none)
        size = None if made else size_of(rec)
        new = self.boxes(drawn, loc, rot, along, size)
        name = short(rec['from']['actor'])
        donor = self.donors.get((rec['from']['package'].casefold(), rec['from']['actor']))
        if (rec['from']['package'].casefold(), rec['from']['actor']) in self.untried_foreign:
            extra = dict(extra, untried=True)
        if donor:
            # A foreign piece keeps its inherited lightmaps on a quick build and carries its live area lights.
            extra = dict(extra, donor=donor)
            row = self.donor_report.setdefault(donor['package'], dict(donor, pieces=[]))
            if name not in row['pieces']:
                row['pieces'].append(name)
            if not any(w['code'] == 'foreign-quick-light' for w in self.notes):
                self.note('foreign-quick-light', 'pieces from other maps keep the light of the map they come from: '
                          'they can look too dark or too bright where they stand')
            area = self.donor_area_lights[rec['from']['package'].casefold(), rec['from']['actor']]
            if area.get('unresolved'):
                self.note('foreign-area-light-unresolved', '%s of %s has generated lights with uncertain ownership: %s'
                          % (name, donor['package'], ', '.join(short(light) for light in area['unresolved'])), **where)
            if area.get('lights'):
                if not self.builds('light'):
                    # (a warning since plan R4: the copy is made, without the lights it would take along)
                    self.note('family', '%s glows and would take its generated area lights along; it is copied without '
                              'them. %s' % (name, FAMILIES['light']['note']), family='light', **where)
                else:
                    move = full_move(src.get('floorLocation', src['location']), src['rotation'], loc, rot, size)
                    for light in area['lights']:
                        self.light_edits.copy_area_light(light, rec['from']['actor'], out, move, donor)
        elif model:
            # (a model is listed in the building it stands in by its own box, never its donor's, and takes none of its
            # donor's lights: its donor lends it a class and a component's settings only; its floors' note is
            # made_floors', once its every mesh is made)
            pass
        elif not piece or piece == 1:
            # (a made piece's pieces: once, for the whole)
            if not (made and made['kind'] in ('ground', 'shell')):
                # The ground and made shapes use their own bounds and have no inherited floor listing.
                self.floor_edits.floor_note(whole or short(out), src, new, where, self.boxes(parts, src['location'], src['rotation']),
                                            family=extra.get('family'), label=short(out))
            self.light_edits.owner_edits.append(('copy', rec['from']['actor'], out,
                                     full_move(src['location'], src['rotation'], loc, rot, size), where))
        # (`tag`: its source's, which a copy keeps; the EXALT cleanup's rows read it, stream_edits.cleanup_rows)
        self.copies.append(dict(order=(1, out), source=name, label=short(out), location=loc, rotation=rot, box=new,
                                member=member or 'added|' + out, actorClass=src['actorClass'], ladder=None,
                                tag=src.get('tag'), **({'sizeBy': size} if size else {}), **extra))
        if 'durability' in rec and not model:
            # (a placed model's durability goes into its breaking request, over its asset's hit points: model_breaking)
            self.copies[-1]['durability'] = rec['durability']
        if short(out) in self.pending_listed:
            # (listed with the floor it stands in, F-148: marked once every copy is made, mark_listed_copies)
            self.floor_edits.listed_copy(short(out), short(out), new, src, self.pending_listed.pop(short(out)))
        if whole:
            self.copies[-1]['whole'] = whole
        if rec.get('_materialSlots'):
            # (game materials named on its zones, by slot: zone_edits.py; each piece of a cut one takes them)
            self.copies[-1]['materialSlots'] = rec['_materialSlots']
        if rec.get('generated') and piece and piece > 1:
            # (the notes are the whole's, said with its first piece)
            self.copies[-1]['generated'] = rec['generated']
            self.made_edits.face_donors(self.copies[-1], None, where)
            if rec['generated']['kind'] == 'fracWall':
                self.made_edits.walls.append((self.copies[-1], dict(where)))
                self.made_edits.parts[short(out)] = drawn
            elif rec['generated']['kind'] == 'fracSlab':
                self.made_edits.slabs.append((self.copies[-1], dict(where)))
            # (a made shape's later meshes: the shape's note said with its first)
        elif rec.get('generated'):
            # a fracturing wall made from numbers on the template's materials (custom geometry plan, section 0)
            self.copies[-1]['generated'] = rec['generated']
            self.made_edits.face_donors(self.copies[-1], whole or short(out), where)
            if rec['generated']['kind'] == 'fracWall':
                self.made_edits.walls.append((self.copies[-1], dict(where)))
                self.made_edits.parts[short(out)] = drawn
                if not piece:
                    self.made_edits.wholes.append((self.copies[-1], dict(where)))
                if rec.get('durability') == 'indestructible':
                    self.note('generated-wall', "%s is an indestructible wall made on %s's materials" %
                              (whole or short(out), name), **where)
                else:
                    self.note('generated-wall', "%s is a fracturing wall made from numbers on %s's materials: it breaks "
                              'in parts, and a break passes to the fracturing pieces it touches and from them to it, as '
                              "the game's walls pass theirs on" % (whole or short(out), name), **where)
            elif rec['generated']['kind'] == 'ground':
                gd, slope = rec['generated']['ground'], ground_slope(rec['generated']['ground'])
                self.note('generated-ground', "%s is a ground %s made from numbers on %s's material: %s; it doesn't break"
                          % (short(out), gd['shape'], name, 'it stands in the way and gives cover by its height, as the '
                             "game's rocks do" if gd['shape'] == 'rock' else 'units walk on it'), **where)
                if slope > GROUND_STEEP:
                    self.warn('ground-steep', '%s: its slope (%d degrees) is no floor: units can\'t stand on it'
                              % (short(out), round(slope)), **where)
                elif slope > GROUND_SLOPED:
                    self.note('ground-sloped', '%s: its slope (%d degrees) is walked, but its tiles are sloped: a unit on '
                              'it gets no cover, as on every slope of the game\'s steeper than about 10 degrees'
                              % (short(out), round(slope)), **where)
            elif rec['generated']['kind'] == 'shell':
                sh = rec['generated']['shell']
                kinds = sorted({p['kind'] for p in sh['parts']})
                self.note('generated-shell', "%s is a made shape (%s, %d part%s: %s) made from numbers on %d skin%s, "
                          "its collision %s; it doesn't break, and the editor predicts nothing of its tiles: the cover "
                          'beside a curved or slanting surface is read off the built map' % (
                              short(out), made_shell.role_of(sh), len(sh['parts']), '' if len(sh['parts']) == 1 else 's',
                              ', '.join(kinds), len(sh['skins']), '' if len(sh['skins']) == 1 else 's',
                              made_shell.collision_mode(sh)), **where)
            elif rec['generated']['kind'] == 'fracSlab':
                self.made_edits.slabs.append((self.copies[-1], dict(where)))
                self.note('generated-slab', "%s is a floor or roof made from numbers on %s's materials: units walk on "
                          'it, and %s' % (whole or short(out), name,
                                          slab_battle_words(made.get('breaksInBattle'), rec.get('durability'))),
                          **where)
            if (rec.get('generated') or {}).get('blasts') or (piece == 1 and member and self.made_edits.broken_wholes.get(member)):
                self.note('made-broken', '%s is built broken: %s the fragments '
                          "they reach, saved as the game's maps save the pieces their designers painted out%s" % (
                              whole or short(out), blast_words(self.made_edits.broken_wholes.get(member) or len(rec['generated']['blasts'])),
                              (made_broken_words(made.get('breaksInBattle'))
                               if made['kind'] == 'fracSlab' and 'durability' not in rec
                               else battle_words(src.get('keepsPieces'), made.get('breaksFurther'), rec.get('durability')))),
                          **where)
        self.flag_edits.copy_flags(self.copies[-1], src, rec.get('flags'), short(out), where)
        if (rec.get('generated') or {}).get('kind') == 'shell':
            # (each mesh of a made shape: its floor, and whether it is a deck, once its flags are planned)
            self.made_edits.shell_floor(self.copies[-1], where)
            if not piece:
                self.made_floors(self.copies[-1:], short(out), listed, where)
        elif model:
            self.model_edits.floor(self.copies[-1], where)
        self.cover_gap_warning(short(out), src, self.copies[-1], size, where)
        self.flag_edits.copy_fills_tiles(self.copies[-1], src, short(out), where)
        if rec.get('state') and not rec.get('generated'):
            # a copy of a prop built broken (the broken props plan, S21): its clone carries its state
            self.state_edits.on_copy(self.copies[-1], parts, rec['state'], short(out), where)
        if 'blasts' in rec and not rec.get('generated'):
            # a copy of one of the map's fracturing pieces broken (E6): its clone carries the blasts
            if self.made_edits.blasts_valid(rec, [src], where, name=short(out)):
                self.copies[-1]['blasts'] = rec['blasts']
                if rec.get('breaksFurther'):
                    self.copies[-1]['breaksFurther'] = True
                self.note('map-broken', "%s is built broken: %s the fragments "
                          "they reach, saved with those the map paints out, as the game's maps save them%s"
                          % (short(out), blast_words(len(rec['blasts'])),
                             battle_words(src.get('keepsPieces'), rec.get('breaksFurther'), rec.get('durability'))),
                          **where)
        if extra.get('family') == 'ladder':
            self.floor_edits.ladder_jobs.append((self.copies[-1], short(out), src, loc, rot, where))
        self.building_edits.floor_sources[short(out)] = src
        if piece:
            return      # (the whole's entity is split_made's)
        self.entities.append(dict(kind='add', entity=out, id=rec.get('id'), template=rec['from']['actor'],
                                  actorClass=src['actorClass'], location=loc, rotation=rot,
                                  rotationRounding=tidy(rounding, 6), newBox=[tidy(v, 3) for v in new],
                                  **({'sizeBy': size} if size else {}), **extra))

    @staticmethod
    def item_move(item):
        """An added assembly piece's move (item: (source actor, record, where, parts, pose)): full_move from its
        template's pose to its own, with its size."""
        src, (loc, rot, _) = item[3][0], item[4]
        return full_move(src['location'], src['rotation'], loc, rot, size_of(item[1]))

    def assembly_added(self, assembly, items):
        """The copies of one assembly's pieces, sorted into copies of the whole by their moves (plan section 3.3; the
        broken props and car parts plan, S22): each copy with its whole core (assembly_core) is one assembly of the
        pieces it has, each named once, with one grid move (a car copied without its light bar); a copy of parts alone
        (a car's door, a door's frame) is pieces of their own; a copy of a core in part is warned of and its pieces
        made on their own."""
        family, pivot, members = assembly['family'], assembly['pivot'], assembly['members']
        core = assembly.get('core') or [pivot]
        items = sorted(items, key=lambda i: i[1]['actor'])
        if not {i[0] for i in items} & set(core):
            for _, rec, where, parts, pose in items:     # parts alone: pieces of their own
                self.add(rec, where, parts, pose)
            return
        if not self.builds(family):
            first = items[0]
            self.refuse(family, pivot, first[3], first[2], assembly)
            return
        copies = []     # [(move, {source actor: [items]})]
        for item in items:
            move = self.item_move(item)
            for m, by_source in copies:
                if same_moves([m, move]):
                    by_source.setdefault(item[0], []).append(item)
                    break
            else:
                copies.append((move, {item[0]: [item]}))
        what = FAMILIES[family]['what']
        for _, by_source in copies:
            first = min((i for group in by_source.values() for i in group), key=lambda i: i[1]['actor'])
            where = first[2]
            twice = sorted(short(group[1][1]['actor']) for group in by_source.values() if len(group) > 1)
            missing = [a for a in core if a not in by_source]
            if twice:
                self.error('malformed', '%s and another copy of the same piece stand at one place: %s copies as one'
                           % (', '.join(twice), what), family=family, **where)
                continue
            if len(missing) == len(core):
                # (parts copied by another move than their core's: pieces of their own)
                for group in by_source.values():
                    _, rec, w, parts, pose = group[0]
                    self.add(rec, w, parts, pose)
                continue
            if missing:
                # (a refusal until 14 November 2026: the parts that are here are copied as pieces of their own)
                extra = self.untried('assembly-split', '%s copies %s without %s: %s always go together, as the editor '
                                     'copies them. The pieces copied are made on their own, and still name the '
                                     'original\'s other pieces' % (
                                         short(first[1]['actor']), short(first[0]), ', '.join(short(a) for a in missing),
                                         CORE_WORDS.get(family, 'they')), family=family, **where)
                for group in by_source.values():
                    _, rec, w, parts, pose = group[0]
                    self.add(rec, w, parts, pose, extra=dict(extra))
                continue
            head = by_source[pivot][0]
            move = self.grid_rule(family, head[1]['actor'], head[3][0], head[4][0], head[4][1], head[2], size_of(head[1]))
            if move is None:
                continue
            aid = 'add:' + short(head[1]['actor'])
            present = [a for a in members if a in by_source]
            self.moves.append(dict(id=aid, family=family, members=sorted(short(by_source[a][0][1]['actor']) for a in present),
                                   turns=move['turns'], translation=[tidy(v) for v in move['translation']],
                                   **({'grid': False} if move.get('grid') is False else {})))
            for actor in present:
                _, rec, w, parts, pose = by_source[actor][0]
                self.add(rec, w, parts, pose, extra=dict(family=family, assembly=aid))

    # ---------------------------------------------------------------- cover blocks
    def cover_add(self, rec, where):
        """A cover block or invisible floor (COVER_RECIPES): its corner, size, heights and world box for the Build's
        writer."""
        out = rec['actor']
        name = short(out)
        version = rec['template'].get('version')
        if set(rec['template']) != {'kind', 'version'} or not keyable(version) or version not in COVER_RECIPES:
            self.error('cover-recipe', '%s is made from a cover recipe this compiler doesn\'t know (%r); its versions are %s'
                       % (name, rec['template'], sorted(COVER_RECIPES)), **where)
            return
        if any(k in rec for k in ('from', 'components', 'light', 'prefab', 'partner', 'tinted')):
            self.error('malformed', '%s is a cover block: it copies no piece and has no light values' % name, **where)
            return
        recipe, cover = COVER_RECIPES[version], rec.get('cover')
        if isinstance(cover, dict) and set(cover) == {'width', 'length', 'height'} and isinstance(cover['height'], str):
            cover = dict(width=cover['width'], length=cover['length'], type=cover['height'], height=1)   # the first records
        shape = cover_shape(cover, recipe)
        if shape is None:
            limit, flat, tall = recipe['maxTiles'], recipe['flatMaxTiles'], recipe['maxHeight']
            self.error('malformed', '%s: a cover block has a type of %s and either a size across of up to %d units each way '
                       '(an invisible floor %d) and heights below and above its floor at most %d units apart (an invisible '
                       'floor: a size alone), or a width and a length of 1 to %d tiles (an invisible floor 1 to %d) and a '
                       'height of 1 to %d tiles'
                       % (name, ' or '.join(sorted(recipe['heights'])), limit * TILE, flat * TILE, cover_span(recipe), limit,
                          flat, tall), **where)
            return
        kind, size, (z0, z1) = shape
        p = self.pose(rec, where)
        if not p:
            return
        loc, rot, rounding = p
        lo, hi = [0.0, 0.0, z0], [size[0], size[1], z1]
        # what can go wrong in the game (section 1 of private/plans/done/cover-block-handles-plan.md)
        # (an invisible floor is a plate two units thin by design: that is how it carries a floor without filling it)
        if kind not in recipe['flat'] and min(size[0], size[1], z1 - z0) < THIN_COVER and max(size) < THIN_WIDE:
            self.warn('cover-thin', '%s is under %g units through: the game counts a piece that thin as filling no tile, '
                      'so on its own it gives no cover (it can still stop units crossing a tile edge it stands across)'
                      % (name, THIN_COVER), **where)
        elif kind in ('high', 'low') and (z1 <= COVER_SWEEP[0] or z0 >= COVER_SWEEP[1]):
            self.warn('cover-short', '%s stands from %g to %g over its floor: the game looks for cover %g to %g over the '
                      'floor beside a piece, so it gives none' % (name, tidy(z0, 2), tidy(z1, 2), *COVER_SWEEP), **where)
        m = transform(loc, rot, [1, 1, 1])

        def world(v):
            return [sum(m[i][k] * v[k] for k in range(3)) + m[i][3] for i in range(3)]
        corners = [world(v) for v in product(*zip(lo, hi))]
        box = [f(c[k] for c in corners) for k in range(3) for f in (min, max)]
        self.cover_members.add('added|' + out)
        self.covers.append(dict(name=name, label=name, kind=kind, version=version, location=loc, rotation=rot,
                                size=[hi[0], hi[1]], heights=[z0, z1], box=[tidy(v, 3) for v in box]))
        self.cover_by_member['added|' + out] = self.covers[-1]
        self.entities.append(dict(kind='add', entity=out, id=rec.get('id'), template=dict(rec['template']),
                                  cover=dict(cover), actorClass='XComLevelActor', location=loc, rotation=rot,
                                  rotationRounding=tidy(rounding, 6), newBox=[tidy(v, 3) for v in box]))

    # ---------------------------------------------------------------- the spec
    def spec(self):
        objects = []
        # (with the copies of the project's sky dome, which the checks of pieces leave out: light_edits.dome_copies)
        copies = sorted(self.copies + self.light_edits.dome_copies, key=lambda c: c['order'])
        if copies:
            copy = dict(
                type='copy', location=copies[0]['location'], **{'from': [c['source'] for c in copies]},
                poses=[dict(location=c['location'], rotation=c['rotation']) for c in copies],
                labels=[c['label'] for c in copies],
                boxes=[[tidy(v, 3) for v in c['box']] for c in copies],
                classes=[c['actorClass'] for c in copies])
            # Assemblies (a car, a door, a ladder): each copy's family and assembly ('' for none), and each assembly's
            # grid move (its quarter turns and translation; grid false when it stands off the grid), for the manifest.
            # Pieces of other maps: each copy's donor ({package, sha256}; None for the map's own). The Build stages
            # them in the map before the copies are made (tools/bake/transplant.py).
            if any(c.get('donor') for c in copies):
                copy['donors'] = [c.get('donor') for c in copies]
            # Copies the Build has not been tried on (untried()): it leaves them out if it can't make them.
            if any(c.get('untried') for c in copies):
                copy['untried'] = [bool(c.get('untried')) for c in copies]
            if any(c.get('assembly') for c in copies):
                copy['families'] = [c.get('family') or '' for c in copies]
                copy['assemblies'] = [c.get('assembly') or '' for c in copies]
                copy['assemblyMoves'] = sorted(self.moves, key=lambda m: m['id'])
            # Pieces' flags (piece flags plan): each copy's request (None for one without), written by the Build's writer
            # once the copy is made, from the package's own settings.
            if any(c.get('flags') for c in copies):
                copy['flags'] = [c.get('flags') for c in copies]
            # Fracturing walls made from numbers (custom geometry plan, section 0): each copy's request (None for one
            # without), made by the Build's writer on the copy (tools/bake/frac_walls.py).
            if any(c.get('generated') for c in copies):
                copy['generated'] = [c.get('generated') for c in copies]
            # (and the donors of their faces that show a side of another look: the wall faces from any look plan)
            if any(c.get('faceDonors') for c in copies):
                copy['faceDonors'] = [c.get('faceDonors') for c in copies]
            # (and the game materials named on their zones, by slot: zone_edits.py)
            if any(c.get('materialSlots') for c in copies):
                copy['materialSlots'] = [c.get('materialSlots') for c in copies]
            # A moved piece of the map's broken by blasts (E6): each copy's (None for one without), on its clone.
            if any(c.get('blasts') for c in copies):
                copy['blasts'] = [c.get('blasts') for c in copies]
            # (and those asked to break further in battle, roofs and floors the game keeps whole)
            if any(c.get('breaksFurther') for c in copies):
                copy['breaksFurther'] = [bool(c.get('breaksFurther')) for c in copies]
            # Props built broken (the broken props plan, S21): each copy's state (None for one without), written on its
            # clone by the Build (tools/bake/prop_state.py).
            if any(c.get('state') for c in copies):
                copy['states'] = [c.get('state') for c in copies]
            if any('durability' in c for c in copies):
                copy['durability'] = [c.get('durability') for c in copies]
            # Pieces sized or mirrored (research/editor-contracts.md section 19): each copy's multiplier over its donor's
            # scale (None for none), written into its clone's DrawScale3D by the Build (native_copy.clone_assembly).
            if any(c.get('sizeBy') for c in copies):
                copy['sizes'] = [c.get('sizeBy') for c in copies]
            # Copies listed with the floor they stand in though they collide with nothing (F-148): the Build's rule
            # skips its collision test for them (tools/bake/buildings.py rule, forced)
            if any(c.get('hidesWithFloor') for c in copies):
                copy['hidesWithFloor'] = [bool(c.get('hidesWithFloor')) for c in copies]
            # Ladders: each ladder copy's foot tile and linked top tile (None for other copies); the Build rebuilds the top
            # tile first, so the climb keeps both its links (plan section 5.2).
            if any(c.get('ladder') for c in copies):
                copy['ladders'] = [c.get('ladder') for c in copies]
            # Break groups (the user's groups with "break together"): a number per copy, 0 for none.
            if self.group_edits.break_copies:
                copy['breakGroups'] = [self.group_edits.break_copies.get(c['member'], 0) for c in copies]
            # a made wall's break group: the group's pieces its columns list (frac_walls.group_columns)
            if self.group_edits.break_walls:
                copy['wallGroups'] = [self.group_edits.break_walls.get(c['member'], 0) for c in copies]
            if self.group_edits.break_originals:
                copy['breakOriginals'] = sorted(self.group_edits.break_originals, key=lambda o: (o['group'], o['name']))
            copy['extra'] = ['bLogTiles=False']
            objects.append(copy)
        elif self.group_edits.break_originals:
            # no copy to carry them: the map's own pieces that break with a cover block of their group
            objects.append(dict(type='breakOriginals',
                                originals=sorted(self.group_edits.break_originals, key=lambda o: (o['group'], o['name']))))
        hides = sorted(self.hides, key=lambda h: h['name'])
        if hides:
            # The hider's own place doesn't matter in exact mode: the middle of what it hides, at its lowest point.
            loc = union([h['box'] for h in hides])
            objects.append(dict(type='hide', exact=True, location=[tidy((loc[0] + loc[1]) / 2), tidy((loc[2] + loc[3]) / 2), tidy(loc[4])],
                                alsoHide=[h['name'] for h in hides], labels=[h['label'] for h in hides],
                                boxes=[[tidy(v, 3) for v in h['box']] for h in hides]))
        if any(self.light_edits.ops.values()):
            # Light edits (plan 9.5): made in the map by the Build's writer (native_split moves them there)
            ops = self.light_edits.ops
            objects.append(dict(type='lights', deletes=sorted(ops['deletes'], key=lambda d: d['name']),
                                changes=sorted(ops['changes'], key=lambda d: d['name']),
                                adds=sorted(ops['adds'], key=lambda d: d['name']),
                                area=sorted(ops['area'], key=lambda d: (d['light'], d['op'], d['name']))))
        if self.covers:
            # cover blocks (cover_add): made in the map by the Build's writer (native_split moves them there)
            objects.append(dict(type='covers', blocks=sorted(self.covers, key=lambda c: c['name'])))
        # invisible ladders (ladder_edits): made in the map by the Build's writer too
        ladder_object = self.ladder_edits.spec_object()
        if ladder_object:
            objects.append(ladder_object)
        for kind, key in EFFECT_LANES:
            ops = self.effect_edits.ops[kind]
            if any(ops.values()):
                # effects, sounds and lens flares (the effects and sounds plan, Part D): moved in place, deleted from
                # the level's list and copied in the map by the Build's writer (native_split moves them there)
                objects.append(dict(type=key, moves=sorted(ops['moves'], key=lambda d: d['name']),
                                    deletes=sorted(ops['deletes'], key=lambda d: d['name']),
                                    copies=sorted(ops['copies'], key=lambda d: d['name']),
                                    values=sorted(ops['values'], key=lambda d: d['name'])))
        spawn_ops = self.spawn_edits.ops
        if any(spawn_ops.values()):
            # the base map's spawn points moved or given values (the editor spawns plan, SP6): made in the map by the
            # Build's writer (native_split moves them there; tools/bake/native_spawns.py)
            objects.append(dict(type='spawns', moves=sorted(spawn_ops['moves'], key=lambda d: d['name']),
                                values=sorted(spawn_ops['values'], key=lambda d: d['name']),
                                deletes=sorted(spawn_ops['deletes'], key=lambda d: d['name']),
                                copies=sorted(spawn_ops['copies'], key=lambda d: d['name'])))
        if self.flag_edits.edits:
            # the map's own pieces whose flags change where they stand (piece flags plan): written in the map by the
            # Build's writer (native_split moves them there), each with its box for the tiles it rebuilds
            # (and the map's ladders near them, whose top tiles the Build rebuilds first)
            near = self.floor_edits.flag_ladders()
            objects.append(dict(type='pieceFlags', pieces=sorted(self.flag_edits.edits, key=lambda e: e['name']),
                                **({'ladders': near} if near else {})))
        if self.floor_edits.floor_listings:
            # the map's own pieces, where they stand, listed with the floor they stand in though they collide with
            # nothing (F-148): their building floors' lists grow in the map (native_split moves them there)
            objects.append(dict(type='floorListings', pieces=sorted(self.floor_edits.floor_listings, key=lambda e: e['name'])))
        if self.state_edits.edits:
            # the map's own props built broken where they stand (the broken props plan, S21): their state's look written
            # on them in the map by the Build's writer (native_split moves them there; tools/bake/prop_state.py)
            objects.append(dict(type='pieceStates', pieces=sorted(self.state_edits.edits, key=lambda e: e['name'])))
        # A car's state can remove an individual part after its durability was read.
        durable = [dict(name=short(actor), target=actor, durability=value)
                   for actor, value in sorted(self.state_edits.durability.items()) if actor not in self.originals_gone]
        if durable:
            objects.append(dict(type='pieceDurability', pieces=durable))
        if self.blast_edits:
            # the map's own fracturing pieces broken where they stand (custom geometry editing plan, E6): their
            # components' painted fragments written in the map by the Build's writer (native_split moves them there)
            objects.append(dict(type='pieceBlasts', pieces=sorted(self.blast_edits, key=lambda e: e['name'])))
        if self.building_edits.new_buildings:
            # buildings made from nothing: made in the map by the Build's writer (native_split moves them there)
            objects.append(dict(type='buildings', buildings=self.building_edits.new_buildings))
        if self.building_edits.edits:
            # the map's own buildings changed or deleted: edited in place by the Build's writer (buildings.edit)
            objects.append(dict(type='buildingEdits', edits=self.building_edits.edits))
        name = re.sub(r'[^\x20-\x7E]|"|\|', '', self.doc.get('name') or '').strip() or 'variant'
        # A cleared map's records stream none of LWR's patch levels (mission_edits' drop_patches, KB-23), so the Build
        # makes no copy of one either.
        drop = self.mission_edits.drop_patches
        if drop:
            self.stream_hides = {k: v for k, v in self.stream_hides.items() if not mapsini.is_patch(k)}
        # (and the levels the project switches off, the spec's dropStreams: none of their edits are built, rule 5)
        off = set(self.patch_edits.dropped()) | ({k for k in self.patch_edits.levels()} if drop else set())
        if off:
            self.stream_hides = {k: v for k, v in self.stream_hides.items() if k not in off}
        moves = {k: v for k, v in self.stream_moves.items() if k not in off}
        # The streamed patches' pieces the Build takes out of its copies of them ({stream: [actor]}): a moved or
        # deleted ladder's helpers (G6), Long War's hidden cover blocks whose pieces are all deleted or moved (KB-39),
        # and the patch levels' parts and areas the project deletes (the patch levels plan, Part D).
        extra = dict(streamHides={k: sorted(v) for k, v in sorted(self.stream_hides.items())}) if self.stream_hides else {}
        if drop:
            extra['dropPatches'] = True
        if self.mission_edits.cues:
            extra['baseCues'] = [self.mission_edits.cues[k] for k in sorted(self.mission_edits.cues)]
        # Long War's patch levels' areas placed and sized, the changes that go with a part, the levels switched off
        # (patch_edits.spec: streamAreas, streamScripts, dropStreams)
        extra.update(self.patch_edits.spec())
        # the missions' levels in which a clear of the triggers takes what only speaks (the fixes batch plan, C2): the
        # Build copies each with it taken
        if self.mission_edits.stream_clears:
            extra['streamClears'] = list(self.mission_edits.stream_clears)
        # a mission's objects moved in their streams (Part E): {stream: [move]}, moved in place in the stream's copy; and
        # a patch level's pieces and ladders (kind 'patch')
        if moves:
            extra['streamMoves'] = {k: sorted(v, key=lambda m: m['actor']) for k, v in sorted(moves.items())}
        # a mission level's objects given values and its arrays added (the EXALT missions plan, Part F): set and cloned
        # in the level's copy
        extra.update(self.stream_edits.spec())
        # the parts the project cleared (the clear-by-parts plan, section 4): the Build's clear_level takes out of each
        # what the editor never showed, a part that keeps the outside leaving what stands outside the play area
        # (`keepOutside`: the box), and the Pieces part puts one rebuild volume over the grid as the project has it
        # (the grid as the project has it is the Pieces part's, which needs one: cleared_mark; the others go without).
        # Long War's patch levels' part takes nothing out of the map: it is the records' dropPatches alone (above)
        parts = {k: v for k, v in self.mission_edits.parts.items() if k != 'patches'}
        if parts:
            box = self.mission_edits.outside_box() if any(parts.values()) else None
            grid = self.mission_edits.stage_grid or list(((self.scene.get('tileGrid') or {}).get('dimensions') or [])[:3])
            extra['cleared'] = dict(**({'grid': grid} if grid else {}),
                                    parts={k: (dict(keepOutside=box) if keep and box else {}) for k, keep in parts.items()})
            if self.building_edits.keep_volumes:
                extra['cleared']['keepVolumes'] = sorted(self.building_edits.keep_volumes)
        # the effects the map's pieces carry (export 23; tools/bake/native_effects.py): each follows its piece's move,
        # copy or delete in the Build ({piece: [effect]}, short names), but for one the project moves, deletes or
        # detaches itself (the effects and sounds plan, Part C: a record of its own takes it from its piece)
        carried = {}
        for e in self.scene.get('effects') or []:
            if e.get('carriedBy') and e['actor'] not in self.effect_edits.own:
                carried.setdefault(e['carriedBy'].rsplit('.', 1)[-1], []).append(e['actor'].rsplit('.', 1)[-1])
        if carried:
            extra['carriedEffects'] = {k: sorted(v) for k, v in sorted(carried.items())}
        if self.group_edits.break_effects:
            extra['breakEffects'] = self.group_edits.break_effects
        if self.group_edits.effect_copy_groups:
            extra['effectCopyGroups'] = self.group_edits.effect_copy_groups
        # the project's landing zones (section 4): the variant's LZArray lines, and the map's own landings moved
        # the project's spawn rules (spawns plan, SP8): the Build writes the variant's ExcludeMaps line
        if self.mission_edits.spawn_rules:
            extra['spawnRules'] = dict(self.mission_edits.spawn_rules)
        # the map's background sound (schema 5): its script's sound given another cue, none or another volume
        if self.effect_edits.background:
            extra['backgroundSound'] = dict(self.effect_edits.background)
        # the diagonal cover the project marks (schema 7): the Build writes each mark and each tile it takes it from
        if self.diagonal_edits.lane:
            extra['diagonalCover'] = self.diagonal_edits.lane
        # the map's fog and post-process members the project changes: the Build writes them on its WorldInfo
        if self.atmosphere_edits.lane:
            extra['atmosphere'] = self.atmosphere_edits.lane
        # the project's time of day: the Build writes the sun or moon and the sky light in place (native_lights.apply_sun)
        if self.light_edits.sun:
            extra['sun'] = self.light_edits.sun
        # the deleted pieces the map's Kismet names: the Build empties its references to them (kismet_cut.py)
        if self.kismet_cuts:
            extra['kismetCuts'] = sorted(set(self.kismet_cuts))
        if self.mission_edits.zones is not None:
            extra['landingZones'] = dict(zones=self.mission_edits.zones,
                                         own=spawns.own_slots(self.mission_edits.zones, self.mission_edits.own_count),
                                         ownLandings=self.mission_edits.own_count,
                                         # the landings no zone holds, by their prefabs: the Build takes them out
                                         **({'takenOut': self.mission_edits.taken_out} if self.mission_edits.taken_out else {}))
        # the map's one Skyranger (skyranger_edits.py): the grounded Skyrangers taken out, the one kept, its place set by
        # hand and its flight
        if self.skyranger_edits.lane:
            extra['skyranger'] = self.skyranger_edits.lane
        # the effects and sounds the breaking models play, each with a map that holds it: the Build brings those the map
        # lacks (model_breaking.py, transplant.stage_edit)
        if self.model_edits.breaking.plays:
            extra['breakAssets'] = self.model_edits.breaking.assets()
        return dict(
            **extra,
            name=self.out['patch'], base='',
            map=dict(name=self.map, origin=self.origin, shipAs=self.out['shipAs'],
                     displayName='%s (%s) |0' % (self.out['shipAs'], name[:80]), streamSlot='free'),
            nameBase=NAME_BASE,
            editor=dict(compiler=COMPILER_VERSION, project=self.doc.get('id'), revision=self.doc.get('revision'),
                        sourceSha256=self.doc['source']['sha256']),
            objects=objects)

    def has_edits(self):
        if 'loadoutArea' in self.doc:
            return True
        return any(self.doc.get(k) for k in ('overrides', 'added', 'areaLightBindings', 'buildings', 'cleared',
                                             'landingZones', 'stage', 'spawnRules', 'backgroundSound', 'lwrMapInfo',
                                             'mapIdentity', 'blankBase', 'starterSurface',
                                             'diagonalCover', 'atmosphere', 'sun', 'skyranger', 'patches', 'exaltCleanup'))

    # ---------------------------------------------------------------- the mission family's, by name
    def stage(self):
        """The project's larger grid (MissionEdits.stage), kept on the compiler for the tests that call it by name."""
        return self.mission_edits.stage()

    def cleared_mark(self):
        """The project's clear (MissionEdits.cleared_mark), kept on the compiler for a test that calls it by name."""
        return self.mission_edits.cleared_mark()

    # ---------------------------------------------------------------- the floor family's, by name
    def cursor_storeys(self):
        """The cursor's floors of the map (FloorEdits.cursor_storeys), kept on the compiler for the tests that call it
        by name."""
        return self.floor_edits.cursor_storeys()

    def added_floors(self):
        """The floor the project's copies are expected to give (FloorEdits.added_floors), kept on the compiler for the
        tests and an example's generator that call it by name."""
        return self.floor_edits.added_floors()

    def floor_now(self):
        """The map's saved floor tiles whose piece is still where it was (FloorEdits.floor_now), kept on the compiler
        for a test and the examples' generators that call it by name."""
        return self.floor_edits.floor_now()

    def floor_kept_off(self):
        """The map's own pieces whose Floor the project's flags keep off (FloorEdits.floor_kept_off), kept on the
        compiler for a test that calls it by name."""
        return self.floor_edits.floor_kept_off()

    def run(self):
        spec = None
        if self.check_document():
            self.mission_edits.identity_mark()
            problem = light_metadata_problem(self.scene) if self.has_edits() else None
            if problem:
                self.error('export-version', problem, minimum=EXPORT_MINIMUM)
        if not self.errors and self.map is not None:
            self.index_export()
            self.mission_edits.cleared_mark()
            self.patch_edits.patches_mark()
            self.mission_edits.spawn_rules_mark()
            self.mission_edits.map_info_mark()
            self.effect_edits.background_sound_mark()
            self.atmosphere_edits.check()
            self.light_edits.sun_mark()
            self.overrides()
            self.hide_cover_helpers()
            self.patch_edits.finish()
            self.added()
            self.floor_edits.mark_listed_copies()
            self.made_edits.join_made_walls()
            self.made_edits.made_walls_stacked()
            self.made_edits.made_wall_openings()
            self.light_edits.derive_area_lights()
            self.group_edits.groups()
            self.group_edits.cut_groups()
            self.mission_edits.stage()
            self.floor_edits.ladder_climbs()
            self.floor_edits.floor_headroom()
            self.building_edits.buildings()
            self.floor_edits.floor_listing_notes()
            self.made_edits.made_slabs_in_floors()
            self.made_edits.made_slab_cursors()
            self.made_edits.made_tilted()
            self.made_edits.made_slab_tiles()
            self.made_edits.made_slabs_under_map_pieces()
            self.mission_edits.landing_zones()
            self.skyranger_edits.check()
            self.mission_edits.missions_check()
            self.stream_edits.exalt_check()
            self.stream_edits.donors()
            self.stream_edits.cleanup_note()
            self.mission_edits.stage_outside()
            self.floor_edits.diagonal_cover()
            self.diagonal_edits.marks()
            # A moved original can also be another copy's template; only one hide per actor.
            seen = set()
            self.hides = [h for h in sorted(self.hides, key=lambda h: (h['name'], h['label'])) if not (h['name'] in seen or seen.add(h['name']))]
            if not self.errors:
                spec = self.spec()
        left_out = sorted(self.left_out, key=lambda e: (e.get('record') or '', e['code']))
        report = dict(compiler=COMPILER_VERSION, ok=not self.errors, project=self.doc.get('id'), revision=self.doc.get('revision'),
                      leftOut=left_out,
                      counts=dict(moved=sum(e['kind'] == 'move' for e in self.entities), deleted=sum(e['kind'] == 'delete' for e in self.entities),
                                  added=sum(e['kind'] == 'add' for e in self.entities), errors=len(self.errors), warnings=len(self.warnings),
                                  leftOut=len(self.left_out),
                                  lights=dict(deleted=len(self.light_edits.ops['deletes']), added=len(self.light_edits.ops['adds']),
                                              changed=len(self.light_edits.ops['changes']), area=len(self.light_edits.ops['area'])),
                                  **{key: dict(moved=len(self.effect_edits.ops[kind]['moves']),
                                               deleted=len(self.effect_edits.ops[kind]['deletes']),
                                               added=len(self.effect_edits.ops[kind]['copies']),
                                               valued=len(self.effect_edits.ops[kind]['values'])
                                               + sum(1 for c in self.effect_edits.ops[kind]['copies'] if c.get('values')))
                                     for kind, key in EFFECT_LANES},
                                  spawns={k: len(self.spawn_edits.ops[op]) for k, op in (
                                      ('moved', 'moves'), ('valued', 'values'), ('added', 'copies'), ('deleted', 'deletes'))},
                                  flags=dict(self.flag_edits.counts, inPlace=len(self.flag_edits.edits),
                                             onCopies=sum(1 for c in self.copies if c.get('flags')))),
                      errors=self.errors, warnings=self.warnings, notes=self.notes,
                      # placed models and the assets they were made from (model_edits; the asset library plan, 7.1)
                      **self.model_edits.report(),
                      # game materials named on the made pieces' zones, a row a zone (zone_edits.py)
                      **self.zone_edits.report(),
                      stageGrid=self.mission_edits.stage_grid,
                      cleared={k: (dict(keepOutside=True) if keep else {}) for k, keep in self.mission_edits.parts.items()}
                      or None, landingZones=self.mission_edits.zones,
                      ownLandings=self.mission_edits.own_count, spawnRules=self.mission_edits.spawn_rules,
                      backgroundSound=self.effect_edits.background,
                      # Packaging adds the weather controller after lighting, outside the native edits.
                      **({'rain': True} if self.doc.get('rain') is True else {}),
                      # what Long War Rebalance is told of the map (schema 6): the Build writes the variant's MapInfo
                      # lines from it (it changes nothing in the map, so the spec does not carry it)
                      lwrMapInfo=self.mission_edits.map_info,
                      **({'mapIdentity': self.mission_edits.identity} if self.mission_edits.identity is not None else {}),
                      **({'loadoutArea': self.doc['loadoutArea']} if 'loadoutArea' in self.doc else {}),
                      # the diagonal cover the project marks (schema 7): how many marks and tiles taken from the map
                      **({'diagonalCover': dict(self.diagonal_edits.counts)} if self.diagonal_edits.lane else {}),
                      # the map's fog and post-process members the project changes: how many of each
                      **({'atmosphere': dict(self.atmosphere_edits.counts)} if self.atmosphere_edits.lane else {}),
                      # the project's time of day: its time, the TimeOfDay the Build writes in the variant's records
                      # (it changes nothing in the map, so the spec's `sun` does not carry it) and whether it turns the
                      # sun or moon
                      **({'sun': dict(self.light_edits.sun_report)} if self.light_edits.sun_report else {}),
                      # the map's one Skyranger: where it stands and how that is reckoned, its flight and the base
                      # map's, whether it stays, the grounded Skyrangers taken out
                      **({'skyranger': dict(self.skyranger_edits.report)} if self.skyranger_edits.report else {}),
                      # Long War's patch levels: the levels off, the parts and areas edited, the changes that go with a
                      # part (patch_edits.report)
                      **({'patches': self.patch_edits.report()} if self.map is not None and self.patch_edits.report() else {}),
                      missions=self.mission_edits.missions_kept()[0] if self.map is not None else None,
                      buildings=[dict(id=b['id'], name=b['name'], kind=b['kind'], floors=len(b['floors']),
                                      **({'cursorFloors': True} if b.get('cursorFloors') else {}))
                                 for b in self.building_edits.new_buildings],
                      mapBuildings=[dict(id=e['id'], actor=e['actor'], **({'deleted': True} if e['deleted'] else
                                                                           dict(floors=len(e['floors']), moved=e['moved'])))
                                    for e in self.building_edits.edits],
                      entities=sorted(self.entities, key=lambda e: (e['kind'], e.get('op') or '', e.get('target') or e.get('entity'),
                                                                    e.get('ownerEntity') or '')),
                      groups=self.group_edits.report, assemblies=sorted(self.moves, key=lambda m: m['id']),
                      families=sorted(f for f in FAMILIES if self.builds(f)),
                      donors=[dict(d, pieces=sorted(d['pieces'])) for _, d in sorted(self.donor_report.items())])
        return spec, report


def compile_project(doc, scene, enable=(), library=None, foreign=(), assets=None, materials=None):
    """(spec or None, report) for a project document and the export of its source map. `enable`: families to build
    although FAMILIES doesn't yet (an experiment's build). `library` (a Library): where pieces of other maps come
    from; `foreign`: families whose pieces from other maps build although FOREIGN_FAMILIES doesn't list them. The document
    is left as it was: the compiler works on a copy (it writes the Build's request versions into its records: a rock's
    moved points and a plain piece; a caller that compiled and then saved the same document saved those, which the
    compiler refuses, EXP-84). `assets`: the build's captured assets (asset_pins.Pins) its placed models are made from.
    `materials`: the build's capture of the game materials its made pieces name (material_source.capture)."""
    return Compiler(copy.deepcopy(doc), scene, enable, library, foreign, assets, materials).run()


def stream_only(spec):
    """The spec as a plain streamed patch: the base map is shipped by something else, a relit variant of it
    (tools/bake/relight.py, deployed by tools/bake/deploy_fixture.py --stream, EXP-17), so `map` keeps only the base
    map's name and origin, and patchtool ships no copy of its own. Its tile seeds go into that variant
    (`map.seedExternally`; deploy_fixture.py --seed-plan), not into the lab's base map."""
    out = dict(spec)
    out['map'] = dict(name=spec['map']['name'], origin=spec['map']['origin'], seedExternally=True)
    out['editor'] = dict(spec['editor'], streamOnly=True)
    return out


class ExportMissing(LookupError):
    """No usable export of a project's source map in the viewer cache (find_export). `code` is what a failed Build
    says for it (build.py's "build failed code:" line, the build job's errorCode), so the page offers Prepare by it,
    never by the message's words (review finding 55)."""
    code = 'export-missing'


def find_export(cache, doc, minimum=EXPORT_MINIMUM, *, imported=None, game=None):
    """The export (scene.json) of the project's source map in a viewer cache and its data: one with the project's
    SHA-256 (the cache names folders <first 16 hex digits>-v<exporter version>-map, and a later export of the same
    version <...>-map-<suffix>: export.py publishes beside an existing one) and exporter version `minimum` or
    newer (export 18 has the light data every edit needs: plan 4.1), preferring the exporter version the project was
    edited on among those, then the newest. A project edited on an older export takes the newest that qualifies.
    A candidate whose scene.json can't be read whole, or is not a scene of that package, version and scope
    (catalogue.read_scene: the check the map list and the cache's pruning make too), is passed over for the next one
    (review finding 17). ExportMissing when none qualifies."""
    import catalogue
    src = doc.get('source') or {}
    sha = str(src.get('sha256') or '')
    folder = Path(cache) / str(src.get('map'))
    # A version 1 starter's old scene has the same source digest but no landing.
    # The editor and mapmaker must both prepare it before attempting a compile.
    if 'blankBase' in doc:
        import new_map
        if not new_map.problem(doc['blankBase'], src):
            try:
                path = new_map.prepared(cache, dict(name=src['map'], sha256=sha))
                if path:
                    entry, data = catalogue.read_scene(path)
                    if entry['sha256'] == sha and data['exporterVersion'] >= minimum:
                        return path / 'scene.json', data
            except (OSError, ValueError, new_map.ProjectError):
                pass
        raise ExportMissing('The New map landing is not prepared. Open the project or run mapmaker prepare --blank <key>.')
    import council_pairs
    name = src.get('map')
    try:
        current, key = catalogue.local_source(cache, name, imported, game)
    except OSError as error:
        raise ExportMissing('The imported map cannot be verified. Prepare it again.') from error
    if key == '' or (current and current != sha):
        raise ExportMissing('The imported map has changed or is missing. Restore the project source and prepare it again.')
    if council_pairs.selected(doc.get('missions')):
        minimum = max(minimum, 63)
    paired = bool(council_pairs.pair(src.get('map'))[0])
    try:
        selected = catalogue.read_map(cache, name, sha, key, minimum=minimum,
                                      preferred=src.get('exporterVersion'), paired=paired)
    except OSError as error:
        raise ExportMissing('The prepared map folder could not be read.') from error
    if selected:
        return selected
    if key is not None:
        raise ExportMissing(f'No prepared export matches the current records of {name}: prepare the map again.')
    raise ExportMissing('no export of %s with SHA-256 %s at version %d or newer in %s: prepare the map (re-export it: the '
                        'map browser\'s Prepare, or python tools/viewer/viewer.py export '
                        '"<game>/XEW/XComGame/CookedPCConsole/%s.upk" --scope map) and restart the editor'
                        % (src.get('map'), sha, minimum, folder, src.get('map')))


def write_json(path, value):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(value, indent=2) + '\n')


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('project', help='project.json')
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument('--cache', help='the viewer cache, to find the export by its SHA-256')
    g.add_argument('--export', help='the export (scene.json) of the source map')
    a.add_argument('--out', required=True, help='the patchtool spec to write')
    a.add_argument('--report', help='the report to write (default: next to the spec, <spec>-report.json)')
    a.add_argument('--stream-only', action='store_true',
                   help='a plain streamed patch, without shipAs: a relit variant ships the map (EXP-17)')
    a.add_argument('--family', action='append', default=[], choices=sorted(FAMILIES), metavar='FAMILY',
                   help='build this family although it isn\'t switched on yet (an experiment); repeat for more')
    a.add_argument('--game', help='the game install, for pieces of other maps (with --cache: the library is there)')
    a.add_argument('--imported', help='library of imported maps, to verify their prepared records with --cache')
    a.add_argument('--foreign-family', action='append', default=[], choices=sorted(FAMILIES) + ['check'], metavar='FAMILY',
                   help='build this family\'s pieces from other maps although it isn\'t switched on yet; repeat')
    args = a.parse_args(argv)
    with open(args.project, encoding='utf-8') as f:
        doc = json.load(f)
    if args.export:
        export = Path(args.export)
        with open(export, encoding='utf-8') as f:
            scene = json.load(f)
    else:
        try:
            export, scene = find_export(args.cache, doc, game=args.game, imported=args.imported)
        except ExportMissing as error:
            print('not compiled: %s' % error)
            return 1
    library = Library(args.cache, args.game, args.imported) if args.cache and args.game else None
    spec, report = compile_project(doc, scene, args.family, library, args.foreign_family)
    report['export'] = str(export)
    out = Path(args.out)
    rep = Path(args.report) if args.report else out.with_name(out.stem + '-report.json')
    write_json(rep, report)
    for d in report['errors']:
        print('error: %s%s' % ('%s: ' % (d.get('entity') or d.get('target') or d.get('record')) if d.get('record') else '', d['message']))
    for d in report['warnings']:
        print('warning: %s%s' % ('%s: ' % (d.get('entity') or d.get('target') or d.get('record')) if d.get('record') else '', d['message']))
    c = report['counts']
    if spec is None:
        print('not compiled: %d error(s); report %s' % (c['errors'], rep))
        return 1
    if args.stream_only:
        spec = stream_only(spec)
    write_json(out, spec)
    lights = c['lights']
    print('compiled %s revision %s: %d moved, %d deleted, %d added; lights: %d changed, %d deleted, %d added, %d area; '
          '%d warning(s); spec %s, report %s'
          % (doc.get('name'), doc.get('revision'), c['moved'], c['deleted'], c['added'], lights['changed'],
             lights['deleted'], lights['added'], lights['area'], c['warnings'], out, rep))
    return 0


if __name__ == '__main__':
    sys.exit(main())
