# R020 — Non-destructive single-scene narration correction (15 December 2026)

Development candidate based on R019 commit 2264d284f73b07c432fcd0024147b0f17b436635.

## Delivered
- Workbench scene selector, exact corrected spoken text, explicit owner/voice-rights confirmation and private ZIP download. Existing reviewer and reason fields apply.
- POST /api/recovery/projects/{project_id}/narration/correction-candidate binds the exact saved narration receipt and unchanged scene snapshot. Requires the same configured local engine/profile as the original and rechecks configuration after synthesis. Uses the existing worker and narration admission locks. Only the selected scene is synthesized; no recursive pronunciation mapping of explicit replacement text.
- Verify source receipt and full WAV, every original PCM scene hash and canonical scene text hash. Splice one compatible mono PCM clip; preserve all other decoded samples, recalculate scene sample positions and original SRT cues. ZIP includes narration.wav, captions.srt and correction.json with source/output hashes, selected correction, owner attestation and measured scene timing.
- No active database or video mutation. No publishing, voice model download or external calls. Candidate text is not independently translated or fact-checked. Owner must preserve meaning and listen before adoption.

## Verification
12 isolated core tests passed in Python 3.13.5: first/middle/last scene replacement, unaffected PCM, original Hindi/English caption text, hash receipts, and nine rejection cases. Synthetic PCM fixtures, not actual TTS or route execution. See docs/evidence/RECOVERY_R020/REPORT.md. The original Increment 093 archive is absent in this session; Git clone DNS unavailable. Remote source integration was inspected but not executed in the complete staged runtime.

## Next gate
Adopt reviewed correction atomically into a versioned narration ledger, preserve previous narration and render bytes, invalidate dependent visual receipts and stale jobs/checkpoints, and test failure rollback, route/browser flow and staged database upgrade. No guessed historical migrations. Private ZIP first is a deliberate safety boundary; it is not persisted version history or an accepted active correction. MC-27/28/36/37 remain partial or externally blocked as previously classified. All 55 historical packages retained. Main remains unchanged.
