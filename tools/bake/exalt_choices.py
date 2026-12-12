"""Which tags the EXALT cleanup changes on the placed actors' rows (EXP-139): pure, so the compiler can ask it too.

The Build's exalt_cleanup.py reads the rows from the map it grows and writes the tags. The page's twin is
web/exalt_cleanup.js `removedActors`; tools/viewer/tests/exalt_cleanup_cases.json holds both to the same cases.
"""
import math

KEPT = 'MapWorkshopKept'
VAPOUR = ('P_Alien_Vapor_Constant', 'P_Alien_Vapor_Constant_Unlit')
REACH = 192  # two tiles in world units, only for the two known alien vapour systems
PIECES = {'XComLevelActor', 'XComOpacityFadeLevelActor', 'StaticMeshActor', 'XComDestructibleActor',
          'XComFracLevelActor', 'XComDecoFracLevelActor', 'KAsset'}
# The tags Keep dressing protects with no choice of the actor's own: the dressing a level removes by a tag the map
# saves (its fog pods, bodies, webbing and stains), as the Build kept it before schema 20 (native_spawns.kept with
# stream_edits.DONOR_REMOVES, and Portent's EXT_deleteme). The cleanup's `tags` also hold what a level removes by
# class, which `targets` reads as the tag of an actor that saves none: URB_GasStation_CNH removes the gas station's
# own alien pods (XComAlienPod_Abduction). That is the mission's, not dressing: the page shows no such actor, the
# older path never touched it, and Keep dressing leaves it to the game. web/exalt_cleanup.js DRESSING is the twin.
DRESSING = {'fogpod', 'deleteme', 'ext_deleteme'}


def choices(rows, cleanup):
    """The tags to change, keyed by export. Each vapour can override the nearest pod's choice."""
    wanted = {tag.lower() for tag in cleanup['tags']}
    game = cleanup['mode'] == 'game'
    actors = cleanup.get('actors') or {}
    pods = [r for r in rows if r['pod'] and r['location']]
    changes = {}
    for row in rows:
        old = row['tag'].lower()
        choice = actors.get(row['name']) if row['editable'] else None
        if not choice and row['vapour'] and row['location']:
            near = sorted((math.dist(row['location'], p['location']), p['name']) for p in pods)
            if near and near[0][0] <= REACH:
                choice = actors.get(near[0][1]) or ('remove' if game else 'keep')
        if choice == 'remove':
            if old != 'fogpod':
                changes[row['index']] = 'FogPod'
        elif old in wanted and (choice == 'keep' or not game and old in DRESSING):
            changes[row['index']] = KEPT
    return changes
