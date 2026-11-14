#!/usr/bin/env python3
"""Claude Code のセッション記録を `logs/sessions/` に保存する。

`.claude/settings.json` の Stop / SessionEnd フックから呼ばれる。
標準入力にフックの JSON が来るので、そこから transcript のパスを取り出す。

出力は2つ。
  logs/sessions/<日付>-<セッションID>.md          読むための整形版
  logs/sessions/raw/<日付>-<セッションID>.jsonl.gz 完全な生ログ（圧縮）

生ログは 10MB を超えることがあるので gzip する。整形版は差分が読めるよう平文で置く。
メールアドレスは両方とも `<email>` に伏せる（公開リポジトリのため。@anthropic.com は残す）。
どちらも «毎回まるごと上書き» する。セッション途中で落ちても直前までが残る。

このスクリプトは失敗しても黙って終了する（終了コードは常に0）。
ログ取りが本作業を止めてはいけない。
"""

from __future__ import annotations

import gzip
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]      # .claude/hooks/x.py -> リポジトリルート
SESSIONS = ROOT / "logs" / "sessions"
RAW = SESSIONS / "raw"

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def mask(text: str) -> str:
    # shortcut: メール以外の秘密情報（トークン等）は伏せない。必要になったら足す
    return EMAIL.sub(lambda m: m.group(0) if m.group(0).endswith("@anthropic.com") else "<email>", text)


# 本文をそのまま載せると巨大になるツール結果の上限
MAX_RESULT_CHARS = 800
MAX_TOOL_INPUT_CHARS = 600


# --------------------------------------------------------------------------- 入力

def find_transcript(hook: dict) -> Path | None:
    """フックの JSON から transcript の実体を突き止める。

    `transcript_path` が来ないフックイベントもあるので、
    その場合は session_id をファイル名に持つ jsonl を探す。
    """
    p = hook.get("transcript_path")
    if p and Path(p).exists():
        return Path(p)

    sid = hook.get("session_id")
    if not sid:
        return None
    # Claude Code のプロジェクトディレクトリ名は パス区切りと "_" を "-" に潰したもの
    slug = "-" + str(ROOT).lstrip("/").replace("/", "-").replace("_", "-")
    cand = Path.home() / ".claude" / "projects" / slug / f"{sid}.jsonl"
    return cand if cand.exists() else None


def read_records(path: Path) -> list[dict]:
    out = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue                      # 書き込み途中の行は捨てる
    return out


# --------------------------------------------------------------------------- 整形

def blocks(message: dict) -> list:
    content = message.get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content if isinstance(content, list) else []


def clip(s: str, n: int) -> str:
    s = s.rstrip()
    return s if len(s) <= n else s[:n] + f"\n… （残り {len(s) - n:,} 字は生ログを参照）"


def render_user(rec: dict) -> list[str]:
    lines = []
    for b in blocks(rec.get("message") or {}):
        if b.get("type") == "text":
            lines.append(b["text"].strip())
        elif b.get("type") == "tool_result":
            body = b.get("content")
            if isinstance(body, list):
                body = "".join(x.get("text", "") for x in body if isinstance(x, dict))
            lines.append("<details><summary>ツール結果</summary>\n\n```\n"
                         + clip(str(body or ""), MAX_RESULT_CHARS) + "\n```\n\n</details>")
    return [x for x in lines if x]


def render_assistant(rec: dict) -> list[str]:
    lines = []
    for b in blocks(rec.get("message") or {}):
        kind = b.get("type")
        if kind == "text":
            lines.append(b["text"].strip())
        elif kind == "thinking":
            lines.append("<details><summary>思考</summary>\n\n"
                         + clip(b.get("thinking", ""), MAX_RESULT_CHARS) + "\n\n</details>")
        elif kind == "tool_use":
            arg = b.get("input") or {}
            label = (arg.get("description") or arg.get("command")
                     or arg.get("file_path") or arg.get("pattern") or "")
            head = f"**🔧 {b.get('name', '?')}**" + (f" — {str(label).splitlines()[0]}"
                                                    if label else "")
            lines.append(head + "\n\n<details><summary>入力</summary>\n\n```json\n"
                         + clip(json.dumps(arg, ensure_ascii=False, indent=1),
                                MAX_TOOL_INPUT_CHARS) + "\n```\n\n</details>")
    return [x for x in lines if x]


def stamp(rec: dict) -> str:
    ts = rec.get("timestamp") or ""
    return ts.replace("T", " ")[:19] if ts else ""


def render(records: list[dict], session_id: str) -> str:
    meta = next((r for r in records if r.get("cwd")), {})
    times = [r["timestamp"] for r in records if r.get("timestamp")]

    out = [f"# セッション記録 {session_id}", "",
           "| | |", "| --- | --- |",
           f"| 開始 | {times[0].replace('T', ' ')[:19] if times else '-'} |",
           f"| 最終更新 | {times[-1].replace('T', ' ')[:19] if times else '-'} |",
           f"| ブランチ | `{meta.get('gitBranch', '-')}` |",
           f"| 作業ディレクトリ | `{meta.get('cwd', '-')}` |",
           f"| やり取り | {sum(1 for r in records if r.get('type') in ('user', 'assistant'))} 件 |",
           "",
           "> 完全な生ログは `raw/` の .jsonl.gz にある。この文書は読むための整形版で、",
           "> ツール結果と思考は先頭だけを抜いてある。", ""]

    for rec in records:
        kind = rec.get("type")
        if kind == "user":
            body = render_user(rec)
            head = "## 👤 ユーザー"
        elif kind == "assistant":
            body = render_assistant(rec)
            head = "## 🤖 Claude"
        else:
            continue
        if not body:
            continue
        when = stamp(rec)
        out.append(f"{head}{f'　`{when}`' if when else ''}")
        out.append("")
        out += ["\n".join(body), ""]

    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- 実行

def main() -> int:
    try:
        hook = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        hook = {}

    src = find_transcript(hook)
    if src is None:
        return 0

    session_id = hook.get("session_id") or src.stem
    records = read_records(src)
    day = (next((r["timestamp"] for r in records if r.get("timestamp")),
                datetime.now().isoformat()))[:10]
    name = f"{day}-{session_id}"

    SESSIONS.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)

    (SESSIONS / f"{name}.md").write_text(mask(render(records, session_id)), encoding="utf-8")
    raw = mask(src.read_text(encoding="utf-8", errors="replace"))
    with gzip.open(RAW / f"{name}.jsonl.gz", "wb", 6) as f_out:
        f_out.write(raw.encode("utf-8"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:                            # noqa: BLE001 — ログ取りで作業を止めない
        import traceback
        try:                                     # 失敗は黙殺せず記録する（終了コードは0のまま）
            SESSIONS.mkdir(parents=True, exist_ok=True)
            with (SESSIONS / "hook-errors.log").open("a", encoding="utf-8") as f:
                f.write(f"{datetime.now().isoformat(timespec='seconds')} "
                        f"{traceback.format_exc()}\n")
        except Exception:                        # noqa: BLE001
            pass
        sys.exit(0)
