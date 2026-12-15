### Reviewed the agent map-making follow-ups against Workshop 0.10.0

Updated the private plan for the 38 trial and review items. It records the shipped
[variant command](../../tools/mapmaking/map_generator.py) and
[project preview protection](../../tools/mapmaking/project_patch.py), separates partial fixes from
reports that need reproduction, and puts recovery and validation first.

Checked the original list against the plan and ran 12 focused map-making tests, including
[project handoffs](../../tools/mapmaking/tests/test_review_safety.py),
[copied vehicle support](../../tools/mapmaking/tests/test_project_checks.py) and
[mission edits](../../tools/mapmaking/tests/test_project_edits.py), plus the repository suite.
The original trial maps and shell pipeline were not replayed. Planning changes no installed commands,
agent guidance or discovery.
