#!/usr/bin/env python3
"""Validate the public project settings without requiring third-party packages."""

from __future__ import annotations

import ipaddress
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = ROOT / "config" / "settings.json"
SOURCES_PATH = ROOT / "config" / "sources.json"


class ConfigError(ValueError):
    """Raised when project configuration is invalid."""


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ConfigError(f"Missing required file: {path.relative_to(ROOT)}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"Cannot read {path.relative_to(ROOT)}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"Top-level JSON value must be an object: {path.relative_to(ROOT)}")
    return data


def load_and_validate() -> tuple[dict[str, Any], dict[str, Any]]:
    settings = _read_json(SETTINGS_PATH)
    sources = _read_json(SOURCES_PATH)

    if settings.get("project_name") != "InCloudGitHub":
        raise ConfigError("project_name must be InCloudGitHub")

    max_nodes = settings.get("max_free_nodes")
    if not isinstance(max_nodes, int) or isinstance(max_nodes, bool) or not 1 <= max_nodes <= 40:
        raise ConfigError("max_free_nodes must be an integer from 1 to 40")

    countries = settings.get("allowed_countries")
    expected_countries = {"JP", "KR", "HK", "SG"}
    if not isinstance(countries, list) or set(countries) != expected_countries:
        raise ConfigError("allowed_countries must contain exactly JP, KR, HK and SG")

    http_url = settings.get("http_test_url")
    trace_url = settings.get("trace_url")
    if http_url != "https://cp.cloudflare.com/generate_204":
        raise ConfigError("http_test_url must be the requested Cloudflare generate_204 URL")
    if trace_url != "https://cp.cloudflare.com/cdn-cgi/trace":
        raise ConfigError("trace_url must be the Cloudflare trace URL")

    timeout = settings.get("http_timeout_seconds")
    parallel = settings.get("max_parallel_tests")
    for key, value, low, high in (
        ("http_timeout_seconds", timeout, 3, 60),
        ("max_parallel_tests", parallel, 1, 10),
    ):
        if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
            raise ConfigError(f"{key} must be an integer between {low} and {high}")

    warp = settings.get("warp")
    if not isinstance(warp, dict):
        raise ConfigError("warp must be a JSON object")
    if warp.get("port") != 2408 or warp.get("mtu") != 1280:
        raise ConfigError("WARP port/MTU must remain 2408/1280")
    if warp.get("dns") != ["1.1.1.1", "8.8.8.8"]:
        raise ConfigError("WARP DNS must be 1.1.1.1 and 8.8.8.8")
    if warp.get("trials_per_endpoint") != 4 or warp.get("selected_endpoint_count") != 3:
        raise ConfigError("WARP endpoint test settings must be 4 trials and 3 selected endpoints")
    if warp.get("strategy") != "fallback":
        raise ConfigError("WARP strategy must be fallback")

    cidrs = warp.get("endpoint_scan_cidrs")
    expected_cidrs = {
        "162.159.192.0/24",
        "162.159.193.0/24",
        "162.159.195.0/24",
    }
    if not isinstance(cidrs, list) or set(cidrs) != expected_cidrs:
        raise ConfigError("endpoint_scan_cidrs must contain the three configured /24 networks")
    for cidr in cidrs:
        ipaddress.ip_network(cidr, strict=True)

    source_list = sources.get("sources")
    if not isinstance(source_list, list):
        raise ConfigError("sources.json must contain a sources array")
    for index, item in enumerate(source_list):
        if not isinstance(item, dict):
            raise ConfigError(f"sources[{index}] must be an object")
        url = item.get("url")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise ConfigError(f"sources[{index}].url must be an HTTPS URL")

    return settings, sources


def main() -> int:
    try:
        settings, sources = load_and_validate()
    except ConfigError as exc:
        print(f"CONFIG ERROR: {exc}", file=sys.stderr)
        return 2

    print("CONFIG OK")
    print(f"Project: {settings['project_name']}")
    print(f"Maximum free nodes: {settings['max_free_nodes']}")
    print(f"Allowed regions: {', '.join(settings['allowed_countries'])}")
    print(f"HTTP test URL: {settings['http_test_url']}")
    print(f"Public sources configured: {len(sources['sources'])}")
    if not sources["sources"]:
        print("NOTE: sources.json is intentionally empty until Phase 3 source review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
