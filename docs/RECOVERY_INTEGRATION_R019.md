# R019 — Exact scene narration audition (15 December 2026)

Development candidate based on R018 commit 8c2022390a8453ec769871db7f43ce5511e18c5c.

## Implementation
- Recovery Workbench displays native audio controls and measured scene durations after loading generated narration. Playback is on demand, pauses other scene players, and is stopped on project change or refresh.
- Read-only GET /api/recovery/projects/{project_id}/narration/scenes/{wav_sha256}/{index}/audio returns standalone mono PCM WAV for the zero-based scene. Existing saved receipt and current source checks apply; stale audio pin, invalid scene, inconsistent sample ranges or incorrect PCM hash fail closed.
- Source WAV SHA-256, sample rate, sample count, contiguous scene ranges, format and selected decoded PCM digest are checked. No re-synthesis, database writes, external provider calls or release authority. Workbench CSP permits same-origin media only.
- No schema changes. Existing staged builder copies app Python modules automatically. No missing migration or Increment 093 file is reconstructed.

## Verification
16 focused tests ran locally on Python 3.13.5 against the exact new extraction module and test file: two exact sample cases, four invalid indices, ten corrupt receipt/WAV cases. See docs/evidence/RECOVERY_R019/REPORT.md. GitHub clone DNS unavailable and original Increment 093 archive absent in this session; staged runtime, complete route tests, browser listening, full-suite regression and Python 3.12 remain pending. New integration is a candidate, not accepted.

## Tracking
MC-27/28/36 advanced at source level only; no change to any of the 55 historical work-package classifications. Human listening, professional licensed model inference, genuine word alignment/dubbing, full recovery bridge, Windows/browser and authorized account acceptance remain open. Review-only UI and no persistence of listening decisions are deliberate scope choices. Main is preserved.
