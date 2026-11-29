### KB-42 and F-269: a made wall in the look RH Wall Store Interior A stops the Build

Registered, not fixed. A project on LAbductor_FarmOutskirts with made walls in the roadhouse's
`RHWallStoreInteriorA_FRACTURED` drew in the editor and compiled clean, and its Build failed in the copy step: the
donor component saves no `FragmentBoundsMinZ`, which `frac_walls.component_data` writes in place.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-42, with another look as the workaround.
- [findings-register.md](../../research/findings-register.md): F-269 (open), with the Build's error, the code path
  and the fix to make (write the tag where the donor saves none, or name such looks before the Build).
- Checked offline: the Build's `native-copy.log` and `transplant.log`; the same project with the walls in
  `RHWallWest_FRACTUREDB` builds, quick and baked. Nothing played.
- Known gaps: how many wall looks have such a donor is not counted.
