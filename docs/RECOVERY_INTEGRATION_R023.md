# R023 — Historical narration restoration and archived visual recovery (15 December 2026)

Development candidate based on 2b8f1998395e4f3e63d0de7975d1b2a16d6d80f9.

## Delivered
- Restore selected archived narration WAV/SRT bytes as a new active receipt, preserving historical identity and requiring the same canonical scene snapshot and original text hashes. Validate historical receipt and media digests and all PCM ranges. Explicit fresh listening/voice-rights confirmation required. No synthesis or schema mutation.
- Shared R021 archive/switch transaction archives superseded audio, captions, visual assignments and current render; cancels stale queued jobs and pending checkpoints; blocks running work. Historical files remain immutable. Capacity limits retained; failed transaction rolls back.
- List and download archived visual assets; reassign to the same missing scene after exact archive hash, local decode and fresh owner attribution/rights checks. New receipt binds current narration and archived provenance. No old stock approval silently reused. Existing rendering queue can be used after all visuals are reviewed and a fresh render approval is issued; no automatic regeneration in this increment.
- Workbench controls for historical selection, downloads, restore and reassign. Same-origin static JavaScript copied into fresh staged builds. Existing R021 schema reused.

## Evidence and limitations
42 isolated Python tests passed (12 new, 30 previous); new JS syntax passed. Simplified SQLite fixture and synthetic PCM/media bytes, not actual staged API or real visual decoder/render. Integration code prepared against remote commit-pinned files. Original Increment 093 archive unavailable and direct Git clone DNS blocked; staged database upgrade, browser behavior, real media decode and end-to-end rendering not executed. No owner database touched, no publication or production acceptance.

## Next
Run actual staged integration with authentic archive, finish efficient batch visual reassignment and fresh corrected-render review flow, then continue caption timeline and bilingual dubbing. Historical 55 work packages preserved; MC-06/07/12/36/37/38/54 remain partial. Deliberate scope: restore as fresh receipt, same-scene reuse only, explicit new rights and render approvals. Main unchanged.
