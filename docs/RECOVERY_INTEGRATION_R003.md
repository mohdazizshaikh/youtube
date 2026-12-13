# R003 — isolated recovered production runtime (2026-12-14 IST)

Functional delivery: build a populated, separate SQLite recovery workspace with the exact Increment 093 modules, and expose the recovered offline research/production queue API and a local operator page. This is not a recovered original 015–030 migration chain or general production acceptance.

## Implemented

- `tools/build_recovery_runtime.py`: pins the original 093 manifest, verifies every listed file, copies the 55 recovered modules without replacing baseline modules, uses a read-only SQLite backup of an explicit 001–014 database, applies the reconstructed 030 fallback and recovered 031–087 migrations in a disposable destination (including the three lineage callbacks). Validates original migration checksums, SQLite integrity, foreign keys, all views and multiset fingerprints of every original table. A failure removes only the new destination; existing destinations are rejected. No numbered ledger entries fabricated. The recovery marker records migration hashes and schema fingerprint. Existing owner database is not upgraded.
- `app/recovery_runtime.py`: standalone loopback application for the staged clone; 10 allowlisted recovered queue/research routes, three status/project/feed-preview APIs, and local HTML/JS. Existing model-preview, provider, upload and publication routes are not registered. No legacy main app in the staged folder. Historical improvement-derived queue can legitimately be empty; no fabricated lineage or upload receipts. Local feed preview uses the actual recovered RSS/Atom parser without fetching or saving entries. Native browser acceptance pending.
- The input archive is a separate verified dependency. The Git candidate contains the R003 builder, runtime, UI, tests and evidence, not the full 093 payload. The combined local recovery kit contains both source trees. Use only a separately stored owner-selected SQLite snapshot and a new private output directory; the clone may contain private records. Do not publish the clone or its runtime marker. The standalone runtime serves the clone on 127.0.0.1:8766. No media files are copied; historical preview metadata is preserved, not validated against original media here.

## Reproduce

From the R003 application source, with the exact extracted Increment 093 supplied:

```sh
python -m tools.build_recovery_runtime --source /path/to/baseline.sqlite --increment /path/to/increment093 --output /private/new-runtime
cd /private/new-runtime
python -m app.recovery_runtime
```

Use the same installed Python dependencies as the baseline. These commands build a separate local copy, not an owner migration installer. No claim of Windows physical acceptance.

## Verification

60 fresh distinct application cases passed (6 new R003, 54 R001/R002 and related baseline regression); 34 fresh recovered queue/research/discovery tests passed in their original isolated fixtures. JUnit evidence in `docs/evidence/RECOVERY_R003`. R003 tests use real populated baseline databases, exact recovered migration SQL, real FastAPI calls in staged process, RSS parsing, missing lineage and blocked external routes, schema drift, unknown ledger and existing-output rejection. One test renders a real local FFmpeg preview, saves an R001 candidate, completes an R002 audit job and verifies those records survive the clone. Original DB SHA-256 unchanged in these fixtures. The 34 recovered cases exercise genuine local feed-to-reviewed-script behavior on historical synthetic fixtures, not owner-data end-to-end acceptance in R003. Without the separate 093 dependency, five bridge tests skip and the fingerprint unit test runs. Python and new JS syntax checked.

## Work-package tracking

| Gate | State |
|---|---|
| R001 local candidate and R002 durable audit | Existing; regression passed |
| R003 populated bridge | Tested on synthetic populated 014/R001/R002 databases; 58 migrations executed |
| Recovered queue and research API | Registered in isolated runtime; listing and preview tested, full historical lineage integration pending |
| Other recovered modules | Staged source only; not all operationally registered |
| Original 015–030 source and historical populated lineage compatibility | Missing / pending |
| Unified Workbench and durable general-purpose research/render jobs | Partial / pending |
| Stock footage and multilingual composition | Existing isolated 093 code; runtime integration pending |
| Full regression, real owner database/media, Windows/browser, professional voices, live account | Pending |

Existing 55 package acceptance classification (48 integrated-partial, 7 external-blocked) retained. Test cases are not development tasks. No production readiness or publication authorization. Main branch is not advanced by this milestone; exact remote candidate verification is reported separately.
