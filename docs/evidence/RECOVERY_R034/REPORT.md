# R034 local evidence

Python 3.13.5; Pillow 12.3.0 with RAQM; fontTools 4.63.0; local FFmpeg/ffprobe. Isolated /mnt/data/r034 copied from R033.
Command: python -m pytest -q --disable-warnings
Result: 144 passed, 4 warnings in 8.37s (12 new + 132 prior).
New tests: font pin, mixed Hindi/English shaped panel, eight invalid overlay inputs, text fit, real FFmpeg overlay render with decoded frame pixel checks and original audio/timing comparison.

SHA-256:
- app/recovery_graphics.py: 741b0ef644467ad0439aec4130eff27ec3aa8e0f6e1c79ef9ffe52ddf85dabbc
- tests/test_recovery_graphics.py: 82fbc3dc5826ef5e067d7c86724895e2b2d9b142ba6906ddaf9afcabb4ea2371

Local Git blob IDs 30ceb912ba3974b880ab463567a65ec8527721ee and f0f7b8c6d5a66871bb968716e9a4dc85696a1340 matched remote creation. Core Python compilation passed. Git clone DNS unavailable. No actual staged API/browser execution, owner media, complete historical regression or model inference verified.
