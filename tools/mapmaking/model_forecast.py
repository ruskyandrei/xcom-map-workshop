"""What one placement of a model would add to a built map, before any build (the asset library plan, 10.8, its forecast
side; `mapmaker asset show <id>`): the exports the Build's own writers make of it, weighed by model_weight.weigh, the
table a build's manifest keeps as `assetWeight`.

    table, counted = forecast(record, files, digest, cache)

Counted: its mesh at its own size (made_model.build, written by gen_mesh.write: its vertex and index buffers), its
collision (the body setup's convex elements, frac_walls.body_setup_boxes) and each slot's textures (material_make's
mips, kept in the cache's materials/custom as a Build keeps them, written by texture_data). Not counted, being a
build's alone: each slot's material instance (a copy of a game material the Build finds in the map: a few hundred
bytes), and each placement's own light (a baked build's lightmaps; a quick build's has none). A placement at another
scale is another mesh; two placements at one scale share one mesh and every texture.
"""
import struct

import paths
paths.use('bake', 'upk', 'viewer', 'editor')


class _Names:
    """What the writers ask of a package being grown for its tags: a name's index (any stable number does to weigh)."""

    def __init__(self):
        self.names = {}

    def name(self, text):
        return self.names.setdefault(text, len(self.names) + 1)


def forecast(record, files, digest, cache=None):
    """(the weight table of one placement at its asset's own size, what it counts) for the model of `record` (its
    asset's record) and `files` (its files' bytes, model.glb's among them) of content `digest` (the module's notes)."""
    import asset_model
    import cover_blocks
    import frac_walls
    import gen_mesh
    import made_model
    import material_make
    import model_file
    import model_weight
    import model_writer
    data = files['model.glb']
    geo, _ = asset_model.cached(cache, digest, record, data)
    scale = [1.0, 1.0, 1.0]
    density, mode = float(record['light']['density']), record['collision']['mode']
    key = made_model.variant_key(digest, scale, mode, density)
    g = _Names()
    blobs, rows = {}, []
    charts = record['light'].get('charts', 'auto')
    lay = made_model.layout(geo, scale, density, key, charts)
    n = len(lay['cuts'])
    made = []
    for k in range(n):
        out = made_model.build(geo, scale, density, mode, None, (k, n), key, record['collision'].get('cell'), charts)
        made.append(dict(out['counts']))
        name = made_model.mesh_name(record['id'], key, (k, n))
        blobs[name] = gen_mesh.write(dict(out['mesh'], bodySetup=0), 0)
        rows.append(dict(asset=record['id'], kind='mesh', name=name))
        if out['solids']:
            body = name + '.BodySetup'
            spec = cover_blocks.RECIPES[1]['bodySetup']
            blobs[body] = struct.pack('<i', 0) + frac_walls.body_setup_boxes(g, out['solids'], spec) + struct.pack('<i', 0)
            rows.append(dict(asset=record['id'], kind='mesh', name=body, collision=True))
    model = asset_model.detail_of(model_file.read(bytes(data)), record.get('detail'))
    seen = set()
    for slot in record['slots']:
        for role, t in material_make.slot_textures(model, slot.get('source')).items():
            if t['key'] in seen:
                continue
            seen.add(t['key'])
            mips = material_make.encoded(cache, role, t['key'], t['make'])
            name = 'XComMapEdGeo.Materials.' + model_writer.texture_name(record['id'], t['key'], role)
            blobs[name] = material_make.texture_data(g, mips, role, 0, 0)
            rows.append(dict(asset=record['id'], kind='texture', name=name, role=role))
    table = model_weight.weigh(rows, blobs.get)
    counted = dict(meshes=n, textures=len(seen), collision=bool(any(r.get('collision') for r in rows)),
                   mesh=dict(vertices=sum(m['vertices'] for m in made), corners=lay['counts']['corners'],
                             triangles=lay['counts']['triangles'], charts=lay['charts']['count'],
                             method=lay['charts']['method'], split=lay['charts']['split'],
                             tried=[list(t) for t in lay['charts']['tried']], rects=[list(r) for r in lay['rects']],
                             collapsed=sum(m['collapsed'] for m in made)),
                   left=['each slot\'s material instance (a copy of a game material the Build finds in the map)',
                         'each placement\'s own light (a baked build\'s; a quick build gives none)'])
    return table, counted


__all__ = ['forecast']
