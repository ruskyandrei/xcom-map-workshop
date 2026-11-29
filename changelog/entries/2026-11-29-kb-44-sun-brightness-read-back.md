### KB-44 and F-271: a time of day with the light's brightness at 1 stops the Build

Registered, not fixed. On LSmallScout_River, whose dominant light saves no brightness, a `sun` record with
`light.brightness` 1 failed the Build's read-back: `verify_sun` compares the record with the saved member, which is
absent, where `apply_sun` had rightly written nothing.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-44, with a brightness other than 1 as the workaround.
- [findings-register.md](../../research/findings-register.md): F-271 (open), with the error, the cause and the fix to
  make.
- Checked offline: the Build's `native-copy.log`; the same project with brightness 1.05 builds baked. Nothing played.
