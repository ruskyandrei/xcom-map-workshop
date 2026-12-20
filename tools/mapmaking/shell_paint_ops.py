"""Select one scripted ground chart, leaving every other top and the skin's procedural paint alone."""
import copy

import paint_ops
import shell_paint
import surface_paint


def _target(piece, chart, required):
    g = piece['generated']
    if 'surfacePaint' in piece:
        surface_paint.validate_document(dict(added=[piece]))
    charts = shell_paint.charts(g)
    if not charts:
        raise ValueError('This shell has no eligible ground plate or surface top in the original GroundForest_Dirt looks.')
    if chart is None:
        if len(charts) == 1:
            chart = charts[0]['chart']
        elif not required:
            return charts, None, None
    found = next((c for c in charts if c['chart'] == chart), None)
    if not found:
        raise ValueError('Choose a chart from %s.' % ', '.join(c['chart'] for c in charts))
    old = next((s for s in piece.get('surfacePaint', {}).get('surfaces', []) if s['chart'] == chart), None)
    return charts, found, old


def _cost(piece, paint):
    return dict(paint_ops.storage(paint), **shell_paint.forecast(paint, piece['generated']))


def inspect(piece, point, chart):
    charts, selected, old = _target(piece, chart, point is not None)
    paint = piece.get('surfacePaint')
    row = dict(actor=piece['actor'], shape='shell', charts=charts, frame='shell-local XY in game units',
               bounds=None, chart=None, cost=_cost(piece, paint), generatedVersion=1, editVersion=1)
    if not selected:
        return row
    surface = old or surface_paint.record([], selected['material'])['surfaces'][0]
    row.update(zone='top', chart=selected['chart'], protected=paint_ops.protected(surface),
               bounds=selected['bounds'], palette=surface['palette'], detail='standard', origin=[0, 0],
               support=paint_ops.support(selected['material']), chartStrokes=len(surface['strokes']))
    if point is not None:
        weights = surface_paint.weights(dict(version=1, surfaces=[surface]), *point)
        controls = shell_paint.sample(paint, piece['generated'], row['chart'], *point)
        row['sample'] = dict(controls, at=point, weights=weights, shaderContributions=None)
    return row


def apply(piece, request, snap, dry_run, chart):
    _, selected, old = _target(piece, chart, True)
    chart = selected['chart']
    bounds = selected['bounds']
    stroke, snapped = paint_ops._stroke(request, bounds, piece['generated'], snap)
    before = piece.get('surfacePaint')
    local = dict(version=1, surfaces=[old]) if old else None
    # The per-chart recipe inherits its skin binding. The saved chart id keeps stacked parts independent.
    import paint_join
    candidate, area = paint_join.candidate(piece['generated'], bounds, local, stroke, material=selected['material'])
    changed = candidate != local
    after = before
    if changed:
        tops = [s for s in (before or {}).get('surfaces', []) if s['chart'] != chart]
        if candidate:
            tops.append(dict(candidate['surfaces'][0], chart=chart))
        after = dict(version=1, surfaces=tops) if tops else None
        if after:
            surface_paint.validate_document(dict(added=[dict(piece, surfacePaint=after)]))
    cost = _cost(piece, after)
    if changed and not dry_run:
        if after:
            piece['surfacePaint'] = after
        else:
            piece.pop('surfacePaint', None)
    return dict(actor=piece['actor'], op=request['op'], chart=chart, changed=changed, dryRun=dry_run,
                bounds=area if changed else None, cost=cost, snapped=snapped, stroke=copy.deepcopy(stroke), upgrade=False)
