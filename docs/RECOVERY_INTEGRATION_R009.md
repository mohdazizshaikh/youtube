# R009 — Rights-aware stock discovery, 15 December 2026

## Delivered
- Fresh-project stock API imports owner-supplied Pexels photo/video response JSON for an unassigned narrated scene; validates provider hosts, IDs, dimensions, short MP4 variants, limits and duplicate IDs. No outbound calls are made.
- Deterministic ranking uses Unicode scene/query token overlap, target aspect ratio and measured narration duration. Ranking is heuristic, not independent editorial relevance or factual verification.
- Immutable discovery records bind project, scene, narration, supplied response SHA-256, candidate metadata and reviewer. Reviewed local PNG/JPEG/MP4 bytes enter the existing visual assignment pipeline only with explicit licence and match attestations. Read/render recheck the discovery provenance and existing media integrity. Provider-to-local-byte equivalence and licence validity are NOT independently verified.
- Workbench imports JSON, browses results/history and assigns selected local files. No automated download, live provider credentials, replacements, unattended worker or publishing.
- Separate R009 staged migration. Build a new isolated database from exact original 001–014 baseline; do not overwrite prior staged or owner DB. Original 015–030 missing; exact Increment 093 remains separately pinned.

## Evidence
44 distinct focused cases passed: 34 stock parser/queue/media/audit/release and 10 staged runtime/end-to-end cases. English/Hindi token matching, malicious host filtering, malformed JSON, duplicate IDs, bounded video variants, stale snapshot, missing rights, immutable records and actual image/video assignment and FFmpeg rendering covered. Provider metadata and matching files are fixtures, not fetched Pexels assets. eSpeak actual speech and synthetic Piper protocol retain R008 limitations. Node syntax check passed. Native browser, Windows, live provider, owner database, full regression and release acceptance pending.

Evidence: `docs/evidence/RECOVERY_R009/stock-regression.xml`, `runtime-e2e.xml`.

## Remaining P0
Live opt-in stock search and bounded download with byte provenance; visual revisions/replacements and invalidation; unattended production orchestration; professional mastering. All 55 Mass Completion IDs and prior acceptance classifications preserved. No broad package closed.
