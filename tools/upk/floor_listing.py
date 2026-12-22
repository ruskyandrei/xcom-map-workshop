"""Which floors of a building list a piece: the game editor's own rule (research/native/building-cutaway.md,
RebuildCachedActors; findings register F-87), as every Build lists the pieces of the buildings it makes and edits
(tools/bake/buildings.py) and the buildings survey checked it against the maps (audit_buildings.py).

A piece counts for each floor whose volume it touches with its bottom more than MARGIN under the volume's top; one
with bCutoutMask is listed on the lowest of them only, its CutdownFloor the index of the highest.
"""

# the classes the game's buildings list (F-86); a StaticMeshActor has no floor component and never hides
LISTED = ('XComLevelActor', 'XComOpacityFadeLevelActor', 'XComDestructibleActor', 'XComFracLevelActor', 'XComDecoFracLevelActor',
          'XComInteractiveLevelActor', 'XComLadder', 'XComCollectible', 'KAsset')
SLACK = 2.0    # the game's collision can extend just past the mesh
MARGIN = 20.0  # the exe's constant: a piece is a floor's when its bottom is more than this under the volume's top


def touched(box, floors, margin=MARGIN, slack=0.0):
    """The indices of the floors a world box [x0, x1, y0, y1, z0, z1] counts for: it meets one of the floor's volume
    boxes ([x0, y0, z0, x1, y1, z1]), or comes within `slack` of it, and its bottom is more than `margin` under that
    volume's top."""
    out = []
    for k, volumes in enumerate(floors):
        for v in volumes:
            if v and box[4] < v[5] - margin and all(
                    box[2 * j] <= v[j + 3] + slack and box[2 * j + 1] >= v[j] - slack for j in range(3)):
                out.append(k)
                break
    return out


def listing(floors, mask):
    """Where the game's editor lists a piece that counts for the floors `floors` (indices, as touched() gives):
    [(floor index, CutdownFloor)]. A piece with bCutoutMask is listed on the lowest only, its CutdownFloor the index
    of the highest when that is another floor (0: none); any other piece on each, with no CutdownFloor."""
    if not floors:
        return []
    if mask and len(floors) > 1:
        return [(min(floors), max(floors))]
    return [(k, 0) for k in sorted(floors)]


def carried(saved, old_rule, new_rule, floor_map):
    """A piece's entries in an edited building (map buildings plan, section 3): the rule (listing()) worked out with
    the old boxes at its old pose (`old_rule`, old floor indices) and with the new boxes at its new pose (`new_rule`,
    new indices). Where the two agree, once the old floors are carried to the new by `floor_map` ({old index: new
    index or None}, floors compared by their volumes), the piece keeps what the map saved (`saved`: [(floor,
    CutdownFloor)], old indices, carried the same way); else the new rule's answer is used. Returns (entries, kept).
    web/floors.js carriedListing is the twin; both pass tests/carried_listing_cases.json."""
    def mapped(entries):
        out = []
        for k, cut in entries:
            if floor_map.get(k) is None or (cut and floor_map.get(cut) is None):
                return None
            out.append((floor_map[k], floor_map[cut] if cut else 0))
        return sorted(out)
    old = mapped(old_rule)
    if old is not None and old == sorted(new_rule):
        kept = mapped(saved)
        if kept is not None:
            return kept, True
    return sorted(new_rule), False


def with_source(carry, old_rule, new_rule, forced):
    """Entries of a copy in a building made from a source. An explicit request to hide a piece
    overrides an empty saved list, but still needs a floor touched by its own box."""
    if forced and not carry['saved']:
        return sorted(new_rule)
    return carried([tuple(x) for x in carry['saved']], old_rule, new_rule, dict(enumerate(carry['floor_map'])))[0]
