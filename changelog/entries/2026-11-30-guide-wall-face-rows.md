### The guide: a made wall's face rows and the look picker's face mode

- [guide.html](../../tools/release/guide/guide.html): the wall's legend items 8 and 9 are its two face rows (the
  look and side each shows, Choose…, Match, Plain under them); the faces paragraph now says each face can show any
  side of any look, face 1's look is the wall's own, Match, Pick from the view, what a side of another map's look
  brings; the Room section's Inside and Outside rows; the look picker's caption and items for a face's cards (found
  by their materials too).
- Pictures retaken by [take_shots.py](../../tools/release/guide/take_shots.py) on a test server:
  [made-walls.webp](../../tools/release/guide/shots/made-walls.webp) (the face rows marked 8 and 9),
  [look-picker.webp](../../tools/release/guide/shots/look-picker.webp) (opened from face 2: a card for each side of
  each look, a side the wall is too thin for greyed) and
  [texture-mapping.webp](../../tools/release/guide/shots/texture-mapping.webp) (its panel with the face rows).
- [style.css](../../tools/viewer/web/style.css): a look card that can't be chosen (a side the wall is too thin for)
  is greyed, as the guide says (it had looked like the others).
- Checked: the release, node and repo suites; each picture looked at.
