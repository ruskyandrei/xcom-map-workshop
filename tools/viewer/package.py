"""Checked, read-only helpers for EW v845 properties and native payloads.

The older research CLIs stay independent. Object references remain package-local
indices; names are for diagnostics, never implicit cross-package substitutions.
"""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "upk"))
import upkinfo
import props as legacy_props


class FormatError(ValueError):
    pass


# A package written away from the map it came from (a grown map in a build's work folder) reads the game's texture
# caches where they are: this file beside it names their folder, one a line, looked in in order (a map of the library
# of imported maps keeps a cache of its own in its folder, and reads the game's from the install's: map_sources.py).
# Lighting.tfc is 1.4 GB, and a hard link can't cross drives.
CACHE_FOLDER_LINK = "tfc-folder.txt"


def linked_folders(folder):
    """The folders the CACHE_FOLDER_LINK in `folder` names, in order; [] without one."""
    link = Path(folder) / CACHE_FOLDER_LINK
    if not link.is_file():
        return []
    return [Path(line.strip()) for line in link.read_text(encoding="utf-8").splitlines() if line.strip()]


def cache_file(folder, cache, elsewhere=None):
    """The texture cache `cache` (a name, as Lighting) of a package in `folder`: <cache>.tfc beside it, else in the
    first folder its CACHE_FOLDER_LINK names that has it (the first one named where none has it), else in the folder
    `elsewhere` (where the caller knows the caches are: a Build's map reads the textures it did not write from the game
    install's, build_light.py; a library map the game's, map_sources.caches_elsewhere)."""
    path = Path(folder) / (cache + ".tfc")
    if path.exists():
        return path
    linked = linked_folders(folder)
    if linked:
        return next((f / (cache + ".tfc") for f in linked if (f / (cache + ".tfc")).exists()), linked[0] / (cache + ".tfc"))
    if elsewhere is not None:
        return Path(elsewhere) / (cache + ".tfc")
    return path


def link_caches(folder, caches, *more):
    """Points the packages in `folder` at the texture caches in the folder `caches`, then in each of `more`
    (cache_file)."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    found = []
    for place in (caches,) + more:
        # a folder that is itself pointed elsewhere (a staged map's, transplant.py) gives the folders it names, after
        # itself where it holds caches of its own
        linked = linked_folders(place)
        if not linked or any(Path(place).glob("*.tfc")):
            found.append(Path(place).resolve())
        found += [f.resolve() for f in linked]
    lines = list(dict.fromkeys(str(f) for f in found))
    (Path(folder) / CACHE_FOLDER_LINK).write_text("".join(f"{line}\n" for line in lines), encoding="utf-8", newline="\n")


# Observed on URB_Bar; other dominant-light classes are unverified and parse normally.
LEADING_SHADOW_MAP = ("DominantDirectionalLightComponent",)


class Reader:
    def __init__(self, data, offset=0, end=None):
        self.data, self.pos = data, offset
        self.end = len(data) if end is None else end
        if not 0 <= offset <= self.end <= len(data):
            raise FormatError("Invalid reader bounds")

    def take(self, size):
        if size < 0 or self.pos + size > self.end:
            raise FormatError(f"Read of {size} bytes outside payload at {self.pos}")
        start = self.pos
        self.pos += size
        return self.data[start:self.pos]

    def unpack(self, fmt):
        return struct.unpack("<" + fmt, self.take(struct.calcsize("<" + fmt)))

    def i32(self): return self.unpack("i")[0]
    def u32(self): return self.unpack("I")[0]
    def count(self):
        n = self.i32()
        if not 0 <= n <= 10_000_000:
            raise FormatError(f"Invalid array count {n} at {self.pos - 4}")
        return n

    def array_bytes(self):
        stride = self.count()
        if not stride: return 0, 0, b""
        count = self.count()
        return stride, count, self.take(stride * count)


class Package:
    def __init__(self, path, caches=None, *, snapshot=None):
        """`caches`: the folder its texture caches are in where none is beside it (cache_file), or None."""
        self.path = Path(path).resolve()
        self.caches = caches
        self.data, self.header = upkinfo.load(self.path, snapshot=snapshot)
        # licensee 59 is Enemy Unknown's own cook: read as EW's but for a fractured mesh's fragments (native_fields)
        if self.header["ver"] != 845 or self.header["lic"] not in (0,59,64):
            raise FormatError("This importer supports v845 packages of EW (licensee 64), Enemy Unknown (59) and the UDK (0) only")
        self.names, self.imports, self.exports = upkinfo.tables(self.data, self.header)
        self.paths = [self.name(i + 1) for i in range(len(self.exports))]
        self.by_name = {p: i + 1 for i, p in enumerate(self.paths)}
        self.children = {}
        for i, e in enumerate(self.exports, 1):
            if not 0 <= e["off"] <= e["off"] + e["size"] <= len(self.data):
                raise FormatError(f"Export {i} outside package")
            self.children.setdefault(e["outer"], []).append(i)

    def name(self, index):
        if index > len(self.exports) or index < -len(self.imports):
            raise FormatError(f"Invalid object reference {index}")
        return upkinfo.objname(index, self.imports, self.exports)

    def cls(self, index):
        """The class name of object `index`: an export's class, an import's own class (a negative index: before, it read
        an unrelated export's class through the list's wrap; review finding 50), 'None' for no object."""
        if 0 < index <= len(self.exports):
            return upkinfo.clsname(self.exports[index - 1]["cls"], self.imports, self.exports)
        if index == 0:
            return "None"
        if -len(self.imports) <= index < 0:
            return self.imports[-index - 1]["cls"]
        raise FormatError(f"Invalid object reference {index}")

    def fname(self, r):
        i, number = r.unpack("ii")
        if not 0 <= i < len(self.names) or number < 0:
            raise FormatError(f"Invalid FName at {r.pos - 8}")
        return self.names[i] + (f"_{number - 1}" if number else "")

    def tagged(self, r):
        """The tagged properties from the reader's place, walked by props.tags: {(name, array index): {kind, subtype,
        value}}; the reader is left after the closing None. A refusal of the walk is a FormatError."""
        try:
            rows, after = legacy_props.read_tags(r.data, r.pos, r.end, self.names)
        except ValueError as error:
            raise FormatError(str(error)) from None
        result = {}
        for name, kind, subtype, slot, at, size in rows:
            if kind == "BoolProperty":
                value = bool(r.data[at])
            else:
                value = self.decode(kind, subtype, r.data[at:at + size])
            result[(name, slot)] = {"kind": kind, "subtype": subtype, "value": value}
        r.pos = after
        return result

    def decode(self, kind, subtype, raw):
        r = Reader(raw)
        if kind in ("ObjectProperty", "ComponentProperty", "ClassProperty", "IntProperty"):
            return r.i32()
        if kind == "FloatProperty": return r.unpack("f")[0]
        if kind == "NameProperty" or kind == "ByteProperty" and len(raw) == 8:
            return self.fname(r)
        if kind == "ByteProperty" and len(raw) == 1: return raw[0]
        if kind == "StructProperty":
            if subtype in ("Vector", "LinearColor", "Rotator"):
                fmt = {"Vector": "3f", "LinearColor": "4f", "Rotator": "3i"}[subtype]
                return list(r.unpack(fmt))
            if subtype == "Color":
                b, g, red, a = r.unpack("4B")
                return [red / 255, g / 255, b / 255, a / 255]
        return raw

    def properties(self, index):
        """(the export's tagged properties, where its native data starts), read once and kept on the package itself:
        a cache on the method would hold every package the server ever opened (review finding 19)."""
        kept = self.__dict__.setdefault('_properties', {})
        found = kept.get(index)
        if found is None:
            found = kept[index] = self._read_properties(index)
        return found

    def _read_properties(self, index):
        e = self.exports[index - 1]
        if self.cls(index) in LEADING_SHADOW_MAP:
            # The cooked component puts its DominantLightShadowMap (a counted WORD array)
            # ahead of the usual header; URB_Bar's sun holds 12,804 words.
            count = Reader(self.data, e["off"], e["off"] + e["size"]).count()
            skip = 4 + 2 * count
            if skip > e["size"]: raise FormatError("Dominant-light shadow map outside export")
            e = dict(e, off=e["off"] + skip, size=e["size"] - skip)
        start = legacy_props.props_start(self.data, e, self.names)
        r = Reader(self.data, start, e["off"] + e["size"])
        values = self.tagged(r)
        return values, r.pos

    def own(self, index, key, default=None):
        item = self.properties(index)[0].get((key, 0))
        return item["value"] if item is not None else default

    def effective(self, index, key, default=None):
        seen = set()
        while index > 0:
            if index in seen: raise FormatError("Archetype cycle")
            seen.add(index)
            item = self.properties(index)[0].get((key, 0))
            if item is not None: return item["value"]
            index = self.exports[index - 1]["arch"]
        return default

    def refs(self, raw):
        if raw is None: return []
        r = Reader(raw)
        count = r.count()
        values = list(r.unpack(f"{count}i"))
        if r.pos != r.end: raise FormatError("Object array size mismatch")
        for ref in values: self.name(ref)
        return values

    def structs(self, raw):
        if raw is None: return []
        r = Reader(raw)
        values = [self.tagged(r) for _ in range(r.count())]
        if r.pos != r.end: raise FormatError("Struct array size mismatch")
        return values

    def native(self, index):
        e = self.exports[index - 1]
        return Reader(self.data, self.properties(index)[1], e["off"] + e["size"])
