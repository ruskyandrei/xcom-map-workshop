# Kismet links: how the game runs an output link, and what a cut link does

10 December 2026. The patch levels plan's item A4 (the plan is private). The editor will switch off one step of a
streamed level's Kismet script by editing the level's package: re-point one element of an op's
`OutputLinks[n].Links[m]` (`LinkedOp`, `InputLinkIdx`) to another op, or, where the step ends its branch, cut that
element. Asked: which of three encodings of a cut the game handles safely at run time (the element taken out of
`Links`; the element kept with `LinkedOp` None; the output's `bDisabled` set), what an out-of-range `InputLinkIdx`
does, and whether the engine's native ops that patch levels use dereference a target that is None.

Read-only, nothing run in the game:
- the exe copy (`<lab>\re\XComEW-copy.exe`, engine build 8916, packages version 845), disassembled with
  [dis.sh](../../tools/re/dis.sh) and [dfn.sh](../../tools/re/dfn.sh); classes and virtual tables found with
  [findcls.py](../../tools/re/findcls.py), [gpsc.py](../../tools/re/gpsc.py), [vt.py](../../tools/re/vt.py) and
  [refs.py](../../tools/re/refs.py); script natives from `<lab>\re\natives.tsv` (the method is
  [native-code-notes.md](../native-code-notes.md)'s);
- the UDK's script (`<udk>\Development\Src\Engine\Classes\SequenceOp.uc` and the `SeqAct_*.uc` beside it): the
  structs' members in order and their inline C++ (`cpptext`), and `<udk>\Development\Src\XComUDK\classes` for
  `SeqAct_ForLoop`;
- the install's 90 `patch_*.upk` packages (`<install>\XEW\XComGame\CookedPCConsole`), read with
  [package.py](../../tools/viewer/package.py) for the classes they use and the script classes they carry.

The disassembly dumps are kept in the plan's private folder. Addresses are virtual addresses in the exe copy.

## 1. The answer

| Cut | Verdict | Evidence |
| --- | --- | --- |
| 1. The element taken out of `Links` (one fewer, or an empty array) | **safe** | `USequence::ExecuteActiveOps` reads `Links.Num()` (`0xABF601`) and skips the output when it is not above 0 (`test eax,eax` / `jle 0xABF8B3` at `0xABF606`); the element loop re-reads the count each turn (`0xABF8A7`) |
| 2. The element kept, `LinkedOp` None (object 0) | **safe** | each element's `LinkedOp` is tested before anything else (`cmp dword ptr [eax+esi*8],0` / `je 0xABF8A3` at `0xABF642`): a None link is passed over; its `InputLinkIdx` is never read |
| 3. The output's `bDisabled` (`SeqOpOutputLink`, bit 1 of the flags word) | **not a safe cut** | the impulse walk tests only `bHasImpulse` (`test byte ptr [eax+ecx*8+18h],1` at `0xABF5ED`). `bDisabled` is read where an impulse is set (`USequenceOp::ActivateOutputLink` `0xD3D077`, the automatic outputs `0x4BBF7E`, events `0xE31E13`), but four engine ops that patch levels use set their output's impulse directly (`SeqAct_AddInt` `0xDAA60C`, and three more, section 3), and it switches off every link of that output, not one |

**`InputLinkIdx` out of range** (on a link that is not None) is not passed over: it fails the engine's array index
check (`0xABF6B9` to `0xABF6E3`), which calls the assertion handler (`0x5B0540`, section 2): a fatal error.
An index of 0 into an op with no input links passes that check and reads through the empty array's pointer
(`0xABF6FA`): a crash. A link the editor re-points must name a sequence op of the same sequence with
`InputLinkIdx` below its `InputLinks` count.

**None targets in the native ops**: none of the six dereferences a None target (section 6). `SeqAct_SetLocation`
does nothing (`0xB47971`), `SeqAct_ChangeCollision` (the action's common code) skips the target (`0x427731`),
`SeqAct_AccessObjectList` copies the pointer without reading through it, `SeqAct_Log` skips it or writes `???`,
`SeqAct_AddInt` reads no object, and `SeqAct_ForLoop` is not native in this game (an UnrealScript class carried in
each patch package) and reads no object.

**Recommendation for a step that ends its branch: encoding 2**, the element's `LinkedOp` written None in place
(4 bytes; `InputLinkIdx` may stay). The engine treats it exactly as a missing element (the walk above, and
`HasLinkedOps` counts only links that are not None, `0x79D6CE`), and nothing is resized. Encoding 1 is as safe and
is the form a link broken in the UE3 editor takes (the editor's behaviour, not read here), at the cost of re-sizing
the array and its tags. Encoding 3 is not recommended.

## 2. The structures, as the code uses them

The members' order matches the UDK's `SequenceOp.uc`, with its editor-only members kept in this build.

| What | Where | Layout |
| --- | --- | --- |
| op's `InputLinks` | op `+0x98` data, `+0x9C` count | elements of `0x30`: `bHasImpulse` `+0x0C` bit 0, `QueuedActivations` `+0x10`, `bDisabled` `+0x14` bit 0, `bDisabledPIE` `+0x14` bit 1, `ActivateDelay` `+0x24` |
| op's `OutputLinks` | op `+0xA4` data, `+0xA8` count | elements of `0x38`: `Links` `+0x00` (data, count `+0x04`), `LinkDesc` `+0x0C`, flags `+0x18` (bit 0 `bHasImpulse`, bit 1 `bDisabled`, bit 2 `bDisabledPIE`), `LinkedOp` `+0x1C`, `ActivateDelay` `+0x20` |
| a `Links` element (`SeqOpOutputInputLink`) | | 8 bytes: `LinkedOp` `+0`, `InputLinkIdx` `+4` |
| op's `VariableLinks` | op `+0xB0` data, `+0xB4` count | elements of `0x48` |
| op flags | op `+0x90` | `0x4` `bActive` (set before `Activated`, `0xABF3D4`), `0x10` taken to be `bAutoActivateOutputLinks` (`0x4BBF23`) |

- `bDisabledPIE` counts only with the global at `0x1C51D78` set; the UDK's inline code names that test `GIsEditor`,
  so in the game it is taken to be off (inference from the UDK, not read further).
- **This build keeps the array index check.** `TArray`'s `operator()` tests
  `i>=0 && (i<ArrayNum||(i==0 && ArrayNum==0))` (the expression string at `0x186C138`, file `Array.h`) and on
  failure calls `0x5B0540`, which formats `Assertion failed: %s [File:%s] [Line: %i]` (`0x18944D0`) and hands it to
  the error device at `0x1C49D1C` (`0x5B0656`): UE3's `appFailAssert` and `GError`, which end the game. The error
  device itself was not followed. Note the check lets index 0 of an empty array through.

## 3. Where an output gets its impulse, and where `bDisabled` is read

| Path | Address | `bDisabled` |
| --- | --- | --- |
| `USequenceOp::ActivateOutputLink(int)`, the script native (exec `0x88FDE0`) and the C++ one | `0xD3D020` | read: an index out of range returns false (`0xD3D028` to `0xD3D032`); `test al,2` / `jne` returns false (`0xD3D077`); `test al,4` with `0x1C51D78` returns false; else `or eax,1` (`0xD3D088`) |
| the automatic outputs after an op ends (`USequenceOp::DeActivated`, virtual slot `0x18C`, shared by the ops read here but `SeqAct_AccessObjectList` and `SeqAct_MultiLevelStreaming`) | `0x4BBF20` | read (`0x4BBF7E`), every output, only when the op's flag `0x10` is set |
| an event's outputs (`USequenceEvent::ActivateEvent`, slot `0x1AC` of the event's table `0x197DA80`) | `0xE31AE0` | read, for the outputs asked for (`0xE31E13`) or all of them (`0xE31E89`) |
| `SeqAct_AccessObjectList`'s own `DeActivated` | `0xF4A4C0` | read (`0xF4A517`), every output |
| `SeqAct_MultiLevelStreaming`'s own `DeActivated`; XComGame's `SeqAct_XComWaitCondition.UpdateOp` (`SeqAct_WaitForBattleRunning`'s parent) | `0xCC16E0`; `0xD35160` | read (`0xCC1747`; `0xD351C6`, `0xD3528B`) |
| `SeqAct_AddInt.Activated` | `0xDAA5C0` | **not read**: `or dword ptr [eax+18h],1` on output 0 (`0xDAA60C`); the UDK's `cpptext` writes `OutputLinks(0).bHasImpulse = TRUE` too |
| `SeqAct_AddFloat.Activated` | `0x7688B0` | **not read** (`0x7688F9`) |
| `SeqAct_GetVectorComponents.Activated` | `0xB87E20` | **not read** (`0xB87E75`) |
| `SeqAct_SetVectorComponents.Activated` | `0xA1D220` | **not read** (`0xA1D275`) |

- All four of the last rows are used by patch levels (section 7). A scan of the code finds about twenty more places
  that set bit 0 of an output's flags with no `bDisabled` test near them; they were not named one by one.
- UnrealScript can write `OutputLinks[n].bHasImpulse = true` itself, past `bDisabled`. Several XComGame actions do
  (for example `SeqAct_ActivateNarrative`, `SeqAct_DisplayUIMessageBox`, `SeqAct_GetTargetUnit` in the decompiled
  scripts, `<lab>\reference\XComGame-decompiled`). The script classes the patch packages carry (`XComUDK.*`,
  `XComMapCleaner.*`, their source text cooked in as `ScriptText`) write none; they call `ActivateOutputLink`.
- `ActivateOutputLink` returns false for a disabled output (`0xD3D098`); a script that tests the result would act on
  it.

So `bDisabled` works as a cut only behind ops that go through those tests, and it cuts every element of that output.

## 4. How an impulse reaches the next op: `USequence::ExecuteActiveOps` (`0xABF030`)

Called only by `USequence::UpdateOp` (`0xD8B980`, slot `0x184` of the sequence's table `0x196DC18`) when the
sequence is enabled (`+0x118` bit 0, `0xD8BA70`), with no step limit (`push 0`, `0xD8BA95`). In order:

1. **Delayed activations** (the sequence's list at `+0x10C`, `+0x110`; 16-byte entries: activator, op, input index,
   time left). When an entry's time runs out: the input index is checked against the op's `InputLinks` with the
   assertion only (`0xABF0DE` to `0xABF108`); the input's `bDisabled` skips it (`test cl,1` at `0xABF11F`); else the
   input gets its impulse (a second one counts in `QueuedActivations`, `0xABF142`), the op's `OnReceivedImpulse`
   runs (slot `0x194`, `0xABF162`) and the op is queued (`QueueSequenceOp`, the sequence's slot `0x1A8`, `0xABF229`).
2. **The active ops**, taken one at a time from `ActiveSequenceOps` (`+0xE8`, `+0xEC`), at most 1000 per call
   (`cmp eax,3E8h`, `0xABF31E`). A newly active op gets `bActive`, `Activated` (slot `0x188`) and its script event;
   then `UpdateOp` (slot `0x184`); a finished op gets `DeActivated` (slot `0x18C`, which sets the automatic outputs'
   impulses, section 3).
3. **Its outputs** (`0xABF593` to `0xABF8C6`), for each output link:
   - `test byte ptr [eax+ecx*8+18h],1` (`0xABF5ED`): no impulse, next output. `bDisabled` is not looked at here;
   - `mov eax,dword ptr [edx+4]` / `test eax,eax` / `jle 0xABF8B3` (`0xABF601` to `0xABF608`): an output with no
     elements does nothing;
   - for each element: `cmp dword ptr [eax+esi*8],0` / `je 0xABF8A3` (`0xABF642`): a None `LinkedOp` is passed over;
   - else `InputLinkIdx` (`0xABF6B0`) is checked against the linked op's `InputLinks` count (`+0x9C`) with the
     assertion only (`0xABF6B9` to `0xABF6E3`), and the delay is the input's `ActivateDelay` plus the output's
     (`0xABF6FA`, `0xABF700`): above 0, the element goes to `QueueDelayedSequenceOp` (`0x6D45C0`, slot `0x1AC`,
     called at `0xABF8A1`, which copies the element's `LinkedOp` and `InputLinkIdx` into the delayed list); else it
     goes on a local list (`0xABF75E` to `0xABF84E`).
4. **Its inputs**: a queued second activation re-queues the op; otherwise `bHasImpulse` is cleared (`0xABF8CC` to
   `0xABFA1B`).
5. **Every output impulse of the op is cleared** (`and dword ptr [eax+ecx*8+18h],0FFFFFFFEh`, `0xABFA71`).
6. **The local list**, from its last entry: the index assertion again (`0xABFB06` to `0xABFB30`), the input's
   `bDisabled` (`test cl,1` at `0xABFB47`) and `bDisabledPIE` (`0xABFB50`), the impulse, `OnReceivedImpulse`
   (`0xABFB85`), and `QueueSequenceOp(op, push on top)` (`0xABFB96`) on **this** sequence.

The delayed list and the local list only ever receive elements that passed the None test of step 3, so neither
tests `LinkedOp` again. Other readers of `Links`:
- `ForceActivateOutput` (script native, body `0xF7F170`) passes a None element over (`0xF7F20F`) and checks the
  index with the assertion only (`0xF7F284` to `0xF7F2AE`);
- `HasLinkedOps` (script native, body `0x79D630`) counts an element only when its `LinkedOp` is not None
  (`0x79D6CE`);
- slot `0x178` (`0x85BAB0`, taken to be the editor's `ConvertObjectInternal`) only compares `LinkedOp` pointers.

## 5. The three cuts, and a re-pointed link

1. **The element taken out.** Step 3 reads the count first and loops to it; an empty `Links` array is the same as an
   output nobody wired. Safe. Its cost is in the package: the array's count, the struct property's size and the
   tags around it change.
2. **`LinkedOp` None.** Step 3 tests it before reading anything else of the element, so `InputLinkIdx` can hold any
   value. Safe, and a fixed-size edit. The editor's own readers must take such an element as absent, as the game
   does.
3. **`bDisabled` on the output.** The walk ignores it; it only stops the paths of section 3 that read it from
   setting the impulse. Behind `SeqAct_AddInt`, `SeqAct_AddFloat`, `SeqAct_GetVectorComponents` or
   `SeqAct_SetVectorComponents` (output 0), or behind an UnrealScript action that writes `bHasImpulse`, the output
   still fires. It also stops every element of that output, so a branch that shares the output with the step is cut
   too. Not safe as a general cut.

The **input** side has a flag too: an input link's `bDisabled` (bit 0 of `+0x14`) is read in both places that
activate an op from a link (`0xABF11F`, `0xABFB47`), but not by `ForceActivateInput` (body `0xCF8E50`), and it
stops every link into that input. Not one of the asked encodings; noted only.

**A re-pointed element** (`LinkedOp` and `InputLinkIdx` written in place) is safe when:
- `LinkedOp` is a sequence op: the walk reads `+0x98` and `+0x9C` of whatever it names, with no class test;
- `InputLinkIdx` is at least 0 and below that op's `InputLinks` count: above it, the assertion ends the game; 0 into
  an op with no input links reads through the empty array (`0xABF6FA`);
- the op is in the same sequence: the walk queues it on the sequence that is running (step 6), whichever sequence
  owns it.

## 6. A None target in the native ops of patch levels

Before `Activated` the op's variables are copied into its properties (slot `0x180`, `0xAD7F60`: a None variable is
passed over, `0xAD8048`; an object variable's copy, `SeqVar_Object`'s slot `0x188` at `0xA6C650`, passes a None
value over, `0xA6C819` and `0xA6C8A1`). Then:

| Op (virtual table) | `Activated` | What it does with a None target |
| --- | --- | --- |
| `SeqAct_SetLocation` (`0x197A450`) | `0xB47920` | `Target` (`+0x10C`) goes through `Cast<AActor>` (`0x5BE7A0`, which returns 0 for 0: `test esi,esi` at `0x5BE7A5`); `cmp eax,ebx` / `je 0xB47AD5` (`0xB4796F`) jumps to the end: no move, no read |
| `SeqAct_ChangeCollision` (`0x19745C0`) | `0x427560`, the common `USequenceAction::Activated` (table `0x1959940`) | for each of `Targets` (`+0xE4`, `+0xE8`): `cmp esi,ebx` / `je 0x427A16` (`0x427731`) skips a None one; a pending-kill one is skipped too (slot `0x38`, `0x427744`); only then is the handler looked up (`0x7388A0`) and called (the script's `Actor.OnChangeCollision`). The controller and pawn fallbacks test their pointers (`0x427853`, `0x427874`) |
| `SeqAct_AccessObjectList` (`0x1978EC8`) | `0x49EE90` | no variable links, a list variable that is not a `SeqVar_ObjectList` (cast `0xB760A0`) or an empty list: `OutputObject` (`+0xF0`) is set None (`0x49EE9C`, `0x49EF1C`); otherwise the chosen entry is copied as a pointer (`0x49F001` to `0x49F00B`, `0x49F0C3` to `0x49F0CE`), never read through; an `At Index` out of range gives None (`0x49F0D6`) |
| `SeqAct_Log` (`0x19775F0`) | `0x94FB20` | a None variable is skipped (`0x94FCBB`); an object variable prints through `SeqVar_Object`'s `GetValueStr` (`0xFF7EF0`), which writes `???` when `ObjValue` (`+0x98`) is None (`test ecx,ecx` at `0xFF7F21`, the string at `0x1970BF4`); a None target is skipped (`0x9500D2`) and a target that is not an actor too (`0x950105` to `0x95011F`) |
| `SeqAct_AddInt` (`0x1979218`) | `0xDAA5C0` | reads two ints, no object |
| `SeqAct_ForLoop` | UnrealScript | no native class in the exe (no class registration, not even its name as a string). Each patch package that uses it carries `XComUDK.SeqAct_ForLoop` as an export, with its `Activated` and its source text; the text is the XComUDK source's line for line up to its default properties (which the cook leaves out), and the bytecode's five calls go to the imported `Engine.SequenceOp.ActivateOutputLink`. It reads only ints |

One limit not about targets: `SeqAct_AccessObjectList` reads the first variable of its first variable link without
checking that there is one (`0x49EED7` to `0x49EEFF`: the count is only asserted, and 0 passes); with that link
present and empty it reads through a null pointer. Patch edits must never empty that variable link.

**An actor whose slot in the level's actor list is emptied** (the export kept,
[native_copy.empty_slots](../../tools/bake/native_copy.py)): whether a script reference to it loads as None or as
an object outside the level was not read. [EXP-132](../experiments/EXP-132-kb39-cover-blocks.md)'s two
`Accessed None` warnings (`SeqAct_AddDestructibleActorEvent`, an UnrealScript action, F-265) say the script saw None
there. If such a reference were ever an object, `SeqAct_SetLocation` would move it (`0xECA1C0`, `0xA5D730`, taken
to be the actor's location and rotation setters, not followed), `SeqAct_ChangeCollision` would call its script
handler on it and `SeqAct_Log` would print its name.

## 7. Which ops patch levels use

Of the classes in the install's 90 `patch_*.upk`, by the number of objects (the Kismet ones): `SeqVar_Object` 404,
`SeqVar_Int` 388, `SeqAct_ForLoop` 251, `SeqAct_AccessObjectList` 240, `SeqVar_ObjectList` 240,
`SeqAct_GetActorByName` 185, `SeqAct_AddDestructibleActorEvent` 149, `SeqAct_SetScale3D` 131,
`SeqAct_GetAllActors` 125, `SeqAct_RemoveActor` 111, `SeqAct_GetActorsByFilter` 110, `Sequence` 88,
`SeqEvent_LevelLoaded` 80, then fewer. The engine's native ones among them: `SeqAct_AccessObjectList`,
`SeqAct_AddInt` (25), `SeqAct_Log` (21), `SeqAct_SetLocation` (17), `SeqAct_AddFloat` (10),
`SeqAct_GetLocationAndRotation` (10), `SeqAct_GetVectorComponents` (10), `SeqAct_SetVectorComponents` (10),
`SeqAct_ChangeCollision` (5), `SeqCond_CompareBool` (3, its outputs set through the `bDisabled` test, `0xA5CC20`),
`SeqAct_CommitMapChange`, `SeqAct_MultiLevelStreaming`, and the events (`SeqEvent_LevelLoaded`,
`SeqEvent_RemoteEvent`), whose outputs go through `ActivateEvent` or `DeActivated`. The other actions are
UnrealScript: carried in the packages (`XComUDK`, `XComMapCleaner`), or the game's own (`XComGame.SeqAct_RemoveActor`
111, which tests its target for None in its script; `XComGame.SeqAct_WaitForBattleRunning` 4, a native wait whose
outputs go through the `bDisabled` test, section 3).

## 8. Not read

1. What the error device does after the assertion (UE3's `GError` ends the game; not followed here).
2. Load-time code for links: the struct's native serializer, `PostLoad`, and slot `0x154` (`0xD69B10`), which
   builds a fresh op of the class and copies its link arrays (taken to be the editor's `UpdateObject`, run when an
   object's version is behind its class's; a link edit changes no version). Nothing seen removes or follows links at
   load, but this was not traced end to end.
3. XCOM's checkpoint save and load of Kismet (`UCheckpoint.LoadKismetData`, exec `0xB174E0`, then `0xA8ADD0`) was
   not followed into the sequence objects.
4. The roughly twenty other direct writes of an output's impulse (section 3) were not tied to their classes.
5. How `USequenceAction` fills `Targets` from its variables, beyond the None test of section 6.
6. Played: nothing. A cut written as encoding 2 or 1 and a re-pointed link want one look in the game (the plan's
   run), with the log read for `Assertion failed` and `Accessed None`.
