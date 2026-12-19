### The asset transfers test asks a port nothing holds

[test_asset_transfers.py](../../tools/mapmaking/tests/test_asset_transfers.py)'s check that an address with no
editor behind it is named as one asked port 8791, which is one of the file's own two ports for the workspace's test
server. With port 8790 held by another program the workspace's server takes 8791, and the check then met that
server and failed with `own-server`. It now asks a port the system has just handed out and closed, as
`test_project_patch.py` does.

Checked: `python -B tools/run_tests.py mapmaking -k asset` with port 8790 held by another test server (33 tests).
No agent behaviour changes: a test only.
