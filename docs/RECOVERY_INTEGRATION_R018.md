# R018 — Local multilingual voice profiles and reviewed pronunciation, 15 December 2026

## Delivered
- Optional trusted local JSON profile per locale, selected by `VIRALOS_R018_VOICE_PROFILE_HI_IN`, `VIRALOS_R018_VOICE_PROFILE_EN_IN`, or `VIRALOS_R018_VOICE_PROFILE_EN_US`. Each variable points to an absolute local file. The existing R006 engine and executable/model configuration still apply. No downloads, network synthesis or user-supplied executable paths.
- Strict 16 KiB file limit, duplicate/unknown field rejection, exact locale, up to 32 literal pronunciation mappings (1–80 characters each), bounded spoken scene length of 900 characters. eSpeak supports 100–220 WPM, pitch 20–80 and variants m1/m2/f1/f2. Piper accepts pronunciation mappings only; it rejects eSpeak controls. No claim that generic English is an Indian accent.
- Workbench's existing narration inspection displays the exact original and spoken scene text when a profile is configured. Substitutions are case-sensitive, literal, nonrecursive and respect Unicode letter/mark/number boundaries; longer keys take precedence. Review substitutions for accuracy and rights before approval. The canonical reviewed script, scene spec and SRT cue text remain original; new scene receipts separately hash the actual text sent to synthesis. SRT times use measured PCM scene boundaries, not word-level alignment.
- Voice profile raw SHA-256 and validated settings participate in the existing exact scene/voice snapshot; changed configuration invalidates stale approvals and is rechecked after synthesis. Worker and pipeline retain existing owner/rights gates, job hashes and persisted narration semantics. When no profile is configured, legacy voice metadata and command format remain unchanged. Existing R016 schema reused; already generated narration is not silently replaced.

## Example profile

```json
{"locale":"en-US","speed_wpm":145,"pitch":55,"variant":"f1","pronunciations":{"API":"A P I"}}
```

Save it locally and set `VIRALOS_R018_VOICE_PROFILE_EN_US` to its absolute path in the runtime and worker environments. For Piper omit speed, pitch and variant. Inspect the voice and both texts, approve the exact snapshot, then run the existing queue/checkpoint workflow. No profile file is required for previous behavior. Profile replacement requires a new inspection and approval; this does not regenerate existing narration.

## Verification
96 distinct focused tests passed: 11 new voice tests (real eSpeak PCM for hi-IN/en-IN/en-US, bounded configuration, literal Unicode boundaries, original captions), 4 staged research-to-video E2E cases, 10 staged runtime/clone cases, 66 broader media/audio/queue/stock/audit/release cases and 5 localized preview cases. Hindi E2E verifies configured voice via CLI worker, stale approval rejection, spoken versus original hashes and actual mastered MP4; Piper remains a synthetic executable-protocol fixture. Initial foreground combined E2E command reached the tool execution limit; final separate run completed all four cases. FFmpeg render performance is environment-dependent. Evidence: `docs/evidence/RECOVERY_R018/`. Python compilation, Workbench JS syntax and Git whitespace checks passed.

## Remaining
Actual licensed professional Piper voice-model inference, subjective voice quality, genuine dubbing, word alignment, editable voice/timeline UI, complete recovered dependency integration and cross-stage continuation, true moving-shot transitions, native browser/Windows, owner database, live provider and full acceptance remain open. Original numbered migrations 015–030 remain unavailable. Profile bounds and administrator-file configuration are engineering defaults chosen to preserve existing schemas and exact approvals. All 55 historical package IDs and classifications retained; no broad package closed and no publication authority.
