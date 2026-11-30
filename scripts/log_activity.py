#!/usr/bin/env python3
"""Append one entry to activity_log.json at the repo root.

Used two ways:
1. By Kiro hooks: `log_activity.py hook <EventName>` reads the hook JSON from stdin.
2. By hand or by the agent: `log_activity.py note --summary "..." [--files a b] [--kind task]`.

The log keeps metadata only (event, tool name, file paths, short prompt text).
It never stores tool output or full file contents. Values that look like secrets are masked.
Standard library only.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "activity_log.json"
MAX_TEXT = 500

TOKEN_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),
]
KEY_VALUE = re.compile(r"(?i)((?:api[_-]?key|token|secret|password)\s*[=:]\s*)\S+")


def mask(text: str) -> str:
    for p in TOKEN_PATTERNS:
        text = p.sub("***", text)
    return KEY_VALUE.sub(r"\1***", text)


def short(value, limit=MAX_TEXT):
    if value is None:
        return None
    s = mask(str(value))
    return s if len(s) <= limit else s[:limit] + "…"


def find(d, *keys):
    """Return the first matching key from a (possibly nested) hook payload."""
    if not isinstance(d, dict):
        return None
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    for v in d.values():
        if isinstance(v, dict):
            r = find(v, *keys)
            if r is not None:
                return r
    return None


def paths_from(tool_input):
    if not isinstance(tool_input, dict):
        return []
    out = []
    for k in ("path", "file_path", "filePath", "target", "source"):
        v = tool_input.get(k)
        if isinstance(v, str):
            out.append(v)
    return [os.path.relpath(p, ROOT) if os.path.isabs(p) and p.startswith(str(ROOT)) else p for p in out]


def entry_from_hook(event: str, payload: dict) -> dict:
    e = {"source": "hook", "event": event}
    sid = find(payload, "session_id", "sessionId")
    if sid:
        e["session_id"] = str(sid)
    tool = find(payload, "tool_name", "toolName", "tool")
    if tool and isinstance(tool, str):
        e["tool"] = tool
    tool_input = find(payload, "tool_input", "toolInput", "input", "arguments")
    files = paths_from(tool_input)
    fp = find(payload, "file_path", "filePath", "path")
    if isinstance(fp, str):
        files.append(os.path.relpath(fp, ROOT) if fp.startswith(str(ROOT)) else fp)
    if files:
        e["files"] = sorted(set(files))
    if isinstance(tool_input, dict) and isinstance(tool_input.get("description"), str):
        e["summary"] = short(tool_input["description"], 200)
    prompt = find(payload, "prompt", "user_prompt", "userPrompt", "message")
    if event == "UserPromptSubmit" and isinstance(prompt, str):
        e["prompt"] = short(prompt)
    return e


def append(entry: dict) -> None:
    entry = {"ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"), **entry}
    LOG.touch(exist_ok=True)
    with LOG.open("r+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        raw = f.read().strip()
        try:
            data = json.loads(raw) if raw else []
        except json.JSONDecodeError:
            # Never destroy an unreadable log: keep it aside and start a new one.
            LOG.with_suffix(f".corrupt-{int(datetime.now().timestamp())}.json").write_text(raw, encoding="utf-8")
            data = []
        if not isinstance(data, list):
            data = [data]
        data.append(entry)
        f.seek(0)
        f.truncate()
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("hook")
    h.add_argument("event")
    n = sub.add_parser("note")
    n.add_argument("--summary", required=True)
    n.add_argument("--kind", default="task", help="task | decision | data | demo | issue")
    n.add_argument("--files", nargs="*", default=[])
    n.add_argument("--actor", default="agent")
    args = ap.parse_args()

    try:
        if args.cmd == "hook":
            raw = sys.stdin.read() if not sys.stdin.isatty() else ""
            try:
                payload = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                payload = {}
            append(entry_from_hook(args.event, payload))
        else:
            e = {"source": args.actor, "event": "Note", "kind": args.kind, "summary": short(args.summary, 2000)}
            if args.files:
                e["files"] = args.files
            append(e)
    except Exception as exc:  # a logging failure must never block the agent
        print(f"activity log error: {exc}", file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
