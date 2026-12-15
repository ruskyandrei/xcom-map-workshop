"""Typed queries shared by the viewer and the installed mapmaker."""


def address(value):
    if not isinstance(value, (list, tuple)) or len(value) != 3 or any(type(v) is not int or abs(v) > 100000 for v in value):
        raise ValueError('Expected three integer tile coordinates.')
    return tuple(value)


def query(grid, request, cancelled=lambda: False):
    op = request.get('op')
    if op == 'summary':
        return grid.summary()
    if op == 'tile':
        return grid.tile(address(request.get('tile')), request.get('explain', False))
    raise ValueError('Unknown tactical operation.')
