# R034 — Localized scene graphics (16 December 2026 IST)

Development candidate based on 344e6595b34e00145546e42d00d8db7e7110ad78.

## Delivered
- Up to eight reviewed graphics, one per measured scene, minimum 200 ms within scene bounds, 120 characters, title (top) or lower third (bottom). Reject duplicate scenes, control characters, invalid timing and text that does not fit two lines. Fixed white text on translucent dark panel with margins. No automatic translation or animated words.
- Local administrator config: VIRALOS_R034_FONT absolute licensed TTF/OTF file, VIRALOS_R034_FONT_SHA256 SHA-256 of its bytes. Requires Pillow with RAQM complex shaping and fontTools. Pin and glyph coverage checked, missing glyphs rejected rather than silent fallback. No font files bundled or published.
- Pillow shapes text into RGBA panels; FFmpeg overlays per half-open timing window, re-encodes video to H.264, copies original audio, checks output dimensions, exact video frame timestamps and audio packet hashes/timing. Limits: 64 MiB input/output, 160x90 through 1920x1080, source video up to 301 seconds; existing media tool 45-second timeout. Longer or more complex renders may time out.
- POST /api/recovery/projects/{project_id}/timeline/graphics accepts exact narration and draft pins, overlays and fresh owner/graphics confirmation. Reuses pinned delivery validation and worker lock, rechecks current pins, returns graphics.mp4, original caption SRT/VTT and graphics.json with font/source/output hashes and review metadata. Separate private derivative only; no adoption, no combined dual-audio or embedded subtitle export, no publication.
- Timeline editor creates scene-local fields, title/lower-third style, text and times. Edits invalidate approval and prior download; project changes revoke blob URLs; stale responses suppressed. No schema changes.

## Verification
144 focused local tests passed in 8.37s (12 new + 132 prior R025–R033). Actual FFmpeg test on generated H.264/AAC source rendered Hindi and English in specified windows, verified bright text pixels present in both windows and absent in gap, original audio packets and frame timestamps preserved. Local FreeSans font and Pillow RAQM/fontTools used; glyph appearance needs human review. Other tests cover font fingerprint, shaped panel, text fit and eight invalid graphics inputs. Four warnings; no failures or skips. Core/test exact Git blob IDs matched local files. Route and UI edits prepared against pinned source; staged API/browser not executed.

## Remaining
Direct git clone DNS failure; original Increment 093 and app/localized_narration.py unavailable. Real professional TTS/ASR and forced alignment remain unverified. Combined graphics/dub delivery, animated word-level captions, integrated loudness/true-peak QC and editorial approval remain pending. All 55 historical work package classifications preserved. Stable main unchanged. No production-readiness claim.
