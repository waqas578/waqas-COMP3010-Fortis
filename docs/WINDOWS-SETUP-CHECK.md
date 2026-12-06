# Windows setup verification checklist

Use this after cloning the repo on Windows. It checks that Stage 1 is actually runnable. Failure detail is in `docs/TROUBLESHOOTING.md`. Measured results from 3 December 2026 are in `docs/VALIDATION.md`.

Machine this was verified on: Windows 11, Python 3.14.2, NVIDIA GeForce RTX 5060 Laptop (driver CUDA 13.5, no CUDA Toolkit installed). The working engine is the CPU wheel `llama-cpp-python` 0.3.38.

## 1. Install

From the repo root:

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

Pass criteria:

- Script prints `[ok] Dependencies present` or installs them, then reaches the llama.cpp step without a `NativeCommandError`.
- `.\.venv\Scripts\python.exe -c "import llama_cpp; print(llama_cpp.__version__)"` prints a version (here: `0.3.38`).
- A local `.env` exists. It is gitignored. If it was missing, `setup.ps1` copies it from `.env.example`.

If `import llama_cpp` fails after a CUDA wheel install, the cu124 build does not match CUDA 13.5. Remove it and install the CPU wheel:

```powershell
.\.venv\Scripts\python.exe -m pip uninstall -y llama-cpp-python
.\.venv\Scripts\python.exe -m pip install --only-binary :all: llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

## 2. Offline tests

No model download. Hash embeddings keep the run offline.

```powershell
$env:EMBEDDING_BACKEND = "hash-stub"
.\.venv\Scripts\python.exe -m pytest desktop\tests\ -q --no-header
```

Pass criteria: `239 passed`. A stub-mode warning in the log is expected.

## 3. Headless server

```powershell
$env:EMBEDDING_BACKEND = "hash-stub"
$env:RERANK_BACKEND = "none"
$env:FORTIS_DATA_DIR = ".\.fortis-data-test"
.\.venv\Scripts\python.exe -m server.app --port 8757
```

`FORTIS_DATA_DIR` keeps this check off `%APPDATA%\Fortis` so a locked Chroma folder from an earlier run cannot stall seeding. `.fortis-data-test/` is gitignored. The server does not print `Uvicorn running` (`log_level="warning"`). Check the port instead:

```powershell
Invoke-WebRequest http://127.0.0.1:8757/health -UseBasicParsing
Invoke-WebRequest http://127.0.0.1:8757/ -UseBasicParsing
```

Pass criteria:

- `/health` returns 200. `status` is `degraded` until a GGUF model is loaded. `frameworks_loaded` lists the seed corpus (NIST CSF, OWASP, CIS, MITRE ATT&CK, and the other built-in frameworks).
- `/` returns 200 and the chat UI HTML.

Stop the server when finished (Ctrl+C).

## 4. Desktop app

```powershell
.\.venv\Scripts\python.exe desktop\app.py
```

Pass criteria: the window opens. **Model** still needs a one-time GGUF download (about 3.4 GB for the default tier) before chat answers are from a real model. Until then, report generation stays on the stub gate and will not write a client report.
