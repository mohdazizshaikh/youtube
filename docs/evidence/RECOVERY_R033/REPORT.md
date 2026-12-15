# R033 local evidence

Python 3.13.5; local FFmpeg/ffprobe; isolated /mnt/data/r033 copied from R032.
Command: python -m pytest -q
Result: 132 passed in 6.50s (15 new + 117 prior).
Four successful mix tests, ten invalid-input cases, one real FFmpeg mixed bilingual MP4 test; previous regression includes original packet and caption round-trip verification.

SHA-256:
- app/recovery_dub_mixer.py: 68b7a494e3840ed0aad8971a93d994611669c9c9ba04ddedde0ad56a8a6bc342
- tests/test_recovery_dub_mixer.py: 92bce0fcb0d14daef39d24146d954812e1167c5b45548271b5f91a396ac30c39

Local Git blob identities 9bf2997297a6b34cb5151c91221b44287870de6d and c192e617c4f901bd8a8c86e68bcd53d34f6c3285 matched remote creation. Direct git ls-remote failed DNS. Actual staged API/browser, owner media/listening, complete historical regression and model inference not verified.
