# R019 focused local evidence

Command: python -m pytest -q --junitxml=focused.xml (isolated directory containing the new module and test file).

Result: 16 passed in 0.06s, Python 3.13.5. Tests validate exact decoded PCM, four invalid indices, and ten damaged input cases. Synthetic WAV fixture only.

SHA-256:
- app/recovery_scene_audio.py: a9e98adc1d715a4220035e30786491217139448338c5c4da9fe33020927fc9a2
- tests/test_recovery_scene_audio.py: fbec8ff8a9324f5ed370d0961396687c84088c79561aff191f213812b49e5764

No full runtime or browser test claimed. Full original archive not available. Integration changes reviewed against commit-pinned remote source; not executed locally.
