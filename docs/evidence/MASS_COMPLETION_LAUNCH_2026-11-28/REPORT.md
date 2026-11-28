# Consolidated Launch integration evidence — 2026-11-28

Input local checkpoint `b368017a74d5d6428d6bc0b2a5a5f5f9e7c6f9a6` from the verified Phase 16D source archive; remote parent `1dcc43a3f0e270770757e257289d1a8ee8aee743`. Imported local Git history is separate from upstream. Original requirement files and 24-video matrix unchanged. The prior 2008-test checkpoint's 117 previously unfinished node IDs passed (prior-remaining.ids/log); together with prior disjoint runs (896+995) this covers all prior 2008 tests, not a single uninterrupted run. Preserve original interrupt log.

Current runtime: Linux, Python 3.13.5, SQLite 3.46.1, FFmpeg/ffprobe present, RAQM available. Hosted target Python 3.12 not installed in this runtime. Piper/Ollama absent. All tests use synthetic test data; no actual owner payment, source truth, voice or account acceptance. No publication or new hosted CI.

| Run | Result | Evidence |
|---|---|---|
| Prior checkpoint remaining node IDs | 117 passed, exit 0 | prior-remaining.ids, prior-remaining.log |
| Initial targeted integration | 50 passed, 1 test error (test attempted to mutate immutable canonical source) | targeted-initial.log |
| Corrected targeted integration | 51 passed | targeted-rerun.log |
| Final targeted integration (sports, finance, observed comparisons, migration and existing product paths) | 55 passed | targeted-final.log |
| Full collection | 2037 tests, 69 files | collection.log |
| Current full regression 1 | 678 passed, exit 0 (246.67 s) | mc2-full-1.files/log |
| Current full regression 2 | 594 passed, exit 0 (235.79 s) | mc2-full-2.files/log |
| Current full regression 3 | 765 passed, 1 warning, exit 0 (228.61 s) | mc2-full-3.files/log |
| Real CPU Studio smoke | PASS MP4, technical QC, publication block | studio-smoke.log |
| Actual migration 014 data recovery | PASS backup/verify/restore/readback | restore_smoke.py, restore-smoke.log |
| Actual Chromium UI smoke | BLOCKED: net::ERR_BLOCKED_BY_ADMINISTRATOR on loopback navigation; not a successful browser test | browser_smoke.py, browser-smoke.log |
| Python and JavaScript syntax, git diff check | PASS | local exit 0 |

All 2037 collected tests accounted for exactly once by the three disjoint file groups (23+22+24 files, 678+594+765 tests); no failures, errors or skips. One existing intentional duplicate ZIP-name warning. The full regression batches cover all test files on the same application source; evidence and documentation updated afterwards. Overlapping targeted counts are not added to full totals. The optional browser attempt is a separate failed environment gate, not included in pytest. No attempt to bypass environment policy. Supported Python 3.12, owner-run physical Windows and actual browser validation remain pending. No remote publication.

Four newly integrated product deliverables: Cricket source-linked arithmetic and claim creation; NFL source-linked regulation calculation and claim creation; canonical channel finance/hardware quote workflow; saved historical observational window comparison. 13 broad packages now integration-advanced partial, 32 existing partial, 3 inventory required, 7 external acceptance blocked; all 55 preserved. No broad package fully accepted. No tests counted as development tasks. See operator guide and canonical requirements.
