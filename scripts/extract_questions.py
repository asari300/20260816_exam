#!/usr/bin/env python3
"""問題PDFから全問を抽出し、正答肢・出題構成・分野を結合して doc/data/exams/ に書く。

出力 `doc/data/exams/{year}.json` がこの先の唯一の正典。
理論書・Ankiカード・解説ページはすべてこれだけを読む。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf
import yaml

from kankoji.extract import doc_lines, split_questions
from kankoji.glyphfix import reference_library

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "doc" / "pdf" / "pipes"
ANS_DIR = ROOT / "doc" / "data" / "answers"
MAN_DIR = ROOT / "doc" / "data" / "manual"
OUT_DIR = ROOT / "doc" / "data" / "exams"
FIG_DIR = ROOT / "doc" / "html" / "assets" / "figs"

YEARS = ["R3", "R4", "R5", "R6", "R7"]
COUNTS = {"A": 44, "B": 29}

# 問題A の分野は年度によらずほぼ固定 (令和3〜7年度で確認)
FIELDS_A = [
    ((1, 10), "原論"),
    ((11, 12), "電気工学"),
    ((13, 14), "建築学"),
    ((15, 25), "空調設備"),
    ((26, 37), "衛生設備"),
    ((38, 42), "機器・材料"),
    ((43, 44), "設計図書"),
]
# 問題B は年度で番号がずれるので structure のブロック順から決める
FIELDS_B_BY_BLOCK = ["施工管理法", "法規", "施工管理法"]

# 字形復元をすり抜けた文字。残っていれば本文が完全ではない印。
SUSPECT_RE = re.compile(r"[\x00-\x08\x0b-\x1f@唖姶愛挨穐葵茜]")


def field_for(section: str, no: int, structure: dict) -> str:
    if section == "A":
        for (lo, hi), name in FIELDS_A:
            if lo <= no <= hi:
                return name
        return "その他"
    for i, blk in enumerate(structure.get("B", [])):
        lo, hi = blk["range"]
        if lo <= no <= hi:
            return FIELDS_B_BY_BLOCK[i] if i < len(FIELDS_B_BY_BLOCK) else "その他"
    return "その他"


def block_for(section: str, no: int, structure: dict) -> dict:
    for blk in structure.get(section, []):
        lo, hi = blk["range"]
        if lo <= no <= hi:
            return blk
    return {"mode": "?", "applied": False}


def load_manual(year: str, section: str) -> dict[int, dict]:
    path = MAN_DIR / f"{year}_{section}_questions.yaml"
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {q["no"]: q for q in data["questions"]}


def has_figure(pdf: Path, pages: list[int]) -> bool:
    """図・表を含む問題か。ベクター描画が多いページにまたがっていれば図ありとみなす。"""
    doc = pymupdf.open(pdf)
    try:
        return any(len(doc[p].get_drawings()) > 40 for p in pages if p < len(doc))
    finally:
        doc.close()


def build(year: str, shared) -> tuple[dict, list[str]]:
    ans = yaml.safe_load((ANS_DIR / f"{year}.yaml").read_text(encoding="utf-8"))
    structure = ans["structure"]
    errs: list[str] = []
    out_questions: list[dict] = []

    for section in ("A", "B"):
        pdf = PDF_DIR / f"{year}_1kan_01_mondai{section}.pdf"
        parsed = {q["no"]: q for q in split_questions(doc_lines(pdf, shared))}
        manual = load_manual(year, section)
        parsed.update(manual)

        missing = [n for n in range(1, COUNTS[section] + 1) if n not in parsed]
        if missing:
            errs.append(f"{year} 問題{section}: 未抽出 {missing}")

        for no in range(1, COUNTS[section] + 1):
            q = parsed.get(no)
            if not q:
                continue
            key = ans["sections"][section].get(str(no), {})
            blk = block_for(section, no, structure)
            choices = {int(k): v for k, v in q["choices"].items()}

            if len(choices) != 4:
                errs.append(f"{year} {section}-{no}: 選択肢が {len(choices)} 個")
            if not q["stem"].strip():
                errs.append(f"{year} {section}-{no}: 設問文が空")

            out_questions.append({
                "id": f"{year}-{section}-{no:02d}",
                "year": year,
                "section": section,
                "no": no,
                "field": field_for(section, no, structure),
                "mode": blk["mode"],
                "applied": bool(blk.get("applied")),
                "answers": key.get("answers", []),
                "accepted": key.get("accepted", key.get("answers", [])),
                "n_required": key.get("n_required", 1),
                "note": key.get("note"),
                "pages": q.get("pages", []),
                "regions": q.get("regions", []),
                "has_figure": q.get("has_figure",
                                    has_figure(pdf, q.get("pages", []))),
                "stem": q["stem"],
                "choices": {str(k): v for k, v in sorted(choices.items())},
                "source_pdf": pdf.name,
                # 字形復元しきれなかった文字が残っていれば印を付ける。
                # 解説ページではPDFの該当箇所を画像で併載するので表示上は問題ないが、
                # 本文だけを機械処理するときはここを見ること。
                "text_quality": ("suspect" if SUSPECT_RE.search(
                    q["stem"] + "".join(choices.values())) else "clean"),
            })

    return {"year": year, "structure": structure, "questions": out_questions}, errs


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    shared = reference_library(sorted(PDF_DIR.glob("R*_1kan_01_mondai*.pdf")))
    print(f"  参照字形ライブラリ: {sorted(shared)}")

    all_errs: list[str] = []
    total = 0

    for year in YEARS:
        rec, errs = build(year, shared)
        all_errs += errs
        (OUT_DIR / f"{year}.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        n = len(rec["questions"])
        total += n
        figs = sum(1 for q in rec["questions"] if q["has_figure"])
        susp = sum(1 for q in rec["questions"] if q["text_quality"] != "clean")
        mark = "OK " if not errs else "NG "
        print(f"  {mark}{year}: {n}問  図あり{figs}問  要確認{susp}問")
        for e in errs:
            print(f"       ! {e}", file=sys.stderr)

    print(f"\n合計 {total} 問 -> {OUT_DIR}")
    return 1 if all_errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
