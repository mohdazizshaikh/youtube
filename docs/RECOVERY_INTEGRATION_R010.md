# R010 — Opt-in Pexels acquisition and visual revision, 15 December 2026

## Delivered
- Server-side Pexels photo/video search using documented `/v1/search` and `/v1/videos/search` endpoints, explicit per-action network consent plus `VIRALOS_R010_ENABLE_PEXELS=1`, and a local `VIRALOS_PEXELS_API_KEY` environment variable. Only owner-entered search terms are transmitted, not the scene script. Key stays on server and is never sent to the CDN. No redirect or proxy support; fixed HTTPS hosts, TLS, bounded response size and request timeouts. Official reference: https://www.pexels.com/api/documentation/.
- Reviewed acquisition fetches the exact selected CDN URL from a current live discovery receipt, validates the downloaded PNG/JPEG/MP4 through the existing bounded media pipeline and records URL and byte SHA-256 with creator attribution. Offline import cannot be promoted to live acquisition. Independent rights or provider-origin content authenticity are not asserted. The 2 MiB per-asset limit and short-video filtering remain; many real provider results may exceed these limits.
- Explicit local visual replacement checks rights, current snapshot and no active render, atomically archives previous asset and any prior draft MP4 plus receipts, invalidates the current draft, and permits a new render. Old job records remain historical. Ten revisions per project maximum. Revision history validates archived hashes; no restore/export UI yet.
- Workbench controls for opt-in search, acquisition, local replacement and revision history. No unattended network requests, model calls or publication. Separate R010 schema; rebuild an isolated copy from the original 001–014 baseline, preserve older staged databases and the owner database. Increment 093 remains pinned separately; original migrations 015–030 missing.

## Evidence
55 focused tests passed: 45 transport/parser/queue/media/audit/release and 10 staged runtime/end-to-end. Mock HTTP responses tested redirects, host rejection, MIME/encoding/size/length checks and key isolation. Mock provider search/download integrated for both photo and video, plus actual local FFmpeg render, replacement, archived old MP4 byte equality, stale download 404, active-job replacement rejection and rerender with different hash. Actual eSpeak speech; Piper protocol fixture only. No live Pexels credential, independent licensing, native browser, physical Windows, owner database or full regression acceptance. Node syntax and Python compilation passed.

Evidence: `docs/evidence/RECOVERY_R010/focused.xml`, `runtime.xml`.

## Remaining
P0: unattended bounded orchestration; stock replacement workflow and larger validated media acquisition; staged database upgrade preserving R009 work; integrated dependency delivery. P1: motion, HD rendering, professional voices/alignment, mastering, full regression and release acceptance. All 55 broad package IDs and historical acceptance classifications retained; no broad package closed.
