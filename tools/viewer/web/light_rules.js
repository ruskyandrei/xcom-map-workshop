// Shared light rules for the page (editor lights plan, section 9.2). effectiveCone is the twin of
// lights.effective_cone in tools/viewer/lights.py; both are tested against tests/cone_cases.json.

const RAD = Math.PI / 180;
/** The limits of a light's values an edit may set (light_edits.py LIGHT_RANGES; pinned in tests/twin_constants.json,
 *  review finding 55). */
export const LIGHT_LIMITS = { brightness: [0, 100], radius: [1, 16384], falloffExponent: [0.1, 64], innerConeAngle: [0, 89], outerConeAngle: [0, 89.99] };
const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);

/** Older prepared maps list switchable point lights as static (KB-235). */
export const lightRole = light => light.actorClass === 'PointLightToggleable' ? 'toggleable' : light.role;

const switchOwner = reference => /^([\w]+) ToggleLight \(/.exec(reference)?.[1];

/** Script references share the list with break actions. Only the latter identify a destructible owner. */
export function liveLightLabel(light) {
  const owners = [...new Set((light.referencedBy ?? []).map(switchOwner).filter(Boolean))];
  return owners.length ? `Lit live. Switched by ${owners.join(', ')} on destruction` : 'Lit live';
}

/** A stock lamp copied with the prop that controls it. Leave shared, scripted and streamed lights alone. */
export function directLampOwner(light) {
  if (light.added || light.layer !== 'base' || !light.enabled || light.channels
      || !['spot', 'point'].includes(light.kind) || !['static', 'toggleable'].includes(lightRole(light))) return null;
  const refs = new Set((light.referencedBy ?? []).map(switchOwner));
  return refs.size === 1 ? [...refs][0] ?? null : null;
}

/** A spot light's effective inner and outer cone half-angles in radians, from its stored degrees: UE3 clamps the
 * inner cone to 0..89 degrees and the outer cone to just above the inner one and below 90. */
export function effectiveCone(inner, outer) {
  const i = clamp(Number(inner), 0, 89) * RAD;
  const o = clamp(Number(outer) * RAD, i + 0.001, 89.99 * RAD);
  return [i, o];
}

/** effectiveCone in degrees. */
export function effectiveConeDegrees(inner, outer) {
  return effectiveCone(inner, outer).map(v => v / RAD);
}

/** A spot light's [inner, outer] cone in degrees as a light the Build makes may hold it (inner 0 to 89, outer 0 to
 * 89.99, inner no wider than outer), lighting as the stored cone does: the stored values when they are in range, else
 * the effective cone (a map's stored 100 or 580 lights as 89.99). Twin of lights.storable_cone. */
export function storableCone(inner, outer) {
  inner = Number(inner); outer = Number(outer);
  if (inner >= 0 && inner <= 89 && inner <= outer && outer <= 89.99) return [inner, outer];
  const round4 = v => Math.round(v * 1e4) / 1e4;
  const [i0, o0] = effectiveConeDegrees(inner, outer);
  const i = Math.min(round4(i0), 89);
  return [i, Math.min(Math.max(round4(o0), i), 89.99)];
}

// One edit to every light picked (Discord S25): what the panel shows of several lights and what a change does to each.
/** The word a field shows where the picked lights differ. */
export const MIXED = 'mixed';
const CONE_KEYS = ['innerConeAngle', 'outerConeAngle'];
/** What the lights `list` ([{ kind, values }]) share, as the panel shows them: per key the value they all have, or
 *  MIXED; the colour per channel; the cones over the spot lights alone (their effective degrees to two places, as a
 *  spot light's fields show them; null with no spot light); and { count, spots, points }. */
export function sharedLightValues(list) {
  const same = values => (values.length && values.every(v => v === values[0]) ? values[0] : MIXED);
  const spots = list.filter(l => l.kind === 'spot');
  const cones = spots.map(l => effectiveConeDegrees(l.values.innerConeAngle, l.values.outerConeAngle).map(v => Number(v.toFixed(2))));
  return { count: list.length, spots: spots.length, points: list.length - spots.length,
           color: [0, 1, 2].map(k => same(list.map(l => l.values.color[k]))),
           brightness: same(list.map(l => l.values.brightness)),
           radius: same(list.map(l => l.values.radius ?? null)),
           falloffExponent: same(list.map(l => l.values.falloffExponent ?? null)),
           enabled: same(list.map(l => Boolean(l.values.enabled))),
           innerConeAngle: spots.length ? same(cones.map(c => c[0])) : null,
           outerConeAngle: spots.length ? same(cones.map(c => c[1])) : null };
}
/** What `change` (some keys of a light's values) does to one light of `kind` with `values`: { values } its values
 *  after (null when nothing of the change applies to it: the cones on a point light, a key it has no value for), or
 *  { refused: 'inner' | 'outer' } when its cones would cross (an inner cone wider than its outer, as one light's field
 *  refuses it). */
export function lightChange(kind, values, change) {
  const next = { ...values };
  let any = false;
  for (const [k, v] of Object.entries(change)) {
    if (CONE_KEYS.includes(k) && kind !== 'spot') continue;
    if (k !== 'color' && k !== 'enabled' && values[k] == null) continue;
    next[k] = v; any = true;
  }
  if (!any) return { values: null };
  if (kind === 'spot' && CONE_KEYS.some(k => k in change) && next.innerConeAngle > next.outerConeAngle)
    return { refused: 'innerConeAngle' in change ? 'inner' : 'outer' };
  return { values: next };
}

/** Where a light's falloff (1 - (d/R)^2)^F has fallen to `fraction` of its peak: R * sqrt(1 - fraction^(1/F)). */
export function falloffRadius(radius, exponent, fraction = 0.1) {
  if (!(exponent > 0)) return radius;
  return radius * Math.sqrt(Math.max(0, 1 - Math.pow(fraction, 1 / exponent)));
}

/** The light at a place for a surface facing `normal` (game-likeness plan, E2: a lit particle's material, which the
 *  game lights by its light environment there): [r, g, b], linear, as a diffuse colour is multiplied by. `state`:
 *  { sky, ground: [r, g, b] (the sky light's upper and lower colours, each by its brightness), sun: [r, g, b] (by its
 *  brightness), toSun: a unit vector toward it, up: the unit vector up, locals: [{ position, radius, colour (by its
 *  brightness), falloff, direction (a spot's, the way it shines), cosOuter (-2: a point light), coneScale }] }. The sky
 *  as three's hemisphere light gives it (ground to sky by the normal's height), the sun and each light by the cosine to
 *  it and UE3's falloff (1 - (d/R)^2)^F and cone (lighting.js' shader); no shadow. Vectors in any one set of axes. */
export function lightAt(state, at, normal) {
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const out = [0, 0, 0], up = state.up ?? [0, 1, 0];
  const h = 0.5 * dot(normal, up) + 0.5;
  for (let k = 0; k < 3; k++) out[k] += (state.ground?.[k] ?? 0) * (1 - h) + (state.sky?.[k] ?? 0) * h;
  if (state.sun && state.toSun) {
    const c = Math.max(0, dot(normal, state.toSun));
    for (let k = 0; k < 3; k++) out[k] += state.sun[k] * c;
  }
  for (const l of state.locals ?? []) {
    const d = [l.position[0] - at[0], l.position[1] - at[1], l.position[2] - at[2]];
    const d2 = dot(d, d) / (l.radius * l.radius);
    if (!(d2 < 1)) continue;
    const n = Math.sqrt(dot(d, d)) || 1, w = d.map(v => v / n);
    let att = Math.pow(1 - d2, l.falloff);
    if (l.cosOuter > -1.5) {
      const cone = clamp((-dot(w, l.direction) - l.cosOuter) * l.coneScale, 0, 1);
      att *= cone * cone;
    }
    const c = Math.max(0, dot(normal, w)) * att;
    for (let k = 0; k < 3; k++) out[k] += l.colour[k] * c;
  }
  return out;
}
