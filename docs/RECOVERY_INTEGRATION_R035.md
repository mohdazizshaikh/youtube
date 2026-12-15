# R035 — Unified localized multilingual delivery (16 December 2026 IST)

Development candidate based on f321dad697dd6c20d853b41822a31eadba0ddf53.

## Delivered
- Compose the existing R034 graphics render, R031 dual-audio mux and optional R032 bilingual subtitle mux in that order. Supports dry or R033 mixed alternate narration. Existing stage validations enforce scene-bound graphics, configured shaped font, original audio packet preservation, exact video frame timestamps, both audio tracks and optional two subtitle round-trips. Output has one re-encoded video track, two audio tracks and optionally two selectable subtitle tracks. Graphics are shared across languages, not switched with audio.
- Preflight graphics review, scene bounds and both saved/alternate caption formats. Existing stage bounds and timeouts retained. Record source, graphics intermediate, alternate WAV, dual-audio intermediate and final SHA-256 hashes, output name and mandatory final review in manifest. No intermediate video files added to package.
- Extend existing POST /timeline/dub-project with optional overlays and graphics_confirmed; require current draft pin and fresh graphics review for nonempty overlays. Reuse existing rights review, active media pin validation, worker lock and post-processing pin checks. Return localized-dual-audio.mp4 or localized-multilingual.mp4, original SRT/VTT and existing dub sidecars, dry and optional mixed WAV, delivery.json. No schema or active media changes.
- Workbench reuses R034 scene selections, adds opt-in combined graphics checkbox and requires graphics review. Graphics edits invalidate combined export approval/download, project changes reset controls. Existing non-graphics exports keep original paths. No automatic translation, voice synthesis or publication.

## Verification
151 focused Python 3.13.5 cases passed in 11.98s (7 new + 144 prior R025–R034), 10 warnings, no failures/skips. Two actual generated-video FFmpeg combined exports (with/without bilingual subtitles) use mixed dub, Hindi/English panels; verify final pixel timing windows and gap, source/final original audio packets, frame timestamps, output stream count and ZIP manifest. Five preflight rejection tests ensure renderer not called on invalid inputs. Core/test exact Git blob identities match local files. Integration changes prepared against pinned remote source, not executed as full staged app.

## Remaining
Direct Git DNS failure, authentic Increment 093 and app/localized_narration.py remain unavailable. Actual professional TTS/ASR and forced alignment unverified; real owner media, browser and full historical regression not accepted. Shared graphics, no animated word captions, existing render limits and timeouts. Next: actual delivery loudness/true-peak and video QC, editorial review bound to final output, authentic staged acceptance. All 55 historical classifications preserved, stable main unchanged. No production readiness.
