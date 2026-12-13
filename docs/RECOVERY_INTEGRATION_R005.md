# R005 — reviewed script to draft scenes (2026-12-14 IST)

## Delivered
The isolated runtime now exposes GET and POST `/api/recovery/projects/{project_id}/scenes` for fresh manual projects with an exact R004 first draft. It rebuilds the recovered narrative against current reviewed claims and evidence, verifies script hash and exact character links, and reuses Increment 093's original `localized_scene_execution.segment` (20 scenes maximum, 28 words and 450 characters per scene). Timings are estimates at 120 whitespace-delimited words/minute, not measured narration. Draft scenes retain exact text spans, narrative roles, claim IDs, original-text visual intent, source input SHA-256, and explicit owner review. Canonical scene rows and project transition to PRODUCING are saved atomically; existing scenes are never overwritten. Readback checks full scene coverage, stored hashes, current evidence, and absence of unexpected asset bindings. These hashes are consistency checks, not authentication against a database administrator. Workbench adds preview and explicit save using text-only output. No schema migration, external provider, audio generation, historical lineage or publication authority is added.

## Verification
34 distinct focused tests passed: three end-to-end R004/R005 flows (hi-IN, en-US, en-IN) plus 31 R001–R003 and localized preview cases. Real FastAPI and populated SQLite clone flows verify exact claim spans, long-claim splitting, absent script rejection, consent, stale snapshot, changed claim review, concurrent duplicate assembly, persistence, status transition, changed scene hash rejection and no invented lineage. Initial 2/3 run failed because the new en-IN fixture reused en-IN as the intentionally mismatched locale; corrected test and final run passed. JavaScript syntax and Python compilation passed. JUnit: `docs/evidence/RECOVERY_R005/scene-regression.xml`.

## Tracking
- R001–R004 retained. Fresh manual evidence-to-script-to-draft-scene path implemented in isolated runtime; no fresh-project creation API yet.
- Next: fresh-project creation, narration and real timing, durable production jobs, stock image/video composition, multilingual Workbench and professional QC.
- Original migrations 015–030 missing; 030 remains fallback. Increment 093 remains separately supplied pinned source. No owner DB upgrade, full regression, native browser, physical Windows, live account or production acceptance.
- 55 work packages retain 48 integrated-partial and 7 external-blocked acceptance classifications. No completion percentage claimed.
