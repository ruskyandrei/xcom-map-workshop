### Separate document restore stages and piece inspector rendering

[State restore](../../tools/viewer/web/document_state.js) keeps both awaits, clear and final notifications
in the coordinator. Five local helpers restore settings, overrides, added entities, whole roots and group
membership. [Selection](../../tools/viewer/web/selection.js) keeps transitions, early returns and hub
dispatch, with separate heading, chip, link and source field renderers.

Compared each extracted body with 2e9ddef4 using the move checker's JavaScript tokens.
All nine matched. Page names, Node and Bar pick counters passed. The browser covered projects, failed reads,
draw errors, building paste, carried copy, selection by kind, stepping and Find. Existing mapmaker reads
and pictures use the same records and hooks. No format or command changes.
