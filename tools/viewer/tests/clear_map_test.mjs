// Clear map, the ground grid and landing zones (private/plans/done/clear-map-plan.md): the project records
// (project.js) and the page's plain functions. Run: node tools/viewer/tests/clear_map_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { validLandingZone, tidyLandingZone, sortState, stateKey, validStage, stageMax, stageMin, startupAdvice } from '../web/project.js';

for (const [grid, code] of JSON.parse(readFileSync(new URL('./startup_grid_cases.json', import.meta.url)))) {
  const message = startupAdvice(grid);
  assert.equal(Boolean(message), Boolean(code), grid.join(' × '));
  if (code) for (const word of [grid.join(' × '), 'LWR', 'crash', 'Quick', 'roof']) assert.ok(message.includes(word), message);
}

// ---- C1: the records
const zone = { id: 'z1', location: [719, -1681, 64], direction: 'north', kind: 'normal' };
assert.ok(validLandingZone(zone));
assert.ok(validLandingZone({ ...zone, other: 'Spare=(A=1,B="x,y")' }));
for (const other of ['X=1)\r\n[Evil]\r\nfoo=(Y=2', 'a\nb', 'a\u2028b', 'a\x00b', 'x'.repeat(4001)]) assert.ok(!validLandingZone({ ...zone, other }), JSON.stringify(other));
assert.ok(validLandingZone({ id: 'z2', location: [1, 2, 3], direction: 'west' }));             // kind defaults to normal
assert.ok(validLandingZone({ ...zone, kind: 'inside', missionType: 'eMission_Abduction', councilType: 'eFCMType_Extraction',
                             alternate: { location: [0, 0, 64], direction: 'east' }, lwr: false, other: 'Foo=1' }));
for (const bad of [null, [], { ...zone, id: '' }, { ...zone, location: [1, 2] }, { ...zone, location: [1, 2, NaN] },
                   { ...zone, direction: 'up' }, { ...zone, kind: 'outside' }, { ...zone, alternate: { location: [0, 0, 0] } }, { ...zone, lwr: true }, { ...zone, missionType: 'a b' },
                   { ...zone, alternate: [1] }, { ...zone, other: 3 }, { ...zone, extra: 1 }, { ...zone, ew: 1 }])
  assert.ok(!validLandingZone(bad), JSON.stringify(bad));
const zoneCases = JSON.parse(readFileSync(new URL('./zone_cases.json', import.meta.url), 'utf8'));
// the cases spawns.py valid_zone passes too (zone_cases.json, test_spawns.py; review finding 27)
{
  const { cases, legacy } = zoneCases;
  assert.ok(cases.length > 30);
  for (const c of cases) assert.equal(validLandingZone(c.zone), c.valid, c.why);
  // a zone saved before schema 18 as spawns.py ticked reads it, valid saved again (the Codex review)
  for (const c of legacy) {
    assert.ok(validLandingZone(c.zone), c.why);
    assert.deepEqual(tidyLandingZone(c.zone), c.read, c.why);
    assert.ok(validLandingZone(tidyLandingZone(c.zone)), c.why);
  }
}
assert.deepEqual(tidyLandingZone({ id: 'z2', location: [1.000001, 2, 3], direction: 'west' }),
                 { id: 'z2', location: [1, 2, 3], direction: 'west', kind: 'normal' });
assert.deepEqual(tidyLandingZone({ ...zone, lwr: false, missionType: '' }), { ...zone, lwr: false });
// sortState: the zones keep their order; a malformed one is carried in place; absent is null, an empty list is no zone
const odd = { id: 'odd', location: 'here' };
const sorted = sortState({ overrides: [], added: [], landingZones: [{ ...zone, id: 'b' }, odd, { ...zone, id: 'a' }] });
assert.deepEqual(sorted.landingZones.map(z => z.id), ['b', 'odd', 'a']);
assert.equal(sortState({ overrides: [], added: [] }).landingZones, null);
assert.deepEqual(sortState({ overrides: [], added: [], landingZones: [] }).landingZones, []);
// cleared is part of the state's key, and so are the zones: the parts cleared (schema 9), null for none; schema 1 to 8's
// `cleared: true` with its ticks reads as the same parts as schema 9 saying them
const plain = sortState({ overrides: [], added: [] });
assert.equal(plain.cleared, null);
assert.notEqual(stateKey(plain), stateKey(sortState({ overrides: [], added: [], cleared: true })));
assert.notEqual(stateKey(sortState({ overrides: [], added: [], cleared: { lights: {} } })),
                stateKey(sortState({ overrides: [], added: [], cleared: { lights: { keepOutside: true } } })));
assert.equal(stateKey(sortState({ overrides: [], added: [], cleared: true, clearKeepsTriggers: true })),
             stateKey(sortState({ overrides: [], added: [], cleared: { effects: {}, pieces: {}, lights: {} } })));
assert.deepEqual(sortState({ overrides: [], added: [], cleared: true, clearKeepsOutside: true }).cleared,
                 { pieces: { keepOutside: true }, lights: { keepOutside: true }, effects: { keepOutside: true }, triggers: { keepOutside: true } });
assert.ok(!('clearKeepsOutside' in plain) && !('clearKeepsTriggers' in plain));
assert.notEqual(stateKey(plain), stateKey(sortState({ overrides: [], added: [], landingZones: [] })));
assert.equal(stateKey(plain), stateKey(sortState({ overrides: [], added: [], cleared: false, landingZones: null })));
// a smaller grid and three numbers are valid stages (the compiler says where they may be used)
assert.ok(validStage({ grid: [20, 30, 4] }));
assert.ok(!validStage({ grid: [0, 30, 4] }));
assert.ok(validStage({ grid: [20, 30, 30] }));
assert.ok(!validStage({ grid: [20, 30, 31] }));
// up to 256 tiles a side (16 November 2026; 128 before)
assert.deepEqual(stageMax(), [256, 256, 30]);
assert.deepEqual(stageMin([54, 45, 12], false, false), [54, 45, 12]);
assert.deepEqual(stageMin([54, 45, 12], false, true), [1, 1, 1]);
assert.deepEqual(stageMin([54, 45, 12], true, false), [1, 1, 1]);
assert.ok(validStage({ grid: [256, 256] }) && !validStage({ grid: [257, 39] }));
assert.ok(validStage({ grid: [45, 256] }, [45, 203, 15]) && !validStage({ grid: [45, 257] }, [45, 203, 15]));   // TempleShip
// a map past the limits at its own size keeps its own as its limit on that axis (stageMax, mission_edits.py stage_max's
// twin; T-41: TempleShip, 45 by 203 by 15, snapped back while the limit was 128), and the project keeps it. A
// stand-in map 45 by 300 by 15 keeps the case.
const past = [45, 300, 15];
assert.deepEqual(stageMax(past), [256, 300, 30]);
assert.ok(!validStage({ grid: [46, 300] }));
for (const grid of [[46, 300], [256, 300], [45, 300, 30], [40, 150, 8]]) assert.ok(validStage({ grid }, past), JSON.stringify(grid));
for (const grid of [[257, 300], [45, 301], [45, 300, 31]]) assert.ok(!validStage({ grid }, past), JSON.stringify(grid));
assert.deepEqual(sortState({ overrides: [], added: [], stage: { grid: [46, 300], ground: false } }).stage, { grid: [46, 300], ground: false });
assert.equal(sortState({ overrides: [], added: [], stage: { grid: [46, 300.5] } }).stage, null);

// ---- C4: spawns.js, the twin of spawns.py
import { place, evacBox, zoneOfFrame, ownSlots, samePlace, startingZones, ownLandings, unheldActors, unheldLandings } from '../web/spawns.js';
const bar1 = { location: [719, -1681, 64], direction: 'north', kind: 'normal' };
assert.deepEqual(place(bar1).frame, { location: [719, -1681, 0], yaw: 0 });
assert.deepEqual(place({ location: [0, 0, 64], direction: 'east' }).soldiers[3], { location: [-288, 0, 48], yaw: 32768 });
assert.deepEqual(place({ location: [0, 0, 64], direction: 'north', kind: 'inside' }).soldiers[3].location, [0, 0, 48]);
assert.deepEqual(evacBox({ location: [0, 0, 64], direction: 'north' }), [-240, -191, 0, 240, 97, 192]);
assert.equal(zoneOfFrame([5, 6, 10], 16380).direction, 'east');
assert.ok(samePlace(zoneOfFrame([720, -1680, 0], 0), bar1));
assert.ok(!samePlace(zoneOfFrame([720, -1680, 0], 16384), bar1));
assert.deepEqual(ownSlots([{ missionType: 'eMission_Abduction' }, {}, {}], 1), [1]);
// the starting list: the own landing joined with its line first, then the other lines; an own landing no line
// matches gets lwr: false
let n = 0;
const id = () => `z${++n}`;
const lines = [{ ...bar1, location: [-1297, -1681, 80] }, bar1];
const own = ownLandings({ objects: [{ layer: 'base', actor: 'X_6', archetype: 'A.B.SoldierSpawns_DrpshipVol_12Arc0', location: [720, -1680, 0], rotation: [0, 0, 0] }] });
assert.deepEqual(startingZones(own, lines, id), [{ id: 'z1', ...bar1, ew: true }, { id: 'z2', ...lines[0] }]);
const far = ownLandings({ landings: [{ group: 'Group0', actors: [{ role: 'frame', path: 'F', location: [0, 0, 0], rotation: [0, 16384, 0] }] }] });
assert.deepEqual(startingZones(far, lines, id).map(z => [z.lwr, z.direction, z.ew]), [[false, 'east', true], [undefined, 'north', undefined], [undefined, 'north', undefined]]);
// Plain EW marked on zones (the panel's Plain EW): the marked zones, in order, up to the map's count; with none
// marked anywhere, the old rule by order
assert.deepEqual(ownSlots([{}, { ew: true }, {}, { ew: true }], 1), [1]);
assert.deepEqual(ownSlots([{}, { ew: true }, {}, { ew: true }], 3), [1, 3]);
assert.deepEqual(ownSlots([{}, {}], 1), [0]);
// KB-38: the landings no zone holds go, the last groups, each with its Skyranger unless a kept landing has the same;
// none while no zone holds any (spawns.py unheld, unheld_actors)
assert.deepEqual(unheldLandings([{ ew: true }], 3), [1, 2]);
assert.deepEqual(unheldLandings([{ ew: true }, { ew: true }], 2), []);
assert.deepEqual(unheldLandings([{ missionType: 'eMission_Abduction' }], 2), []);
{
  const sky = (prefab, path) => ({ prefab, actors: [{ role: 'mesh', path }] });
  const landing = (prefab, frame, skyranger) => ({ landing: { prefab, actors: [{ role: 'frame', path: frame }], skyranger } });
  const two = [landing('PI_0', 'F0', sky('PI_11', 'S0')), landing('PI_2', 'F1', sky('PI_10', 'S1'))];
  const out = unheldActors(two, [{ ew: true }]);
  assert.deepEqual(out.prefabs, ['PI_2', 'PI_10']);
  assert.deepEqual([...out.actors].sort(), ['F1', 'S1']);
  const shared = [two[0], landing('PI_2', 'F1', two[0].landing.skyranger)];
  assert.deepEqual(unheldActors(shared, [{ ew: true }]).prefabs, ['PI_2']);
  assert.deepEqual(unheldActors(two, [{ ew: true }, { ew: true }]).actors.size, 0);
  // an export before 22: no record to name
  assert.deepEqual(unheldActors([{ landing: null }, { landing: null }], [{ ew: true }]).prefabs, []);
}
assert.ok(validLandingZone({ ...zone, ew: true }) && !validLandingZone({ ...zone, ew: false }));
assert.deepEqual(tidyLandingZone({ ...zone, ew: true }), { ...zone, ew: true });
// B13: a tick past the map's landings moves the mark from the marked zone next in the list (else the last before it),
// so the picked zone takes that zone's landing and every other zone keeps its own (markedEw)
{
  const { markedEw } = await import('../web/spawns.js');
  const zones = marks => [0, 1, 2, 3, 4].map(j => (marks.includes(j) ? { id: `z${j}`, ew: true } : { id: `z${j}` }));
  const marked = list => list.flatMap((z, j) => (z.ew ? [j] : []));
  // one landing (the Bar): the mark moves, before or after
  let got = markedEw(zones([1]), 3, 1);
  assert.deepEqual([marked(got.zones), got.from], [[3], 1]);
  assert.ok(!('ew' in got.zones[1]));
  got = markedEw(zones([3]), 0, 1);
  assert.deepEqual([marked(got.zones), got.from], [[0], 3]);
  // three landings marked at 1, 2, 4: the pick before, between and after the marks; the others keep their landings
  const before = zones([1, 2, 4]), slotOf = (list, j) => ownSlots(list, 3).indexOf(j);
  for (const [k, from] of [[0, 1], [3, 4]]) {
    got = markedEw(before, k, 3);
    assert.equal(got.from, from);
    assert.equal(marked(got.zones).length, 3);
    assert.equal(slotOf(got.zones, k), slotOf(before, from), `zone ${k} takes zone ${from}'s landing`);
    for (const j of marked(got.zones).filter(j => j !== k)) assert.equal(slotOf(got.zones, j), slotOf(before, j), `zone ${j} keeps its landing`);
  }
  got = markedEw(zones([0, 1, 2]), 4, 3);       // after every mark: the last before it
  assert.deepEqual([marked(got.zones), got.from], [[0, 1, 4], 2]);
  assert.equal(ownSlots(got.zones, 3).indexOf(4), 2);
  // under the count, no mark comes off; the list given is not changed
  const two = zones([1]);
  got = markedEw(two, 3, 3);
  assert.deepEqual([marked(got.zones), got.from], [[1, 3], null]);
  assert.deepEqual(marked(two), [1]);
}

// The cursor's floors on a grown grid (floors.js cursorStoreys, floor_edits.py cursor_storeys' twin; shell.py
// grow_cursors)
const { cursorStoreys } = await import('../web/floors.js');
const map = { exporterVersion: 22, tileGrid: { origin: [0, 0, 0], dimensions: [60, 45, 18], size: [96, 96, 64] },
              cursorVolumes: [{ floor: 1, box: { min: [-10, -10, 0], max: [52 * 96 + 5, 39 * 96, 192] } },
                              { floor: 2, box: { min: [100, 100, 192], max: [900, 39 * 96 - 0.5, 400] } },
                              { floor: 4, stair: true, box: { min: [0, 0, 0], max: [52 * 96, 39 * 96, 900] } }] };
const lower = { ...map, tileGrid: { ...map.tileGrid, dimensions: [20, 42, 6] } };
assert.deepEqual(cursorStoreys(lower, { own: [52, 39, 12], blankBase: true }).map(s => s.floor), [1, 2]);
assert.ok(cursorStoreys(lower, { own: [52, 39, 12], blankBase: true }).every(s => s.made));
const grown = cursorStoreys(map, { own: [52, 39, 12] });
assert.deepEqual(grown.slice(0, 2).map(s => s.box), [[-10, -10, 0, 60 * 96, 45 * 96, 192], [100, 100, 192, 900, 45 * 96, 400]]);
assert.deepEqual(grown.slice(2).map(s => [s.floor, s.box[2], s.box[5]]), [[3, 400, 592], [4, 592, 784], [5, 784, 976], [6, 976, 1152]]);
assert.deepEqual(cursorStoreys({ ...map, tileGrid: { ...map.tileGrid, dimensions: [52, 39, 12] } }, { own: [52, 39, 12] }).map(s => s.floor), [1, 2]);
// cleared: even storeys from the bottom, one more for each 192 of a taller grid, the map's own left out
assert.deepEqual(cursorStoreys(map, { cleared: true, own: [52, 39, 12] }).map(s => [s.floor, s.box[2], s.box[5]]),
                 [[1, 0, 192], [2, 192, 384], [3, 384, 576], [4, 576, 768], [5, 768, 960], [6, 960, 1152]]);

// A landing with no drop zone frame (spawns.js fitZone, soldierSpots; spawns.py's twins and their tests' numbers)
const { fitZone, soldierSpots, ownLandings: own2, place: place2 } = await import('../web/spawns.js');
const introPoints = [[-625.1, -48.1, 112], [-721.1, -144.0, 112], [-721.1, -336.0, 112], [-625.1, -432.0, 112], [-816.0, -336.0, 96], [-528.0, -144.0, 112]];
const introActors = [...introPoints.map((p, k) => ({ role: `soldier${k + 1}`, location: p, rotation: [0, 32000, 0] })),
                     { role: 'point', location: [-864, -384, 48], rotation: [0, 16384, 0] }];
assert.deepEqual(fitZone(introActors), { location: [-353, -240, 112], direction: 'east', kind: 'normal' });
assert.deepEqual(fitZone(introActors, -3.05e-5).location, [-353, -240, 64]);
assert.deepEqual(fitZone(introActors, -48).location, [-353, -240, 80]);
assert.deepEqual(own2({ tileGrid: { origin: [0, 0, -3.05e-5] }, landings: [{ group: 'g', actors: introActors }] })[0].zone.location, [-353, -240, 64]);
for (const direction of ['north', 'east', 'south', 'west']) {
  const z = { location: [-1680, -336, -320], direction, kind: 'normal' }, at = place2(z);
  const actors = [...at.soldiers.map((s, k) => ({ role: `soldier${k + 1}`, location: s.location, rotation: [0, s.yaw, 0] })), { role: 'point', location: at.point.location, rotation: [0, 0, 0] }];
  assert.deepEqual(fitZone(actors), z, direction);
}
const [intro] = own2({ landings: [{ group: 'XComSpawnPoint', actors: introActors }] });
assert.ok(intro.fitted && intro.frame === null);
assert.deepEqual(soldierSpots(intro.zone, intro).map(s => s.location), introPoints);

// Whether a zone leaves the map's own landing in place, as the Build reckons it (spawns.js landingUnmoved,
// native_spawns.unmoved): the Bar's line, a unit off its frame, keeps it (the view hid a cleared Bar's Skyranger at
// half a unit, while its lights stayed drawn); a tile off, or turned, moves it; a frameless landing by its fitted zone
const { landingUnmoved } = await import('../web/spawns.js');
const barFrame = { role: 'frame', path: 'F', location: [719.9998779296875, -1679.9998779296875, 0], rotation: [0, 0, 0] };
const barOwn = own2({ landings: [{ group: 'XComSpawnPoint', actors: [barFrame, ...place(bar1).soldiers.map((s, k) => ({ role: `soldier${k + 1}`, location: s.location.map(v => v + 0.4), rotation: [0, s.yaw, 0] }))] }] })[0];
assert.ok(landingUnmoved(bar1, barOwn));
assert.ok(!landingUnmoved({ ...bar1, location: [815, -1681, 64] }, barOwn));
assert.ok(!landingUnmoved({ ...bar1, direction: 'east' }, barOwn));
assert.ok(!landingUnmoved(bar1, null));
assert.ok(landingUnmoved(intro.zone, intro) && !landingUnmoved({ ...intro.zone, location: [-352, -240, 64] }, intro));
// A landing whose soldier points stand off the mutator's layout for its frame is unmoved by its own zone (KB-13,
// T-51): the police station's stand on raised ground, 3 to 5 units across and 38 to 70 higher, and many maps' a third
// of a tile off. Only the zone's layout is compared with the own zone's; a zone moved, turned or of another kind at
// the same place still moves it.
for (const off of [[3, -5, 38], [-4, 5, 70], [32, 0, 0], [0, -384, 16]]) {
  const ownZone = zoneOfFrame(barFrame.location, 0);
  const actors = [barFrame, ...place(ownZone).soldiers.map((s, k) => ({ role: `soldier${k + 1}`, rotation: [0, s.yaw, 0],
    location: s.location.map((v, j) => v + (k % 2 ? off[j] : 0)) }))];
  const [own] = own2({ landings: [{ group: 'XComSpawnPoint', actors }] });
  assert.ok(landingUnmoved(own.zone, own), JSON.stringify(off));
  assert.ok(landingUnmoved(bar1, own), JSON.stringify(off));
  assert.ok(!landingUnmoved({ ...own.zone, location: [own.zone.location[0] + 96, own.zone.location[1], 64] }, own));
  assert.ok(!landingUnmoved({ ...own.zone, direction: 'east' }, own));
  assert.ok(!landingUnmoved({ ...own.zone, kind: 'inside' }, own));
}
// A zone dragged keeps its own height, moved by the drag (the police station's lines and own landing stand at 64,
// their ground 48 over the grid's first level, -48): only a zone saved under the grid comes onto its nearest level
const { draggedHeight, placedZone } = await import('../web/spawns.js');
const { steppedMove } = await import('../web/snap_steps.js');
assert.equal(draggedHeight(63.99999141531498, 0, -48), 63.99999141531498);
assert.equal(draggedHeight(64, 64, -48), 128);
assert.equal(draggedHeight(64, 10.5, -48), 74.5);
assert.equal(draggedHeight(64, -64, -48), 0);       // (moved under the grid it stays: the compiler warns)
assert.equal(draggedHeight(79, 0, -48), 79);
assert.equal(draggedHeight(64, 0, null), 64);
assert.equal(draggedHeight(48, 0, 0), 64);          // the tutorial's old zone, 16 under the grid
assert.equal(draggedHeight(48, 64, 0), 128);        // (its first move puts it on a level)
assert.equal(draggedHeight(63.5, 0, 0), 63.5);      // a unit's slack under the bottom
// The zone gizmo's steps follow the snap setting (21 November): smooth with snap off, 24 on fine, whole
// tiles across and storeys up on tile
assert.deepEqual(steppedMove([37.3, -50.2, 10.7], 'off'), [37.3, -50.2, 10.7]);
assert.deepEqual(steppedMove([37.3, -50.2, 10.7], 'fine'), [48, -48, 0]);
assert.deepEqual(steppedMove([150, -50.2, 40], 'tile'), [192, -96, 64]);
// Tile snap puts the frame and all six soldiers at game tile centres, as in mapmaker. The evac volume
// remains behind the rear pair for Normal and excludes the front soldier for Inside.
for (const { corner, click, ground, location } of zoneCases.placements) {
  const xy = placedZone(...click, corner, 'tile');
  assert.deepEqual([...xy, ground + 64], location);
  for (const direction of ['north', 'east', 'south', 'west']) for (const kind of ['normal', 'inside']) {
    const z = { kind, direction, location }, b = evacBox(z), { soldiers } = place(z);
    for (const s of soldiers) {
      for (const k of [0, 1]) assert.equal(Math.abs((s.location[k] - corner[k]) % 96), 48);
    }
    const inside = soldiers.filter(s => s.location.every((v, k) => v >= b[k] && v <= b[k + 3]));
    assert.equal(inside.length, kind === 'inside' ? 5 : 0);
  }
}
const barCorner = [-2785, -1921, -1];
assert.deepEqual(placedZone(766.99, -1633.01, barCorner, 'tile'), [719, -1681]);
assert.deepEqual(placedZone(767, -1633, barCorner, 'tile'), [815, -1585]);
assert.deepEqual(placedZone(770.4, -1700.2, barCorner, 'fine'), [768, -1704]);
assert.deepEqual(placedZone(770.4, -1700.2, barCorner, 'off'), [770.4, -1700.2]);
const shifted = { ...intro.zone, location: [intro.zone.location[0] + 96, intro.zone.location[1], intro.zone.location[2]] };
assert.deepEqual(soldierSpots(shifted, intro), place2(shifted).soldiers);

// A landing's move and what follows it (the EXALT missions plan, B1 and B2; spawns.py frame_of, landing_move's frame,
// follow and stream_edits.py landing_used): a landing with a frame north at (720, -1680, 0), its soldiers where its
// zone lays them; a zone a tile east and turned east moves its frame there, a thing 100 east of the old frame and 10 up
// goes 100 north of the new one, turned a quarter; its own zone moves nothing; a frameless landing by its fitted zone
const { frameOf, frameMove, follow, landingUsed, landingOwn, norm } = await import('../web/spawns.js');
const lzOwn = zoneOfFrame([720, -1680, 0], 0);
const lzLanding = { group: 'L', actors: [{ role: 'frame', path: 'LF', location: [720, -1680, 0], rotation: [0, 0, 0] },
  ...place(lzOwn).soldiers.map((q, k) => ({ role: `soldier${k + 1}`, path: `S${k}`, location: q.location, rotation: [0, q.yaw, 0] }))] };
const lzMoved = { location: [816, -1680, 64], direction: 'east', kind: 'normal' };
assert.deepEqual(frameOf(lzLanding), [[720, -1680, 0], 0]);
assert.equal(frameMove(lzLanding, lzOwn), null);
assert.equal(frameMove(lzLanding, null), null);
const lzFrame = frameMove(lzLanding, lzMoved);
assert.deepEqual(lzFrame, { old: [[720, -1680, 0], 0], new: [[816, -1680, 0], 16384] });
assert.deepEqual(follow(lzFrame, [820, -1680, 10], [0, 100, 0]), { location: [816, -1580, 10], rotation: [0, 16484, 0] });
assert.deepEqual([norm(32768), norm(32769), norm(-16384), norm(65536 + 5)], [32768, -32767, -16384, 5]);
assert.deepEqual(landingOwn(lzLanding).zone, lzOwn);
assert.equal(landingOwn({ actors: [] }), null);
assert.deepEqual(frameOf(intro.landing), [place2(intro.zone).frame.location, place2(intro.zone).frame.yaw]);
assert.equal(frameMove(intro.landing, intro.zone), null);
assert.ok(frameMove(intro.landing, shifted));
// the landing an evac follows: the level's own (the zone naming the level), else the map's first landing moved to
// the zone that holds it (the first marked Plain EW)
const lzLevel = { landings: [lzLanding] };
assert.deepEqual(landingUsed('L_CNH', lzLevel, [{ id: 'm', ...lzMoved, mission: 'L_CNH' }], []), lzFrame);
assert.equal(landingUsed('L_CNH', lzLevel, [{ id: 'm', ...lzMoved, mission: 'Other' }], []), null);
assert.equal(landingUsed('L_CNH', lzLevel, null, []), null);
const lzMap = ownLandings({ landings: [lzLanding] });
assert.deepEqual(landingUsed('L_CovExt', { landings: [] }, [{ id: 'a', ...lzOwn }, { id: 'b', ...lzMoved, ew: true }], lzMap), lzFrame);
assert.equal(landingUsed('L_CovExt', {}, [{ id: 'a', ...lzOwn, ew: true }], lzMap), null);
assert.equal(landingUsed('L_CovExt', {}, [], lzMap), null);

console.log('clear map tests passed');
