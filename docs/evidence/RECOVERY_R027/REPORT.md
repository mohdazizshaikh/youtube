# R027 local evidence

Python 3.13.5, FFmpeg and ffprobe 7.1.5-0+deb13u1.
Command: python -m pytest -q in isolated r027 workspace.
Final result: 51 passed in 1.35s (6 new, 45 prior R025/R026 regressions).
Two real generated H.264/AAC MP4 mux cases (hi/en language tags with multilingual cue text, gap and multiline timing), four rejection cases. Initial markup test failed; added fail-closed plain-caption restriction and reran all 51 successfully.

Exact SHA-256:
- app/recovery_subtitle_mux.py: b2e2b91443c9e680c4bb62b61159f3c3dc61ed980f042da29678d1e536f8190b
- tests/test_recovery_subtitle_mux.py: 9f0dd4fb0478b75262b0f0138052dceb27f2dccc6cb9d411f464048b1b6538b2

Local Git blob IDs 6553c9638de99c4926f49721f15169372638101b and 1c5e49c3a649372626be06b8efec7dc8b3e51371 matched remote creation. Synthetic real encoded media only, not live voice inference or owner media. Direct git ls-remote failed DNS. Full historical regression, actual staged routes, browser/player playback and production acceptance not claimed.
