## R037 Workbench checkpoint

R037 Workbench follow-up: current-draft QC now enables four explicit editorial attestations, per-warning acknowledgements and a private receipt download. Project reset and QC refresh clear review state; stale responses are ignored. Server API remains authoritative. No persistent history, derivative approval or publication gate. Source integration only; browser and full runtime tests not executed.

## R037 server-side review checkpoint

R037 follow-up (20 December 2026): current-draft editorial review API implemented at /timeline/editorial-review. QC endpoint returns canonical report SHA-256; review recomputes QC from pinned server media, checks exact hashes and attestations, and rechecks active pins under worker lock. Receipt is private, nonpersistent and does not authorize publication. API source integration not executed in full runtime; UI, persistent history and final derivative review remain pending.

## R037 partial checkpoint

R037 partial (20 December 2026): hash-bound private editorial receipt core implemented; five isolated checks passed using synthetic byte fixtures. No API/UI, authenticated review, persistent history or release gate yet. Full regression unavailable; no publication authority.

# ViralOS — R036 measured media quality control (development candidate)

Analyze current draft or final multilingual delivery with decoded-media loudness, true peak, black/freeze, silence, stream timing and caption readability reports. See [R036 tracker](docs/RECOVERY_INTEGRATION_R036.md).

# ViralOS — R035 unified localized multilingual delivery (development candidate)

Combine reviewed scene graphics, dry or mixed alternate narration, and optional selectable bilingual subtitles in one private derivative. See [R035 tracker](docs/RECOVERY_INTEGRATION_R035.md).

# ViralOS — R034 localized scene graphics (development candidate)

Render reviewed local-language titles and lower thirds onto a private derivative with original audio packet and video frame timing verification. See [R034 tracker](docs/RECOVERY_INTEGRATION_R034.md).

# ViralOS — R033 optional alternate-language audio mixer (development candidate)

Apply bounded voice/music gain, RMS-triggered ducking and sample-peak protection to the alternate track, keeping dry narration and original video/audio intact. See [R033 tracker](docs/RECOVERY_INTEGRATION_R033.md).

# ViralOS — R032 bilingual audio and subtitle delivery (development candidate)

Optional integrated MP4 export adds two selectable subtitle tracks to the verified dual-audio derivative, preserving all audio and video packets. See [R032 tracker](docs/RECOVERY_INTEGRATION_R032.md).

# ViralOS — R031 full-project alternate-language delivery (development candidate)

Assemble reviewed R030 scene ZIPs into exact-duration alternate WAV, SRT/WebVTT and optional selectable dual-audio MP4. Original media remain unchanged. See [R031 tracker](docs/RECOVERY_INTEGRATION_R031.md).

# ViralOS — R030 speech review and dubbed-scene preparation (development candidate)

Compare local ASR word results to a supplied spoken reference, preserve reference text on an exact normalized match, and prepare alternate-language PCM scene candidates with exact duration and provenance. See [R030 tracker](docs/RECOVERY_INTEGRATION_R030.md).

# ViralOS — R029 local speech word-time suggestions (development candidate)

Optional administrator-configured local Faster-Whisper inference proposes word timestamps and scene caption groups for manual review. Model weights and dependency are not bundled; no forced alignment or professional TTS acceptance claimed. See [R029 tracker](docs/RECOVERY_INTEGRATION_R029.md).

# ViralOS — R028 multi-cue subtitle studio (development candidate)

Edit, split and merge multiple scene-bounded captions, preview unsaved cues, preserve text across speech correction, and deliver SRT/WebVTT or selectable MP4 subtitles. See [R028 tracker](docs/RECOVERY_INTEGRATION_R028.md).

# ViralOS — R027 selectable embedded subtitle export (development candidate)

Export a private MP4 derivative with a Hindi or English language-tagged selectable subtitle track, verifying copied audio/video packets and round-trip caption cues. Original draft and sidecar delivery remain intact. See [R027 tracker](docs/RECOVERY_INTEGRATION_R027.md).

# ViralOS — R026 correction-aware captions and private delivery (development candidate)

Spoken-text correction preserves saved caption text and proportionally retimes cues inside measured scenes. Explicit caption review is required for new correction adoption. Download the exact current draft with SRT, WebVTT and integrity manifest from the timeline. See [R026 tracker](docs/RECOVERY_INTEGRATION_R026.md).

# ViralOS — R025 measured timeline and editable caption studio (development candidate)

Inspect exact current narration/video, seek measured scenes, edit scene-bounded caption text and timing and save reviewed revisions with unchanged audio and preserved history. Captions remain separate SRT/WebVTT, not burned into MP4. See [R025 tracker](docs/RECOVERY_INTEGRATION_R025.md).

# ViralOS — R024 batch visual recovery and corrected draft preview (development candidate)

Recover multiple archived visuals with fresh individual rights reviews, optionally queue an explicitly approved local render in the same transaction, and play the current private draft using its exact receipt. See [R024 tracker](docs/RECOVERY_INTEGRATION_R024.md).

# ViralOS — R023 reviewed historical narration and visual recovery (development candidate)

Restore exact historical narration as a new active revision; archive current media and reassign reviewed historical visuals with new rights confirmation. Existing render queue requires fresh approval. See [R023 tracker](docs/RECOVERY_INTEGRATION_R023.md).

# ViralOS — R022 Workbench correction management and clone upgrade (development candidate)

Stage, download, explicitly review and adopt persistent narration corrections from the local Workbench. The stopped-runtime clone upgrade now recognizes exact R010/R012/R013/R016 ledgers and targets R021. See [R022 tracker](docs/RECOVERY_INTEGRATION_R022.md).

# ViralOS — R021 persistent reviewed narration correction (development candidate)

New isolated runtime API stages and downloads exact corrections, then adopts reviewed candidates atomically with media history and stale-job cancellation. Existing R016 databases require a future verified upgrade. See [R021 tracker](docs/RECOVERY_INTEGRATION_R021.md).

# ViralOS — R020 single-scene narration correction candidate

Regenerate one scene's spoken text with the same local voice, preserve other PCM samples and rebuild original caption timing. Download a private candidate ZIP; active media stays unchanged. See [R020 tracker](docs/RECOVERY_INTEGRATION_R020.md).

# ViralOS — R019 scene narration audition (development candidate)

Listen to exact saved narration scene clips in the recovery Workbench. PCM hashes and current narration pin are checked; playback does not confer editorial approval. See [R019 tracker](docs/RECOVERY_INTEGRATION_R019.md).

# ViralOS — R018 reviewed multilingual voice profiles

Configure optional trusted per-locale JSON voice settings and pronunciation mappings. Inspect exact original/spoken scene text before approving narration; preserve original captions and measured scene timing. See [R018 tracker](docs/RECOVERY_INTEGRATION_R018.md).

# ViralOS — R017 reviewed local audio mastering

Opt in to stereo mastered narration, optionally with a short owner-original/licensed PCM WAV music loop. The queue and pipeline bind exact audio inputs; final AAC loudness and true peak are measured before replacing a draft. See [R017 tracker](docs/RECOVERY_INTEGRATION_R017.md).

# ViralOS — R016 non-destructive multi-version rendering

Review current draft receipt and input snapshot, choose a different profile, and queue a new render version. Old MP4 remains current until successful atomic replacement; historical downloads are preserved. Clone-upgrade R010/R012/R013 staged databases; see [R016 tracker](docs/RECOVERY_INTEGRATION_R016.md).

# ViralOS — R015 Full HD motion composition

Choose the fourth reviewed profile for centered still-image zoom and narration-preserving freeze-frame dissolves. Existing R013 schema and legacy approval hashes retained. See [R015 tracker](docs/RECOVERY_INTEGRATION_R015.md).

# ViralOS — R014 Full HD visual production

Choose preview, Full HD fit or Full HD cinematic crop/fades on the next reviewed render. Existing R013 schema and legacy job hashes retained. 69 distinct focused tests passed. See [R014 tracker](docs/RECOVERY_INTEGRATION_R014.md).

# ViralOS — R013 staged runtime upgrade and larger stock replacements

Copy-upgrade exact R010/R012 staged databases, retain existing SQLite rows and BLOBs, and acquire reviewed stock replacements up to 8 MiB. 65 distinct focused cases passed; provider mocked, actual FFmpeg. See [R013 tracker](docs/RECOVERY_INTEGRATION_R013.md).

# ViralOS — R012 approved pipeline checkpoints

Persistent exact-input narration/render approvals, atomic worker job materialization and project pipeline status. 61 distinct focused cases passed; human rights/review gates and no publication retained. See [R012 tracker](docs/RECOVERY_INTEGRATION_R012.md).

# ViralOS — R011 approved-job orchestration

Bounded local worker polling and project-scoped dispatch for previously approved narration/render jobs, with interrupted-job reconciliation. 59 distinct focused cases passed; no automatic approvals, retries or publication. See [R011 tracker](docs/RECOVERY_INTEGRATION_R011.md).

# ViralOS — R010 opt-in stock acquisition and visual revision

Opt-in Pexels search and reviewed CDN acquisition, local scene replacement, immutable archived inputs/drafts and render invalidation. 55 focused tests passed; provider responses mocked, real credentials and full acceptance pending. See [R010 tracker](docs/RECOVERY_INTEGRATION_R010.md).

# ViralOS — R009 rights-aware stock suggestions

Import supplied Pexels photo/video result JSON, rank per narrated scene, review rights and assign local media with immutable discovery provenance. 44 focused tests passed. Offline intake only; live provider search/download, independent licence verification and release acceptance pending. See [R009 tracker](docs/RECOVERY_INTEGRATION_R009.md).

# ViralOS — R008 durable local production

Queue exact reviewed narration/render commands, then explicitly dispatch, cancel, retry or reconcile interrupted jobs through the isolated Workbench. 37 focused tests passed; no unattended worker or publication authority. See [R008 tracker](docs/RECOVERY_INTEGRATION_R008.md).

# ViralOS — R007 local mixed-media narrated draft

Assign owner-original/licensed image and MP4 assets to reviewed narrated scenes and render a local H.264/AAC draft with measured PCM timing, full decode and hash verification. 33 focused cases passed; no automatic stock discovery, durable render queue or publication authorization. See [R007 tracker](docs/RECOVERY_INTEGRATION_R007.md).

# ViralOS — R006 fresh project and measured local narration

Fresh manual projects and opt-in local scene narration with measured PCM timing and SRT are available in the isolated recovery runtime. 35 focused tests passed; eSpeak preview speech and synthetic Piper CLI protocol verified, no professional voice or publication acceptance. See [R006 tracker](docs/RECOVERY_INTEGRATION_R006.md).

# ViralOS — R005 reviewed script to draft scenes

The isolated recovery runtime now assembles exact R004 reviewed first scripts into claim-linked canonical draft scenes, with estimated timing, owner confirmation and verified readback. 34 focused tests passed; no publication authority. See [R005 tracker](docs/RECOVERY_INTEGRATION_R005.md). Exact Increment 093 remains separate; full acceptance pending.

---

# ViralOS — Recovery R004: fresh project research to reviewed script

The isolated R003 runtime now supports offline owner-supplied RSS/Atom intake, exact evidence attachment, claim review and a first canonical script for existing manual projects without historical upload lineage. No external model, translation or publication. See [R004 engineering tracker](docs/RECOVERY_INTEGRATION_R004.md).

---

# ViralOS — Recovery R003: isolated populated production runtime

Build a separate verified Increment 093 database clone, inspect the recovered production queue and preview local RSS/Atom feeds. Only offline allowlisted routes are active. Original missing migrations and full integration remain open. See [R003 engineering tracker](docs/RECOVERY_INTEGRATION_R003.md).

---

# ViralOS — Recovery R002: durable local preview audit

Project-scoped durable queue for localized MP4 technical verification, manual execution, lease fencing, bounded retries and Workbench controls. No remote action. See [R002 implementation and tracking](docs/RECOVERY_INTEGRATION_R002.md). Original missing migrations and Increment 093 operational integration remain open.

---

# ViralOS — Recovery integration R001 (local candidate)

Reconstructed shared UTC clock and local-only localized review candidate/export workflow, plus isolated Increment 093 import and migration probe. Original migrations 015–030 remain missing. No publication authorization. See [engineering report](docs/RECOVERY_INTEGRATION_R001.md).

---

# ViralOS — consolidated source recovery candidate (2026-12-13)

Both existing development branches are reconciled in this recovery candidate. See [source recovery and remaining gaps](docs/SOURCE_RECOVERY_2026-12-13.md) and [preserved Creative Director documentation](recovery/CREATIVE_DIRECTOR_PHASE14T_README.md). This is not the complete Increment 093 application; main remains unchanged, combined acceptance pending.

---

# ViralOS — Mass Completion: consolidated delivery integration

Three new locally tested integrations: owner-attested reviewed manual handoff, combined verified native/chart motion and mastered narration, and revisioned Launch channel profiles. 2076 collected test IDs covered across partitioned runs plus affected-file reruns (not one final-tree full-suite run). No production approval, remote push or CI trigger. See [delivery guide](docs/MASS_COMPLETION_DELIVERY.md), [backlog](docs/MASS_COMPLETION_BACKLOG.md), and [evidence](docs/evidence/MASS_COMPLETION_DELIVERY_2026-11-28/REPORT.md). Target Python 3.12, browser, Windows and external acceptance remain open.

---

# ViralOS — Mass Completion: consolidated Launch integration

Prior 2008-test checkpoint remainder 117 passed, completing the disjoint prior inventory. Current consolidated application source: 2037/2037 pytest tests passed in three disjoint local groups (678/594/765; one warning), 55 targeted integration tests, real CPU Studio smoke and 014 record backup/restore passed. Actual Chromium localhost navigation blocked by environment policy; Python 3.12/physical Windows and external/human acceptance remain open. Four new functional paths (Cricket/NFL arithmetic with source-linked claim integration, finance/hardware quote, saved observed analytics comparison). No remote push or CI. All 55 candidate packages retained (13 integration-advanced partial, 32 existing partial, 3 inventory required, 7 external blocked); no broad package accepted. See docs/MASS_COMPLETION_LAUNCH_INTEGRATION.md and docs/evidence/MASS_COMPLETION_LAUNCH_2026-11-28/REPORT.md.

---

# ViralOS — Mass Completion Mode (local checkpoint)

Completion-first development, not a production release. The commit-pinned Phase 16D source was verified locally, its fixture regression corrected, and the existing CPU workflow extended to actual bilingual/mastered rendering, mastered editorial comparison/transaction/recovery, and private review ZIP export. See [operating charter](docs/MASS_COMPLETION_MODE.md), [55-package backlog](docs/MASS_COMPLETION_BACKLOG.md) and [local regression evidence](docs/evidence/MASS_COMPLETION_LOCAL_2026-11-28/REPORT.md). All normative requirements and previous evidence preserved. No remote publication, owner acceptance or production readiness claim.

---

# ViralOS — Phase 16D: mandatory workflow policy and pair audits

Phase 16B verified CI: Linux 1909 passed/869 hashes; Windows 1770 passed/73 skipped. Phase 16C Windows 1821 passed/73 skipped, Linux pending at authoring. Phase 16D adds V2 plan-bound resource admission and original/mastered bilingual read-only audit adapters. See [operator guide](docs/PHASE16D_POLICY_AND_PAIR_ADAPTERS_2026-11-26.md) and [Phase 16 tracker](docs/PRIORITY_TRACKER_2026-11-26_PHASE16.md). New CI pending; no release authority.

---

# ViralOS — Phase 16C: pinned resource admission

Phase 16A verified hosted CI: Linux 1869 passed/865 hashes; Windows 1731 passed/72 skipped; two warnings each. 16B CI running at authoring. 16C adds opt-in pinned CPU/RAM/disk and artifact-budget admission for local workflow steps, before intent and before dispatch. See [operator guide](docs/PHASE16C_RESOURCE_ADMISSION_2026-11-26.md) and [Phase 16 tracker](docs/PRIORITY_TRACKER_2026-11-26_PHASE16.md). New CI pending; no hard quotas or release authority.

---

# ViralOS — Phase 16B: typed restore and explicit workflow recovery

Phase 15Z verified hosted CI: Linux 1816 passed/860 hashes, Windows 1679 passed/71 skipped; two warnings each. Phase 16A Windows 1731 passed/72 skipped; Linux pending at authoring. Phase 16B adds typed snapshot restore and independently pinned interrupted-job reconciliation, without repeating production writes. See [operator guide](docs/PHASE16B_WORKFLOW_RECOVERY_2026-11-26.md) and [Phase 16 tracker](docs/PRIORITY_TRACKER_2026-11-26_PHASE16.md). New CI pending; no release authority.

---

# ViralOS — Phase 16A: local production workflow foundation

Phase 15U/V verified Linux 1587/1628 passed and Windows 1453/1494 passed. Phase 15Y Windows 1660 passed/70 skipped, warnings reduced 50 to 2. W–Z full CI pending at authoring. Phase 16A adds a bounded typed audit/backup DAG with explicit checkpointed execution and fresh prerequisite verification. See [operator guide](docs/PHASE16A_LOCAL_PRODUCTION_WORKFLOW_2026-11-26.md) and [Phase 16 tracker](docs/PRIORITY_TRACKER_2026-11-26_PHASE16.md). New CI pending; no release authority.

---

# ViralOS — Phase 15Z: paired mastered video candidate

Phase 15T verified hosted CI: Linux 1547 passed/836 hashes; Windows 1413 passed/68 skipped. U/V/W/X Windows passed; Linux and Y pending at authoring. Phase 15Z adds separate paired mastered-narration MP4 derivatives from pinned original bilingual pilots. See [operator guide](docs/PHASE15Z_MASTERED_VIDEO_2026-11-26.md). New CI pending; no release authority.

---

# ViralOS — Phase 15Y: bilingual narration dynamics bundle

Phase 15V Windows 1494 passed/68 skipped; T/U/V Linux running at authoring. Phase 15Y adds paired scene-frame-bound narration mastering using independent source pins and shared loudness targets, exact PCM reassembly and receipt verification. Corrected Pillow test deprecation without warning suppression. See [operator guide](docs/PHASE15Y_BILINGUAL_DYNAMICS_2026-11-26.md). New CI pending; no release authority.

---

# ViralOS — Phase 15X: bounded narration dynamics

Phase 15S verified CI: Linux 1503 passed/832 hashes; Windows 1369 passed/68 skipped. T/U Windows 1413/1453 passed (68 skipped each); Linux and V/W pending at authoring. Phase 15X adds separate pinned offline compressor, bounded makeup gain, lookahead sample-peak limiter and true-peak remeasurement. See [operator guide](docs/PHASE15X_NARRATION_DYNAMICS_2026-11-26.md). New CI pending; no publication authority.

---

# ViralOS — Phase 15W: chart scene transitions

Phase 15S verified CI: Linux 1503 passed/832 hashes; Windows 1369 passed/68 skipped. T/U/V CI pending at authoring. Phase 15W adds separate chart-pair fade-through-dark transitions with original audio/captions, all-frame 96x96 diagnostic and exact presentation timestamp grid checks. See [operator guide](docs/PHASE15W_CHART_TRANSITIONS_2026-11-26.md). New CI pending. No release authority.

---

# ViralOS — Phase 15V: chart-motion recovery

Phase 15R verified CI: Linux 1458 passed/828 hashes; Windows 1324 passed/68 skipped. Phase 15S Windows 1369 passed/68 skipped; Linux and T/U pending at authoring. Phase 15V adds independently pinned chart-motion and editorial handoff snapshots and fresh restore. See [operator guide](docs/PHASE15V_CHART_MOTION_RECOVERY_2026-11-26.md). New CI pending; no release authority.

---

# ViralOS — Phase 15U: chart motion editorial handoff

Phase 15Q verified hosted CI: Linux 1410 passed/823 hashes; Windows 1276 passed/68 skipped. Phase 15R Windows 1324 passed, Phase 15S Windows 1369 passed (68 skipped each); Linux pending at authoring. Phase 15U adds independent bilingual chart-motion review packets and explicit 13-check scene evaluation. See [operator guide](docs/PHASE15U_CHART_MOTION_EDITORIAL_2026-11-26.md). New CI pending; no publishing or merge.

---

# ViralOS — Phase 15T: bilingual chart value-row motion

Phase 15P verified CI: Linux 1379 passed/819 hashes; Windows 1246 passed/67 skipped. Phase 15Q Windows 1276 passed/68 skipped; Q Linux/R/S full CI pending at authoring. Phase 15T adds separate paired value-row highlight motion candidates, all-frame reduced-resolution diagnostics and unchanged parent decoded audio/captions. See [operator guide](docs/PHASE15T_CHART_MOTION_2026-11-26.md). New CI pending; stable main preserved. No publishing.

---

# ViralOS — Phase 15S: source-verified chart editorial transactions

Phase 15P verified CI: Linux 1379 passed/819 hashes; Windows 1246 passed/67 skipped. Phase 15Q Windows 1276 passed/68 skipped; Linux and 15R pending at authoring. Phase 15S adds distinct source-verified chart review transaction plans, explicit independent writes and resumable reconciliation. See [operator guide](docs/PHASE15S_CHART_TRANSACTIONS_2026-11-26.md). New CI pending; main preserved. No release authority.

---

# ViralOS — Phase 15R: chart recovery and editorial comparison

Phase 15P Windows 1246 passed/67 skipped; Linux and Phase 15Q pending at authoring. Phase 15R adds paired chart snapshot/restore and a read-only chart editorial dashboard, with original inputs independently retained. See [operator guide](docs/PHASE15R_CHART_RECOVERY_AND_REVIEW_2026-11-26.md). New CI pending. Main preserved; no release authority.

---

# ViralOS — Phase 15Q: bilingual chart-to-video derivatives

Phase 15O verified CI: Linux 1298 passed/815 hashes; Windows 1169 passed/63 skipped. Phase 15P Windows 1246 passed/67 skipped; Linux in progress at authoring. Phase 15Q adds separately pinned bilingual static chart pilot children preserving original narration, source declarations and timing with fresh editorial queues. See [operator guide](docs/PHASE15Q_CHART_VIDEO_2026-11-26.md). New CI pending; no release authority.

---

# ViralOS — Phase 15P: bilingual data visualization

Phase 15N verified CI: Linux 1252 passed/810 hashes; Windows 1123 passed/63 skipped. Phase 15O Windows 1169 passed/63 skipped; Linux in progress at authoring. Phase 15P adds standalone pinned bilingual BAR/LINE previews with fixed-point values, numeric X geometry, signed zero-baseline bars, source pin and exact rerender verification. See [operator guide](docs/PHASE15P_BILINGUAL_DATA_VISUALIZATION_2026-11-26.md). New CI pending; no release authority.

---

# ViralOS — Phase 15O: motion editorial handoff and recovery

Phase 15M verified CI: Linux 1209 passed/805 hashes; Windows 1080 passed/63 skipped. Phase 15N Windows 1123 passed/63 skipped; Linux in progress at authoring. Phase 15O adds independent pinned motion editorial handoff, explicit checklist evaluation and candidate/handoff snapshot restore. See [operator guide](docs/PHASE15O_MOTION_EDITORIAL_AND_RECOVERY_2026-11-26.md). New CI pending; stable main preserved. No publication authority.

---

# ViralOS — Phase 15N: native flow motion and mixed editorial transactions

Phase 15M CI pending at authoring. Phase 15N adds a separate step-highlight motion preview with all-frame low-resolution comparison and parent audio equality, plus distinct mixed-review resumable transaction CLI. See [operator guide](docs/PHASE15N_MOTION_AND_MIXED_TRANSACTIONS_2026-11-26.md). New CI pending; main preserved. No publishing.

---

# ViralOS — Phase 15M: native flow MP4 and mixed editorial review

Phase 15L verified CI: Linux 1156 passed/801 hashes; Windows 1028 passed/62 skipped. Phase 15M integrates pinned native Hindi flow diagrams into a separate native pilot and adds read-only mixed-production editorial dashboard. See [operator guide](docs/PHASE15M_NATIVE_FLOW_VIDEO_AND_MIX_REVIEW_2026-11-26.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; main preserved. No release authority.

---

# ViralOS — Phase 15L: paired mixed recovery and native flow preview

Phase 15K verified CI: Linux 1103 passed/796 hashes; Windows 977 passed/60 skipped. Phase 15L adds paired mixed-production snapshot/restore and a standalone pinned Devanagari three-step flow diagram preview. See [operator guide](docs/PHASE15L_MIX_RECOVERY_AND_NATIVE_FLOW_2026-11-26.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; main preserved. No publication authorization.

---

# ViralOS — Phase 15K: paired mixed production and scene-sync correction

Phase 15J CI had one Linux STATIC acoustic audit failure (1052 passed); Windows 928 passed/59 skipped. Phase 15K adds narrowly bounded periodic-lag ambiguity handling and paired mixed production build/verify. See [operator guide](docs/PHASE15K_PAIRED_MIX_AND_SYNC_2026-11-26.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; do not merge until green. No publication authority.

---

# ViralOS — Phase 15J: production audio mix derivative

Phase 15I verified CI: Linux 999 passed/788 hashes; Windows 876 passed/57 skipped (run 45697364882). Phase 15J integrates static or dynamic ducked music into a separate pinned MP4 pilot with identical scene timings, boards and captions, a fresh queue, and decoded-audio QC. See [operator guide](docs/PHASE15J_PRODUCTION_MIX_PILOT_2026-11-26.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; main preserved. No publication authority.

---

# ViralOS — Phase 15I: dynamic ducking and recoverable editorial transactions

Phase 15H verified CI: Linux 940 passed/783 hashes; Windows 819 passed/55 skipped. Phase 15I adds immutable dual-review transaction planning/reconciliation and explicit resumable independent writes, plus bounded RMS-driven music ducking. See [operator guide](docs/PHASE15I_DUCKING_AND_REVIEW_TRANSACTION_2026-11-26.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; main preserved. No atomic cross-database claim or publication authority.

---

# ViralOS — Phase 15H: native pilot recovery, review preflight and audio mix

Phase 15G verified CI: Linux 878 passed/777 hashes; Windows 759 passed/53 skipped. Phase 15H adds three-child native production snapshot/restore, dual editorial preflight (read-only), and pinned narration/music mixing with measured peak QC. See [operator guide](docs/PHASE15H_NATIVE_RECOVERY_AND_MIX_2026-11-26.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; main preserved. No publication authorization.

---

# ViralOS — Phase 15G: private bilingual dashboard and loudness QC

Phase 15F verified CI: Linux 806 passed/771 hashes; Windows 689 passed/51 skipped. Phase 15G adds a read-only loopback bilingual comparison dashboard and FFmpeg loudness/true-peak measurement with bounded gain-only mastering. See [operator guide](docs/PHASE15G_EDITORIAL_AND_LOUDNESS_2026-11-26.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; main preserved. No publication authorization.

---

# ViralOS — Phase 15F: native Hindi video derivative

Phase 15E verified CI: Linux 761 passed/767 hashes; Windows 645 passed/50 skipped. Phase 15F adds explicit pinned-font native Hindi text-card MP4 rendering with a new review queue, preserved parent pair, and fresh derivative verification. See [operator guide](docs/PHASE15F_NATIVE_HINDI_DERIVATIVE_2026-11-26.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; stable main preserved. Native reader review and actual voices still required.

---

# ViralOS — Phase 15E: paired recovery and Hindi typography preview

Phase 15D verified hosted CI: Linux 694 passed/761 hashes; Windows 581 passed/47 skipped. Added paired snapshot/restore and standalone pinned-font Devanagari RAQM preview; existing video storyboard remains ASCII-only. See [operator guide](docs/PHASE15E_VISUAL_PREFLIGHT_AND_PAIR_RECOVERY_2026-11-25.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; stable main preserved; no publication authority.

---

# ViralOS — Phase 15D: automated bilingual pilot candidate

Phase 15C CI verified: Linux 636 passed, 757 hashes; Windows 524 passed, 46 skipped. Phase 15D connects pinned bilingual audio and scene captions to two private CPU pilot renders and independent editorial queues, with pair-level fresh audits. Existing visual text renderer remains ASCII-only. See [operator guide](docs/PHASE15D_BILINGUAL_PILOT_2026-11-25.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; stable main preserved. No publication authority.

---

# ViralOS — Phase 15C: synchronized bilingual audio candidate

Phase 15B CI verified: Linux 563 passed, 753 hashes; Windows 451 passed, 46 skipped. Phase 15C creates two equal-duration PCM masters, padded scene WAVs, scene-level WebVTT and deterministic fresh-verifiable bundle. No actual speech/translation/word alignment verification or automatic video rendering. See [operator guide](docs/PHASE15C_BILINGUAL_COMPOSITION_2026-11-25.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; main preserved.

---

# ViralOS — Phase 15B: offline narration preparation candidate

Phase 14C/15 CI green: Linux 486 passed, 749 package hashes; Windows 374 passed, 46 skipped. Added gain-only PCM mastering, owner-declared pronunciation glossary coverage, and hash-bound bilingual scene timing proposal. No TTS, ASR, true-peak/LUFS mastering, automatic dubbing or publishing authority. See [operator guide](docs/PHASE15B_NARRATION_PREPARATION_2026-11-25.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; stable main preserved.

---

# ViralOS — Phase 14C / 15: recovery stabilization and offline narration QC

Phase 14B Linux: 414 tests passed and 744 package hashes verified; Windows failed. Phase 14C repairs launcher syntax and CI exit propagation. Phase 15 adds hash-bound offline Hindi/English narration diagnostics (not professional voice certification). See [implementation guide](docs/PHASE15_NARRATION_QC_2026-11-25.md), [recovery tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE14.md) and [Phase 15 tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE15.md). New CI pending; main preserved.

---

# ViralOS — Phase 14B: pilot recovery candidate

Phase 14 Linux and Windows CI passed (run 45500025508). New bounded offline pilot snapshot and restore with separate trusted pins, fresh media audits and Windows resume preflight; no overwrite or publication authority. See [snapshot operator guide](docs/PHASE14B_PILOT_SNAPSHOT_RECOVERY_2026-11-25.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE14.md). New CI and physical Windows acceptance pending.

---

# ViralOS — Phase 14: stopped pilot-run integrity candidate

New read-only preflight checks pinned pilot artifacts, review packet/template/catalog and queue consistency; default mode re-runs the existing media audit. No publication authority or owner-machine acceptance. See [operator guide](docs/PHASE14_PILOT_RUN_INTEGRITY_2026-11-25.md) and [priority tracker](docs/PRIORITY_TRACKER_2026-11-25_PHASE14.md). Phase 13 launcher remains unchanged pending integration verification.

---

# ViralOS — Phase 13: production-readiness candidate

Start with the [Windows setup and pilot guide](docs/PHASE13_DEPLOYMENT_AND_PILOT_2026-11-24.md). Assisted setup and pilot launch wrappers require trusted Python 3.12, FFmpeg and owner approval for dependency installation. One source-linked technical pilot is rendered and queued for review; no publishing permission. See [exit gates](docs/PRIORITY_TRACKER_2026-11-24_PHASE13.md).

---

# ViralOS — Phase 12: local editorial browser console

Opt-in loopback-only browser interface for configured drafts, fresh technical audit, verified MP4 bytes, scene checklist submission and durable review history. No arbitrary path API or publishing permission. See [operator guide](docs/PHASE12_LOCAL_REVIEW_CONSOLE_2026-11-24.md) and [remaining gates](docs/PRIORITY_TRACKER_2026-11-24_PHASE12.md).

---

# ViralOS — Phase 11: durable private editorial review queue

Offline SQLite review queue with fresh media audits, immutable draft pins, transactional review revisions, duplicate/stale submission rejection, and privacy-minimized history. Synthetic demos remain blocked; the queue never authorizes publication. See [operator guide](docs/PHASE11_DURABLE_REVIEW_QUEUE_2026-11-24.md) and [remaining gates](docs/PRIORITY_TRACKER_2026-11-24_PHASE11.md).

---

# ViralOS — Phase 10: editorial review handoff

Offline hash-bound review packets and per-scene source, narration, visual, rights, originality and caption self-attestations. Synthetic demos cannot complete the editorial checklist; no publication permission or independent reviewer verification is implied. See [operator guide](docs/PHASE10_DOMAIN_EDITORIAL_HANDOFF_2026-11-24.md) and [remaining gates](docs/PRIORITY_TRACKER_2026-11-24_PHASE10.md).

---

# ViralOS — Phase 9: independent domain draft media audit

Phase 9 fixes short-scene AAC truncation and adds a local pinned-manifest auditor that reconstructs narration and captions and checks sampled decoded audio/visual conformance. **No publishing permission, factual clearance or professional voice acceptance is implied.** See [Phase 9 operator guide](docs/PHASE9_DRAFT_MEDIA_AUDIT_2026-11-24.md) and [remaining gates](docs/PRIORITY_TRACKER_2026-11-24_PHASE9.md).

---

# ViralOS — Phase 6: offline narration-in-render integrity & localhost browser boundary

The bilingual owner-delivery audit now compares decoded MP4 audio with each **hash-bound, reviewed source WAV** using bounded correlation, and fails closed if audio is absent or inconsistent. AAC/mixing may cause false negatives: **this does not recognize speech, certify a speaker, prove every word, or replace human listening**. The local-only FastAPI UI also rejects DNS-rebound Host headers and foreign browser Origin/Fetch-Metadata requests. These are safety controls, not a password/authentication system against local malware.

See [Phase 6 implementation and test limits](docs/PHASE6_MEDIA_AUDIO_AND_LOCALHOST_SECURITY_2026-11-24.md) and [remaining engineering gates](docs/PRIORITY_TRACKER_2026-11-24_PHASE6.md). No external YouTube upload or voice-model download was performed. The suspended GitHub account remains untouched.

---

# ViralOS — 24 November 2026 Phase 5: owner-only acceptance evidence

**Active repository:** `mohdazizshaikh/youtube`, not the suspended former account. Phase 5 adds **offline** voice listening self-attestation, bilingual original-video artifact inspection, and read-only PRIVATE YouTube Studio evidence linkage, plus strict SRT timing and exact voice-to-reviewed-script checks. These are **technical operator gates, not independent proof of real human review, voice licensing, live OAuth, or permission to upload**. Source records, licenses, models, reviewer notes and account secrets must remain outside Git and outside any public report.

Read [Phase 5 owner instructions](docs/PHASE5_OWNER_AUDIO_BILINGUAL.md), [acceptance evidence guide](docs/PHASE5_EVIDENCE_AND_LIMITATIONS_2026-11-24.md) and [updated priority tracker](docs/PRIORITY_TRACKER_2026-11-24_PHASE5.md). Run `python -m pytest -q` and `python tools/verify_package.py` after extraction.

---

# ViralOS — 24 November 2026 Phase 3: CTC provenance, timing benchmark & no-duplicate upload recovery

**New repo only:** `mohdazizshaikh/youtube`; older suspended account never accessed. This is an incremental engineering checkpoint built on 634-file Phase 2. Real voice/acoustic models, owner Windows machine and owner YouTube OAuth are **NOT provided**; no live publishing, automatic Hindi/English dubbing or GPU inference is claimed.

New offline-only code: verify SHA-256 and explicit owner-rights declarations for **every local CTC model file** before optional inference; measure real/reference word alignment *when owner supplies both sets of timestamps*; reconcile a `REMOTE_UNKNOWN` PRIVATE upload only after exact read-only owner-channel verification plus Studio confirmation (never re-upload); harden backup ZIP extraction against unsafe Windows device/ADS paths. Additive SQLite migration `013`, without modifying older SQL.

Read [M2.4 model and benchmark guide](docs/M24_CTC_PROVENANCE_AND_BENCHMARK.md), [M3.2 remote-unknown recovery](docs/M32_REMOTE_UNKNOWN_RECOVERY.md) and [Phase 3 engineering gates](docs/PHASE3_ENGINEERING_GATES_2026-11-24.md).

---

# ViralOS — 24 November 2026 Phase 2: Offline Production Safety & Localized CPU Preview

**Safe destination:** `mohdazizshaikh/youtube` only; no operations involving the old suspended GitHub account. **Owner real-account, licensed models and target Windows PC still NOT accepted.**

New: *real CPU-rendered* multilingual technical MP4 preview from a human-reviewed localized script, owner-attested WAV, exact matching localized on-screen headings and owner-timed captions; SQLite migration `012`. **Not automatic TTS/dubbing or publication.** PRIVATE YouTube upload execution now requires a *current M2.6 editorial signoff*, even with OAuth and opt-in enabled. Isolated no-network backup/restore drills, Windows owner-run acceptance harness, Windows CI contract job, and a 24-video twelve-domain acceptance matrix are included.

Read [Phase 2 engineering evidence](docs/ENGINEERING_GATES_2026-11-24_PHASE2.md), [Phase 2 remaining-work tracker](docs/PRIORITY_TRACKER_2026-11-24_PHASE2.md), and [24-domain-video acceptance matrix](docs/DOMAIN_24_VIDEO_RELEASE_MATRIX.json). These are bounded tested increments, **not** complete professional voices, 12 full autonomous domain systems, real YouTube uploads, or licensed GPU video generation.

---

# ViralOS — 24 November 2026 Offline Engineering Update

**New repo only:** `mohdazizshaikh/youtube`. The suspended previous account was never contacted.

New code adds **12 domain-specific research metadata adapters**, **human-reviewed Hindi/English/Hinglish localization records**, an **independent source/media/editorial checklist**, **offline owner-backup reconciliation**, **GPU model routing contract (dry-run only)** and **observational retention-to-scene mapping**. See [November 24 Engineering Gates](docs/ENGINEERING_GATES_2026-11-24.md), [priority tracker](docs/PRIORITY_TRACKER_2026-11-24.md) and [changelog](CHANGELOG.md).

**Not production-complete:** no full natural voice or translation system, no real local GPU generation, no live YouTube private upload or owner-Windows validation, no demonstrated 144 runnable AI experts. The additional review layers do not bypass existing source, rights, voice, final-render or upload approval gates. A locally declared Analytics source is not independently authenticated.

---

# ViralOS M2.4 / M3.2 / M4 Engineering Increment — 23 November 2026

**Status:** Implemented and locally tested code increment, **NOT** live-account/production acceptance. The repository was recovered from archived sources without accessing the suspended former account. Original releases remain in `recovery/original-artifacts/`.

- [M2.4 offline Hindi/English CTC alignment + owner review, M3.2 read-only private YouTube verification and Windows acceptance instructions](docs/M24_M32_ENGINEERING_HANDOFF.md)
- [Exact completed, planned and blocked work](docs/PRIORITY_TRACKER_2026-11-23.md)
- M2.4 backend: `app/m24_audio.py`, `app/m24_routes.py`, `sql/009_m24_alignment.sql`, optional `tools/m24_align_local.py` and `tools/m24_voice_preflight.py`; **no pretrained model included**.
- M3.2 read-only owner tool: `tools/m32_private_acceptance.py`. It cannot upload or publish video and requires separate owner OAuth on the owner's machine.
- Windows read-only preflight `tools/windows_acceptance.ps1`; local-only verified SQLite/outputs backup `tools/offline_backup_restore.py`.
- `python -m pytest -q` and `python tools/verify_package.py` check the new package. `BUILD_REPORT.json` is retained as an older historical checkpoint; new evidence in `ENGINEERING_REPORT_2026-11-23.json`.

---

# ViralOS Launch M0–M3 + M2.2 / M3 Private Upload v0.5

This ZIP contains **runnable Python/FastAPI application code** plus the canonical Launch v3 specification snapshot, Windows scripts, optional research and narration connectors, a diagnostic dashboard, SQL migrations, private export workflow and tests.

**This is an honest engineering checkpoint, not a complete AI autopublisher or professional video studio.** The exact capabilities, limitations, Windows instructions and opt-in Google Analytics setup are in [docs/IMPLEMENTATION_M1_M3.md](docs/IMPLEMENTATION_M1_M3.md).

Quick start (Windows, Python 3.12, FFmpeg installed):

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\start_windows.ps1
```

Open http://127.0.0.1:8000 . Python API docs: http://127.0.0.1:8000/docs .

Modules: `app/main.py` legacy working M0 workflow; `app/expansion.py` new M1/M2/M3 endpoints; `app/intelligence.py` bounded feed/claim/timeline logic; `app/source_connectors.py` explicit approved RSS fetch; `app/tts.py` optional Piper; `app/youtube_analytics.py` optional read-only OAuth/Analytics; `app/renderer.py` original CPU technical render. `sql/004_m1_m3.sql` contains additive durable records.

**Legacy upload and all PUBLIC publishing are disabled.** A new M3 PRIVATE-only upload adapter is available after a separate human final-video review, verified account OAuth, and opt-in. No actual live upload has been tested. M2 Studio PREVIEW renders are watermarked and cannot be sent. Users must not treat an owner-attested claim or downloaded RSS title as independently verified.

## M2 CPU Studio v0.3 — new in this checkpoint

The old working M0–M3 endpoints, scripts and schema are retained. The new `app/studio_contracts.py`, `app/studio_routes.py` and `app/studio_render.py` provide an **actual CPU-rendered overlay/timeline studio prototype**, SQL migration `005_studio.sql`, rights-attested owner assets, owner-timed captions, WAV duration guard and QC manifest. The dashboard contains the **M2 Studio Director** panel.

Read [docs/M2_STUDIO_IMPLEMENTATION.md](docs/M2_STUDIO_IMPLEMENTATION.md) and [docs/STATUS_M2.md](docs/STATUS_M2.md). Technical video previews remain **NOT PUBLISH READY**. No automatic web footage ingestion, dubbing, GPU generation or uploads are enabled.

## M2.1 Creative Director + voice timing — new

The `M2.1 Automatic Creative Draft` panel now generates a first editable **deterministic script-based** HOOK → EXPLANATION → PAYOFF scene plan, with no generated sports facts. Upload narration WAV clips for each sentence/scene, or optionally synthesize locally with a licensed and matching-language Piper installation. The system measures individual WAV durations, composes an immutable per-plan voice track and produces **measured segment-level (not word-level)** caption timing. It also accepts owner-reviewed target-locale scripts, with locale-specific visuals/text and separate voice assets. A measured scene-boundary SRT is downloadable, and only unambiguous existing script claim links are transferred (not independently verified). Rendering is still CPU/Pillow/FFmpeg and not publish ready.

**Full instructions:** [docs/M2_1_DIRECTOR_IMPLEMENTATION.md](docs/M2_1_DIRECTOR_IMPLEMENTATION.md) and [docs/STATUS_M2_1.md](docs/STATUS_M2_1.md).

**Optional Piper configuration** on Windows PowerShell before starting the app:

```powershell
$env:VIRALOS_PIPER_EXE = "C:\path\to\piper.exe"
$env:VIRALOS_PIPER_MODEL = "C:\path\to\licensed-voice.onnx"
$env:VIRALOS_PIPER_MODEL_RIGHTS_OK = "1"
$env:VIRALOS_PIPER_LOCALE = "en-US" # MUST match the project's Director draft
```

No model is bundled or downloaded automatically. The app will refuse synthesis if the model, license attestation or locale is absent. Tests include a mocked Piper adapter, not a live installed model test.

`sql/006_m21_director.sql` is additive to all previous databases (001–005 migrations retained). The full test suite now includes director, locale, source isolation, audio hash and real-render tests. Run `python -m pytest -q` and `python tools/verify_package.py` after extraction. This is development software, not yet tested on the target Windows PC.

## M2.2 and M3 owner-reviewed final-video path (new)

Read **[docs/M2_2_AND_M3_PRIVATE_IMPLEMENTATION.md](docs/M2_2_AND_M3_PRIVATE_IMPLEMENTATION.md)**. This update adds source/shot creative QA, original CPU tactical-motion graphics, per-word **owner-reviewed timestamp** VTT import (NOT automated alignment), human-approved final video exports, and optional strictly PRIVATE YouTube upload with separate OAuth desktop CLI. Default upload state OFF. Existing source/evidence research, video studio and read-only analytics remain intact.

Run `python -m pytest -q`, then `python tools/verify_package.py`. Production approval, copyrighted footage clearance and YouTube monetization are **not** guaranteed.

## Phase 4 operator-only Piper/scene retiming

See `docs/PHASE4_PIPER_AND_SCENE_RETIME_2026-11-24.md` for the new licensed local Piper voice draft CLI and owner-verified scene retiming route. No voice model is bundled; synthetic test audio is not natural speech, and no publish action is automatically authorized.

## Phase 7: source-linked specialist storyboard drafts

Use `python -m tools.domain_storyboard --demo-all --animatics --output-dir outputs/domain-demo-v1` for 24 synthetic domain/format draft pairs. See [Phase 7 operator guide](docs/PHASE7_DOMAIN_STORYBOARDS_2026-11-24.md). The diagrams are illustrative, the MP4s are silent three-second previews, and none is accepted for publication.

## Phase 8: narrated domain draft composition

See [Phase 8 operator guide](docs/PHASE8_NARRATED_DOMAIN_DRAFTS_2026-11-24.md). Use `python -m tools.domain_draft_demo --output-dir outputs/narrated-demo-v1` for 24 synthetic English two-scene drafts, or `python -m tools.domain_draft_video` with local hashed WAV assets and a plan. These are watermarked nonpublication drafts, not complete accepted films.

Mass Completion full local regression attempt: 1891/2008 collected tests passed across disjoint groups; 117 without final result after intentional session-limit interruption. Targeted integrations passed; no full-suite green claim or remote publication. See local evidence REPORT.md.
