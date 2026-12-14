### Decode source maps and compress output blocks concurrently

[Staging](../../tools/bake/transplant.py) looks up installed donors in one directory pass, then
[decodes](../../tools/upk/decomp.py) independent files into the Build's existing temporary store with a bounded
worker pool. The regular reader still checks each donor in order. A failed hint does not replace its error.
The [Build](../../tools/editor/build.py) lets the [package writer](../../tools/upk/package_edit.py) compress large
batches of changed blocks in parallel. It still chooses the smaller encoding and reads back the final file.

Checked the [package tests](../../tools/upk/tests/test_package_edit.py), selected bake and editor tests, and
the repository checks. Two multi-donor quick builds matched all previous map and intro bytes. No game test.
Agents get the same stages and checks with `mapmaker build`, with or without `--quick`. No new setting or
discovery step.
