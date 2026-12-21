### Read the finished writer record once per Build attempt

[Build](../../tools/editor/build.py) now shares the native writer's JSON between the light
and package steps, including the model weight, shadow, collision, lighting and actor records.
Only a successful parse is reused. A new attempt clears it even for a same-name rewrite.
File changes invalidate it and the Build releases it on exit. Each reader keeps its existing
policy for missing and malformed data.

[Build tests](../../tools/editor/tests/test_build.py) count one read on quick, unchanged-lighting
and relit paths with a simulated writer, and exercise replacement, deletion, invalid JSON and
recovery. The [actor check](../../tools/editor/tests/test_record_tools.py) now uses a Build.
All 195 targeted editor tests passed. All 2,424 compiler calls matched after including
the same new error case in the baseline. The 16 quick and 16 recorded-relight Build outputs
also matched. These are checks of the existing `mapmaker build` path. Commands, manifests
and agent discovery are unchanged.

In isolated projection runs using recorded Bar files, the quick, unchanged and baked groups
went from six, five and eight reads to one. The largest file was 405,571 bytes. Asking for
all eight projections of it went from 14.6 ms to 1.9 ms median over 41 trials. These are
record-reading times only. No game run.
