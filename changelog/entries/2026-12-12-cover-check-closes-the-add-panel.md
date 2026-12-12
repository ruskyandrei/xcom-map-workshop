### The cover check closes the Add panel it opened, so floor-placing's P opens it and pan finds it shut

The browser check `floor-placing` ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)
`check_floor_placing`) stopped in the whole run at its first step: it presses P for the Add panel and waits for it,
and P toggles the panel, which the check just before it, `cover`, had left open. `cover` closes the panel after each
piece it places, but its last part, a floor placed on a piece that collides with nothing (`check_floor_on_no_collision`,
added with c205f7cc on 30 November), placed from the panel and left it open; since then `floor-placing` has closed
the panel with its P on every map where that part runs (the Bar's bus stop). A whole run without `floor-placing` met
the same open panel later, at `pan` (`check_tool_keys` asserts the panel is shut after the camera keys). The editor is
right: P toggles the panel, and placing a piece leaves it open for the next.

Now that part closes the panel after its placing, as the rest of `cover` does, and asserts it is closed.

Checked on a test server with a scratch cache exported today: `cover` then `floor-placing` failed as in the whole run
(and `floor-placing` alone and after `library` passed), and `cover` then `pan` failed at the panel; with the change
both pairs pass.
