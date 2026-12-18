### The L0 audits' material, texture, mesh and component records moved to a shipped module

A move, nothing changed: the readers the asset library's L0 audit made (a material's or an instance's record, a
texture's, a mesh's, a placed mesh component's, a material's parents, the shader map it draws with, a base's compiled
maps and a map's uniforms) left the research tool [audit_bases.py](../../tools/upk/audit_bases.py), which the release
does not ship, for [material_facts.py](../../tools/upk/material_facts.py), which it does. The audit imports them back.
The material index of stage M1 reads packages with them, so the editor and the audit make the same records in one
place ([ARCHITECTURE](../../ARCHITECTURE.md) section 3, "One home").

- Checked by `tools/repo/moved_code.py` (each of the 14 moved functions is the old one) and the audit's tests
  ([test_audit_bases.py](../../tools/upk/tests/test_audit_bases.py)).
- Agent use: none changes; the records are a reader's, used by the material index that `mapmaker looks material`
  searches (a later entry).
