### A made floor no longer hides with the wrong storey in the editor (F-278)

With Floors set to a storey, the page could leave out the made floor of that storey: it worked out the floor the
slab hides with from the game building its look's donor stands in, where the Build lists a made piece by its own box.
A made two-storey building's first floor was not drawn at Floors 2, with its furniture standing over the ground
floor's; the built map was right all along.

- [floor_listings.js](../../tools/viewer/web/floor_listings.js) `projectListings`: a made wall, floor or ground
  (`MADE_KINDS`) has no source building to carry a listing from, as the compiler's carry already had it
  ([building_edits.py](../../tools/editor/building_edits.py)).
- [The findings register](../../research/findings-register.md): F-278, fixed.
- Checked: read back headless on the project that showed it (the four slabs listed with floor 1 and drawn at
  Floors 2, the same floor the built map lists them on); the `node` and `repo` suites.
- Known gap: no test of its own; the page's listing needs a loaded map.
