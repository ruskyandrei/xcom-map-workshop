// Piece flags on the page (web/piece_flags.js) give what tools/viewer/piece_flags.py gives: every case of
// piece_flag_cases.json (written by test_piece_flags.py --write-cases, which also checks the file is current).
// Run: node tools/viewer/tests/piece_flags_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ROLES, lowScenery, made, normalize, plan, roles, sceneryFloor, validFlags } from '../web/piece_flags.js';

const { contract, groups, made: madeCases, scenery: sceneryCases } = JSON.parse(readFileSync(new URL('./piece_flag_cases.json', import.meta.url), 'utf8'));
const CODES = { on: 'o', off: 'x', partial: 'p', closed: 'c', unknown: 'u', 'n/a': '-' };
const code = states => ROLES.map(r => CODES[states[r]]).join('');
let planned = 0, described = 0;
for (const [cls, raw, assumed, collides, facts, expected, plans] of groups) {
  assert.deepEqual(roles(contract, cls, raw, facts), expected, `${cls} ${JSON.stringify(raw)}`);
  described++;
  for (const [request, want, normalized] of plans) {
    const where = `${cls} ${JSON.stringify(raw)} ${JSON.stringify(request)}`;
    const p = plan(contract, cls, raw, request, assumed);
    assert.deepEqual([code(p.before), code(p.after), p.writes, p.companions, p.effects, Object.keys(p.unsupported).sort(),
                      Object.keys(p.conflicts).sort(), Object.keys(p.unmet).sort(), p.tiles], want, where);
    if (normalized) assert.deepEqual(normalize(contract, cls, raw, request, assumed, collides), normalized, where);
    planned++;
  }
}
assert.ok(planned > 500 && described > 30, `${planned} plans, ${described} descriptions`);

// pieces made from numbers: their flags planned on what the Build makes of their donor (piece_flags.made)
for (const [cls, record, kind, want, shell] of madeCases) assert.deepEqual(made(contract, cls, record, kind, shell ?? null), want, `${cls} ${kind} ${JSON.stringify(record)}`);
assert.ok(madeCases.length >= 60, `${madeCases.length} made cases`);

// the Build's floor for low scenery (F-100): which pieces it gives collision, and the flags planned on what it leaves
for (const [cls, raw, collides, box, request, want] of sceneryCases) {
  const where = `${cls} ${JSON.stringify(raw)} ${collides} ${JSON.stringify(box)} ${JSON.stringify(request)}`;
  const low = lowScenery(contract, cls, collides, box), got = [low];
  if (low) {
    const s = sceneryFloor(raw, request), p = plan(contract, cls, s.raw, request);
    got.push(s.raw, s.collides, s.state, roles(contract, cls, { ...s.raw, ...Object.fromEntries(p.writes) }, { collides: s.collides, bodySetup: true, sceneryFloor: s.state }),
             Object.keys(p.conflicts).length ? null : normalize(contract, cls, s.raw, request, [], s.collides));
  }
  assert.deepEqual(got, want, where);
}
assert.ok(sceneryCases.filter(c => c[5][0]).length >= 30, 'scenery cases');

// a project's flags: known roles, strictly boolean, never empty
assert.ok(validFlags({ walking: false, mouse: true }));
for (const bad of [null, [], {}, { walking: 0 }, { walking: 'false' }, { ethereal: true }, { cover: null }]) assert.ok(!validFlags(bad), JSON.stringify(bad));
console.log(`piece flags: ${planned} plans, ${described} descriptions and ${madeCases.length} made pieces agree with piece_flags.py`);
