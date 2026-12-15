# EXP-161 · Land here and the evacuation area

15 December 2026 · [F-406](../findings-register.md)

In a local revision of a six-zone Parking Lot project on URB_Bar, build and test the sixth zone
using Play's name and landing-line selection. The lab copy ran a direct battle without saving.
The original report used saving and an earlier project revision.

Before the fix, the log listed one line, the volume, player start and six points. The frame was
missing. The project deleted XComLevelActor_6. The mutator reported it could not find the landing
objects. All six soldiers appeared at zone one. The volume was at (−289, −1680, 96).

Keeping the frame changed neither the project nor the play commands. The mutator found it, all
six soldiers stood within 0.1 unit horizontally of the predicted sixth-zone positions, and the
west-facing evacuation volume was at (−2544, 718.41, 96.5). One landing-floor warning remained.
The soldier at that point stood at (−2401, 910.41, 67.15). The battle reached turn one.

On the 18-level [Quarry](EXP-160-startup-grid.md), the Normal rectangle was behind the rear pair.
An Inside zone six tiles along the same ledge with the same facing matched the six predicted starts.
The measured volume matched the predicted centre and turn. Five soldiers were ready for evacuation
and the front soldier was outside. No change to the overlay was indicated. The lab runs restored
temporary files and left saves unchanged. No campaign or exact edge inclusion test was made.
