"""What the Build writes for its placed models (the asset library plan, 7.2, 8.3): their meshes, made once a variant
(made_model.py), and their materials and textures, made once an asset's slot and once a texture's content
(material_make.py), in the made pieces' package (frac_walls.PACKAGE, XComMapEdGeo) and one group of it, `Materials`
(GROUP), as the game's own content packages inside a map keep theirs (URB_Bar's ArcadeMachine: a forced-export package
with its Materials, Meshes and Textures groups, their objects' net indices counted with the package's own).

    check(generated)                    a model's request as the compiler hands it (asset_refs.model_problem's fields
                                        and the compiler's `build`, its `slots`, `breaks`, `offset` and `tops`
                                        optional), or ValueError. `offset` ({move, turn, size}, model_wrecks.offset_of's):
                                        a placement built broken (stage B3, D30), the wreck asset it names drawn moved,
                                        turned and sized as its whole model's record places it, a variant of its own.
                                        `tops` ([[x0, y0, z0, x1, y1, z1]], made_cursors.deck_slabs'): a deck's tops,
                                        in world units, the slabs its cursor floors break under (its first mesh's)
    slot_plans(generated, record)       what each slot of the model is built as: the compiler's `build.slots` (each
                                        dict(base, route, built, cutoff, backs): material_bases.plan's), or for a
                                        request without them every slot opaque on the control's copy, as before L1d
    Models(assets, template)            one Build's models: `assets` the build's captured assets (asset_pins.Pins),
                                        `template` the decoded mesh every model's mesh is written on (frac_slab's
                                        two-channel layout: the first model's donor's)
      .mesh(generated) -> (out, name)   the mesh of a model's copy (its cut's), made once a variant and cut
      .materials(g, p, walker, package, net, items) -> net objects added
                                        each slot's instance of every model item (item['skinMaterials']), their textures,
                                        and the group, written under the package `package` from net index `net`: by its
                                        plan's route, the control copied (material_make.instance_data) or an instance
                                        of its base's master written from names and values (material_recipe), each
                                        texture DXT1 or DXT5 as its base reads it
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
import material_bases
import material_make

GROUP = 'Materials'
NAME_ID = 24
BUILD_FIELDS = ('digest', 'cut', 'placement', 'roles', 'collides', 'box')
OPTIONAL_FIELDS = ('breaks', 'slots', 'offset', 'tops')
PLAN_FIELDS = ('base', 'route', 'built', 'cutoff', 'backs')
HEX = set('0123456789abcdef')


def check(generated):
    """The request of a model's copy (the module's notes), or ValueError naming what is wrong."""
    client = {k: v for k, v in generated.items() if k != 'build'}
    problem = asset_refs.model_problem(client)
    if problem:
        raise ValueError(problem[1])
    b = generated.get('build')
    if not isinstance(b, dict) or sorted(k for k in b if k not in OPTIONAL_FIELDS) != sorted(BUILD_FIELDS):
        raise ValueError("a model's request carries the compiler's build: {%s}" % ', '.join(BUILD_FIELDS))
    if 'slots' in b:
        _check_plans(b['slots'])
    if 'breaks' in b:
        # (a model that breaks in battle: its hit points and what it leaves, model_breaks.py)
        import model_breaks
        model_breaks.check(b['breaks'])
    if 'offset' in b:
        # (a placement built broken: its wreck where its whole model's record puts it, model_wrecks.py)
        _check_offset(b['offset'])
        if 'breaks' in b:
            raise ValueError("a model built broken is its wreck alone: it breaks no further")
    if 'tops' in b and not (isinstance(b['tops'], list) and all(
            isinstance(t, list) and len(t) == 6 and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                                         and math.isfinite(v) for v in t)
            and t[0] < t[3] and t[1] < t[4] and t[2] <= t[5] for t in b['tops'])):
        raise ValueError("a deck model's tops are boxes [x0, y0, z0, x1, y1, z1] (the compiler's)")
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


def _check_offset(o):
    def number(v, low, high):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and low <= v <= high
    if not (isinstance(o, dict) and sorted(o) == ['move', 'size', 'turn'] and isinstance(o['move'], list)
            and len(o['move']) == 3 and all(number(v, -1e6, 1e6) for v in o['move']) and number(o['turn'], -360, 360)
            and number(o['size'], 0.01, 100)):
        raise ValueError("a model built broken stands by its wreck's offset {move: [x, y, z], turn, size}")


def _check_plans(plans):
    if not isinstance(plans, list):
        raise ValueError("a model's build names each slot's plan in a list")
    for k, plan in enumerate(plans):
        if not isinstance(plan, dict) or sorted(p for p in plan if p != 'material') != sorted(PLAN_FIELDS):
            raise ValueError("a model's slot %d is planned as {%s}" % (k, ', '.join(PLAN_FIELDS)))
        m = plan.get('material')
        if m is not None and not (isinstance(m, dict) and isinstance(m.get('asset'), str)
                                  and isinstance(m.get('digest'), str) and len(m['digest']) == 64):
            raise ValueError("a model's slot %d is bound to a library material as {asset, revision, digest}" % k)
        base = material_bases.BASES.get(plan['base'])
        if base is None or plan['route'] not in base['routes']:
            raise ValueError("a model's slot %d names no base and route the Build writes (%s by %s)"
                             % (k, plan['base'], plan['route']))
        if plan['built'] not in ('OPAQUE', 'MASK', 'BLEND') or not isinstance(plan['backs'], bool):
            raise ValueError("a model's slot %d is built OPAQUE, MASK or BLEND, with backs or not" % k)
        # (glTF's alphaCutoff, as the reader and the planner take it: 0 or more, 0 keeping every texel; KB-174)
        if plan['cutoff'] is not None and not (isinstance(plan['cutoff'], (int, float))
                                               and not isinstance(plan['cutoff'], bool)
                                               and math.isfinite(plan['cutoff']) and plan['cutoff'] >= 0):
            raise ValueError("a model's slot %d is cut at a value of 0 or more" % k)


DRAWS = dict(OPAQUE='opaque', MASK='cutout', BLEND='glass')


def slot_plans(generated, record):
    """Each slot's plan (the module's notes), material_make's form: base, route, draws, cutoff, backs."""
    given = (generated.get('build') or {}).get('slots')
    if given is None:
        return [dict(base=material_bases.FALLBACK, route='copy', draws='opaque', cutoff=None, backs=False)
                for _ in record['slots']]
    return [dict(base=p['base'], route=p['route'], draws=DRAWS[p['built']], cutoff=p['cutoff'], backs=p['backs'],
                 **({'material': dict(p['material'])} if p.get('material') else {}))
            for p in given]


def backs_of(geo, plans):
    """(the slots planned with backs that the geometry draws, the slots it has backs of): sets of slot indices, the
    slot k's triangles those of the file's material geo['slots'][k] as asset_model.with_backs takes them. A slot planned
    with backs that the detail level built draws none of has nothing to turn round, so it is no disagreement (KB-173)."""
    import numpy as np
    material = np.asarray(geo['material'])
    back = np.asarray(geo['back'], bool) if geo.get('back') is not None else np.zeros(len(material), bool)
    slots = list(geo.get('slots') or [])
    planned = {k for k, p in enumerate(plans) if p['backs'] and k < len(slots) and (material[~back] == slots[k]).any()}
    made = {k for k, s in enumerate(slots) if (material[back] == s).any()}
    return planned, made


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
        self.masters = {}           # a recipe's master path -> (export, material_recipe.master_facts)
        self.written = dict(instances=[], textures=[], shared=dict(textures=0, instances=0))
        self.group = None           # (the Materials group, made by materials)
        self.custom = None          # (the Build's custom_materials.CustomMaterials, set by frac_walls: a slot bound to a
                                    # library material is its instance)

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
        import model_wrecks
        record = self._model(generated)['record']
        # (a placement built broken: its wreck under the offset is a variant of its own, model_wrecks.offset_digest)
        digest = model_wrecks.offset_digest(generated['build']['digest'], generated['build'].get('offset'))
        return made_model.variant_key(digest, asset_refs.scale_of(generated),
                                      record['collision']['mode'], float(record['light']['density']))

    def mesh(self, generated, geo=None, key=None):
        """(out, name) of the mesh of a model's copy (made_model.build's out), made once a variant and cut. `geo` and
        `key`: a geometry and its variant key other than the captured asset's own (a wreck moved by its offset:
        model_breaks.wreck_mesh)."""
        m = self._model(generated)
        record = m['record']
        key = key or self.key(generated)
        cut = tuple(generated['build']['cut'])
        if (key, cut) not in self.meshes:
            geo = geo if geo is not None else self.assets.geometry(generated['model']['asset'])
            if generated['build'].get('offset'):
                import model_wrecks
                geo = model_wrecks.placed(geo, generated['build']['offset'], record)
            planned, made = backs_of(geo, slot_plans(generated, record))
            if planned != made:
                # (its backs as the compiler planned them and as its geometry is made: one table of bases, two answers)
                raise ValueError('the model %s is planned with backs its geometry does not have, or the reverse: compile '
                                 'it again' % generated['model']['asset'])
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
        group = self.group = material_group(g, package, net)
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
            plans = slot_plans(gen, m['record'])
            for k, slot in enumerate(m['record']['slots']):
                if (digest, k) in self.instances:
                    self.written['shared']['instances'] += 1
                    mats.append(self.instances[(digest, k)])
                    continue
                plan = plans[k]
                if plan.get('material'):
                    # (a slot bound to a library material: its instance on the slot's use, written once a material
                    # and base, its textures the material's: custom_materials.py)
                    if self.custom is None:
                        raise ValueError('the model %s binds a library material, which this Build can\'t write' % aid)
                    index, n = self.custom.instance(g, p, group, net + counted, plan['material']['asset'], 'slot',
                                                    plan['material']['digest'])
                    counted += n
                    self.instances[(digest, k)] = index
                    mats.append(index)
                    continue
                recipe = plan['route'] == 'recipe'
                textures = {}
                for role, t in material_make.slot_textures(model, slot.get('source'), plan).items():
                    if t['key'] in self.textures:
                        self.written['shared']['textures'] += 1
                        textures[role] = self.textures[t['key']]
                        continue
                    mips = material_make.encoded(cache, role, t['key'], t['make'], pool, t['alpha'])
                    name = texture_name(aid, t['key'], role)
                    body = material_make.texture_data(g, mips, role, net + counted, g.next_offset())
                    if recipe:
                        import material_recipe
                        index = material_recipe.write_texture(g, group, name, body)
                    else:
                        index = g.add_export(template, body, number=0, name_index=g.name(name))
                        g.entries[index - 1].put('<i', 8, group)
                    counted += 1
                    self.textures[t['key']] = textures[role] = index
                    self.written['textures'].append(dict(name=name, export=index, role=role, side=mips[0][0],
                                                         mips=len(mips), bytes=len(body), asset=aid, key=t['key'][:16],
                                                         format=material_make.format_of(mips)))
                name = instance_name(aid, digest, k)
                glow = float(slot.get('glow', material_make.GLOW))
                # (its glow strength the record's; a slot naming a game material is built with the file's own:
                # model_slots' note, which the compiler shows)
                if recipe:
                    data = self._recipe(g, p, plan, model, slot, textures, net + counted, name, glow)
                    import material_recipe
                    index = material_recipe.write(g, group, name, data)
                else:
                    data = material_make.instance_data(g, p, control, walker, textures, net + counted, name, glow)
                    index = g.add_export(control, data, number=0, name_index=g.name(name))
                    g.entries[index - 1].put('<i', 8, group)
                counted += 1
                self.instances[(digest, k)] = index
                self.written['instances'].append(dict(name=name, export=index, asset=aid, slot=k, bytes=len(data),
                                                      glow=glow, base=plan['base'], route=plan['route'],
                                                      draws=plan['draws'],
                                                      textures={r: g_name(g, i) for r, i in textures.items()}))
                mats.append(index)
            item['skinMaterials'] = mats
        return counted

    def _recipe(self, g, p, plan, model, slot, textures, net, name, glow):
        """A recipe instance's data on its base's master in the map (material_recipe; the master brought by the
        Build's staging where the map lacks it, material_bases.needs)."""
        import material_recipe
        import material_source
        base = material_bases.BASES[plan['base']]
        path = material_bases.master(plan['base'])
        if path not in self.masters:
            master = material_source.find(p, path)
            if not master:
                raise ValueError("the map holds no %s, which a model's slot on %s is an instance of (the Build's "
                                 'staging brings it from %s)' % (path, plan['base'], material_bases.MAP))
            self.masters[path] = (master, material_recipe.master_facts(p, master))
        master, facts = self.masters[path]
        values = material_make.slot_values(model, slot.get('source'), plan, glow)
        values = dict(scalars=values['scalars'], textures={param: textures[role] for param, role in base['textures']},
                      vectors=values['vectors'])
        phys = material_recipe.phys_import(g, base['phys']) if base['phys'] else None
        return material_recipe.instance_data(g, net, master, facts, values, name, phys)

    def report(self):
        return dict(meshes=sorted({name for _, name in self.meshes.values()}), **self.written)


def material_group(g, package, net):
    """The group GROUP of the made pieces' package `package`, its net index `net`: where the models' and the custom
    materials' instances and textures go (custom_materials.py writes into it too)."""
    group = g.add_export(package, struct.pack('<i', net) + struct.pack('<ii', g.name('None'), 0), number=0,
                         name_index=g.name(GROUP))
    e = g.entries[group - 1]
    # (a group's entry: a package's under its package, with no generations of its own: 68 bytes, as the game's)
    e.data[:] = bytes(e.data[:44]) + struct.pack('<I', 0) + bytes(16) + struct.pack('<I', 0)
    e.put('<i', 8, package)
    return group


def g_name(g, index):
    """An export's name as the grower holds it (its entry's name and number)."""
    e = g.entries[index - 1]
    name = g.names[e.get('<i', 12)] if hasattr(g, 'names') else str(e.get('<i', 12))
    number = e.get('<i', 16)
    return name if number == 0 else '%s_%d' % (name, number - 1)


def template_of(p, donor_mesh):
    """The decoded mesh a Build's models are written on (the module's notes)."""
    return frac_slab.two_channels(gen_mesh.read(p, donor_mesh))


__all__ = ['BUILD_FIELDS', 'GROUP', 'Models', 'OPTIONAL_FIELDS', 'PLAN_FIELDS', 'check', 'instance_name',
           'slot_plans', 'template_of', 'texture_name']
