"""World-space paint on the verified original floor of a New map.

A single editable field belongs to the map. Its brush history is independent of
the number of blocks currently drawn. Restore removes the field and its base.
"""
import copy

import paint_ops
import starter_surface
import surface_paint

TARGET = 'starter:ground'


def _layout(doc, scene):
    if 'blankBase' not in doc:
        raise ValueError('Starter ground belongs to a New map. Choose an added patch instead.')
    if scene is None:
        raise ValueError('Prepare the New map source with mapmaker prepare --blank before inspecting or painting it.')
    return starter_surface.layout(doc, scene.s)


def inspect(doc, scene, point=None):
    """The proposed binding for unassigned ground is separate from its actual saved controls."""
    layout = _layout(doc, scene)
    bounds = layout['bounds']
    surface = doc.get('starterSurface')
    paint = (surface or {}).get('surfacePaint')
    top = (paint or surface_paint.record([]))['surfaces'][0]
    row = dict(zone='top', frame='world XY in game units', topZ=starter_surface.generated(doc)['ground']['z1'],
               bounds=bounds, origin=top['origin'], detail=top['detail'], palette=top['palette'],
               protected=paint_ops.protected(top), assigned=surface is not None, sourceSha256=doc['source']['sha256'],
               donor=starter_surface.HOLDER, blocks=len(layout['blocks']), cost=paint_ops.storage(paint),
               skipped=[dict(block=b['block'], bounds=b['bounds'], reason=b['reason']) for b in layout['skipped']],
               assignment=starter_surface.record(doc)['materials'], forecast=layout['forecast'])
    if surface:
        row['cost'].update(row['forecast'])
    if point is not None:
        sample = paint_ops.sample(paint, bounds, point)
        if not any(b['clip'][0] <= point[0] <= b['clip'][2] and b['clip'][1] <= point[1] <= b['clip'][3]
                   for b in layout['blocks']):
            sample.update(red=None, green=None, weights=None, skipped=True)
        elif not surface:
            sample.update(red=None, green=None, weights=None)
        row['sample'] = sample
    return row


def _overlaps(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def _clipped(a, b):
    return [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]


def _change(doc, request, snap, assign, layout):
    """Candidate starterSurface, affected area, stroke and number of values snapped."""
    if type(assign) is not bool or not isinstance(request, dict):
        raise ValueError('Supply a stroke record and a boolean assign option.')
    paint_ops.snap_steps(snap)
    bounds = layout['bounds']
    old = doc.get('starterSurface')
    if not layout['blocks'] and request.get('op') != 'reset':
        raise ValueError('There are no active original blocks to paint. Use an added patch or restore the original floors.')
    if request == {'op': 'assign'}:
        return old or starter_surface.record(doc), bounds, None, 0, []
    if request == {'op': 'reset', 'restore': True} and request['restore'] is True:
        if assign:
            raise ValueError('Choose either assignment or restoration.')
        return None, bounds, None, 0, []
    if request == {'op': 'reset'} and assign:
        raise ValueError('Reset clears paint. Assign the base in a separate operation.')
    if old is None and not assign and request != {'op': 'reset'}:
        raise ValueError('Choose the GroundForest dirt and grass base first with {"op":"assign"} or set assign to true.')
    old_paint = (old or {}).get('surfacePaint')
    paint, area, stroke, snapped = paint_ops.candidate_for(starter_surface.generated(doc), bounds, old_paint, request, snap)
    skipped = []
    if stroke and area:
        # An explicit clip may be larger than the map. Never pre-paint future grid extensions.
        stroke['clip']['bounds'] = _clipped(stroke['clip']['bounds'], bounds)
        skipped = [b for b in layout['skipped'] if _overlaps(area, b['clip'])]
        if not any(_overlaps(area, b['clip']) for b in layout['blocks']):
            return old, None, stroke, snapped, skipped
        # Record the exclusions once, even if the skipped owners return after a grid or floor edit.
        if skipped and paint is not old_paint:
            stroke['clip']['excluded'] = [b['bounds'] for b in skipped]
        if stroke['op'] == 'fill' and old_paint and old_paint['surfaces'][0]['strokes'][-1] == stroke:
            return old, None, stroke, snapped, skipped
    if not paint and old is None:
        return None, area, stroke, snapped, skipped
    proposed = dict(old or starter_surface.record(doc))
    if paint is not None:
        proposed['surfacePaint'] = paint
    else:
        proposed.pop('surfacePaint', None)
    return proposed, bounds if old is None else area, stroke, snapped, skipped


def apply(doc, scene, request, snap, *, assign=False, dry_run=False):
    """Keep the original document intact until the entire candidate has passed validation."""
    layout = _layout(doc, scene)
    surface, area, stroke, snapped, skipped = _change(doc, request, snap, assign, layout)
    candidate = dict(doc)
    if surface is None:
        candidate.pop('starterSurface', None)
    else:
        candidate['starterSurface'] = surface
    starter_surface.validate(candidate)
    changed = candidate != doc
    cost = paint_ops.storage((surface or {}).get('surfacePaint'))
    if surface:
        cost.update(layout['forecast'])
    inactive = layout['skipped'] if surface and 'starterSurface' not in doc else skipped
    if changed and not dry_run:
        if surface:
            doc['starterSurface'] = surface
        else:
            doc.pop('starterSurface', None)
    return dict(actor=TARGET, op=request['op'], changed=changed, assigned=surface is not None, dryRun=dry_run,
                skipped=[dict(block=b['block'], bounds=b['bounds'], reason=b['reason']) for b in inactive],
                bounds=area if changed else None, cost=cost, snapped=snapped, stroke=copy.deepcopy(stroke), upgrade=False)
