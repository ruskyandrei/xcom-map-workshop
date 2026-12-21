### Reuse cached zone answers when opening a project or prefab

[Zone loading](../../tools/viewer/web/made_zone_wiring.js) passes a single record to the
request helper. Saving a pictured material also invalidates its pending and stored answers.
A late reply cannot replace a newer one. Removed KB-219
([F-1029](../../research/findings-register.md#toolchain)).

The [request tests](../../tools/viewer/tests/zone_requests_test.mjs) reproduced redundant
reads and missed invalidations. Three warm keys now issue zero zone requests, down from two.
Six relevant Node files passed, including explicit refresh, delayed responses, shared pieces
and missing materials. Page-driven inspection through `mapmaker shots top` uses this same
loader. No command or saved field changes. The counts are from controlled responses.
