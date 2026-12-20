// The two picked made walls become one. The mapmaker command checks the same cases in wall_cap_join.py.
import { bases, namedZones, setZone, trimsOf } from './made_materials.js';

const same = (a, b) => a === b || (a != null && b != null && typeof a === 'object' && typeof b === 'object'
  && Object.keys(a).length === Object.keys(b).length && Object.keys(a).every(k => Object.hasOwn(b, k) && same(a[k], b[k])));
const EPS = 1e-6;
const extent = v => Math.max(0, Math.min(24, v));

/** A pair in either order, each {location, rotation, generated}. Return the support's index and new request,
 * or a refusal. Only the overhang at each end can differ. No changes to positions or to the supporting wall's top. */
export function joinWallCap(pair) {
  if (pair.length !== 2 || pair.some(({generated: g}) => g?.kind !== 'fracWall' || g.version !== 5 || g.wall?.free !== 1))
    return {refused: 'Pick two separate free-form walls.'};
  const base = r => r.location[2] + r.generated.wall.z0;
  const support = base(pair[0]) <= base(pair[1]) ? 0 : 1;
  const a = pair[support], b = pair[1 - support], wall = a.generated.wall, top = b.generated.wall;
  if ('cap' in wall || 'cap' in top) return {refused: 'One wall already has a joined cap.'};
  if (pair.some(r => r.rotation[0] % 65536 || r.rotation[2] % 65536 || r.generated.blasts?.length)
      || top.openings?.length || wall.openings?.some(o => o.z1 >= wall.z1))
    return {refused: 'Use level, undamaged walls with no openings through the join or cap.'};
  const w = b.rotation[1] - a.rotation[1];
  if (w % 32768 || Math.abs(base(b) - a.location[2] - wall.z1) > EPS)
    return {refused: 'The cap must run parallel and rest directly on the wall.'};
  const angle = a.rotation[1] * Math.PI / 32768, sign = w % 65536 ? -1 : 1;
  const dx = b.location[0] - a.location[0], dy = b.location[1] - a.location[1];
  const x = dx * Math.cos(angle) + dy * Math.sin(angle), y = dy * Math.cos(angle) - dx * Math.sin(angle);
  const start = wall.x0 - (x + sign * (sign > 0 ? top.x0 : top.x1));
  const end = x + sign * (sign > 0 ? top.x1 : top.x0) - wall.x1;
  const height = top.z1 - top.z0, overhang = (top.y1 - top.y0 - (wall.y1 - wall.y0)) / 2;
  if (Math.abs(y + sign * (top.y1 + top.y0) / 2 - (wall.y1 + wall.y0) / 2) > EPS)
    return {refused: 'Centre the cap across the wall so both sides overhang equally.'};
  if (!(height > 0 && height <= 24) || [start, end, overhang].some(v => !Number.isFinite(v) || v < -EPS || v > 24 + EPS))
    return {refused: 'The cap must cover the wall, be at most 24 units high and extend at most 24 units on each side and end.'};
  if (bases(top.sides) || Object.values(trimsOf(top.sides) ?? {}).some(v => v !== 'none')
      || top.mapping || top.fragments || b.generated.posts === false || b.durability != null || b.flags || b.hidesWithFloor || b.tinted)
    return {refused: 'Use a plain cap without custom profiles, mapping, break settings or flags.'};
  const zones = namedZones(b.generated), trim = top.materials?.trim;
  if (zones.length && (!trim || trim.mapping || !['A', 'B'].every(f => top.sides?.[f]?.surface)
      || zones.some(([key, value]) => key === 'inside' || !same(value, trim))))
    return {refused: 'Use one material across both faces and the trim of the cap.'};
  if (!zones.length && !same(wall.look, top.look)) return {refused: 'Use the same look or name one cap material.'};
  const cap = {height, overhang: extent(overhang), start: extent(start), end: extent(end)};
  let generated = {...a.generated, wall: {...wall, cap}};
  if (trim) {
    const result = setZone(generated, 'trim', trim);
    if (result.problem) return {refused: result.problem.words};
    generated = result.generated;
  }
  return {support, generated, trimChanged: Boolean(trim && !same(trim, wall.materials?.trim))};
}
