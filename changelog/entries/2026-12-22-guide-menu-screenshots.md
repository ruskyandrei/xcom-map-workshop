### Refresh the Map, Project and Game menu pictures

Retook three [User guide](../../tools/release/guide/guide.html) pictures with the current controls. The Map menu identifies Maps…, Prefabs…, Assets…, New map, New prefab and Clear map in screen order. The Project menu gives Project details its own callout. The Game menu identifies the squad and launch status and shows Installs expanded. The [screenshot script](../../tools/release/guide/take_shots.py) uses an example Steam install and test squad.

Checked all three menu captures in headless Edge against a scratch editor, including the numbered controls and example install details. The guide renders at widths of 1280, 1024 and 800 pixels and a 430-pixel-high window. Passed the targeted viewer guide checks, the release suite and the repository suite. Agent discovery uses the installed User guide and its menu anchors, exercised by the guide and release checks. The [readme](../../README.md) and [installed introduction](../../tools/release/GETTING-STARTED.md)
also correct the Assets entry, patch editing and hidden cover behaviour. The guide now distinguishes
tactical fog from height fog, explains the New map storm and its flashes, and describes which
optional bug report files are included unchanged. The existing release retains its own guide.
