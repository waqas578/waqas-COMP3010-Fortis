# Fortis Deployment & Troubleshooting Log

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
