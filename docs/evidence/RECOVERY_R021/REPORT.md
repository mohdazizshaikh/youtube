# R021 local isolated evidence

Command: python -m pytest -q --junitxml=focused.xml in isolated workspace with R020 source, R021 core/schema and focused tests.
Python 3.13.5; 20 passed in 0.10s (8 new + 12 prior regression). SQLite in-memory fixture uses simplified preexisting tables; R021 SQL executed exactly. No actual owner database, live provider, staged API or browser tested.

Exact SHA-256:
- app/recovery_narration_versions.py: 53caa84786dba543e7cb9daac1e972544b0f178d06702fc4a19222e03e9c2ce9
- tests/test_recovery_narration_versions.py: 976471be6ad8d0c3883d6e324b23159ad9a5b84db9ca024eac1b78a3692fa1c8
- sql/recovery/R021_narration_versions.sql: 903eee61e1dbebc5965e7b7ec891b669abc9183af5b8a979f84357cae461f897
- app/recovery_narration_correction.py: 2e7fc749846fddc078b3e947223faa47c2017992b068bc997777fd9edb61ecbf
- tests/test_recovery_narration_correction.py: d4e1435aefa3f586d52802a11f1f9185b2bb29b6071442c347465d87e47f66fd
