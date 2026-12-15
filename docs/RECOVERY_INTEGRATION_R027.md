# R027 — Selectable embedded subtitles (16 December 2026 IST)

Development candidate based on 3b16fe4cce2fca626ce4112eb0b703348785e77f.

## Delivered
- Local FFmpeg mov_text MP4 derivative from saved SRT with explicit Hindi (hin) or English (eng) language metadata. No translation, no video/audio re-encoding, no permanent burned-in text. Reject unexpected source streams, unsupported language, bad caption hash, markup-like angle/curly brackets, failed packet comparison or decoded caption round-trip. Validate one subtitle stream and language; compare every source/output audio/video packet SHA-256 and PTS/DTS/duration as reported by ffprobe. Input 64 MiB limit; output bounded to 65 MiB; individual tool invocation timeout 45 seconds.
- GET /api/recovery/projects/{project_id}/timeline/embedded/{narration_pin}/{draft_pin}/{language} uses existing visual-state and sidecar-delivery validation, worker lock and post-export current receipt recheck. Private MP4 download with source receipt pins and output hash headers. No changes to database or original draft. Existing SRT/WebVTT ZIP available.
- Timeline language-tag selector and download link bound to inspected saved narration and draft; unsaved edits excluded. Player support for mov_text may differ. No automatic publishing.

## Verification
51 local Python 3.13.5 tests passed (6 new and 45 prior caption regression). FFmpeg/ffprobe 7.1.5 real synthetic H.264/AAC source mux with Hindi/English text, multiline captions and gaps for both language tags; packet hashes/timestamps and subtitle extraction checked by core. Four rejection cases. An initial markup test revealed formatting round-trip ambiguity; resolved by rejecting bracket markup in embedded export. See evidence for exact source/test hashes. Full staged API and UI wiring not executed locally; actual owner/TTS media and browser compatibility not tested. Direct Git clone DNS unavailable; original Increment 093 archive absent.

## Next
Multiple scene-bounded caption cues, genuine word alignment, professional local voice models, bilingual audio tracks and editorial acceptance. Original stable main and all 55 historical package classifications retained. No schema changes, automatic publication or production-readiness claim. Deliberate scope: one selectable language-tagged track, sidecar fallback for markup, export derivative only.
