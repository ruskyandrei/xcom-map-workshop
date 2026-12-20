### A fold opened in the model's panel stays open when an answer redraws the panel at once

The asset view's panel keeps which folds are open from each fold's toggle event, which the browser fires a moment
after the fold opens. The weight's and the light layout's answers redraw the panel as they come: one that came in that
moment drew the fold shut, and it stayed shut until the next redraw. The `material-view` browser run failed on it once
in five, its Materials fold shut (F-972 in the [findings register](../../research/findings-register.md)).

- [asset_view.js](../../tools/viewer/web/asset_view.js) `fold` draws a fold as the panel shows it, where that differs
  from what was kept, while the panel is the same model's (`panelFor`, set as the panel is drawn and cleared as the view
  is left), and keeps it so. The Breaking fold is made by the same `fold` and follows. A model opened again starts with
  its folds as it did.

Checked with [browser_material_view.py](../../tools/viewer/tests/browser_material_view.py) `check_slot`, which now opens
the Materials fold and redraws the panel in the same moment, once the weight and the light layout have answered: its
slot row stayed hidden every time without the change, and is shown with it.

Agent use: none changes; the fold is the page's own, and `mapmaker` reads models through its routes.
