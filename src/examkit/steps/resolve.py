"""手順4(b) 再解答検証。作成した択一問題を「解答を伏せた状態」で解き直して突合する。

  --pack     .cache/<slug>/resolve/mcq_pack.md を出力（設問と選択肢だけ）
  --report   verify/mcq_answers.yaml の再解答結果と原稿を突合してレポートを出す

四肢択一（mcq_cards.yaml）と四肢択二（mcq2_cards.yaml）の両方を対象にする。
設問文をPDFから取れず択一カードを作れない試験では、この検証は対象が無いので
「対象なし」として素通りする（失敗にはしない）。
択二は «2つとも当てて初めて正解» なので、部分一致は不一致として扱う。

パックには正答も解説も入れない。これがこの検証の要で、
「答えを見ながら確認する」形になっては意味がない。
"""

from __future__ import annotations

import yaml


def load_cards(exam) -> list[dict]:
    """択一・択二の両方を、選ぶ数（npick）付きで返す。"""
    out = []
    for name, npick in (("mcq_cards.yaml", 1), ("mcq2_cards.yaml", 2)):
        path = exam.cards_dir / name
        if not path.exists():
            continue
        for c in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("cards") or []:
            out.append({**c, "npick": npick})
    return out


def make_pack(exam) -> int:
    out_dir = exam.cache_dir / "resolve"
    out_dir.mkdir(parents=True, exist_ok=True)
    cards = load_cards(exam)
    n1 = sum(1 for c in cards if c["npick"] == 1)
    lines = ["# 再解答パック（正答・解説は伏せてある）", "",
             f"対象: {exam.title}", "",
             f"全 {len(cards)} 問（四肢択一 {n1} 問 / 四肢択二 {len(cards) - n1} 問）。",
             "各問について「適当でないもの」を、指定された数だけ選べ。", ""]
    for c in cards:
        pick = "二つ選べ" if c["npick"] == 2 else "一つ選べ"
        lines.append(f"## {c['id']}　［{c['field']}］（{pick}）")
        lines.append(c["question"])
        for i, t in enumerate(c["choices"], 1):
            lines.append(f"  ({i}) {t}")
        lines.append("")
    path = out_dir / "mcq_pack.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  {len(cards)} 問 -> {exam.rel(path)}")
    return 0


def report(exam) -> int:
    cards = {c["id"]: c for c in load_cards(exam)}
    src = exam.verify_dir / "mcq_answers.yaml"
    if not src.exists():
        print(f"  {exam.rel(src)} が無い。--pack で作った問題を解いて置くこと。")
        return 1
    got = (yaml.safe_load(src.read_text(encoding="utf-8")) or {}).get("answers") or {}

    rows, agree, miss = [], 0, []
    per = {1: [0, 0], 2: [0, 0]}          # npick -> [一致, 対象]
    for cid, c in cards.items():
        stored = c["answer"] if isinstance(c["answer"], list) else [c["answer"]]
        if cid not in got:
            miss.append(cid)
            continue
        re_ans = got[cid]
        re_list = re_ans if isinstance(re_ans, list) else [re_ans]
        # 択二は2つとも一致して初めて正解。部分点はない。
        ok = sorted(re_list) == sorted(stored)
        agree += ok
        per[c["npick"]][0] += ok
        per[c["npick"]][1] += 1
        if not ok:
            rows.append((cid, c["field"], stored, re_list))

    n = len(cards) - len(miss)
    rate = agree / n * 100 if n else 0.0
    lines = ["# 再解答検証レポート（手順4-b）", "",
             f"- 対象: {exam.title}",
             f"- 対象 {len(cards)} 問 / 再解答済 {n} 問",
             f"- **一致 {agree} 問（{rate:.1f}%）／不一致 {len(rows)} 問**",
             f"- 内訳: 四肢択一 {per[1][0]}/{per[1][1]}／"
             f"四肢択二 {per[2][0]}/{per[2][1]}", ""]
    if miss:
        lines += [f"- 未解答 {len(miss)} 問: {', '.join(miss[:10])}", ""]
    if rows:
        lines += ["## 不一致一覧（要対応）", "",
                  "| ID | 分野 | 原稿の正答 | 再解答 |", "| --- | --- | --- | --- |"]
        lines += [f"| {c} | {f} | {s} | {r} |" for c, f, s, r in rows]
    else:
        lines.append("不一致なし。作成した問題と再解答が全問で一致した。")
    exam.reports_dir.mkdir(parents=True, exist_ok=True)
    (exam.reports_dir / "resolve_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"  一致 {agree}/{n}（{rate:.1f}%）／不一致 {len(rows)}／未解答 {len(miss)}")
    for c, f, s, r in rows[:15]:
        print(f"    ! {c} [{f}] 原稿={s} 再解答={r}")
    return 1 if rows or miss else 0


def main(exam, pack: bool = False) -> int:
    # 択一カードを作らない試験ではこの検証の対象が無い。無いことは失敗ではない。
    if not load_cards(exam):
        print("  再解答の対象となる択一カードが無い（この試験では作らない）。")
        return 0
    return make_pack(exam) if pack else report(exam)
