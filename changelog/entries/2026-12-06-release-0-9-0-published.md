### Release 0.9.0 published

- Main pushed (`578a463a`, the release commit), then the release created on it:
  <https://github.com/ruskyandrei/xcom-map-workshop/releases/tag/v0.9.0>, marked latest.
- Checked: both files' sizes and SHA-256 digests on GitHub equal the local ones (75,075,657 and 114,834,739 bytes);
  `releases/latest` names `v0.9.0`; both `releases/latest/download/` links answer (206 to a one-byte range request);
  the published notes equal [0.9.0.md](../../tools/release/notes/0.9.0.md) but for trailing blank lines; the tag is
  on `578a463a`, not a draft or a prerelease.
- The guide page: the push's run of the guide workflow built the page and failed at its deploy step ("Deployment
  failed, try again later", a Pages error). Re-running the failed job alone found two page artifacts in the run and
  stopped. A fresh run of the workflow on main (its manual trigger, the same commit) passed, and the live page has the
  "New in 0.9.0" table.
