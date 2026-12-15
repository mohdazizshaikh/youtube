# R028 local evidence

Python 3.13.5; isolated /mnt/data/r028 workspace copied from R027.
- python -m pytest -q: 65 passed in 2.19s (14 new + 51 prior).
- node --check app/static/recovery_caption_controls.js: passed.
- git ls-remote: DNS failure.
- Real FFmpeg multi-cue mux uses generated H.264/AAC, not actual owner video or speech.

SHA-256 of exact tested/checked files:
- app/recovery_caption_timeline.py: 5bee4f9640414e1a7f624bd1d805426f8eb3c92579b8fcd3669df3327c4aa75d
- app/recovery_caption_delivery.py: d6e7a98dadc3fd5145a266b8dbb5b030f32b6087241d0f84b791d65c4d264767
- tests/test_recovery_multi_cue.py: 5dc1affd37a7fb67d37fb73ab5c8e5e83994c8205fc81fe221739954f27b7e21
- app/static/recovery_caption_controls.js: 726ac16a05e5831d4bd8955847cbe2f9e0586ba8a4bf85d85d7a38a3009c6f0e

Local Git blob IDs matched remote creation: e38ac637b39b6c3b4f26cac0720ddab43968d7c9, eb874d714943987870f2037fd12b6733e1ac6792, f78f7697b3190803a0d63c27066067a261d326e0, 733ecd8690a199d77a2f5e8b6ca601480aa3473c. API limit and HTML edits prepared against pinned source, not executed as full staged app. No actual browser, TTS, complete historical regression or production acceptance claim.
