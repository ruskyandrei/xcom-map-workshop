### Centralise ordered editor routes by HTTP method

[The handler](../../tools/viewer/viewer.py) now keeps five ordered lists in one place.
GET and HEAD retain their separate early replies and static fallbacks. DELETE visits prefabs
before the manager, so one common filtered order would change behaviour.
[Dispatch tests](../../tools/viewer/tests/test_server_guard.py) passed before and after the change,
including every stop point, fallback, query strings, bytes, HEAD, conditional requests and logging.
All 48 handler positions matched the original lists. The guard, setup, publication and installed
client checks passed. Agent routes, permissions and help stay the same.
