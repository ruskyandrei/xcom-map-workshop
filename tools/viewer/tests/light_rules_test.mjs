// One edit to every light picked (Discord S25; light_rules.js sharedLightValues and lightChange): what the panel shows
// of several lights, and what one change does to each. Run: node tools/viewer/tests/light_rules_test.mjs
import assert from 'node:assert/strict';
import { directLampOwner, lightChange, lightRole, liveLightLabel, MIXED, sharedLightValues } from '../web/light_rules.js';

// Furies' script drives its alarm. Bar's SUV uses a direct action to switch its headlight.
const alarm = { actorClass: 'PointLightToggleable', role: 'static', referencedBy: ['SeqAct_Interp_0 LightsOrange'] };
assert.equal(lightRole(alarm), 'toggleable');
assert.equal(lightRole({ ...alarm, actorClass: 'PointLight' }), 'static');
assert.equal(liveLightLabel(alarm), 'Lit live');
const action = 'XComDestructibleActor_14 ToggleLight (XComDestructibleActor_Action_ToggleLight_0)';
assert.equal(liveLightLabel({ referencedBy: [action, ...alarm.referencedBy, action] }),
             'Lit live. Switched by XComDestructibleActor_14 on destruction');
const headlight = { layer: 'base', role: 'toggleable', actorClass: 'SpotLightToggleable', kind: 'spot',
                    referencedBy: [action], enabled: true };
assert.equal(directLampOwner(headlight), 'XComDestructibleActor_14');
assert.equal(directLampOwner({ ...headlight, kind: 'point', actorClass: 'PointLight', role: 'static' }), 'XComDestructibleActor_14');
for (const change of [{ added: {} }, { channels: true }, { layer: 'inherited' }, { enabled: false },
                      { referencedBy: [] }, { referencedBy: [action, ...alarm.referencedBy] },
                      { referencedBy: [action, action.replace('_14', '_18')] }]) {
  assert.equal(directLampOwner({ ...headlight, ...change }), null);
}

const point = { kind: 'point', values: { color: [255, 200, 100], brightness: 2, radius: 400, falloffExponent: 2, enabled: true } };
const spot = { kind: 'spot', values: { color: [255, 200, 90], brightness: 2, radius: 600, falloffExponent: 2, enabled: true,
                                       innerConeAngle: 20, outerConeAngle: 40 } };

// ---- what several lights share
let s = sharedLightValues([point]);
assert.deepEqual([s.count, s.spots, s.points, s.brightness, s.radius, s.color, s.enabled, s.innerConeAngle], [1, 0, 1, 2, 400, [255, 200, 100], true, null]);
s = sharedLightValues([point, { ...point }]);
assert.deepEqual([s.count, s.brightness, s.radius, s.color], [2, 2, 400, [255, 200, 100]]);
// two that differ in brightness and one colour channel
s = sharedLightValues([point, { kind: 'point', values: { ...point.values, brightness: 5, color: [255, 200, 30] } }]);
assert.deepEqual([s.brightness, s.color, s.radius], [MIXED, [255, 200, MIXED], 400]);
// a spot and a point: the cones are the spot's alone (its effective degrees, as its fields show them)
s = sharedLightValues([spot, point]);
assert.deepEqual([s.spots, s.points, s.innerConeAngle, s.outerConeAngle, s.radius, s.brightness, s.color[2]], [1, 1, 20, 40, MIXED, 2, MIXED]);
// a spot light's stored 580-degree cone reads as the cone it lights with
s = sharedLightValues([{ kind: 'spot', values: { ...spot.values, outerConeAngle: 580 } }]);
assert.equal(s.outerConeAngle, 89.99);
// On differs: mixed
s = sharedLightValues([point, { kind: 'point', values: { ...point.values, enabled: false } }]);
assert.equal(s.enabled, MIXED);

// ---- what one change does to each light
assert.deepEqual(lightChange('point', point.values, { brightness: 7 }), { values: { ...point.values, brightness: 7 } });
assert.deepEqual(lightChange('point', point.values, { outerConeAngle: 30 }), { values: null });     // a point light has no cone
assert.deepEqual(lightChange('spot', spot.values, { innerConeAngle: 50 }), { refused: 'inner' });     // wider than its outer
assert.deepEqual(lightChange('spot', spot.values, { outerConeAngle: 10 }), { refused: 'outer' });     // narrower than its inner
assert.deepEqual(lightChange('spot', spot.values, { outerConeAngle: 60 }), { values: { ...spot.values, outerConeAngle: 60 } });
assert.deepEqual(lightChange('point', { ...point.values, radius: null }, { radius: 300 }), { values: null });   // no value for it
assert.deepEqual(lightChange('point', point.values, { enabled: false }), { values: { ...point.values, enabled: false } });
assert.deepEqual(lightChange('point', point.values, { color: [1, 2, 3] }), { values: { ...point.values, color: [1, 2, 3] } });
// a spot light whose stored cones already cross takes other changes
const crossed = { ...spot.values, innerConeAngle: 60, outerConeAngle: 40 };
assert.deepEqual(lightChange('spot', crossed, { brightness: 3 }), { values: { ...crossed, brightness: 3 } });

console.log('light rules: ok');
