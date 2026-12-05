### The ladder climb read from the exe: the parapet get-off and the up or down test

Stage L0 of the invisible ladder plan, its native part: a new section of
[ladder-links.md](../../research/native/ladder-links.md), "The climb itself: DoClimbOverCheck and the start
height". Read statically from the exe and the decompiled scripts, and the root motion of the climb's animations from
the cooked packages:
- `DoClimbOverCheck` is one level line 32 over the top floor against the world's geometry (ladders passed over),
  from the foot point toward the top going up and from the top point back going down. A hit picks the get-off over a
  parapet, which rises as high as the plain one and drops a storey: a climb of n storeys lands with n - 3 loops, or
  n - 2 over a parapet. URB_Bar's ladder fits it exactly.
- The climb takes a unit for going up when its start, the ladder's place + 40, is under the ladder's middle: a
  ladder 80 high or less is climbed as if going down.
- Nothing else of the ladder is read but its place, facing, height, loops and type; mechtoids take a ladder link only
  of the alien lift.

The Build's rules took both the same day (the compiler stage's entry). No tool changed with this entry.
