### Restore the named material Build comparison

The [Build test](../../tools/editor/tests/test_build.py) now accepts the same starter argument
as [material selection](../../tools/editor/build_materials.py) and checks that a wall on an
existing map carries no starter override. The original double raised a type error when collecting
compiler records. Checked the named material test with local and staged sources.
Only a test double changed, so installed commands and agent discovery are unchanged.
