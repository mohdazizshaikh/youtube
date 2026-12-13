# Source recovery — 2026-12-13

Status: consolidated remote development candidate, NOT a runnable Increment 093 reconstruction or production acceptance. Main and both existing development branches are intentionally preserved.

## Remote history reconciliation
- Main baseline: e01f1b7e6e40f61cd2ed3553b0daa923a7a04cc5.
- Mass Completion checkpoint: ff717818ff09833f74f10356ae175b21fcdeb8bd.
- Creative Director checkpoint: 87fbaa10ce10249b875e7fd470c6f15412454a9a.
- Both development histories are parents of the consolidated recovery commit.
- All 80 non-overlapping creative-branch changes are taken by exact Git blob SHA. The three overlapping paths (README, CHANGELOG and package manifest) are reconciled; the full creative documents are preserved in recovery/.
- The existing 951-file package manifest is extended by the creative source files and recovery documents. Historical CI belongs to original branch heads; combined regression not yet established.

## Owner-supplied Increment 093
- Archive: viralos-stock-video-discovery-increment-2026-12-13.zip.
- Archive SHA-256: 8ec6f4d204dd469bb465343f9a6993734514adfb25684d8fdaa4de0e3e66569d.
- Verified archive: 1,200/1,200 listed file hashes, plus manifest; CRC clean.
- Local portable bundle: viralos-increment093-recovery.bundle; SHA-256 1312baa34157379b3b98c3255c83f5294d9ce6eeb4da17ae20f21f4a8604db61.
- Local bundle ref: recovery/increment-093; commit 10d552aeae1884936dc275e05abbc9cdd076a5db.
- Recovered frontend app/static/localized_visual_preview.js: 31,443 bytes, SHA-256 db4084f7a91ea60f0046e07497c7bb309b3ebb7b41acfc85071ee6162fda8563.
- Source Increment 093 contains SQL 031–087 and recovery copy of 030, not the original full checkout. Missing bridge: SQL 015–029 and the exact integrated app/main.py, app/db.py, app/static/app.js and related baseline files.
- Prior isolated tests: 15 fresh passes, 708 collected; provider mocked, no full original repository or live provider acceptance.
- The local execution environment cannot resolve github.com, and GitHub connector writes accept text/blob content rather than local bundle file paths. Full Increment 093 archive/bundle has NOT been uploaded. Only the exact migration 087 excerpt is preserved here as recovery evidence, outside active migrations. Do not apply it to the 014 schema.
- Do not substitute guessed migrations or overwrite the existing app with a partial increment. No owner database mutation, provider call, publishing action or production acceptance.

## Remaining recovery gate
Recover authentic 015–029 and exact integrated baseline, verify source provenance, integrate in a separate checkout using guarded merge utilities, run migration/route/browser/regression checks, reconcile package manifests, and only then advance main. Preserve 55-work-package acceptance classification (48 integrated-partial, 7 external-blocked) as reported by Increment 093, not a completion percentage.
