# R026 — Correction-aware subtitle persistence and private delivery (16 December 2026 IST)

Development candidate based on f55f385e230956727aa2a1f72a346ca67bd2934a.

## Delivered
- R020 correction generation now reads the exact saved SRT, preserves each reviewed cue's text, and proportionally maps cue start/end offsets into the new measured scene boundaries (floor start, ceil end). Unchanged-duration scenes retain relative timing; later scenes move with the new audio boundaries. Validate prior caption digest, scene identities, measured timing and resulting cue bounds. Rebuild the private correction ZIP and caption digest, retaining generated WAV bytes.
- R021 adoption recomputes expected retiming against the current saved caption bytes and requires an explicit caption-review confirmation for new candidates; legacy candidates on editorial-caption bases are rejected. Existing legacy commands/candidates on noneditorial bases remain compatible. Historical restoration retains caption revision metadata. Existing atomic archive/switch and stale-work cancellation unchanged.
- GET /api/recovery/projects/{project_id}/timeline/delivery/{narration_pin}/{draft_pin} packages current MP4, exact saved SRT, escaped WebVTT and delivery.json containing both receipt pins and per-file SHA-256. Existing visual-state checks bind narration and render; package additionally validates receipt and media hashes. Stale pins, missing visuals or changed content are rejected. 64 MiB MP4 limit; ZIP stored without transcoding. Read-only private sidecar delivery, no publication authority.
- Workbench correction confirmation explicitly includes caption timing and text. Timeline exposes a pinned delivery download only when the inspected current draft exists; unsaved caption edits are excluded. No schema changes.

## Verification
45 actual local Python 3.13.5 tests passed: 19 new delivery/retiming cases and 26 existing R025 caption regressions. Exact new core/test Git blob identities checked against local files. Tests use synthetic measured metadata and synthetic candidate/draft bytes; no live speech, media decoding, full database adoption or staged route/browser execution claimed. Git direct DNS unavailable; authentic Increment 093 archive absent in this workspace.

## Scope and remaining
Proportional retiming is not forced acoustic alignment; owner must review text and meaning after speech correction. One cue per measured scene. Captions remain sidecars; no muxed or burned-in track. Full R020–R024 suite not rerun. Full staged recovery, actual local TTS, browser/media acceptance, professional voice integration, genuine word alignment, bilingual dubbing and editorial release review pending. All 55 historical classifications retained. Stable main not modified. No owner data or publication action.
