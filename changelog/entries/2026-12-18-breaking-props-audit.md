### How the game's own props break, read over the install for models that break

The first part of stage B0 of the asset library plan (models that break): a research tool reads what every
destructible prop of the maps a project can be made on saves to break, and the findings say what a breaking model is
to be built as.

- **The audit.** [audit_breaking.py](../../tools/upk/audit_breaking.py) (a research tool, not shipped) reads, for
  every `XComDestructibleActor` of the 152 maps, its damaged and destroyed events (each action's saved properties and
  their commonest values, the events' `Time` and `Turns`), its destroyed look, the mesh swap's settings and the
  component's destroyed record (its lightmap, shadow maps, lights), its toughness, the actor's and component's saved
  properties, the wreck's height against the whole, `AffectedChildren`, and the props that blast grouped by
  archetype; the effects and sounds the events play by path, whether each map holds them or imports them, whether
  they are in Startup.upk, a group a user would call them by, and with `--closures` what bringing each into another
  map adds (transplant.closure).
- **What it found** ([the counts](../../research/evidence/asset-library-b0-breaking-props-2026-12-18.md), the JSON beside
  them; findings F-610 to F-615): a destroyed prop hides (22,175) or swaps to a wreck (18,822), on events whose `Time`
  is always 0; toughness is always a shared object; no prop saves `bDestroysSurroundingArea`; 3,482 props have no
  archetype; the destroyed record lists the whole's lights and holds its own lightmap, except on 330, 310 of them the
  UFO maps' alien cover, lit wholes whose wrecks have no lightmap; nothing breaks as one by its components, and 3,312
  props link others through `AffectedChildren`; the 46 effects and 44 sounds are cooked into each map that uses them,
  none always loaded; a car burns and then explodes by its events alone (a damage over time of 1000 a turn later),
  as 17 cars with no archetype do.
- **Checked:** the audit run over the install (24 s with six workers, 90 closures);
  [test_audit_breaking.py](../../tools/upk/tests/test_audit_breaking.py) holds its groups and value texts.
- **Agent use:** nothing an agent uses changed: the audit is a research tool, and what it found shapes the Build's
  writer for breaking models (the next part of B0) and the presets of stage B1.
