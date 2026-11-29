### KB-41 and F-267: a quick Build lights a made piece from the nearest piece, deleted ones too, and may leave out the sun

Registered, not fixed. A made ground patch in a quick Build of a project on LAbductor_FarmOutskirts showed olive green
in the game and sunlit brown in the editor. The Build gave the whole patch one even light: a texel of a railing inside
the landed UFO, which the project deletes, lit green by the UFO's lamps. Because that railing has no sun shadow map,
the sun was listed irrelevant to the patch.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-41, with a baked Build as the workaround.
- [findings-register.md](../../research/findings-register.md): F-267 (open), with the evidence and the fix to make
  (`frac_walls.even_light` to skip the pieces the Build hides, and to take an outdoor made piece's light from a piece
  with the sun's shadow map).
- Checked offline: the Build's work folder (`native-copy.log`, the fixture's `generatedWalls` record), the even
  texel decoded from LAbductor_FarmOutskirts.upk with `even_light` and `lightmap_encode.decode`, and the material's
  textures and program in the cache's library. The dirt layer times that light gives sRGB (48, 51, 27); the game's
  picture measures (46, 54, 30). Not played again, and no baked Build of the project made.
