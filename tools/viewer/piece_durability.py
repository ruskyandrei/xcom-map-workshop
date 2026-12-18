"""Shared durability checks for project and prefab records, the compiler, the native writer and mapmaker.

The page and these rules use the same examples in tools/editor/tests/durability_cases.json.
"""
from scene_metadata import FRACTURE_CLASSES, PROP_CLASSES

MAX_DURABILITY = 2 ** 31 - 1
# A collectible destroys itself on the first hit, regardless of its toughness.
DURABLE_PROPS = PROP_CLASSES - {'XComCollectible'}


def valid_durability(value):
    """A project's explicit setting. Default is represented by leaving the field out."""
    return value == 'indestructible' or (type(value) is int and 1 <= value <= MAX_DURABILITY)


def supports_durability_class(cls):
    """The classes a generator can set durability on before it has the donor's export."""
    return cls in DURABLE_PROPS or cls in FRACTURE_CLASSES


def supports_durability(piece, generated=None):
    """Whether a scene object, or a made piece even before its donor loads, supports a durability setting."""
    cls = (piece or {}).get('actorClass')
    if generated is not None:
        return generated.get('kind') in ('fracWall', 'fracSlab') and (cls is None or cls in FRACTURE_CLASSES)
    kind = ((piece or {}).get('destruction') or {}).get('kind')
    return (cls in DURABLE_PROPS and kind == 'prop') or (cls in FRACTURE_CLASSES and kind == 'fracture')


def default_durability(piece, generated=None):
    """Default HP per prop or fragment, 'indestructible', or None for unknown or unavailable.

    ResetHealth ignores bInvincible on a fracturing piece. Keeping its fragments after a break affects its
    appearance and tiles, not damage (research/native/frac-hold.md). A made slab that holds has no columns.
    """
    if not supports_durability(piece, generated):
        return None
    if generated and generated['kind'] == 'fracSlab':
        legacy = generated.get('breaksFurther') is True and generated.get('blasts')
        if generated.get('breaksInBattle') is not True and not legacy:
            return 'indestructible'
    damage = (piece or {}).get('destruction')
    if not damage:
        return None
    flags = damage.get('flags') or []
    if generated or damage.get('kind') == 'fracture':
        if 'bFragile' in flags or (not damage.get('toughness') and damage.get('health') is None):
            return 1
    elif 'bInvincible' in flags and 'bSuccumbsToDamage' not in flags:
        return 'indestructible'
    return damage.get('health')
