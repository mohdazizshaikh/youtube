# R022 — Workbench correction management and clone upgrade (15 December 2026)

Development candidate based on b1b005f0781c5d96c4f2c264a237ae7a6acff336.

## Delivered
- Local Workbench controls stage server-generated scene corrections, load persistent history, download exact candidate ZIPs and prior WAV/SRT, and adopt only a selected current-base candidate with explicit listening, owner and voice-rights attestations. Full hashes are visible. Project changes clear approval and history; stale asynchronous responses are ignored. Adoption refreshes project-bound views. R021 API remains the authoritative validator.
- Separate same-origin JavaScript is registered and copied by the isolated runtime builder. Existing R020 ZIP-only correction remains available.
- Clone upgrade recognizes exact R010/R012/R013/R016 recovery ledgers; reconstructs the trusted prior schema, applies missing R013/R016 and R021 on the clone, verifies all original row fingerprints and target schema, and records R021 in the new marker. Source database is opened read-only and copied using SQLite backup. No in-place upgrade or guessed numbered migrations.

## Verification
30 isolated Python tests passed (10 new ledger recognition/rejection tests, 20 prior R020/R021 core tests). New Workbench JavaScript passed Node syntax check. Exact new file hashes recorded in evidence. Original Increment 093 archive absent; direct Git clone DNS blocked. Full staged clone upgrade, FastAPI route integration, browser interaction, physical Windows and actual owner database acceptance not exercised. Historical audio restoration and archived visual reuse remain pending.

## Tracking
MC-06/07/12/36/37/38/54 remain partial. All 55 historical work packages preserved. No actual publishing or production release. Design choices: explicit clone only, exact prior ledgers, existing bounded candidate history, no automatic reuse of invalidated visual approvals. Stable main unchanged.
