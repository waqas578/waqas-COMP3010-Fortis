"""Skeleton harness for Fortis chat cases.

Talks to a running server (python -m server.app --port 8757). Records
latency, mention recall, citation accuracy, and a rule-based
hallucination flag. Scoring rules are in eval/metrics.json.

Example:
    python eval/benchmark.py --cases eval/cases.example.json --out eval/out/smoke.json
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import score_reply


STUB_MARKERS = (
    "no model loaded",
    "STUB MODE ACTIVE",
    "stub conversational reply",
)


def _request(method: str, url: str, body: bytes | None = None, headers: dict | None = None) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def _json_call(method: str, url: str, payload: dict | None = None) -> tuple[int, dict | str]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data is not None else {}
    status, raw = _request(method, url, data, headers)
    text = raw.decode("utf-8", errors="replace")
    try:
        return status, json.loads(text)
    except json.JSONDecodeError:
        return status, text


def _upload(base: str, engagement_id: str, path: Path) -> tuple[int, dict | str]:
    boundary = uuid.uuid4().hex
    file_bytes = path.read_bytes()
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    parts = [
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="engagement_id"\r\n\r\n{engagement_id}\r\n'.encode(),
        f"--{boundary}\r\n".encode(),
        (
            f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            f"Content-Type: {mime}\r\n\r\n"
        ).encode(),
        file_bytes,
        b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    status, raw = _request(
        "POST",
        f"{base}/upload",
        b"".join(parts),
        {"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    text = raw.decode("utf-8", errors="replace")
    try:
        return status, json.loads(text)
    except json.JSONDecodeError:
        return status, text


def _is_stub(reply: str) -> bool:
    lowered = reply.lower()
    return any(marker.lower() in lowered for marker in STUB_MARKERS)


def run(base: str, cases_path: Path) -> dict:
    health_status, health = _json_call("GET", f"{base}/health")
    if health_status != 200:
        raise SystemExit(f"health check failed: HTTP {health_status} {health}")

    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    rows = []
    for case in cases:
        case_id = case["id"]
        status, engagement = _json_call(
            "POST",
            f"{base}/engagements",
            {"client_name": "Eval", "engagement_name": f"bench-{case_id}"},
        )
        if status != 200 or not isinstance(engagement, dict) or "id" not in engagement:
            rows.append({"id": case_id, "error": f"engagement HTTP {status}", "reply": str(engagement)})
            continue
        engagement_id = engagement["id"]
        for rel in case.get("files") or []:
            file_path = Path(rel)
            if not file_path.is_file():
                file_path = cases_path.parent / rel
            up_status, up_body = _upload(base, engagement_id, file_path)
            if up_status != 200:
                rows.append({"id": case_id, "error": f"upload {file_path.name} HTTP {up_status}", "reply": str(up_body)})
                engagement_id = None
                break
        if not engagement_id:
            continue
        started = time.perf_counter()
        chat_status, chat = _json_call(
            "POST",
            f"{base}/chat",
            {"engagement_id": engagement_id, "message": case["question"]},
        )
        latency_s = round(time.perf_counter() - started, 3)
        reply = chat.get("reply", str(chat)) if isinstance(chat, dict) else str(chat)
        stub = _is_stub(reply)
        scores = score_reply(reply, case, stub)
        rows.append(
            {
                "id": case_id,
                "http_status": chat_status,
                "latency_s": latency_s,
                "stub_reply": stub,
                "reply_excerpt": reply[:400],
                **scores,
            }
        )
    return {"base_url": base, "health": health, "cases": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Fortis chat cases and score them against ground truth.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8757")
    parser.add_argument("--cases", required=True, help="JSON list of {id, question, files?}")
    parser.add_argument("--out", required=True, help="Where to write the results JSON")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    report = run(base, Path(args.cases))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"wrote {out} ({len(report['cases'])} cases)")


if __name__ == "__main__":
    main()
