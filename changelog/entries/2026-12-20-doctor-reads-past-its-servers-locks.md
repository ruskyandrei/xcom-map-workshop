### `mapmaker doctor` reads a file its workspace's server locks past the lock

Fixes KB-205 (F-983), which comes out of the known bug register. On Windows, with the workspace's own test server
running, `mapmaker doctor` answered FAILED and named `<workspace>\.mapmaker\builds\.work\build-queue.lock`
unreadable, pointing at the sandbox. The server holds that file with a byte lock (`publication.FileLock`, the first
byte), so another handle's read of that byte fails with errno 13 and no `winerror`, though the file opens.

Now a file that opens but whose first byte is refused that way is read again past the locked byte
([workspace_doctor.py](../../tools/mapmaking/workspace_doctor.py) `read_past_lock`, past
[publication.py](../../tools/viewer/publication.py)'s `LOCK_BYTES`, the count `FileLock` locks). Where that reads,
the file is only locked by another handle, as the server's build queue, publication and store locks are, and it is
not named. Nothing is told from a file's name, so a lock file of any name the editor adds later is read the same way.
A file this session may not open still fails at its opening. One no byte of which reads (refused again past the lock,
or refused another way) is still named unreadable. On other systems `FileLock` takes an advisory `flock`, which a read
passes, so the doctor read those locks already.

Checked: [test_workspace_doctor.py](../../tools/mapmaking/tests/test_workspace_doctor.py)
`test_the_build_queue_lock_its_own_server_holds_is_not_unreadable`, its mark taken off, failed on its assertion
before the fix. It runs on Windows only and covers three locks: the build queue's, a variant's publication lock and
the store's. Each is held in this process, and the build queue's in another process too, as the server holds it.
`test_a_file_no_byte_of_which_reads_is_still_named` holds the other way: a file refused past the lock, or by an I/O
error.

Agent use: the same command, `mapmaker doctor` (or `--json`), now answers ok with the workspace's server running,
so an agent no longer reads a sandbox problem into its own server's lock. Its help and the skill's words ("Run
`mapmaker doctor` first") are unchanged; they named no workaround.
