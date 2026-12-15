### Skip repeated footprint work for stationary selections

[The overlay](../../tools/viewer/web/cutaway.js) checks the gizmo selection identity before walking
static targets. Edits, cutaway and [late looks](../../tools/viewer/web/app.js) invalidate it. Ghosts,
zones and EXALT retain live checks. Matrix comparisons keep fractional values. [Empty picks](../../tools/viewer/web/gizmo.js)
skip link expansion. No persistent link index or change to Snap.

On Bar with 535 targets the 30-frame median before draw was 1.0 ms versus 1.5 ms initially.
Timing remains indicative under concurrent load. The probe verified selection size and history.
Installed inspection and pictures do not select or snap pieces and need no new command.
