### Checked mission records before introducing independent map identities

Added a read-only [mission census](../../tools/editor/tests/identity_census.py) and
[compatibility tests](../../tools/editor/tests/test_identity_compatibility.py). The census uses
the existing mission, Build and pack readers to inventory each source record, template index,
display suffix, ship, streamed levels and optional inherited data. Its review categories identify
cases to check before changing a family or display. They do not certify campaign support.

The configured LWR install had 85 live records for abduction, terror, data recovery and covert
extraction. Two depended on display-name selection, nine had named dependencies and two shared
a mission kind on one base. The tests cover these distinctions, both first-mission names, all
six named UFO types and numeric types 10–14, added missions, imports, Play aliases, replacement,
and the pack key. Proposed display examples enter the tests as fixtures.

Checked the census against the local install and imported records, including an unchanged source
INI digest. Ran the targeted editor, viewer and pack tests, including the retained EXP-168 pack,
and the repository suite. Plain Enemy Within was checked with synthetic data. No game was started.
This is test tooling only. The installed editor and mapmaker still use their existing records,
commands and help.
