// The page's side of tests/twin_constants.json (review finding 55): constants the page and Python each write, pinned in
// one file both sides' tests read (test_twin_constants.py checks Python's), as limits.json is.
// Run: node tools/viewer/tests/twin_constants_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { LIGHT_LIMITS } from '../web/light_rules.js';
import { VALUE_LIMITS } from '../web/effects_rules.js';
import { FRAC_WALL, END_INSETS, WALL_ROOM } from '../web/walls.js';
import { FRAGMENTS } from '../web/wall_body.js';
import { GROUND, ROCK_SEEDS } from '../web/ground.js';
import { EVAC_SIZE, GROUND as LANDING_GROUND, INSIDE_BACK, OFFSETS, SOLDIERS } from '../web/spawns.js';
import { QUARTER } from '../web/constants.js';
import { SHIPS } from '../web/missions_panel.js';
import { MAP_INFO } from '../web/missions.js';
import { SOFT } from '../web/piece_categories.js';
import { LISTED_CLASSES } from '../web/floors.js';
import { END_LIFT, FLOOR_THICK, FOOT_BACK, HEADROOM, PATH_OVER, TOP_REACH, TURN } from '../web/ladders.js';
import { LADDER_MAX, LADDER_TYPES, LADDER_VERSIONS } from '../web/ladder_path.js';
import { SCHEMA_VERSION as PROJECT_VERSION } from '../web/project.js';
import { SCHEMA_VERSION as PREFAB_VERSION } from '../web/prefabs.js';
import { MATERIALS_MOST } from '../web/made_shells.js';
import { GAME_CAMERA } from '../web/game_camera.js';
import { LIGHT_BRIGHTNESS, LIGHT_RADIUS } from '../web/asset_stage_rules.js';

const twin = JSON.parse(readFileSync(new URL('./twin_constants.json', import.meta.url), 'utf8'));

assert.deepEqual(LIGHT_LIMITS, twin.lightRanges);
assert.deepEqual({ scale: VALUE_LIMITS.scale, radiusMax: VALUE_LIMITS.radius[1], volumeMax: VALUE_LIMITS.volume[1],
                   pitch: VALUE_LIMITS.pitch, parameterMax: VALUE_LIMITS.parameter }, twin.effectValues);
// (a sound's radius and volume go from 0, as the compiler's checks do)
assert.deepEqual([VALUE_LIMITS.radius[0], VALUE_LIMITS.volume[0]], [0, 0]);
assert.deepEqual({ minLength: FRAC_WALL.minLength, maxLength: FRAC_WALL.maxLength }, twin.madeWall);
assert.deepEqual(END_INSETS, twin.endInsets);
// (a made wall's Fragments choice: tools/bake/wall_fragments.py PRESETS, stage M3b)
assert.deepEqual(FRAGMENTS, twin.wallFragments);
// the box round a tile's centre a wall standing over it fills to take it (F-146: made_edits.py WALL_ROOM)
assert.deepEqual(WALL_ROOM, twin.wallRoom);
const { sloped, ...ground } = twin.ground;
assert.deepEqual({ maxTiles: GROUND.maxTiles, maxHeight: GROUND.maxHeight, rockSeeds: ROCK_SEEDS, steep: GROUND.steep }, ground);
assert.ok(Math.abs(GROUND.sloped - sloped) < 1e-9, GROUND.sloped);
assert.deepEqual({ quarter: QUARTER, ground: LANDING_GROUND, insideBack: INSIDE_BACK, offsets: OFFSETS, soldiers: SOLDIERS, evacSize: EVAC_SIZE },
                 twin.landing);
assert.deepEqual(SHIPS.map(([value]) => value), twin.ships);
assert.deepEqual(SOFT, twin.softFamilies);
assert.deepEqual([...LISTED_CLASSES], twin.listedClasses);
// a ladder's climb ends (ladders.py ends) and the floor the project's flat pieces give (compiler_tables.py)
assert.deepEqual({ topReach: TOP_REACH, footBack: FOOT_BACK, endLift: END_LIFT, turn: TURN, floorThick: FLOOR_THICK,
                   headroom: HEADROOM, pathOver: PATH_OVER }, twin.ladders);
// an invisible ladder's record (ladder_edits.py): its recipe versions, its animations and the most height it holds
assert.deepEqual({ versions: [...LADDER_VERSIONS], types: [...LADDER_TYPES], max: LADDER_MAX }, twin.invisibleLadder);
// what Long War Rebalance is told of a map: the project's keys with LWR's keys and values (missions.py MAP_INFO)
assert.deepEqual(MAP_INFO, twin.lwrMapInfo);
assert.deepEqual(Object.keys(MAP_INFO), Object.keys(twin.lwrMapInfo));
// the document versions the page saves (projects.py and prefabs.py read and save the same)
assert.deepEqual({ project: PROJECT_VERSION, prefab: PREFAB_VERSION }, twin.schemaVersions);
// the most materials the page asks of a map in one request: the most library.py materials takes (review finding 22)
assert.equal(MATERIALS_MOST, twin.skinMaterialsMost);
// the game's battle camera (game_camera.js; tools/shapes/sheets.py reads the same script defaults)
assert.deepEqual({ ...GAME_CAMERA, direction: [...GAME_CAMERA.direction], zoom: [...GAME_CAMERA.zoom] }, twin.gameCamera);
// a Bake preview's test light (asset_stage_rules.js; bake_preview.py's stage_of holds the same bounds)
assert.deepEqual({ lightBrightness: [...LIGHT_BRIGHTNESS], lightRadius: [...LIGHT_RADIUS] }, twin.bakeStage);
console.log('twin_constants_test: ok');
