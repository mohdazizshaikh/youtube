# R035 local evidence

Python 3.13.5; local FFmpeg/ffprobe; isolated /mnt/data/r035 copied from R034.
Command: python -m pytest -q --disable-warnings --junitxml=focused.xml
Result: 151 passed, 10 warnings in 11.98s (7 new + 144 prior).
Two real combined mux/render tests and five preflight rejection tests. Final frame pixels and timings, original audio packet hashes, output stream topology and manifest integrity verified with generated video and synthetic speech/music. Not owner media or actual speech inference.

SHA-256:
- app/recovery_unified_delivery.py: 0aaedbd5ecf26c7e86799e100e6449eca0520c0a9c46d7082a02f95cddcc0855
- tests/test_recovery_unified_delivery.py: 94d11e59a254e5916600c7e6ba5b296bb04b4f06a98e7c5df61918d0581e44af

Local Git blob IDs b22dc5996f94c344c0f51ea7d25ac17d020acc91 and 7f27fa3eaa3b993c49edce0527731c53c0708d04 matched remote creation. Direct git ls-remote failed DNS. API/UI edits not locally executed in full staged runtime. No complete historical regression, browser or production acceptance.
