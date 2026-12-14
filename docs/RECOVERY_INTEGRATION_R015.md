# R015 — Motion composition and narration-preserving scene dissolves, 15 December 2026

## Implemented
- Fourth explicit profile `FULL_HD_MOTION` for both portrait and landscape Full HD. Still images use a centered 1.00–1.12x gradual zoom (FFmpeg zoompan, single input image, exact output frame count); clips use aspect-preserving cover/crop. The preceding scene's actual last encoded frame is decoded and held for an alpha-overlay dissolve into the next scene. Dissolve is at most six frames, shortened for brief scenes; no extra or removed frames. This is not an overlap of two moving clips. First scene has no boundary dissolve. No arbitrary graphics, camera tracking, titles, music or native HD restoration claimed.
- Existing Render/Enqueue profile validation and checkpoint command hashes bind the selected profile. Workbench exposes the new profile in both approved rendering paths. Receipt records motion-still and freeze-dissolve counts. Prior three profiles, preview serialization, owner rights review, output limits and R013 schema retained; no migration or implicit publishing.
- Initial per-pixel blend implementation was replaced by FFmpeg alpha fade/overlay to avoid per-pixel expressions throughout the next shot.

## Verification
75 distinct focused cases: 62 media/queue/stock/audit/release, 9 staged database, 4 research-to-MP4 E2E. Actual decoded marker movement and mixed-color transition frames, exact 50-frame output, real portrait Motion worker renders for one- and two-scene fixtures, existing Full HD/preview and revision workflows. Synthetic Piper protocol and mocked Pexels transport. The initial motion E2E batch also passed, not counted twice. No full-suite, physical Windows, native browser, long-video stress, actual owner database, live provider or professional voice acceptance.

Evidence: `docs/evidence/RECOVERY_R015/{focused,runtime,e2e}.xml`. R013/R014 were published together at R014 commit c16b945a3242cb907ed4c7446160930589bf6989; R015 publication is a separate verified operation. All 55 historical package IDs and classifications preserved, no broad package closed.

## Remaining
Non-destructive profile rerender of a saved draft, full recovered dependency integration, cross-stage continuation, genuine overlapping moving-shot transitions, editable motion graphics, professional multilingual narration/alignment, mastering/QC and full acceptance. Original migrations 015–030 unavailable. Existing isolated runtime and media/render limits remain.
