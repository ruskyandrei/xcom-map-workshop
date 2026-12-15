### Lower Falloff keeps a light brighter farther from its source

Corrected the Falloff tip in the [light panel](../../tools/viewer/web/index.html) and the
[guide](../../tools/release/guide/guide.html#lights). The preview, bake, radius and saved values are unchanged.
Agents can find the same explanation under `falloffExponent` in
[`mapmaker patch apply --help`](../../tools/mapmaking/change_lists.py) and in the
[lighting reference](../../tools/mapmaking/skill/references/light-weather.md).

The [lights browser check](../../tools/viewer/tests/browser_smoke.py) and the
[command help test](../../tools/mapmaking/tests/test_project_edits.py) failed before the correction and passed
afterwards. The latter suite also saved and reopened a light with exponent 0.5.
[The light calculation test](../../tools/viewer/tests/light_at_test.mjs) checks 75% and 56.25% of peak halfway
to the same radius at exponents 1 and 2. Also checked the skill texts, guide and repo suite. No game run.
