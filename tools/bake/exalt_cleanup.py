"""Tag the actors of the final map for the game's existing EXALT cleanup (EXP-139).

The page's twin is web/exalt_cleanup.js. Use the source for template and class, the placed actor for
identity, effective tag and position. A moved original lives on its clone. Never tag the hidden donor.
"""
import math

import native_copy
import native_effects
import native_spawns

PL = native_copy.PL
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


def placed(st):
    """Live originals, piece copies, independent effects and effects carried by edited pieces."""
    p = st.p
    moved = {r['export']: r['location'] for r in st.lane_effects if r['how'] == 'moved'}
    for r in st.effect_record:
        source = p.by_name[PL + r['effect']]
        if r['how'] == 'moved':
            moved[source] = r['location']
        elif r['how'] == 'copied':
            yield r['copy'], source, None, r['location']
    gone = st.gone()
    for i in native_copy.level_actors(p):
        if i and i not in gone:
            yield i, i, p.name(i), moved.get(i)
    for r in st.made:
        label = r.get('label') or ''
        yield r['info']['actor'], p.by_name[PL + r['actor']], PL + label.removeprefix('move:'), r['location']
    for r in st.lane_effects:
        if r['how'] == 'copied':
            yield r['export'], p.by_name[PL + r['source']], PL + r['actor'], r['location']


def targets(st, cleanup):
    p, g = st.p, st.g
    skip = set(cleanup['skip']) | set(st.retag['actors'])
    walker = native_copy.Walker(p, g)
    rows = []
    for i, source, name, location in placed(st):
        if name in skip:
            continue
        cls = p.cls(source)
        tag = str(native_spawns.grown_tag(g, p, i, walker) or cls)
        pod = cls == 'XComLevelActor' and tag.lower() == 'fogpod'
        vapour = cls == 'Emitter' and (native_effects.template(p, source) or '').split('.')[-1] in VAPOUR
        if (pod or vapour) and location is None:
            location = p.effective(source, 'Location')
        rows.append(dict(index=i, name=name, tag=tag, pod=pod, vapour=vapour, location=location,
                         editable=bool(name) and (cls in PIECES or cls == 'Emitter')))
    return rows


def apply(st, cleanup):
    """Write explicit exceptions and automatic vapour tags after the native copies and removals."""
    p, g = st.p, st.g
    rows = targets(st, cleanup)
    changes = choices(rows, cleanup)
    report = []
    for tag in (KEPT, 'FogPod'):
        selected = [r for r in rows if changes.get(r['index']) == tag]
        original = [r for r in selected if r['index'] <= len(p.exports)]
        added = [r for r in selected if r['index'] > len(p.exports)]
        native_spawns.retag(g, p, [r['name'] for r in original], tag)
        native_spawns.tag_added(g, p, [r['index'] for r in added], tag)
        for r in selected:
            report.append(dict(actor=r['name'], export=r['index'], old=r['tag'], tag=tag))
    return report


def verify(q, report):
    for row in report or ():
        if 'export' in row and q.effective(row['export'], 'Tag') != row['tag']:
            raise ValueError('EXALT cleanup tag differs on %s' % q.name(row['export']))
