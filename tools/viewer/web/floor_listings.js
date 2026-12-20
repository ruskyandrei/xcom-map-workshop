// The building floors a piece is listed on, as the Build lists it (refactor stage P8; floors.js holds the rules:
// touchedFloors, ruleListing, copyFloors, floorAt, carriedListing; tools/bake/buildings.py the Build's side). Here:
// - where the project's buildings list a piece, by the game editor's rule from the box of what is drawn of it where it
//   stands, the map's own buildings changed carrying what the map saved (projectListings; never to a placed model,
//   listed by its own box and collision);
// - where the map's own buildings that are not changed list it: its saved listings, or a copy's moved to the floor it
//   stands in (mapListings), a made shape's and a placed model's by its own box (shellListings); both together
//   (listingsNow);
// - the key of the pieces' edits (moved, deleted) that the cutaway and the ground grid follow (editedKey).
//
// createFloorListings takes what it needs of app.js as one argument object, when app.js makes it: the buildings and
// the map's buildings changed, a piece's box and its original's carried to where it stands. It keeps no state of its
// own: what it works out for a piece is kept on the piece's root (its listings and their key).
import { buildings, buildingsVersion, data, foreignTemplates, roots } from './editor_state.js';
import { carriedListing, copyFloors, floorAt, floorMapOf, floorsOf, listCollides, LISTED_CLASSES, madeShapeListings,
         ruleListing, sourceFloorMatch, touchedFloors } from './floors.js';
import { placedPose } from './gizmo.js';
import { MADE_KINDS } from './piece_records.js';
import { targetKey } from './project.js';
import { short } from './dom_words.js';

export function createFloorListings({ allBuildings, boxOf, mapEdits, mapIdOf, movedBox, originalOf, vertexBox }) {
  // (the classes a building floor lists: floors.js LISTED_CLASSES)
  // Where the project's buildings list a piece, by the game editor's rule as the Build applies it (floors.js
  // touchedFloors and ruleListing; tools/bake/buildings.py): from the box of what is drawn of it where it stands.
  function projectListings(root) {
    const o = root.userData.source;
    if (!allBuildings().some(b => b.project) || o.cover || o.ladder || o.hidden || !LISTED_CLASSES.has(o.actorClass)) return [];
    // (a made shape of the ground role is in no building's floors: the made shells plan, 6.8)
    if (o.added?.generated?.kind === 'shell' && o.added.generated.shell?.role === 'ground') return [];
    const key = `${buildingsVersion}|${root.matrix.elements.join(',')}|${root.userData.hidesWithFloor ? 'h' : ''}`;
    if (root.userData.ownListingsKey === key) return root.userData.ownListings;
    const out = [], rough = boxOf(root)?.slice();
    // (a piece made from numbers is not its donor: the rule lists it by its own box, and nothing its donor's map saved
    // of the donor is carried, as the compiler's carry leaves it out: building_edits.py; F-278)
    const made = MADE_KINDS.has(o.added?.generated?.kind);
    const template = o.added && !made && (o.foreign ? foreignTemplates.get(`${targetKey(o.added.from)}|${o.component}`) : originalOf(o));
    const sourceBuildings = template && (template.foreign?.buildings ?? data.buildings);
    const before = template && { location: template.floorLocation ?? template.location, rotation: template.rotation };
    const pose = before && placedPose(o, root.matrix, root.userData.sizeBy ?? null);
    const authored = new Set();
    // The rule's answer for a box against floors, as [[floor, cutdownFloor]]. A piece that collides with nothing is on
    // none: the game lists what touches a floor volume, and only a piece that collides touches one (F-87; `collides`
    // false in exports that carry it, the Build's native_copy.collides).
    // (a piece the project lists with its floor though it collides with nothing, F-148: the rule without that test, and
    // with no listing of the map's to carry, the rule's answer: buildings.py rule, forced)
    // (a made shape collides by its own collision mode, whatever its donor: floors.js listCollides, buildings.rule's
    // `collides`; review finding 11c. The rule its donor's map saved a listing by, carried in a changed map building,
    // tests its donor's, as the Build's edit does)
    const own = listCollides(o.added?.generated, o.collides);
    const forced = root.userData.hidesWithFloor === true && !own;
    const collides = own || forced, donorCollides = o.collides !== false || forced;
    const ruleOf = lists => (at, floors) => (lists ? ruleListing(touchedFloors(at, floors), Boolean(o.cutout)).map(l => [l.floor, l.cutdownFloor]) : []);
    const rule = ruleOf(collides), donorRule = ruleOf(donorCollides);
    const carry = (saved, oldRule, newRule, fmap) => (forced && !saved.length ? newRule : carriedListing(saved, oldRule, newRule, fmap).entries);
    if (rough) {
      let box = null;
      for (const b of allBuildings()) {
        if (!b.project) continue;
        if (b.map) {
          // one of the map's own, changed (map buildings plan, section 3): what the map saved where the rule's answer
          // did not change, with the old boxes at the piece's old pose against the new boxes at its new pose. A placed
          // model is not its record's `from`, a hint: nothing the map saved of that piece is carried, and the rule's
          // answer by its own box and collision is its listing, as the Build's buildings.edit gives a `made` candidate
          // (KB-170, KB-202). A made shape still carries its donor's, as the Build does (KB-201).
          const original = o.foreign || o.added?.generated?.kind === 'model' ? null : originalOf(o);
          const saved = (original?.floors ?? []).filter(l => l.building === b.map.id).map(l => [l.floor, l.cutdownFloor]);
          if (!saved.length && !touchedFloors(rough, b.floors, -Infinity).length) continue;
          box ??= boxOf(root, true)?.slice();
          if (!box) break;
          const old = !original ? null : !o.added && !root.userData.edit ? box : vertexBox(original);
          const fmap = floorMapOf(b.map.floors.map(f => f.volumes.map(short)), b.project.floors.map(f => f.volumes));
          const oldRule = old ? donorRule(old, b.map.floors) : [];
          const newRule = old || !original ? rule(box, b.floors) : [];
          for (const [floor, cut] of carry(saved, oldRule, newRule, fmap)) out.push({ building: b.id, floor, cutdownFloor: cut });
          continue;
        }
        // a building that comes from the piece's own map: what the map saved (its hand-made inclusion and exclusion
        // lists among it) where the rule gives the same with the map's boxes as with the building's, which may have been
        // edited since (the Build's buildings.members with the compiler's carry)
        const match = sourceBuildings && sourceFloorMatch(sourceBuildings, b.floors, before, pose, root.userData.sizeBy ?? null);
        if (match) {
          authored.add(b.project.id);
          const saved = (template.floors ?? []).filter(l => l.building === match.building.id).map(l => [l.floor, l.cutdownFloor]);
          box ??= boxOf(root, true)?.slice();
          const [oldRule, newRule] = box ? [rule(box, match.moved), rule(box, b.floors)] : [[], []];
          for (const [floor, cut] of carry(saved, oldRule, newRule, match.floorMap)) out.push({ building: b.id, floor, cutdownFloor: cut });
          continue;
        }
        if (!touchedFloors(rough, b.floors, -Infinity).length) continue;
        box ??= boxOf(root, true)?.slice();
        if (!box) break;
        for (const [floor, cut] of rule(box, b.floors)) out.push({ building: b.id, floor, cutdownFloor: cut });
      }
    }
    root.userData.authoredFloors = authored;
    root.userData.ownListingsKey = key; root.userData.ownListings = out;
    return out;
  }
  const listingsNow = root => (allBuildings().some(b => b.project) ? [...mapListings(root), ...projectListings(root)] : mapListings(root));
  // Where the map's own buildings that are not changed list a piece: its saved listings, or a copy's moved to the floor
  // it stands in (copyFloors, as the Build's edit_floor_caches). A changed or deleted one lists nothing here: its
  // listing is projectListings', and a copy standing in a changed one is left to it (its floor found by its new boxes).
  // A piece the project lists with its floor though it collides with nothing (F-148) is also listed in the map's own
  // buildings that are not changed and list it nowhere, by the rule without its collision test (the Build's
  // native_copy.list_forced): with what is listed already (`have`).
  function withForced(root, have) {
    const o = root.userData.source;
    if (!root.userData.hidesWithFloor || o.collides !== false || !data.buildings?.length) return have;
    const edits = mapEdits(), box = boxOf(root, true)?.slice();
    if (!box) return have;
    const out = [...have];
    for (const b of data.buildings) {
      if (edits.exportIds.has(b.id) || have.some(l => l.building === b.id)) continue;
      for (const l of ruleListing(touchedFloors(box, b.floors), Boolean(o.cutout))) out.push({ building: b.id, floor: l.floor, cutdownFloor: l.cutdownFloor });
    }
    return out;
  }
  function mapListings(root) {
    const o = root.userData.source, edits = mapEdits(), keep = l => !edits.exportIds.has(l.building);
    if (!o.added && !root.userData.edit) return withForced(root, edits.exportIds.size ? (o.floors || []).filter(keep) : o.floors || []);
    // (a placed model too: listed by its own box, never its donor's, as a made shape of the structure role)
    if (['shell', 'model'].includes(o.added?.generated?.kind)) return shellListings(root, edits);
    const original = originalOf(o), listings = original?.floors ?? [];
    if (!listings.length || !(data.exporterVersion >= 15) || !data.buildings?.length) return withForced(root, []);
    const key = `${root.matrix.elements.join(',')}|${buildingsVersion}|${root.userData.hidesWithFloor ? 'h' : ''}`;
    if (root.userData.listingsKey === key) return root.userData.listings;
    const exported = data.buildings, index = new Map(exported.map((b, i) => [b.id, i]));
    const before = vertexBox(original);
    if (!before) return [];
    const live = new Map(buildings.map(b => [b.id, b]));
    const now = exported.map(b => {
      if (!edits.exportIds.has(b.id)) return b;
      const record = live.get(mapIdOf(b));
      return { ...b, floors: record ? floorsOf(record) : [] };
    });
    const from = { location: original.location, rotation: original.rotation }, pose = placedPose(o, root.matrix, root.userData.sizeBy ?? null);
    const here = floorAt(exported, before), there = floorAt(now, movedBox(before, from, pose, root.userData.sizeBy ?? null));
    const result = there && edits.exportIds.has(exported[there.building].id) ? []
      : copyFloors(listings.filter(l => index.has(l.building) && keep(l)).map(l => ({ ...l, building: index.get(l.building) })),
                   here, there, b => exported[b].floors.length).map(l => ({ ...l, building: exported[l.building].id }));
    root.userData.listingsKey = key; root.userData.listings = withForced(root, result);
    return root.userData.listings;
  }
  // A made shape in the map's own buildings that are not changed (floors.js madeShapeListings, the Build's
  // list_made_walls): one of the structure role by the rule from the box of what is drawn of it, one of the ground role
  // in none; never its donor's listings carried (review finding 14). The rule lists it when it collides by its own
  // collision mode, whatever its donor (floors.js listCollides; finding 11c), or when it is listed with its floor
  // (F-148). Kept on the root by its place, the buildings, its numbers and its drawn box (its mesh may load after it is
  // placed).
  function shellListings(root, edits) {
    const o = root.userData.source, rough = boxOf(root);
    if (!rough || !data.buildings?.length) return [];
    const listed = listCollides(o.added.generated, o.collides) || root.userData.hidesWithFloor === true;
    const key = `${root.matrix.elements.join(',')}|${buildingsVersion}|${listed ? 'l' : ''}|${rough.join(',')}|${[...edits.exportIds].join(',')}`;
    if (root.userData.listingsKey === key) return root.userData.listings;
    const near = data.buildings.some(b => !edits.exportIds.has(b.id) && touchedFloors(rough, b.floors, -Infinity).length);
    const box = near ? boxOf(root, true)?.slice() : null;
    root.userData.listingsKey = key;
    root.userData.listings = madeShapeListings(o.added.generated.shell ?? null, box, data.buildings, edits.exportIds, listed, Boolean(o.cutout));
    return root.userData.listings;
  }
  // After an edit ends (a drag let go, an undo): copies and moved pieces may stand in other floors now, and the Floor
  // tiles overlay hatches moved and deleted pieces' tiles. The cutaway follows when what it depends on changed.
  // (cutKey, the edits the cutaway last followed: cutaway.js)
  function editedKey() {
    let key = '';
    for (const r of roots.values()) {
      if (r.userData.edit || r.userData.deleted) key += `${r.userData.source.id}:${r.userData.deleted ? 'x' : r.matrix.elements.join(',')}|`;
      if (r.userData.hidesWithFloor) key += `${r.userData.source.id}:h|`;
    }
    return key;
  }

  return { editedKey, listingsNow, projectListings };
}
