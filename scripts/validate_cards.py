#!/usr/bin/env python3
"""手順4(a) 機械検証。カードと解説・正典データを機械的に検査する。

1件でも ERROR があれば終了コード1を返す（ビルドを止めるため）。
結果は reports/validate_report.md と .json に出す。

意味検証（手順4(b) 再解答パス）は scripts/resolve_check.py が担当する。
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ANKI = ROOT / "doc" / "anki"
CARDS = ROOT / "doc" / "data" / "cards"
EXAMS = ROOT / "doc" / "data" / "exams"
EXPL = ROOT / "doc" / "data" / "explanations"
FORMULAS = ROOT / "doc" / "data" / "theory" / "formulas.yaml"
REPORTS = ROOT / "reports"

findings: list[dict] = []


def add(check: str, severity: str, where: str, msg: str, hint: str = "") -> None:
    findings.append({"check": check, "severity": severity, "where": where,
                     "message": msg, "hint": hint})


# --------------------------------------------------------------------------- TSV

MATH_INLINE = re.compile(r"\\\(|\\\)")
MATH_BLOCK = re.compile(r"\\\[|\\\]")
ALLOWED_TAGS = {"br", "b", "i", "u", "sub", "sup", "span", "div",
                "ul", "ol", "li", "table", "tr", "td", "th", "img", "code", "hr"}


def strip_math(s: str) -> tuple[str, list[str]]:
    """数式部分を抜き出し、残りのテキストと数式リストを返す。"""
    maths = re.findall(r"\\\((.*?)\\\)|\\\[(.*?)\\\]", s, re.S)
    flat = [a or b for a, b in maths]
    rest = re.sub(r"\\\(.*?\\\)|\\\[.*?\\\]", "", s, flags=re.S)
    return rest, flat


def check_tsv(path: Path) -> int:
    if not path.exists():
        add("V100", "ERROR", path.name, "TSVが存在しない")
        return 0
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")

    # ヘッダ指令は1行目から連続していること
    if not lines[0].startswith("#separator:tab"):
        add("V101", "ERROR", path.name, "1行目が #separator:tab ではない",
            "ヘッダ指令はファイル先頭から連続していないと効かない")
    header = [ln for ln in lines[:8] if ln.startswith("#")]
    if not any(ln.startswith("#html:true") for ln in header):
        add("V101", "ERROR", path.name, "#html:true がない")
    ncol = 0
    for ln in header:
        if ln.startswith("#columns:"):
            ncol = len(ln[len("#columns:"):].split("\t"))
    if ncol == 0:
        add("V101", "ERROR", path.name, "#columns: がない")

    body = [ln for ln in lines[len(header):] if ln.strip()]
    ids = []
    for i, ln in enumerate(body, start=len(header) + 1):
        if ln.startswith("#"):
            add("V103", "ERROR", f"{path.name}:{i}",
                "データ行が # で始まる（Ankiに黙って捨てられる）",
                "第1列をデッキ名にして英数字始まりにする")
        cells = ln.split("\t")
        if ncol and len(cells) != ncol:
            add("V102", "ERROR", f"{path.name}:{i}",
                f"列数が {len(cells)}（#columns は {ncol}）")
            continue
        ids.append(cells[1])

        for cell in cells:
            rest, maths = strip_math(cell)
            # 数式区切りの対応
            if len(MATH_INLINE.findall(cell)) % 2:
                add("V105", "ERROR", f"{path.name}:{i}", r"\( と \) の数が合わない")
            if len(MATH_BLOCK.findall(cell)) % 2:
                add("V105", "ERROR", f"{path.name}:{i}", r"\[ と \] の数が合わない")
            # 数式内のタブ・改行
            for m in maths:
                if "\t" in m or "\n" in m:
                    add("V106", "ERROR", f"{path.name}:{i}", "数式内にタブ/改行がある")
                if "<" in m or ">" in m:
                    add("V107", "ERROR", f"{path.name}:{i}",
                        r"数式内に生の < > がある（\lt \gt を使う）")
            # 数式外の未エスケープ
            for m in re.finditer(r"<\s*/?\s*([A-Za-z][A-Za-z0-9]*)", rest):
                if m.group(1).lower() not in ALLOWED_TAGS:
                    add("V107", "ERROR", f"{path.name}:{i}",
                        f"未許可のHTMLタグ <{m.group(1)}>")
            if re.search(r"&(?!amp;|lt;|gt;|quot;|#)", rest):
                add("V107", "WARN", f"{path.name}:{i}", "未エスケープの & がある")
        # タグ列に空白（全角含む）が入っていないか
        for t in cells[-1].split(" "):
            if t and re.search(r"[\s　]", t):
                add("V109", "ERROR", f"{path.name}:{i}", f"タグに空白が含まれる: {t!r}")

    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        add("V111", "ERROR", path.name, f"IDの重複: {dup[:5]}")
    return len(body)


# --------------------------------------------------------------------------- カード原稿

def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", str(s))
    return re.sub(r"[\s　]+", "", s)


def check_sources() -> None:
    formulas = yaml.safe_load(FORMULAS.read_text(encoding="utf-8"))["formulas"]
    formula_ids = {f["id"] for f in formulas}

    # 公式集は単一ソースなので、IDだけでなく «名称» の重複も許さない
    # （IDが違えば別カードになってしまい、同じ公式が2枚出題される）
    for key in ("id", "name"):
        dup = [k for k, v in Counter(f[key] for f in formulas).items() if v > 1]
        if dup:
            add("V113", "ERROR", "formulas.yaml", f"公式の{key}が重複: {dup}")

    mcq = (yaml.safe_load((CARDS / "mcq_cards.yaml").read_text(encoding="utf-8")) or {})
    fronts: dict[str, str] = {}
    for c in mcq.get("cards") or []:
        cid = c["id"]
        ch = c.get("choices") or []
        if len(ch) != 4:
            add("V004", "ERROR", cid, f"選択肢が {len(ch)} 個（4個であること）")
        if len(set(norm(x) for x in ch)) != len(ch):
            add("V004", "ERROR", cid, "選択肢に重複がある")
        ans = c["answer"] if isinstance(c["answer"], list) else [c["answer"]]
        for a in ans:
            if not 1 <= a <= len(ch):
                add("V005", "ERROR", cid, f"正答 {a} が選択肢の範囲外")
        if not c.get("explanation"):
            add("V001", "WARN", cid, "explanation が空")
        key = norm(c["question"])
        if key in fronts:
            add("V112", "ERROR", cid, f"設問文が {fronts[key]} と重複")
        fronts[key] = cid

    th = (yaml.safe_load((CARDS / "theory_cards.yaml").read_text(encoding="utf-8")) or {})
    tfronts: dict[str, str] = {}
    for c in th.get("cards") or []:
        cid = c["id"]
        if not c.get("back"):
            add("V001", "ERROR", cid, "back が空")
        key = norm(c["front"])
        if key in tfronts:
            add("V112", "ERROR", cid, f"表面が {tfronts[key]} と重複")
        tfronts[key] = cid

    # 解説が参照する公式IDが実在するか
    for p in sorted(EXPL.glob("R*.yaml")):
        for qid, v in (yaml.safe_load(p.read_text(encoding="utf-8"))["questions"]).items():
            for fid in v.get("formulas") or []:
                if fid not in formula_ids:
                    add("V207", "ERROR", qid, f"未定義の公式ID {fid}")


# --------------------------------------------------------------------------- 正典と解説

def check_exams() -> None:
    total = 0
    for p in sorted(EXAMS.glob("R*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        qs = data["questions"]
        total += len(qs)
        for sec, n in (("A", 44), ("B", 29)):
            got = sum(1 for q in qs if q["section"] == sec)
            if got != n:
                add("V002", "ERROR", f"{data['year']}-{sec}", f"問題数 {got}（期待 {n}）")
        for q in qs:
            if len(q["choices"]) != 4:
                add("V004", "ERROR", q["id"], f"選択肢 {len(q['choices'])} 個")
            acc = q.get("accepted") or q["answers"]
            if not acc or not all(1 <= a <= 4 for a in acc):
                add("V005", "ERROR", q["id"], f"正答が範囲外: {acc}")
            if len(q["answers"]) != q["n_required"]:
                add("V006", "ERROR", q["id"],
                    f"正答数 {len(q['answers'])} != 必要数 {q['n_required']}")
            if q["n_required"] == 2 and len(set(q["answers"])) != 2:
                add("V007", "ERROR", q["id"], "応用能力の正答が2つの相異なる値でない")
            if not q.get("images"):
                add("V114", "WARN", q["id"], "問題画像がない")
        # 解答数の合計は毎年60
        s = sum(b["answer_count"] for sec in ("A", "B") for b in data["structure"][sec])
        if s != 60:
            add("V004", "ERROR", data["year"], f"解答数の合計が {s}（期待 60）")
    if total != 365:
        add("V002", "ERROR", "exams", f"総問題数 {total}（期待 365）")


def check_explanations() -> None:
    qs = {q["id"]: q for p in EXAMS.glob("R*.json")
          for q in json.loads(p.read_text(encoding="utf-8"))["questions"]}
    seen = set()
    for p in sorted(EXPL.glob("R*.yaml")):
        for qid, v in (yaml.safe_load(p.read_text(encoding="utf-8"))["questions"]).items():
            seen.add(qid)
            if qid not in qs:
                add("V001", "ERROR", qid, "正典に存在しない問題の解説がある")
                continue
            ch = v.get("choices") or {}
            if len(ch) != 4:
                add("V004", "ERROR", qid, f"解説の選択肢が {len(ch)} 件")
            acc = set(qs[qid].get("accepted") or qs[qid]["answers"])
            marked = {int(k) for k, t in ch.items() if str(t).startswith("正答")}
            if marked != acc:
                add("V008", "ERROR", qid,
                    f"解説の「正答」印 {sorted(marked)} が正答肢 {sorted(acc)} と食い違う",
                    "doc/data/explanations/ の choices を修正する")
    missing = set(qs) - seen
    if missing:
        add("V001", "WARN", "explanations", f"解説のない問題 {len(missing)} 件")


# --------------------------------------------------------------------------- 出力

def main() -> int:
    REPORTS.mkdir(exist_ok=True)
    counts = {p.name: check_tsv(p) for p in sorted(ANKI.glob("*.tsv"))}
    check_sources()
    check_exams()
    check_explanations()

    errors = [f for f in findings if f["severity"] == "ERROR"]
    warns = [f for f in findings if f["severity"] == "WARN"]

    lines = ["# 機械検証レポート（手順4-a）", "",
             f"- カード: " + " / ".join(f"{k} {v}枚" for k, v in counts.items()),
             f"- **ERROR {len(errors)} 件 / WARN {len(warns)} 件**", ""]
    if findings:
        by = Counter(f["check"] for f in findings)
        lines += ["## チェック別内訳", "", "| ID | 件数 |", "| --- | ---: |"]
        lines += [f"| {k} | {v} |" for k, v in sorted(by.items())]
        lines += ["", "## 詳細", ""]
        for f in findings[:200]:
            hint = f"　→ {f['hint']}" if f["hint"] else ""
            lines.append(f"- `{f['check']}` **{f['severity']}** {f['where']}: {f['message']}{hint}")
    else:
        lines.append("指摘なし。すべての検査を通過した。")
    (REPORTS / "validate_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (REPORTS / "validate_report.json").write_text(
        json.dumps({"counts": counts, "findings": findings}, ensure_ascii=False, indent=1),
        encoding="utf-8")

    for k, v in counts.items():
        print(f"  {k}: {v} 枚")
    print(f"  ERROR {len(errors)} / WARN {len(warns)}  -> reports/validate_report.md")
    for f in errors[:15]:
        print(f"    ! {f['check']} {f['where']}: {f['message']}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
