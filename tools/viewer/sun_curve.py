"""The time of day's curve (the game-likeness plan's track T): sun_curve.json, the one home the page (sun_rules.js, by
the server's /sun-curve.json) and the compiler both read, the shape of the project's `sun` (schema 10) by its limits
(`problem`), and the game's time of day a record says (`game_time`: the variant's records' TimeOfDay, stage T-S2).

Each row of the curve is a light one of the game's own maps has (research/evidence/sun-audit-2026-11-27.json, F-175):
the sun or moon's height and side rule, its colour and brightness, the sky light's, and the fog's two colours and the
grade's tint and shadows beside it. The page blends them at the bar's time; the record a project saves holds the
values it ended with (sun_rules.js `timeSet`), so a later change to the curve never changes a saved project.
"""
import json
import math
from pathlib import Path
import re

CURVE_FILE = Path(__file__).resolve().with_name('sun_curve.json')
KEYS = ('time', 'heading', 'timeOfDay', 'light', 'sky', 'custom', 'atmosphere', 'dome')
TIMES_OF_DAY = ('auto', 'day', 'night')
DAY = 24
# a map's or an actor's name, as a sky dome's record names them (the page's sun_rules.js NAME)
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}')


def load(path=CURVE_FILE):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sun_light(scene, stage=False):
    """The base sun or moon. A prepared flat starter has one baked directional light instead, and so has the game's
    blank stage (`stage`: the map is one of compiler_tables.STAGE_MAPS, where Bake preview sets the stage's sun:
    bake_preview.py)."""
    lights = [l for l in scene.get('lights') or [] if l.get('kind') == 'directional' and l.get('layer', 'base') == 'base']
    dominant = next((l for l in lights if l.get('role') == 'dominant'), None)
    if dominant or not ((scene.get('source') or {}).get('layoutSha256') or stage) or len(lights) != 1:
        return dominant
    light = lights[0]
    if light.get('role') == 'static' and light.get('actorClass') == 'DirectionalLight' and light.get('enabled'):
        return light
    return None


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _colour(v):
    return isinstance(v, list) and len(v) == 3 and all(isinstance(c, int) and not isinstance(c, bool) and 0 <= c <= 255
                                                       for c in v)


def _within(v, limits):
    return _number(v) and limits[0] <= v <= limits[1]


def problem(record, curve=None):
    """None for a `sun` record the page and the compiler read, else what is wrong with it, in words (the page's
    sun_rules.js validSun holds the same; tools/viewer/tests/sun_record_cases.json holds both)."""
    curve = curve or load()
    limits = curve['limits']
    if not isinstance(record, dict):
        return 'it is not a record'
    extra = sorted(set(record) - set(KEYS))
    if extra:
        return 'it has %s, which the record has not' % ', '.join(extra)
    if not (_number(record.get('time')) and 0 <= record['time'] < DAY):
        return 'its time is not an hour from 0 to 24'
    if not _number(record.get('heading')):
        return 'its heading is not a number'
    if record.get('timeOfDay') not in TIMES_OF_DAY:
        return 'its time of day is not auto, day or night'
    light = record.get('light')
    if not (isinstance(light, dict) and isinstance(light.get('rotation'), list) and len(light['rotation']) == 3
            and all(isinstance(v, int) and not isinstance(v, bool) for v in light['rotation'])):
        return 'its light has no rotation of three whole numbers'
    if not (_colour(light.get('color')) and _within(light.get('brightness'), limits['brightness'])):
        return 'its light\'s colour or brightness is not one the game takes'
    sky = record.get('sky')
    if sky is not None and not (isinstance(sky, dict) and _colour(sky.get('color')) and _colour(sky.get('lowerColor'))
                                and _within(sky.get('brightness'), limits['skyBrightness'])
                                and _within(sky.get('lowerBrightness'), limits['skyBrightness'])):
        return 'its sky light is not a colour, a brightness, a lower colour and a lower brightness'
    custom = record.get('custom')
    if custom is not None and not (isinstance(custom, list) and all(k in curve['custom'] for k in custom)):
        return 'it says a value is set by hand that the bar does not set'
    marks = record.get('atmosphere')
    if marks is not None and not (isinstance(marks, dict) and set(marks) <= {'fog', 'postProcess'}
                                  and all(isinstance(v, dict) and all(map(_value, v.values())) for v in marks.values())):
        return 'its fog and grade of the hour are not {fog, postProcess} of plain values'
    if 'dome' in record and not dome_shape(record['dome']):
        return 'its sky is not a dome of one of the game\'s maps ({map, actor}), following the light or not'
    return None


def dome_shape(dome):
    """Whether a record's `dome` (the Sky choice, stage T-S6) has its shape: {map, actor} naming the sky dome of one of
    the game's maps, with `follows: true` when the time of day picks it; or {follows: true} alone, the time's pick being
    a sky the map's own domes already show (the page's sun_rules.js validDome)."""
    if not isinstance(dome, dict) or not dome or not set(dome) <= {'map', 'actor', 'follows'}:
        return False
    if 'follows' in dome and dome['follows'] is not True:
        return False
    if 'map' not in dome and 'actor' not in dome:
        return dome.get('follows') is True
    return all(isinstance(dome.get(k), str) and NAME.fullmatch(dome[k]) for k in ('map', 'actor'))


def _value(v):
    # a member's value as the atmosphere's records have it (the page's atmosphere_rules.js isValue)
    return _number(v) or isinstance(v, (bool, str)) or (isinstance(v, list) and 3 <= len(v) <= 4 and all(map(_number, v)))


def light_up(curve, t):
    """The light up at hour `t` ('sun' or 'moon'): the curve's last change at or before it, else the day's last change
    (the night that began yesterday). The page's sun_rules.js spanAt holds the same rule."""
    changes = sorted(curve['changes'], key=lambda c: c['time'])
    now = [c for c in changes if c['time'] <= t]
    return (now or changes)[-1]['light']


def game_time(record, curve=None):
    """The game's time of day a valid record says: 'day' or 'night'. 'auto' follows the light, night while the moon is
    up (the page's sun_rules.js gameTime; sun_record_cases.json's `gameTimes` hold both)."""
    if record['timeOfDay'] != 'auto':
        return record['timeOfDay']
    return 'night' if light_up(curve or load(), record['time']) == 'moon' else 'day'
