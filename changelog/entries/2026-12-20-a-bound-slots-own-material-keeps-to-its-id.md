### A bound slot's own material keeps to the slot's id

Two stages met in the model's page record ([asset_page.py](../../tools/viewer/asset_page.py)): one ends a bound
slot's material id with the content of the material it is bound to, so a page redraws a material saved since; the
other gives the file's own material beside a bound one (`slots[k].own`), which Reset draws at once. The own
material's id is now the slot's id with `:own` after it, whatever that id ends with, so the two always name the
same entry of `materials`. [project_checks.py](../../tools/mapmaking/project_checks.py) runs the models part on the
game's tiles and with the slot materials check together.

- **Checked:** the `viewer`, `editor`, `mapmaking` and `node` suites, and the `models`, `assets` and `material-view`
  browser runs, on the merged tree.
- **For agents:** nothing changes; no command or behaviour is touched.
