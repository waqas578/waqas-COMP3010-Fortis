# Fortis Deployment & Troubleshooting Log

## Root-cause summary (Issues 1–5)

Stage 1 on Windows (Python 3.14.2, RTX 5060, driver CUDA 13.5). Each row is the diagnosis; the sections below keep the original error text.

| Issue | What failed | Root cause | Fix |
|---|---|---|---|
| 1 | `setup.ps1` stopped during the llama.cpp step | `$ErrorActionPreference = "Stop"` treated pip's "package not installed" stderr warning as a terminating error. The llama.cpp `pip` calls were not wrapped in `Invoke-Native`. | Wrap those `pip uninstall` / `pip install` calls in `Invoke-Native`. |
| 2 | CUDA cu124 wheel installed, then `import llama_cpp` failed | `llama.dll` was on disk, but the cu124 wheel needs a CUDA 12.4 runtime. This machine only exposes CUDA UMD 13.5 and has no CUDA Toolkit installed. | Remove the CUDA wheel and install the official CPU wheel (`llama-cpp-python` 0.3.38). `import llama_cpp` then succeeds. |
| 3 | Offline pytest: 10 failed, 229 passed | No GGUF was loaded, so Fortis correctly refused placeholder reports. Older tests still expected a report file, or hit the stub 409 gate before format and engagement checks. | Monkeypatch `is_stub_backend` only where rendering must be tested offline, and pass `allow_stub=True` on the validation-order cases. Re-run: 239 passed. |
| 4 | Headless server looked stuck after "Seeding framework reference corpus" | A previous interrupted run left `%APPDATA%\Fortis` Chroma in a bad state. Uvicorn also uses `log_level="warning"`, so a healthy server does not print "Uvicorn running". | Restart with `EMBEDDING_BACKEND=hash-stub`, `RERANK_BACKEND=none`, and an isolated `FORTIS_DATA_DIR`. `GET /health` and `GET /` both returned 200. Status stays `degraded` until a GGUF model is downloaded. |
| 5 | Qwen 0.8B file is on disk, but every `/chat` returns HTTP 500 | `llama_backend_init` raises Windows `0xc000001d` (illegal instruction) on an i7-14650HX. The published CPU wheel is the one that imports. | Replace the native DLLs with a local build of 0.3.38 compiled with AVX-512 off. Do not re-run `setup.ps1` afterwards. |

## Note: legacy `OLLAMA_*` settings are unused

* **Date:** 6 December 2026
* **What you see:** `.env.example` still sets `OLLAMA_MODEL=phi` and `OLLAMA_NUM_PARALLEL=1`.
* **What the code does:** `core/config.py` states that `OLLAMA_*` variables are no longer used. The desktop engine is llama.cpp. The model is chosen in the app (Qwen3.5 GGUF tier), not by `OLLAMA_MODEL`.
* **Why it matters:** Changing `OLLAMA_MODEL` in `.env` does not switch the model and is not a deployment failure. The settings that do apply are `EMBEDDING_MODEL`, `MAX_CONTEXT_TOKENS`, `RAG_LEVEL`, and `RERANK_BACKEND`.
* **Change:** Those two lines are commented as legacy in `.env.example` and left in place so older notes still match the file.

## Issue 1: `setup.ps1` Aborts on `pip uninstall llama_cpp_python` Warning

* **Date:** 1 December 2026
* **Stage:** Initial environment setup (`powershell -ExecutionPolicy Bypass -File setup.ps1`)
* **Symptom:** Script terminates during the `llama.cpp` installation step on a clean virtual environment, before the engine wheel is installed.
* **Exact Error Output:**

```text
[ok] Dependencies installed
[..] Installing the local AI engine (llama.cpp, ~200 MB)...
python.exe : WARNING: Skipping llama_cpp_python as it is not installed.
At C:\Users\Waqas\Desktop\waqas-COMP3010-Fortis\setup.ps1:76 char:9
+         & $venvPy -m pip uninstall --disable-pip-version-check --yes  ...
+         ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (WARNING: Skippi... not installed.:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
```

* **Root Cause:** `setup.ps1` sets `$ErrorActionPreference = "Stop"`. On a fresh venv, `pip uninstall llama_cpp_python` prints a harmless warning to stderr. PowerShell treats that stderr output as a terminating `NativeCommandError`, so the script aborts before installing `llama-cpp-python`. The script already defines `Invoke-Native` to tolerate native-command stderr, but the `pip uninstall` / `pip install` calls in the llama.cpp section were not wrapped with it.
* **Resolution:** Wrapped the llama.cpp `pip uninstall` and `pip install` commands in `Invoke-Native` so stderr warnings no longer stop the script. Setup can continue to the engine install step on the next run.

## Issue 2: CUDA `llama-cpp-python` Wheel Installs but Fails to Import

* **Date:** 3 December 2026 (catch-up for 2 December Stage 1 work)
* **Stage:** Local AI engine install after Issue 1 fix (`llama-cpp-python` CUDA cu124 wheel)
* **Environment:** Windows 11, Python 3.14.2, NVIDIA GeForce RTX 5060 Laptop GPU, Driver 621.14 (CUDA UMD 13.5). No CUDA Toolkit directory under `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA`.
* **Symptom:** `pip install` of the official CUDA cu124 wheel (`llama_cpp_python-0.3.37-py3-none-win_amd64.whl`, ~594 MB) completes successfully, but `import llama_cpp` crashes when loading `llama.dll`.
* **Exact Error Output:**

```text
FileNotFoundError: Could not find module
'...\site-packages\llama_cpp\lib\llama.dll' (or one of its dependencies).
RuntimeError: Failed to load shared library
'...\site-packages\llama_cpp\lib\llama.dll': Could not find module ...
```

* **Root Cause:** The wheel file `llama.dll` is present on disk, but its CUDA runtime dependencies do not load. The machine exposes CUDA UMD 13.5 via the NVIDIA driver and has no matching CUDA 12.4 toolkit/runtime install for the cu124 wheel. This is a dependency/runtime mismatch, not a missing `llama.dll` file.
* **Resolution:** Uninstalled the CUDA wheel and installed the official CPU wheel (`llama-cpp-python` 0.3.38 from the llama.cpp CPU index). Verified with `import llama_cpp` → `OK 0.3.38`. Fortis can run on CPU for Stage 1; GPU acceleration can be revisited later if a matching CUDA runtime/toolkit is installed. Also ensured local config is created from `.env.example` during setup so RAG defaults are present without committing secrets.

## Issue 3: Offline pytest Failed on Stub Report Gate

* **Date:** 3 December 2026
* **Stage:** Baseline validation (`pytest desktop/tests/` with `EMBEDDING_BACKEND=hash-stub`)
* **Symptom:** 10 failures in chat history / chat report export / integration report edge cases. Responses said no model was loaded and refused to write placeholder reports; some HTTP cases returned 409 instead of 400/404.
* **Root Cause:** Product behaviour correctly gates stub/placeholder reports when no GGUF is loaded. Several tests still assumed offline stub mode would generate report files, or hit the stub 409 gate before format/engagement validation.
* **Resolution:** Updated the affected tests to monkeypatch `is_stub_backend` only where report rendering must be exercised offline, and to pass `allow_stub=True` on `/report/generate` edge-case checks. Re-ran suite: **239 passed**. See `docs/VALIDATION.md`.

## Issue 4: Headless Startup Appeared Hung on Framework Seeding

* **Date:** 3 December 2026
* **Stage:** Headless check (`python -m server.app --port 8757`)
* **Symptom:** Process logged “Seeding framework reference corpus…” and stopped printing; port 8757 was not listening for several minutes when using the default `%APPDATA%\Fortis` data directory after earlier interrupted runs.
* **Root Cause:** A prior interrupted server left the Chroma persist dir in a bad/locked state. Separately, uvicorn is configured with `log_level="warning"`, so a healthy listen does not print `Uvicorn running`.
* **Resolution:** Restarted with `EMBEDDING_BACKEND=hash-stub`, `RERANK_BACKEND=none`, and an isolated `FORTIS_DATA_DIR=.\.fortis-data-test`. Confirmed `GET /health` → 200 (degraded: no model yet) and `GET /` → 200 UI. Details in `docs/VALIDATION.md`.

## Issue 5: Qwen GGUF downloads, then llama.cpp crashes on init

* **Date:** 13 December 2026
* **Stage:** Pre-enhancement benchmark (`eval/benchmark.py` against `eval/datasets/soc_triage/cases.json`)
* **What was in place:** `Qwen3.5-0.8B-Q4_K_M.gguf` (532,517,120 bytes) selected in `%APPDATA%\Fortis\models`. `GET /health` returned 200 with `"status": "ok"` before any chat call. Engine package is the official CPU wheel `llama-cpp-python` 0.3.38. CPU is Intel Core i7-14650HX. GPU offload was not used (`n_gpu_layers=0`).
* **Symptom:** All eight SOC cases returned HTTP 500 in about 0.1–0.4 seconds. No reply text was produced, so mention recall, citation accuracy, and hallucination rate were not scored.
* **Exact error:**

```text
ERROR:engine.llama_engine:Failed to load model ...\Qwen3.5-0.8B-Q4_K_M.gguf
OSError: [WinError -1073741795] Windows Error 0xc000001d
  File "...\llama_cpp\llama.py", line 208, in __init__
    llama_cpp.llama_backend_init()
```

* **Root cause:** `0xc000001d` is an illegal instruction from `llama_backend_init`. `import llama_cpp` succeeds, so this is not the earlier missing-DLL failure. The wheel's CPU binary does not run on this processor. The AVX2 wheel index has no package for this platform, and rebuilding from source stopped because Windows rejected a path inside the llama.cpp sources that is longer than MAX_PATH.
* **Resolution:** The published wheel was left installed for the Python package, and the native DLLs were replaced with a local build of the same 0.3.38 sources compiled with AVX-512 off (`GGML_AVX512=OFF`, `GGML_NATIVE=OFF`, `GGML_AVX2=ON`). `Llama()` then answered a one-word prompt, and the eight-case benchmark returned HTTP 200. See `eval/results/post-enhancement.json`. Re-running `setup.ps1` installs the published wheel again and brings the crash back.
