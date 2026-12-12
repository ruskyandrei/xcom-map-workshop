### The All maps check asks a sound's rows for its marker, not the effects listed under Sounds

The browser check `library-effects` ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)
`check_library_effects`) chooses the Sounds kind in All maps and asserts that no row's picture is a likeness and that
the first row's pointer brings no preview pane, a sound having no look. Since effects that play a sound are listed
under Sounds (58c38c2b, 3 December: a fire's crackle is played by its particle system), the Sounds kinds hold such
effects too, whose rows keep their likeness, so the check failed there once its scroll part passed (the scroll part
stopped it first until now). The editor is right.

Now the check asks the rows whose entry is a sound: there are some, each one's marker drawn and none a likeness, and
the pointer goes on the first of them (no tip taken, no pane).

Checked on a test server with a scratch cache exported today: with the scroll part settled, the check stopped at the
Sounds rows' likenesses before, and passes whole after (its placing, saving, reopening and build included).
