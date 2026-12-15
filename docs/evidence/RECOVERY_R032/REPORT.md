# R032 local test evidence

Python 3.13.5, local FFmpeg/ffprobe, isolated /mnt/data/r032 copied from R031.
Command: python -m pytest -q
Final result: 117 passed in 5.43s (7 new, 110 regression).
Initial run: 116 passed, 1 failed on subtitle default disposition; fixed explicit original-language default and verified expected dispositions. Final real mux validates two audio, two subtitle, one video stream, all original/alternate audio and video packet hashes/timing, and extracted subtitle cues. Six invalid-input cases.

SHA-256:
- app/recovery_multilingual_mux.py: a7cd154a65eb04ecb30630e153d9b0a1b702be3c61b2e1ffa5fdb8e44deadc39
- tests/test_recovery_multilingual_mux.py: 27bf430e7b8c2dc716f50f9b721a91b0f57e544248ab980a81330c9d513e13ec

Local Git blob identities 2b422c141c28ef2d55091e244d77873a6e78366d and 56c68c969a58e0cedcd49eed8cf70a76b971bbfa matched remote blob creation. Integration edits not locally executed as complete staged app. Actual browser/player compatibility, professional model inference, owner media and full historical regression not claimed.
