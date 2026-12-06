# Stage 1 operational baseline

Snapshot for this fork on 6 December 2026. Commands and raw results are in `docs/VALIDATION.md`. Failures and fixes are in `docs/TROUBLESHOOTING.md`. How to repeat the checks is in `docs/WINDOWS-SETUP-CHECK.md`.

This note stays on `fix/deployment-setup`. It was not merged into the upstream `kenobicjj/Fortis` repository.

## What is operational

| Check | Result |
|---|---|
| Host | Windows 11, Python 3.14.2, NVIDIA GeForce RTX 5060 Laptop, driver CUDA 13.5, no CUDA Toolkit installed |
| Engine | `llama-cpp-python` 0.3.38 CPU wheel. `import llama_cpp` succeeds. The CUDA cu124 wheel installs but does not load. |
| Config | `.env` is created from `.env.example` and is gitignored. `OLLAMA_MODEL` does not select the model. The app uses a llama.cpp GGUF tier. |
| Offline tests | `pytest desktop/tests` with `EMBEDDING_BACKEND=hash-stub`: **239 passed**, 0 failed (3 December 2026) |
| Headless | `GET /health` and `GET /` on port 8757 both returned 200. Health status is `degraded` because no GGUF is loaded yet. Twelve framework corpora are seeded, including NIST CSF, OWASP Top 10, CIS Controls, and MITRE ATT&CK. |

## What is not in this baseline

A Qwen3.5 GGUF model has not been downloaded. Until that happens, chat uses stub replies and report generation refuses to write a client report. That is the starting point for later evaluation on the `training/` labs, not a Stage 1 failure.
