# Application Recovery & Integration R002 — 14 December 2026 (IST)

Status: targeted-tested application candidate on R001, not original historical job-engine recovery or production acceptance. The R002 queue is a new, independent local preview audit implementation; it never consumes historical upload approval tables. Original 001–014 migrations are untouched. The missing 015–030 source remains unresolved; recovered 031–087 routes are not registered in this app.

## Durable local preview audit

- `app/recovery_jobs.py`: project-scoped queue for an existing owner-reviewed localized technical preview. The job pin covers preview row and reviewed variant identity, with source/evidence/script checks on enqueue, retry and execution. Duplicate enqueue is idempotent. One audit worker per SQLite database, 120-second lease, token fencing and explicit retry (three attempts maximum); no autonomous worker, no provider calls.
- Atomic additive R002 schema (`recovery_audit_*`), original migration ledger unchanged. Unknown numbered migration set or schema drift refused. Durable state and append-only transition history survive a fresh application lifespan. Expired jobs are failed when a manual run or transition sweeps leases; retry is explicit. Queued jobs can be cancelled, successful/cancelled jobs cannot be retried.
- Actual bounded MP4 byte copy, SHA-256 verification, local FFmpeg full video/audio decode, and fresh source/media verification before recording a receipt. A success is historical technical evidence, not proof of caption accuracy, factual truth, rights, professional speech or current publication permission. Local input cap 128 MiB; decode timeout 45 seconds. The lease is a fencing mechanism, not a guarantee of no overlapping work after expiry; an old worker cannot record a result for a replaced attempt.
- FastAPI and Workbench integrated with the current project selector. Load previews, queue, manually run next, view results, retry or cancel. Native browser and physical Windows acceptance remain pending. No publication or upload path added.

## Fresh verification

54 distinct cases passed across recovery audit jobs (10), R001 candidates, localized preview, existing Launch and local HTTP guard. Tests include actual FFmpeg decoding, SQLite persistence, concurrent deduplication, single-worker claim, lease expiry, late-worker fencing, retry cap, cancellation, project isolation, altered source/media rejection, schema drift and unknown numbered migrations. Python compile and both recovery JavaScript syntax checks passed. Full suite not rerun; no new provider, account or owner-data acceptance. See `docs/evidence/RECOVERY_R002/audit-and-candidate.xml`.

## Remaining work packages / integration gates

| Work | State |
|---|---|
| R001 local review candidate | Targeted-tested locally |
| R002 durable local preview audit | Targeted-tested locally; not general job engine |
| 55 recovered Increment 093 modules | Prior isolated imports; operational route integration pending |
| 031–087 migration bridge | Prior disposable empty-schema pass; populated migration and original 015–030 compatibility pending |
| Recovered production queue / research / stock footage | Not activated in this baseline; lineage and schema compatibility required |
| Unified Workbench for recovered modules | Pending; R001/R002 panels implemented |
| Full regression / supported Windows / browser / professional voice / live account | Pending |

55 work-package classification unchanged (48 integrated-partial, 7 external-blocked). Tests are not counted as development deliverables. No production readiness claim. Local package and Git delta may be published to a candidate branch, not main, pending full integration acceptance; the remote verification result is reported separately.
