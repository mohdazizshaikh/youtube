# Application Recovery & Integration R001 — 14 December 2026 (IST)

Status: runnable older-baseline integration candidate, not original historical source recovery or production acceptance. Base remote commit `6054f71947be7d6f05b5cc3e7c7eb07554ff9966`; base Git tree `63c56048f7217e9b479194cb85d9304cd8e8eb8f` verified byte-for-byte. Increment 093 source remains separate, 1,200/1,200 manifest hashes matched. No live owner DB or credentials used.

## Functional changes

- `app/local_jobs.py`: reconstructed UTC `now()` contract shared by the baseline and recovered modules (115 static call occurrences in Increment 093). Not a reconstruction of the full historical durable job engine.
- `app/localized_release.py`: independently reconstructed local review-candidate workflow on current reviewed M2.5 localized previews. Revalidates variant, source dependency, script hash, current preview and exact MP4 bytes. Owner declarations, explicit audience/disclosure values, immutable revision history, transactional optimistic revision gate, local ZIP of exact video, candidate and receipt with hashes. Old historical `validated`, `current_for_package` and `media` upload-facing contracts intentionally reject; no remote adapter registered through this feature.
- `sql/recovery/R001_localized_candidates.sql`: separate checksummed, transactional recovery migration and ledger, active only on the 001–014 version set and absent original 029 candidate table. No existing numbered migration modified or replaced. Unknown schema or checksum drift fails closed. Local candidate records use a deliberately separate table/schema to prevent accidental historical upload authorization.
- Main FastAPI startup and four scoped routes integrated; Workbench selection, review form and exact local download added. Native browser manual acceptance not performed. Preview creation uses existing M2.5 API; the new panel selects existing localized previews, not an automatic TTS/render pipeline.
- `tools/probe_recovery_integration.py`: verifies Increment 093 hashes, stages exact modules into an isolated temporary overlay, imports them, and probes recovered SQL on independent empty SQLite databases; uses original recovered callbacks for 060, 076, 083. Each attempt runs on a cloned scratch DB. No route registration or actual owner data migration.

## Fresh test evidence

- 10 new real-app tests and 44 existing application regressions: 54 passed. Includes real FFmpeg localized previews and exact MP4 review ZIP, stale/tamper/cross-project/revision rejection, concurrent requests, immutable SQLite history, migration idempotence, mismatch and unknown-version rejection.
- 15 isolated Increment 093 stock video/image/clip tests passed, with mocked external provider; NOT evidence of live integration with the complete baseline.
- 55/55 recovered backend modules imported in temporary overlay (import smoke only).
- Without 030 fallback: 49/57 recovered migration scripts/callbacks executed on empty scratch; eight failed due to missing/cascading dependencies. With explicitly reconstructed 030 fallback: 58/58 including fallback accepted in empty scratch, zero unresolved views, missing FK parents and foreign-key violations. No populated historical database, trigger lifecycle or migration acceptance; original 015–030 remain missing. See exact per-file report in evidence.
- Full older baseline suite collected 2,396 tests before execution. A 120-second bounded run expired with exit 124; no complete JUnit result. Do not count the unfinished run as a full pass. Targeted evidence remains valid.
- Python 3.13.5 locally; supported Python 3.12, Windows, real browser, owner data and account acceptance not performed in this batch.

## Remaining gates

Original 015–030 source and exact historical candidate/upload semantics still missing. Integrate 031–087 application routes, actual schema callbacks and frontend with populated synthetic fixtures in an isolated recovery runtime; do not register external mutation routes until the original safety contracts are independently verified. Reconstruct durable job engine separately. Complete full regression and source provenance, then publish a consolidated milestone. Direct Git transport currently fails DNS resolution; this candidate is local, not pushed. Keep main on the previous verified commit. The 55 work packages retain previous acceptance classification; no new package marked complete solely by these tests.
