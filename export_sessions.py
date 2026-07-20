"""
OpenCode Chat History Exporter
Exports all sessions to markdown files in .omo/chat_history/
Run anytime to sync latest conversations.
"""
import sqlite3, os, json
from datetime import datetime, timezone

DB = os.path.expanduser(r"~\.local\share\opencode\opencode.db")
OUT = os.path.join(os.path.dirname(__file__), ".omo", "chat_history")

def ts(t):
    if not t: return ""
    try: return datetime.fromtimestamp(t/1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    except: return str(t)

# 敏感信息正则，导出时会自动脱敏
import re
SECRET_PATTERNS = [
    (re.compile(r'(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}'), r'\1_***REDACTED***'),
    (re.compile(r'sk-[A-Za-z0-9]{20,}'), r'sk-***REDACTED***'),
    (re.compile(r'sk-proj-[A-Za-z0-9_\-]{20,}'), r'sk-proj-***REDACTED***'),
    (re.compile(r'[Aa]pi[_-]?[Kk]ey["\s:=]+["\'][A-Za-z0-9_\-]{16,}["\']'), r'API_KEY="***REDACTED***"'),
]

def redact(text):
    for pattern, replacement in SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text

def get_parts(conn, msg_id):
    rows = conn.execute("SELECT data FROM part WHERE message_id=? ORDER BY time_created", (msg_id,)).fetchall()
    texts = []
    for r in rows:
        d = json.loads(r["data"])
        t = d.get("type", "")
        if t == "text":
            texts.append(d.get("text", ""))
        elif t == "tool_use":
            texts.append("[Tool: %s]" % d.get("name", d.get("tool_name", "unknown")))
        elif t == "tool_result":
            txt = d.get("text", "") or str(d.get("content", ""))[:200]
            texts.append("[Result] %s" % txt)
        elif t == "reasoning":
            texts.append("[Reasoning] %s" % d.get("text", "")[:200])
        else:
            texts.append("[%s]" % t)
    return "\n".join(texts)[:3000]

def export():
    os.makedirs(OUT, exist_ok=True)
    if not os.path.exists(DB):
        print("DB not found:", DB)
        return

    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    sessions = conn.execute(
        "SELECT id, title, agent, model, time_created FROM session ORDER BY time_created DESC"
    ).fetchall()
    print("Found %d sessions\n" % len(sessions))

    for idx, s in enumerate(sessions):
        sid = s["id"]
        title = (s["title"] or "Untitled").replace("/", "-")
        agent = s["agent"] or ""
        model = s["model"] or ""
        created = ts(s["time_created"])

        msgs = conn.execute(
            "SELECT id, data, time_created FROM message WHERE session_id=? ORDER BY time_created",
            (sid,)
        ).fetchall()

        date_prefix = str(s["time_created"])[:10] if s["time_created"] else "nodate"
        fname = "%s_%s.md" % (date_prefix, sid[:8])

        lines = []
        lines.append("# %s" % title)
        lines.append("")
        lines.append("> Session: `%s`" % sid)
        lines.append("> Agent: %s | Model: %s" % (agent, model))
        lines.append("> Created: %s" % created)
        lines.append("> Messages: %d" % len(msgs))
        lines.append("")
        lines.append("---")
        lines.append("")

        for m in msgs:
            md = json.loads(m["data"])
            role = md.get("role", "?")
            ts_str = ts(m["time_created"])
            content = get_parts(conn, m["id"])

            lines.append("### [%s] %s" % (role.upper(), ts_str))
            lines.append("")
            lines.append(redact(content))
            lines.append("")
            lines.append("---")
            lines.append("")

        fp = os.path.join(OUT, fname)
        with open(fp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print("  [%d/%d] %s (%d msgs, %d chars)" % (idx+1, len(sessions), fname, len(msgs), sum(len(m["data"] or "") for m in msgs)))

    conn.close()
    print("\nDone! %d sessions exported to %s" % (len(sessions), OUT))
    print("To sync across devices:")
    print("  cd %s" % os.path.dirname(__file__))
    print("  git add .omo/chat_history/")
    print("  git commit -m 'update chat history'")
    print("  git push")

if __name__ == "__main__":
    print("=" * 50)
    print("OpenCode Chat History Exporter")
    print("=" * 50)
    export()
