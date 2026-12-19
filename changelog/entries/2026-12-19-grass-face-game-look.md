### A made face named with the cemetery grass draws lit in the Game look

KB-152 (a made wall's face named `Grass_GreenYellow` drew black in the Game look under live light) is gone: checked
again with the program normals of F-632, it draws a dark olive lit by the sun, at about the same share of its Neutral
colour as the look's own face beside it, and black only where the plain face is black too (that map's live light on
the shaded side). Nothing in the code changed for it; F-632's fix was the cause's.

KB-152 is taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-835 in the
[findings register](../../research/findings-register.md) gives the measures (on URB_PoliceStation and URB_Bar, a
test server headless, never built).

Agent use: nothing changed for agents; `mapmaker shots` of a map with such a face shows it lit.
