### Play in game's reason for EXALT saving names the Long War versions it holds for

The Play window's reason beside an EXALT mission's Enable saving tick (always on under Long War) said that Long War
saves and reloads EXALT missions as they start. LW Rebalance 3.00.00 beta 18 took that reload out (findings register
F-247), so it now reads "Long War before 3.00.00 beta 18 saves and reloads EXALT missions as they start". Saving
stays on for those kinds under every Long War, which does no harm where the reload is gone (the fixes batch plan's
decision 11). Changed in [missions.py](../../tools/viewer/missions.py) (`SAVING_WHY` and the note above it).

Checked with `viewer -k test_play`, whose tests compare against the constant.
