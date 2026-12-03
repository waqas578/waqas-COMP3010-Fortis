# Stage 1 Validation Log

## 3 December 2026 — Offline pytest + headless startup

### Offline pytest (`desktop/tests/`)

Command:

```powershell
$env:EMBEDDING_BACKEND = "hash-stub"
.\.venv\Scripts\python.exe -m pytest desktop\tests\ -q --no-header
```

| Run | Result |
|---|---|
| Before test fixes | **10 failed**, 229 passed (~15s) |
| After test fixes | **239 passed**, 0 failed (~12s) |

Initial failures were concentrated in chat/report paths: with no GGUF loaded, Fortis correctly blocks placeholder reports (`chat_stub_gate_reply` / HTTP 409). Several older tests still expected report files to be written in that offline stub state. Tests were updated to either bypass the gate with an explicit monkeypatch (when verifying rendering) or pass `allow_stub=True` (when verifying API validation order). Dedicated stub-gate tests remain and still pass.

### Headless server (`python -m server.app --port 8757`)

Command (isolated data dir to avoid a locked `%APPDATA%\Fortis\chroma` from a prior hung process):

```powershell
$env:EMBEDDING_BACKEND = "hash-stub"
$env:FORTIS_DATA_DIR = ".\.fortis-data-test"
$env:RERANK_BACKEND = "none"
.\.venv\Scripts\python.exe -m server.app --port 8757
```

Probes:

```text
GET http://127.0.0.1:8757/health  -> 200
{"status":"degraded","detail":"Using built-in stub responses (no model loaded). ...",
 "frameworks_loaded":["NIST_CSF","OWASP_TOP10","CIS_CONTROLS","MITRE_ATTACK",
 "CIS_BENCHMARKS","ISO_27001","PCI_DSS","SOC_2","GDPR","HIPAA","NIST_800-53","CWE_TOP25"]}

GET http://127.0.0.1:8757/         -> 200 (chat UI HTML, ~50 KB)
```

`status: degraded` is expected until a Qwen3.5 GGUF tier is downloaded via the Model dialog. Framework seed corpus loads successfully. Note: `uvicorn` is started with `log_level="warning"`, so there is no `Uvicorn running` info line even when the port is listening.
