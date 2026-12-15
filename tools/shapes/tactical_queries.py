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
        from tactical_routes import movement, mobility_from_tiles, mobility_limits
        start = address(request.get('from'))
        end = address(request.get('to')) if op == 'route' else None
        via = address(request['via']) if request.get('via') is not None else None
        limits = request.get('budgets')
        mobility = request.get('mobility')
        tiles = request.get('mobilityTiles')
        if sum(v is not None for v in (limits, mobility, tiles)) > 1:
            raise ValueError('Choose one of displayed mobility, internal mobility or explicit budgets.')
        if tiles is not None:
            mobility = mobility_from_tiles(tiles)
        if mobility is not None:
            limits = mobility_limits(mobility)
        return movement(grid, start, end, via, request.get('suggest', False), request.get('basis', 'stored'),
                        [6,14] if limits is None else limits, settings(request)[0])
    if op == 'scan':
        from tactical_scan import scan
        if bool(request.get('from')) == bool(request.get('to')):
            raise ValueError('Choose exactly one direction for the scan.')
        return scan(grid, address(request.get('from') or request.get('to')), bool(request.get('to')),
                    request.get('only'), request.get('level'), settings(request), request.get('basis', 'stored'),
                    request.get('budgets'), cancelled)
    if op == 'pair':
        from tile_pair import pair
        a, b = address(request.get('from')), address(request.get('to'))
        options = settings(request)
        lifts = request.get('fromLift', 0), request.get('toLift', 0)
        answer = pair(grid, a, b, *options, lifts=lifts)
        if request.get('bothDirections'):
            answer['reverse'] = pair(grid, b, a, *options, lifts=lifts[::-1])
        return answer
    raise ValueError('Unknown tactical operation.')
