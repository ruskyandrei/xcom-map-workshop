### Known bug KB-38: a clear that keeps one landing zone leaves the map's other landings standing (F-264)

A report on a cleared LAbductor_FarmOutskirts. Clear map's Landing zones part keeps one zone, and the map's other
landings keep their pieces with no zone. Their frame stays drawn, but the Landing zones view can't pick it. Their
grounded Skyranger's lights, dust and sound can't be deleted ("it goes with its zone"). A plain Enemy Within install
still lands at them, which the Build warns of (`landing-ew-fewer`). Long War hides every grounded Skyranger as the
battle starts, so the leftovers don't show under it. Nothing in the tools changed.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-38, with two workarounds. Delete the frame by its rim in the normal view.
  Or give the landing a zone again: a zone added from the Add panel with Plain EW ticked takes the map's next
  landing.
- [The findings register](../../research/findings-register.md): F-264, with the fix to make. The Build should take
  a landing that no zone holds out of a cleared map (its prefab instance and actors, F-96), and the page should
  stop drawing it.
- Checked on a test server with a copy of the project, in a headless browser:
  - the frame selects by its rim and deletes;
  - the Landing zones view picks nothing there;
  - Delete on the emitter, the dust and the sound answers "It isn't deleted";
  - a second zone ticked Plain EW hides the frame and carries the three with it.

  The compiler on the same copy warns `landing-ew-fewer` and `landing-zone`. Not seen in the game.
