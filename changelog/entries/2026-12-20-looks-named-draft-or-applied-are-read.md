### Saved looks named Draft or Applied are read, renamed and deleted

Fixes KB-203, taken out of [Known bugs](../../KNOWN-BUGS.md). A look saved as Draft or Applied (ids `draft` and
`applied`) was listed on the Assets side, but its read answered 404 and its rename and delete "Not allowed": the route
parser kept both ids for what a look saved from a wall would keep and for a look given to walls under every method,
though those two routes are a POST's alone. The same fault was fixed for materials as KB-192.

- [look_writes.py](../../tools/viewer/look_writes.py) `look_part`: any id is the look's for a GET, a PUT or a DELETE;
  `answer` takes a POST of `draft.json` and `applied.json` for their own routes first, so neither saves anything. A
  look already saved with either id opens, is renamed and deleted as any other. The contracts' section on saved looks
  says so ([editor-contracts.md](../../research/editor-contracts.md)).
- The other asset routes were read for an id that meets a route's own name, and none was found: a model's
  `/assets/models/<id>.json` keeps no name for itself, and every route under a model, a material or a look (light,
  breaks, reach, collision, tiles, weight, reimport, files, file, offer, duplicate, favourite, sample) is the third part
  of its address, after the id. A bundle's export names its kind before the id (`/assets/bundles/<kind>/<id>.json`);
  a bundle's check and import and `/assets/offers/<token>.json` take an upload's token, never an asset's id; the
  deleted list and Restore are `/assets/deleted.json` and `/assets/restore` with the entry in the body, and an entry's
  previous revision is kept under a name no id can take (KB-182).

Checked with the viewer suite's `test_look_writes`
`test_looks_named_as_the_routes_are_read_renamed_and_deleted` on a real server (looks saved as Draft and Applied: each
read, renamed and deleted; the draft and the look given to walls still answering their POSTs with nothing saved),
whose read, rename and delete failed with 404 and 405 before the fix, and the rest of the viewer's look tests.

Agent use: a look an agent offers to the user's library with the id `draft` or `applied` (`mapmaker asset import <id>
--editor`, which sends `/assets/looks/<id>/offer`) now opens in the editor like any other. No `mapmaker` command sends the routes changed
here, so its commands, help and skill are unchanged.
