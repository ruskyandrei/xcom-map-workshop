### The break presets EXP-201 played are offered: sparks, glass and splinters; dust's and metal's trial make-up gone

A model that breaks can now show sparks, glass or splinters as it breaks, as the third game run of models that break
showed them, and Rubble stays as it was played.

- **Offered.** [break_presets.py](../../tools/bake/break_presets.py)'s `OFFERED` gives `sparks` (orange spark streaks and
  dark chunks in the blast's frame, F-739), `glass` (its shards seen and its sound heard, F-763) and `splinters` (its
  planks seen, its sound action run) as played, beside dust (shown as Rubble), metal and fire. The splinters' wave was
  not caught in five listens: the finding keeps it as not heard (F-763, F-724). The small blast waits for the page to
  draw its true reach. The table's `VERSION` is 4, so a build compiled under the old one is stale.
- **Rubble stays as EXP-198 played it.** EXP-201's make-up of dust as its reference prop's (the whole height, the
  impact definition: many chunks, burning sparks, small fires, two small puffs, no cloud) was not taken (F-762), and
  nothing else used it: the trial-only `rebuilt` make-up of dust and metal is gone, with `make_up`'s and `expand`'s
  argument for it, `rebuilt()`, the request's `rebuilt` field ([model_breaks.py](../../tools/bake/model_breaks.py)
  refuses it now) and its mention in the compiler ([model_breaking.py](../../tools/editor/model_breaking.py)).
- **The page** lists what the table offers through its preset rows with no change of its own: the Breaking section's
  Effect list now holds Rubble, Metal, Splinters, Glass, Sparks and Fire.
- **For agents.** `mapmaker asset set --help` lists the six effects as offered and the small blast as not offered yet
  (`asset_break_commands.preset_words`); `mapmaker asset set <id> --effect sparks` stores and builds it, and `mapmaker
  asset check <id>` and the compile say `break-preset-waits` for none of them. `mapmaker asset show <id>` gives each
  preset's state in `data.breakPresets`. The skill's [models page](../../tools/mapmaking/skill/references/models.md)
  says the same; contracts section 26.7 is brought up to date.
- **Findings** F-724, F-732, F-733, F-762 and F-763 say what is offered now and what stays open (the splinters' wave,
  a dust cloud).

Checked with the bake suite's `test_model_breaks` (what is offered, sparks, splinters and glass made as their reference
props', dust and metal as played, held to URB_Bar's props with the impact definitions dust's and metal's props name; a
request with `rebuilt` refused; the glass built and read back), the editor suite's `test_compiler_model_breaks` (the
six effects built with their assets, a preset taken back still left out with a note, dust built as played whatever a
trial names), the viewer suite's `test_asset_break_page` and `test_asset_breaks` (the rows offered, the words), and the
mapmaking suite's `test_breaking_models` (the help's lists, `--effect sparks` built without a note) and
`test_skill_texts`.
