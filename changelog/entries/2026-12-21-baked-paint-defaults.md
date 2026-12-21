### Start new baked map builds with 256 px paint pages

The [Build dialog](../../tools/viewer/web/build_options.js) and [project manager](../../tools/viewer/web/manager.js)
now select 256 px painted ground for new full map builds. Quick starts at 512 px.
The [checkbox help](../../tools/viewer/web/index.html) explains the trade in close-up detail
and how to select 512 px. Changing paint or compression holds that choice independently
for the current dialog. Bake still sets the default for any option left untouched.
The build size estimate receives the current choices on opening and after each change.

The controls use the existing project and queue APIs. On a full build, agents can request
512 px with `packageOptions.paint256` set to `false` and inspect the effective options
in the build result. The change applies to new requests. It leaves saved paint, existing
queue entries, Play last build and prefab tests alone.

The [control tests](../../tools/viewer/tests/build_options_test.mjs), queue and storage tests,
web names and the repository suite passed. A separate offline browser check exercised
the real forms, seven project requests and three queue requests including a refusal.
It intercepted requests before any build, installation or game action.
