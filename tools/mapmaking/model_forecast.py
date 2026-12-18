"""What one placement of a model would add to a built map, before any build (`mapmaker asset show <id>`): the
forecast is the server's and the map maker's alike, tools/viewer/asset_weight.py, which the Build options window's
weight box and the asset view use too (the asset library plan, 10.8).

    table, counted = forecast(record, files, digest, cache)
"""
import paths
paths.use('bake', 'upk', 'viewer', 'editor')
from asset_weight import forecast  # noqa: E402

__all__ = ['forecast']
