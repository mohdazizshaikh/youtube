# R033 — Alternate-language audio mixer (16 December 2026 IST)

Development candidate based on e868199aede48cbd56276b87783ac8bb38c36603.

## Delivered
- Optional deterministic mono PCM16 mix on the assembled R031 alternate narration. Voice gain -18 to +12 dB, music -36 to 0 dB, ducking -24 to 0 dB, integer values. Optional separately supplied music WAV must have exactly the source sample rate/count and mono PCM16 format; reject silence, truncation or invalid format. No stem separation, music extraction, resampling or looping.
- RMS detector on unscaled voice, 20 ms blocks, threshold 0.01 full scale (about -40 dBFS), 40 ms attack/250 ms release and interpolated music envelope. This is signal-energy ducking, not speech recognition. Global attenuation to -1 dBFS sample peak and optional normalization with <=6 dB boost. Not LUFS, intersample true peak or professional mastering certification; AAC may introduce peaks.
- Add optional mix object to existing POST /timeline/dub-project. Require fresh music rights and attribution for any music upload, bounded encoded size, same active narration and reviewed dub inputs. Keep original dry dub.wav; mixed-dub.wav and mix metadata/hash in delivery manifest. Optional video uses mixed alternate track through verified R031/R032 mux, original audio/video packets remain intact. No new schema or publication authority; final listening review required.
- Workbench opt-in controls, numeric gain fields, optional music upload and rights/attribution, approval invalidation and project reset. Existing no-mix delivery unchanged.

## Verification
132 local Python 3.13.5 tests passed in 6.50s (15 new + 117 prior R025–R032). New cases cover ducking attack/release, high-gain peak protection, normalization cap, voice-only gain, ten invalid inputs and actual mixed five-stream FFmpeg export. Core/test Git blob identities match local files. API and Workbench edited against pinned remote source; no full staged execution or browser check. Synthetic test audio only, not listening quality acceptance. Direct Git clone DNS failed. Authentic Increment 093 and app/localized_narration.py remain unavailable; actual professional TTS/ASR and forced alignment unverified.

## Next
Authentic recovery and model acceptance remain P0. Continue localized on-screen graphic overlays, loudness/true-peak measurement and editorial quality checks. All 55 historical classifications retained. Stable main unchanged. No production-readiness claim.
