# R025 local evidence

Python 3.13.5 and Node v22.16.0.
- python -m pytest -q in isolated workspace: 26 passed in 0.10s.
- python -m py_compile app/recovery_caption_routes.py: passed.
- node --check app/static/recovery_caption_controls.js: passed.

SHA-256 of exact locally tested/checked files:
- app/recovery_caption_timeline.py: 90d53073e64ab999bebc80241c1416fb046c41e4ac3c23895db01c448d82b752
- tests/test_recovery_caption_timeline.py: df2443ffef8976a2b7a37cc63c873d74cc28242f0dc681f89f79a5c6e6017c80
- app/recovery_caption_routes.py: 6991af7bc7b7de7700e7f5e65352adb6aa4c19c0d797ad573438a5406ed894a4
- app/static/recovery_caption_controls.js: 2e654a11448b2123ebe43556f02456de1b28f818fcd6465e07dae1b9e855177a

Tests exercise synthetic measured scene metadata and UTF-8 SRT/VTT; no live TTS, actual audio rendering, real SQLite switch integration or browser run. git ls-remote failed "Could not resolve host: github.com"; no authentic Increment 093 archive in workspace. Prior complete regression and production acceptance not claimed.
