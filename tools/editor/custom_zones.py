"""Materials made from the user's pictures named on a made piece's zones (the asset library plan, 8.3 and 11.1; stage
L4a): what zone_edits.py's lowering asks of them, for the compiler and the page alike. A zone names one as
{material: {asset: "<id>", revision: n}} (tools/viewer/made_materials.py's rule); the material is the build's capture
of it (tools/viewer/asset_pins.py: the revision the store holds when the attempt starts, as a model's is), its uses and
bases tools/bake/material_pictures.py's.

A zone so named:

- is left to its look's own material, with a warning that names the use and the remedy, where the material is not
  captured (missing from the library, of a newer editor, unreadable, damaged, or a compile given no assets) or its
  use's base is not offered (material_bases.OFFERED);
- else goes on its look's slots as a game material does (made_zones.named_slots), each slot's row naming the asset:
  `{slot, material: {asset, revision, digest, use, base, route, phys}, destroyed: None}` on a fracturing piece. A
  material from pictures has no destroyed twin: its entry is left empty, so a broken wall keeps it (F-590's rule,
  EXP-193's C8A and C8B; the donor's entry is never left, F-599);
- is mapped as a game material is (zone_edits.mapped): its own mapping, else the piece's, else the material's default
  (mapping_of: its repeat in game units aligned to the world, and for one that repeats along only, fitted once across
  the zone, {mode: size, modeV: fit}: a dado band at the zone's foot).

    key_of(entry)            the zone's material as made_zones.named_slots tells two apart: its path, or 'asset:<id>'
    mapping_of(record)       the material's default surface mapping (uv_mapping's form)
    Captured(pins)           the build's capture of the materials (asset_pins.Pins) as the lowering asks it: by id,
                             dict(state, record, digest, revision, reason)
    judged(kind, mine, custom, row, say, words)   [(zone, entry, fit)] of the zones kept
"""
import made_materials

USE = {'fracWall': 'wall', 'fracSlab': 'floor', 'ground': 'ground'}


def key_of(entry):
    ref = made_materials.asset_of(entry)
    return 'asset:%s' % ref['asset'] if ref else made_materials.path_of(entry)


def mapping_of(record):
    """The material's default mapping (the module's notes: material_pictures.mapping)."""
    import material_pictures
    return material_pictures.mapping(record)


class Captured:
    """The build's capture (asset_pins.Pins, or None) asked by material id (the module's notes)."""

    def __init__(self, pins):
        self.pins = pins

    def __call__(self, aid):
        if self.pins is None:
            return dict(state='uncaptured', reason='this compile was given no assets to read it from: build it from '
                                                   "the editor or with the Build's --assets")
        row = self.pins.row('material', aid)
        if row is None or row['state'] != 'ok':
            return dict(state=row['state'] if row else 'missing', reason=(row or {}).get('reason'))
        try:
            m = self.pins.material(aid)
        except ValueError as error:
            return dict(state='damaged', reason=str(error))
        return dict(state='ok', record=m['record'], digest=m['digest'], revision=row['revision'])


STATE_WORDS = dict(missing='is not in the asset library', newer='was saved by a newer editor',
                   unreadable="can't be read", damaged="has files damaged on disk", uncaptured='was not captured')


def paint_materials(palette, pins, note):
    """Preserve each source in the strokes. Hand the writer a separate immutable capture by layer id.
    A missing layer invalidates the blend, including under an erase. Never omit the entire floor."""
    capture = Captured(pins)
    materials = {}
    for layer in palette['layers']:
        ref = layer.get('source')
        if not isinstance(ref, dict) or 'asset' not in ref:
            continue
        aid = ref['asset']
        got = capture(aid)
        if got['state'] != 'ok':
            why = got.get('reason') or STATE_WORDS.get(got['state'], 'is unavailable')
            raise ValueError('Paint layer %s needs the material %s, which %s. Restore or replace the source.'
                             % (layer['id'], aid, why))
        if got['revision'] != ref['revision']:
            note('Paint layer %s names revision %d of %s. The Build takes revision %d from the library.'
                 % (layer['id'], ref['revision'], aid, got['revision']))
        materials[layer['id']] = dict(asset=aid, revision=got['revision'], digest=got['digest'])
    return materials


def judged(kind, mine, custom, row, say, words):
    """[(zone, entry, fit)] of the zones naming materials from pictures (`mine` [(zone, entry)]) that go on: `fit` the
    lowering's record of one (label: its name; slot: each slot's row's material; surface: its default mapping; notes),
    the others given their rows and warnings through `row` and `say` (zone_edits' own)."""
    import material_bases
    import material_pictures
    out = []
    use = USE[kind]
    for zone, entry in mine:
        ref = made_materials.asset_of(entry)
        got = custom(ref['asset']) if custom else dict(state='uncaptured', reason='no assets were given')
        if got['state'] != 'ok':
            why = 'the material %s %s%s' % (ref['asset'], STATE_WORDS.get(got['state'], got['state']),
                                           ' (%s)' % str(got['reason']).rstrip('.') if got.get('reason') else '')
            row(zone, entry, 'missing', why, use=use)
            say('warn', 'custom-material-missing', "'s %s names a material from pictures, which the Build leaves off "
                "(the piece keeps its look's own material there): %s; restore it in the asset library and build again, "
                'with no change to the project' % (words[zone], why), zone=zone, material=ref['asset'])
            continue
        record = got['record']
        plan = material_pictures.plan(record, use)
        if not material_bases.offered((plan['base'], 'opaque', plan['route'])):
            status = material_bases.status((plan['base'], 'opaque', plan['route']))
            why = '%s is built on %s by %s, which is %s (%s)' % (
                material_pictures.USE_WORDS[use], plan['base'], plan['route'],
                material_bases.STATUS_WORDS.get(status[0], 'not drawn in the game yet'), status[1] or 'the support table')
            row(zone, entry, 'refused', why, use=use)
            say('warn', 'custom-material-use', "'s %s names the material %s, which the Build leaves off (the piece keeps "
                "its look's own material there): %s; name a game material there until a game run passes it"
                % (words[zone], record.get('name') or ref['asset'], why), zone=zone, material=ref['asset'])
            continue
        if got['revision'] != ref['revision']:
            say('note', 'custom-material-revision', "'s %s names revision %d of the material %s; the Build takes revision "
                '%d, the one the asset library holds' % (words[zone], ref['revision'], ref['asset'], got['revision']),
                zone=zone, material=ref['asset'])
        slot = dict(asset=ref['asset'], revision=got['revision'], digest=got['digest'], use=use, base=plan['base'],
                    route=plan['route'], phys=plan['phys'])
        out.append((zone, entry, dict(label='%s (%s)' % (record.get('name') or ref['asset'], ref['asset']), slot=slot,
                                      surface=mapping_of(record), notes=[])))
    return out


__all__ = ['Captured', 'USE', 'judged', 'key_of', 'mapping_of']
