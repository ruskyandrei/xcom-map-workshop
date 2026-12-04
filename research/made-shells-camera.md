# The battle camera's numbers (made-shells audit A5)

Date: **4 December 2026**. Status: **read from the game's script defaults and code, without running the game; used by
the shape checks' pictures**. Plan: made-shells plan, stage S2 (audit A5). Code:
[`sheets.py`](../tools/shapes/sheets.py) (`GAME_DIRECTION` to `GAME_TURNS`, each with a comment naming where it was
read).

## Question

The shape checks draw a building as the battle camera shows it: which way it looks down, how wide it sees, how far it
stands at each zoom, and how it turns. Where do those numbers come from in Enemy Within?

## How it was read

The defaults of the camera classes were read from `<install>\XEW\XComGame\CookedPCConsole\XComGame.upk` with the
viewer's package reader (each class's `Default__` object), and the code that uses them from a decompile of a copy of
that package (the lab's UE decompiler, the copy outside the install). Nothing was run and nothing was written to an
install.

## Numbers

| What | Value | Where it was read |
|---|---|---|
| Direction of view | (-0.59, 0.52, -0.62) | `XGCameraView.m_vDirection` (default); `XComCamera.CameraDirection` has the same vector |
| Pitch | 38.25 degrees down | from that direction: atan2(0.62, the length of (-0.59, 0.52)) |
| Yaw at the start | 138.6 degrees (from +x toward +y) | from that direction |
| Field of view | 70 degrees across | `XGCameraView.m_fFOV` (default); `XComCamera.DefaultFOV` is 50, but the tactical view sets its own |
| Distance at zoom 1 | 1256 units | `XGCameraView.m_fDistance` and `m_fDefaultDistance` (defaults) |
| Zoom | 0.25 to 4 times that distance | `XComPresentationLayer.ZoomCameraScroll` clamps the zoom; `XGCameraView.SetZoom` sets the distance to zoom times the default |
| A turn | 45 degrees | `XComTacticalInput`: the turn buttons (`DPad_Left`, `DPad_Right`) call `YawCamera(-45)` and `YawCamera(45)` in the states a soldier is moved and fires in |
| Turns round | 8 | 360 / 45 |
| Aspect ratio | 1.778 (16 by 9) | `DefaultCamera.ini`, the only camera setting in the config |

Three things that look as if they change these and do not:

- `XGCameraView` also holds a mouse camera (`m_fMouseFOV` 30, `m_fMouseDefaultDistance` 3500, `m_vMouseDirection`
  the same vector), but `PostBeginPlay` tests `false && IsMouseActive()` before taking it, so it is never used.
- `SetZoom` multiplies the distance once more by 0.5 plus the profile's `m_iGammaPercentage` over 100. That setting's
  default is 50 (`XComOnlineProfileSettingsDataBlob`), so the factor is 1 unless a player has changed it.
- In the multiplayer state where it is not the player's turn the turn buttons turn 90 degrees; single-player battles
  use 45.

## How the checks use them

`sheets.game_direction(turn)` is the direction of view after `turn` presses (the start yaw plus 45 degrees each, the
pitch kept), `sheets.game_cameras` places the camera 1256 times the zoom back from a point along it with a 70 degree
field, and `sheets.game_zoom` picks the zoom (within 0.25 to 4) at which a building fills the picture's height. G1's
battle camera leaks cast rays from each floor tile toward the camera at all eight turns, and G2 and G5 draw the
building from all eight, the whole building and then each floor with the floors above cut away.

## Limits

- The camera can also be raised and lowered with the cursor's floor and moves to follow units; the checks put the
  camera's target on the building's middle, or on a floor's lowest box with the cutaway.
- A turn while the camera is being moved may be eased in steps; the checks take only its eight resting directions.
