### Load every lightmap in large baked previews

Opening a large project in the Game look could exhaust browser requests. Some pieces then used live light even though the Build had baked them. The [viewer](../../tools/viewer/web/baked_light.js) now reads colour, direction and shadow textures with at most 32 reads at once. The [loader](../../tools/viewer/web/baked_rules.js) keeps their order and the existing fallback for a missing texture.

The [Build comparison](../../tools/viewer/web/build_light_rules.js) also recognises a piece saved at its original size when the editor leaves out the unit scale on reload. [Comparison tests](../../tools/viewer/tests/build_light_rules_test.mjs) cover both directions, resizing and mirroring.

[Node checks](../../tools/viewer/tests/baked_rules_test.mjs) cover 3,000 keys, out-of-order completions, a skipped texture, an empty list and a failed read. On a large local Build the browser dropped 880 requests before the change. After the change it dropped none and placed 1,356 lightmap records, up from 900. The same freshly opened project went from 73 apparent changes to zero. Checked in Edge and with the Node and repository suites. The existing atlas size limits still apply.
