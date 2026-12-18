"""A glTF model given as a .gltf and its files (its buffers and pictures beside it: a folder, or a set of files), made
into the one self-contained .glb every other part reads (the asset library plan, 6.1 and D12). The model file reader
(model_file.read) reads what this makes; nothing here draws or checks the model itself.

Only the files supplied are read. A buffer's or a picture's address (its `uri`) is decoded and taken as a name
relative to the .gltf's folder among those files: nothing is fetched, and an address with a scheme (http:, file:, a
drive's C:), an absolute or parent (..) path, a device's name or a stream (:) is refused, as is a supplied name of
that kind; a link (a symbolic link or a junction) in a folder is never followed. An address written into the file
(`data:`, base64) is decoded in place. Two supplied names that differ only in case are refused, so a name means one
file on every computer. The file count, the bytes read and the pictures' decoded pixels (read from their headers)
are held to the limits before anything is decoded.

    listing(folder)           {name: size} of a folder's files (relative, '/'-separated), links refused
    files_listing(paths)      ({name: size}, gltf's name, {name: path}) of a .gltf and files beside it
    bundle(gltf, sizes, read) dict(glb, sources [dict(role, name (as supplied), data)], unused [names], notes)
                              `sizes` {name: size} the supplied files, `read(name)` their bytes
"""
import base64
import io
import json
import os
import posixpath
import re
import stat
import struct
from pathlib import Path
from urllib.parse import unquote

import model_file

FILES = 63                  # the most files a bundle's .gltf may name (the asset keeps them and its .glb: 64 at most)
LISTED = 4096               # the most entries a folder may hold (the files it is searched for)
BYTES = model_file.FILE_BYTES       # the most bytes the files it reads come to
PIXELS = 1 << 26            # the most pixels its pictures come to, decoded (64 Mi: sixteen pictures of 2,048 a side)
DEVICES = re.compile(r'^(con|prn|aux|nul|com[0-9]|lpt[0-9]|conin\$|conout\$)(\..*)?$', re.IGNORECASE)
SCHEME = re.compile(r'^[a-zA-Z][a-zA-Z0-9+.\-]*:')
DATA = re.compile(r'^data:([a-z0-9.+/-]*)(;[^,]*)?,', re.IGNORECASE)
PICTURES = model_file.PICTURES
REPARSE = getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)


class BundleError(model_file.ModelError):
    """A .gltf and its files that can't be made one .glb: what is wrong, where and what to do."""


def name_problem(name):
    """Why `name` is not a plain relative name of a file beside the .gltf ('/'-separated), else None."""
    if not isinstance(name, str) or not name or len(name) > 1024:
        return 'it is not a file\'s name'
    if any(ord(c) < 32 for c in name):
        return 'it holds a control character'
    if '\\' in name:
        return 'it is written with backslashes'
    if name.startswith('/') or SCHEME.match(name) or name.startswith('//'):
        return 'it is an absolute path or an address'
    parts = name.split('/')
    for part in parts:
        if part in ('', '.', '..'):
            return 'it steps out of its folder or names a folder' if part == '..' else 'it has an empty or "." part'
        if ':' in part:
            return 'it names a stream or a drive'
        if DEVICES.match(part):
            return 'it names a device (%s)' % part
        if part.endswith((' ', '.')):
            return 'a part of it ends in a space or a dot'
    return None


def _refuse(code, message, where='the model', remedy=None, **numbers):
    raise BundleError(code, message, where=where, remedy=remedy, **numbers)


def _check_names(sizes):
    seen = {}
    for name in sizes:
        why = name_problem(name)
        if why:
            _refuse('bundle-name', 'the file "%s" can\'t be taken: %s' % (name[:120], why))
        low = name.lower()
        if low in seen:
            _refuse('bundle-case', 'the files "%s" and "%s" differ only in case, so one name means two files on '
                    'some computers' % (seen[low], name), remedy='Rename one of them and export again.')
        seen[low] = name


def listing(folder, most=LISTED):
    """{name: size} of the regular files under `folder` (names relative, '/'-separated), a link or junction refused, at
    most `most` entries looked at."""
    root = Path(folder)
    out, count = {}, 0
    stack = [root]
    while stack:
        here = stack.pop()
        try:
            entries = sorted(os.scandir(here), key=lambda e: e.name)
        except OSError as error:
            _refuse('bundle-folder', 'its folder can\'t be read (%s)' % error)
        for entry in entries:
            count += 1
            if count > most:
                _refuse('limit-bundle-listing', 'its folder holds more than %d entries: give the .gltf and its own files '
                        'in a folder of their own' % most, limit=most, found=count)
            st = entry.stat(follow_symlinks=False)
            rel = Path(entry.path).relative_to(root).as_posix()
            if entry.is_symlink() or getattr(st, 'st_file_attributes', 0) & REPARSE:
                _refuse('bundle-link', '"%s" is a link, which is never followed' % rel,
                        remedy='Copy the files themselves into the folder.')
            if stat.S_ISDIR(st.st_mode):
                stack.append(Path(entry.path))
            elif stat.S_ISREG(st.st_mode):
                out[rel] = st.st_size
    return out


def files_listing(paths):
    """({name: size}, the .gltf's name, {name: path}): a .gltf and the files given with it, each named relative to the
    .gltf's folder (a file outside that folder is refused)."""
    paths = [Path(p) for p in paths]
    gltfs = [p for p in paths if p.suffix.lower() == '.gltf']
    if len(gltfs) != 1:
        _refuse('bundle-gltf', 'the files give %d .gltf files: give one, with the files it names' % len(gltfs))
    base = gltfs[0].resolve().parent
    sizes, where = {}, {}
    for p in paths:
        st = os.stat(p, follow_symlinks=False)
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & REPARSE:
            _refuse('bundle-link', '"%s" is a link, which is never followed' % p.name)
        try:
            rel = p.resolve().relative_to(base).as_posix()
        except ValueError:
            _refuse('bundle-outside', '"%s" is not in the .gltf\'s folder or under it' % p.name,
                    remedy='Put the .gltf and its files in one folder.')
        sizes[rel] = st.st_size
        where[rel] = p
    return sizes, gltfs[0].resolve().relative_to(base).as_posix(), where


def _resolve(uri, folder, sizes, what):
    """The supplied file's name an address names (relative to the .gltf's `folder`), or ('data', bytes) for an address
    written in."""
    if not isinstance(uri, str):
        _refuse('bundle-uri', 'its address is not text', where=what)
    m = DATA.match(uri)
    if m:
        if not (m.group(2) or '').lower().endswith(';base64'):
            _refuse('bundle-uri', 'its address is written in without base64', where=what)
        try:
            return ('data', base64.b64decode(uri[m.end():], validate=True))
        except ValueError:
            _refuse('bundle-uri', 'its written-in address is not base64', where=what)
    if SCHEME.match(uri) or uri.startswith(('/', '\\')):
        _refuse('bundle-uri', 'its address "%s" is not a file beside the .gltf: nothing is fetched or opened '
                'outside the files given' % uri[:120], where=what, remedy='Export with the files beside the .gltf, or '
                'as a .glb.')
    name = unquote(uri)
    why = name_problem(name)
    if why:
        _refuse('bundle-uri', 'its address "%s" can\'t be taken: %s' % (uri[:120], why), where=what)
    full = posixpath.normpath(posixpath.join(folder, name)) if folder else posixpath.normpath(name)
    if full.startswith('../') or full == '..':
        _refuse('bundle-uri', 'its address "%s" steps out of the .gltf\'s folder' % uri[:120], where=what)
    if full not in sizes:
        near = [n for n in sizes if n.lower() == full.lower()]
        if near:
            _refuse('bundle-case', 'its address "%s" names "%s", and the file given is "%s": names differ in case'
                    % (uri[:120], full, near[0]), where=what, remedy='Make the names match and export again.')
        _refuse('bundle-missing', 'its address "%s" names "%s", which is not among the files given' % (uri[:120], full),
                where=what, remedy='Give the .gltf\'s folder, or every file it names.')
    return full


def _pad(data, fill=b'\0'):
    return data + fill * (-len(data) % 4)


def bundle(gltf, sizes, read, limits=None):
    """The .glb of the .gltf named `gltf` among the supplied files (the module's notes)."""
    limits = dict(dict(files=FILES, bytes=BYTES, pixels=PIXELS), **(limits or {}))
    _check_names(sizes)
    if gltf not in sizes:
        _refuse('bundle-gltf', 'the .gltf "%s" is not among the files given' % gltf)
    if sizes[gltf] > limits['bytes']:
        _refuse('limit-bundle-bytes', 'its .gltf is %d bytes, more than the %d one import reads' % (sizes[gltf], limits['bytes']),
                limit=limits['bytes'], found=sizes[gltf])
    text = read(gltf)
    try:
        doc = json.loads(text.decode('utf-8-sig'), parse_constant=lambda name: _refuse('json', 'its JSON holds %s' % name))
    except RecursionError:
        _refuse('json-depth', 'its JSON is nested more deeply than this reader follows')
    except (UnicodeDecodeError, ValueError) as error:
        if isinstance(error, model_file.ModelError):
            raise
        _refuse('json', 'its .gltf does not read as JSON (%s)' % error)
    model_file._depth(doc)
    if not isinstance(doc, dict):
        _refuse('json', 'its .gltf is not a JSON object')
    folder = posixpath.dirname(gltf)
    buffers = doc.get('buffers') or []
    images = doc.get('images') or []
    if not isinstance(buffers, list) or not isinstance(images, list) or not all(isinstance(b, dict) for b in buffers + images):
        _refuse('json', 'its buffers or images are not lists of records')
    # every file it names, and their bytes and the pictures' pixels, counted before anything is read
    named = {}
    for kind, rows in (('buffer', buffers), ('image', images)):
        for k, row in enumerate(rows):
            if 'uri' not in row:
                if kind == 'buffer':
                    _refuse('bundle-uri', 'its buffer %d has no address: a .gltf names each buffer\'s file' % k)
                continue
            got = _resolve(row['uri'], folder, sizes, '%s %d' % (kind, k))
            if isinstance(got, str):
                named.setdefault(got, []).append((kind, k))
    if len(named) > limits['files']:
        _refuse('limit-bundle-files', 'it names %d files, more than the %d one model may keep' % (len(named), limits['files']),
                limit=limits['files'], found=len(named))
    total = sizes[gltf] + sum(sizes[n] for n in named)
    if total > limits['bytes']:
        _refuse('limit-bundle-bytes', 'it and its files are %d bytes, more than the %d one import reads' % (total, limits['bytes']),
                limit=limits['bytes'], found=total)
    data = {n: read(n) for n in named}
    pixels = 0
    from PIL import Image
    pictures = [(n, data[n]) for n, uses in named.items() if any(kind == 'image' for kind, _ in uses)]
    for k, image in enumerate(images):
        got = _resolve(image['uri'], folder, sizes, 'image %d' % k) if 'uri' in image else None
        if isinstance(got, tuple):
            pictures.append(('image %d' % k, got[1]))
    for n, raw in pictures:
        try:
            with Image.open(io.BytesIO(raw)) as im:
                width, height = im.size
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            _refuse('image', 'the picture "%s" does not read (%s)' % (n, error))
        pixels += width * height
    if pixels > limits['pixels']:
        _refuse('limit-bundle-pixels', 'its pictures come to %d pixels decoded, more than the %d one import decodes'
                % (pixels, limits['pixels']), limit=limits['pixels'], found=pixels,
                remedy='Make the pictures smaller (1024 a side is the most the game draws).')
    # one buffer: each of the file's in turn, then the pictures that were files
    binary = bytearray()
    starts = []
    for k, b in enumerate(buffers):
        got = _resolve(b['uri'], folder, sizes, 'buffer %d' % k)
        raw = got[1] if isinstance(got, tuple) else data[got]
        length = b.get('byteLength')
        if isinstance(length, bool) or not isinstance(length, int) or not 0 <= length <= len(raw):
            _refuse('bundle-buffer', 'its buffer %d says %r bytes and its file has %d' % (k, length, len(raw)))
        binary = bytearray(_pad(bytes(binary)))
        starts.append(len(binary))
        binary += raw[:length]
    views = doc.get('bufferViews') or []
    for k, v in enumerate(views):
        if not isinstance(v, dict) or not isinstance(v.get('buffer'), int) or not 0 <= v['buffer'] < len(buffers):
            _refuse('reference', 'its buffer view %d names no buffer of the file' % k)
        offset = v.get('byteOffset', 0)
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            _refuse('reference', 'its buffer view %d\'s offset is not a whole number' % k)
        v['byteOffset'] = starts[v['buffer']] + offset
        v['buffer'] = 0
    for k, image in enumerate(images):
        if 'uri' not in image:
            continue
        got = _resolve(image['uri'], folder, sizes, 'image %d' % k)
        raw = got[1] if isinstance(got, tuple) else data[got]
        mime = next((m for m, magic in PICTURES.items() if raw.startswith(magic)), None)
        if mime is None:
            _refuse('image', 'its picture %d (%s) is not a PNG or JPEG picture' % (k, image['uri'][:80]),
                    remedy='Export the pictures as PNG or JPEG (Blender: Images > Automatic).')
        binary = bytearray(_pad(bytes(binary)))
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(raw)))
        binary += raw
        image.pop('uri')
        image['bufferView'] = len(views) - 1
        image['mimeType'] = mime
    if views:
        doc['bufferViews'] = views
    if binary:
        doc['buffers'] = [dict(byteLength=len(binary))]
    else:
        doc.pop('buffers', None)
    body = _pad(json.dumps(doc, separators=(',', ':')).encode('utf-8'), b' ')
    chunks = struct.pack('<I4s', len(body), b'JSON') + body
    if binary:
        chunks += struct.pack('<I4s', len(_pad(bytes(binary))), b'BIN\x00') + _pad(bytes(binary))
    glb = b'glTF' + struct.pack('<II', 2, 12 + len(chunks)) + chunks
    roles = {}
    for n, uses in named.items():
        roles[n] = 'buffer' if any(kind == 'buffer' for kind, _ in uses) else 'picture'
    sources = [dict(role='gltf', name=gltf, data=text)] + [dict(role=roles[n], name=n, data=data[n]) for n in sorted(named)]
    unused = sorted(n for n in sizes if n != gltf and n not in named)
    notes = []
    if unused:
        notes.append(dict(code='bundle-unused', message='%d file(s) given with it that it names nowhere were left out: %s'
                          % (len(unused), ', '.join(unused[:8]) + (' ...' if len(unused) > 8 else '')), where='the files'))
    return dict(glb=glb, sources=sources, unused=unused, notes=notes)


def stored_names(sources):
    """{supplied name: the name the asset keeps it under}: source/scene.gltf, source/buffer-<k>.bin and
    source/picture-<k>.<png|jpg>, by role and order (never the user's own names, which the record keeps as text)."""
    out, counts = {}, {}
    for s in sources:
        if s['role'] == 'gltf':
            out[s['name']] = 'source/scene.gltf'
            continue
        k = counts.get(s['role'], 0)
        counts[s['role']] = k + 1
        if s['role'] == 'buffer':
            out[s['name']] = 'source/buffer-%d.bin' % k
        else:
            ext = 'png' if s['data'].startswith(PICTURES['image/png']) else 'jpg'
            out[s['name']] = 'source/picture-%d.%s' % (k, ext)
    return out


__all__ = ['BYTES', 'BundleError', 'FILES', 'PIXELS', 'bundle', 'files_listing', 'listing', 'name_problem', 'stored_names']
