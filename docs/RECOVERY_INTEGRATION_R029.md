# R029 — Local speech-based word-time suggestions (16 December 2026 IST)

Development candidate based on 5d848cbba68b2b2230c47d4dea297eed305195a3.

## Delivered
- Optional local Faster-Whisper adapter uses an administrator-controlled absolute model directory and expected SHA-256 fingerprint over sorted per-file digests. Requires model.bin/config.json/tokenizer.json/vocabulary.json, regular files only, maximum 32 files and 4 GiB aggregate. CPU int8, two threads, local_files_only, offline environment flags, isolated temporary WAV and JSON, subprocess timeout 120 seconds. No download code. Offline flags are not an OS network sandbox; use trusted dependencies and a read-only model directory.
- English/Hindi language from narration locale; transcribe actual scene clip with word_timestamps enabled, no text-based timing fallback. Max 60-second scene, 400 words, bounded output; reject invalid, collapsed, overlapping or out-of-scene timestamps. Offset model times into measured project timeline; group words by count, duration, gap and length. Reject excess scene cue count. Model timestamps are ASR estimates, not forced alignment to approved text.
- POST /api/recovery/projects/{project_id}/timeline/word-timing requires exact active narration receipt, scene index and owner reviewer/reason. Existing worker lock, saved narration and PCM verification, post-inference active receipt check; result contains word estimates, probability, proposed cues, model and scene hashes. No writes or publication authority.
- Workbench per-scene analysis and explicit import into unsaved editor; existing caption review/save path remains authoritative. Recognized text can differ from reviewed script or pronunciation substitutions. No automatic adoption.
- Configuration: install a compatible faster-whisper dependency in the trusted runtime interpreter and provision licensed multilingual CTranslate2 model files outside source. Set VIRALOS_R029_MODEL to absolute directory, VIRALOS_R029_MODEL_SHA256 to value returned by recovery_word_timing.model_identity(directory). Neither package nor weights are bundled or auto-installed. Interface reference: https://github.com/SYSTRAN/faster-whisper (word_timestamps and local model loading).

## Verification
80 local Python 3.13.5 cases passed (15 new, 65 R025–R028 regression); new tests exercise fake model adapter, timestamp validation, cue segmentation, model fingerprint and disabled configuration. No actual Faster-Whisper inference: package and model weights absent. Existing synthetic FFmpeg tests ran as regression. New core/test blobs match local files. Route and UI integration prepared against pinned remote source; full staged execution and browser not tested. Direct Git clone DNS failed and original Increment 093 archive absent.

## Next
Provision licensed local model and run real Hindi/English inference with measured quality evidence; implement genuine transcript-conditioned forced alignment and professional voice model acceptance, editable word times and dubbing. No automatic translation or TTS upgrade in R029. All 55 historical classifications unchanged. Stable main unchanged; no production readiness.
