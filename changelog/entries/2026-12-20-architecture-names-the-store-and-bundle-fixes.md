### ARCHITECTURE.md names the store's and the bundle import's new parts

[ARCHITECTURE.md](../../ARCHITECTURE.md)'s rows for the user's assets on disk and for passing them on now say that a
journal is settled by the next hold of the store's lock (KB-177's fix), and name `asset_exchange`'s `seen_of` and
`uses_of`, what its `plan` judges (KB-164, KB-165, KB-178, KB-180) and the three new test files. No tool changed in
this entry.

Checked with the repo suite.

Agent use: none changes.
