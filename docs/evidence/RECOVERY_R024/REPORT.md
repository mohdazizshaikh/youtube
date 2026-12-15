# R024 local evidence

Environment Python 3.13.5 and Node v22.16.0. Isolated local directory containing new files; command: python -m pytest -q tests --junitxml=focused.xml.

Actual result: 25 passed in 0.09s.
- 2 successful batch transactions.
- 11 atomic rejection/rollback cases, including simulated failure after a queued job insert.
- 12 byte-range parsing cases.
- python -m py_compile app/recovery_visual_batch_routes.py: passed.
- node --check app/static/recovery_batch_controls.js: passed.

SHA-256 of exact locally tested/checked files:
- app/recovery_visual_batch.py: 34213a582d883045fc0213eef11ded3afb4c50c9c245025b347d099acfe2fd39
- tests/test_recovery_visual_batch.py: a80f574f8685828638ad1930ac9cbbc0fcf0ee422f648fb50613699c37ce22ac
- app/recovery_visual_batch_routes.py: 07fc80028d1475774ae3c839974f4c7b52aa1e17244ff15e67b33243e2b08b8d
- app/static/recovery_batch_controls.js: 5c8263adcfc3d2f683332e7f92d2cd32052f0693cdcaa15473aefcafaa7ae387

Test uses simplified SQLite fixtures and synthetic media bytes with fixture adapters, not full staged runtime. Direct git ls-remote failed "Could not resolve host: github.com"; no original Increment 093 archive in local workspace. Full previous regression, FastAPI import/route execution, actual decoder, actual video render, browser playback and production acceptance not claimed.
