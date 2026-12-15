# R026 local test evidence

Python 3.13.5; isolated /mnt/data/r026 workspace.
Command: python -m pytest -q
Result: 45 passed in 0.13s (19 new, 26 R025 regression).
- Four retiming duration cases; candidate ZIP preservation and explicit adoption check; six rejection cases.
- Exact delivery archive and manifest; seven delivery rejection cases.
- R025 scene/SRT/UTF-8/WebVTT regressions.

SHA-256:
- app/recovery_caption_delivery.py: 4e6fe639fc002ca0f7120b46aba5f574603ae1ce18d77edb210420deef8aebce
- tests/test_recovery_caption_delivery.py: 32f6b783479bb80821ad712b9eb42e15a30d0182e9dcaca0a658fc9f0f8c75c9
- app/recovery_caption_timeline.py: 90d53073e64ab999bebc80241c1416fb046c41e4ac3c23895db01c448d82b752

Exact new local Git blob IDs 990ea727fb37a0deedb8950adfee22c3e72cc813 and 96b28aa729b1f08cb2cca72b48b8c46771bad91c matched remote blob creation results. Integration edits prepared from commit-pinned remote source; not executed locally as full runtime. Direct git ls-remote failed DNS. Synthetic media only; no actual TTS, decoder, browser, full staged transaction, prior complete suite or production acceptance claim.
