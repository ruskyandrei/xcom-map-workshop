### KB-46 and F-273 registered: copies of some pieces each carry a whole lightmap sheet

A baked Build of a project on LSmallScout_River with 168 copies of one pine held 540 MB of lightmaps: each copy of
that pine was cloned with a whole 1,024 by 1,024 lightmap pair and shadow map, because its three detail levels read
three corners of one sheet and a copy's texture is one box over all its rectangles. Other instances of the same
piece copy at a few kilobytes. Registered as [KB-46](../../KNOWN-BUGS.md) and
[F-273](../../research/findings-register.md), with the workaround (copy another instance) and what a fix would be;
nothing in the tools changed.

- Checked: the Build's log read texture by texture (which built actor holds each whole sheet), and
  `native_copy.lighting_boxes` run over every pine of the map's package.
- Not played at this size; the fix is not made.
