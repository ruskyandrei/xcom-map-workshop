// The map's one Skyranger (the Skyranger place plan, S2): where it stands (web/spawns.js skyrangerPlace), where the
// intro's flight lands for a zone (zoneFlightPlace, stage 2), the box it takes (skyrangerFootprint) and the project's record (web/project.js validSkyranger, tidySkyranger), the cases
// tools/viewer/spawns.py passes too (skyranger_cases.json, test_spawns.py); the panel's box tests (spawns.js
// footprintOverlaps and footprintInside, twins of tools/editor/skyranger_edits.py's overlaps and inside). Run: node tools/viewer/tests/skyranger_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { FLIGHTS, SKYRANGER_SIZE, footprintInside as inside, footprintOverlaps as overlaps, skyrangerFootprint, skyrangerPlace,
         landsByLine, zoneFlightPlace } from '../web/spawns.js';
import { SKYRANGER_FLIGHTS, tidySkyranger, validSkyranger } from '../web/project.js';

const cases = JSON.parse(readFileSync(new URL('./skyranger_cases.json', import.meta.url), 'utf8'));
assert.ok(cases.place.length >= 10);
for (const c of cases.place) assert.deepEqual(skyrangerPlace(c.scene, c.zones, c.sky), c.expect, c.why);
for (const c of cases.footprint) assert.deepEqual(skyrangerFootprint(c.place), c.expect);
// stage 2, F1: where the intro's flight lands for a zone (spawns.py zone_flight_place passes the same cases)
assert.ok(cases.zoneFlight.length >= 6);
for (const c of cases.zoneFlight) assert.deepEqual(zoneFlightPlace(c.scene, c.zone), c.expect, c.why);
// the zones Long War lands at by a line with an evac, which the chain tells apart (spawns.py lands_by_line, F-356)
assert.ok(cases.landsByLine.length >= 8);
for (const c of cases.landsByLine) assert.equal(landsByLine(c.zone), c.expect, c.why);
const own = skyrangerFootprint({ location: [0, 0, 0], yaw: 0 }).corners;
assert.deepEqual([Math.round((own[1][0] - own[0][0]) * 10) / 10, Math.round((own[2][1] - own[1][1]) * 10) / 10], SKYRANGER_SIZE);
assert.deepEqual(FLIGHTS, ['01', '02', '03', '04', '05', '06', '07', '08']);
assert.deepEqual(SKYRANGER_FLIGHTS, FLIGHTS);

// the record: the shared cases, and what is saved of one
assert.ok(cases.valid.length >= 15);
for (const c of cases.valid) assert.equal(validSkyranger(c.skyranger), c.valid, c.why);
assert.equal(tidySkyranger({}), null);
assert.equal(tidySkyranger({ shown: false }), null);
assert.deepEqual(tidySkyranger({ location: [1.123456, 2, 3], yaw: -16384.4, flight: '05', shown: true }),
                 { location: [1.1235, 2, 3], yaw: -16384.4, flight: '05', shown: true });

// a footprint turned an eighth against a box, as the compiler's twin tests it
const turned = skyrangerFootprint({ location: [1000, 2000, 0], yaw: 8192 }).corners;
assert.ok(overlaps(turned, [950, 1050, 1950, 2050]));         // a piece at its middle
assert.ok(!overlaps(turned, [3000, 3100, 3000, 3100]));       // one far off
assert.ok(inside(turned, 1000, 2300));
assert.ok(!inside(turned, 2500, 2000));
console.log('skyranger_test: ok');
