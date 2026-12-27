"""The native edit's pieceDurability and a copy's durability, written after every copy is made.

A prop gets its own toughness under the actor. Its shared toughness and every other user of it stay as they
were. A fracturing piece gets health per fragment, but ignores bInvincible. To hold in battle it needs an empty
FragmentColumns and no links to its former columns (research/native/frac-hold.md). The Build passes the actors
that hold to frac_columns.edit_columns before any new links are made. The authored damage stays on the mesh.
"""
import struct

import cover_blocks
import native_copy
import native_lights
import piece_durability
import scene_metadata


def toughness(source, value):
    """The health and flags of a new toughness. Props keep their rules for which hits count. A fragile fracture
    always gets 1 HP, so a custom value on a fracturing piece needs that flag off. No new toughness has the
    exception that lets one damage class break an invincible prop."""
    if not piece_durability.valid_durability(value):
        raise ValueError(f'durability must be indestructible or a positive integer up to {piece_durability.MAX_DURABILITY}')
    if source['kind'] == 'fracture':
        return None if value == 'indestructible' else (value, [])
    flags = [f for f in source['flags'] if f in ('bFragile', 'bImmuneToAreaBurnDamage')]
    if value == 'indestructible':
        return source['health'] or scene_metadata.DEFAULT_TOUGHNESS_HEALTH, ['bInvincible', *flags]
    return value, flags


def release_fragments(g, p, walker, comp, target):
    """Let custom HP break a protected piece without opening holes the game ignored on its donor."""
    import frac_walls
    import made_blasts
    from mesh import fragment_mask
    before = g.export_data(target)
    start = native_lights.props_start(p, comp)
    after = frac_walls.allow_chunk_removal(g, walker, before, start)
    if after == before:
        # A copy with authored damage was already released by break_component. Keep its new mask.
        return
    # In-place blasts run later. Override even an inherited mask and its matching boxes.
    raw = p.effective(comp, 'EditorPaintedVisibleFragments')
    if raw and not all(mask := fragment_mask(raw)):
        after = frac_walls.painted_arrays(g, walker, after, start, made_blasts.visible_value(len(mask), []), bytes(4))
    g.relocate(target, after)


def write(g, p, original, actor, value, label, mapping=None, made=None):
    """Write on the actor, never its archetype. The original's layout and flags are still in the pristine map."""
    import frac_walls
    cls = p.cls(original)
    if not piece_durability.supports_durability_class(cls):
        raise ValueError(f'{label}: a {cls} does not support durability')
    source = scene_metadata.destruction(p, original)
    desired = toughness(source, value)
    record = dict(export=actor, label=label, kind=source['kind'], durability=value)
    # Made walls and slabs have their columns and component built according to this copy's request already.
    # A short wall section can be all posts. Those stay outside the columns even on a wall with custom HP.
    if made and made.get('posts') == made['fragments']:
        record['postsOnly'] = True
    if made and desired is None:
        return record
    walker, start = native_copy.Walker(p, g), native_lights.props_start(p, original)
    data = g.export_data(actor)
    if desired is None:
        data = native_lights.set_property(walker, g, data, start, 'FragmentColumns', 'ArrayProperty', None, bytes(4))
    else:
        health, flags = desired
        ref = cover_blocks.add_toughness(g, actor, health, flags)
        record.update(toughness=ref, health=health, flags=flags)
        data = native_lights.set_property(walker, g, data, start, 'Toughness', 'ObjectProperty', None, struct.pack('<i', ref))
        if source['kind'] == 'fracture':
            if p.effective(original, 'bAlwaysFracture', False):
                data = native_lights.set_property(walker, g, data, start, 'bAlwaysFracture', 'BoolProperty', None, bytes(1))
            # A floor or roof may keep drawing broken fragments and skip the tile update. Allow it to break
            # even when the donor had that setting and there were no authored blasts.
            comp = p.own(original, 'FracturedStaticMeshComponent')
            if not made and comp and frac_walls.keeps_chunks(p, comp):
                release_fragments(g, p, walker, comp, mapping[comp] if mapping else comp)
    g.relocate(actor, bytes(data))
    return record


def apply(st):
    """Write the requests on the clones and originals. Return the actors whose columns must lose all links."""
    import frac_walls
    p, g = st.p, st.g
    level = p.by_name['TheWorld.PersistentLevel']
    copies, originals = [], []
    made = {r['copy']: r for r in st.generated_records if r['kind'] in frac_walls.MADE}
    for copy, pose in zip(st.made, st.poses):
        if 'durability' in copy:
            source, actor = pose[:2]
            copies.append(write(g, p, source, actor, copy['durability'], copy.get('label') or copy['actor'],
                                copy['info']['mapping'], made.get(actor)))
    for edit in st.piece_durability:
        name = edit['name']
        actor = p.by_name.get(native_copy.PL + name)
        if not actor or p.exports[actor - 1]['outer'] != level:
            raise ValueError(f"{name}'s durability: the map has no such actor in its persistent level")
        originals.append(write(g, p, actor, actor, edit['durability'], name))
    if copies or originals:
        st.durability_record = dict(onCopies=copies, inPlace=originals)
    return {r['export'] for r in copies + originals if r['kind'] == 'fracture' and r['durability'] == 'indestructible'}


def verify(q, record, gone):
    """Read back the actor-local properties from the written map, including the rules that override fragment HP."""
    for rec in record['onCopies'] + record['inPlace']:
        actor, label = rec['export'], rec['label']
        if actor in gone:
            raise ValueError(f"{label}'s durability: the edit takes the piece out of the level")
        if rec.get('toughness'):
            ref = q.own(actor, 'Toughness')
            after = scene_metadata.destruction(q, actor)
            if (ref != rec['toughness'] or q.exports[ref - 1]['outer'] != actor
                    or after['health'] != rec['health'] or after['flags'] != rec['flags']):
                raise ValueError(f"{label}'s durability: the actor's own toughness did not read back as written")
        if rec['kind'] == 'fracture':
            columns = q.own(actor, 'FragmentColumns')
            if rec['durability'] == 'indestructible':
                if columns != bytes(4):
                    raise ValueError(f"{label}'s durability: its damage columns did not read back empty")
            else:
                comp = q.own(actor, 'FracturedStaticMeshComponent')
                if (not comp or q.effective(comp, 'bPreventChunkRemoval', False) or q.effective(actor, 'bAlwaysFracture', False)
                        or not columns or (not rec.get('postsOnly') and not struct.unpack_from('<i', columns)[0])):
                    raise ValueError(f"{label}'s durability: its fragments cannot break at the requested health")
        rec['readBack'] = True
