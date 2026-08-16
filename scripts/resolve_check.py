#!/usr/bin/env python3
"""手順4(b) 再解答検証。作成した択一問題を「解答を伏せた状態」で解き直して突合する。

  --pack     build/resolve/mcq_pack.md を出力（設問と選択肢だけ。正答・解説は含めない）
  --report   doc/data/verify/mcq_answers.yaml の再解答結果と原稿を突合してレポートを出す

パックには正答も解説も入れない。これがこの検証の要で、
「答えを見ながら確認する」形になっては意味がない。
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "doc" / "data" / "cards" / "mcq_cards.yaml"
VERIFY = ROOT / "doc" / "data" / "verify"
BUILD = ROOT / "build" / "resolve"
REPORTS = ROOT / "reports"


def load_cards() -> list[dict]:
    return (yaml.safe_load(CARDS.read_text(encoding="utf-8")) or {}).get("cards") or []


def make_pack() -> Path:
    BUILD.mkdir(parents=True, exist_ok=True)
    cards = load_cards()
    lines = ["# 再解答パック（正答・解説は伏せてある）", "",
             f"全 {len(cards)} 問。各問について「適当でないもの／誤っているもの」を1つ選べ。", ""]
    for c in cards:
        lines.append(f"## {c['id']}　［{c['field']}］")
        lines.append(c["question"])
        for i, t in enumerate(c["choices"], 1):
            lines.append(f"  ({i}) {t}")
        lines.append("")
    path = BUILD / "mcq_pack.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  {len(cards)} 問 -> {path}")
    return path


def report() -> int:
    cards = {c["id"]: c for c in load_cards()}
    src = VERIFY / "mcq_answers.yaml"
    if not src.exists():
        print(f"  {src} が無い。--pack で作った問題を解いて置くこと。")
        return 1
    got = (yaml.safe_load(src.read_text(encoding="utf-8")) or {}).get("answers") or {}

    rows, agree, miss = [], 0, []
    for cid, c in cards.items():
        stored = c["answer"] if isinstance(c["answer"], list) else [c["answer"]]
        if cid not in got:
            miss.append(cid)
            continue
        re_ans = got[cid]
        re_list = re_ans if isinstance(re_ans, list) else [re_ans]
        ok = sorted(re_list) == sorted(stored)
        agree += ok
        if not ok:
            rows.append((cid, c["field"], stored, re_list))

    n = len(cards) - len(miss)
    rate = agree / n * 100 if n else 0.0
    lines = ["# 再解答検証レポート（手順4-b）", "",
             f"- 対象 {len(cards)} 問 / 再解答済 {n} 問",
             f"- **一致 {agree} 問（{rate:.1f}%）／不一致 {len(rows)} 問**", ""]
    if miss:
        lines += [f"- 未解答 {len(miss)} 問: {', '.join(miss[:10])}", ""]
    if rows:
        lines += ["## 不一致一覧（要対応）", "",
                  "| ID | 分野 | 原稿の正答 | 再解答 |", "| --- | --- | --- | --- |"]
        lines += [f"| {c} | {f} | {s} | {r} |" for c, f, s, r in rows]
    else:
        lines.append("不一致なし。作成した問題と再解答が全問で一致した。")
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "resolve_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"  一致 {agree}/{n}（{rate:.1f}%）／不一致 {len(rows)}／未解答 {len(miss)}")
    for c, f, s, r in rows[:15]:
        print(f"    ! {c} [{f}] 原稿={s} 再解答={r}")
    return 1 if rows or miss else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.pack:
        make_pack()
        return 0
    return report()


if __name__ == "__main__":
    raise SystemExit(main())
