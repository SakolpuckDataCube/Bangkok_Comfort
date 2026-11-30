#!/usr/bin/env python3
"""Export a redacted, truncated log of today's Kiro agent sessions (stdlib only).

Usage: python3 kiro-activity/export_activity_log.py [--date 2026-11-30] [--tz 7]
Reads ~/.kiro/sessions/*/sess_*/{session.json,messages.jsonl}. Events are copied
as recorded (nothing invented); text is only redacted and truncated.
"""
import argparse, collections, datetime as dt, glob, json, os, re, sys

HOME = os.path.expanduser("~")
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(OUT_DIR, "kiro-activity-log.json")
MAX_BYTES = 5 * 1024 * 1024

REDACTIONS = [  # (name, regex, replacement)
    ("private_key_block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", "[redacted-private-key]"),
    ("github_token", r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})", "[redacted-token]"),
    ("aws_access_key", r"\b(?:AKIA|ASIA)[A-Z0-9]{12,}\b", "[redacted-aws-key]"),
    ("aws_secret", r"(?i)(aws_?secret_?access_?key|secret_?access_?key)(['\"\s:=]+)[A-Za-z0-9/+=]{30,}", r"\1\2[redacted]"),
    ("bearer", r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{12,}", "Bearer [redacted]"),
    ("api_key", r"(?i)((?:api[_-]?key|apikey|x-api-key|access[_-]?token|auth[_-]?token|secret|client_secret)['\"]?\s*[:=]\s*['\"]?)[A-Za-z0-9._~+/=-]{12,}", r"\1[redacted]"),
    ("sk_key", r"\bsk-[A-Za-z0-9_-]{20,}", "[redacted-api-key]"),
    ("password", r"(?i)((?:password|passwd|pwd)['\"]?\s*[:=]\s*['\"]?)[^\s'\"]{3,}", r"\1[redacted]"),
    ("device_code", r"(?i)((?:device|one-time|verification|user)\s*code[^A-Za-z0-9]{0,20})[A-Z0-9]{4}-[A-Z0-9]{4}\b", r"\1[redacted-code]"),
    ("email", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[redacted-email]"),
]
COMPILED = [(n, re.compile(p, re.S), r) for n, p, r in REDACTIONS]
red_counts = collections.Counter()


def redact(s):
    if not isinstance(s, str):
        s = json.dumps(s, ensure_ascii=False)
    for n, rx, rep in COMPILED:
        s, k = rx.subn(rep, s)
        if k:
            red_counts[n] += k
    n = s.count(HOME)
    if n:
        red_counts["home_path"] += n
        s = s.replace(HOME, "~")
    return s


def cut(s, n):
    s = redact(s)
    return s if len(s) <= n else s[:n] + "...[truncated %d chars]" % (len(s) - n)


def local(ts, tz):
    return (dt.datetime.fromisoformat(ts.replace("Z", "+00:00")) + dt.timedelta(hours=0)).astimezone(
        dt.timezone(dt.timedelta(hours=tz)))


def build(date, tz, scale):
    a, t, r, d = 500 * scale // 100, 300 * scale // 100, 200 * scale // 100, 500 * scale // 100
    sessions, unreadable = [], []
    stats = collections.Counter()
    files = set()
    for sp in sorted(glob.glob(os.path.join(HOME, ".kiro/sessions/*/sess_*/session.json"))):
        sdir = os.path.dirname(sp)
        short = "~/.kiro/sessions/" + os.path.relpath(sdir, os.path.join(HOME, ".kiro/sessions"))
        try:
            sj = json.load(open(sp, encoding="utf-8"))
            if local(sj["createdAt"], tz).strftime("%Y-%m-%d") != date:
                continue
            mp = os.path.join(sdir, "messages.jsonl")
            if not os.path.exists(mp):
                unreadable.append({"path": short, "reason": "no messages.jsonl (empty session)"})
                continue
            lines = open(mp, encoding="utf-8").read().splitlines()
        except (OSError, ValueError, KeyError) as e:
            unreadable.append({"path": short, "reason": redact(str(e))})
            continue
        events, names = [], {}
        first_user = None
        for ln in lines:
            try:
                rec = json.loads(ln)
                pl, ts = rec["payload"], rec["timestamp"]
            except (ValueError, KeyError):
                continue
            ty = pl.get("type")
            ev = None
            if ty == "user":
                c = pl.get("content", "")
                m = re.search(r"\[CURRENT USER REQUEST[^\n]*\n(.*)", c, re.S)
                first_user = first_user or (m.group(1) if m else c)
                ev = {"role": "user", "type": "message", "text": cut(c, d)}
            elif ty == "assistant":
                ev = {"role": "assistant", "type": "message", "text": cut(pl.get("content", ""), a)}
            elif ty == "tool_call":
                name, args = pl.get("toolName"), pl.get("args")
                names[pl.get("toolCallId")] = name
                ev = {"role": "assistant", "type": "tool_call", "tool": name,
                      "args_summary": cut(json.dumps(args, ensure_ascii=False), t)}
                stats["tool_calls"] += 1
                if name in ("fs_write", "fs_append", "str_replace") and isinstance(args, dict):
                    size = len(args.get("text") or "") or len(args.get("newStr") or "") + len(args.get("oldStr") or "")
                    ev["file_edit"] = {"path": redact(args.get("path", "")), "diff_chars": size}
                    files.add(ev["file_edit"]["path"])
                    stats["file_edits"] += 1
            elif ty == "tool_result":
                ev = {"role": "tool", "type": "tool_result", "tool": names.get(pl.get("toolCallId")),
                      "text": cut(pl.get("content", ""), r)}
            elif ty in ("sub_agent_start", "sub_agent_complete"):
                ev = {"role": "assistant", "type": ty, "agent": pl.get("subAgentName"),
                      "text": cut(pl.get("prompt") or pl.get("response") or "", a)}
            elif ty in ("turn_start", "turn_end"):
                ev = {"role": "system", "type": ty}
            if ev:
                ev = {"timestamp": ts, **ev}
                events.append(ev)
        events.sort(key=lambda e: e["timestamp"])  # stable: keeps file order for ties
        agent = sj.get("agentMode")
        title = sj.get("title", "")
        if title.startswith("[AGENT SYSTEM PROMPT]") and first_user:
            ls = [x for x in first_user.splitlines() if x.strip() and not re.match(r"\s*(\[sent by|budget:|Call work_brief|Context:)", x)]
            title = cut(ls[0] if ls else title, 120)
        stats["events"] += len(events)
        sessions.append({
            "id": sj["id"], "title": cut(title, 120), "agent": agent, "workspace": redact(sj.get("workspacePaths", [])),
            "source": short, "start": sj["createdAt"], "end": sj.get("lastModifiedAt"),
            "event_count": len(events), "events": events})
    sessions.sort(key=lambda s: s["start"])
    return sessions, unreadable, stats, files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-11-30")
    ap.add_argument("--tz", type=int, default=7)
    args = ap.parse_args()
    for scale in (100, 60, 30, 15):  # shrink truncation limits until under 5MB; sessions never dropped
        red_counts.clear()
        sessions, unreadable, stats, files = build(args.date, args.tz, scale)
        times = [e["timestamp"] for s in sessions for e in s["events"]]
        meta = {
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "generator": "kiro-activity/export_activity_log.py",
            "source": "Kiro agent session history (~/.kiro/sessions/*/sess_*/{session.json,messages.jsonl}); Kiro schemaVersion 1.0.0",
            "kiro_ide_sessions": [s["id"] for s in sessions if s["agent"] in ("vibe", "spec")],
            "date_filter": "%s (UTC%+d)" % (args.date, args.tz),
            "time_range": {"first_event": min(times) if times else None, "last_event": max(times) if times else None},
            "counts": {"sessions": len(sessions), "events": stats["events"], "tool_calls": stats["tool_calls"],
                       "file_edits": stats["file_edits"], "distinct_files_edited": len(files)},
            "truncation": {"scale_percent": scale, "assistant_text": 500 * scale // 100, "tool_args": 300 * scale // 100,
                           "tool_result": 200 * scale // 100},
            "unreadable_or_empty_sessions": unreadable,
            "note_en": "This is an export of Kiro agent session history (Kiro IDE sessions plus Kiro CLI sessions run through Kiro Crew), "
                       "built from the raw session files because a menu export of the Kiro Activity Log was not found. "
                       "The team asked the organisers whether this format is accepted. It is NOT claimed to be the IDE Activity Log export. "
                       "Events are real and unedited; text is only redacted and truncated.",
            "note_th": "ไฟล์นี้คือการส่งออกประวัติเซสชันของ Kiro agent (เซสชัน Kiro IDE และ Kiro CLI ที่รันผ่าน Kiro Crew) "
                       "สร้างจากไฟล์เซสชันดิบ เพราะหาเมนูส่งออก Kiro Activity Log ไม่พบ ทีมได้ถามผู้จัดงานแล้วว่ารูปแบบนี้ใช้ได้หรือไม่ "
                       "ไม่ได้อ้างว่าเป็นไฟล์ Activity Log ที่ส่งออกจาก IDE เหตุการณ์ทั้งหมดเป็นของจริงและไม่ได้แก้ไข มีเพียงการปกปิดข้อมูลลับและการตัดข้อความ",
            "redaction": {"applied": [n for n, _, _ in REDACTIONS] + ["home_path (home directory replaced by ~)"],
                          "counts": dict(red_counts)},
        }
        data = json.dumps({"meta": meta, "sessions": sessions}, ensure_ascii=False, indent=1)
        if len(data.encode()) < MAX_BYTES:
            break
    open(OUT, "w", encoding="utf-8").write(data)
    print("wrote", OUT, len(data.encode()), "bytes")
    print(json.dumps(meta["counts"]), meta["time_range"], "unreadable:", len(unreadable))
    print("redactions:", dict(red_counts))


if __name__ == "__main__":
    sys.exit(main())
