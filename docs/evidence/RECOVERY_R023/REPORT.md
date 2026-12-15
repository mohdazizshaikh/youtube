# R023 focused local evidence

Python 3.13.5: python -m pytest -q tests --junitxml=focused.xml: 42 passed in 0.15s (12 new restoration/reassignment cases and 30 prior regression cases).
Node: node --check app/static/recovery_restore_controls.js passed.

Exact tested file hashes:
- app/recovery_narration_versions.py: 6adbc147dc227b74710795b15ad604c4f4081bbef75766b27fa43f52d1493a27
- app/recovery_narration_restore.py: 524bc9b16f18da278d29de024c5f1ba0a16fedae5179ac9572f2558d867dedc9
- tests/test_recovery_narration_restore.py: a66b6d0eef4ecc062769c3f2a4f4963ee855d51f35eb592ef106ef313a51f4f6
- app/static/recovery_restore_controls.js: abbf552853a9631d6ed9dc0869f36a4b4a8f66ac8a89d3dab0e24a57e9ea91f8

Simplified fixture tables, synthetic media, no real staged route/browser/decoder or render verification. Integration edits unexecuted in full runtime.
