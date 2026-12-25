### Check cover beyond a blocked row

The [map-making cover guide](../../tools/mapmaking/skill/references/cover-audit.md) now shows how to
use `mapmaker tactical tile` and `mapmaker cover why` where a narrow prop fills two rows and the
[ordinary audit](../../tools/mapmaking/cover_checks.py) skips the occupied positions. The commands
and editor controls are unchanged.

The separate Atrium Mall project went from revision 44 to 45. Five rooftop ducts moved half a tile,
four shelves moved closer to their backing walls and two stairwell end walls were thinned on the
inside. The baked map matched the tested movement and cover data. All 48 approaches to the eight
ducts gave low cover. Both landings gained the same 18 reachable stops. Eight diagonal corner
shortcuts became two steps each. No previous stop, shield or lean was lost.

Checked 56 standing positions and 13 routes both ways with `mapmaker check play`. The four shelves
are tight at tile centre but clear the stored cover positions. The existing window, skylight,
stair and short block findings were unchanged. A lab battle on the quick build before the final
shelf and stairwell adjustments confirmed half cover on the rooftop approach and full cover
against the AC unit in the reopened lane. The interior adjustments were checked offline.
The skill text tests and repository checks passed.
