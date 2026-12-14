# R014 — Full HD composition and profile-bound production, 15 December 2026

## Implemented
- Three explicit render profiles: PREVIEW retains 360x640/640x360, FULL_HD uses 1080x1920/1920x1080 with contain/pad, FULL_HD_CINEMATIC uses the same HD resolutions with cover/crop and short bounded in-shot fades. Scene timing remains tied to measured narration sample boundaries, 25 FPS, H.264 and AAC. HD uses veryfast CRF22, bounded bitrate settings, 160k audio, and at most two encoder threads. Existing 64 MiB output and 180 second composition limits remain; no 4K, overlapping crossfades, motion graphics or quality restoration claimed.
- Render selection exposed in Workbench and direct render API, durable jobs and approval checkpoints. Default PREVIEW is omitted from canonical command serialization to preserve older R012/R013 hashes; linked jobs must match checkpoint command hash atomically. Non-preview profile on narration is rejected. The exact visual snapshot and owner review remain required. No publication authority.
- R013 schema reused; no migration added. Existing draft remains immutable until an approved asset revision; choosing an HD profile is for the next render, not a standalone upgrade of a previously saved draft. HD canvas can upscale small source media; actual native HD detail is not guaranteed.

## Verification
69 distinct focused tests: 56 visual/queue/stock/audit/release, 9 staged runtime, 4 E2E. Actual portrait and landscape HD mixed-media output, decoded color/order and fade, exact 25 frames for one-second fixture, legacy/new checkpoint binding; real eSpeak and FFmpeg via worker and API. Synthetic Piper protocol, mocked Pexels transport. One HD E2E rerun and 18-case subset also passed, not counted twice. Node syntax and Python compilation checked. No full-suite, physical Windows, native browser, long-video stress, owner database, live provider or professional voice acceptance.

Evidence: `docs/evidence/RECOVERY_R014/{focused,runtime,e2e}.xml`. R013 local commit 6727811 was not previously published; remote sync is a separate verified operation, not implied by local tests.

## Remaining
Complete recovered dependency integration, cross-stage automation, non-destructive re-render of a saved draft at a different profile, advanced motion/transition control, professional multilingual voice and alignment, mastering/QC and full acceptance. Preserve all 55 historical package IDs and classifications; no broad package closed. Original migrations 015–030 remain unavailable.
