"""The piece of the map being built that a placed model is copied from (the asset library plan, 7.1, "The donor"): one
rule, over the map's export records, that the compiler asks at every compile and the page asks where it places a model
(its twin web/model_donor.js, held to tests/model_donor_cases.json).

A model draws its own mesh, materials, collision and light, but the Build clones an actor of the map for it (its class,
its component's settings), as it does a made shape's (F-297). The donor is a piece of the map's own base level that:

  - is of a plain class (PLAIN: XComLevelActor, StaticMeshActor), with one mesh component;
  - collides: its collision is on (the export's `collides`) and its mesh has simple collision (its flags' `bodySetup`
    is not false). A donor with collision off made a copy that units walked through (KB-66);
  - stands at its own size: its actor scale is one and its component is not set off, turned or sized from its actor.
    A sized donor's offset moved its copy (KB-64);
  - is shown (not hidden, not a sky dome) and is of no assembly (no partner, no prefab instance);

and of those, the one that brings least to its copy, then the first by its actor's path: first one with a texture
lightmap (the export's `lightmap`), since a baked Build gives a model a lightmap of its own only where its donor has
one, and a model on a donor without one is drawn with no baked light at all (stage L3a, F-572); then an
XComLevelActor before a StaticMeshActor (which the Build retypes, importing the class), then fewer materials and no
painted colours (the copy's component carries them until the Build writes its own over them).

The record's `from` is a hint: the piece it names is taken while it is such a piece of this map (and has a lightmap,
where any piece that lends has one), and any other is replaced. So a prefab placed on another map, or a project's
model whose donor was deleted, is never tied to the map it was placed on, and nothing asks for a donor's map because
of a model.

    choose(objects, package, hint=None) -> dict(actor, component, mesh, from, hint) or None
    usable(obj, package) -> None, or the reason in words it is no donor
    none_words(package) -> why a map has none, and what to add
"""

PLAIN = ('XComLevelActor', 'StaticMeshActor')
SCALE_EPS = 1e-4
IDENTITY = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))


def _identity(matrix):
    """Whether a component's transform (the export's componentTransform: four rows of four) is the identity."""
    if matrix is None:
        return True
    try:
        rows = [list(map(float, r)) for r in matrix]
    except (TypeError, ValueError):
        return False
    if len(rows) != 4 or any(len(r) != 4 for r in rows):
        return False
    return all(abs(rows[i][j] - IDENTITY[i][j]) <= SCALE_EPS for i in range(4) for j in range(4))


def usable(obj, package):
    """None when the export record `obj` (one component of an actor) can be a model's donor in the map `package`, else
    why not, in words."""
    if not isinstance(obj, dict):
        return 'not a piece'
    if obj.get('actorClass') not in PLAIN:
        return 'not a plain piece (%s)' % obj.get('actorClass')
    if obj.get('layer') != 'base' or str(obj.get('sourcePackage') or '').casefold() != str(package).casefold():
        return 'not a piece of the map\'s own level'
    if not obj.get('mesh'):
        return 'it draws no mesh'
    if obj.get('collides') is False:
        return 'its collision is off'
    if (obj.get('pieceFlags') or {}).get('bodySetup') is False:
        return 'its mesh has no simple collision'
    scale = obj.get('scale') or [1, 1, 1]
    if len(scale) != 3 or any(abs(float(v) - 1.0) > SCALE_EPS for v in scale):
        return 'it is sized'
    if not _identity(obj.get('componentTransform')):
        return 'its mesh is set off from its actor'
    if obj.get('hidden') or obj.get('environment'):
        return 'it is hidden' if obj.get('hidden') else 'it is part of the sky'
    if obj.get('partner') or obj.get('prefab'):
        return 'it is part of an assembly'
    return None


def weight(obj):
    """What a copy of it brings, smallest first (the module's notes), and its path last: a stable order."""
    return (0 if obj.get('lightmap') else 1, PLAIN.index(obj['actorClass']), len(obj.get('materials') or []),
            1 if obj.get('paint') else 0, str(obj.get('actor')))


def choose(objects, package, hint=None):
    """The donor of a model in the map `package` among the export's `objects` (the module's notes): dict(actor,
    component, mesh, from: the target {package, level, actor}, hint: whether the record's `from` was taken), or None
    when the map has no such piece."""
    by_actor = {}
    for obj in objects or []:
        # (an actor's components in the map's own level: the same path in an inherited level is another piece)
        if isinstance(obj, dict) and isinstance(obj.get('actor'), str) and obj.get('layer') == 'base' \
                and str(obj.get('sourcePackage') or '').casefold() == str(package).casefold():
            by_actor.setdefault(obj['actor'], []).append(obj)
    good = [parts[0] for actor, parts in by_actor.items() if len(parts) == 1 and usable(parts[0], package) is None]
    if not good:
        return None
    pick = None
    if isinstance(hint, dict) and str(hint.get('package') or '').casefold() == str(package).casefold() \
            and hint.get('level') == 'base':
        pick = next((o for o in good if o['actor'] == hint.get('actor')), None)
        # (a hint without a lightmap where a piece with one lends: the model would have no baked light, F-572)
        if pick is not None and not pick.get('lightmap') and any(o.get('lightmap') for o in good):
            pick = None
    taken = pick is not None
    pick = pick or min(good, key=weight)
    return dict(actor=pick['actor'], component=pick.get('component'), mesh=pick.get('mesh'),
                **{'from': dict(package=pick.get('sourcePackage'), level='base', actor=pick['actor'])}, hint=taken)


def none_words(package):
    """Why the map has no donor for a model, and what to add."""
    return ('%s has no plain piece a model can be copied on: an XComLevelActor or StaticMeshActor of the map\'s own level '
            'that collides, stands at its own size and is shown (a piece the project deletes still lends itself). Every '
            'map of the game has many and a New map has its starter floor; make the project on such a map, or give this '
            'map one in the game\'s own editor' % package)


__all__ = ['PLAIN', 'choose', 'none_words', 'usable', 'weight']
