### Check command help with named filter choices

The [command help test](../../tools/mapmaking/tests/test_mapmaker.py) now descends only
into argparse subcommands. It mistook the [destruction filter](../../tools/mapmaking/game_scene.py)
choices for a command tree and stopped at the first string. It also checks that both
`mapmaker library --help` and `mapmaker scene pieces --help` expose `--after-destruction`.

This was the only failing case in the pre-release mapmaking suite. All 96 command,
skill text, library and scene study tests passed on recheck, as did the repository checks.
The installed help, commands and agent guidance are unchanged.
