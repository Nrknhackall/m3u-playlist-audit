"""Audit M3U/M3U8 entries and optional local path references."""
from __future__ import annotations
import argparse
import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

_WINDOWS_DRIVE_PATH = re.compile(r"^[A-Za-z]:[\\/]")
_EXTINF_DECIMAL = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")

def _is_url(value: str) -> bool:
    return bool(urlparse(value).scheme) and not _WINDOWS_DRIVE_PATH.match(value)

def parse(text: str, playlist: Path | None = None, check_paths: bool = False) -> dict[str, object]:
    entries = []
    issues = []
    pending: dict[str, object] | None = None
    saw_header = False
    is_hls = any(line.strip().startswith("#EXT-X-") for line in text.splitlines())
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip().lstrip("\ufeff")
        if not line: continue
        if line == "#EXTM3U": saw_header = True; continue
        if line.startswith("#EXTINF:"):
            if pending is not None:
                issues.append({"kind": "extinf-without-entry", "line": pending["extinfLine"]})
            spec = line[len("#EXTINF:"):]
            duration_text, comma, title = spec.partition(",")
            duration_value = duration_text.strip()
            is_decimal = _EXTINF_DECIMAL.fullmatch(duration_value) is not None
            is_legacy_unknown = duration_value == "-1" and not is_hls
            duration = None
            if is_decimal or is_legacy_unknown:
                try:
                    candidate = float(duration_value)
                except ValueError:
                    candidate = math.inf
                if math.isfinite(candidate):
                    duration = candidate
            if duration is None:
                issues.append({"kind": "invalid-extinf-duration", "line": line_no})
            pending = {"durationSeconds": duration, "title": title.strip() if comma else "", "extinfLine": line_no}
        elif line.startswith("#"):
            continue
        else:
            item = {"path": line, **(pending or {})}
            item["line"] = line_no
            if check_paths and playlist is not None and not _is_url(line):
                item["exists"] = (playlist.parent / line).is_file()
                if not item["exists"]: issues.append({"kind": "missing-path", "line": line_no, "path": line})
            if pending is None: item["hasExtinf"] = False
            entries.append(item)
            pending = None
    if not saw_header: issues.append({"kind": "missing-header", "line": 1})
    if pending is not None: issues.append({"kind": "extinf-without-entry", "line": pending["extinfLine"]})
    return {"hasHeader": saw_header, "entryCount": len(entries), "entries": entries, "issueCount": len(issues), "issues": issues}

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit M3U playlist structure and optional local media paths.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--check-paths", action="store_true", help="check relative local media files next to the playlist")
    args = parser.parse_args(argv)
    try: text = args.input.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2
    result = parse(text, args.input, args.check_paths)
    print(json.dumps({"file": str(args.input), **result}, ensure_ascii=False, indent=2))
    return 1 if result["issueCount"] else 0

if __name__ == "__main__": raise SystemExit(main())
