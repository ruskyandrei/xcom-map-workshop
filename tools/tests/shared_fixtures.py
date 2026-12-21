"""The records and helpers more than one suite's tests share (review finding 58): their one home, which each suite's
fixtures module names and takes what its tests need from (tools/viewer/tests/viewer_fixtures.py,
tools/bake/tests/fixtures.py, tools/editor/tests/editor_fixtures.py), so that no suite reads another's folder or
imports another's tests. It imports none of the tools when it loads: material_map and material_schema import the
mesh writer and the schema reader as they run, which a suite's tests have on their path.

The DefaultMaps records' file stays beside tools/patch/tests/test_ship_record.ps1, the patch tool's test it was copied
for, which reads it there too (and the change ledger links it there); this module is the one place the Python tests
name it.

A small package made from nothing (made_up_package), for the readers' and writers' tests of the upk, editor and
viewer suites; a map made from nothing that holds a material, its master, texture, mesh and placed component
(material_map, with the schema its instance is walked by: material_schema), for the material index's tests and the
Build's material source's."""
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
RECORDS = HERE.parent / 'patch' / 'tests' / 'defaultmaps-records.txt'


def record(name):
    """The game's DefaultMaps.ini record of the map `name` (bar, templeship...), from
    tools/patch/tests/defaultmaps-records.txt."""
    for line in RECORDS.read_bytes().split(b'\n'):
        if line.startswith(name.encode() + b'\t'):
            return line.split(b'\t', 1)[1]
    raise KeyError(name)


def minimal_mesh(colours=None, stated=None):
    """colours: the colour stream's BGRA bytes (None: no stream); stated: the count its header gives, when not the
    array's own."""
    pack = lambda fmt,*v: struct.pack('<'+fmt,*v)
    array = lambda stride,count,raw: pack('2i',stride,count)+raw
    stream = pack('2I',0,0) if colours is None else (
        pack('2I',4,len(colours)//4 if stated is None else stated)+array(4,len(colours)//4,colours))
    # Original clockwise triangle, normal +Z. Y/Z reflection gives glTF CCW +Y.
    positions = pack('9f',0,0,0,0,1,0,1,0,0)
    vertices = b''.join(bytes([255,128,128,255,128,128,255,255])+pack('2e',0,0) for _ in range(3))
    return (pack('7fi',0,0,0,1,1,0,2,0)+bytes(24)+array(6,0,b'')+array(8,0,b'')+
            pack('5i',18,0,0,0,1)+pack('4i',0,0,0,0)+pack('i',1)+
            pack('4i4Ii',0,1,1,1,0,1,0,2,0)+pack('3iB',1,0,1,0)+
            pack('2I',12,3)+array(12,3,positions)+pack('4I',1,12,3,0)+array(12,3,vertices)+
            stream+pack('I',3)+array(2,3,pack('3H',0,1,2)))


def fstring(text):
    data = text.encode('latin1') + b'\0'
    return struct.pack('<i', len(data)) + data


def made_up_package(objects=(('Texture2D', 'URB_Bar', 0, b''),), additional=('Extra',), extra_names=()):
    """A small uncompressed v845 package (EW's licensee 64) made from nothing: (its bytes, where its parts are).
    `objects` are its exports, each (class name, object name, outer export index or 0, body bytes); each class is an
    import, Engine.<class>, after the Engine package's own (import -1). Every field the summary and the tables hold
    has a value: one generation, no chunks, the `additional` packages named, a net object index in each export.
    `extra_names` go into the name table too (the names a body's tagged properties use; 'None' is index 0).
    The places: 'folder' (the folder name's length), 'counts' (the summary's name, export and import counts), 'gens',
    'chunks' and 'addpkgs' (those counts), the tables ('names', 'imports', 'exports', 'depends'), each name's and
    each export's entry ('name_at', 'export_at'), the tables' end ('end', where the bodies start) and 'index', each
    name's place in the table."""
    names = ['None', 'Core', 'Engine', 'Package', 'Class']
    classes = list(dict.fromkeys(c for c, _, _, _ in objects))
    for n in classes + [o for _, o, _, _ in objects] + list(extra_names):
        if n not in names:
            names.append(n)
    index = {n: i for i, n in enumerate(names)}

    def fname(n):
        return struct.pack('<ii', index[n], 0)

    places = {}

    def summary(name_at, import_at, export_at, depends_at, header_size):
        s = struct.pack('<IHHI', 0x9E2A83C1, 845, 64, header_size)
        places['folder'] = len(s)
        s += fstring('None') + struct.pack('<I', 0)
        places['counts'] = dict(names=len(s), exports=len(s) + 8, imports=len(s) + 16)
        s += struct.pack('<7I', len(names), name_at, len(objects), export_at, 1 + len(classes), import_at, depends_at)
        s += struct.pack('<4I', 0, 0, 0, 0) + bytes(range(16))         # GUID tables, thumbnails; the package's GUID
        places['gens'] = len(s)
        s += struct.pack('<4I', 1, len(objects), len(names), len(objects))
        s += struct.pack('<3I', 8916, 0, 0)                             # engine, cooker, compression flags
        places['chunks'] = len(s)
        s += struct.pack('<I', 0) + struct.pack('<I', 0x5EED)           # no chunks; the package source
        places['addpkgs'] = len(s)
        s += struct.pack('<I', len(additional)) + b''.join(fstring(a) for a in additional)
        return s

    name_table = b''
    places['name_at'] = []
    head = len(summary(0, 0, 0, 0, 0))
    for n in names:
        places['name_at'].append(head + len(name_table))
        name_table += fstring(n) + struct.pack('<Q', 0x0007001000000000)
    imports = fname('Core') + fname('Package') + struct.pack('<i', 0) + fname('Engine')
    for c in classes:
        imports += fname('Core') + fname('Class') + struct.pack('<i', -1) + fname(c)
    entry = 68 + 4                                                       # one net object index each
    name_at, import_at = head, head + len(name_table)
    export_at = import_at + len(imports)
    depends_at = export_at + entry * len(objects)
    end = depends_at + 4 * len(objects)
    exports, off = b'', end
    for c, o, outer, body in objects:
        exports += struct.pack('<iii', -2 - classes.index(c), 0, outer) + fname(o) + struct.pack('<i', 0)
        exports += struct.pack('<QIII', 0, len(body), off, 0) + struct.pack('<Ii', 1, 0) + bytes(16)
        exports += struct.pack('<I', 0)
        off += len(body)
    data = (summary(name_at, import_at, export_at, depends_at, end) + name_table + imports + exports
            + bytes(4 * len(objects)) + b''.join(body for _, _, _, body in objects))
    places.update(names=name_at, imports=import_at, exports=export_at, depends=depends_at, end=end, index=index,
                  export_at=[export_at + entry * k for k in range(len(objects))])
    return data, places


def compressible_package(seed=0):
    """A made-up package (made_up_package) of about 1.5 MB whose three exports compress well, stored uncompressed:
    the tests of the compressed builds plan put it in the cooked maps' layout (package_edit.compressed_layout), where
    every block is a literal run, as the blocks a Build's stages write are until its last stage. `seed` changes its
    bytes."""
    bodies = [b'StaticMeshComponent\x00\x00\x00\x00' * 9000, bytes([seed % 256]) * 200_000, bytes(range(256)) * 600]
    return made_up_package(objects=[('StaticMesh', 'Mesh_%d' % k, 0, body) for k, body in enumerate(bodies)])[0]


# ---- a model made outside the game, made in code (the asset library plan, 17.4: generated fixtures, no real model)

FLOAT, UBYTE, USHORT, UINT = 5126, 5121, 5123, 5125


def png_bytes(rgb=(200, 100, 50), size=(8, 8), mode='RGB'):
    """A small PNG of one colour, `size` (width, height)."""
    import io
    from PIL import Image
    out = io.BytesIO()
    Image.new(mode, size, rgb).save(out, 'PNG')
    return out.getvalue()


def save_material(store, aid, name=None, colour=(150, 110, 70), size=(128, 64), normal=True, **fields):
    """A material made from pictures (made in code, no real picture) saved in `store` (asset_store.AssetStore) through
    material_assets.made, as the map maker's `asset new material` saves one: its colour picture of one colour, a flat
    normal map named as a DirectX one. `fields`: made's (repeat, mapping, surface, green, size, values). Gives the
    store's answer."""
    import material_assets
    pictures = {'colour': (png_bytes(colour, size), 'colour.png')}
    if normal:
        pictures['normal'] = (png_bytes((128, 128, 255), size), 'flat_NormalDX.png')
    got, files, _ = material_assets.made(pictures, **fields)
    record = dict(name=name or aid, tags=[], origin=dict(how='made'), licence=None, credits=None, **got)
    return store.save('material', aid, record, files, expected=0)


def pack_library(store):
    """Two models and two saved looks sharing a material. One model leaves a wreck with its own material."""
    save_material(store, 'paint', 'Blue paint', colour=(30, 100, 240), surface='tile')
    save_material(store, 'soot', 'Soot', colour=(25, 25, 25))
    for aid, name, box in [('debris', 'Crate debris', (1., 1., .4)), ('crate', 'Freight crate', (1., 1., 1.)),
                           ('kiosk', 'Freight kiosk', (1., 2.5, 1.))]:
        store.import_model(box_model(size=box), name=name, asset_id=aid, file_name=aid + '.glb')
        record = store.load('model', aid)
        if aid == 'crate':
            record['breaks'] = dict(hitPoints=20, wreck=dict(asset='debris', revision=2))
        for slot in record['slots']:
            slot['material'] = dict(asset='soot' if aid == 'debris' else 'paint', revision=1)
        store.save('model', aid, record, expected=1)
    for side in ('A', 'B'):
        choices = dict(look=dict(mesh='URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED', measure=1),
                       sides={side: dict(surface=dict(material=dict(asset='paint', revision=1)))})
        store.save('look', 'wall-' + side.lower(), dict(name='Painted wall ' + side, tags=[], origin=dict(how='made'),
                   licence=None, credits=None, piece='wall', setting='Urban', choices=choices), expected=0)


class Glb:
    """A .glb written in code for the model readers' tests: views, accessors, meshes, nodes, materials, pictures and
    scenes added one by one (each method gives the new entry's index), the file's bytes from `data()`. Anything of the
    document can be changed through `doc` before `data()`, to make a file the reader must refuse."""

    def __init__(self):
        self.doc = dict(asset=dict(version='2.0', generator='test'), buffers=[dict(byteLength=0)], bufferViews=[],
                        accessors=[], meshes=[], nodes=[])
        self.binary = bytearray()

    def _add(self, key, value):
        self.doc.setdefault(key, []).append(value)
        return len(self.doc[key]) - 1

    def view(self, raw, stride=None):
        self.binary += bytes(-len(self.binary) % 4)
        view = dict(buffer=0, byteOffset=len(self.binary), byteLength=len(raw))
        if stride: view['byteStride'] = stride
        self.binary += raw
        return self._add('bufferViews', view)

    def accessor(self, values, kind='VEC3', component=FLOAT, normalized=False):
        import numpy as np
        dtype = {FLOAT: '<f4', UBYTE: 'u1', USHORT: '<u2', UINT: '<u4'}[component]
        array = np.asarray(values, dtype)
        width = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[kind]
        accessor = dict(bufferView=self.view(array.tobytes()), componentType=component, count=int(array.size // width),
                        type=kind)
        if normalized: accessor['normalized'] = True
        if kind == 'VEC3' and component == FLOAT and np.isfinite(array).all():
            flat = array.reshape(-1, 3)
            accessor.update(min=[float(v) for v in flat.min(0)], max=[float(v) for v in flat.max(0)])
        return self._add('accessors', accessor)

    def mesh(self, positions, indices=None, normals=None, uvs=None, material=None, mode=None, extra=None, more=None):
        """A mesh of one primitive: its corners (positions, normals, uvs) and triangles (indices, or None: the corners
        in threes); `more` {attribute: accessor} adds others (TEXCOORD_1, TANGENT, COLOR_0: made with `accessor`)."""
        att = dict(POSITION=self.accessor(positions))
        if normals is not None: att['NORMAL'] = self.accessor(normals)
        if uvs is not None: att['TEXCOORD_0'] = self.accessor(uvs, 'VEC2')
        att.update(more or {})
        prim = dict(attributes=att)
        if indices is not None:
            prim['indices'] = self.accessor(indices, 'SCALAR', USHORT if max(indices) < 65536 else UINT)
        if material is not None: prim['material'] = material
        if mode is not None: prim['mode'] = mode
        if extra: prim.update(extra)
        return self._add('meshes', dict(primitives=[prim]))

    def node(self, mesh=None, children=(), name=None, **transform):
        node = dict(transform)
        if mesh is not None: node['mesh'] = mesh
        if children: node['children'] = list(children)
        if name: node['name'] = name
        return self._add('nodes', node)

    def picture(self, data, name='picture', mime='image/png'):
        image = self._add('images', dict(bufferView=self.view(data), mimeType=mime, name=name))
        return self._add('textures', dict(source=image))

    def material(self, name='Material', pbr=None, extra=None, **slots):
        """A material whose pictures are textures of this file: base, normal, mr (metal and roughness), glow,
        occlusion; `pbr` and `extra` add fields to its pbrMetallicRoughness and to it (factors, alphaMode,
        doubleSided, extensions)."""
        pbr, m = dict(pbr or {}), dict(name=name)
        if 'base' in slots: pbr['baseColorTexture'] = dict(index=slots['base'])
        if 'mr' in slots: pbr['metallicRoughnessTexture'] = dict(index=slots['mr'])
        if 'normal' in slots: m['normalTexture'] = dict(index=slots['normal'])
        if 'occlusion' in slots: m['occlusionTexture'] = dict(index=slots['occlusion'])
        if 'glow' in slots: m.update(emissiveTexture=dict(index=slots['glow']), emissiveFactor=[1, 1, 1])
        m['pbrMetallicRoughness'] = pbr
        m.update(extra or {})
        if 'extensions' in m:
            self.doc['extensionsUsed'] = sorted(set(self.doc.get('extensionsUsed', [])) | set(m['extensions']))
        return self._add('materials', m)

    def scene(self, roots, default=True):
        k = self._add('scenes', dict(nodes=list(roots)))
        if default: self.doc['scene'] = k
        return k

    def data(self, json_text=None):
        """The file's bytes: the header, the JSON chunk (`json_text` in place of the document's when given) and the
        binary chunk, each padded to whole words."""
        import json
        self.doc['buffers'][0]['byteLength'] = len(self.binary)
        text = json_text if json_text is not None else json.dumps(self.doc).encode('utf-8')
        text += b' ' * (-len(text) % 4)
        binary = bytes(self.binary) + bytes(-len(self.binary) % 4)
        body = struct.pack('<I4s', len(text), b'JSON') + text
        if binary: body += struct.pack('<I4s', len(binary), b'BIN\x00') + binary
        return b'glTF' + struct.pack('<II', 2, 12 + len(body)) + body


BOX_FACES = (((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, -1)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1), (0, 0, 1)),
             ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1), (0, -1, 0)), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)),
             ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), (-1, 0, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1), (1, 0, 0)))


def box_arrays(size=(2.0, 1.0, 4.0)):
    """(positions, normals, uvs, indices) of a box of `size` metres (x, y up, z), its low corner at the origin: six
    faces of two triangles wound counter-clockwise seen from outside (glTF's front), each face an island of the
    texture of its own, normals out."""
    pos, nrm, uv, idx = [], [], [], []
    for k, (a, b, c, d, n) in enumerate(BOX_FACES):
        base = len(pos)
        pos += [tuple(p[i] * size[i] for i in range(3)) for p in (a, b, c, d)]
        nrm += [n] * 4
        u0, v0 = (k % 3) / 3 + 0.02, (k // 3) / 2 + 0.02
        uv += [(u0, v0), (u0 + 0.28, v0), (u0 + 0.28, v0 + 0.4), (u0, v0 + 0.4)]
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    return pos, nrm, uv, idx


def to_gltf(glb, buffer='model.bin', pictures='picture-%d.png'):
    """(the .gltf's text, {file name: bytes}) of a .glb written as a .gltf with its buffer and each picture a file
    beside it (`pictures` % its index), as an exporter's glTF Separate writes one."""
    import json
    length, = struct.unpack_from('<I', glb, 12)
    doc = json.loads(glb[20:20 + length])
    binary = glb[20 + length + 8:]
    files = {}
    views = doc.get('bufferViews', [])
    for k, image in enumerate(doc.get('images', [])):
        v = views[image.pop('bufferView')]
        name = pictures % k
        files[name] = binary[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        image.pop('mimeType', None)
        image['uri'] = name
    doc['buffers'] = [dict(byteLength=len(binary), uri=buffer)]
    files[buffer] = binary
    return json.dumps(doc, indent=1).encode('utf-8'), files


def parts_model(parts, helpers=(), pictures=False):
    """A .glb of boxes, one node each: `parts` [(name, size (metres), translation, extra node fields)] drawn, and
    `helpers` [(node name, size, translation, extra node fields)] boxes named as collision helpers (UCX_/UBX_), every
    node a root of the default scene. With `pictures`, one material of four small pictures on every part."""
    g = Glb()
    material = None
    if pictures:
        textures = [g.picture(png_bytes(c), n) for c, n in (((200, 100, 50), 'base'), ((128, 128, 255), 'normal'),
                                                             ((0, 128, 0), 'mr'), ((0, 255, 255), 'glow'))]
        material = g.material('Baked', base=textures[0], normal=textures[1], mr=textures[2], glow=textures[3])
    roots = []
    for row in parts:
        name, size, move = row[:3]
        extra = row[3] if len(row) > 3 else {}
        pos, nrm, uv, idx = box_arrays(size)
        roots.append(g.node(g.mesh(pos, idx, nrm, uv, material), name=name, translation=list(move), **extra))
    for row in helpers:
        name, size, move = row[:3]
        extra = row[3] if len(row) > 3 else {}
        pos, _, _, idx = box_arrays(size)
        roots.append(g.node(g.mesh(pos, idx), name=name, translation=list(move), **extra))
    g.scene(roots)
    return g.data()


def pair_model(size=(2.0, 1.0, 2.0), name='Crate', wreck='Crate_wreck', helper=False, wreck_at=(0.0, 0.0, 0.0)):
    """A .glb of a whole model and its wreck in one file (the asset library plan's D26, model_pair.py): a top-level box
    named `name` of `size` metres in an orange material, and a top-level node named `wreck` (None: none) holding a
    lopsided wreck, a low slab across the whole's footprint and a stump at one corner, in a dark material of its own,
    moved by `wreck_at`; `helper`: a collision helper for the stump (UCX_Stump, top-level)."""
    g = Glb()
    lit = g.material('Paint', base=g.picture(png_bytes((220, 120, 40)), 'paint'))
    pos, nrm, uv, idx = box_arrays(size)
    roots = [g.node(g.mesh(pos, idx, nrm, uv, lit), name=name)]
    if wreck:
        burnt = g.material('Burnt', base=g.picture(png_bytes((50, 40, 35)), 'burnt'))
        slab = box_arrays((size[0], size[1] * 0.25, size[2]))
        stump = box_arrays((size[0] * 0.3, size[1] * 0.8, size[2] * 0.3))
        children = [g.node(g.mesh(slab[0], slab[3], slab[1], slab[2], burnt), name='Slab'),
                    g.node(g.mesh(stump[0], stump[3], stump[1], stump[2], burnt), name='Stump',
                           translation=[size[0] * 0.7, 0.0, size[2] * 0.7])]
        roots.append(g.node(children=children, name=wreck, translation=list(wreck_at)))
        if helper:
            hull = box_arrays((size[0] * 0.3, size[1] * 0.8, size[2] * 0.3))
            roots.append(g.node(g.mesh(hull[0], hull[3]), name='UCX_Stump_01',
                                translation=[size[0] * 0.7 + wreck_at[0], wreck_at[1], size[2] * 0.7 + wreck_at[2]]))
    g.scene(roots)
    return g.data()


def box_model(size=(2.0, 1.0, 4.0), pictures=True, **transform):
    """A .glb of one box (box_arrays) under a node named Box with `transform` (translation, rotation, scale or
    matrix), with one material of four small pictures when `pictures`."""
    g = Glb()
    material = None
    if pictures:
        textures = [g.picture(png_bytes(c), n) for c, n in (((200, 100, 50), 'base'), ((128, 128, 255), 'normal'),
                                                             ((0, 128, 0), 'mr'), ((0, 255, 255), 'glow'))]
        material = g.material('Baked', base=textures[0], normal=textures[1], mr=textures[2], glow=textures[3])
    pos, nrm, uv, idx = box_arrays(size)
    mesh = g.mesh(pos, idx, nrm, uv, material)
    g.scene([g.node(mesh, name='Box', **transform)])
    return g.data()


def legged_deck_model():
    """A .glb of a deck drawn with its legs in one model (F-980, stage T7's trial's P3): a plate 3 metres square (192
    units) from 2.5625 to 2.8125 metres up (164 to 180 units) on four legs 0.1875 metres square (12 units) at its
    corners down to its foot, its pivot at its foot's middle; each part a node of its own (parts_model's boxes from
    their corners), so the collision mode hulls makes each a box."""
    legs = [('Leg%d' % k, (0.1875, 2.5625, 0.1875), (x, 0.0, z))
            for k, (x, z) in enumerate(((-1.5, -1.5), (-1.5, 1.3125), (1.3125, -1.5), (1.3125, 1.3125)))]
    return parts_model([('Plate', (3.0, 0.25, 3.0), (-1.5, 2.5625, -1.5))] + legs)


def mask_png(side=64, soft=False, bars=4):
    """An RGBA PNG of a grille: `bars` bars each way, their alpha 1 and the holes' 0 (a hard edge), or `soft` a
    gradient across each bar's edge."""
    import io
    import numpy as np
    from PIL import Image
    t = (np.arange(side) + 0.5) / side * bars % 1.0
    if soft:
        across = np.clip(1.0 - np.abs(t - 0.5) * 4.0, 0.0, 1.0)
    else:
        across = (np.abs(t - 0.5) < 0.2).astype(np.float64)
    alpha = np.maximum(across[None, :], across[:, None])
    rgba = np.zeros((side, side, 4), np.uint8)
    rgba[:, :, :3] = (90, 110, 120)
    rgba[:, :, 3] = np.round(alpha * 255).astype(np.uint8)
    out = io.BytesIO()
    Image.fromarray(rgba, 'RGBA').save(out, 'PNG')
    return out.getvalue()


def bases_model(spacing=2.5, soft=False, cutoff=0.5, opacity=0.4, tint=(0.3, 0.6, 0.9)):
    """A .glb of five boxes in a row along x, one material each, for the bases a slot is built on (material_bases):
    Solid (opaque, pictures: PROP_Objects), Fence (MASK at `cutoff`, a grille's alpha: a cut-out), Pane (BLEND,
    `opacity` and `tint`: glass), Sheet (double-sided, opaque: backs) and Lamp (opaque, glowing: PROP_DifEms_Nrm
    where its record asks it)."""
    g = Glb()
    base = g.picture(png_bytes((200, 100, 50)), 'base')
    normal = g.picture(png_bytes((128, 128, 255)), 'normal')
    grille = g.picture(mask_png(soft=soft), 'grille')
    glow = g.picture(png_bytes((255, 200, 40)), 'glow')
    mats = [g.material('Solid', base=base, normal=normal),
            g.material('Fence', base=grille, extra=dict(alphaMode='MASK', alphaCutoff=cutoff)),
            g.material('Pane', pbr=dict(baseColorFactor=[tint[0], tint[1], tint[2], opacity]),
                       extra=dict(alphaMode='BLEND')),
            g.material('Sheet', base=base, extra=dict(doubleSided=True)),
            g.material('Lamp', base=base, glow=glow)]
    nodes = []
    # (the grille, the pane and the sheet stand upright, thin across z: glTF's y is up)
    for k, (m, size) in enumerate(zip(mats, ((1.0, 1.0, 1.0), (1.5, 1.5, 0.1), (1.5, 1.5, 0.05), (1.5, 1.5, 0.02),
                                             (0.5, 1.0, 0.5)))):
        pos, nrm, uv, idx = box_arrays(size)
        nodes.append(g.node(g.mesh(pos, idx, nrm, uv, m), name=g.doc['materials'][m]['name'],
                            translation=[k * spacing, 0.0, 0.0]))
    g.scene(nodes)
    return g.data()


def rigged_model():
    """A .glb the import refuses: a box whose node is skinned to a bone (model_file's `skin` refusal, with its remedy)."""
    g = Glb()
    pos, nrm, uv, idx = box_arrays((1.0, 1.0, 1.0))
    mesh = g.mesh(pos, idx, nrm, uv)
    bone = g.node(name='Bone')
    body = g.node(mesh, name='Vendor_Body')
    g.doc['nodes'][body]['skin'] = 0
    g.doc['skins'] = [dict(joints=[bone])]
    g.scene([body, bone])
    return g.data()


def material_map(cache='Textures', span=2.0, tile=2.0, paint=None, quad=96.0, kit='Kit', desc=None):
    """A map package made from nothing (shared_fixtures.made_up_package) that holds what the material index reads
    (material_scan.read_records): the world and its level; a top-level package `kit` (Kit) with a master material Kit.Master
    (one texture sample parameter, Diffuse, whose default is the texture; its compiled resource, of one texture), an
    instance of it Kit.Wall (its Diffuse set to the texture, its scalar Tile `tile`), a DXT1 texture Kit.Wall_DIF of 8 by
    8 (Format PF_DXT1; its top mip in the texture cache `cache` when given, else in the package; its second mip in the
    package) and a mesh Kit.Quad (a square `quad` units a side, two triangles, its texture coordinates running 0 to
    `span`); and a mesh component in the level drawing the quad in Kit.Wall (its own painted colours `paint`, four
    bytes as stored, or none). With `desc` the master also saves that text as its Desc: the same material in a heavier
    package (what the material index does not compare). Returns (the package's bytes, the texture cache's
    bytes)."""
    import gen_mesh
    names = ('Parent', 'ObjectProperty', 'TextureParameterValues', 'ArrayProperty', 'ScalarParameterValues',
             'ParameterName', 'NameProperty', 'ParameterValue', 'FloatProperty', 'StructProperty', 'ExpressionGUID',
             'Guid', 'Diffuse', 'Tile', 'Texture', 'TextureFileCacheName', 'Format', 'ByteProperty', 'EPixelFormat',
             'PF_DXT1', 'StaticMesh', 'Materials', 'SizeX', 'SizeY', 'IntProperty', cache or 'Textures',
             *(('Desc', 'StrProperty') if desc else ()))
    shape = [('World', 'TheWorld', 0), ('Level', 'PersistentLevel', 1), ('Package', kit, 0),
             ('Texture2D', 'Wall_DIF', 3), ('Material', 'Master', 3),
             ('MaterialExpressionTextureSampleParameter2D', 'MaterialExpressionTextureSampleParameter2D_0', 5),
             ('MaterialInstanceConstant', 'Wall', 3), ('StaticMesh', 'Quad', 3), ('StaticMeshComponent', 'Comp_0', 2)]
    index = made_up_package([o + (b'',) for o in shape], extra_names=names)[1]['index']
    none = struct.pack('<2i', 0, 0)

    def fname(n):
        return struct.pack('<2i', index[n], 0)

    def tag(name, kind, value, sub=None):
        return fname(name) + fname(kind) + struct.pack('<2i', len(value), 0) + (fname(sub) if sub else b'') + value

    def param(name, kind, value):
        return (tag('ParameterName', 'NameProperty', fname(name)) + tag('ParameterValue', kind, value)
                + tag('ExpressionGUID', 'StructProperty', bytes(range(16)), 'Guid') + none)
    # the texture: two DXT1 mips, the first in the cache (when there is one), the second in the package
    top, second = bytes(range(32)), bytes(range(100, 108))
    tfc = top if cache else b''
    props = tag('Format', 'ByteProperty', fname('PF_DXT1'), 'EPixelFormat')
    props += tag('SizeX', 'IntProperty', struct.pack('<i', 8)) + tag('SizeY', 'IntProperty', struct.pack('<i', 8))
    if cache:
        props += tag('TextureFileCacheName', 'NameProperty', fname(cache))

    def texture(at):
        # (an inline payload's record says where the payload lies: just past itself; `at` is where the body starts)
        start = at + 4 + len(props) + 8
        native = struct.pack('<4i', 0, 0, 0, start + 16) + struct.pack('<i', 2)
        if cache:
            native += struct.pack('<4i', 1, 32, 32, 0) + struct.pack('<2i', 8, 8)
        else:
            native += struct.pack('<4i', 0, 32, 32, start + len(native) + 16) + top + struct.pack('<2i', 8, 8)
        native += struct.pack('<4i', 0, 8, 8, start + len(native) + 16) + second + struct.pack('<2i', 4, 4)
        native += bytes(16) + struct.pack('<3i', 0, 0, 0)     # its cache's GUID; no PVRTC, Flash or ATITC mips
        return struct.pack('<i', 0) + props + none + native
    # the master: its expression and its compiled resource (material IDs and one texture: material_facts' reads)
    resource = (struct.pack('<i', 0) + struct.pack('<i', 0) + struct.pack('<i', 0) + bytes(range(16, 32))
                + struct.pack('<I', 1) + struct.pack('<2i', 1, 4) + bytes(24) + struct.pack('<i', 0) + struct.pack('<I', 0)
                + bytes(16) + struct.pack('<i', 0) + struct.pack('<i', 0))
    master = struct.pack('<i', 0) + (tag('Desc', 'StrProperty', fstring(desc)) if desc else b'') + none + resource
    expression = struct.pack('<i', 0) + tag('ParameterName', 'NameProperty', fname('Diffuse')) + \
        tag('Texture', 'ObjectProperty', struct.pack('<i', 4)) + none
    instance = struct.pack('<i', 0) + tag('Parent', 'ObjectProperty', struct.pack('<i', 5))
    instance += tag('TextureParameterValues', 'ArrayProperty', struct.pack('<i', 1) + param('Diffuse', 'ObjectProperty', struct.pack('<i', 4)))
    instance += tag('ScalarParameterValues', 'ArrayProperty', struct.pack('<i', 1) + param('Tile', 'FloatProperty', struct.pack('<f', tile)))
    instance += none
    component = struct.pack('<i', 0) + tag('StaticMesh', 'ObjectProperty', struct.pack('<i', 8))
    component += tag('Materials', 'ArrayProperty', struct.pack('<2i', 1, 7)) + none
    if paint:
        # one LOD record with override colours: no lightmap (type 0), the colours' flag, stride and count, the array
        component += (struct.pack('<i', 1) + struct.pack('<i', 0) + struct.pack('<i', 0) + struct.pack('<i', 0)
                      + bytes([1]) + struct.pack('<2I', 4, 4) + struct.pack('<2i', 4, 4) + bytes(paint) * 4)
    else:
        component += struct.pack('<i', 0)

    def mesh(at):
        positions = [(0.0, 0.0, 0.0), (quad, 0.0, 0.0), (quad, quad, 0.0), (0.0, quad, 0.0)]
        uvs = [(0.0, 0.0), (span, 0.0), (span, span), (0.0, span)]
        vertices = [(bytes([255, 128, 128, 255]), bytes([128, 128, 255, 255]), [uv]) for uv in uvs]
        lod = dict(sections=[dict(material=7, collision=1, oldCollision=1, shadow=1, first=0, triangles=2, minVertex=0,
                                  maxVertex=3, slot=0, fragments=[], platform=0)],
                   positionHead=[12, 4], positionStride=12, positions=positions, texcoords=1, vertexStride=12,
                   fullUVs=0, vertexHead=4, vertices=vertices, colourHead=[0, 0], colourArray=None, colours=None,
                   vertexCount=4, indices=(2, [0, 2, 1, 0, 3, 2]), wireframe=(0, []), adjacency=(0, []))
        m = dict(bounds=gen_mesh.bounds_of(positions), bodySetup=0,
                 kdop=gen_mesh.kdop_tree(positions, [(0, 2, 1, 0), (0, 3, 2, 0)]), version=18, optimisation=[],
                 simplified=0, lods=[lod], tail=dict(lodInfo=0, thumbnail=bytes(16), source=(0, b''), crc=0,
                                                       guid=bytes(16), positionsVersion=0, factors=[], removeDegenerates=0))
        return struct.pack('<i', 0) + none + gen_mesh.write(m, at + 12)
    bodies = {'TheWorld': struct.pack('<i', 0) + none,
              'PersistentLevel': struct.pack('<i', 0) + none + struct.pack('<ii', 2, 0),
              kit: struct.pack('<i', 0) + none, 'Wall_DIF': texture(0), 'Master': master,
              'MaterialExpressionTextureSampleParameter2D_0': expression, 'Wall': instance, 'Quad': mesh(0),
              'Comp_0': component}
    # the texture's and the mesh's records name where they lie: made once to learn their places, then again with them
    _, places = made_up_package([(c, o, w, bodies[o]) for c, o, w in shape], extra_names=names)

    def place(name):
        return places['end'] + sum(len(bodies[o]) for _, o, _ in shape[:[o for _, o, _ in shape].index(name)])
    bodies['Wall_DIF'] = texture(place('Wall_DIF'))
    bodies['Quad'] = mesh(place('Quad'))
    data, _ = made_up_package([(c, o, w, bodies[o]) for c, o, w in shape], extra_names=names)
    return data, tfc


def material_schema():
    """The script packages' schema (tools/upk/schema.py's form) of what material_map's instance saves: what a
    closure of it reads its arrays' elements by."""
    import schema
    guid = 'Core.Object.Guid'
    value = lambda kind: dict(kind='ScriptStruct', super=None, order=['ParameterName', 'ParameterValue', 'ExpressionGUID'],  # noqa: E731
                              props=dict(ParameterName=dict(kind='NameProperty'), ParameterValue=dict(kind=kind),
                                         ExpressionGUID=dict(kind='StructProperty', struct=guid)))
    owner = 'Engine.MaterialInstanceConstant'
    structs = {owner: dict(kind='Class', super=None, order=[], props=dict(
                   Parent=dict(kind='ObjectProperty'),
                   TextureParameterValues=dict(kind='ArrayProperty', inner=dict(kind='StructProperty', struct=owner + '.TextureParameterValue')),
                   ScalarParameterValues=dict(kind='ArrayProperty', inner=dict(kind='StructProperty', struct=owner + '.ScalarParameterValue')))),
               owner + '.TextureParameterValue': value('ObjectProperty'),
               owner + '.ScalarParameterValue': value('FloatProperty'),
               guid: dict(kind='ScriptStruct', super=None, order=['A', 'B', 'C', 'D'],
                          props={k: dict(kind='IntProperty') for k in 'ABCD'})}
    return schema.Schema(dict(structs=structs, raw=[guid]))


# ---------------------------------------------------------------- what a Build makes, offline (the asset library's M5)

def built_offline(spec, pins=None, cache=None):
    """What a Build makes of a compiled project's (or prefab's) made pieces and placed models, offline, as SHA-256s,
    for the tests that compare two builds by what they write (the asset library plan, 17.4: an upgrade, a library
    taken from another, a cold cache against a warm one). Each mesh is made by its generator as the Build's
    frac_walls.add_walls makes it, on the generator's default template where the Build takes a donor's (frac_wall,
    frac_slab, ground; a placed model and its wreck by model_writer.Models and model_breaks.wreck_mesh from `pins`, the
    build's captured assets, an asset_pins.Pins); each texture's mips as material_make.encoded makes them (under
    `cache`, the viewer cache, where given: a warm cache's are read back, a cold one's made). The tools' modules are
    imported here, as they run, from the caller's path.

    dict(meshes {copy label: SHA-256 of its mesh as gen_mesh writes it, with its solids, fragments and the wreck's
          where it leaves one},
         mips {texture name: SHA-256 of its mips' bytes}: a model's own slots' textures (model_writer.texture_name)
          and each material from pictures' (custom_materials.texture_name) on the base its use is built on,
         bindings {copy label: SHA-256 of what its slots are bound to: its materialSlots rows, a model's slot plans})"""
    import hashlib
    import json
    import compiler
    import custom_materials
    import frac_slab
    import frac_wall
    import gen_mesh
    import ground
    import looks
    import material_make
    import material_pictures
    import model_breaks
    import model_file
    import model_writer
    import asset_model

    def sha(data):
        return hashlib.sha256(data).hexdigest()

    def mesh_sha(out):
        rest = repr((out.get('solids'), out.get('fragments'), out.get('lightmapRect'), out.get('counts')))
        return sha(gen_mesh.write(dict(out['mesh'], bodySetup=0), 0) + rest.encode())

    _, native = compiler.native_split(spec)
    if pins is not None and cache is not None:
        pins.cache = cache
    models = model_writer.Models(pins) if pins is not None else None
    if models is not None:
        models.donor_mesh = None        # (the Build's: the first model's donor; none offline)
    meshes, mips, bindings = {}, {}, {}

    def material_mips(aid, base):
        m = pins.material(aid)
        for role, t in material_pictures.textures(m['record'], m['files'], base).items():
            name = custom_materials.texture_name(aid, t['key'], role)
            if name not in mips:
                got = material_make.encoded(cache, role, t['key'], t['make'], None, t['alpha'])
                mips[name] = sha(b''.join(b for _, _, b in got))

    for c in native['copies']:
        g = c.get('generated')
        if not g:
            continue
        label = c.get('label') or c.get('actor')
        rows = c.get('materialSlots') or []
        for r in rows:
            m = r.get('material') or {}
            if 'asset' in m and pins is not None:
                material_mips(m['asset'], m.get('base', material_pictures.MADE_BASE))
        kind = g.get('kind')
        if kind == 'model':
            out, _ = models.mesh(g)
            parts = [mesh_sha(out)]
            if (g.get('build') or {}).get('breaks'):
                for name, entry in sorted(model_breaks.wreck_mesh(models, dict(generated=g)).items()):
                    parts.append(name + ':' + mesh_sha(entry[4]))
            meshes[label] = sha('|'.join(parts).encode())
            record = pins.model(g['model']['asset'])['record']
            model = asset_model.detail_of(model_file.read(bytes(pins.model(g['model']['asset'])['data'])), record.get('detail'))
            plans = model_writer.slot_plans(g, record)
            for k, slot in enumerate(record['slots']):
                if plans[k].get('material'):
                    material_mips(plans[k]['material']['asset'], plans[k]['base'])
                    continue
                for role, t in material_make.slot_textures(model, slot.get('source'), plans[k]).items():
                    name = model_writer.texture_name(g['model']['asset'], t['key'], role)
                    if name not in mips:
                        got = material_make.encoded(cache, role, t['key'], t['make'], None, t['alpha'])
                        mips[name] = sha(b''.join(b for _, _, b in got))
            bindings[label] = sha(json.dumps(dict(rows=rows, slots=plans), sort_keys=True).encode())
            continue
        if kind in ('fracWall', 'fracSlab', 'ground'):
            gen = looks.resolved(g)
            if kind == 'fracWall':
                out = frac_wall.build(gen['wall'])
            elif kind == 'fracSlab':
                out = frac_slab.build(gen['slab'])
            else:
                out = ground.build(gen['ground'], None)
            meshes[label] = mesh_sha(out)
        bindings[label] = sha(json.dumps(rows, sort_keys=True).encode())
    return dict(meshes=meshes, mips=mips, bindings=bindings)


def compile_scene():
    """A small scene of URB_Bar's pieces for a compile (the editor suite's editor_fixtures.scene, its first pieces): two
    plain pieces (XComLevelActor_1 and _2: a placed model's donor, a ground shape's), a destructible one and a fracturing
    one (XComFracLevelActor_11: a made wall's or slab's), on Bar's grid, the base map's SHA-256 'a' * 64 (a document's
    source names it so). export_math and resolver come from the caller's path (tools/viewer)."""
    from export_math import transform
    from resolver import place
    pl = 'TheWorld.PersistentLevel.'

    def part(name, cls='XComLevelActor', at=(0, 0, 0)):
        obj = dict(id=name, actor=pl + name, component=pl + name + '.StaticMeshComponent_0', sourcePackage='URB_Bar',
                   layer='base', actorClass=cls, mesh='m', materials=[], location=list(at), rotation=[0, 0, 0],
                   scale=[1, 1, 1], hidden=False, floors=[], prefab=None, partner=None,
                   componentTransform=transform([0, 0, 0], [0, 0, 0], [1, 1, 1]))
        place(obj, obj['location'], obj['rotation'], obj['scale'])
        return obj
    objects = [part('XComLevelActor_1'), part('XComLevelActor_2', at=(96, 0, 0)),
               part('XComDestructibleActor_4', cls='XComDestructibleActor', at=(0, -96, 0)),
               part('XComFracLevelActor_11', cls='XComFracLevelActor', at=(0, -900, 0))]
    return dict(name='URB_Bar', source=dict(sha256='a' * 64), tileGrid=dict(origin=[-2783.9998, -1920.0, 0.0]),
                objects=objects, meshes={'m': dict(bounds=[0, 0, 50, 48, 48, 50, 100])}, materials={}, textures={},
                buildings=[], diagnostics=[], exporterVersion=18, lightMetadata=dict(version=1, areaMatcher=1), lights=[])


def compile_document(added=(), pieces=None, **changes):
    """A project document (schema 26) of URB_Bar placing `added` ([record], each its `generated` and `from`), as the
    compiler takes one with compile_scene; `pieces` (a prefab's) taken as its added records."""
    pl = 'TheWorld.PersistentLevel.'
    out = []
    for k, rec in enumerate(list(added) + list(pieces or [])):
        rec = dict(rec)
        rec.setdefault('id', '00000000-0000-4000-8000-%012d' % (k + 1))
        rec.setdefault('from', dict(package='URB_Bar', level='base', actor=pl + 'XComLevelActor_1'))
        rec.setdefault('components', [rec['from']['actor'] + '.StaticMeshComponent_0'])
        rec.setdefault('location', [480.0 + 288.0 * k, 480.0, 0.0])
        rec.setdefault('rotation', [0, 0, 0])
        out.append(rec)
    doc = dict(schema='xcom-map-workshop/project', schemaVersion=26, id='5005037f-f7ac-4287-97f6-d1cab95360f9',
               name='Bar remix', mode='edit', revision=3,
               source=dict(map='URB_Bar', package='URB_Bar.upk', sha256='a' * 64, exporterVersion=12),
               output=dict(shipAs='URB_Bar_BarRemix_5005', patch='patch_urb_bar_barremix_5005'),
               overrides=[], added=out, nextSerial=len(out))
    doc.update(changes)
    return doc


def placed_model(name, asset, revision=1, **extra):
    """An added record placing the model `asset` (its actor `name`), on XComLevelActor_1 as its donor's hint."""
    return dict(actor='TheWorld.PersistentLevel.' + name,
                generated=dict(kind='model', version=1, model=dict(asset=asset, revision=revision)), **extra)


def ground_piece(material, revision=1, serial=2):
    """A prefab's made ground block whose top names a material made from pictures."""
    import made_materials
    pl = 'TheWorld.PersistentLevel.'
    g = dict(kind='ground', version=5, ground=dict(free=1, shape='block', x0=0.0, x1=96.0, y0=0.0, y1=96.0, z0=0.0, z1=16.0,
                                                    look=dict(mesh='URB_Bar_FRAC.Meshes.URB_Bar_384CFloor', measure=1,
                                                              material='TexLibrary_Roof.Materials.Roof_AsphaltA-B_BLEND')))
    g = made_materials.set_zone(g, 'top', made_materials.asset_zone(material, revision))
    return {'actor': pl + 'Step_copy%d' % serial, 'from': dict(package='URB_Bar', level='base', actor=pl + 'XComLevelActor_302'),
            'components': [pl + 'XComLevelActor_302.StaticMeshComponent_7'], 'location': [0, 0, 0], 'rotation': [0, 0, 0],
            'prefab': None, 'partner': None, 'generated': g}


def made_piece(generated, name, at=None):
    """An added record of a made piece (`generated`: a fracWall, fracSlab or ground request) on the scene's fracturing
    piece (a wall or slab) or plain piece (ground)."""
    pl = 'TheWorld.PersistentLevel.'
    donor = 'XComLevelActor_2' if generated.get('kind') == 'ground' else 'XComFracLevelActor_11'
    rec = dict(actor=pl + name, generated=generated, **{'from': dict(package='URB_Bar', level='base', actor=pl + donor)})
    if at is not None:
        rec['location'] = list(at)
    return rec
