### Release inactive Game view buffers

After 30 seconds in Neutral, [the page](../../tools/viewer/web/app.js) waits for warm-up and
[releases the colour, depth and bloom targets](../../tools/viewer/web/post_chain.js), including
sampler references. Re-entering Game cancels pending release. On Bar the estimate went from
93,113,600 bytes to zero. A quick toggle kept the same target. The next Game frame after release
recreated the targets in about 49 ms, similar to the quick toggle on this run. This does not
measure driver allocations. Explicit captures and installed `mapmaker shots` retain their renderer.
