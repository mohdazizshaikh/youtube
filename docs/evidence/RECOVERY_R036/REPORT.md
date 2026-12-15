# R036 local test evidence

Python 3.13.5; local FFmpeg/ffprobe; isolated /mnt/data/r036 copied from R035.
Command: python -m pytest -q --disable-warnings --junitxml=focused.xml
Result: 166 passed, 10 warnings in 20.32s (15 new + 151 previous).
Five real generated-media tests, ten parser/caption/invalid-input tests. Measurements exercise finite loudness and true peak, silence and null LUFS, black and freeze intervals, two independent audio tracks, five-stream bilingual MP4 and intentional duration mismatch/high true peak. No actual owner media.

Exact SHA-256:
- app/recovery_media_qc.py: 94c4b8199c4ea9c78d2976a7bf467e96783e2bbaa5c6035b7bb936037096dd5f
- tests/test_recovery_media_qc.py: 61ca0bc93fda114dc4ed09affc6dca16beaee97d47386b593c83150d5609aae7

Local Git blob IDs 3eeedba3f630f4a898f37f649b7687e347037da5 and 6a04070ad7033094a88b8c6c989cfbafe43e1411 matched remote creation. Route/UI integration edits not locally executed as a complete staged app. No complete historical regression, browser, real model inference or production acceptance.
