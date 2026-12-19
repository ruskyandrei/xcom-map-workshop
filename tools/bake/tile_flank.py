"""Directional cover and flank geometry from research/native/line-of-sight.md §4."""
import math


def dot(a, b):
    return a[0]*b[0] + a[1]*b[1]


def scores(faces, target, attacker):
    delta = tuple(a - t for a, t in zip(attacker, target))
    length = math.hypot(*delta)
    # max() keeps the first exact tie in the native N, S, E, W order.
    return [dict(f, score=dot(delta, f['direction']) / length) for f in faces] if length else []


def bypass(point, location, direction):
    delta = tuple(location[i] + 4*direction[i] - point[i] for i in range(2))
    length = math.hypot(*delta)
    if not length:
        return None
    projection = dot(delta, direction)
    # In the tolerance band the perpendicular overshoot equals -projection.
    return projection >= 0 or (-projection < 52 and -projection < length * math.sin(math.radians(3)))


def candidates(a, b, origins, attacker, target, location):
    if not target or not location:
        return []
    best = max(scores(attacker, a, b), key=lambda f: f['score'], default=None)
    result = []
    for origin in origins:
        if origin['face'] and (not best or best['score'] <= 0 or best['face'] != origin['face']
                               or origin['reason'] == 'side-unavailable'):
            continue
        point = tuple(a[i] + 100*origin['lateral'][i] for i in range(2))
        tests = {face['face']: bypass(point, location, face['direction']) for face in target}
        outcome = False if False in tests.values() else None if None in tests.values() else True
        result.append(dict(tile=origin['tile'], lean=origin['lean'], face=origin['face'], tests=tests,
                           bypass=outcome, visible=origin['visible'], available=origin['available']))
    return result
