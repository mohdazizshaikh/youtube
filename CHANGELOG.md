## R037 Workbench checkpoint

R037 Workbench follow-up: current-draft QC now enables four explicit editorial attestations, per-warning acknowledgements and a private receipt download. Project reset and QC refresh clear review state; stale responses are ignored. Server API remains authoritative. No persistent history, derivative approval or publication gate. Source integration only; browser and full runtime tests not executed.

## R037 server-side review checkpoint

R037 follow-up (20 December 2026): current-draft editorial review API implemented at /timeline/editorial-review. QC endpoint returns canonical report SHA-256; review recomputes QC from pinned server media, checks exact hashes and attestations, and rechecks active pins under worker lock. Receipt is private, nonpersistent and does not authorize publication. API source integration not executed in full runtime; UI, persistent history and final derivative review remain pending.

## R037 partial checkpoint

R037 partial (20 December 2026): hash-bound private editorial receipt core implemented; five isolated checks passed using synthetic byte fixtures. No API/UI, authenticated review, persistent history or release gate yet. Full regression unavailable; no publication authority.

# 2026-12-16 — R036 media quality control

- Add local decoded-media QC with per-audio-track LUFS, dBTP, loudness range and silence, black/freeze intervals, stream timing discrepancy and caption readability warnings. Add pinned current draft analysis and optional exact final delivery quality-control.json. 166 focused tests passed (15 new + 151 prior), including five actual media tests. Full staged/browser acceptance pending.

# 2026-12-16 — R035 unified localized multilingual delivery

- Compose existing graphics, dual-audio and optional bilingual subtitle engines in one reviewed export; preserve original audio and frame timestamps, retain sidecars, record stage and final hashes. 151 focused tests passed (7 new + 144 prior), including two actual FFmpeg unified exports. Full staged/browser acceptance pending.

# 2026-12-16 — R034 localized scene graphics

- Add bounded scene title/lower-third rendering, local pinned font and complex shaping, copied audio and frame timing checks, private graphics package and timeline editor. 144 focused tests passed (12 new + 132 previous), including actual Hindi and English overlay pixel checks. Full staged/browser acceptance pending.

# 2026-12-16 — R033 alternate-language audio mixer

- Add optional PCM narration gain, licensed separate music bed, RMS-based ducking, bounded peak normalization and clipping protection; retain dry WAV and export mixed alternate track with provenance. 132 focused tests passed (15 new + 117 previous), including real mixed multilingual FFmpeg delivery. Full staged/browser acceptance pending.

# 2026-12-16 — R032 bilingual selectable subtitle tracks

- Add verified bilingual mov_text tracks to dual-audio MP4 export, round-trip both subtitle streams, compare all video/audio packet hashes and timestamps, and retain original/alternate SRT/WebVTT in the delivery ZIP. 117 focused tests passed (7 new + 110 prior). Full staged/browser acceptance pending.

# 2026-12-16 — R031 full-project dub delivery

- Add complete scene ZIP validation, exact PCM assembly, alternate-language sidecars and optional dual-audio FFmpeg derivative with original packet verification. 110 focused tests passed (12 new + 98 prior). Integrate private export API and timeline controls. Full staged/browser acceptance remains pending.

# 2026-12-16 — R030 reference-aware speech review and dubbed-scene preparation

- Add reference word error rate, exact normalized reference cue suggestions, owner-supplied Hindi/English PCM scene duration fitting and private hash-bound ZIP, and timeline API/controls. 98 isolated Python cases passed (18 new, 80 prior); real ASR/TTS and staged UI/API acceptance remain open. Missing original localized_narration module confirmed in Git tree.

# 2026-12-16 — R029 local ASR word-time suggestions

- Add optional offline-configured Faster-Whisper CPU adapter, model fingerprint, bounded scene inference, word timestamp validation, speech-based cue grouping and manual suggestion import into timeline. 80 focused Python cases pass (15 new, 65 prior). Model inference and staged UI/API acceptance remain unverified.

# 2026-12-16 — R028 multi-cue subtitle studio

- Support 1–20 ordered non-overlapping cues per measured scene, 500 total, scene-aware SRT parsing, split/merge controls and correction-aware retiming with rounding collision handling. 65 focused tests passed (14 new, 51 prior), including real multi-cue FFmpeg mux. JavaScript syntax passed; full staged UI/API acceptance pending.

# 2026-12-16 — R027 selectable MP4 subtitles

- Add local FFmpeg mov_text export, explicit subtitle language tag, exact packet-content/timing checks and decoded cue round-trip validation. Private receipt-pinned download with output SHA-256 header. 51 isolated tests passed (6 new, including real media mux, and 45 prior caption regressions). Full staged API/browser acceptance pending.

# 2026-12-16 — R026 correction-aware captions and private delivery

- Preserve and retime saved caption cues in correction candidates; recompute on adoption, require explicit caption review, retain historical caption metadata, and package pinned draft MP4 with SRT/WebVTT and SHA-256 manifest. 45 isolated tests passed (19 new + 26 R025). Full staged integration pending; subtitles remain sidecars.

# 2026-12-16 — R025 measured audio–visual timeline and editable captions

- Add measured scene navigation, pinned audio/video playback, editable caption text and timing, SRT/WebVTT conversion, and explicit caption revision adoption through the existing archive/switch transaction. 26 isolated core tests passed; route compilation and JS syntax passed. No word alignment, embedded captions or full staged acceptance claimed.

# 2026-12-16 — R024 batch visual recovery and corrected draft preview

- Add atomic batch visual reassignment, optional fresh-approved render job creation, per-scene rights/attribution controls and receipt-pinned inline MP4 playback with single byte ranges. 25 new isolated tests passed; new route compilation and JavaScript syntax passed. No schema change or publication authority. Full staged integration remains unverified.

# 2026-12-15 — R023 historical narration and archived visual recovery

- Add reviewed historical restoration, shared atomic archive/switch, archived visual downloads and fresh-rights reassignment, and Workbench controls. 42 isolated core cases passed (12 new + 30 regression); new JavaScript syntax passed. No schema change or automatic render authorization.

# 2026-12-15 — R022 Workbench correction management and clone upgrade

- Connect persistent correction staging, history downloads, exact candidate adoption and stale-project response checks to Workbench. Extend stopped-runtime clone upgrade through R016 to R021 while retaining prior-row and trusted-schema verification. 30 isolated Python cases passed; new JavaScript syntax checked. Full clone/browser execution pending.

# 2026-12-15 — R021 persistent narration correction

- Add immutable candidate/narration/invalidated-asset storage, explicit correction adoption API, historical audio/caption downloads, transactional dependent draft invalidation and queued job/checkpoint cancellation. 20 isolated cases passed (8 new and 12 R020 regression). Fresh staged builder integration only; clone upgrade, Workbench controls, full runtime and browser validation pending.

# 2026-12-15 — R020 private single-scene narration correction

- Add exact-base-pinned local scene resynthesis, lossless unaffected PCM preservation, caption retiming, and private candidate ZIP in the Workbench. 12 isolated core tests passed; active adoption/version history and full staged integration remain pending. No schema change or publication authority.

# 2026-12-15 — R019 scene narration audition

- Add read-only pinned scene WAV playback, measured-duration controls, and exact PCM integrity checks. 16 focused extraction tests passed; staged API/browser integration remains unverified. No schema change or publication authority.

# 2026-12-15 — R018 local voice profiles

- Add bounded locale-specific voice settings and literal pronunciation substitutions, exact approval binding, spoken-text receipt hashes and original caption preservation. No schema migration or claim of professional model acceptance. See docs/RECOVERY_INTEGRATION_R018.md.

# 2026-12-15 — R017 audio mixing and mastering

- Add opt-in reviewed PCM music loops, narration sidechain ducking, edge fades, two-pass loudnorm and encoded AAC verification; preserve previous versions and legacy approval hashes. No schema migration. See docs/RECOVERY_INTEGRATION_R017.md.

# 2026-12-15 — R016 non-destructive multi-version rendering

- Add exact-current-version approvals, immutable previous render history and historical downloads. Preserve original bytes and rollback on failure; add R016 staged schema and R013-schema clone upgrade. See docs/RECOVERY_INTEGRATION_R016.md.

# 2026-12-15 — R015 Full HD motion composition

- Add profile-bound still zoom and bounded alpha-overlay freeze dissolves; retain exact narration frame allocation and prior profiles. No publication authority. See docs/RECOVERY_INTEGRATION_R015.md.

# 2026-12-15 — R014 Full HD visual production

- Add profile-bound 1080p portrait/landscape rendering, crop and in-shot fades, Workbench selection and legacy command compatibility.
- 69 distinct focused cases passed; no full production acceptance or publication authority. See docs/RECOVERY_INTEGRATION_R014.md.

# 2026-12-15 — R013 staged upgrade and larger stock replacements

- Add copy-based verified R010/R012 runtime upgrade, separate R013 visual BLOB migration, explicit stock replacement mode and Workbench controls.
- 65 distinct focused cases passed; no original migration history invented or publication authorized. See docs/RECOVERY_INTEGRATION_R013.md.

# 2026-12-15 — R012 approved pipeline checkpoints

- Persist exact input approvals and link worker-created jobs atomically; add status, cancellation and Workbench controls.
- 61 distinct focused cases passed; new staged schema, no automatic approval or publication. See docs/RECOVERY_INTEGRATION_R012.md.

# 2026-12-15 — R011 approved-job orchestration

- Add explicitly launched local polling worker, project scope, dependency-aware candidate selection and bounded batch dispatch. Preserve existing approval and retry gates.
- 59 distinct focused cases passed; no new schema, automatic job creation or release authority. See docs/RECOVERY_INTEGRATION_R011.md.

# 2026-12-15 — R010 stock acquisition and visual revision

- Add explicit opt-in Pexels search and bounded CDN download with receipt-bound provenance; no independent licence verification.
- Add atomic local media replacement, prior draft archive, invalidation and rerender; 55 focused tests passed. See docs/RECOVERY_INTEGRATION_R010.md.

# 2026-12-15 — R009 stock discovery intake

- Add bounded offline photo/video result parsing, contextual ranking, immutable receipts, reviewed local assignment and Workbench controls.
- 44 focused tests passed; no live provider or independent licence verification. See docs/RECOVERY_INTEGRATION_R009.md.

# 2026-12-14 — R008 durable local production jobs

- Persist exact narration and render commands; add cross-process worker admission, crash reconciliation, bounded retry, cancellation and Workbench job controls.
- 37 focused cases passed; original migrations and stable main preserved. See docs/RECOVERY_INTEGRATION_R008.md.

# 2026-12-14 — R007 visual draft composition

- Add rights-attested local scene asset assignment, bounded FFmpeg mixed-media composition, verified MP4 download, staged schema and Workbench controls.
- Verify 33 focused cases across three batches; no production release or original missing-migration recovery. See docs/RECOVERY_INTEGRATION_R007.md.

# 2026-12-14 — R006 fresh projects and local narration

- Create fresh manual projects on eligible channels; generate and persist opt-in offline narration, PCM timing and SRT; verify current source and output hashes.
- Staged-only R006 schema; 35 focused cases passed. See docs/RECOVERY_INTEGRATION_R006.md.

# 2026-12-14 — R005 reviewed script to draft scenes

- Reuse recovered deterministic scene segmentation, validate current evidence and exact script spans.
- Add isolated preview/save endpoints and Workbench controls; persist canonical draft scenes and atomic production-state transition.
- 34 focused tests passed; no new schema, upload authority or full acceptance. See docs/RECOVERY_INTEGRATION_R005.md.

# 2026-12-14 — Recovery R004 fresh project research

- Integrate five fresh-project research routes with recovered feed parser and deterministic narrative planner; preserve canonical source and script spans.
- Add local research Workbench and owner confirmations; no fabricated upload lineage.
- 33 focused tests passed, including English and Hindi staged flows. Original missing migrations and full acceptance remain open.

# 2026-12-14 — Recovery R003

- Add verified populated database clone bridge with 58 staged migrations, original row preservation and separate recovery marker.
- Activate allowlisted recovered offline queue/research routes and isolated operator page; no external provider or publication routes.
- 60 fresh application regression and 34 isolated recovered research/queue cases passed; full historical/owner acceptance pending. See docs/RECOVERY_INTEGRATION_R003.md.

# 2026-12-14 — Recovery R002

- Add durable local preview audit jobs, event history, manual execution, lease fencing and bounded retry/cancel.
- Verify exact MP4 bytes, full FFmpeg video/audio decode and current reviewed source; add Workbench controls.
- 54 targeted tests passed; full integration and production gates remain open. See docs/RECOVERY_INTEGRATION_R002.md.

# 2026-12-14 — recovery integration R001 (local candidate)

- Reconstructed shared UTC clock and isolated local review candidate schema, API, and Workbench.
- Real localized preview-to-review ZIP flow; exact artifact and revision validation, no upload authority.
- 54 targeted application passes; 15 isolated Increment 093 passes; 55 module imports; 58 scratch migrations with reconstructed 030 fallback. Full suite timed out; no production claim.
- See docs/RECOVERY_INTEGRATION_R001.md for provenance, limits and remaining work.

# 2026-12-13 — remote source history consolidation

- Preserve both original development histories and exact non-overlapping creative files.
- Preserve original creative documentation in recovery/; extend package integrity manifest.
- Record Increment 093 verified local archive and exact missing baseline; no complete Increment 093 upload or production acceptance.
- See docs/SOURCE_RECOVERY_2026-12-13.md.

# 2026-11-28 — consolidated delivery integration (local, unpublished)

- Owner-attested offline manual handoff from exact current review; no uploader authority.
- Verified native/chart motion and mastered audio combined delivery with new independent review packets.
- Revisioned channel profile editing, identity lock and project format enforcement.
- Partitioned regression evidence covers 2076 IDs, with explicit affected-file rerun after profile edits; no single final-tree full-suite claim. Prior evidence and all canonical requirements retained. 55 packages remain open; 18 integration-advanced partial. No remote push or CI.

# 2026-11-28 — consolidated Launch integration (local, unpublished)

Prior 2008-test checkpoint remainder 117 passed, completing the disjoint prior inventory. Current consolidated application source: 2037/2037 pytest tests passed in three disjoint local groups (678/594/765; one warning), 55 targeted integration tests, real CPU Studio smoke and 014 record backup/restore passed. Actual Chromium localhost navigation blocked by environment policy; Python 3.12/physical Windows and external/human acceptance remain open. Four new functional paths (Cricket/NFL arithmetic with source-linked claim integration, finance/hardware quote, saved observed analytics comparison). No remote push or CI. All 55 candidate packages retained (13 integration-advanced partial, 32 existing partial, 3 inventory required, 7 external blocked); no broad package accepted. See docs/MASS_COMPLETION_LAUNCH_INTEGRATION.md and docs/evidence/MASS_COMPLETION_LAUNCH_2026-11-28/REPORT.md.

# 2026-11-28 — Mass Completion local checkpoint (unpublished)

- Verified source ZIP against 877 original manifest entries and independent remote manifest blob SHA. Imported local Git history (not original upstream history).
- Fixed reproduced Phase 16D shared test fixture destination collision; no production guard relaxation.
- Added actual V2 CPU bilingual and mastered production dispatch, bounded artifact admission and fresh receipt verification. Interrupted writes require manual inspection.
- Integrated mastered bilingual review dashboard, independent-write review transaction, stopped backup and restore. Added guarded private review ZIP handoff to existing domain console. No upload intent or release promotion.
- Preserved 55 candidate packages, canonical requirements, Phase 13–16 trackers and previous integrity manifest. Local test evidence retained. Full product acceptance still pending. No GitHub push or CI run.

# Phase 16D — plan-bound resource policy and bilingual audit adapters (2026-11-26)

- Recorded fully verified 16B hosted CI and 16C Windows result.
- Added V2 plan-embedded mandatory thresholds, initial/replay/dispatch and recovery admission; V1 behavior preserved.
- Added typed read-only original bilingual and source-bound mastered pair audits with independent receipt pins, exact inventory and queue binding. Added portable contract/recovery tests and extended real mastered media integration. New CI pending. No full scheduler, render adapters or publication.

# Phase 16C — resource admission (2026-11-26)

- Recorded fully verified 16A hosted CI (1869 Linux/865 hashes; 1731 Windows/72 skips). 16B pending at authoring.
- Added opt-in independently pinned resource policy, native Linux/Windows memory observations, logical CPU and disk headroom checks, verified artifact-size estimation and cumulative budgets. Guarded steps recheck before and after intent; no dispatch on denial.
- Added resource contract, native probe and filesystem regression tests. No hard OS limits or full scheduler; legacy CLI unchanged. New CI pending.

# Phase 16B — typed restore and explicit workflow recovery (2026-11-26)

- Recorded verified Phase 15W–Z hosted CI, including warning reduction on Linux and Windows. 16A Windows passed; Linux pending at authoring.
- Added typed PILOT_RESTORE job requiring matching audited backup; exact restored payload and fresh queue/media verification, with catalog relocation only.
- Added explicit recovery prepare/apply, prior checkpoint and active intent binding, one uncommitted receipt reconciliation, read-only recheck and verified backup/restore adoption. Incomplete write artifacts remain blocked, no automatic replay.
- Added portable recovery and real restore integration tests; updated Phase 14–16 trackers. New CI pending. No full resource scheduler, publication or owner acceptance.

# Phase 16A — dependency-aware local workflow (2026-11-26)

- Recorded full U/V hosted CI and W/X/Y Windows evidence; Y Windows warnings reduced from 50 to 2.
- Added bounded typed audit/backup/snapshot audit DAG, deterministic topological selection, independently pinned receipt chain, fresh prior-job replay, exact workspace inventory and exclusive interruption intent. No arbitrary commands or automatic retry.
- Added portable graph/filesystem/receipt tests and real CPU workflow integration. Created Phase 16 tracker. New CI pending; full production orchestration and owner acceptance pending.

# Phase 15Z — paired mastered video candidate (2026-11-26)

- Recorded Phase 15T full hosted CI and U/V/W/X Windows results; Linux and Y pending at authoring.
- Added source-bound paired mastering-to-video derivatives, exact original PNG/caption/timing preservation, new queues, decoded AAC peak diagnostic, immutable paired audio/video receipts and fresh verification.
- Added portable contract and real synthetic paired video integration tests. New CI pending; no combined chart/motion orchestration, owner acceptance or publishing.

# Phase 15Y — paired narration mastering and CI warning correction (2026-11-26)

- Recorded Phase 15V Windows result and investigated 50 Windows warnings; replaced deprecated Pillow getdata with exact byte-triplet test comparison (48 warnings targeted, runtime verification pending). Starlette dependency and intentional ZIP warning remain.
- Added synchronized bilingual dynamics bundle, independently pinned inputs, common target/ceiling, exact scene split/reassembly, per-scene QC flags, language loudness comparison and fresh receipt verification.
- Added contract, PCM split and real FFmpeg tests; new CI pending. No video substitution, word alignment, professional acceptance or publishing.

# Phase 15X — narration dynamics mastering (2026-11-26)

- Recorded T/U Windows CI; Linux and V/W pending at authoring.
- Added pinned offline RMS compressor, bounded makeup gain and lookahead sample-peak limiter, exact sample preservation, FFmpeg true-peak remeasurement and separate immutable output/receipt verification.
- Added algorithm/request and real FFmpeg synthetic tone regression coverage. New CI pending. Motion combination and pilot mastering integration deferred; no professional acceptance or publication.

# Phase 15W — chart scene transitions (2026-11-26)

- Recorded Phase 15S verified hosted CI (1503 Linux/832 hashes, 1369 Windows/68 skipped).
- Added separate bilingual static-chart fade-through-dark candidate with bounded stages, fixed timeline and bottom source date/warning preservation before encoding; no cross-chart blending or value interpolation.
- Added exact presentation timestamp checks and all-frame stage diagnostics, parent audio/caption preservation and separate receipt; native motion audit default unchanged. Regression and real chart integration extended; new CI pending. No inherited review or production merge.

# Phase 15V — paired chart-motion recovery (2026-11-26)

- Recorded verified Phase 15R CI and Phase 15S Windows evidence.
- Added exact paired motion/handoff backup, metadata-only verification, internal receipt/packet consistency checks and non-destructive restore with original-input verification. Incomplete marker retained until success.
- Added real filesystem regression tests and extended media integration. New CI pending. Reviews/results and original inputs separately retained; no publication or production merge.

# Phase 15U — chart motion editorial handoff (2026-11-26)

- Recorded verified Phase 15Q hosted CI and R/S Windows results. R/S Linux and T pending at authoring.
- Added paired chart-motion handoff, separate language packet binding, thirteen review checks, explicit source-transcription/axis/value review and synthetic block. Reused native motion review helpers with backward-compatible defaults.
- Added immutable paired result and regression cases; real chart motion integration extended. New CI pending. No transitions, mutable queue, publication or merge.

# Phase 15T — bilingual chart motion (2026-11-26)

- Added separate bilingual chart value-row highlighting; preserves data, plot and text pixels before encoding, equal-stage frame timing, copied parent AAC and caption bytes.
- Reused all-frame 96x96 motion audit and original chart input verification, added independent paired receipt and tamper tests. New CI pending. No smooth transitions, numeric interpolation or inherited review authority.

# Phase 15S — chart editorial transactions and CI consolidation (2026-11-26)

- Recorded Phase 15P verified hosted CI (1379 Linux/819 hashes, 1246 Windows/67 skipped), Phase 15Q Windows 1276 passed/68 skipped. Q Linux/R pending at authoring.
- Added source-verified chart review transaction wrapper with unique request/plan schemas, private plan path, immutable selection and explicit independent writes/resume. Original inputs must remain stopped/quiescent.
- Explicitly close read-only SQLite preflight connections; retain query-only and trusted-schema controls. Added contract cases and extended real chart integration with interruption and source tamper rejection. New CI pending. No publishing or merge.

# Phase 15R — chart recovery and editorial comparison (2026-11-26)

- Added strict chart receipt and scene declaration binding, local read-only chart comparison using shared browser guards and fresh child audit.
- Added paired chart snapshot and non-destructive restore, exact child review DB preservation and full original-input rerender verification after restore.
- Extended real chart pilot regression with submitted review, backup/restore, dashboard playback and tamper checks. New CI pending. Animated charts and transitions deferred pending static integration CI. No release authority.

# Phase 15Q — bilingual chart-to-video derivatives (2026-11-26)

- Recorded Phase 15O full hosted CI and Phase 15P Windows results; Linux pending at authoring.
- Added pinned per-scene source/data/chart request, original supporting source and board declaration binding, separate Hindi/English static chart MP4s, unchanged narration and timing, independent queues, fresh rerender/media verification.
- Added regression contracts and real bilingual chart video integration. Combined chart recovery/dashboard, animation and owner acceptance pending. No release or merge.

# Phase 15P — bilingual data visualization (2026-11-26)

- Recorded Phase 15N verified hosted CI and Phase 15O Windows result; Linux pending at authoring.
- Added separately pinned source/data/request/fonts, signed BAR and numeric-X LINE previews, exact fixed-point display, shared bilingual geometry and deterministic PNG receipt verification.
- Added regression contracts and real font render tests for both formats/chart kinds. Source truth/transcription, translation and actual visual acceptance remain unverified. MP4 chart integration and transitions pending. New CI pending.

# Phase 15O — motion editorial handoff and recovery (2026-11-26)

- Recorded verified Phase 15M CI and Phase 15N Windows CI; Phase 15N Linux pending at authoring.
- Added immutable motion review packet/template, stage and parent evidence binding, explicit scene-level evaluation with synthetic gate and separate result.
- Added bounded motion candidate/handoff snapshot, exact copies, independent pins and fresh restore verification. Submitted reviews/results retained separately. Extended real motion integration and contract tests; new CI pending. No mutable motion review queue or publication.

# Phase 15N — native flow motion and mixed transactions (2026-11-26)

- Added separate step-highlight motion preview, exact stage frame budget, all-frame low-resolution diagnostic and decoded parent audio equality; no inherited editorial queue.
- Added distinct mixed review request/plan and resumable independent writes using shared transaction core; original request schemas preserved.
- Extended real media tests and regression contracts, updated trackers. Phase 15M and new CI pending at authoring. No production merge.

# Phase 15M — native flow MP4 and mixed editorial review (2026-11-26)

- Recorded Phase 15L verified CI: Linux 1156 passed/801 hashes; Windows 1028 passed/62 skipped.
- Added native flow request mode, original board declaration pin, deterministic diagram rendering through existing native MP4 pipeline, distinct receipt visual mode, compatible snapshot/dashboard selection.
- Added read-only mixed dashboard with receipt/scene binding, fresh child audit and existing local browser guards. Original input recomposition remains separate. Extended real native and paired integration tests; new CI pending. Motion and coordinated mixed review writes pending.

# Phase 15L — paired mixed recovery and native flow preview (2026-11-26)

- Recorded Phase 15K verified CI: Linux 1103 passed/796 hashes; Windows 977 passed/60 skipped; static-mix regression resolved in CI.
- Added paired mixed snapshots and restore with pinned outer/child receipts, exact queue bytes, child catalog relocation and fresh remix/media verification.
- Added pinned-font RAQM Hindi three-step flow previews for SHORT/LONG, safe glyph bounds, deterministic output and explicit source-declaration pin. Video integration and motion remain pending.
- Added regression cases, extended real paired integration with backup/restore/tamper verification, updated project tracking. New CI pending. No production merge.

# Phase 15K — paired mixed production and scene-sync correction (2026-11-26)

- Recorded Phase 15J Linux 1052 passed/1 failed (STATIC scene acoustic mismatch); Windows 928 passed/59 skipped.
- Added bounded scene-only ambiguity resolution for nearly equivalent periodic correlation peaks; retained thresholds, broad search, existing real regression and independent delayed/wrong-signal tests.
- Added paired mixed-production build/verify, independent child receipts and queues, parent preservation and incomplete marker. New CI pending; combined recovery and localized visuals pending.

# Phase 15J — production mix derivative (2026-11-26)

- Recorded Phase 15I verified hosted CI: Linux 999 passed/788 hashes; Windows 876 passed/57 skipped.
- Added single-pilot static/ducked audio mix derivative, exact scene split, pinned parent visual reuse, unchanged captions/timing, independent review queue and fresh re-audit including decoded AAC diagnostics.
- Added regression cases, operator guide and trackers; no combined bilingual mixed recovery or localized motion graphics yet. New CI pending. No production merge.

# Phase 15I — dynamic ducking and review transaction recovery (2026-11-26)

- Recorded Phase 15H verified CI: Linux 940 passed/783 hashes; Windows 819 passed/55 skipped.
- Added immutable pinned transaction plan, read-only reconciliation, exact history-prefix and review digest checks, explicit independent ordered writes and idempotent interruption recovery.
- Added RMS-driven music ducking with attack/release/hold, sample fades, bounded attenuation and output true peak measurement. Separate output; production integration remains pending.
- Added portable and real media regression cases, docs and trackers. New CI pending; no cross-database atomicity or publication acceptance.

# Phase 15H — native recovery, review preflight and mix (2026-11-26)

- Recorded Phase 15G verified CI: Linux 878 passed/777 hashes; Windows 759 passed/53 skipped.
- Added three-child native production snapshot/restore with receipt binding, independent queue preservation and full fresh native verification.
- Added read-only dual review preflight and separate exact-length voice/music mix with owner rights declaration, bounded attenuation, fades and measured true peak.
- Added regression cases and tracking updates; new CI pending. No atomic joint submission, automatic mix substitution, dynamic mastering, owner acceptance or publishing.

# Phase 15G — bilingual editorial dashboard and loudness QC (2026-11-26)

- Recorded Phase 15F CI green: Linux 806 passed/771 hashes; Windows 689 passed/51 skipped.
- Added token-protected read-only loopback comparison dashboard for original or native Hindi variant and English, pinned video playback, per-scene declarations and queue states.
- Added FFmpeg input LUFS/true-peak/LRA measurement and bounded constant-gain mastering with output remeasurement and no timing change. No full mix certification or publication authority.
- Added portable and real media regression cases; project tracking updated. New CI pending. Native derivative paired backup and combined submissions pending.

# Phase 15F — native Hindi video derivative (2026-11-26)

- Recorded Phase 15E hosted CI: Linux 761 passed/767 hashes; Windows 645 passed/50 skipped.
- Added opt-in native Hindi text-card render through existing CPU pipeline, independently pinned font/request, fresh parent/child audit, exact PNG regeneration, preserved scene audio/caption/timing, independent review queue and combined read-only review-state JSON.
- Preserved historical schemas and ASCII default; native visual declarations cannot silently fall back. Added portable and real font/FFmpeg integration cases. Native reader review, browser dashboard and derivative pair snapshot pending. New CI pending.

# Phase 15E — paired recovery and typography preview (2026-11-25)

- Recorded verified Phase 15D hosted CI: Linux 694 passed, 761 hashes; Windows 581 passed, 47 skipped.
- Added stopped paired snapshot and restore, child queue preservation and fresh pair audit, separate snapshot pin, no overwrite and incomplete marker.
- Added standalone native-script PNG preview with pinned owner font, RAQM shaping, cmap/GSUB checks, safe bounds and explicit human review. FontTools dependency; CI font fixture only.
- Added regression coverage and tracking updates. Existing ASCII storyboard unchanged; new CI and owner acceptance pending.

# Phase 15D — bilingual pilot orchestration (2026-11-25)

- Recorded Phase 15C hosted CI: Linux 636 passed/757 hashes; Windows 524 passed/46 skipped.
- Added paired CPU pilot orchestration, strict board/source binding, private child review queues, exact master PCM and caption checks and fresh pair receipt verification.
- Added portable rejection tests and a real FFmpeg synthetic paired integration test. ASCII visual text only; no native Hindi visual, real voice, translation, alignment or publication acceptance. New CI pending.

# Phase 15C — bilingual audio composition (2026-11-25)

- Recorded Phase 15B green hosted CI: Linux 563 passed/753 hashes, Windows 451 passed/46 skipped.
- Added actual PCM composition with equal-length masters, frame-aligned padded scenes, scene-level escaped WebVTT, pinned manifest and exact fresh byte verification.
- Added portable synthetic and adversarial regression coverage. No automatic video render, speech recognition, licensed-model acceptance or publication authority. New CI pending.

# Phase 15B — offline narration preparation (2026-11-25)

- Recorded Phase 14C/15 verified CI: Linux 486 passed, 749 package hashes; Windows 374 passed, 46 skipped, PowerShell syntax passed.
- Added bounded gain-only PCM16 master with source/output diagnostics, preserved sample count and exclusive output creation.
- Added pinned owner-declared pronunciation coverage and bilingual 25 fps scene duration/padding proposals, with no speech or publication verification.
- Added portable regression cases, CI coverage and updated tracking. New CI pending.

# Phase 14C / 15 — recovery stabilization and narration QC (2026-11-25)

- Recorded actual Phase 14B Linux 414-pass/744-hash evidence and Windows failure; repaired malformed PowerShell tail and explicit pytest failure propagation. FFmpeg-dependent owner bridge test is skipped on media-tool-less hosts only.
- Added bounded hash-pinned single and bilingual narration diagnostics, signal metrics, script and pacing heuristics, distinct PCM and script guard, privacy-minimized CLI output.
- Added portable synthetic diagnostics tests; no ASR, TTS, licensed model, professional acceptance or publication authority. New CI pending.

# Phase 14B — pilot recovery candidate (2026-11-25)

- Phase 14 CI confirmed successful (Linux and Windows contracts, run 45500025508).
- Added stopped-pilot snapshot, verification and separate-destination restore with bounded hash-checked payloads, catalog relocation, revision preservation and incomplete markers.
- Windows pilot start/resume now require fresh media preflight; resume requires independent trusted manifest pin.
- Added portable adversarial tests and real synthetic CPU render roundtrip. New CI and owner acceptance pending.

# Phase 14 — stopped pilot-run integrity candidate (2026-11-25)

- Added offline read-only pilot preflight with independently supplied manifest pin, strict JSON, exact inventories and bounded file hashing.
- Added review packet/template/catalog and SQLite queue/revision/history consistency checks; optional metadata-only mode, default fresh media re-audit.
- Added synthetic adversarial regression matrix and Windows CI collection; runtime CI pending at authoring. No publication authority or real device acceptance.

# Phase 13 — production readiness candidate (2026-11-24)

- Added private pilot composer-to-review workflow with staged hash-checked inputs, fresh technical audit, persistent queue, catalog and incomplete-run marker.
- Added assisted Windows setup, start/resume and isolated acceptance wrappers; trusted prerequisites/manual installation approval, no account access.
- Added a single source-linked technology pilot with original hash experiment and provisional eSpeak narration; no release authority.
- Phase 12 remains stable fallback; owner Windows, licensed voices and live YouTube acceptance pending.

# Phase 12 — private local review console (2026-11-24)

- Added standalone opt-in localhost FastAPI console and browser UI for fixed owner-configured drafts, registration, pinned video review, scene checklist and revision history.
- Added session header, local-origin guard, private catalog scope, bounded request/media handling and no-store/CSP headers; no publication authority.
- Added API tests including real media audit/tamper rejection, and Node syntax validation. Live Chromium navigation blocked by environment policy; no browser or owner hardware acceptance claimed.

# Phase 11 — durable local review operations (2026-11-24)

- Added separate SQLite review ledger and CLI; optimistic revisions, atomic submission history and duplicate detection.
- Fresh media re-audit before registering or submitting a review; synthetic demos cannot be accepted, no publishing authority.
- Keep private database outside repository; no raw reviewer text or media paths stored.
- Added portable queue contract tests and real FFmpeg re-audit regression.

## 2026-11-24 Phase 10 — domain editorial handoff

- Added offline fresh-audit, hash-bound scene review packets and explicit human self-attestation checklists; reject stale, missing and duplicate scene records.
- Added 24-domain-format batch review packet preparation; synthetic demos remain blocked from checklist completion, and no output grants publishing permission.
- Added CLI, portable and media tests, operator instructions and preserved prior package manifest. No owner or suspended account access.

## 2026-11-24 Phase 9 — independent draft audit and AAC timing fix

- Corrected fixed-rate scene timestamps and duration-based termination so short narration is not truncated by a video-frame stop. Tightened stream timing QC.
- Added trusted-pin, inventory, PCM reconstruction, caption and scene timing audit; decoded per-scene audio and sampled visual checks; explicit no-publication result.
- Added offline CLI, automated demo audit receipts and 11 regression/adversarial cases; all 228 tests passed locally.
- No owner-account, old suspended remote, licensed voice model or owner PC access.

## 2026-11-24 Phase 8 — narrated domain draft composition

- Added source-linked two-to-eight-scene CPU composition from hash-bound owner-local PCM narration, exact frame-boundary padding, original board rendering, H.264/AAC MP4, scene-level WebVTT and output manifests.
- 24 synthetic two-scene English eSpeak demonstrations for the 12 domains and two formats; explicit nonpublication status, no factual or professional voice acceptance.
- Explicit boolean rights self-attestation, unsafe path/tamper/format checks, duration limits, output no-overwrite and caught-failure cleanup. Added focused tests and operator CLI/guide.
- No owner account, suspended remote, external models or production data accessed.

## 2026-11-24 Phase 7 — reconstructed domain storyboard drafts

- Source-linked, fail-closed ASCII storyboard contracts for all 12 domains and both formats; original illustrative PNGs and optional silent 3-second FFmpeg animatics.
- 24 synthetic demonstration pairs, source declarations and hash-bound manifests; no factual, rights or publication acceptance.
- Operator CLI, adversarial tests, Windows portable test coverage and updated recovery tracker. No account access, owner-data changes or automatic publishing.

## 2026-11-24 Phase 6 — MP4 narration conformance and localhost browser isolation

- Added bounded first-audio-track FFmpeg decode + distributed sampled PCM correlation against owner-reviewed narration WAV; wrong-track swaps now block bilingual delivery, even if MP4 hash and FFprobe metadata were updated. This is a conservative signal comparison, not speech recognition or professional review.
- Added same-origin/loopback HTTP guard to protect the local app from off-host Host requests, cross-site forms, browser Origin abuse and basic DNS rebinding. The bundled synthetic TestClient smoke opts into synthetic test host explicitly.
- Added adversarial regression tests and included local host guard in Windows CI contracts.
- Continued retaining all earlier source snapshots and recovery artifacts. Real OAuth, actual licensed models, target Windows PC and expert rights reviews remain external blockers.

## 2026-11-24 — Phase 5: private owner acceptance evidence (NOT external acceptance)

- M2.4: offline hash-bound two-person native-language listening self-attestation against an actual local Piper WAV draft, with technical QA and no reviewer notes exposed in output. **Identity, rights, quality and listening are not independently authenticated.**
- M2.5: exact local SHA-256 audit of distinct Hindi and English script, captions, narration WAV, H.264 video, rights metadata and listening receipt, with no publishing authorization. Fail-closed SRT cue structure, chronological timing and per-video duration checks; narration review `text_sha256` must match exact localized script bytes. Video audio identity remains unproven by this technical audit.
- M3.2: offline binding of existing owner OAuth read-only PRIVATE-video report, channel/video identity hashes, Analytics-observed state and human Studio checklist; it cannot authenticate API data or perform account write actions.
- Operator CLIs are no-overwrite and private by default; separate Windows contract tests; actual models, owner Windows machine, Google OAuth and private upload remain external/blocked acceptance dependencies.
- Only **new-repository** development is performed. Unavailable 13–20 Nov source history remains unrecovered.

# ViralOS Engineering Changelog

## 2026-11-24 — Phase 4 (recoverable owner-local voice)

- Added owner-supplied Piper CLI *actual subprocess* synthesis adapter, with SHA-256 model/config/binary checks, strict rights attestation, bound input/timeout/output, FFmpeg 16kHz PCM conversion and listening-required reports; no model bundles or network downloads.
- Added optional owner-confirmed scene-cue retimer for M2.5 localized CPU previews, with measured WAV duration, unchanged owner subtitle timestamps and fail-closed validation.
- Added contract, error, tamper and FFmpeg integration tests plus operator guide. No natural voice, automatic dubbing, owner Windows install, rights clearance or real YouTube acceptance claimed.

# ViralOS engineering changelog

## 2026-11-24 — Phase 3: acoustic-model proof and no-duplicate private reconciliation

- M2.4: strict offline CTC model inventory with byte-level SHA-256 of all model files, owner license/locale attestation and fail-closed CLI requirement. Model inference stays optional and **unverified without owner model**.
- M2.4: real-reference word-timing diagnostic over caller-provided corpus (median/p95 boundary error, mismatches, minimum sample-size guard); never auto-certifies model, speech quality or voice rights.
- M3.2: owner-supervised read-only recovery of REMOTE_UNKNOWN video into UPLOADED_PRIVATE on exact authenticated/private/channel/metadata match, append-only event table migration 013; no blind retry, new upload or publication acceptance.
- M4: refuse NTFS alternate streams and reserved device names in backups, reject unsafe ZIP types and delete failed backup snapshots.
- All prior code, recorded history, manual approval boundaries, rights checks and original archives remain preserved.

## 2026-11-24 — Phase 2: safe-release gate and real localized technical preview

- PRIVATE upload execute is blocked until **current M2.6 owner/editorial attestation**, with a read-only, no-network readiness endpoint. No automatic retry or public publishing.
- M25: approved human locale variant + owner-supplied WAV + exact matching localized shot text and owner-timed captions can render a real watermarked CPU MP4 technical preview with file provenance, technical QA, stale dependency/file-hash validation; SQLite migration 012, including stored owner voice provenance. Hindi preview rejects unverified Latin-only font fallback. No generative TTS, auto-translation or owner final release approval.
- Added disposable SQLite/outputs backup/verify/restore acceptance drill and Windows owner-run local acceptance script. This does NOT validate real user data/physical hardware by itself.
- Added Windows CI Python-contract and PowerShell-syntax job using independent synthetic databases (no workflow-level runner-context expression), plus read-only 12-domain/24-film source/rights/video acceptance checklist (all initially pending).
- No old suspended account accessed, real YouTube account contacted, copyrighted footage acquired or external models downloaded.

## 2026-11-24 — Additional offline, human-gated capabilities

- Domain adapters: twelve differentiated domain-specific evidence metadata checkers, not generative agents.
- Localization M25: immutable Hindi/English/Hinglish draft plus glossary/on-screen metadata, source and number review; SQLite migration 010.
- Editorial M26: read-only evidence/license audit and nonlegal owner attestation bound to current valid M2.2 final export; SQLite migration 011.
- Owner backup: no-network, read-only reconciliation of local ZIP/folders; detects migration conflicts and ignores credential paths.
- Compute: explicit CPU-first routing contract and model-license/VRAM preflight. GPU inference and dispatch not implemented.
- Audience: noncausal retention-to-scene mapping of supplied data with sample-size/source caveats, no revenue forecast.
- Existing M2.4 CTC and M3.2 read-only acceptance code preserved; no real account actions or external model downloads.

## 2026-11-23 — M2.4 and M3.2 reconstruction increment

See `docs/M24_M32_ENGINEERING_HANDOFF.md` and prior Git commit. Earlier 12 November source and package snapshots remain archived in `recovery/original-artifacts/`.

Mass Completion full local regression attempt: 1891/2008 collected tests passed across disjoint groups; 117 without final result after intentional session-limit interruption. Targeted integrations passed; no full-suite green claim or remote publication. See local evidence REPORT.md.
