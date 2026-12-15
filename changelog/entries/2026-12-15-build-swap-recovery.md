### Keep the build failure wording and check an interrupted rollback

Restored the existing error phrase in [publication](../../tools/viewer/publication.py) along with the
finished package location. The [editor suite](../../tools/editor/tests/test_build.py) caught the wording
change. A [new test](../../tools/viewer/tests/test_publication.py) blocks both installation and rollback,
then recovers the old package and verifies the new one independently. Checked editor, publication
and repo. No discovery change for agents. The same build failure and path remain in the log.
