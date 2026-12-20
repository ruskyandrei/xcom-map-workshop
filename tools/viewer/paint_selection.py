"""Resolve a selection stroke without depending on the browser or the agent interface."""
import paths
paths.use('editor', 'bake')
import paint_join  # noqa: E402


def preview(body):
    """Receive v5 placements and an optional resolved stroke without clip. Never mutate request data."""
    if (not isinstance(body, dict) or set(body) - {'pieces', 'stroke'}
            or not isinstance(body.get('pieces'), list) or not all(isinstance(p, dict) for p in body['pieces'])):
        raise ValueError('A paint selection needs pieces and optionally a stroke.')
    # The preview page only sends the transform and editable fields. Validate the actual binding on save.
    pieces = [dict(p, components=p.get('components', ['preview'])) for p in body['pieces']]
    tops = paint_join.selection(pieces)
    result = dict(offsets=[t.shift for t in tops])
    if 'stroke' in body:
        paint_join.apply(tops, body['stroke'])
        for top, original in zip(tops, body['pieces']):
            if 'components' not in original:
                top.piece.pop('components')
        result['pieces'] = [t.piece for t in tops]
    return result
