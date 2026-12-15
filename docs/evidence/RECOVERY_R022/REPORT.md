# R022 local evidence

Python 3.13.5: python -m pytest -q tests --disable-warnings in isolated R020/R021/R022 workspace: 30 passed in 0.08s. Ten new ledger-plan cases; 20 prior core regression cases.
Node v22.16.0: node --check app/static/recovery_narration_versions.js passed.

Exact SHA-256:
- app/static/recovery_narration_versions.js: 3d43dd54670f2a12722a78d725e1caff70f047662fd8861acaa2a8e86dcb706e
- tools/recovery_upgrade_plan.py: 75cda81aec40231ae9854f6258ee3adaaf552a7ec8edb3ff31daf49e58ae50d6
- tests/test_recovery_upgrade_plan.py: 8c588aefb23f22a6632abd732868bac5c92caeff31e80f58213e7aeb43cdd5ee

No full staged clone, browser or owner data test claim. Integration edits were prepared against pinned remote source; not executed as a complete runtime.
