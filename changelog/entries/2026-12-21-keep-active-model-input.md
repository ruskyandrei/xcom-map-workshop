### Keep a typed box turn when the collision forecast arrives

The [model inspector](../../tools/viewer/web/asset_view.js) used to replace a focused field
while it was waiting for Enter. A late collision forecast could erase a value just typed.
The inspector now applies background results immediately to the view and waits for the
field to lose focus before rebuilding the panel. An edit can still redraw it directly.

The [browser check](../../tools/viewer/tests/browser_asset_boxes.py) now holds the width
edit's forecast until a 12.5 degree turn has been typed with Snap off. It reproduced
the lost input before the fix. The repeat kept both focus and value, applied the turn,
saved, reopened and read the built boxes. Both model checks and the material view
passed without skips, along with 12 targeted Node files and the 237-file name check.
This changes only browser focus handling. The agent's model editing and verification
commands, including their write permissions, are unchanged.
