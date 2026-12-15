# R032 — Integrated bilingual MP4 delivery (16 December 2026 IST)

Development candidate based on 60fa17117f55dafbb4867294b2729d88dc1f00ae.

## Delivered
- Optional second-stage FFmpeg mux on the R031 verified dual-audio derivative. Adds original saved SRT and alternate SRT from the reviewed scene assembly as two selectable mov_text streams with appropriate language tags. Validates scene-bounded cues and plain caption text; markup-like brackets fail closed. No translation, burned-in captions or extra audio/video encoding.
- Verify exact output stream topology (one video, two audio, two subtitle), original and target language tags, original audio/subtitle default dispositions, all three copied stream packet hashes and PTS/DTS/duration, plus decoded SRT round-trip for both subtitle tracks. Bounded source/output and existing tool timeout. Original subtitle is explicitly default because MP4 muxer automatically selected the first subtitle in initial testing. Player preferences may override defaults.
- Extend existing POST /timeline/dub-project with optional embed_bilingual_subtitles (false by default, requires draft pin). Reuses current media validation, owner review, worker lock and post-export pin checks. When enabled, delivery contains multilingual.mp4 instead of dual-audio.mp4, dub.wav, dub.srt/vtt, original.srt/vtt and delivery.json with file hashes and language/default metadata. Existing audio-only and dual-audio exports remain compatible. No database changes.
- Workbench opt-in checkbox enabled only with current draft export; changes reset approval. Original active media untouched; no publication authority.

## Evidence
117 local Python 3.13.5 tests passed in 5.43s (7 new + 110 prior R025–R031). Actual generated H.264/AAC dual-audio source converted to bilingual MP4; both subtitle streams extracted and compared, all copied packet hashes/timestamps verified. Six rejection cases. Initial real mux test failed due to automatic first-subtitle default selection; set and verify original subtitle default and reran full focused suite successfully. New core/test blobs match tested local files. Route and UI edits based on pinned remote files, not executed in full staged runtime. No browser playback, actual owner media or speech model acceptance.

## Remaining
Original Increment 093 archive and app/localized_narration.py unresolved as recorded in R030/R031. Professional TTS/ASR and genuine forced alignment unverified. Dub gain, background music mix and localized graphics remain pending; alternate audio is supplied speech only. All 55 historical work package classifications retained. Stable main unchanged; no production-ready claim.
