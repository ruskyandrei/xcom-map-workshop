### The Add panel's effect preview goes when the list scrolls from under it

Browsing the Add panel (large or not) and scrolling it with the wheel, an effect's moving preview could stay up beside
a card the pointer had left, or come up a moment later with the pointer on another card or none. Each time the list
was drawn again (every scroll step, and whenever its size changed while pictures were read) it took every card out of
the page and put the ones in view back. The browser then gave the card that had been under the pointer no mouseleave,
so its preview, shown or still being read from its map, was never let go. It closed only once another effect's card
was hovered and left.

- [library.js](../../tools/viewer/web/library.js) `draw`: the cards in view are put in the page with those already in
  it left where they are, so a card that stays keeps the pointer's hover and its mouseleave. The list scrolling lets
  the hovered effect's card go (cards slide under a pointer at rest without its knowing), and so does a draw after
  which that card has lost the hover.
- [effects_wiring.js](../../tools/viewer/web/effects_wiring.js) `hoverLikeness`: a preview whose effect is read only
  after its card has been left (another map's, seconds later) is not shown.
- After a scroll, the card the pointer comes to rest on plays its preview once the pointer moves onto it again, as
  before the change.
- Checked: in the editor's own browser pane on the large panel (All maps, road), a card's preview no longer stays after
  two wheel steps; the card gets its mouseleave and its tip back. `library-effects` in
  [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) now scrolls under a preview and under one still
  coming, and checks that a scroll of a few pixels takes no card out of the page (the old code took every card out:
  it fails there; the test browser, unlike the pane's, gives a card put back its mouseleave, so the preview steps
  pass on both). Also `library`, `library-all` and `rail-lists` on a test server with scratch settings, and the node
  and repo suites.
- Known gaps: none found.
