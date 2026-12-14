### Traced the Frostbite Cove save crash to removed decals

Recorded [EXP-155](../../research/experiments/EXP-155-frostbite-reload.md),
[F-399](../../research/findings-register.md) and [KB-90](../../KNOWN-BUGS.md).
Two loads of the same abduction save crashed on the original v4 map. Both loads succeeded
after clearing only its references to removed movable decals. The normal run also confirmed
squad selection. Checked the notes with the repo suite.

The pack and general build fix remain outstanding. This investigation changes only the
research notes and bug register, so installed editor behaviour and agent discovery are unchanged.
