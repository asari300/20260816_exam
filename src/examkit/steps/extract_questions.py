"""全問を集め、正答・出題構成・分野を結合して canon/questions/ に書く。

出力 `exams/<slug>/canon/questions/{year}.json` がこの先の唯一の正典。
理論書・Ankiカード・解説ページはすべてこれだけを読む。

設問文の入手方法は試験によって違うので exam.yaml の `format.questions` で選ぶ。
**試験名では分岐しない。**

    text   問題PDFにテキスト層がある。設問文と選択肢を抽出する
    image  問題PDFがスキャン画像でテキスト層が無い。設問文は持てないので、
           正答・配点・出典ページだけを正典に置き、設問はページ画像で参照する

`image` の試験では「どの問題が何ページか」も機械的には求まらない。
問題冊子の表紙の目次だけがその一次情報なので `manual/pages.yaml` に目視転記し、
ここではそれを読む。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf
import yaml

from ..pdf.extract import doc_lines, split_questions
from ..pdf.glyphfix import reference_library

# 字形復元をすり抜けた文字。残っていれば本文が完全ではない印。
SUSPECT_RE = re.compile(r"[\x00-\x08\x0b-\x1f@唖姶愛挨穐葵茜]")


def block_for(section: str, no: int, structure: dict) -> dict:
    for blk in structure.get(section, []):
        lo, hi = blk["range"]
        if lo <= no <= hi:
            return blk
    return {"mode": "?", "applied": False}


def load_manual(exam, year: str, section: str) -> dict[int, dict]:
    """テキスト層が無くて目視転記した設問。抽出結果に上書きする。"""
    path = exam.manual_dir / f"{year}_{section}_questions.yaml"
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


def build(exam, year: str, shared) -> tuple[dict, list[str]]:
    ans = yaml.safe_load((exam.answers_dir / f"{year}.yaml").read_text(encoding="utf-8"))
    structure = ans["structure"]
    errs: list[str] = []
    out_questions: list[dict] = []

    for section in exam.sections:
        pdf = exam.pdf_path(year, section)
        count = exam.section_count(section)
        parsed = {q["no"]: q for q in split_questions(doc_lines(pdf, shared))}
        parsed.update(load_manual(exam, year, section))

        missing = [n for n in range(1, count + 1) if n not in parsed]
        if missing:
            errs.append(f"{year} {exam.section_label(section)}: 未抽出 {missing}")

        for no in range(1, count + 1):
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
                "field": exam.field_for(section, no, structure),
                "mode": blk["mode"],
                "applied": bool(blk.get("applied")),
                "answers": key.get("answers", []),
                "accepted": key.get("accepted", key.get("answers", [])),
                "n_required": key.get("n_required", 1),
                "note": key.get("note"),
                "pages": q.get("pages", []),
                "regions": q.get("regions", []),
                "has_figure": q.get("has_figure", has_figure(pdf, q.get("pages", []))),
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


# --------------------------------------------------------------------------- image

def load_pages(exam) -> dict[str, dict[str, list[dict]]]:
    """`manual/pages.yaml`（表紙の目次の目視転記）を読む。"""
    path = exam.manual_dir / "pages.yaml"
    if not path.exists():
        raise SystemExit(f"{exam.rel(path)} が無い。"
                         "問題冊子の表紙の目次を転記すること（format.questions: image）。")
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("years") or {}


def page_index(exam, year: str, section: str, groups: list[dict]) -> dict[int, dict]:
    """問題番号 -> {pages, group} 。同じ目次項目に束ねられた問題はページを共有する。"""
    out: dict[int, dict] = {}
    for g in groups:
        lo, hi = g["pages"]
        pages = list(range(lo, hi + 1))
        for no in g["questions"]:
            out[int(no)] = {"pages": pages, "shared_with":
                            [int(x) for x in g["questions"] if int(x) != int(no)]}
    return out


def build_image(exam, year: str, pages_all: dict) -> tuple[dict, list[str]]:
    ans = yaml.safe_load((exam.answers_dir / f"{year}.yaml").read_text(encoding="utf-8"))
    structure = ans["structure"]
    errs: list[str] = []
    out_questions: list[dict] = []

    for section in exam.sections:
        pdf = exam.pdf_path(year, section)
        n_pdf_pages = pymupdf.open(pdf).page_count
        groups = (pages_all.get(year) or {}).get(section) or []
        if not groups:
            errs.append(f"{year} {exam.section_label(section)}: manual/pages.yaml に記載が無い")
        idx = page_index(exam, year, section, groups)

        for no_s, rec in sorted(ans["sections"][section].items(), key=lambda kv: int(kv[0])):
            no = int(no_s)
            blk = block_for(section, no, structure)
            place = idx.get(no)
            if place is None:
                errs.append(f"{year} {exam.section_label(section)} 問題{no}: 掲載ページが不明")
                place = {"pages": [], "shared_with": []}
            over = [p for p in place["pages"] if p >= n_pdf_pages]
            if over:
                errs.append(f"{year} {exam.section_label(section)} 問題{no}: "
                            f"PDFに無いページを指している {over} (PDF {n_pdf_pages}ページ)")

            out_questions.append({
                "id": f"{year}-{section}-{no:02d}",
                "year": year, "section": section, "no": no,
                "field": exam.field_for(section, no, structure),
                "mode": rec.get("mode") or blk["mode"],
                "applied": bool(blk.get("applied")),
                "points": rec["points"],
                "n_blanks": len(rec["blanks"]),
                "blanks": rec["blanks"],
                "pages": place["pages"],
                "shares_pages_with": place["shared_with"],
                "source_pdf": pdf.name,
                # 設問文はPDFに無い。持っていないことを正典に明示しておく。
                "stem": "", "choices": {}, "answers": [], "accepted": [],
                "n_required": 0,
                "text_quality": "image-only",
            })

    return {"year": year, "structure": structure, "questions": out_questions}, errs


# --------------------------------------------------------------------------- 実行

def main(exam) -> int:
    exam.questions_dir.mkdir(parents=True, exist_ok=True)
    image_mode = exam.questions_mode == "image"

    shared: dict = {}
    pages_all: dict = {}
    if image_mode:
        pages_all = load_pages(exam)
    else:
        # 参照字形はコーパス全体から集める。ある年度では 「 」 が壊れフォントにしか
        # 入っておらず、そのPDF単体では参照が採れないため。
        question_pdfs = [exam.pdf_path(y, s) for y in exam.years for s in exam.sections]
        shared = reference_library(sorted(p for p in question_pdfs if p.exists()))
        print(f"  参照字形ライブラリ: {sorted(shared)}")

    all_errs: list[str] = []
    total = 0

    for year in exam.years:
        rec, errs = (build_image(exam, year, pages_all) if image_mode
                     else build(exam, year, shared))
        all_errs += errs
        (exam.questions_dir / f"{year}.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        n = len(rec["questions"])
        total += n
        if image_mode:
            blanks = sum(q["n_blanks"] for q in rec["questions"])
            pgs = sum(len(q["pages"]) for q in rec["questions"])
            print(f"  {'OK ' if not errs else 'NG '}{year}: {n}問  空欄{blanks}  参照ページ{pgs}")
        else:
            figs = sum(1 for q in rec["questions"] if q["has_figure"])
            susp = sum(1 for q in rec["questions"] if q["text_quality"] != "clean")
            print(f"  {'OK ' if not errs else 'NG '}{year}: {n}問  図あり{figs}問  要確認{susp}問")
        for e in errs:
            print(f"       ! {e}", file=sys.stderr)

    print(f"  合計 {total} 問 -> {exam.rel(exam.questions_dir)}")
    return 1 if all_errs else 0
