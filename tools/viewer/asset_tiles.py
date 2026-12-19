"""What one placement of a model does to the tiles round it at a quarter turn (the asset library plan, 9.4: the asset
view's Tiles view, drawn by Tactical Preview's overlay). It is model_tiles.of_asset's forecast (the Build's tile
emulation, over flat ground at the model's foot, its pivot on a tile corner, at its saved size and pivot and flags,
its collision in the mode and cell looked at) with the placement turned by `turn` quarter turns of yaw (16,384 of
the game's units each) about its pivot, and the tiles it answers as rows the overlay draws.

    forecast(record, geo, mode, cell, turn)
        model_tiles.forecast's answer for the placement turned, or None where its collision has no solid
    rows(f)
        [{tile [i, j, level], at [x, y, z], filled, partly, floor, onModel, cover {way: low | high}, gaps [ways]}]:
        each tile the forecast names, as model_tiles gives it (a way is the world axis the cover faces: '-X', '+X',
        '-Y', '+Y')

Turned about a tile corner, a quarter turn maps the tile grid onto itself: the forecast at a turn is the unturned one
turned with the model (test_asset_tiles.py holds it so), and its use is to read which of the model's sides give cover
where, as it stands in a map at that turn.
"""
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402

paths.use('bake')
QUARTER = 16384
TURNS = (0, 1, 2, 3)


def forecast(record, geo, mode, cell, turn=0):
    """The forecast of one placement at `turn` quarter turns (the module's notes)."""
    import made_model
    import model_tiles
    import piece_flags
    if turn not in TURNS:
        raise ValueError('a turn is 0, 1, 2 or 3 quarter turns')
    elements, _ = made_model.solids(geo, [1.0, 1.0, 1.0], mode, cell)
    if not elements:
        return None
    roles = piece_flags.model_roles(dict(record, collision=dict(mode=mode, **({'cell': cell} if cell else {}))))
    return model_tiles.forecast(elements, (0.0, 0.0, 0.0), (0.0, float(turn * QUARTER), 0.0), (0.0, 0.0),
                                float(geo['box'][2]), roles)


def rows(f):
    """The forecast's tiles as the page draws them (the module's notes)."""
    keep = ('tile', 'at', 'filled', 'partly', 'floor', 'onModel', 'cover', 'gaps')
    return [{k: r[k] for k in keep if k in r} for r in f['tiles']]


__all__ = ['QUARTER', 'TURNS', 'forecast', 'rows']
