### EXP-200's trial built offline; the editor's live drawing of a named grass recorded as KB-152

Stage M3a's trial for the next game run, built and read back offline (nothing played): EXP-195's three walls and two
rooms again on URB_TruckStop_EWI by day, the wall T1 naming grass on its inside faces through the editor's own zone,
each room with a light in each storey, the store's and the garage's walls and floors read for reference. The
[findings register](../../research/findings-register.md)'s F-834 gives the read-back: the walls' inside faces turned
to the sun lit in the sun's shadow map in 96% (0% in EXP-195's map), their faces' texels as before, the rooms' floor
tops lit by their lights as the store's floor is by its own (2.24 against 2.12; 0 in EXP-195's map). The trial's
script, notes and pictures stay private.

The editor's pictures of a scratch copy broken in the break preview showed a face named with the cemetery grass black
in the Game look's live light (dark olive in Neutral, dark green with a baked Build's light; the look's own inside
material drawn lit): F-835, [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-152. The page's drawing of light needed no change
for stage M3a: a piece as built is drawn in the Build's own light (build_light.js), so a baked Build of a broken wall
shows its inside faces as the Build lit them; a piece broken in the editor since its Build is lit live, as any change
since is.

Checked: the trial's read-back (its script reads each piece's lightmap and shadow map by part) and the editor's marked
pictures on a test server over scratch folders, headless; `run_tests.py repo`. No editor command or agent behaviour
changed: this records research notes and a known bug; an agent finds the results in the register and the bug list.
