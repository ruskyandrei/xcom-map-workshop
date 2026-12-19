"""What `mapmaker check` says of a project's placed models that break in battle (the asset library plan, 32.3 and 32.4;
stage B1), each a warning, never a refusal, as the compiler's (tools/editor/model_breaking.py):

    model-wreck-missing     a breaking model's wreck is not in the workspace (or can't be read, or breaks itself): it
                            breaks and leaves nothing
    durability-model-whole  a durability on a model whose asset stays whole: it does nothing
    model-blast-near        a breaking model's blast reaches where the squad starts (the base's soldier start points,
                            or the project's landing zones where it sets them) or a mission's objective (the mission
                            levels' objects): it hurts soldiers and breaks what is in reach
    model-state             a placement built broken (stage B3) whose asset stays whole or can't be read: the compile
                            leaves it out (a placement built broken is otherwise its wreck alone, or nothing: no blast,
                            no durability; project_checks.Pieces stands it as its wreck)

    check(result, pieces, document, scene, origin) -> counts   over project_checks.Pieces' placed models
"""
import math

TILE = 96.0


def _points(document, scene):
    """[(what, [x, y])] of where the squad starts and of the mission objectives."""
    out = []
    zones = document.get('landingZones')
    if isinstance(zones, list) and zones:
        for z in zones:
            box = z.get('box') if isinstance(z, dict) else None
            if isinstance(box, list) and len(box) >= 4 and all(isinstance(v, (int, float)) for v in box[:4]):
                out.append(('the landing zone %s' % z.get('id'), [(box[0] + box[1]) / 2.0, (box[2] + box[3]) / 2.0]))
            loc = z.get('location') if isinstance(z, dict) else None
            if isinstance(loc, list) and len(loc) >= 2:
                out.append(('the landing zone %s' % z.get('id'), [float(loc[0]), float(loc[1])]))
    elif scene is not None:
        for zone in scene.s.get('landings') or []:
            for a in zone.get('actors') or []:
                if str(a.get('role') or '').startswith('soldier') and a.get('location'):
                    out.append(('a soldier\'s start point', [float(a['location'][0]), float(a['location'][1])]))
    if scene is not None:
        for name, info in (scene.s.get('streams') or {}).items():
            if info.get('kind') != 'mission':
                continue
            for o in info.get('missionObjects') or []:
                loc = o.get('location')
                if o.get('group') != 'evac' and isinstance(loc, list) and len(loc) >= 2:
                    out.append(('the %s objective %s (%s)' % (o.get('kind') or 'mission', o.get('actor', '?').split('.')[-1], name),
                                [float(loc[0]), float(loc[1])]))
    return out


def _gap(box, at):
    """The distance across the ground from a box [x0, x1, y0, y1, ...] to a point."""
    dx = max(box[0] - at[0], 0.0, at[0] - box[1])
    dy = max(box[2] - at[1], 0.0, at[1] - box[3])
    return math.hypot(dx, dy)


def check(result, pieces, document, scene, origin):
    """The warnings of the module's notes over the placed models; their counts."""
    import asset_breaks
    import break_presets
    models = [p for p in pieces.items if p['kind'] == 'model']
    counts = dict(breaking=0, wrecksMissing=0, wholeWithDurability=0, blastsNear=0, builtBroken=0)
    points = None
    for p in models:
        if p['record'].get('state') is not None:
            # (built broken: its wreck alone or nothing, which neither blasts nor takes damage)
            said = p.get('builtBroken') or {}
            if said.get('problem') or p['record']['state'] != 'destroyed':
                result.warn('model-state', '%s is built broken, and %s: the compile leaves it out' % (
                    p['label'], said.get('problem') or 'a model is built whole or broken (destroyed), with no %s look'
                    % p['record']['state']), actor=p['actor'])
            else:
                counts['builtBroken'] += 1
            continue
        try:
            asset = pieces.assets.model(p['asset'])['record'] if pieces.assets is not None else None
        except (ValueError, TypeError):
            continue        # (its asset missing: project_checks' model-missing)
        if asset is None:
            continue
        b = asset.get('breaks') if isinstance(asset.get('breaks'), dict) else None
        if b is None:
            if 'durability' in p['record']:
                counts['wholeWithDurability'] += 1
                result.warn('durability-model-whole', '%s has a durability (%s), but its asset %s stays whole in battle, '
                            'so it does nothing: set the asset to break (mapmaker asset set %s --breaks nothing, or '
                            '--breaks wreck=<id>), or take the durability out' % (
                                p['label'], p['record']['durability'], p['asset'], p['asset']), actor=p['actor'])
            continue
        counts['breaking'] += 1
        wid = asset_breaks.wreck_of(asset)
        if wid:
            why = None
            try:
                wreck = pieces.assets.model(wid)['record']
                if isinstance(wreck.get('breaks'), dict):
                    why = 'breaks itself, which a wreck may not'
            except (ValueError, TypeError) as error:
                why = 'is not in the workspace (%s)' % error
            if why:
                counts['wrecksMissing'] += 1
                result.warn('model-wreck-missing', '%s leaves the wreck %s, which %s: it breaks and leaves nothing' % (
                    p['label'], wid, why), actor=p['actor'], wreck=wid,
                    next='mapmaker asset import <file.glb> --id %s, or mapmaker asset set %s --breaks wreck=<another id>'
                         % (wid, p['asset']))
        blast = b.get('blast')
        if not (blast and break_presets.known('blast', blast) and break_presets.offered('blast', blast)) or p['box'] is None:
            continue
        if p['record'].get('durability') == 'indestructible':
            continue
        if points is None:
            points = _points(document, scene)
        box = p['box']
        if break_presets.BLASTS[blast].get('edge') is not None:
            # (a blast counted from the model's sides, F-729: one at the middle of its placed box, its radius the edge
            # and the box's larger half; a point is in reach within that of the middle)
            [(far, damage, middle)] = break_presets.placed_blasts(blast, box)

            def gap(at):
                return math.hypot(at[0] - middle[0], at[1] - middle[1])
            said = '%d damage within %d units of its middle, %.1f tiles, %d beyond its farthest side' % (
                damage, far, far / TILE, break_presets.BLASTS[blast]['edge'])
        else:
            far, damage = break_presets.reach(blast)

            def gap(at):
                return _gap(box, at)
            said = '%d damage within %d units, %.1f tiles' % (damage, far, far / TILE)
        near = [(what, at) for what, at in points if gap(at) <= far]
        if near:
            counts['blastsNear'] += 1
            what, at = min(near, key=lambda n: gap(n[1]))
            result.warn('model-blast-near', '%s explodes as it breaks (%s: %s), and %s stands %.0f units from it%s: move '
                        'the model, or give its asset another blast' % (
                            p['label'], break_presets.label('blast', blast), said, what, gap(at),
                            ' (and %d more in reach)' % (len(near) - 1) if len(near) > 1 else ''),
                        actor=p['actor'], blast=blast, reach=far, near=[w for w, _ in near])
    return counts


__all__ = ['check']
