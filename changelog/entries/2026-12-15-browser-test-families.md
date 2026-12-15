### Group browser checks by feature and share one report state

[The runner](../../tools/viewer/tests/browser_smoke.py) retains scheduling, CLI, reports and server
ownership. [Shared actions](../../tools/viewer/tests/browser_common.py) keep one skip list, failure
context and fixture mark across the new feature modules. [Documents](../../tools/viewer/tests/browser_documents.py)
imports those actions directly. [Schedule tests](../../tools/viewer/tests/test_browser_runs.py)
exercise success, skip, empty selection and deliberate failure with HTTP attribution.

All 111 named functions matched 19c1aab8 without substitutions. Compared each module and imported
it separately. Ordered descriptions, prerequisites, predicates and all 15 group definitions matched
the corrected 117-check baseline. The five runner tests passed before and after the split, as did
repo and the independent folder check. Whole, named and editing reported no failures. Test-only
changes have no installed impact.
