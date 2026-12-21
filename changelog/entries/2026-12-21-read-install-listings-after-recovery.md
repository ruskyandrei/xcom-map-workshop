### Show the recovered installation on the first listing

[Game maps](../../tools/viewer/gamemaps.py) could show a campaign replacement that the same
request had just rolled back. It and [Project Manager](../../tools/viewer/manager.py) now
derive their records and status from the same [install files](../../tools/viewer/installs.py)
under the player's lock. If recovery ran, the listing reads the settled files again. No data
is shared across requests or reused by a write preflight.

Measured a synthetic install with 97 maps, 10 projects, a campaign replacement, a play and
200 history entries. In the normal case each listing now reads each ledger and DefaultMaps.ini
once. Game maps previously read each ledger four times and the configuration twice. Project
Manager read them three and two times. Bytes read from those files fell from 478,118 and
436,770 respectively to 197,711 each. Comparing both versions on the same fixture over 21
runs, median Game maps time fell from 5.36 to 4.59 ms and Project Manager from 11.55 to
10.36 ms. Both responses matched the previous version on the settled install.

Passed 21 focused [listing](../../tools/viewer/tests/test_manager.py),
[recovery](../../tools/viewer/tests/test_install_recovery.py) and
[play](../../tools/viewer/tests/test_play.py) tests, including changes between requests,
partial reads, warnings and configuration bytes. These editor listings have no new agent
commands or permissions. Game operations remain under the user's control.
