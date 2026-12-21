### Match package compression to the lighting choice in the editor

In the [Build dialog](../../tools/viewer/web/build_options.js), Smaller packages follows
Bake the lighting until the author chooses compression explicitly. Reopening resets that choice.
Quick builds start with standard compression and baked builds with lossless compact compression.
Reduced paint detail stays off by default. Playing an existing build, playing a map alone and
testing a prefab send no new packaging choices.

The [project manager](../../tools/viewer/web/manager.js) captures both choices before saving
the open project. They apply to the whole batch, survive refusal and reset after a successful
enqueue or when the manager reopens. The [control text](../../tools/viewer/web/index.html)
and [installed guide](../../tools/release/guide/guide.html#build-queue) describe the defaults.
These controls use the existing project and queue APIs. Agents can check the effective
options in the build result. No new command or project setting is introduced by this UI change.

[Control tests](../../tools/viewer/tests/build_options_test.mjs) exercise manual overrides,
lighting changes, hidden options, reopening during a pending save and queue refusal.
Three targeted Node files, six viewer tests, web names and the repository suite passed.
An offline browser check used the real forms and intercepted the outgoing project and queue
requests. It performed no install or game action.
