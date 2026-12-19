"""The fragments a made wall's break makes, chosen apart from its look (the asset library plan, 12.3; stage M3b): a free
wall's `fragments` names one of PRESETS, the size of the cells the Build cuts it into (`cell`, the seeds' lattice along
and up the wall: frac_wall.free_seeds) against its look's own; the jitter and the wall's seed stay as they are, so the
same wall breaks the same way each Build. Left out, the look's own cells: a wall builds exactly as before.

What the game's walls hold (the 344 looks of tools/bake/looks/walls.json, measured from their donors' fragments): cells
42.6 to 153.6 units along the wall and 42.8 to 189.9 up it, the middle 88.5 by 80, and every look's jitter 0.3. A preset
scales its look's cells by a factor each way and keeps them inside that range (GAME_RANGE), so a wall never breaks into
pieces smaller or larger than some game wall's:

    smaller   cells 1/sqrt(2) of the look's each way: about twice the fragments (1.6 to 2.5 times over twelve looks
              of the game on a wall 384 long), its mesh about 1.5 to 2.4 times as heavy
    larger    cells sqrt(2) of the look's each way: about half the fragments (0.4 to 0.7 times), its mesh about half
              as heavy (0.47 to 0.66 times)

A wall's mesh is most of what a made wall adds to a Build (the faces inside it where fragments meet, their lightmap
charts), so the Build's size moves with it: `mapmaker check size` reads what the built map holds, and the page's
Fragments choice says what a preset does. The page's list of presets is held to this one by
tools/viewer/tests/twin_constants.json (`wallFragments`).

  PRESETS                       {name: factor}
  check(value)                  value, or NumbersError ('fragments') for one that is not a preset's name
  applied(R, value)             the shaped recipe R with the preset's cells, R itself for None
"""
import math

from free_form import NumbersError

PRESETS = {'smaller': 1 / math.sqrt(2), 'larger': math.sqrt(2)}
# (the cells the game's own walls have, along and up: no preset makes one outside it)
GAME_RANGE = ((42.6, 153.6), (42.8, 189.9))


def check(value):
    """`value` checked: None (the look's) or a preset's name; NumbersError ('fragments') otherwise."""
    if value is not None and not (isinstance(value, str) and value in PRESETS):
        raise NumbersError('fragments', "a wall's fragments are its look's (left out) or %s (it has %r)"
                           % (' or '.join(PRESETS), value))
    return value


def cells(cell, value):
    """A look's cells [along, up] under preset `value` (check's): scaled by its factor, inside GAME_RANGE."""
    if check(value) is None:
        return [float(c) for c in cell]
    f = PRESETS[value]
    return [round(max(lo, min(hi, float(c) * f)), 3) for c, (lo, hi) in zip(cell, GAME_RANGE)]


def applied(R, value):
    """The wall's shaped recipe `R` with the cells of preset `value`, its jitter its look's; R itself for None."""
    if check(value) is None:
        return R
    return dict(R, cell=cells(R['cell'], value))


__all__ = ['PRESETS', 'GAME_RANGE', 'check', 'cells', 'applied']
