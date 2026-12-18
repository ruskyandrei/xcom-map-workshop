"""What one placement of a model would add to a built map, before any build (`mapmaker asset show <id>`): the
forecast is the server's and the map maker's alike, tools/viewer/asset_weight.py, which the Build options window's
weight box and the asset view use too (the asset library plan, 10.8).

    table, counted = forecast(record, files, digest, cache, instance=instance_bytes(settings.get('game')))

The workspace's game install (its settings' `game`, the editor's) gives each slot's material instance its bytes
(asset_weight.instance_bytes); without one the answer says it left them out.
"""
import paths
paths.use('bake', 'upk', 'viewer', 'editor')
from asset_weight import forecast, instance_bytes  # noqa: E402

__all__ = ['forecast', 'instance_bytes']
