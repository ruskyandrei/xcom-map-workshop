// Build compares the editable identity with the last written mission names.
import assert from 'node:assert/strict';
import { identitySummary, packageChoices } from '../web/build_options.js';

const off = { checked: false }, on = { checked: true };
assert.deepEqual(packageChoices(off, off), {});
assert.deepEqual(packageChoices(on, off), { packageOptions: { compact: true } });
assert.deepEqual(packageChoices(off, on), { packageOptions: { paint256: true } });
assert.deepEqual(packageChoices(on, on), { packageOptions: { compact: true, paint256: true } });

const plain = { id: 0, display: 'Quay (Bar) |0', family: 'URB_Bar' };
const added = { id: 'TerrorSite', display: 'Quay (Terror) |0', family: 'URB_Bar' };
const settings = (rows, extra = {}) => ({ mode: 'variant', errors: [], warnings: [], rows, ...extra });
const prior = [{ ...added, missions: ['TerrorSite'] }, { ...plain, missions: [0] }];
const summary = (plan, previous, source = {}) => identitySummary({ plan, previous }, source);

const untouched = summary(settings([plain, added]), prior);
assert.match(untouched.heading, /Variant.*Replace original/);
assert.match(untouched.current, /Quay \(Bar\).*1 more.*URB_Bar/);
assert.equal(untouched.prior, undefined, 'reordering keeps both names');
assert.equal(summary(settings([plain, added]), [prior[1]]).prior, undefined, 'adding a mission keeps the old one');
assert.match(summary(settings([plain]), [], { imported: true }).heading, /Additional only/);

const current = { ...added, display: 'Quay (Pier Seven, Terror) |0', family: 'Quay' };
const renamed = summary(settings([plain, current], { mode: 'independent' }), prior);
assert.match(renamed.heading, /Independent.*Additional only/);
assert.match(renamed.prior, /Last build.*Quay \(Terror\).*URB_Bar/);
assert.match(renamed.current, /This build.*Pier Seven.*Family Quay/);
assert.match(renamed.warning, /Older saves/);
assert.match(summary(settings([{ ...plain, family: 'Different' }]), [prior[1]]).prior, /URB_Bar/);
assert.equal(summary(settings([], { errors: ['Change missions.'] }), prior).warning, 'Change missions.');
const starter = summary(settings([current], { mode: 'independent' }), [], { blank: true });
assert.match(starter.heading, /Independent.*Additional only/);
assert.equal(starter.warning, '');
assert.match(summary(settings([current], { mode: 'independent' }), prior, { blank: true }).warning, /Older saves/);
assert.equal(summary(settings([], { errors: ['Change missions.'] }), [], { blank: true }).warning, 'Change missions.');
