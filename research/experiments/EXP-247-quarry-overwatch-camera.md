# EXP-247 · The overhead camera during Overwatch on Red Cut Quarry

25 December 2026 · LWR 3 · F-1060 · KB-229

## Where the dip occurs

Two consecutive XCOM reaction shots in a landed Small Scout battle each
pulled the view down to the lip of the north ramp. The soldiers went to
the very top of the picture. The view widened again before each shot.
The next alien turn included several switches between visible enemies
without the same dive.

The two courses of stone on tiles (19–20, 57), the drums, the twin work
light and the striped posts locate the squad on the Z 640.5 bench. At
the second dip, fitting those landmarks to the overhead view before
the move and the nearest post and drums at its lowest point gives
approximate camera heights of 1,790 and 860. That is a drop of almost
five storeys in about a third of a second. It still leaves about one
storey above the bench. These are estimates from the picture using the
[usual pitch and field of view](../made-shells-camera.md). Neither the
game's live coordinates nor the exact map revision were available for
that battle.

## Controlled battle

Used the [hidden lab procedure](../../tools/skills/game-test/SKILL.md)
on the lit Workshop 1.0.1 landed build, project revision 7, with the
north landing only and the default LWR squad. The local package has
no active camera blocking volumes. The squad started on the Z 832.5
rim. Read `XComCamera.CurrentPOV`, `AimEndPOV`, `m_kCurrentView`,
`XCom3DCursor.m_fLogicalCameraFloorHeight` and the controller's
`m_kActiveUnit` together.

- An ordinary `EndTurn` without contact kept the logical floor at 768.
  At 57.63 and 60.20 seconds the camera was at Z 1,709 and an active
  soldier was still set.
- Dropped a Sectoid near (−8017, 4751) and used `Mutate LWROWAll`.
  A dark frame early in the turn preceded the reaction by several
  seconds and has no matching height sample. After the shot the
  logical floor was zero, with the camera already back at Z 1,777.
- Repeated at the same position with reduced time dilation for sampling.
  The shooter and Sectoid were both on the rim. The controller had no
  active soldier by 206.69 seconds. The logical floor was still 768
  at 229.73. The reaction stopped the Sectoid at 231.49. At 232.36 the
  logical floor was zero while the unit view remained at Z 1,668.
  At 235.02 the game chose third-person aim with a destination at Z 958.
  The shot was unobstructed. Restored the original time dilation.

## Interpretation

In mouse mode the overhead `XGCameraView_Aiming.GetLookAt` can use the
logical floor for its target height. At the normal pitch and an aiming
distance of 1,000, a floor of zero would put the camera destination at
about Z 619, below the two upper benches. The camera can reverse before
it gets there. `XGCameraView_Midpoint` instead uses the shooter and
target heights and pulls back to frame the shot.

The live check establishes that the logical floor can fall to zero
during a reaction. Its third-person view uses a different calculation.
A decisive comparison would record the overhead aiming and midpoint
views across the north ramp and repeat on low ground. The evidence
does not establish a hole in the terrain or a fault specific to this map.
