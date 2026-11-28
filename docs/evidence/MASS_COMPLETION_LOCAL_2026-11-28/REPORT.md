# Local engineering evidence — 2026-11-28

Baseline remote commit `1dcc43a3f0e270770757e257289d1a8ee8aee743`. Uploaded ZIP CRC and 877/877 source hashes verified. Independent GitHub manifest blob `93bde87ed3bed4961f72fcb4e5636815b586b401` matched local git hash-object. Exact environment in `environment.json`. Private upload disabled and model hubs offline. Local Linux/Python 3.13.5, not hosted Windows/Python 3.12. Piper and Ollama missing. No real owner channel, models or recordings. All generated media tests use synthetic samples; real codec/FFmpeg execution is not human editorial acceptance.

| Run | Observed result | Evidence |
|---|---|---|
| Existing hosted 16D Linux | 1994 passed, 4 fixture setup errors, 2 warnings | run 45722849077 |
| Existing hosted 16D Windows | 1855 passed, 73 skipped, 4 fixture setup errors, 2 warnings | run 45722849077 |
| Local baseline before fixture fix | 34 passed, 4 setup errors | baseline-16d.log |
| Local fixed foundation | 60 passed | foundation.log |
| Portable workflow regression (after new build dispatch; `-k not real`) | 180 passed, 2 deselected | workflow-portable.log |
| Real mastered and console media integration including 16D | 72 passed | media.log |
| Initial new-build regression | 7 passed, 2 test fixture import errors | build-initial.log |
| New-build rerun after fixture import correction and mastered build real integration | 10 passed | build-rerun.log |
| CPU Studio API smoke | PASS | studio-smoke.log |
| Python compileall and Node syntax | PASS | local observed exit 0 |
| Full collection | 2008 tests / 68 test files | collection.log |
| Full regression group 2 | 995 passed, 1 warning, exit 0 | full-2.log |
| Full regression group 1 | 896 passed, interrupted by operator at session limit, exit 2 (419.38s) | full-1.log |

The two groups are disjoint and cover the complete collected test file set. Combined full-regression attempt: 1891 passed of 2008 collected (995 + 896); 117 have no final result, and no test failure was reported before the intentional interruption. Full regression NOT COMPLETE, NOT GREEN; the final checkpoint remains unpublished. Targeted results overlap; do not sum them. Full suite command: `VIRALOS_ENABLE_PRIVATE_UPLOAD=0 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VIRALOS_REQUIRE_HINDI_PREVIEW=1 python -m pytest -q` (here split into two groups, separate temp paths and DBs, see files lists). Windows portable test list updated but no hosted run triggered. Python target 3.12 and physical Windows still unverified locally. No new GitHub pushes, no public release. Six targeted integration paths passed; broad requirements not accepted. Preserve both failed logs rather than erase evidence. No local source secrets or external account actions.
