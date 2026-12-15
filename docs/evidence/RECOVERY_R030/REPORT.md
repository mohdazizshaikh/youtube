# R030 isolated local test evidence

Python 3.13.5; /mnt/data/r030 (copied R029).
Command: python -m pytest -q
Result: 98 passed in 2.67s (18 new + 80 prior).
- 4 reference WER cases, 5 invalid reference cases.
- 2 sample-exact PCM padding cases, 7 invalid dub cases.
- R025–R029 prior regression, including real synthetic FFmpeg mux.

Exact SHA-256:
- app/recovery_speech_review.py: 4e471c92268749ead0457bb1abd73ffc168735916f1c17a2c1fd34d832c9aa3a
- tests/test_recovery_speech_review.py: e38ec4f8574ff89204644684ccd7661e5fec1eeea52436f9aead19ec983ac562

Local Git blob IDs 55151be3ad6a7b266a57d6da16a910a6da88a831 and f2dc63e8bb7beaac1e3b97d52d8bc458ab9dff95 matched remote creation. Integration routes/JS/HTML not executed in full staged runtime. No actual model, TTS, owner recording or browser acceptance. git ls-remote failed DNS. Exact R029 tree lacks app/localized_narration.py (direct fetch 404; recursive tree nontruncated). Original Increment 093 absent locally. Full historical regression not claimed.
