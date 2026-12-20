// The asset view's light on its stage (the asset library plan, 9.2; stage L3b), pure: the stage's own sun as a turn
// and a height, the test light, what a Bake preview is given of them, and the words the dock and the panel say. The
// page's side is asset_stage_light.js; the server's check of what a Bake preview is given is bake_preview.py stage_of.
//
// The stage is the game's blank map (CB2_MP_Blank), whose one light is a baked directional light: the stage's sun.
// It has no sky light, so what lights a model's shaded side in its Bake preview is the light its floor and the
// model bounce; the live view stands a dim fill in for that. "As in map" lights the model as the open map's view
// does: its sun or moon, its sky light, its fog, grade and bloom. A Bake preview under it takes the map's sun and
// Lightmass environment onto the stage. The map's scenery and its lamps stay off the stage.

export const QUARTER_UNITS = 65536;     // the game's rotation units a turn
// the stage's sun: the time-of-day curve's noon (sun_curve.json, 13:00) at a height and heading of its own
export const STAGE_SUN = Object.freeze({ color: Object.freeze([255, 245, 215]), brightness: 1.1 });
export const SUN_HEIGHT = Object.freeze([2, 90]);      // degrees above the floor a sun may stand (below 2 it lights nothing)
export const START = Object.freeze({ heading: 225, height: 50 });
// (the live view's fill for the light the stage's floor bounces: a sky and ground colour, linear, and a strength)
export const STAGE_FILL = Object.freeze({ sky: Object.freeze([0.42, 0.45, 0.5]), ground: Object.freeze([0.3, 0.29, 0.26]), strength: 0.35 });
export const TEST_LIGHT = Object.freeze({ color: Object.freeze([255, 214, 170]), brightness: 1, radius: 512 });
export const LIGHT_BRIGHTNESS = Object.freeze([0, 16]);
export const LIGHT_RADIUS = Object.freeze([16, 4096]);
export const MODES = Object.freeze(['stage', 'map']);

const wrap = d => ((d % 360) + 360) % 360;
const clamp = (v, [lo, hi]) => Math.min(hi, Math.max(lo, v));
const finite = v => typeof v === 'number' && Number.isFinite(v);

/** The way the sun's light goes (the game's axes, unit) for a sun at `heading` (degrees, the way it shines across the
 *  floor, from +x towards +y) and `height` (degrees above the floor). */
export function sunDirection({ heading, height }) {
  const h = wrap(heading) * Math.PI / 180, e = clamp(height, SUN_HEIGHT) * Math.PI / 180;
  return [Math.cos(e) * Math.cos(h), Math.cos(e) * Math.sin(h), -Math.sin(e)];
}

/** The game's rotation ([pitch, yaw, roll], whole units) of a light that shines that way: the record a Bake preview
 *  gives the stage's sun. The game keeps whole units (65536 a turn, 0.0055 degrees), so the sun is baked at the nearest;
 *  the view keeps the heading and height as they were set. */
export function sunRotation(sun) {
  const toUnits = d => Math.round(d * QUARTER_UNITS / 360);
  const pitch = -toUnits(clamp(sun.height, SUN_HEIGHT));
  const yaw = toUnits(wrap(sun.heading));
  return [pitch, yaw > QUARTER_UNITS / 2 ? yaw - QUARTER_UNITS : yaw, 0];
}

/** A sun's heading and height from a light's way (the game's axes: a map's dominant light's `direction`). */
export function sunOfDirection(direction) {
  const [x, y, z] = direction, flat = Math.hypot(x, y);
  return { heading: wrap(Math.atan2(y, x) * 180 / Math.PI), height: clamp(Math.atan2(-z, flat) * 180 / Math.PI, SUN_HEIGHT) };
}

/** A session's kept stage light, or the start where it is not one: { mode, sun: {heading, height}, test: {on, at, color,
 *  brightness, radius} }. `box` the model's ([x0, y0, z0, x1, y1, z1], about its pivot) puts the test light at a corner
 *  above it, a tile out. */
export function stageState(kept, box) {
  const at = box ? [box[3] + 96, box[1] - 96, box[5] + 96] : [160, -160, 200];
  const k = kept && typeof kept === 'object' ? kept : {};
  const sun = k.sun && finite(k.sun.heading) && finite(k.sun.height) ? { heading: wrap(k.sun.heading), height: clamp(k.sun.height, SUN_HEIGHT) }
    : { ...START };
  const t = k.test && typeof k.test === 'object' ? k.test : {};
  const colour = Array.isArray(t.color) && t.color.length === 3 && t.color.every(c => Number.isInteger(c) && c >= 0 && c <= 255) ? [...t.color] : [...TEST_LIGHT.color];
  return { mode: MODES.includes(k.mode) ? k.mode : 'stage', sun,
           test: { on: t.on === true, at: Array.isArray(t.at) && t.at.length === 3 && t.at.every(finite) ? [...t.at] : at, color: colour,
                   brightness: finite(t.brightness) ? clamp(t.brightness, LIGHT_BRIGHTNESS) : TEST_LIGHT.brightness,
                   radius: finite(t.radius) ? clamp(t.radius, LIGHT_RADIUS) : TEST_LIGHT.radius } };
}

/** What a Bake preview is given of the stage's light (bake_preview.py stage_of): the stage's sun, or the open map's
 *  (`mapSun`: { direction, color (bytes), brightness, map } as the view draws it), and the test light where it is on.
 *  The server reads the static sky from that map. A prefab with no map keeps the blank stage's sky. */
export function stageInputs(state, mapSun = null) {
  const own = state.mode === 'map' && mapSun ? mapSun : null;
  const sun = own ? { rotation: sunRotation(sunOfDirection(own.direction)), color: own.color.map(c => Math.round(clamp(c, [0, 255]))),
                      brightness: Math.round(clamp(own.brightness, [0, 100]) * 1e4) / 1e4 }
    : { rotation: sunRotation(state.sun), color: [...STAGE_SUN.color], brightness: STAGE_SUN.brightness };
  const t = state.test;
  const light = t.on ? { location: t.at.map(v => Math.round(v * 1e4) / 1e4), color: [...t.color], brightness: t.brightness, radius: t.radius } : null;
  return own?.map ? { sun, light, map: own.map } : { sun, light };
}

/** The dock's line for the light chosen (its tip) and the panel's. */
export function stageWords(mode, mapName) {
  if (mode === 'map') {
    return `As in ${mapName}: its sun or moon, sky light, fog, grade and bloom as its view draws them. Not here: the shade and `
      + 'bounce of its scenery and the light of its lamps. A Bake preview bakes the map\'s sun and indirect sky light on the stage.';
  }
  return 'The stage\'s own sun: Sun (T) turns it with a gizmo. The blank stage has no sky light: a Bake preview\'s shaded side is lit '
    + 'by what the floor bounces, which the live view stands a dim fill in for.';
}

/** "#rrggbb" of three bytes, and back (null for anything else). */
export const hexOf = c => `#${c.map(v => v.toString(16).padStart(2, '0')).join('')}`;
export function bytesOf(hex) {
  const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex ?? '');
  return m ? [1, 2, 3].map(i => parseInt(m[i], 16)) : null;
}
