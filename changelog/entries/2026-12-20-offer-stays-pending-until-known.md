### An offer whose outcome is not known stays under way until recover settles it (KB-183)

An offer to the user's library whose answer was lost was read back before anything was sent again; when that read
failed too, the error escaped as one met before the offer was sent, so `mapmaker asset import <id> --editor ... --apply`
said "the offer was not written ... Nothing was written to the user's library" and closed the transfer, though the
editor had written the model. Every failure after the offer's request is sent now ends as an outcome not known: the
read back after a lost answer, the question whether its upload still waits (`unknown-outcome`), and the read after an
answer that came (`not-read-back`, which before ended as a bare `no-answer`). The transfer stays under way (phase
`sent`), the answer says the outcome is not known and names `mapmaker asset recover <id> --editor`, a later offer of
it stops as `pending`, and recover settles it from what the user's library holds. A saved look's offer, which keeps no
transfer, says the same and names a fresh preview, which finds the look written as the same.
[asset_transfers.py](../../tools/mapmaking/asset_transfers.py) (`send_offer`, `carry_out_offer`, `carry_out_look`).
Finding F-920 in the [register](../../research/findings-register.md).

- **Checked:** the `mapmaking` suite `-k test_offer_fidelity` (new: an offer written, its answer lost and its read back
  lost or refused, kept as `sent`, refused as `pending`, then settled by recover with its link and `done` record; one
  answered and not read back; a look's offer the same). Before the fix the first said nothing was written and closed
  the transfer, the second and third ended as `no-answer`. `-k transfers` and `-k recover` passed.
- **For agents:** the same commands, `mapmaker asset import <id> --editor --proposal <reference> --apply` and
  `mapmaker asset recover <id> --editor [--apply]`; the skill's
  [models.md](../../tools/mapmaking/skill/references/models.md) names both codes, and
  [the contracts](../../research/editor-contracts.md) (section 27c) say what keeps a transfer.
