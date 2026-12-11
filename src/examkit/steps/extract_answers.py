"""正答肢PDFから 正答 と 出題構成 を抽出して canon/answers/, canon/structure/ に書く。

正答の公表のされ方は試験によって違うので、exam.yaml の `format.answers` で選ぶ。
**試験名では分岐しない。** 同じ形式の試験が増えたらそのまま使い回せる。

    choices  選択肢番号 (1..4) の一覧が表で公表される  … 下の「選択肢番号の形式」
    table    空欄ごとに 番号・解答・配点 の表で公表される … 下の「解答表の形式」
    symbols  「問番号｜正解」の2列表で公表される。正答は記号（ア〜）        … 下の「正答記号の形式」
    columns  複数科目が1枚の表に横並びで公表される。問は小問 (a)(b) を持つ  … 下の「科目横並びの形式」

以下は choices の形式についての注意。

正答肢PDFは「表」なので、フラットなテキスト抽出をすると
  問題番号行 (1 2 3 ... 22) と 解答行 (2 3 4 ... 3) が区切りなく連結され、
桁の切り出しが一意に定まらない。そのため **x座標で列を突き合わせる**。

四肢択二の区分は正答が **2行に積まれて** 表示される。
  問題番号  22 23 24 25 26 27 28 29
  解答       1  2  3  1  1  3  2  1
  解答       2  4  4  4  2  4  3  3
  -> No.22 = [1,2], No.23 = [2,4], ...

正答肢PDFがテキスト層を持たない年度 (exam.yaml の `scanned_answer_years`) は
`manual/answers.yaml` の目視転記を使う。`--render` でページ画像を書き出せる。
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import pymupdf
import yaml

from ..config import answer_key
from ..pdf import anscols, anslist, anstable

ROW_TOL = 4.0   # 同一行とみなす y 差
COL_TOL = 6.0   # 同一列とみなす x 差


# --------------------------------------------------------------------------- 手入力

def load_manual(exam) -> dict[str, dict]:
    path = exam.manual_dir / "answers.yaml"
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = {}
    for year, rec in (data.get("years") or {}).items():
        out[year] = {
            **{sec: {int(k): list(v) for k, v in d.items()}
               for sec, d in rec["answers"].items()},
            "structure": rec["structure"],
        }
    return out


def load_corrections(exam) -> dict[tuple[str, str, int], dict]:
    """正答肢PDFに同梱された公式訂正。

    `answers` は発表された正答のまま残し、`accepted` に
    「実際に正解として採点される選択肢」を持たせる。
    """
    path = exam.manual_dir / "corrections.yaml"
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {(c["year"], c["section"], int(c["no"])): c
            for c in (data.get("corrections") or [])}


# --------------------------------------------------------------------------- rows

def rows_of(page: pymupdf.Page) -> list[tuple[float, list[tuple[float, str]]]]:
    """ページの語を y でグループ化し、(y, [(x_center, text), ...]) の昇順リストにする。"""
    buckets: dict[float, list[tuple[float, str]]] = defaultdict(list)
    for x0, y0, x1, _y1, text, *_ in page.get_text("words"):
        text = text.strip()
        if not text:
            continue
        key = next((k for k in buckets if abs(k - y0) <= ROW_TOL), round(y0, 1))
        buckets[key].append(((x0 + x1) / 2, text))
    return [(y, sorted(cells)) for y, cells in sorted(buckets.items())]


def numeric_cells(cells: list[tuple[float, str]]) -> list[tuple[float, int]]:
    out = []
    for x, t in cells:
        t = unicodedata.normalize("NFKC", t)
        if re.fullmatch(r"\d{1,2}", t):
            out.append((x, int(t)))
    return out


def is_header(nums: list[tuple[float, int]]) -> bool:
    """問題番号の行か? 5個以上の連番昇順なら header とみなす。"""
    if len(nums) < 5:
        return False
    vals = [v for _, v in nums]
    return all(b == a + 1 for a, b in zip(vals, vals[1:]))


# --------------------------------------------------------------------------- parse

def unique_pages(doc: pymupdf.Document) -> list[pymupdf.Page]:
    """内容が同一のページを落とす (同じ表を何ページも繰り返す年度がある)。"""
    seen: set[str] = set()
    out = []
    for page in doc:
        digest = hashlib.sha256(page.get_text().encode("utf-8")).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        out.append(page)
    return out


def ordered_rows(doc: pymupdf.Document) -> list[tuple[int, float, list[tuple[float, str]]]]:
    """(page, y, cells) を必ず版面順に並べる。

    PDF の内部テキスト順は信用できない — 問題Bの注意事項が問題Aより
    先に格納されている年度がある。必ず座標で並べ直すこと。
    """
    rows = []
    for pno, page in enumerate(unique_pages(doc)):
        for y, cells in rows_of(page):
            rows.append((pno, y, cells))
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


def parse_answers(doc: pymupdf.Document, names: list[str]) -> dict[str, dict[int, list[int]]]:
    """{'A': {1: [2], ...}, 'B': {22: [1,2], ...}} を返す。"""
    rows = ordered_rows(doc)
    headers = [(i, numeric_cells(c)) for i, (_p, _y, c) in enumerate(rows)
               if is_header(numeric_cells(c))]

    sections: dict[str, dict[int, list[int]]] = {n: {} for n in names}
    si = 0
    seen_first = False

    for h, (idx, nums) in enumerate(headers):
        # 番号が 1 に戻ったら冊子が変わる (問題A -> 問題B ...)。最後の区分は越えない。
        if nums[0][1] == 1:
            if seen_first and si < len(names) - 1:
                si += 1
            seen_first = True
        section = names[si]

        end = headers[h + 1][0] if h + 1 < len(headers) else len(rows)

        # この header と次の header の間にある解答行を全部拾う。
        # 四肢択二は解答が2行に積まれており、その間に「解答」ラベル行が挟まるので
        # 「非数字の行が来たら打ち切る」という作りにしてはいけない。
        answer_rows: list[list[tuple[float, int]]] = []
        for k in range(idx + 1, end):
            nums2 = numeric_cells(rows[k][2])
            if not nums2 or len(nums2) != len(nums):
                continue
            if all(1 <= v <= 4 for _x, v in nums2):
                answer_rows.append(nums2)

        # x 座標で 問題番号 と 解答 を突き合わせる (位置ずれに強い)
        for x_q, qno in nums:
            picked: list[int] = []
            for row in answer_rows:
                match = min(row, key=lambda c: abs(c[0] - x_q))
                if abs(match[0] - x_q) <= COL_TOL:
                    picked.append(match[1])
            if picked:
                sections[section][qno] = picked

    return sections


NOTE_RE = re.compile(
    r"問題番号No\.(\d+)\s*(?:から|～|〜|~)\s*No\.(\d+)"
    r"(?:までの(\d+)問題)?"
    r"(?:のうち(?:から)?(\d+)問(?:題)?を?選択|のうち(\d+)問を解答)?"
)


def parse_structure(doc: pymupdf.Document, applied_name: str, names: list[str]) -> dict[str, list[dict]]:
    """注意事項の文から 必須/選択 の区分を読む。

    ここも版面順 (座標順) で読むこと。PDF の内部テキスト順では
    問題B の注意事項が問題A より先に来る年度がある。
    全角数字が混じる年度 (`No.1０からNo.2１`) があるため NFKC 正規化する。
    """
    blocks: dict[str, list[dict]] = {n: [] for n in names}
    si = 0
    seen_first = False

    for _pno, _y, cells in ordered_rows(doc):
        line = unicodedata.normalize("NFKC", "".join(t for _x, t in cells)).strip()
        m = NOTE_RE.search(line)
        if not m:
            continue
        lo, hi = int(m.group(1)), int(m.group(2))
        choose = m.group(4) or m.group(5)
        if lo == 1:
            if seen_first and si < len(names) - 1:
                si += 1
            seen_first = True
        blocks[names[si]].append({
            "range": [lo, hi],
            "total": hi - lo + 1,
            "mode": "選択" if choose else "必須",
            "answer_count": int(choose) if choose else hi - lo + 1,
            "applied": applied_name in line,
        })
    return blocks


# --------------------------------------------------------------------------- io

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_year_choices(exam, year: str, manual: dict, corrections: dict) -> dict:
    pdf = exam.pdf_path(year, "answers")
    gate = exam.cfg["scoring"]["gates"][0]["name"] if exam.cfg["scoring"].get("gates") else ""

    if year in manual:
        man = manual[year]
        answers = man
        structure = man["structure"]
        kind, method = "scanned-visual", "dual-independent-read"
    else:
        doc = pymupdf.open(pdf)
        answers = parse_answers(doc, list(exam.sections))
        structure = parse_structure(doc, gate, list(exam.sections))
        doc.close()
        kind, method = "pdf-text", "coordinate-aligned-table"

    # n_required を structure から決める（足切り区分＝複数選択）
    def required_for(section: str, qno: int) -> int:
        for blk in structure.get(section, []):
            lo, hi = blk["range"]
            if lo <= qno <= hi and blk["applied"]:
                return 2
        return 1

    out_sections: dict[str, dict[str, dict]] = {}
    for sec in exam.sections:
        entries = {}
        for q, a in sorted(answers[sec].items()):
            entry = {"answers": sorted(a), "n_required": required_for(sec, q)}
            fix = corrections.get((year, sec, q))
            if fix:
                entry["accepted"] = sorted(fix["accepted"])
                entry["note"] = fix["note"]
            entries[str(q)] = entry
        out_sections[sec] = entries

    return {
        "year": year,
        "source": {"kind": kind, "pdf": pdf.name, "sha256": sha256(pdf)},
        "verification": {"method": method, "human_confirmed": False},
        "structure": structure,
        "sections": out_sections,
    }


def validate_choices(exam, rec: dict) -> list[str]:
    """壊れていたら理由を返す。空リストなら OK。"""
    errs: list[str] = []
    year = rec["year"]

    for sec in exam.sections:
        data = rec["sections"][sec]
        want = exam.section_count(sec)
        if len(data) != want:
            errs.append(f"{year} {exam.section_label(sec)} の件数が {len(data)} (期待 {want})")
        nums = sorted(int(k) for k in data)
        if nums and nums != list(range(1, len(nums) + 1)):
            errs.append(f"{year} {exam.section_label(sec)} の問題番号が連番でない")
        for k, v in data.items():
            ans, need = v["answers"], v["n_required"]
            if not all(1 <= a <= 4 for a in ans):
                errs.append(f"{year} {sec}-{k} 正答が1..4の外: {ans}")
            if len(ans) != need:
                errs.append(f"{year} {sec}-{k} 正答数 {len(ans)} != 必要数 {need}")
            if len(set(ans)) != len(ans):
                errs.append(f"{year} {sec}-{k} 正答が重複: {ans}")
            acc = v.get("accepted")
            if acc is not None and not set(ans) <= set(acc):
                errs.append(f"{year} {sec}-{k} accepted が answers を包含していない")

    total = sum(b["answer_count"] for sec in exam.sections
                for b in rec["structure"].get(sec, []))
    if total != exam.answers_total:
        errs.append(f"{year} 解答数の合計が {total} (期待 {exam.answers_total})")
    return errs


# --------------------------------------------------------------------------- 解答表の形式
# 空欄（小問）ごとに 番号・解答・配点 が公表される試験。表の読み方は pdf/anstable.py。
# 読み取りの正しさは «配点の合計が公表の配点計と一致するか» で検算できる。

def structure_table(exam, sec: str, blocks: list[dict]) -> list[dict]:
    """必須／選択の区分を、標準解答表の見出し（必須・選択）から組み立てる。

    満点は «実際に解答する問題» のぶんだけ効く。
      必須 … その区分の配点をそのまま足す（問題ごとに配点が違う課目がある）
      選択 … n問中k問を選ぶので「1問あたりの配点 × k」。
             選択問題どうしで配点が違うと満点が確定しないので、その場合は
             points を None にして検証で落とす。
    """
    out: list[dict] = []
    for b in blocks:
        mode = b["mode"] or "必須"
        if out and out[-1]["mode"] == mode and out[-1]["range"][1] == b["no"] - 1:
            blk = out[-1]
            blk["range"][1] = b["no"]
            blk["total"] += 1
            blk["sum_points"] += b["total"]
            blk["question_points"].append(b["total"])
        else:
            out.append({"range": [b["no"], b["no"]], "total": 1, "mode": mode,
                        "sum_points": b["total"], "question_points": [b["total"]],
                        "applied": False})

    choose = exam.section_choose(sec)
    for blk in out:
        picks = blk["total"]
        if choose and blk["range"] == list(choose["range"]):
            picks = int(choose["count"])
        blk["answer_count"] = picks
        if picks == blk["total"]:
            blk["points"] = blk["sum_points"]
        else:
            uniq = set(blk["question_points"])
            blk["points"] = uniq.pop() * picks if len(uniq) == 1 else None
        del blk["sum_points"]
    return out


def load_manual_table(exam) -> dict[str, dict]:
    """`manual/answers.yaml` の目視転記（`answers: table` 用）。年度 -> 区分 -> 問 -> 記録。

    表を座標で読めない版面（解答PDFが年度ごとに違う形）の年度だけをここに書く。書いた年度は
    PDFを読まずこの転記から正答表を組み、以降は読み取った年度と同じ検算（配点計・満点・
    解答の書き方）に通す。1問は `{points: 配点計, each: 空欄あたりの配点, answers: [解答, …]}`。
    """
    path = exam.manual_dir / "answers.yaml"
    data = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}
    return data.get("years") or {}


def blocks_from_manual(exam, sec: str, rec: dict) -> list[dict]:
    """転記を anstable.read と同じ形のブロックにする。必須／選択は exam.yaml の choose で決める。"""
    choose = exam.section_choose(sec)
    lo, hi = choose["range"] if choose else (0, -1)
    return [{"no": int(no), "mode": "選択" if lo <= int(no) <= hi else "必須",
             "total": q["points"],
             "blanks": [{"no": str(i), "group": "", "answer": a, "points": q["each"], "remark": ""}
                        for i, a in enumerate(q["answers"], 1)]}
            for no, q in sorted(rec.items(), key=lambda kv: int(kv[0]))]


def build_year_table(exam, year: str, manual: dict | None = None) -> dict:
    cfg = exam.format.get("answer_table", {})   # 全年度を転記する試験には要らない
    sections: dict[str, dict] = {}
    structure: dict[str, list[dict]] = {}
    source: dict[str, dict] = {}
    by_hand = (manual or {}).get(year)

    for sec in exam.sections:
        pdf = exam.pdf_path(year, exam.answers_kind(sec))
        blocks = (blocks_from_manual(exam, sec, by_hand[sec]) if by_hand
                  else anstable.read(pdf, cfg))
        source[sec] = {"pdf": pdf.name, "sha256": sha256(pdf)}
        structure[sec] = structure_table(exam, sec, blocks)
        sections[sec] = {
            str(b["no"]): {"mode": b["mode"] or "必須", "points": b["total"],
                           "blanks": b["blanks"]}
            for b in blocks
        }

    return {
        "year": year,
        "source": {"kind": "pdf-text", **{k: v for k, v in source.items()}},
        "verification": {"method": "manual-transcription" if by_hand else "coordinate-aligned-table",
                         "cross_check": "配点の合計と公表の配点計の一致",
                         "human_confirmed": False},
        "structure": structure,
        "sections": sections,
    }


def validate_table(exam, rec: dict) -> list[str]:
    errs: list[str] = []
    year = rec["year"]
    kinds = [(k["name"], re.compile(k["pattern"])) for k in exam.answer_kinds]

    for sec in exam.sections:
        data = rec["sections"][sec]
        label = exam.section_label(sec)
        want = exam.section_count(sec)
        if len(data) != want:
            errs.append(f"{year} {label} の問題数が {len(data)} (期待 {want})")
        nums = sorted(int(k) for k in data)
        if nums and nums != list(range(nums[0], nums[0] + len(nums))):
            errs.append(f"{year} {label} の問題番号が連番でない: {nums}")

        for q, v in sorted(data.items(), key=lambda kv: int(kv[0])):
            blanks = v["blanks"]
            if not blanks:
                errs.append(f"{year} {label} 問題{q} の空欄が0件")
                continue
            # 配点の合計が公表の配点計と合うか（読み取りの検算）
            total = sum(b["points"] or 0 for b in blanks)
            if v["points"] is None:
                errs.append(f"{year} {label} 問題{q} の配点計が読めていない")
            elif total != v["points"]:
                errs.append(f"{year} {label} 問題{q} 配点の合計 {total} "
                            f"!= 配点計 {v['points']}")
            # 空欄番号は 1 から通し（数値解答の記号 A.. は別立て）
            seq = [b["no"] for b in blanks if b["no"].isdigit()]
            if [int(x) for x in seq] != list(range(1, len(seq) + 1)):
                errs.append(f"{year} {label} 問題{q} 空欄番号が連番でない: {seq}")
            for b in blanks:
                if b["points"] is None:
                    errs.append(f"{year} {label} 問題{q} 空欄{b['no']} に配点が無い")
                if not b["answer"]:
                    errs.append(f"{year} {label} 問題{q} 空欄{b['no']} の解答が空")
                elif kinds and not any(rx.match(b["answer"]) for _n, rx in kinds):
                    errs.append(f"{year} {label} 問題{q} 空欄{b['no']} "
                                f"解答の書き方が想定外: {b['answer']!r}")

        blocks = rec["structure"][sec]
        if any(blk["points"] is None for blk in blocks):
            errs.append(f"{year} {label} 選択問題の配点が揃っておらず満点が決まらない")
        else:
            got = sum(blk["points"] for blk in blocks)
            want_pts = exam.section_points(sec)
            if want_pts and got != want_pts:
                errs.append(f"{year} {label} の満点が {got} (期待 {want_pts})")
    return errs


# --------------------------------------------------------------------------- 正答記号の形式
# 正答が「問番号｜正解」の2列表で公表され、正答は選択肢番号でなく記号（ア〜）の試験。
# 表の読み方は pdf/anslist.py。

def build_year_symbols(exam, year: str) -> dict:
    """「問番号｜正解」で公表される試験。正答は記号で、配点は公表されない。

    読み取りの検算は «配点計との一致» が使えないので、
      - 表紙に書かれた «公開問題数» と、読めた問数の一致
      - 表紙に書かれた «実際の出題数» と exam.yaml の exam_count の一致
    で行う。«正答の記号が選択肢の中に実在するか» は正典を組むときに見る。
    """
    fmt = exam.format
    sections: dict[str, dict] = {}
    pdf_names: dict[str, str] = {}
    sha256s: dict[str, str] = {}
    cover_names: dict[str, str] = {}
    structure: dict[str, list[dict]] = {}

    for sec in exam.sections:
        ans_pdf = exam.pdf_path(year, exam.answers_kind(sec))
        qs_pdf = exam.pdf_path(year, sec)
        answers = anslist.read(ans_pdf, fmt["answer_list"])
        # sections.<sec>.range: 1冊子に複数区分（ITパスポートの分野、SG の科目A/B）が載る試験で、
        # 区分ごとの問番号の範囲。無ければ解答表のすべてがその区分。
        sec_range = exam.sections[sec].get("range")
        if sec_range:
            answers = {n: a for n, a in answers.items() if sec_range[0] <= n <= sec_range[1]}
        # 問題冊子がスキャン画像の試験は表紙を読めない。format.cover を省くと、
        # 範囲は sections.<sec>.count、選択方式は必須、公開問題数は count とみなす。
        if fmt.get("cover"):
            cover = anslist.read_cover(qs_pdf, fmt["cover"])
            if sec_range:   # 表紙は冊子全体の数。区分の数は exam.yaml が持つ
                cover.update(published=exam.section_count(sec),
                             exam_count=exam.section_exam_count(sec) or exam.section_count(sec))
        else:
            cover = {"range": [1, exam.section_count(sec)], "mode": "必須",
                     "exam_count": exam.section_exam_count(sec) or exam.section_count(sec),
                     "published": exam.section_count(sec)}

        pdf_names[sec] = ans_pdf.name
        sha256s[sec] = sha256(ans_pdf)
        cover_names[sec] = qs_pdf.name
        sections[sec] = {str(no): {"answers": [ans], "n_required": 1}
                         for no, ans in sorted(answers.items())}

        lo, hi = sec_range or cover["range"] or [1, len(sections[sec])]
        # published / exam_count は range から導ける total とは別に表紙の文面から
        # 独立に読んだ数値。読み取りが崩れたときに両者が食い違うことで気づける。
        structure[sec] = [{
            "range": [lo, hi], "total": hi - lo + 1,
            "mode": cover["mode"] or "必須",
            "answer_count": len(sections[sec]),
            "applied": False,
            "published": cover["published"],
            "exam_count": cover["exam_count"],
        }]

    return {
        "year": year,
        "source": {"kind": "pdf-text", "pdf": pdf_names, "sha256": sha256s, "cover": cover_names},
        "verification": {"method": "coordinate-aligned-pairs",
                         "cross_check": "表紙の公開問題数・出題数との一致",
                         "human_confirmed": False},
        "structure": structure,
        "sections": sections,
    }


def validate_symbols(exam, rec: dict) -> list[str]:
    errs: list[str] = []
    year = rec["year"]
    kinds = [re.compile(k["pattern"]) for k in exam.answer_kinds]

    for sec in exam.sections:
        label = exam.section_label(sec)
        data = rec["sections"][sec]
        want = exam.section_count(sec)
        if len(data) != want:
            errs.append(f"{year} {label} の件数が {len(data)} (期待 {want})")
        nums = sorted(int(k) for k in data)
        lo = (exam.sections[sec].get("range") or [1])[0]
        if nums and nums != list(range(lo, lo + len(nums))):
            errs.append(f"{year} {label} の問題番号が連番でない")
        for k, v in data.items():
            for a in v["answers"]:
                if kinds and not any(rx.match(a) for rx in kinds):
                    errs.append(f"{year} {sec}-{k} 正答の書き方が想定外: {a!r}")

        blk = rec["structure"][sec][0] if rec["structure"].get(sec) else {}
        # 表紙の公開問題数・出題数は、表紙の文面を読む設定 (cover.published) があるときだけ検算できる
        if (exam.format.get("cover") or {}).get("published"):
            if blk.get("published") != want:
                errs.append(f"{year} {label} 表紙の公開問題数が {blk.get('published')} "
                            f"(期待 {want})")
            if blk.get("exam_count") != exam.section_exam_count(sec):
                errs.append(f"{year} {label} 表紙の出題数が {blk.get('exam_count')} "
                            f"(期待 {exam.section_exam_count(sec)})")
        if blk.get("mode") and blk["mode"] != "必須":
            errs.append(f"{year} {label} 選択方式が「{blk['mode']}」で未対応"
                        "（必須以外は出題構成の読み方が決まっていない）")

    total = sum(b["answer_count"] for sec in exam.sections for b in rec["structure"].get(sec, []))
    if total != exam.answers_total:
        errs.append(f"{year} 解答数の合計が {total} (期待 {exam.answers_total})")
    return errs


# --------------------------------------------------------------------------- 科目横並びの形式
# 1枚のPDFに全科目の 問｜解答｜配点 が横に並ぶ試験。読み方は pdf/anscols.py。
# 問は小問 (a)(b) を持つことがあり、**解答の単位は小問**。キーは「15a」のように
# 問番号＋小問の記号（小問の無い問は「1」）。

def structure_columns(exam, sec: str, items: list[dict]) -> list[dict]:
    """問ごとの必須／選択を、exam.yaml の sections.<sec>.choose から決めて区分にまとめる。

    選択問題は «range の問からcount問を選ぶ» ので、解答数は 1問あたりの小問数 × count。
    配点は公表されない年度（points が None）は区分の points も None にする。
    """
    choose = exam.section_choose(sec)
    lo_c, hi_c = choose["range"] if choose else (0, -1)
    per_no: dict[int, list[dict]] = {}
    for it in items:
        per_no.setdefault(it["no"], []).append(it)

    out: list[dict] = []
    for no, its in sorted(per_no.items()):
        mode = "選択" if lo_c <= no <= hi_c else "必須"
        pts = [i["points"] for i in its]
        total_pts = None if None in pts else sum(pts)
        if out and out[-1]["mode"] == mode:
            blk = out[-1]
            blk["range"][1] = no
            blk["total"] += len(its)
            blk["_problems"] += 1
            blk["_pts"] = None if None in (blk["_pts"], total_pts) else blk["_pts"] + total_pts
            blk["_per"].append(len(its))
        else:
            out.append({"range": [no, no], "total": len(its), "mode": mode, "applied": False,
                        "_problems": 1, "_pts": total_pts, "_per": [len(its)]})
    for blk in out:
        n, per = blk.pop("_problems"), blk.pop("_per")
        pts = blk.pop("_pts")
        picks = int(choose["count"]) if blk["mode"] == "選択" else n
        if blk["mode"] == "必須":     # 必須は全小問に解答する
            blk["answer_count"], blk["points"] = blk["total"], pts
        elif len(set(per)) != 1:      # 選択は問ごとの小問数・配点が揃わないと満点が決まらない
            blk["answer_count"], blk["points"] = None, None   # 検証で落とす
        else:
            blk["answer_count"] = per[0] * picks
            blk["points"] = None if pts is None else pts * picks // n
    return out


def build_year_columns(exam, year: str) -> dict:
    cfg = exam.format["answer_columns"]
    pdf = exam.pdf_path(year, exam.answers_kind(next(iter(exam.sections))))
    headers = {re.sub(r"\s+", "", sec["answer_header"]): key for key, sec in exam.sections.items()}
    read, notes = anscols.read(pdf, cfg, headers)

    sections: dict[str, dict] = {}
    structure: dict[str, list[dict]] = {}
    for sec in exam.sections:
        sections[sec] = {}
        for it in read[sec]:
            k = answer_key(it["no"], it["sub"])
            if k in sections[sec]:
                raise ValueError(f"{pdf.name}: {sec} {k} が二度読めた")
            e = {"answers": [int(it["answer"])], "n_required": 1}
            if it["points"] is not None:
                e["points"] = it["points"]
            sections[sec][k] = e
        structure[sec] = structure_columns(exam, sec, read[sec])

    return {
        "year": year,
        "source": {"kind": "pdf-text", "pdf": pdf.name, "sha256": sha256(pdf)},
        "verification": {"method": "coordinate-aligned-columns",
                         "cross_check": "科目ごとの解答数・配点計（公表される年度のみ）",
                         "notes": notes, "human_confirmed": False},
        "structure": structure,
        "sections": sections,
    }


def validate_columns(exam, rec: dict) -> list[str]:
    errs: list[str] = []
    year = rec["year"]
    for sec in exam.sections:
        label = exam.section_label(sec)
        data = rec["sections"][sec]
        if len(data) != exam.section_count(sec):
            errs.append(f"{year} {label} の解答数が {len(data)} (期待 {exam.section_count(sec)})")
        nos = sorted({int(re.match(r"\d+", k).group()) for k in data})
        if nos != list(range(1, len(nos) + 1)):
            errs.append(f"{year} {label} の問題番号が連番でない: {nos}")
        for k, v in data.items():
            a = v["answers"][0]
            if not 1 <= a <= exam.section_choices(sec):
                errs.append(f"{year} {label} {k} 正答が範囲外: {a}")
        blocks = rec["structure"][sec]
        if any(b["answer_count"] is None for b in blocks):
            errs.append(f"{year} {label} 選択問題の小問数が揃っておらず解答数が決まらない")
            continue
        pts = [b["points"] for b in blocks]
        if None not in pts and exam.section_points(sec) and sum(pts) != exam.section_points(sec):
            errs.append(f"{year} {label} の満点が {sum(pts)} (期待 {exam.section_points(sec)})")
    total = sum(b["answer_count"] or 0 for sec in exam.sections for b in rec["structure"][sec])
    if total != exam.answers_total:
        errs.append(f"{year} 解答数の合計が {total} (期待 {exam.answers_total})")
    return errs


# --------------------------------------------------------------------------- 実行

def render_scanned(exam, year: str) -> None:
    """テキスト層が無い年度のページ画像を書き出す（目視転記用）。"""
    out = exam.cache_dir / "kaitou" / year
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(exam.pdf_path(year, "answers"))
    for pno, page in enumerate(doc):
        for dpi in (200, 400):
            page.get_pixmap(dpi=dpi).save(out / f"p{pno}_{dpi}dpi.png")
    doc.close()
    print(f"  {year}: {exam.rel(out)} にページ画像を書き出した (目視転記用)")


def summarize(exam, rec: dict) -> str:
    counts = " ".join(f"{exam.section_label(s)}={len(rec['sections'][s])}問"
                      for s in exam.sections)
    if exam.answers_mode == "table":
        n = sum(len(v["blanks"]) for sec in exam.sections
                for v in rec["sections"][sec].values())
        return f"{counts} 空欄={n}"
    if exam.answers_mode == "symbols":
        return f"{counts} 記号解答"
    if exam.answers_mode == "columns":
        n = sum(b["answer_count"] or 0 for s in exam.sections for b in rec["structure"][s])
        return " ".join(f"{exam.section_label(s)}={len(rec['sections'][s])}項" for s in exam.sections) \
            + f" 解答={n}"
    applied = sum(1 for sec in exam.sections
                  for v in rec["sections"][sec].values() if v["n_required"] > 1)
    return f"{counts} 複数選択={applied}問"


def main(exam, render: list[str] | None = None) -> int:
    exam.answers_dir.mkdir(parents=True, exist_ok=True)
    exam.structure_dir.mkdir(parents=True, exist_ok=True)

    if render is not None:
        for y in (render or exam.scanned_answer_years):
            render_scanned(exam, y)
        return 0

    # 正答の公表形式が3つ並ぶ。試験名では選ばず exam.yaml の宣言だけで選ぶ。
    mode = exam.answers_mode
    manual = load_manual(exam) if mode == "choices" else {}
    manual_table = load_manual_table(exam) if mode == "table" else {}
    corrections = load_corrections(exam) if mode == "choices" else {}
    builders = {
        "choices": lambda y: build_year_choices(exam, y, manual, corrections),
        "table": lambda y: build_year_table(exam, y, manual_table),
        "symbols": lambda y: build_year_symbols(exam, y),
        "columns": lambda y: build_year_columns(exam, y),
    }
    validators = {
        "choices": validate_choices,
        "table": validate_table,
        "symbols": validate_symbols,
        "columns": validate_columns,
    }
    all_errs: list[str] = []

    for year in exam.years:
        rec = builders[mode](year)
        errs = validators[mode](exam, rec)
        all_errs += errs

        (exam.answers_dir / f"{year}.yaml").write_text(
            yaml.safe_dump(rec, allow_unicode=True, sort_keys=False), encoding="utf-8")
        (exam.structure_dir / f"{year}.json").write_text(
            json.dumps(rec["structure"], ensure_ascii=False, indent=2), encoding="utf-8")

        print(f"  {'OK ' if not errs else 'NG '}{year}: {summarize(exam, rec)}")
        for e in errs:
            print(f"       ! {e}", file=sys.stderr)

    return 1 if all_errs else 0
