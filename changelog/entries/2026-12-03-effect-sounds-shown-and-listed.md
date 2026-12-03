### The sounds effects play: shown, played and listed under Sounds

A report asked where the fire sounds are: the editor showed fires with their particles and glow but offered no fire
sound. The game plays a fire's crackle from its particle system: XComGame's `XComParticleModuleEvent_PlaySound`, which
an event generator's event sends to the game, plays its cue where the effect is (`SoundParticleObjects.FireSmallCue`,
`FireMedCue`, `FireLargeCue`: loops of `SoundAmbience.FireBarn`, `FireBush`, `FireTree`; the birds' calls the same
way). No base map places a fire as an ambient sound, so the Add panel's Sounds had none, and nothing said which
effects carry a sound. Now:

- Each particle system's record says what it plays (`sounds`: the cue, its waves, whether it loops, its reach from its
  attenuation node, the `MaxConcurrentPlayCount` the cue saves), and the waves are described as a sound's are, so the
  map's wave endpoint and the library's play them. [effects_metadata.py](../../tools/viewer/effects_metadata.py)
  `particle_sounds`; export 53, effects metadata 3 ([export.py](../../tools/viewer/export.py)); the contract in
  [editor-contracts.md](../../research/editor-contracts.md).
- The library's effect entries carry them (`sounds`, `soundKind`), with a Fire sound kind first and the birds' and the
  splashes' words under Nature and weather. [effects_library.py](../../tools/viewer/effects_library.py)
  `effect_sounds`, `sound_kind`; [library.py](../../tools/viewer/library.py) (library index 11: the Add panel asks
  for the scan again).
- The Add panel lists an effect that plays a sound under Sounds and its sound kind as well (Sounds: Fire lists the
  fires that crackle), and counts it there; its row has a **Sound** tag, its cue first on its last line and what the
  game does in its tooltip, and the filter finds it by "sound" and its cue.
  [piece_categories.js](../../tools/viewer/web/piece_categories.js), [library.js](../../tools/viewer/web/library.js).
- A picked effect that plays a sound has a **Sound** section, laid out as a sound's Wave preview: each wave with its
  Play button, and a line on what the game does ("In the game its particles play FireSmallCue, a loop of FireBarn,
  where it is: heard at full volume within 100 units, fading out by 1,000. The game plays at most two of these at
  once."). [effects_wiring.js](../../tools/viewer/web/effects_wiring.js),
  [effects_rules.js](../../tools/viewer/web/effects_rules.js) `particleSoundLine`,
  [style.css](../../tools/viewer/web/style.css).
- The guide's effects sections say it ([guide.html](../../tools/release/guide/guide.html)).

Checked: [test_effects_metadata.py](../../tools/viewer/tests/test_effects_metadata.py) (CLrgScout_ForestTrench's
Emitter_100, P_Fire_Mid_No_Chunks: FireSmallCue looping FireBarn, 100 to 1,000, at most two, its wave playable;
P_Fire_Big's FireMedCue to 2,000; a glow and smoulders silent),
[test_effects_library.py](../../tools/viewer/tests/test_effects_library.py) (the kinds, an entry's sounds, the page's
list of sound kinds the same as the module's), [piece_categories_test.mjs](../../tools/viewer/tests/piece_categories_test.mjs)
and [effects_rules_test.mjs](../../tools/viewer/tests/effects_rules_test.mjs). In the editor on a test server, with
CLrgScout_ForestTrench prepared again at export 53 and the library scanned again: Emitter_100's Sound section played
FireBarn (12.5 s) and a glow showed none; Sounds: Fire listed 288 of the 419 fire entries, each with its Sound tag and
cue, Nature and weather 83 (its 11 sounds and the birds' and splashes' effects); the filter "fire sound" found 290.
Node, viewer, editor and repo suites; the bake suite's effect, sound and transplant tests.

Known gaps: whether a copied fire crackles in the game was not listened for (a hidden run hears nothing; EXP-69's
copies burned, its report said nothing of their sound). The view draws no reach for an effect's sound, and the
Effects view's Sounds tick does not take effects that play one.
