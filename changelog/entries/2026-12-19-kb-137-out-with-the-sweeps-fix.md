### KB-137 is out: the browser sweep had fixed it

Stage B1b recorded that a save in the asset view could make the Bake preview's look be refused once (finding F-736,
KB-137), which failed the browser run `breaking` once an effect was offered. The browser sweep found the same defect
on its own and fixed it (finding F-871: a save puts off the look, in
[asset_bake.js](../../tools/viewer/web/asset_bake.js)). With both merged, KB-137 is taken out of
[KNOWN-BUGS.md](../../KNOWN-BUGS.md) and F-736 is marked fixed.

Checked: the browser run `breaking` passes on the merged tree with the effects offered. No agent behaviour changes.
