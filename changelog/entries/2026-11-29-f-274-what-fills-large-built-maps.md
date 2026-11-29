### F-274, F-275 and KB-47 registered: what fills a large built map, and a Build that stops at its last step

Three built maps of 90 to 130 MB were read offline to see what fills them. Half to two thirds is lightmaps and
shadow maps held inside the map, most of whose texels no record reads (a copy's texture holds its source sheet's
neighbours between its rectangles; a map's own sheets keep the texels of pieces that are gone), and a fifth is
bytes nothing reads at all (old copies of objects each stage writes anew). Both compress to little only once
zeroed. Registered as [F-274](../../research/findings-register.md), with the numbers.

- New: [built-map-lighting-size.py](../../research/evidence/built-map-lighting-size.py), read-only evidence beside
  built-map-size.py: a built map's lighting textures by size and by the share of their texels a record reads, what
  they take through zlib as they are and with the unread texels at zero, and what the copies' own textures would
  hold with their rectangles packed.
- One of the Builds made for it stopped at its last step with "Access is denied": the last build's folder had a
  file open in another program, and the move of that folder aside is neither guarded nor tried again. Registered
  as [KB-47](../../KNOWN-BUGS.md) and F-275, with the workaround.
- Checked: the script run on the three maps (its numbers are the finding's). Nothing in the tools changed; no fix
  is made for either finding.
