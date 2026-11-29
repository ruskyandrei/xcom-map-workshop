"""The records and helpers more than one suite's tests share (review finding 58): their one home, which each suite's
fixtures module names and takes what its tests need from (tools/viewer/tests/viewer_fixtures.py,
tools/bake/tests/fixtures.py, tools/editor/tests/editor_fixtures.py), so that no suite reads another's folder or
imports another's tests. It imports none of the tools.

The DefaultMaps records' file stays beside tools/patch/tests/test_ship_record.ps1, the patch tool's test it was copied
for, which reads it there too (and the change ledger links it there); this module is the one place the Python tests
name it.

A small package made from nothing (made_up_package), for the readers' and writers' tests of the upk, editor and
viewer suites."""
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
