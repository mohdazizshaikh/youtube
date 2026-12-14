# R011 — Bounded approved-job orchestration, 15 December 2026

## Delivered
- Standalone local worker `python -m app.recovery_worker --project PROJECT_ID --execute` dispatches only previously owner-approved, snapshot-bound narration or render jobs. `--all-projects` is an explicit alternative; add `--watch` for repeated polling (2–60 seconds, default 5). `--max-jobs` is 1–3 per batch. Stop with Ctrl+C. Run from the isolated runtime with its existing voice environment; marker/schema and database path are validated. No automatic startup or installation.
- Candidate selection prioritizes reconciliation of RUNNING jobs, prevents queued render from overtaking active narration in the same project, and preserves other-project eligibility. At most 100 candidates are inspected per batch. Dispatch reuses existing OS locking, exact command validation, producer preflight and committed-output reconciliation. Failed/interrupted jobs require explicit retry; cancelled jobs are excluded. Invalid commands remain for owner investigation. No new approvals, automatic stock search, provider downloads, external publication or uploads.
- Project-scoped orchestration overview and explicit bounded dispatch API, with Workbench controls. No new database migration: existing R010 staged schema is retained. Build from baseline as before or use the same R010 schema with updated runtime source; automatic staged data upgrade tooling remains pending.

## Evidence
59 distinct focused cases passed (49 queue/stock/media/audit/release plus 10 staged runtime and end-to-end). Four end-to-end cases rerun after final dispatch fixture change, all passed; not counted twice. Actual separate CLI process dispatched eSpeak narration for three locales and API batch rendered real FFmpeg MP4; existing Piper protocol fixture is synthetic. Unit tests exercised watch polling/stop, project isolation, bounded execution, corrupt/cancelled jobs, busy lock and interrupted reconciliation. Node syntax and Python compile checks passed. Actual unattended long-duration soak, kill during rendering, physical Windows, live Pexels, professional speech and full acceptance not performed.

Evidence: `docs/evidence/RECOVERY_R011/focused.xml`, `runtime.xml`, `e2e-final.xml`.

## Open gates
P0: dependency-driven job creation with explicit review policy (current worker only dispatches queued jobs), staged upgrade tooling, stock-provider replacement and larger media, complete dependency delivery. P1: motion, HD render, voices/alignment, mastering, full regression and real account acceptance. Original migrations 015–030 missing, Increment 093 remains separate. All 55 work package IDs and historical classifications retained; no broad package closed.
