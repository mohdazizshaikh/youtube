# R028 — Multi-cue subtitle studio (16 December 2026 IST)

Development candidate based on bda26e19d8e6eb4342b177369968777edc2349b9.

## Delivered
- Caption validator and SRT parser support 1–20 ordered non-overlapping cues per measured scene, up to 500 total, retaining the 100 KB encoded limit and 900 characters per cue. Each measured scene must have at least one cue. SRT scene identity is derived from validated timestamp bounds; cross-scene cues, missing scenes, overlap, invalid duration and excess capacity are rejected. Existing one-cue SRTs remain supported.
- Speech-correction retiming maps each cue independently using its scene's old/new measured bounds. Start uses floor, end uses ceil; clamp rounded start to preceding end to prevent overlap. If a cue collapses, reject the correction without dropping text. Existing one-cue timing behavior remains unchanged. Existing correction adoption recomputes expected cues and requires review.
- Workbench groups editable cues by measured scene, previews the active unsaved cue and provides split at text cursor (word boundary; playhead if strictly inside cue, otherwise midpoint) and merge with next cue in the same scene (spans any gap). Edits reset approval. Current API accepts up to 500 cues. Existing receipt-pinned save, history, sidecar and embedded export remain wired; no new schema or publication permission.
- Existing R027 subtitle mux verifies packets and extracted cues, now using multi-cue parser. One selectable language-tagged subtitle stream, not multiple language tracks.

## Verification
65 local Python 3.13.5 cases passed in 2.19s (14 new, 51 previous R025–R027 regressions). New cases cover multi-cue round-trip, merge revision, four retiming lengths, six invalid cue cases, too-short corrected scene, and real synthetic H.264/AAC multi-cue FFmpeg mux. New Workbench JS passes Node syntax check. Exact local Git blobs matched remote creation. Actual staged API and browser split/merge behavior not exercised. Original Increment 093 archive unavailable and direct Git DNS failed. Full historical suite and owner media acceptance not claimed.

## Scope and next
No automatic acoustic alignment, automatic translation, freeform cross-scene cues, or multiple language tracks. Manual editor uses word-boundary split and explicit review. Retiming is conservative when compressed timing cannot fit all cues. Next: actual staged integration, professional local voice and genuine word-alignment support, bilingual scene dubbing and language tracks. Preserve all 55 historical classifications. Stable main unchanged; no production-readiness claim.
