### Read one package snapshot per import phase

[Map import](../../tools/viewer/map_import.py) checks one set of records per phase, indexes
occupied names once for suggestions and rechecks claims under the write lock. The
[package reader](../../tools/upk/upkinfo.py) decodes the same bytes it inspected.
The [import dialog](../../tools/viewer/web/map_import.js) submits its review token so a
changed source or companion requires review again. The staged file is hashed independently.

[Import tests](../../tools/viewer/tests/test_map_import.py) checked source and record changes,
a damaged copy, a compressed map and 64 taken names with one library lookup.
[Package tests](../../tools/upk/tests/test_kept_package.py) checked immutable inputs.
Agents still read already imported maps through `mapmaker fetch-map`. Its hash checks and
permissions are unchanged. Checked offline without the Windows file picker.
