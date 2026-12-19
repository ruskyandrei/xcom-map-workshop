"""What the Build writes for its placed models (the asset library plan, 7.2, 8.3): their meshes, made once a variant
(made_model.py), and their materials and textures, made once an asset's slot and once a texture's content
(material_make.py), in the made pieces' package (frac_walls.PACKAGE, XComMapEdGeo) and one group of it, `Materials`
(GROUP), as the game's own content packages inside a map keep theirs (URB_Bar's ArcadeMachine: a forced-export package
with its Materials, Meshes and Textures groups, their objects' net indices counted with the package's own).

    check(generated)                    a model's request as the compiler hands it (asset_refs.model_problem's fields
                                        and the compiler's `build`), or ValueError
    Models(assets, template)            one Build's models: `assets` the build's captured assets (asset_pins.Pins),
                                        `template` the decoded mesh every model's mesh is written on (frac_slab's
                                        two-channel layout: the first model's donor's)
      .mesh(generated) -> (out, name)   the mesh of a model's copy (its cut's), made once a variant and cut
      .materials(g, p, walker, package, net, items) -> net objects added
                                        each slot's instance of every model item (item['skinMaterials']), their textures,
                                        and the group, written under the package `package` from net index `net`
      .report()                         what was written: meshes, instances and textures by name, their bytes, and what
                                        was shared
    names(asset, digest, slot, role)    bounded names of letters, digits and _ with the content's digest: two assets of
                                        one name or two contents of one asset never share one, any case
"""
import hashlib
import math
import struct

import asset_refs
import frac_slab
import gen_mesh
import made_model
import material_make

GROUP = 'Materials'
NAME_ID = 24
BUILD_FIELDS = ('digest', 'cut', 'placement', 'roles', 'collides', 'box')
HEX = set('0123456789abcdef')


def check(generated):
    """The request of a model's copy (the module's notes), or ValueError naming what is wrong."""
    client = {k: v for k, v in generated.items() if k != 'build'}
    problem = asset_refs.model_problem(client)
    if problem:
        raise ValueError(problem[1])
    b = generated.get('build')
    if not isinstance(b, dict) or sorted(k for k in b if k != 'breaks') != sorted(BUILD_FIELDS):
        raise ValueError("a model's request carries the compiler's build: {%s}" % ', '.join(BUILD_FIELDS))
    if 'breaks' in b:
        # (a model that breaks in battle: its hit points and what it leaves, model_breaks.py)
        import model_breaks
        model_breaks.check(b['breaks'])
    if not isinstance(b['digest'], str) or len(b['digest']) != 64 or set(b['digest']) - HEX:
        raise ValueError("a model's build names its asset's content digest")
    cut = b['cut']
    if not (isinstance(cut, list) and len(cut) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in cut)
            and 0 <= cut[0] < cut[1]):
        raise ValueError("a model's cut is [k, n]: the k-th of the n meshes it is made as (the compiler's)")
    box = b['box']
    if not (isinstance(box, list) and len(box) == 6 and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                                            and math.isfinite(v) for v in box)):
        raise ValueError("a model's build names its box")
    return generated


def _stem(asset):
    return ''.join(c if c.isalnum() else '_' for c in str(asset)[:NAME_ID])


def texture_name(asset, key, role):
    return 'XMW_%s_%s_%s' % (_stem(asset), key[:12], material_make.SUFFIX[role])


def instance_name(asset, digest, slot):
    return 'XMW_%s_%s_M%d' % (_stem(asset), digest[:12], slot)


class Models:
    def __init__(self, assets, template=None):
        self.assets = assets
        self.template = template
        self.meshes = {}            # (variant key, cut) -> (out, name)
        self.instances = {}         # (digest, slot) -> export
        self.textures = {}          # texture key -> export
        self.written = dict(instances=[], textures=[], shared=dict(textures=0, instances=0))

    def _model(self, generated):
        if self.assets is None:
            raise ValueError('the Build was given no captured assets, so it can\'t make the model %s'
                             % generated['model']['asset'])
        m = self.assets.model(generated['model']['asset'])
        if m['digest'] != generated['build']['digest']:
            raise ValueError('the model %s is not the content it was compiled with: compile it again'
                             % generated['model']['asset'])
        return m

    def key(self, generated):
        record = self._model(generated)['record']
        return made_model.variant_key(generated['build']['digest'], asset_refs.scale_of(generated),
                                      record['collision']['mode'], float(record['light']['density']))

    def mesh(self, generated):
        """(out, name) of the mesh of a model's copy (made_model.build's out), made once a variant and cut."""
        m = self._model(generated)
        record = m['record']
        key = self.key(generated)
        cut = tuple(generated['build']['cut'])
        if (key, cut) not in self.meshes:
            geo = self.assets.geometry(generated['model']['asset'])
            charts = record['light'].get('charts', 'auto')
            out = made_model.build(geo, asset_refs.scale_of(generated), float(record['light']['density']),
                                   record['collision']['mode'], self.template, cut, key,
                                   record['collision'].get('cell'), charts)
            box = made_model.local_box(geo, asset_refs.scale_of(generated), float(record['light']['density']),
                                       cut if cut[1] > 1 else None, key, charts)
            if any(abs(a - b) > 0.01 for a, b in zip(box, generated['build']['box'])):
                raise ValueError('the model %s does not stand in the box it was compiled with: compile it again'
                                 % generated['model']['asset'])
            self.meshes[(key, cut)] = (out, made_model.mesh_name(generated['model']['asset'], key, cut))
        return self.meshes[(key, cut)]

    def materials(self, g, p, walker, package, net, items, control, pool=None, cache=None):
        """Each model item's slots' instances (item['skinMaterials']), written once a slot of an asset's content, and
        their textures, once a texture's content, all in the group GROUP of `package` from net index `net` (the group's
        own first). `control`: the map's control instance (material_control.MATERIAL, frac_walls._find_material).
        Returns how many net objects were added."""
        import model_file
        if not items:
            return 0
        template = material_make.control_texture(g, p, control, walker)
        counted = 0
        group = g.add_export(package, struct.pack('<i', net) + struct.pack('<ii', g.name('None'), 0), number=0,
                             name_index=g.name(GROUP))
        e = g.entries[group - 1]
        # (a group's entry: a package's under its package, with no generations of its own: 68 bytes, as the game's)
        e.data[:] = bytes(e.data[:44]) + struct.pack('<I', 0) + bytes(16) + struct.pack('<I', 0)
        e.put('<i', 8, package)
        counted += 1
        read = {}
        for item in items:
            gen = item['generated']
            m = self._model(gen)
            aid, digest = gen['model']['asset'], m['digest']
            if digest not in read:
                # (the parts of its detail level only: another level's vertex colours paint nothing of it)
                import asset_model
                read[digest] = asset_model.detail_of(model_file.read(bytes(m['data'])), m['record'].get('detail'))
            model = read[digest]
            mats = []
            for k, slot in enumerate(m['record']['slots']):
                if (digest, k) in self.instances:
                    self.written['shared']['instances'] += 1
                    mats.append(self.instances[(digest, k)])
                    continue
                textures = {}
                for role, t in material_make.slot_textures(model, slot.get('source')).items():
                    if t['key'] in self.textures:
                        self.written['shared']['textures'] += 1
                        textures[role] = self.textures[t['key']]
                        continue
                    mips = material_make.encoded(cache, role, t['key'], t['make'], pool)
                    name = texture_name(aid, t['key'], role)
                    body = material_make.texture_data(g, mips, role, net + counted, g.next_offset())
                    index = g.add_export(template, body, number=0, name_index=g.name(name))
                    g.entries[index - 1].put('<i', 8, group)
                    counted += 1
                    self.textures[t['key']] = textures[role] = index
                    self.written['textures'].append(dict(name=name, export=index, role=role, side=mips[0][0],
                                                         mips=len(mips), bytes=len(body), asset=aid, key=t['key'][:16]))
                name = instance_name(aid, digest, k)
                # (its glow strength the record's; a slot naming a library material is built with the file's own:
                # model_slots' note, which the compiler shows)
                data = material_make.instance_data(g, p, control, walker, textures, net + counted, name,
                                                   float(slot.get('glow', material_make.GLOW)))
                index = g.add_export(control, data, number=0, name_index=g.name(name))
                g.entries[index - 1].put('<i', 8, group)
                counted += 1
                self.instances[(digest, k)] = index
                self.written['instances'].append(dict(name=name, export=index, asset=aid, slot=k, bytes=len(data),
                                                      glow=float(slot.get('glow', material_make.GLOW)),
                                                      textures={r: g_name(g, i) for r, i in textures.items()}))
                mats.append(index)
            item['skinMaterials'] = mats
        return counted

    def report(self):
        return dict(meshes=sorted({name for _, name in self.meshes.values()}), **self.written)


def g_name(g, index):
    """An export's name as the grower holds it (its entry's name and number)."""
    e = g.entries[index - 1]
    name = g.names[e.get('<i', 12)] if hasattr(g, 'names') else str(e.get('<i', 12))
    number = e.get('<i', 16)
    return name if number == 0 else '%s_%d' % (name, number - 1)


def template_of(p, donor_mesh):
    """The decoded mesh a Build's models are written on (the module's notes)."""
    return frac_slab.two_channels(gen_mesh.read(p, donor_mesh))


__all__ = ['BUILD_FIELDS', 'GROUP', 'Models', 'check', 'instance_name', 'template_of', 'texture_name']
