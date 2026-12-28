#!/usr/bin/env python3
"""Report GitHub Actions runner readiness and Cloudflare reachability."""

from __future__ import annotations

import argparse
import json
import platform
import socket
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_config import load_and_validate  # noqa: E402


USER_AGENT = "InCloudGitHub-bootstrap-check/0.1"


def probe_http(url: str, timeout: int) -> dict[str, Any]:
    started = time.monotonic()
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(64 * 1024).decode("utf-8", errors="replace")
            return {
                "ok": True,
                "status": response.status,
                "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
                "body": body,
            }
    except urllib.error.HTTPError as exc:
        return {
            "ok": False,
            "status": exc.code,
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
            "error": f"HTTP {exc.code}",
        }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "ok": False,
            "status": None,
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
            "error": str(getattr(exc, "reason", exc))[:300],
        }


def resolve_host(host: str) -> dict[str, Any]:
    try:
        records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        return {"ok": bool(records), "record_count": len(records)}
    except OSError as exc:
        return {"ok": False, "error": str(exc)[:300]}


def parse_trace(text: str) -> dict[str, str]:
    allowed = {"colo", "loc", "warp", "http", "tls"}
    result: dict[str, str] = {}
    for line in text.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in allowed:
            result[key] = value[:80]
    return result


def build_report() -> dict[str, Any]:
    settings, sources = load_and_validate()
    timeout = settings["http_timeout_seconds"]

    dns = resolve_host("cp.cloudflare.com")
    generate_204 = probe_http(settings["http_test_url"], timeout)
    trace_probe = probe_http(settings["trace_url"], timeout)
    trace = parse_trace(trace_probe.get("body", "")) if trace_probe.get("ok") else {}

    network_ok = dns["ok"] and generate_204.get("status") == 204 and trace_probe.get("status") == 200
    return {
        "schema_version": 1,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "project": settings["project_name"],
        "runner": {
            "github_actions": bool(__import__("os").environ.get("GITHUB_ACTIONS")),
            "os": platform.platform(),
            "python": platform.python_version(),
            "architecture": platform.machine(),
        },
        "config": {
            "validation": "passed",
            "max_free_nodes": settings["max_free_nodes"],
            "allowed_countries": settings["allowed_countries"],
            "public_source_count": len(sources["sources"]),
        },
        "network": {
            "overall": "ok" if network_ok else "warning",
            "dns_cp_cloudflare_com": dns,
            "cloudflare_generate_204": {
                key: value for key, value in generate_204.items() if key != "body"
            },
            "cloudflare_trace": {
                "ok": trace_probe.get("ok", False),
                "status": trace_probe.get("status"),
                "elapsed_ms": trace_probe.get("elapsed_ms"),
                "error": trace_probe.get("error"),
                "fields": trace,
            },
            "note": "These are runner reachability checks only; they are not proxy-node latency measurements.",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="reports/bootstrap-check.json")
    args = parser.parse_args()

    try:
        report = build_report()
    except Exception as exc:  # Fail on invalid config or an unexpected programming error.
        print(f"BOOTSTRAP CHECK FAILED: {exc}", file=sys.stderr)
        return 2

    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("BOOTSTRAP CHECK COMPLETED")
    print(f"Report: {output.relative_to(ROOT) if output.is_relative_to(ROOT) else output}")
    print(f"Config: {report['config']['validation']}")
    print(f"Cloudflare runner network: {report['network']['overall']}")
    print("Reminder: runner connectivity is not proxy-node validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
