"""What made shapes' numbers come to, kept on disk between processes and builds (made_shell.py's store).

A made shape (kind 'shell') is made from its numbers in pure Python, and a rough one of 50,000 faces takes about
20 seconds; a build makes it in the compile (its meshes' count and boxes), in the map edit (its boxes, its meshes)
and the editor's server again for the page. made_shell keeps what it made in memory for one process; this keeps it in
a folder too, so a second build of an unchanged shape, or the server after a build, makes nothing:

  facts    [the whole's box, its meshes' boxes or None]: what the compile reads (made_shell._facts)
  faces    (the polygons, their charts, the meshes they are shared out into or None): made_shell._made
  solids   its collision elements: made_shell._solids
  page     the mesh file the editor's server gives the page for it (tools/viewer/generated.py Meshes.shell, which
           adds the digest of its own code to the numbers): a server started again reads it and makes no mesh

The faces are kept rather than the built meshes: a mesh is built on its donor's template, which the numbers do not
name, and the three readers (compile, map edit, server) all start from the faces.

  folder()                 the store's folder: the environment's ENV (the Build and the editor's server set it to
                           <cache>/FOLDER), or None: nothing is read or written on disk
  read(kind, numbers)      the value kept under `kind` for the canonical numbers `numbers`, or None (none kept; one
                           cut off, damaged or of another code: made again and written over by its maker)
  write(kind, numbers, v)  kept: written to a temporary file and moved into place, so a reader or a second build
                           never sees half a file; then the folder held to CAP (prune)
  encode, decode           an entry's bytes and back (pure)

An entry's name is the SHA-256 of the code's digest (code_digest: every source file in SOURCES, the format and the
Python that wrote it) and the numbers, so a change to any file that decides the result never serves an old entry.
Its bytes are a header (MAGIC, the kind, the name, the payload's length and CRC-32) and the payload: the value in
marshal's format, compressed (zlib, level 1). marshal reads plain values back (numbers, strings, bytes, lists,
tuples, dicts) and runs nothing; it is about ten times faster to read than JSON here (a shape of 56,000 faces:
25 MB, read in about 0.2 s; 7 MB compressed, 0.05 s more), and gives floats, tuples and bytes back exactly. A read
touches the file, and prune lets go the entries read longest ago past CAP bytes."""
import hashlib
import marshal
import os
import struct
import sys
import threading
import zlib
from pathlib import Path

ENV = 'XCOM_MADE_SHAPES'
WORK_ENV = 'XCOM_BUILD_SHAPES'  # temporary fallback when the shared store is read-only
FOLDER = '.made-shapes'     # the store's folder in the viewer cache, as the Build and the editor's server name it
CAP = 1 << 30               # the folder's most bytes (1 GiB): past it the entries read longest ago go, to CAP * 3/4
FORMAT = 1
KINDS = ('facts', 'faces', 'solids', 'page')
MAGIC = b'XMSHAPE1'
HEADER = struct.Struct('<8s8s32sQI')    # magic, kind, name, payload length, payload CRC-32
STALE_TEMP = 3600.0         # a temporary file this many seconds old is a writer's that stopped: prune removes it
# Every file whose contents decide what a shape's numbers come to: made_shell.py's imports, whole (the import closure
# test_made_store.py checks), the looks files they read, and this module (its format). Relative to tools/bake.
SOURCES = ('dxt1.py', 'frac_slab.py', 'frac_wall.py', 'free_form.py', 'gen_mesh.py', 'hulls.py', 'made_mesh.py',
           'made_shell.py', 'made_shell_land.py', 'made_shell_loft.py',
           'made_shell_opening.py', 'made_shell_plate.py', 'made_shell_profile.py',
           'made_shell_rough.py', 'made_shell_skin.py', 'made_shell_surface.py', 'made_shell_sweep.py', 'made_shell_turn.py', 'made_store.py', 'outline.py', 'slab_cells.py',
           'paint_brush.py', 'paint_field.py', 'paint_smooth.py', 'paint_strokes.py', 'shell_paint.py',
           'uv_mapping.py', 'wall_cap.py', 'wall_fragments.py', 'wall_profile.py',
           'slab_looks.json', 'wall_looks.json', 'looks/paint.json')
HERE = Path(__file__).resolve().parent
_DIGEST = {}
_LOCK = threading.Lock()


def code_digest(root=HERE, sources=SOURCES):
    """The SHA-256 (bytes) of every file in `sources` under `root` (its name and bytes; a missing one as missing), the
    format and the Python that reads and writes the entries. Read once a process."""
    key = (str(root), tuple(sources))
    with _LOCK:
        if key in _DIGEST:
            return _DIGEST[key]
    h = hashlib.sha256(b'made shapes %d|%s|%s|%d\0' % (FORMAT, sys.version.encode(), sys.platform.encode(),
                                                       marshal.version))
    for name in sources:
        try:
            data = (Path(root) / name).read_bytes()
        except OSError:
            data = None
        h.update(name.encode() + b'\0' + (b'-' if data is None else b'%d\0' % len(data) + data))
    digest = h.digest()
    with _LOCK:
        _DIGEST[key] = digest
    return digest


def entry_name(numbers, digest=None):
    """An entry's name (32 bytes): the SHA-256 of the code's digest and the canonical numbers (made_shell.canonical
    of the shape without its cut)."""
    return hashlib.sha256((digest if digest is not None else code_digest()) + b'\0' + numbers.encode()).digest()


def encode(kind, name, value):
    """An entry's bytes: the header, then `value` in marshal's format, compressed."""
    payload = zlib.compress(marshal.dumps(value, 4), 1)
    return HEADER.pack(MAGIC, kind.encode(), name, len(payload), zlib.crc32(payload)) + payload


def decode(kind, name, data):
    """The value of an entry's bytes, or None where they are not a whole entry of this kind and name (cut off,
    damaged, another format)."""
    if len(data) < HEADER.size:
        return None
    magic, k, n, length, crc = HEADER.unpack_from(data)
    payload = memoryview(data)[HEADER.size:]
    if magic != MAGIC or k.rstrip(b'\0') != kind.encode() or n != name or length != len(payload) or \
            zlib.crc32(payload) != crc:
        return None
    try:
        return marshal.loads(zlib.decompress(payload))
    except (ValueError, EOFError, TypeError, zlib.error):
        return None


def folder():
    """The store's folder, or None (ENV not set): nothing is kept on disk."""
    return os.environ.get(ENV) or None


def _path(where, kind, name):
    return os.path.join(where, '%s.%s' % (name.hex(), kind))


def read(kind, numbers):
    """The value kept under `kind` for the canonical numbers `numbers`, or None."""
    where = folder()
    if not where:
        return None
    name = entry_name(numbers)
    for root in (where, os.environ.get(WORK_ENV)):
        if root:
            got = _read_entry(_path(root, kind, name), kind, name)
            if got is not None:
                return got
    return None


def _read_entry(path, kind, name):
    try:
        with open(path, 'rb') as f:
            data = f.read()
    except OSError:
        return None
    value = decode(kind, name, data)
    if value is not None:
        try:
            os.utime(path)          # read now: prune lets go the entries read longest ago
        except OSError:
            pass
    return value


def write(kind, numbers, value, cap=None):
    """`value` kept under `kind` for `numbers`, then the folder held to `cap` (CAP). A folder that can't be written
    costs only the next reader the making."""
    where = folder()
    if not where:
        return
    name = entry_name(numbers)
    try:
        data = encode(kind, name, value)
    except (OSError, ValueError):
        return
    for root in (where, os.environ.get(WORK_ENV)):
        if root and _write_entry(root, _path(root, kind, name), data):
            prune(root, CAP if cap is None else cap)
            return


def _write_entry(where, path, data):
    temp = '%s.%d.%d.tmp' % (path, os.getpid(), threading.get_ident())
    try:
        os.makedirs(where, exist_ok=True)
        with open(temp, 'wb') as f:
            f.write(data)
        os.replace(temp, path)
    except (OSError, ValueError):
        # (another writer's same entry held open by a reader, a full disk: the entry is made again next time)
        try:
            os.remove(temp)
        except OSError:
            pass
        return False
    return True


def prune(where, cap=CAP):
    """The entries in `where` read longest ago removed while they come to more than `cap` bytes, down to cap * 3/4;
    temporary files older than STALE_TEMP removed. Returns the bytes removed. A file another process holds is left."""
    import time
    entries, total, removed = [], 0, 0
    now = time.time()
    # On Windows the directory scan already contains the size and time.
    # Asking for them again by path costs a file lookup per existing shape
    # on every new write.
    try:
        with os.scandir(where) as listing:
            entries_here = list(listing)
    except OSError:
        return 0
    for entry in entries_here:
        n, p = entry.name, entry.path
        try:
            st = entry.stat()
        except OSError:
            continue
        if n.endswith('.tmp'):
            if now - st.st_mtime > STALE_TEMP:
                try:
                    os.remove(p)
                except OSError:
                    pass
            continue
        if n.rpartition('.')[2] in KINDS:
            entries.append((st.st_mtime, n, st.st_size))
            total += st.st_size
    if total <= cap:
        return 0
    for _, n, size in sorted(entries):
        if total <= cap * 3 // 4:
            break
        try:
            os.remove(os.path.join(where, n))
        except OSError:
            continue
        total -= size
        removed += size
    return removed
