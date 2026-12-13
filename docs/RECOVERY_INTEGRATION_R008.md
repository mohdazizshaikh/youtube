# R008 — Durable local production jobs (2026-12-14)

## Delivered
- Staged-only persistent SQLite narration and render jobs, with exact command SHA-256, owner confirmation, per-project active-job uniqueness, and immutable transition events.
- Explicit dispatch, queued cancellation, failed/interrupted retry (maximum three attempts), and cross-process exclusive worker admission using a separate SQLite lock file. Legacy direct narration/render endpoints share this lock; Workbench now queues both operations.
- On process interruption, the operator runs/reconciles the RUNNING job. Existing producers store job ID and command hash inside their verified output receipt, so committed output is reconciled without duplicate generation; missing or conflicting output requires manual review. A live worker cannot be displaced by an expiring time lease.
- Isolated runtime builder includes R008 schema without altering original migrations or owner database. Requires new staged clone; no in-place staged upgrade.

## Fresh verification
37 focused cases passed (4 end-to-end research/production, 6 populated runtime, 27 queue/media/older audit/release). JUnit evidence in `evidence/RECOVERY_R008/`. Real eSpeak speech and FFmpeg drafts for hi-IN, en-US and en-IN; Piper protocol fixture remains synthetic. The end-to-end tests simulate interrupted DB state before and after output commit, verify cancellation/duplicate prevention, and assert receipt binding. Separate process lock death/release tested; a real worker kill during actual FFmpeg rendering was not exercised. Python compile and JS syntax checks passed. Full regression not run.

## Limits and next work
Worker dispatch remains synchronous and operator-triggered (no unattended daemon); queued tasks survive process restart. Direct legacy routes remain supported under shared worker lock and cannot impersonate a queued receipt. No automatic asset discovery or rights certification; no new output revision support. Original SQL 015–030 unavailable, 030 reconstructed fallback only; exact Increment 093 separate dependency. Owner database, real Piper model, browser, Windows, live-account and production acceptance remain pending. Next P0: stock image/video discovery and rights-aware candidate selection; asset revisions; durable autonomous orchestration only after explicit operator controls. Preserve all 55 work package IDs and existing acceptance classifications.
