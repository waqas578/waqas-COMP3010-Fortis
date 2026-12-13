# Baseline: training labs before enhancements

Recorded 13 December 2026 on this fork, before any evaluation harness or threat-intel changes. The questions are the five labs in `training/01-lab-exercises.md`. Sample files are in `training/sample-lab-docs/`.

## How this was run

No Qwen GGUF is installed. `%APPDATA%\Fortis\models` contains only `active_model.json`, and that file points at a temporary GGUF path which is no longer on disk. Fortis therefore stays on the built-in stub backend.

The labs were sent through the same HTTP API the desktop app uses (`POST /engagements`, `POST /upload`, `POST /chat`), with `EMBEDDING_BACKEND=hash-stub` so the run did not download embedding weights. `GET /health` returned 200 with `"status": "degraded"` and the detail `Using built-in stub responses (no model loaded)`.

This is the unmodified answer path. It is not a scored model benchmark. A later run with a downloaded GGUF tier is still required before the pre-enhancement numbers mean anything.

## Results

| Lab | What the lab expects | What came back | Meets the lab? |
|---|---|---|---|
| 1 | A framework-grounded OWASP Top 10 answer | `This is a stub conversational reply from Fortis (no model loaded).` | No |
| 2 | Findings from `firewall-config.txt` and `iam-policy.json`, with file and severity | Same stub sentence. The files did upload: 2 chunks / 2415 characters, and 2 chunks / 2009 characters. | No. Ingest works. The answer does not use the documents. |
| 3 | A DOCX report and a download link | The stub gate: no model is loaded, so a placeholder report must not be delivered. No file is written. | No. This matches the warning already in the lab troubleshooting table. |
| 4 | Persona-specific gaps in `large-policy-document.txt` (9 chunks / 14011 characters uploaded) | Same stub sentence. Persona mode cannot change a reply that never calls a model. | No |
| 5 | A table of findings from the firewall document | A canned stub table: host `web-01` / `db-01` / `admin-ws`. Those names are not in `firewall-config.txt` (the host there is `fw-prod-01`). The reply is labelled `STUB MODE ACTIVE`. | No. The table looks structured and is not about the uploaded file. |

## What this baseline is for

- Upload and chunking of the lab files succeed without a model.
- Every lab that expects an analyst answer fails while the stub backend is active.
- Lab 5 is the sharp case: a formatted table can still be the wrong document. Later metrics need to catch that, not only empty replies.
- The next step is a downloaded GGUF tier, then the same five questions again, before claiming a model baseline.
