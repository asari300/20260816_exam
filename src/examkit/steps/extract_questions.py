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

import functools
import json
import re
import sys
from pathlib import Path

import pymupdf
import yaml

from ..config import answer_key, item_key
from ..pdf import paren, plain
from ..pdf.extract import doc_lines, split_questions
from ..pdf.glyphfix import reference_library

# 字形復元をすり抜けた文字。残っていれば本文が完全ではない印。
SUSPECT_RE = re.compile(r"[\x00-\x08\x0b-\x1f@唖姶愛挨穐葵茜]")


def _key(q: dict) -> str:
    return answer_key(q["no"], q.get("sub", ""))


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


def load_fields(exam) -> dict[str, dict[str, dict[int, str]]]:
    """`manual/fields.yaml`（人が1問ずつ割り当てた分野）を読む。

    分野が公表されない試験（field_rules に by_manual があるもの）では、
    この表だけが分野の根拠。ファイルが無い、またはその年度・区分・問番号の
    割り当てが無いときは黙って «その他» で埋めず、`field_for` が空文字を返して
    呼び出し側の検査に引っかかるようにする。
    """
    path = exam.manual_dir / "fields.yaml"
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {year: {sec: {int(no): field for no, field in (assign or {}).items()}
                   for sec, assign in (secs or {}).items()}
            for year, secs in (data.get("years") or {}).items()}


def parsed_questions(exam, pdf: Path, shared, section: str | None = None) -> dict[str, dict]:
    """設問抽出器を版面 (`question_layout`) で選ぶ。**試験名では分岐しない。**"""
    # 返す辞書のキーは «問番号＋小問»（`1` / `15a`）。小問 (a)(b) を持つ版面だけが sub を持つ。
    if exam.question_layout == "paren":
        cfg = exam.format.get("question_paren")
        lines, shapes = paren.doc_lines(pdf, cfg)
        want = (exam.section_choices(section) or 5) if section else 5
        return {_key(q): q for q in paren.split_questions(lines, shapes, want, cfg)}
    if exam.question_layout == "kana":
        return {_key(q): q for q in plain.split_questions(plain.doc_lines(pdf))}
    return {_key(q): q for q in split_questions(doc_lines(pdf, shared))}


def has_figure(pdf: Path, pages: list[int]) -> bool:
    """図・表を含む問題か。ベクター描画が多いページにまたがっていれば図ありとみなす。"""
    return any(p in figure_pages(pdf) for p in pages)


@functools.cache
def figure_pages(pdf: Path) -> frozenset[int]:
    """ベクター描画が多いページ番号。PDFごとに1回だけ開く。"""
    with pymupdf.open(pdf) as doc:
        return frozenset(i for i, pg in enumerate(doc) if len(pg.get_drawings()) > 40)


def build(exam, year: str, shared, fields_all: dict) -> tuple[dict, list[str]]:
    ans = yaml.safe_load((exam.answers_dir / f"{year}.yaml").read_text(encoding="utf-8"))
    structure = ans["structure"]
    errs: list[str] = []
    out_questions: list[dict] = []
    year_fields = fields_all.get(year, {})

    for section in exam.sections:
        pdf = exam.pdf_path(year, section)
        count = exam.section_count(section)
        want_choices = exam.section_choices(section)
        sec_fields = year_fields.get(section, {})
        parsed = parsed_questions(exam, pdf, shared, section)
        for q in load_manual(exam, year, section).values():
            # 転記が pages・regions を持たなければ抽出結果のものを引き継ぐ
            # （表で本文が崩れる問題の本文だけを直し、切り出し画像の範囲は機械の値を使う）。
            keep = {k: parsed[_key(q)][k] for k in ("pages", "regions")
                    if _key(q) in parsed and k not in q}
            parsed[_key(q)] = {**keep, **q}

        # 項目（問番号＋小問）は正答表の並びで決める。小問の無い試験では 1..count と同じ。
        ans_sec = {str(k): v for k, v in ans["sections"][section].items()}   # YAML の int キーも文字列に
        keys = sorted(ans_sec, key=lambda k: (int(re.match(r"\d+", k).group()), k)) \
            or [str(n) for n in range(1, count + 1)]
        missing = [k for k in keys if k not in parsed]
        if missing:
            errs.append(f"{year} {exam.section_label(section)}: 未抽出 {missing}")
        extra = sorted(set(parsed) - set(keys))
        if extra and exam.question_layout == "paren":   # 小問の取り違えは正答表との突合で捕まえる
            errs.append(f"{year} {exam.section_label(section)}: 正答表に無い設問を抽出 {extra}")

        for key in keys:
            q = parsed.get(key)
            if not q:
                continue
            no, sub = q["no"], q.get("sub", "")
            where_id = f"{section}-{no}{sub}"
            key_ans = ans_sec.get(key, {})
            blk = block_for(section, no, structure)
            # 選択肢のキーは記号でも番号でも文字列のまま扱う。circle 版面の抽出器は
            # int キーを返すので、ここで str に正規化して以降を1本化する。
            choices = dict(sorted((str(k), v) for k, v in q["choices"].items()))

            if want_choices is None:
                if len(choices) < 2:
                    errs.append(f"{year} {where_id}: 選択肢が {len(choices)} 個")
            elif len(choices) != want_choices:
                errs.append(f"{year} {where_id}: 選択肢が {len(choices)} 個 "
                            f"(期待 {want_choices})")
            if not q["stem"].strip():
                errs.append(f"{year} {where_id}: 設問文が空")

            accepted = key_ans.get("accepted", key_ans.get("answers", []))
            # 読み取りの検算: 正答の記号が抽出した選択肢の中に実在するか。
            # 選択肢の抽出が崩れると正答の記号が選択肢から消えるので、これで捕まる。
            for a in accepted:
                if str(a) not in choices:
                    errs.append(f"{year} {where_id}: 正答 {a} が選択肢に無い")

            field = exam.field_for(section, no, structure, manual=sec_fields)
            if not field:
                errs.append(f"{year} {where_id}: 分野が未割り当て")

            rec = {
                "id": f"{year}-{section}-{item_key(q)}",
                "year": year,
                "section": section,
                "no": no,
                **({"sub": sub} if sub else {}),
                "field": field,
                "mode": blk["mode"],
                "applied": bool(blk.get("applied")),
                "answers": key_ans.get("answers", []),
                "accepted": accepted,
                "n_required": key_ans.get("n_required", 1),
                "note": key_ans.get("note"),
                **({"points": key_ans["points"]} if "points" in key_ans else {}),
                "pages": q.get("pages", []),
                "regions": q.get("regions", []),
                "has_figure": q.get("has_figure", has_figure(pdf, q.get("pages", []))),
                "stem": q["stem"],
                "choices": choices,
                "source_pdf": pdf.name,
                # 字形復元しきれなかった文字が残っていれば印を付ける。
                # 解説ページではPDFの該当箇所を画像で併載するので表示上は問題ないが、
                # 本文だけを機械処理するときはここを見ること。
                "text_quality": ("suspect" if SUSPECT_RE.search(
                    q["stem"] + "".join(choices.values())) else "clean"),
            }
            if q.get("choices_ok") is False:
                # 数式だけの選択肢は (1)〜(5) の印字がテキスト層で崩れる。本文は持たず画像が正。
                # suspect と両立するので、既にある印は消さず "+" で足す（利用側は != "clean" だけ見る）。
                rec["text_quality"] = "+".join(
                    t for t in (rec["text_quality"], "choices-image-only") if t != "clean")
            if sub:
                # 小問 (a)(b) は同じ問の範囲を共有する。切り出し画像は問単位で1組だけ作る。
                rec["image_id"] = f"{year}-{section}-{no:02d}"
            out_questions.append(rec)

    return {"year": year, "structure": structure, "questions": out_questions}, errs


# --------------------------------------------------------------------------- image

def load_pages(exam) -> dict[str, dict[str, list[dict]]]:
    """`manual/pages.yaml`（表紙の目次の目視転記）を読む。無ければ空。

    空のときは問ごとの掲載ページが不明になり、build_image がその問を ERROR にする。
    設問を転記する試験は `manual/<年>_<区分>_questions.yaml` の各問が pages を持つので、
    このファイルは要らない。
    """
    path = exam.manual_dir / "pages.yaml"
    if not path.exists():
        return {}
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


def check_transcription(q: dict, want_choices: int | None, answers: list,
                        n_pdf_pages: int) -> list[str]:
    """目視転記した1問の形を検査する（純粋関数）。問題の無い転記は空リスト。

    選択肢の記号は «正答が実在するか» の検算に使うので、正答が選択肢に無ければ
    転記ミス（選択肢の取り違え・欠落）として捕まえる。
    """
    errs: list[str] = []
    choices = q.get("choices") or {}
    if not str(q.get("stem") or "").strip():
        errs.append("設問文が空")
    if want_choices is None:
        if len(choices) < 2:
            errs.append(f"選択肢が {len(choices)} 個")
    elif len(choices) != want_choices:
        errs.append(f"選択肢が {len(choices)} 個 (期待 {want_choices})")
    if any(not str(v).strip() for v in choices.values()):
        errs.append("空の選択肢がある")
    for a in answers:
        if str(a) not in {str(k) for k in choices}:
            errs.append(f"正答 {a} が選択肢に無い")
    pages = q.get("pages") or []
    if not pages:
        errs.append("pages（0起点のページ索引）が無い")
    over = [p for p in pages if not 0 <= int(p) < n_pdf_pages]
    if over:
        errs.append(f"PDFに無いページを指している {over} (PDF {n_pdf_pages}ページ)")
    return errs


def build_image(exam, year: str, pages_all: dict, fields_all: dict | None = None
                ) -> tuple[dict, list[str]]:
    ans = yaml.safe_load((exam.answers_dir / f"{year}.yaml").read_text(encoding="utf-8"))
    structure = ans["structure"]
    errs: list[str] = []
    out_questions: list[dict] = []
    year_fields = (fields_all or {}).get(year, {})
    blank_unit = exam.unit == "blank"

    for section in exam.sections:
        pdf = exam.pdf_path(year, section)
        label = exam.section_label(section)
        with pymupdf.open(pdf) as doc:
            n_pdf_pages = doc.page_count
        groups = (pages_all.get(year) or {}).get(section) or []
        idx = page_index(exam, year, section, groups)
        transcribed = load_manual(exam, year, section)
        if blank_unit and not groups:
            errs.append(f"{year} {label}: manual/pages.yaml に記載が無い")
        if not blank_unit and not transcribed:
            errs.append(f"{year} {label}: 設問の転記が無い "
                        f"(manual/{year}_{section}_questions.yaml)")
        sec_fields = year_fields.get(section, {})

        for no_s, rec in sorted(ans["sections"][section].items(), key=lambda kv: int(kv[0])):
            no = int(no_s)
            blk = block_for(section, no, structure)
            where = f"{year} {label} 問題{no}"
            field = exam.field_for(section, no, structure, manual=sec_fields)

            if blank_unit:
                place = idx.get(no)
                if place is None:
                    errs.append(f"{where}: 掲載ページが不明")
                    place = {"pages": [], "shared_with": []}
                over = [p for p in place["pages"] if p >= n_pdf_pages]
                if over:
                    errs.append(f"{where}: PDFに無いページを指している "
                                f"{over} (PDF {n_pdf_pages}ページ)")
                out_questions.append({
                    "id": f"{year}-{section}-{no:02d}",
                    "year": year, "section": section, "no": no,
                    "field": field,
                    "mode": rec.get("mode") or blk["mode"],
                    "applied": bool(blk.get("applied")),
                    "points": rec.get("points"),
                    "n_blanks": len(rec.get("blanks", [])),
                    "blanks": rec.get("blanks", []),
                    "pages": place["pages"],
                    "shares_pages_with": place["shared_with"],
                    "source_pdf": pdf.name,
                    # 設問文はPDFに無い。持っていないことを正典に明示しておく。
                    "stem": "", "choices": {}, "answers": [], "accepted": [],
                    "n_required": 0,
                    "text_quality": "image-only",
                })
                continue

            # 1問1答（記号など）。設問文はスキャンから目視転記したものを使う。
            t = transcribed.get(no)
            if t is None:
                if transcribed:  # ファイルはあるのに この問だけ無い
                    errs.append(f"{where}: 転記が無い")
                continue
            answers = rec.get("answers", [])
            accepted = rec.get("accepted", answers)
            for e in check_transcription(t, exam.section_choices(section), accepted,
                                         n_pdf_pages):
                errs.append(f"{where}: {e}")
            if not field:
                errs.append(f"{where}: 分野が未割り当て")
            pages = [int(p) for p in t.get("pages") or []]
            out_questions.append({
                "id": f"{year}-{section}-{no:02d}",
                "year": year, "section": section, "no": no,
                "field": field,
                "mode": blk["mode"],
                "applied": bool(blk.get("applied")),
                "answers": answers,
                "accepted": accepted,
                "n_required": rec.get("n_required", 1),
                "note": rec.get("note"),
                "pages": pages,
                "regions": [],
                "has_figure": bool(t.get("has_figure", False)),
                "stem": str(t.get("stem") or ""),
                "choices": {str(k): str(v) for k, v in (t.get("choices") or {}).items()},
                "source_pdf": pdf.name,
                "text_quality": "transcribed",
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
    elif exam.question_layout == "circle":
        # 参照字形はコーパス全体から集める。ある年度では 「 」 が壊れフォントにしか
        # 入っておらず、そのPDF単体では参照が採れないため。kana 版面はフォントが
        # 壊れていないので、この復元そのものが要らない。
        question_pdfs = [exam.pdf_path(y, s) for y in exam.years for s in exam.sections]
        shared = reference_library(sorted(p for p in question_pdfs if p.exists()))
        print(f"  参照字形ライブラリ: {sorted(shared)}")

    fields_all = load_fields(exam)
    all_errs: list[str] = []
    total = 0

    for year in exam.years:
        rec, errs = (build_image(exam, year, pages_all, fields_all) if image_mode
                     else build(exam, year, shared, fields_all))
        all_errs += errs
        (exam.questions_dir / f"{year}.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        n = len(rec["questions"])
        total += n
        if image_mode and exam.unit == "blank":
            blanks = sum(q["n_blanks"] for q in rec["questions"])
            pgs = sum(len(q["pages"]) for q in rec["questions"])
            print(f"  {'OK ' if not errs else 'NG '}{year}: {n}問  空欄{blanks}  参照ページ{pgs}")
        elif image_mode:
            pgs = sum(len(q["pages"]) for q in rec["questions"])
            print(f"  {'OK ' if not errs else 'NG '}{year}: 転記済み{n}問  参照ページ{pgs}")
        else:
            figs = sum(1 for q in rec["questions"] if q["has_figure"])
            susp = sum(1 for q in rec["questions"] if q["text_quality"] != "clean")
            print(f"  {'OK ' if not errs else 'NG '}{year}: {n}問  図あり{figs}問  要確認{susp}問")
        for e in errs:
            print(f"       ! {e}", file=sys.stderr)

    print(f"  合計 {total} 問 -> {exam.rel(exam.questions_dir)}")
    return 1 if all_errs else 0
