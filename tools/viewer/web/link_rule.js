// What moves as one with a piece (the broken props and car parts plan, S22): the keys a piece joins when the gizmo
// gathers what a pick takes along (gizmo.js linkFinder), so that the pieces sharing a key move, copy and delete
// together. Pure: no three.js, no document; its node test is link_rule_test.mjs.
//
// An assembly's core always goes together, whatever the rail's Linked pieces switch says: a car's or van's body and
// its glass, a door's leaf, a ladder (the compiler's assembly_core, families.json's `core`). An assembly's other
// parts (a car's doors and light bar, a flat-bed's side covers, a van's walls, base and roof, a door's frame) go with
// it while Linked pieces is on, and so do a prefab's other pieces and a named partner; with it off each is picked
// alone, as any piece, and the compiler builds it as a piece of its own.

/** A piece's place in its assembly, for linkKeys: { pivot, core } (core true when the piece is in the assembly's core),
 *  or null for a piece of none. `assembly` is the map's (or another map's) record ({ pivot, members, core }), `actor`
 *  the actor path of the piece's original (a copy's template). A record from before the core was served counts its
 *  pivot as the core. */
export function assemblyPlace(assembly, actor) {
  if (!assembly) return null;
  return { pivot: assembly.pivot, core: (assembly.core ?? [assembly.pivot]).includes(actor) };
}

/** The keys the piece `o` (its source record) joins besides its own actor and its user's group: `member` its place in
 *  its assembly (assemblyPlace), `links` the Linked pieces switch, `partnerHere` whether its named partner is among the
 *  pieces gathered (two pieces naming one missing partner stay apart). An original joins its assembly by the
 *  assembly's pivot; a copy joins the other pieces of its paste by its link tag (`prefab`: the paste gives each set of
 *  linked pieces copied a tag of its own, clipboard.js linkOf). */
export function linkKeys(o, member, links, partnerHere = false) {
  const scope = `${o.sourcePackage}|${o.layer}`, keys = [];
  if (member && (member.core || links)) {
    const set = o.added ? (o.prefab ? `prefab|${scope}|${o.prefab}` : null) : `assembly|${scope}|${member.pivot}`;
    if (set) keys.push(`set|${set}`);
  }
  if (!links) return keys;
  if (o.prefab) keys.push(`prefab|${scope}|${o.prefab}`);
  if (o.partner && partnerHere) keys.push(`${scope}|${o.partner}`);
  return keys;
}
