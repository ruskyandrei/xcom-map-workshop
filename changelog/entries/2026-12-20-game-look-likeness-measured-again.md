### The Game look's likeness measured again on the asset library branch

The [findings register](../../research/findings-register.md) gains F-807: the Game look's likeness
([likeness.py](../../tools/lab/likeness.py), twelve map shots on four maps) measured on the asset library branch
after the normals fix, main's trees, scorch masks and sprites, and export 66. The mean is 6.91, where the last figure
read 6.85: three maps scored better, and one Dirt Road shot is 4.16 worse because the view now draws the pines'
full crowns near the camera, where the game draws their close-up trunks. With the crowns taken out of a copy of the
map's export that shot scores 1.52 and the mean 6.61. Nothing of the look or the page changed.

- **Checked:** every editor picture looked at (each loaded its map and its textures); the tool scores the earlier
  stage's pictures to their recorded numbers, so the figures compare like for like. The `repo` suite.
- **For agents:** none. A measurement with a lab tool that is not shipped; no command, help or skill text changes.
