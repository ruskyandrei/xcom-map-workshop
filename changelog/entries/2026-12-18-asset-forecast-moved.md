### The forecast of what a model adds to a map moves to where the server can use it

`forecast`, what one placement of a model would add to a built map before any build, moves unchanged from the map
maker's [model_forecast.py](../../tools/mapmaking/model_forecast.py) to
[asset_weight.py](../../tools/viewer/asset_weight.py), beside the server, so the Build options window's weight box,
the asset's card and the asset view work it out the same way as `mapmaker asset show`. `model_forecast.forecast` is
the same function, imported from there: the map maker's output is unchanged.

Checked: `python tools/repo/moved_code.py HEAD tools/mapmaking/model_forecast.py tools/viewer/asset_weight.py --names
forecast,_Names.name,_Names.__init__` (the same syntax trees), `run_tests.py mapmaking -k test_placed_models -k
asset_commands`, `repo`.

Known gaps: none; the next commit builds the map's weight box on it.

Agent use: none changes (`mapmaker asset show` says what it said).
