### Remove the package compression checkbox from map builds

The [Build dialog](../../tools/viewer/web/build_options.js) and [project manager](../../tools/viewer/web/manager.js)
now use automatic lossless compression for new quick, baked and queued map builds. The
[page](../../tools/viewer/web/index.html) and [manager wiring](../../tools/viewer/web/app.js)
keep the paint resolution control. Quick starts at 512 px and baked builds start at 256 px.
The disk estimate accounts for compression in both modes. Prefab tests, playing the original map
and playing an existing build receive no new choices.

The page relies on the project and queue APIs for compression. Agents can inspect the effective
package options on the build result. This UI change adds no agent command or saved preference.

The [control tests](../../tools/viewer/tests/build_options_test.mjs), queue and storage tests,
web names and repository checks passed. An offline browser check intercepted four project
requests and three queue requests, including a refused batch. It verified both paint resolutions,
the absent compression controls and the size inputs. It ran no build, install or game action.
