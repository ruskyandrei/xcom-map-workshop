### Release material and saved look previews

[Material cards](../../tools/viewer/web/material_cards.js) and
[saved looks](../../tools/viewer/web/saved_look_wiring.js) share a
[preview queue](../../tools/viewer/web/sample_pictures.js). A finished picture holds no listeners.
A material can show its colour sample before the render arrives. Failed paints release the job
and leave the next card free to draw. A small viewport still retries.
[Drawing](../../tools/viewer/web/pieces.js) restores the scene and renderer on failure.
Removed KB-218 ([F-1028](../../research/findings-register.md#toolchain)).

All five initial [lifecycle checks](../../tools/viewer/tests/sample_pictures_test.mjs)
reproduced the old faults. All six cases now pass, including removal, invalidation and renderer
exceptions. Replacing a completed card 100 times leaves zero listeners. Eight Node files and
the page name check passed. These checks do not measure live GPU memory. The change affects
page previews only. Agents keep the existing asset inspection and picture commands.
