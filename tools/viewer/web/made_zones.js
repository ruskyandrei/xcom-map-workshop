// Which slots of a made piece each of its zones draws in: the twin of tools/bake/made_zones.py, which says the rule (a
// named material takes the slots its look already draws the zone in; no slot is made). A look's zone table comes with
// its catalogue entry (looks.py listing's `zones`), the Bar's and the named looks' from ID_LOOK_ZONES; the cases both
// pass are tests/made_zone_cases.json (made_zones_test.mjs). Pure: it imports nothing.

export const ORDER = ['A.surface', 'A.band', 'B.surface', 'B.band', 'trim', 'top', 'underside', 'inside'];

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
 *  looks its faces show, `ownMesh` its own look's donor mesh. Throws for a face of a look `others` lacks. */
export function wallSlots(own, sides, others, ownMesh = null) {
  let total = own.sections;
  const offsets = new Map(), face = {}, trims = new Set(own.caps), interiors = new Set(own.interior == null ? [] : [own.interior]);
  for (const X of ['A', 'B']) {
    const [mesh, S] = shownOf(sides, X, ownMesh);
    if (mesh === null) { face[X] = [...own.faces[S]]; for (const s of own.trims[S]) trims.add(s); continue; }
    const L = others?.[mesh];
    if (!L) throw new Error(`no zone table of ${mesh}`);
    if (!offsets.has(mesh)) { offsets.set(mesh, total); total += L.sections; }
    const off = offsets.get(mesh);
    face[X] = L.faces[S].map(s => s + off);
    for (const s of L.trims[S]) trims.add(s + off);
    if (L.interior != null) interiors.add(L.interior + off);
  }
  const drawn = new Set([...face.A, ...face.B]), out = {};
  for (const X of ['A', 'B']) { out[`${X}.surface`] = face[X]; out[`${X}.band`] = face[X].length >= 2 ? face[X].slice(0, 1) : []; }
  out.trim = [...trims].filter(s => !drawn.has(s) && !interiors.has(s)).sort((a, b) => a - b);
  out.inside = own.interior == null ? [] : [own.interior];
  return out;
}

/** { zone: [slots] } of a made piece of `kind`. */
export function pieceSlots(kind, own, sides = null, others = null, ownMesh = null) {
  if (kind === 'fracWall') return wallSlots(own, sides, others ?? {}, ownMesh);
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
    for (const other of ORDER) {
      if (other === row.zone || other === 'inside' || other === ownFace || other.endsWith('.band')) continue;
      if ((zones[other] ?? []).some(s => mine.has(s)) && paths.get(other) !== row.path) row.shared.push(other);
    }
  }
  return out;
}
