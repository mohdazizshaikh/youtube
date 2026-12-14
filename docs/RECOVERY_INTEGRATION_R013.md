# R013 — Advanced media acquisition and staged runtime upgrade, 15 December 2026

## Implemented
- Explicit stock replacement mode across supplied results and opt-in Pexels search/acquisition. Current assigned scene and exact snapshot are required; assignment still requires an unassigned scene. Existing review, attribution, network and provenance checks remain. Replacement reuses transactional archival and stale-draft invalidation, with active render protection. The worker still requires new review for changed inputs.
- Increase validated input media limit from 2 to 8 MiB across application, provider transport, base64 model, Workbench and staged SQLite storage. R013 rebuilds the two visual BLOB tables, retains rowids, receipts, bytes, foreign keys, indexes and revision immutability triggers. Original migrations are unchanged. Output remains draft resolution and existing duration/dimension/history/output limits apply.
- Copy-upgrade exact stopped R010/R012 staged runtimes. Read-only SQLite backup includes committed WAL data. A fresh reference built from pinned Increment 093 and original 001–014 ledger verifies old schema and migration pins; R010 receives R012 before R013. The new copy must preserve every existing table row fingerprint, including BLOBs. Refuses running production jobs, schema drift and existing destinations. Does not modify the source database. No implicit in-place upgrade.

## Operator workflow
Stop source API and worker. From the current application checkout:

`python -m tools.upgrade_recovery_runtime --source OLD_RUNTIME --increment VERIFIED_INCREMENT093 --output NEW_RUNTIME --source-stopped`

Only SQLite contents are migrated, not external file references, voice models, secrets or owner configuration. Source-stopped is an operator attestation, not a live process detector. Preserve the original runtime and do not run old and new copies as one project. Fresh builds use R013 directly. Exact R010/R012 schema only; earlier/modified or unknown histories require separate migration analysis.

## Verification
65 distinct focused cases: 52 queue/stock/media/audit/release, 9 staged-runtime, 4 end-to-end. Actual eSpeak/FFmpeg, mocked provider transport, synthetic Piper protocol. R010 and R012 populated fixture upgrades, row fingerprints, source file hash and rejection of forged schema marker verified. SQL migration tests retain original rowids/bytes, accept 8 MiB and reject excess, preserve immutable revisions. E2E en-IN replaces a current draft with a valid >2 MiB PNG from mocked provider, renders, then selects an offline reviewed replacement and verifies archived large bytes. Initial pytest executable collection failed due to module path; python -m pytest succeeded. No actual owner database, live provider credentials, professional inference, physical Windows, native browser or full regression acceptance.

Evidence: `docs/evidence/RECOVERY_R013/{focused,runtime,e2e}.xml`.

## Remaining
Exact Increment 093 remains a separate dependency. Missing original migrations 015–030 not recovered. Cross-stage continuation, larger/longer media policies beyond current bounds, professional motion/HD, voice alignment, mastering and release acceptance remain open. All 55 original work package IDs and historical classifications retained; no broad package closed. Publication never authorized.
