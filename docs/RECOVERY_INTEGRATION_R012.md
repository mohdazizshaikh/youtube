# R012 — Dependency-driven approved production checkpoints, 15 December 2026

## Implemented
- Persistent, exact-snapshot narration and render approvals in a separate R012 SQLite schema. Stage status reports narration, asset review, render review or verified draft readiness. Approval requires the existing producer preflight, reviewer, note and voice rights where applicable. Render approval requires all visual assignments and their current provenance. No approval for future unknown assets or voice files.
- Worker polls pending checkpoints before dispatching approved jobs. It validates the stored command hash and producer preflight under the worker lock; job insertion, event and checkpoint link are one SQLite transaction. Rollback leaves the approval pending without an orphan job. Linked or cancelled checkpoints are immutable; manual queue refuses overlapping pending approvals. No automatic retry or reapproval; blocked/stale checkpoints require review or cancellation. Up to three creations and three dispatches per poll, up to 100 pending candidates inspected, at most 50 checkpoints per project.
- Project-scoped status, approve and cancel API and Workbench controls. Existing worker CLI remains explicit. Existing exact-snapshot producer validation and manual job controls retained. Publication is never authorized.
- R012 is a separate staged migration; build a new isolated runtime from the 001–014 baseline, preserving prior staged database and source. In-place staged upgrade remains pending. Original migrations 015–030 remain missing; exact Increment 093 still separate.

## Verification
61 distinct focused cases passed: 51 queue/stock/media/audit/release, 6 staged-runtime and 4 actual end-to-end (3 eSpeak locales, 1 synthetic Piper protocol fixture). Final focused and end-to-end reruns include the manual overlap guard. Hindi CLI worker materialized a narration checkpoint and generated actual WAV; reviewed render checkpoint generated actual FFmpeg MP4 in all three eSpeak workflows. Tests cover rollback, stale approval, cancellation, duplicate/conflicting manual jobs, lock and project scope. The combined runtime run hit execution timeout; independent final batches completed. Node syntax and Python compilation checked. No live stock credential, professional voice, full regression, browser, physical Windows or long-duration unattended acceptance.

Evidence: `docs/evidence/RECOVERY_R012/{focused,runtime,e2e-primary,e2e-other}.xml`.

## Open gates
P0: full cross-stage orchestration with explicit review, staged database upgrade, stock-provider replacement, larger media, integrated dependency. P1: motion graphics, HD rendering, professional voices, dubbing/alignment, mastering and full acceptance. All 55 original work package IDs and historical classifications retained; no broad package closed.
