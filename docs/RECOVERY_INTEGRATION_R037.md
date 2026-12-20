## R037 Workbench checkpoint

R037 Workbench follow-up: current-draft QC now enables four explicit editorial attestations, per-warning acknowledgements and a private receipt download. Project reset and QC refresh clear review state; stale responses are ignored. Server API remains authoritative. No persistent history, derivative approval or publication gate. Source integration only; browser and full runtime tests not executed.

## R037 server-side review checkpoint

R037 follow-up (20 December 2026): current-draft editorial review API implemented at /timeline/editorial-review. QC endpoint returns canonical report SHA-256; review recomputes QC from pinned server media, checks exact hashes and attestations, and rechecks active pins under worker lock. Receipt is private, nonpersistent and does not authorize publication. API source integration not executed in full runtime; UI, persistent history and final derivative review remain pending.

# R037 — Partial editorial review

R037 partial (20 December 2026): hash-bound private editorial receipt core implemented; five isolated checks passed using synthetic byte fixtures. No API/UI, authenticated review, persistent history or release gate yet. Full regression unavailable; no publication authority.

The core requires full-watch, all-audio, captions and graphics attestations, exact media and QC hashes, reviewer/note and all warning acknowledgements. QC is supplied data, not authenticated. MP4 signature check is not decoding. Next integrate server-generated QC, review endpoint and persistent history. Prior 55 classifications unchanged.
