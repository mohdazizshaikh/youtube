# Phase 15 priorities

| Priority | Gate | Status |
|---|---|---|
| P0 | Phase 14C Windows fix | VERIFIED_HOSTED_CI: run 45640671172; actual Windows owner acceptance pending |
| P0 | Offline bilingual voice QC | VERIFIED_HOSTED_CI: run 45640671172, owner voices pending |
| P0 | Phase 15B gain-only master | VERIFIED_HOSTED_CI run 45647974382; human listening pending |
| P0 | Phase 15B pronunciation coverage | VERIFIED_HOSTED_CI run 45647974382; phonetics and actual pronunciation pending |
| P0 | Phase 15B shared scene timing | VERIFIED_HOSTED_CI run 45647974382; Phase 15C hosted CI green |
| P0 | Phase 15C synchronized audio and captions | VERIFIED_HOSTED_CI run 45649764042; owner listening pending |
| P0 | Pilot render integration | VERIFIED_HOSTED_CI run 45651019863; physical owner acceptance pending |
| P0 | Native Hindi on-screen graphics | Phase 15E hosted CI green; Phase 15F VERIFIED_HOSTED_CI run 45688445729; native reader acceptance pending |
| P1 | Pair disaster recovery | VERIFIED_HOSTED_CI run 45675859895; physical owner restore pending; Phase 15H VERIFIED_HOSTED_CI run 45695488829 |
| P1 | Unified bilingual editorial dashboard | VERIFIED_HOSTED_CI run 45693600947; Phase 15H VERIFIED_HOSTED_CI run 45695488829; Phase 15I VERIFIED_HOSTED_CI run 45697364882; not atomic |
| P1 | Loudness and true peak | VERIFIED_HOSTED_CI run 45693600947; Phase 15H VERIFIED_HOSTED_CI run 45695488829; Phase 15I VERIFIED_HOSTED_CI run 45697364882; Phase 15K VERIFIED_HOSTED_CI run 45699538573 (including Phase 15J STATIC regression); owner listening pending |
| P0 | Real Hindi/English licensed TTS | BLOCKED on owner model, license, native listening and CPU measurement |
| P0 | Real CTC alignment | BLOCKED on acoustic models/reference corpus |
| P0 | Gold-standard pilot | Non-demo narration, graphics, human source/rights review and integration pending |
| P0 | Historical source | Owner offline backup required |
| P1 | Windows actual PC | Physical install, playback and disaster restore pending |
| P1 | Private YouTube | Explicit authorized real-account acceptance required |
| P1 | Automated dubbing | Translation, pronunciation, timing, video output and actual reviewer proof pending |
| P2 | 12 domain OS and GPU | Deferred until pilot acceptance |
| P2 | Analytics and monetization | Real authorized data pending; no revenue claims |

No test count is a count of production features. No production release or actual model acceptance.

Phase 15K paired mix VERIFIED_HOSTED_CI run 45699538573; Phase 15L VERIFIED_HOSTED_CI run 45706454592; Phase 15M VERIFIED_HOSTED_CI run 45713389120; motion pending.

| Gate | Phase 15L status |
|---|---|
| Mixed-production recovery | VERIFIED_HOSTED_CI run 45706454592; parent and original inputs separately retained |
| Native flow diagram | Preview VERIFIED_HOSTED_CI run 45706454592; Phase 15M MP4 integration VERIFIED_HOSTED_CI run 45713389120; native reader acceptance pending |

Phase 15M read-only mixed dashboard VERIFIED_HOSTED_CI run 45713389120; coordinated mixed submissions, motion and real owner acceptance pending.

Phase 15N VERIFIED_HOSTED_CI run 45713882064: standalone native flow motion (all frames compared at 96x96, not full resolution), mixed review transaction, original input re-audit prerequisite. Full motion pilot queue, advanced transitions, owner acceptance and CI pending.

Phase 15N VERIFIED_HOSTED_CI run 45713882064; Phase 15O VERIFIED_HOSTED_CI run 45714585243; Phase 15P VERIFIED_HOSTED_CI run 45715211323 (1379 Linux/819 hashes; 1246 Windows/67 skips). Phase 15O motion review handoff and snapshot/restore candidates; mutable motion review queue, advanced transitions, charts and owner acceptance pending.

Phase 15P bilingual quantitative BAR/LINE preview candidate; scientific/financial chart-to-MP4 integration, advanced transitions, persistent motion queue, source transcription and owner acceptance pending.

Phase 15O VERIFIED_HOSTED_CI run 45714585243 (1298 Linux/815 hashes, 1169 Windows/63 skips). Phase 15Q paired chart-to-MP4 candidate; combined chart dashboard/recovery, animated charts, transitions and owner acceptance pending.

Phase 15R chart-pair backup/restore and read-only chart dashboard candidates. Phase 15P VERIFIED_HOSTED_CI run 45715211323; Phase 15Q Windows 1276/68 skips; Linux and 15R pending at authoring. Animations/transitions, full chart review transaction and mix integration pending; owner acceptance blocked.

Phase 15S source-verified chart review transaction candidate; explicit independent writes and resumable reconciliation. Phase 15P full CI verified; Phase 15Q Windows verified, Linux and 15R pending at authoring. Animation/advanced transitions and owner acceptance pending.

Phase 15T separate bilingual chart value-row motion candidate, full reduced-resolution frame comparison, parent audio/caption preservation; Q Linux/R/S full CI pending at authoring. Advanced smooth transitions, motion editorial/recovery, music integration and owner acceptance pending.

Phase 15Q VERIFIED_HOSTED_CI run 45715678172 (1410 Linux/823 hashes, 1276 Windows/68 skips); R Windows 1324 and S Windows 1369 passed/68 skips each; Linux pending at authoring. Phase 15U paired chart motion editorial handoff candidate; T motion CI, transitions, motion recovery and owner acceptance pending.

Phase 15R VERIFIED_HOSTED_CI run 45716028733 (1458 Linux/828 hashes; 1324 Windows/68 skips). Phase 15V paired chart-motion snapshot candidate; S Linux/T/U pending at authoring. Advanced transitions, persistent motion queue and owner acceptance pending.

Phase 15S VERIFIED_HOSTED_CI run 45716301815 (1503 Linux/832 hashes; 1369 Windows/68 skips). Phase 15W separate chart fade-through-dark transition candidate with exact PTS checks. T/U/V/W CI pending at authoring; motion/transition combination, transition handoff/recovery, owner acceptance pending.

Phase 15X standalone narration compressor/limiter candidate; T Windows 1413/68 skips, U Windows 1453/68 skips (50 warnings each), Linux and V/W pending at authoring. Audio pilot integration, unified motion/transitions and professional owner listening pending.

Phase 15Y paired narration dynamics and exact scene PCM bundle candidate. V Windows 1494 passed/68 skips; T/U/V Linux running, W/X pending at authoring. 48 Pillow deprecation warnings addressed in source; remaining Starlette/ZIP warnings tracked. Mastered-video derivative, combined motion/transitions, full CI and owner acceptance pending.

Phase 15T VERIFIED_HOSTED_CI run 45716580945 (1547 Linux/836 hashes; 1413 Windows/68 skips). U/V/W/X Windows 1453/1494/1549/1616 passed; Linux and Y pending at authoring. Phase 15Z paired mastered MP4 candidate. Mastered review/recovery, unified motion/transition/audio orchestration, owner acceptance pending.

Phase 15U/V VERIFIED_HOSTED_CI runs 45717115545/45717470328 (1587/1628 Linux, 840/844 hashes, 1453/1494 Windows). Y Windows 1660 passed/70 skips/2 warnings, Pillow warning fix verified. W–Z full CI pending at authoring. Phase 16A typed audit/backup DAG candidate; see Phase 16 tracker.

Phase 15W/X/Y/Z VERIFIED_HOSTED_CI (Linux 1683/1751/1796/1816; Windows 1549/1616/1660/1679). Y/Z 2 warnings on both OSes. 16A Windows 1731/72 skips, Linux pending at authoring. 16B typed restore/recovery source candidate; see Phase 16 tracker. Owner acceptance pending.

16A VERIFIED_HOSTED_CI run 45719449499 (1869 Linux/865 hashes; 1731 Windows/72 skips). 16B CI in progress at authoring; 16C resource admission candidate. See Phase 16 tracker.

16B VERIFIED_HOSTED_CI (1909 Linux/869 hashes, 1770 Windows/73 skips); 16C Windows 1821/73 skips; 16D mandatory plan policy and pair audit candidate. See Phase 16 tracker.

## 2026-11-28 — Mass Completion local checkpoint

Verified Phase 16D source ZIP imported locally; baseline manifest 877/877, manifest Git blob matches remote. Phase 16D hosted CI failed on both platforms (1994 Linux passed, 1855 Windows passed/73 skipped; 4 fixture setup errors each). Reproduced and fixed test-specific destination collision without modifying production overwrite rules. See `MASS_COMPLETION_MODE.md`, `MASS_COMPLETION_BACKLOG.md`, and `evidence/MASS_COMPLETION_LOCAL_2026-11-28/REPORT.md` for exact local test results. Six local integrated functional paths: original/mastered V2 render jobs, mastered comparison, coordinated review submission, backup/verify/restore and domain private review export. All 55 candidate packages preserved; no broad requirement marked fully accepted. No remote push or CI trigger; stable main unchanged. Owner voices, acoustic reference, physical Windows, real source/rights/editorial and authorized account acceptance remain open.

Mass Completion full local regression attempt: 1891/2008 collected tests passed across disjoint groups; 117 without final result after intentional session-limit interruption. Targeted integrations passed; no full-suite green claim or remote publication. See local evidence REPORT.md.

## 2026-11-28 — consolidated Launch integration

Prior 2008-test checkpoint remainder 117 passed, completing the disjoint prior inventory. Current consolidated application source: 2037/2037 pytest tests passed in three disjoint local groups (678/594/765; one warning), 55 targeted integration tests, real CPU Studio smoke and 014 record backup/restore passed. Actual Chromium localhost navigation blocked by environment policy; Python 3.12/physical Windows and external/human acceptance remain open. Four new functional paths (Cricket/NFL arithmetic with source-linked claim integration, finance/hardware quote, saved observed analytics comparison). No remote push or CI. All 55 candidate packages retained (13 integration-advanced partial, 32 existing partial, 3 inventory required, 7 external blocked); no broad package accepted. See docs/MASS_COMPLETION_LAUNCH_INTEGRATION.md and docs/evidence/MASS_COMPLETION_LAUNCH_2026-11-28/REPORT.md.

Mass Completion third local candidate: current review-bound owner manual handoff, combined native/chart motion + mastered audio, revisioned channel profile. Targeted integration passed; see docs/MASS_COMPLETION_DELIVERY.md and exact local evidence report. No release, GitHub push, or owner acceptance. Prior evidence preserved.
