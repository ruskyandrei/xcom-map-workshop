// Which slots of a made piece each of its zones draws in: the twin of tools/bake/made_zones.py, which says the rule (a
// named material takes the slots its look already draws the zone in; no slot is made). A look's zone table comes with
// its catalogue entry (looks.py listing's `zones`), the Bar's and the named looks' from ID_LOOK_ZONES; the cases both
// pass are tests/made_zone_cases.json (made_zones_test.mjs). Pure: it imports nothing.

export const ORDER = ['A.surface', 'A.band', 'A.trim', 'B.surface', 'B.band', 'B.trim', 'trim', 'top', 'underside', 'inside'];

// the zone tables of the looks named by an id (wall_looks.json, slab_looks.json, ground_looks.json: their recipes'
// slots), held to Python's look_zones by test_made_zones.py
export const ID_LOOK_ZONES = Object.freeze({
  fracWall: { 'bar-inside': { faces: { A: [0, 1], B: [2, 3] }, trims: { A: [4], B: [4] }, caps: [4], interior: 5, sections: 6 } },
  fracSlab: { roof: { top: [0], underside: [1], edge: [0], sections: 2 }, floor: { top: [0], underside: [1], edge: [0], sections: 2 } },
  ground: { default: { top: [0], sections: 1 } },
});

const shownOf = (sides, X, ownMesh) => {
  const v = sides?.[X] ?? X;
  if (v && typeof v === 'object') return v.look.mesh === ownMesh ? [null, v.side] : [v.look.mesh, v.side];
  return [null, v];
};

/** { zone: [slots] } of a wall: `own` its look's table, `sides` its faces' bases, `others` { mesh: table } of the other
 *  looks its faces show and its faces' trims come from, `ownMesh` its own look's donor mesh, `trims` its faces' trims
 *  ({ A?, B? }: 'none', a letter or { look, side }; made_materials.js trimsOf). Throws for a look `others` lacks. */
export function wallSlots(own, sides, others, ownMesh = null, trims = null) {
  let total = own.sections;
  const offsets = new Map(), face = {}, trimsOf = {}, interiors = new Set(own.interior == null ? [] : [own.interior]);
  const tableOf = mesh => { const L = others?.[mesh]; if (!L) throw new Error(`no zone table of ${mesh}`); return L; };
  const offsetOf = (mesh, L) => { if (!offsets.has(mesh)) { offsets.set(mesh, total); total += L.sections; } return offsets.get(mesh); };
  for (const X of ['A', 'B']) {
    const [mesh, S] = shownOf(sides, X, ownMesh);
    if (mesh === null) { face[X] = [...own.faces[S]]; trimsOf[X] = new Set(own.trims[S]); continue; }
    const L = tableOf(mesh), off = offsetOf(mesh, L);
    face[X] = L.faces[S].map(s => s + off);
    trimsOf[X] = new Set(L.trims[S].map(s => s + off));
    if (L.interior != null) interiors.add(L.interior + off);
  }
  // (each face's trims where its `trims` names them: wall_profile.faced's order, after the faces' looks)
  for (const X of ['A', 'B']) {
    const t = trims?.[X] ?? null;
    if (t === null) continue;
    if (t === 'none') { if (face[X].length) trimsOf[X] = new Set(); continue; }
    const [mesh, S] = shownOf({ [X]: t }, X, ownMesh);
    let L = own, off = 0;
    if (mesh !== null) { L = tableOf(mesh); off = offsetOf(mesh, L); if (L.interior != null) interiors.add(L.interior + off); }
    if (face[X].length) trimsOf[X] = new Set(L.trims[S].map(s => s + off));
  }
  const drawn = new Set([...face.A, ...face.B]), out = {};
  const left = set => [...set].filter(s => !drawn.has(s) && !interiors.has(s)).sort((a, b) => a - b);
  for (const X of ['A', 'B']) {
    out[`${X}.surface`] = face[X]; out[`${X}.band`] = face[X].length >= 2 ? face[X].slice(0, 1) : [];
    out[`${X}.trim`] = left(trimsOf[X]);
  }
  out.caps = left(new Set(own.caps));
  out.trim = left(new Set([...own.caps, ...trimsOf.A, ...trimsOf.B]));
  out.inside = own.interior == null ? [] : [own.interior];
  return out;
}

/** { zone: [slots] } of a made piece of `kind`. */
export function pieceSlots(kind, own, sides = null, others = null, ownMesh = null, trims = null) {
  if (kind === 'fracWall') return wallSlots(own, sides, others ?? {}, ownMesh, trims);
  if (kind === 'fracSlab') return { top: [...own.top], underside: [...own.underside] };
  return { top: [...own.top] };
}

/** [{ zone, path, slots, shared, lost, empty }] of the named zones `named` [[zone, path]] (made_zones.py named_slots). */
export function namedSlots(zones, named) {
  const paths = new Map(named), taken = new Map(), out = [];
  for (const zone of [...ORDER.filter(z => paths.has(z)), ...named.map(([z]) => z).filter(z => !ORDER.includes(z))]) {
    const path = paths.get(zone), X = zone.includes('.') ? zone.split('.')[0] : null;
    let slots = [...(zones[zone] ?? [])];
    if (zone.endsWith('.surface') && paths.has(`${X}.band`)) { const band = zones[`${X}.band`] ?? []; slots = slots.filter(s => !band.includes(s)); }
    const kept = [], lost = [];
    for (const s of slots) {
      if (taken.has(s) && taken.get(s)[1] !== path) lost.push(s);
      else { kept.push(s); if (!taken.has(s)) taken.set(s, [zone, path]); }
    }
    out.push({ zone, path, slots: kept, lost, empty: !(zones[zone] ?? []).length, shared: [] });
  }
  for (const row of out) {
    const mine = new Set(row.slots), ownFace = row.zone.endsWith('.band') ? `${row.zone.split('.')[0]}.surface` : null;
    const faceTrim = row.zone.endsWith('.trim');
    for (const other of ORDER) {
      if (other === row.zone || other === 'inside' || other === ownFace || other.endsWith('.band')) continue;
      // (the wall's trims hold each face's: a face's trims share with the other face's and the caps)
      if ((row.zone === 'trim' && other.endsWith('.trim')) || (faceTrim && other === 'trim')) continue;
      if ((zones[other] ?? []).some(s => mine.has(s)) && paths.get(other) !== row.path) row.shared.push(other);
    }
    if (faceTrim && (zones.caps ?? []).some(s => mine.has(s)) && paths.get('trim') !== row.path) row.shared.push('caps');
  }
  return out;
}
