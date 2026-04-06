#!/usr/bin/env python3
"""apiprobe: a tiny CLI to inspect HTTP endpoints quickly.

Usage examples:
  python3 main.py https://api.github.com
  python3 main.py https://httpbin.org/json --timeout 5
  python3 main.py --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_UA = "apiprobe/0.1 (+https://github.com/)"


def format_ms(seconds: float) -> str:
    return f"{seconds * 1000:.1f} ms"


def preview_text(text: str, limit: int = 280) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def detect_body_summary(body: bytes, content_type: str) -> tuple[str, dict[str, Any]]:
    summary: dict[str, Any] = {}
    body_text = body.decode("utf-8", errors="replace")

    if "json" in content_type.lower():
        try:
            data = json.loads(body_text)
            summary["body_type"] = type(data).__name__
            if isinstance(data, dict):
                summary["top_level_keys"] = list(data.keys())[:15]
            elif isinstance(data, list):
                summary["list_length"] = len(data)
                if data:
                    summary["first_item_type"] = type(data[0]).__name__
            summary["preview"] = preview_text(body_text)
            return "json", summary
        except json.JSONDecodeError:
            pass

    if "html" in content_type.lower():
        title_start = body_text.lower().find("<title>")
        title_end = body_text.lower().find("</title>")
        if 0 <= title_start < title_end:
            title = body_text[title_start + 7 : title_end].strip()
            if title:
                summary["title"] = title
        summary["preview"] = preview_text(body_text)
        return "html", summary

    summary["preview"] = preview_text(body_text)
    return "text", summary


def inspect_url(url: str, timeout: float) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("URL must start with http:// or https://")

    req = urllib.request.Request(url, headers={"User-Agent": DEFAULT_UA, "Accept": "*/*"})
    started = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        elapsed = time.perf_counter() - started
        body = resp.read(32768)
        headers = dict(resp.headers.items())
        content_type = headers.get("Content-Type", "")
        body_kind, body_summary = detect_body_summary(body, content_type)
        return {
            "url": url,
            "status": getattr(resp, "status", None),
            "reason": getattr(resp, "reason", ""),
            "latency_ms": round(elapsed * 1000, 1),
            "content_type": content_type,
            "server": headers.get("Server", ""),
            "content_length_header": headers.get("Content-Length", ""),
            "body_bytes_sampled": len(body),
            "body_kind": body_kind,
            "body_summary": body_summary,
            "headers": {k: headers[k] for k in sorted(headers)[:20]},
        }


def print_report(report: dict[str, Any]) -> None:
    print(f"URL: {report['url']}")
    print(f"Status: {report['status']} {report['reason']}")
    print(f"Latency: {report['latency_ms']} ms")
    print(f"Content-Type: {report['content_type'] or 'unknown'}")
    print(f"Server: {report['server'] or 'unknown'}")
    if report["content_length_header"]:
        print(f"Content-Length header: {report['content_length_header']}")
    print(f"Sampled bytes: {report['body_bytes_sampled']}")
    print(f"Body kind: {report['body_kind']}")

    summary = report["body_summary"]
    if summary:
        print("Body summary:")
        for key, value in summary.items():
            print(f"  - {key}: {value}")

    print("Headers:")
    for key, value in report["headers"].items():
        print(f"  - {key}: {value}")


def run_self_test() -> int:
    data = detect_body_summary(b'{"hello": "world", "count": 2}', "application/json")
    kind, summary = data
    ok = kind == "json" and summary.get("top_level_keys") == ["hello", "count"]
    print("SELFTEST_OK" if ok else "SELFTEST_FAIL")
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apiprobe",
        description="Inspect an HTTP endpoint and summarize its response.",
    )
    parser.add_argument("url", nargs="?", help="HTTP/HTTPS URL to inspect")
    parser.add_argument("--timeout", type=float, default=8.0, help="Request timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON output")
    parser.add_argument("--self-test", action="store_true", help="Run a tiny internal self-test")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not args.url:
        parser.print_help()
        print("\nTip: try `python3 main.py https://api.github.com`")
        return 0

    try:
        report = inspect_url(args.url, timeout=args.timeout)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except urllib.error.HTTPError as exc:
        print(f"error: HTTP {exc.code} {exc.reason}", file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"error: network failure: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:  # pragma: no cover
        print(f"error: unexpected failure: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
