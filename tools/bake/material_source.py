"""Where a game material named by its path comes from, for the map being built (the asset library plan, 11.2).

  find(p, path)        the material's export or import in the package `p` by its path, or 0
"""
from pathlib import Path

MATERIAL_CLASSES = ('Material', 'MaterialInstanceConstant', 'MaterialInstanceTimeVarying')


def find(p, path):
    """A material's export or import in `p` by its path (package.group.name, any case), or 0: the material of that
    path (an object of that path of another class is none); else, the path's first part being the map's own name, the
    map's own material of the rest of it (a map saves its own objects without its name); else the one material whose
    path ends in it (a path given without its package; where two packages hold one, none, as nothing says which). A
    path with a package never finds another package's material of the same name."""
    want = path.lower()
    hit = p.by_name.get(path)
    if hit and p.cls(hit) in MATERIAL_CLASSES:
        return hit
    named = list(p.by_name.items()) + [(p.name(-i), -i) for i in range(1, len(p.imports) + 1)]
    materials = [(name.lower(), index) for name, index in named if p.cls(index) in MATERIAL_CLASSES]
    found = next((index for name, index in materials if name == want), 0)
    if found:
        return found
    head, _, rest = want.partition('.')
    if rest and head == Path(p.path).stem.lower():
        found = next((index for name, index in materials if name == rest), 0)
        if found:
            return found
    under = [index for name, index in materials if name.endswith('.' + want)]
    return under[0] if len(under) == 1 else 0
