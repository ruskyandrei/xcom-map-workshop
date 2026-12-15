"""Typed queries shared by the viewer and the installed mapmaker."""


def address(value):
    if not isinstance(value, (list, tuple)) or len(value) != 3 or any(type(v) is not int or abs(v) > 100000 for v in value):
        raise ValueError('Expected three integer tile coordinates.')
    return tuple(value)


def settings(request):
    metres = request.get('metres', 27)
    if type(metres) not in (int, float) or not 1 <= metres <= 100:
        raise ValueError('Sight must be between 1 and 100 metres.')
    occupied = request.get('occupied')
    return ([address(occupied)] if occupied is not None else [], metres, request.get('profile', 'ordinary'))


def query(grid, request, cancelled=lambda: False):
    op = request.get('op')
    if op == 'summary':
        return grid.summary()
    if op == 'tile':
        return grid.tile(address(request.get('tile')), request.get('explain', False))
    if op in ('route', 'range'):
        from tactical_routes import movement
        start = address(request.get('from'))
        end = address(request.get('to')) if op == 'route' else None
        via = address(request['via']) if request.get('via') is not None else None
        return movement(grid, start, end, via, request.get('suggest', False), request.get('basis', 'stored'),
                        request.get('budgets', [6,14]), settings(request)[0])
    if op == 'pair':
        from tile_pair import pair
        a, b = address(request.get('from')), address(request.get('to'))
        options = settings(request)
        answer = pair(grid, a, b, *options)
        if request.get('bothDirections'):
            answer['reverse'] = pair(grid, b, a, *options)
        return answer
    raise ValueError('Unknown tactical operation.')
