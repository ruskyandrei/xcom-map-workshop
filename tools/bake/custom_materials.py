"""What the Build writes for the materials made from the user's pictures (the asset library plan, 8.3; stage L4a): their
textures, once a map for each material and size (a texture's content: material_pictures' key), and an instance for
each use's base (made_materials' zones on made walls, floors, roofs and ground shapes; a model's slot bound to a
library material), in the made pieces' package and its `Materials` group (model_writer.material_group), as a model's
are. Each instance is written from names and values (material_recipe.instance_data) on its base's master, which the
Build's staging brings into a map that lacks it (donors), with its surface's physical material, brought the same way
(phys_donors). A tiled paint layer uses its own writer (paint_tiles), preserving its tested game's permutation.

    wanted(items)                   whether any made piece of `items` names a material from pictures (its copy's
                                    `materialSlots` rows that name an asset: tools/editor/custom_zones.py)
    CustomMaterials(assets, cache, pool)   one Build's: `assets` the build's captured assets (asset_pins.Pins)
      .instance(g, p, group, net, aid, use, digest) -> (export, net objects added)
                                    the material `aid`'s instance for `use` (material_pictures.plan), its textures, each
                                    written once
      .rows(g, p, group, net, items) -> net objects added
                                    every custom row of the items' `materialSlots` given its instance (`export`), which
                                    frac_walls.named_slots points the slot at
      .report()                     what was written: textures and instances by name, their bytes, what was shared
    donors(copies, map_name)        [dict(map, material, copy)] the masters the custom rows need from material_bases.MAP
                                    (wall_faces.skin_donors adds them)
    phys_donors(copies, map_name)   [dict(path, map)] the physical materials they name, brought from MAP unless the map
                                    holds them (transplant.stage_edit)
    texture_name(aid, key, role), instance_name(aid, digest, base)   bounded names, the content's digest in each
"""
import material_bases
import material_make
import material_pictures
import material_recipe

PREFIX = 'XMW_M_'
NAME_ID = 24
BASE_SHORT = dict(PROP_Objects='PO', PROP_DifOpc_Nrm='DO', PROP_DifEms_Nrm='DE', PROP_Glass='GL', BLDG_Enterable='BE')


def _stem(aid):
    return ''.join(c if c.isalnum() else '_' for c in str(aid)[:NAME_ID])


def texture_name(aid, key, role):
    return '%s%s_%s_%s' % (PREFIX, _stem(aid), key[:12], material_make.SUFFIX[role])


def instance_name(aid, digest, base):
    return '%s%s_%s_%s' % (PREFIX, _stem(aid), digest[:12], BASE_SHORT.get(base, base[:4]))


def custom_rows(items):
    """[(item, row)] of the rows of the items' `materialSlots` that name a material from pictures."""
    return [(item, r) for item in items or [] for r in item.get('materialSlots') or []
            if isinstance(r.get('material'), dict) and 'asset' in r['material']]


def wanted(items):
    import baked_paint
    import paint_tiles
    return bool(custom_rows(items)) or any(paint_tiles.layers(item) or baked_paint.shape_of(item) for item in items or ())


def _uses_of(copies):
    """[(aid, base, route, phys)] of every custom row and every model slot bound to a library material of the
    native edit's `copies`."""
    import baked_paint
    out = []
    for c in copies or []:
        if shape := baked_paint.shape_of(c):
            # The base is already staged on the sides. The top inherits its physical response.
            phys = None if baked_paint.is_texture(shape['surfacePaint']) else baked_paint.PHYS
            out.append(('paint', material_pictures.MADE_BASE, 'recipe', phys))
        for r in c.get('materialSlots') or []:
            m = r.get('material') or {}
            if 'asset' in m:
                out.append((m['asset'], m.get('base', material_pictures.MADE_BASE), m.get('route', 'recipe'), m.get('phys')))
        g = c.get('generated') or {}
        if g.get('kind') == 'model':
            build = g.get('build') or {}
            wreck = (build.get('breaks') or {}).get('wreck') or {}      # (its wreck's slots too: model_breaking.py)
            for plan in list(build.get('slots') or []) + list(wreck.get('slots') or []):
                m = plan.get('material')
                if m:
                    out.append((m['asset'], plan['base'], plan['route'], m.get('phys')))
    return out


def donors(copies, map_name):
    """The masters the copies' custom rows need brought from material_bases.MAP (the module's notes)."""
    if str(map_name).lower() == material_bases.MAP.lower():
        return []
    out = []
    for c in copies or []:
        for _aid, base, route, _ in _uses_of([c]):
            path = material_bases.master(base) if route == 'recipe' else material_bases.CONTROL
            row = dict(map=material_bases.MAP, material=path, copy=c.get('actor'))
            if not any(r['material'] == path for r in out):
                out.append(row)
    return out


def phys_donors(copies, map_name):
    """[dict(path, map)] the physical materials the copies' custom rows name that a map other than MAP may lack (PM_Metal
    is XComGame's, loaded before any map: none needed)."""
    if str(map_name).lower() == material_bases.MAP.lower():
        return []
    out = []
    for _aid, _base, _route, phys in _uses_of(copies):
        if phys and phys != material_bases.PM_METAL and phys not in [r['path'] for r in out]:
            out.append(dict(path=phys, map=material_bases.MAP))
    return out


def phys_of(g, p, path):
    """The physical material `path` as the map being grown refers to it: its own export (every URB map holds eleven,
    the staging brings the rest), XComGame's import for PM_Metal; None (the master's own) where neither is had."""
    hit = p.by_name.get(path)
    if hit and p.cls(hit) == 'PhysicalMaterial':
        return hit
    if path == material_bases.PM_METAL:
        return material_recipe.phys_import(g, path)
    return None


class CustomMaterials:
    def __init__(self, assets, cache=None, pool=None, paint_inputs=None, *, paint256=False):
        self.paint256 = paint256
        self.paint_inputs = paint_inputs or {}
        self.paint_pages = {}       # resolved shape digest -> matching layout and encoded pages
        self.assets = assets
        self.cache, self.pool = cache, pool
        self.textures = {}          # texture key -> export
        self.instances = {}         # (material digest, base, route) -> export
        self.masters = {}           # a master's path -> (export, material_recipe.master_facts)
        self.written = dict(textures=[], instances=[], shared=dict(textures=0, instances=0), phys=[])

    def _material(self, aid, digest=None):
        if self.assets is None:
            raise ValueError('the Build was given no captured assets, so it can\'t make the material %s' % aid)
        m = self.assets.material(aid)
        if digest is not None and m['digest'] != digest:
            raise ValueError('the material %s is not the content it was compiled with: compile it again' % aid)
        return m

    def texture(self, g, group, net, aid, role, t):
        """Write the shared texture once even across different kinds of material instances."""
        if t['key'] in self.textures:
            self.written['shared']['textures'] += 1
            return self.textures[t['key']], 0
        mips = t.get('mips') or material_make.encoded(self.cache, role, t['key'], t['make'], self.pool, t['alpha'])
        name = texture_name(aid, t['key'], role)
        body = material_make.texture_data(g, mips, role, net, g.next_offset())
        index = material_recipe.write_texture(g, group, name, body)
        self.textures[t['key']] = index
        self.written['textures'].append(dict(name=name, export=index, role=role, width=mips[0][0],
                                             height=mips[0][1], mips=len(mips), bytes=len(body), asset=aid,
                                             key=t['key'][:16], format=material_make.format_of(mips)))
        return index, 1

    def instance(self, g, p, group, net, aid, use, digest=None):
        """(export, net objects added) of the material `aid`'s instance for `use` (the module's notes)."""
        m = self._material(aid, digest)
        plan = material_pictures.plan(m['record'], use)
        key = (m['digest'], plan['base'], plan['route'])
        if key in self.instances:
            self.written['shared']['instances'] += 1
            return self.instances[key], 0
        added = 0
        textures = {}
        for role, t in material_pictures.textures(m['record'], m['files'], plan['base']).items():
            textures[role], n = self.texture(g, group, net + added, aid, role, t)
            added += n
        base = material_bases.BASES[plan['base']]
        path = material_bases.master(plan['base'])
        if path not in self.masters:
            import material_source
            master = material_source.find(p, path)
            if not master:
                raise ValueError("the map holds no %s, which the material %s is an instance of (the Build's staging "
                                 'brings it from %s)' % (path, aid, material_bases.MAP))
            self.masters[path] = (master, material_recipe.master_facts(p, master))
        master, facts = self.masters[path]
        values = material_pictures.values(m['record'], plan['base'])
        values = dict(scalars=values['scalars'], textures={param: textures[role] for param, role in base['textures']},
                      vectors=values['vectors'])
        phys = phys_of(g, p, plan['phys'])
        name = instance_name(aid, m['digest'], plan['base'])
        data = material_recipe.instance_data(g, net + added, master, facts, values, name, phys)
        index = material_recipe.write(g, group, name, data)
        added += 1
        self.instances[key] = index
        self.written['instances'].append(dict(name=name, export=index, asset=aid, digest=m['digest'][:16],
                                              base=plan['base'], route=plan['route'], use=use, bytes=len(data),
                                              phys=plan['phys'] if phys else None,
                                              textures={r: material_make_name(g, i) for r, i in textures.items()}))
        if phys is None:
            self.written['phys'].append(dict(asset=aid, path=plan['phys'], words='the map holds no %s: the instance '
                                             "takes its master's physical material" % plan['phys']))
        return index, added

    def rows(self, g, p, group, net, items):
        """Every custom row of the items given its instance's export (the module's notes): net objects added."""
        import baked_paint
        import paint_tiles
        added = 0
        for item, r in custom_rows(items):
            m = r['material']
            index, n = self.instance(g, p, group, net + added, m['asset'], m.get('use', 'wall'), m.get('digest'))
            added += n
            m['export'] = index
        for item in items:
            if shape := baked_paint.shape_of(item):
                import baked_writer
                added += baked_writer.bind(self, g, p, group, net + added, item, shape)
                continue
            layers = paint_tiles.layers(item)
            if layers:
                added += paint_tiles.bind(self, g, p, group, net + added, item, layers)
        return added

    def report(self):
        return dict(self.written)


def material_make_name(g, index):
    import model_writer
    return model_writer.g_name(g, index)


__all__ = ['CustomMaterials', 'PREFIX', 'custom_rows', 'donors', 'instance_name', 'phys_donors', 'phys_of',
           'texture_name', 'wanted']
