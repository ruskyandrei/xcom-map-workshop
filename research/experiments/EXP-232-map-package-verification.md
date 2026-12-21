# EXP-232 · Installed bytes and complete compact builds

21 December 2026 · [F-1037](../findings-register.md#toolchain) · Follow-up to
[EXP-229](EXP-229-editor-performance.md)

## Method

Freeze copies of each saved project, picture, prepared sources, material and donor
indices and asset records. Use separate output roots. Use the corrected lighting
baseline for the two projects with empty inside-face samples. Run the
[builder](../../tools/editor/build.py) on pinned copies with full lighting and
`--compact`. Check the project digest, options, lighting counts and all file digests.
For a workspace, the corresponding commands are `mapmaker build <key> --compact`
and `mapmaker check size <key> --build-run <run> --json`. Compare like lighting modes.

Use the ordinary final encoding, including its existing decisions about unused
bytes, as the control for each block. The [package writer](../../tools/upk/package_edit.py)
selects the compact candidate only when shorter. It reopens the output and checks
logical positions, decoded data, copied bytes, chunk layout and the rest of the
header. The starting file totals matched the earlier complete references. A
separate scratch decoder used a byte stream, an independent length reader and
successive forward copies for overlapping matches. Its output matched the
production decoder on every final block. No game executable was involved.

## Results

Every row includes its intro. The third also has another stream. All 8,378
written receivers completed, with zero failures. There were 3,969 exclusions
counted separately by the baker. The last column covers the complete compression
stage under varying load, including ordinary compression.

| Sample | Standard bytes | Compact bytes | Reduction | Smaller / total blocks | Seconds |
|---|---:|---:|---:|---:|---:|
| Small control | 31,815,030 | 29,872,699 | 6.11% | 943 / 956 | 7.7 |
| First repaired bake | 40,705,827 | 37,980,504 | 6.70% | 962 / 978 | 9.0 |
| Extra stream | 38,345,664 | 35,775,490 | 6.70% | 864 / 876 | 8.3 |
| Generated shells | 59,208,096 | 53,602,579 | 9.47% | 1,450 / 1,456 | 11.1 |
| Second repaired bake | 60,359,308 | 55,708,249 | 7.71% | 1,518 / 1,533 | 15.9 |
| Painted ground | 77,861,643 | 71,909,196 | 7.64% | 1,338 / 1,340 | 14.3 |

Median reduction was 7.17%. The 13 files fell from 308,295,568 to 284,848,717
bytes. Separate ZIP Deflate streams fell from 253,489,947 to 244,044,174 bytes,
with no increase on any set. The [pack exporter](../../tools/viewer/manager.py)
combined compatible intros into one, kept the private ones and produced ten
package members. They took 268,353,093 installed bytes and 228,980,959 bytes
inside a 229,096,247-byte ZIP. All six projects were included. Reopen the ZIP
and check the CRC, digest, original and compressed lengths of each member.
The saving from sharing intros is separate from the encoder saving.

## Optional paint limit

For the same fully lit painted map, `--paint-256` alone gave 57,938,887 bytes.
Combining it with `--compact` gave 53,162,603 bytes, with 1,066 written
receivers, 18 excluded and zero failures at either quality. The second decoder
matched all 1,152 blocks. Its single-map ZIP held 46,032,502 package bytes.
The analogous Quick sizes were 68,995,213 at full detail with ordinary
compression, 49,071,294 with smaller pages and 44,839,920 with both options.

At each lighting mode use [the mip reader](../../tools/bake/unread_texels.py)
to compare the ordered live mip dimensions and payloads by export. All 1,620
retained levels in 180 reduced paint chains matched. So did all 101 other
paint chains, 26 other custom textures and 431 parsed static meshes after
excluding file positions. Discarding the highest level changes close detail.
Both options are opt-in. A loader check, landing, save and reload, and
near and distant appearance in game remain outside this offline check.

## Other measurements

- The same 85,943,747-byte compression input produced an identical 58,019,488-byte
  output with and without bounded submissions. The parent process peak working
  set fell from 622,338,048 to 488,083,456 bytes. Times were 9.84 and 12.15 s
  under concurrent load. Worker memory is additional.
- Five new [lighting reports](../../tools/bake/relight.py) occupied 37,663,650
  bytes. Reconstructing the previous repeated edit layout gave about 284 MB.
  The [profile reader](../../tools/bake/profile_build.py) restored each delta's
  shared edit. These are local diagnostics and contribute no package savings.
- In separate CLI exports, changing only the shader classifier gave identical
  per-file digests for 1,348 and 1,351 files. The real 117 and 113 classification
  calls took 1.305 to 0.219 s and 3.221 to 0.108 s respectively. These timings
  exclude the rest of preparation.
- See [EXP-230](EXP-230-build-reuse.md) for cache decisions and
  [EXP-231](EXP-231-painted-preview-delivery.md) for the first-open cost and
  repeat browser transfer.
