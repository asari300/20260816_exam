#!/usr/bin/env python3
"""正答肢PDFから 正答 と 出題構成 を抽出して doc/data/answers/, doc/data/structure/ に書く。

正答肢PDFは「表」なので、フラットなテキスト抽出をすると
  問題番号行 (1 2 3 ... 22) と 解答行 (2 3 4 ... 3) が区切りなく連結され、
桁の切り出しが一意に定まらない。そのため **x座標で列を突き合わせる**。

施工管理法(応用能力)は四肢択二で、正答が **2行に積まれて** 表示される。
  問題番号  22 23 24 25 26 27 28 29
  解答       1  2  3  1  1  3  2  1
  解答       2  4  4  4  2  4  3  3
  -> No.22 = [1,2], No.23 = [2,4], ...

R3 の正答肢はテキスト層を持たないスキャン画像なので、ここでは扱わず
`--render R3` でページ画像を書き出し、目視で転記する。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import pymupdf
import yaml

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "doc" / "pdf" / "pipes"
ANS_DIR = ROOT / "doc" / "data" / "answers"
STR_DIR = ROOT / "doc" / "data" / "structure"
BUILD = ROOT / "build" / "kaitou"

TEXT_YEARS = ["R4", "R5", "R6", "R7"]
SCAN_YEARS = ["R3"]

# --------------------------------------------------------------------------- 手入力
# R3 の正答肢PDFはテキスト層を持たないスキャン画像 (2480x3508 JPEG) なので、
# 600dpi で切り出した表画像を **2回独立に読んで** 転記した。両回で完全一致。
#   pass1: ページ全体 (200dpi)
#   pass2: 問題A/問題B の表を個別に切り出し (600dpi)
# 転記後も TEXT_YEARS と同じ検証 (件数44/29・値域1..4・応用能力は2つ・解答合計60) を通す。
MANUAL: dict[str, dict] = {
    "R3": {
        "A": {
            **{i + 1: [v] for i, v in enumerate(
                [1, 2, 2, 1, 1, 2, 4, 2, 3, 4, 4, 2, 1, 4, 4, 3, 4, 4, 1, 4, 2, 3])},
            **{i + 23: [v] for i, v in enumerate(
                [3, 4, 4, 2, 3, 2, 3, 1, 1, 2, 2, 3, 1, 3, 1, 2, 1, 1, 3, 3, 4, 3])},
        },
        "B": {
            **{i + 1: [v] for i, v in enumerate(
                [1, 2, 4, 3, 4, 1, 3, 1, 2, 4, 4, 2, 3, 2, 1, 4, 1, 2, 4, 2, 3, 3])},
            # 施工管理法(応用能力) 7問・四肢択二。表では解答が2行に積まれている。
            23: [1, 3], 24: [3, 4], 25: [2, 4], 26: [1, 2],
            27: [1, 4], 28: [1, 3], 29: [2, 3],
        },
        "structure": {
            "A": [
                {"range": [1, 14], "total": 14, "mode": "必須", "answer_count": 14, "applied": False},
                {"range": [15, 37], "total": 23, "mode": "選択", "answer_count": 12, "applied": False},
                {"range": [38, 44], "total": 7, "mode": "必須", "answer_count": 7, "applied": False},
            ],
            "B": [
                {"range": [1, 10], "total": 10, "mode": "必須", "answer_count": 10, "applied": False},
                {"range": [11, 22], "total": 12, "mode": "選択", "answer_count": 10, "applied": False},
                {"range": [23, 29], "total": 7, "mode": "必須", "answer_count": 7, "applied": True},
            ],
        },
    },
}

ROW_TOL = 4.0   # 同一行とみなす y 差
COL_TOL = 6.0   # 同一列とみなす x 差


# --------------------------------------------------------------------------- 公式訂正
# 正答肢PDFに同梱された訂正告知。`answers` は発表された正答のまま残し、
# `accepted` に「実際に正解として採点される選択肢」を持たせる。
# 再解答検証 (手順4) はこの `accepted` と突き合わせること。
CORRECTIONS: dict[tuple[str, str, int], dict] = {
    ("R7", "B", 10): {
        "accepted": [3, 4],
        "note": "公式訂正: (3)を正答として発表したが(4)も正答であり、"
                "(3)(4)のいずれも正解として採点する。",
    },
}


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
    """内容が同一のページを落とす (R5 は同じ表を3ページ繰り返している)。"""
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

    PDF の内部テキスト順は信用できない — R4 では問題Bの注意事項が問題Aより
    先に格納されている。必ず座標で並べ直すこと。
    """
    rows = []
    for pno, page in enumerate(unique_pages(doc)):
        for y, cells in rows_of(page):
            rows.append((pno, y, cells))
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


def parse_answers(doc: pymupdf.Document) -> dict[str, dict[int, list[int]]]:
    """{'A': {1: [2], ...}, 'B': {22: [1,2], ...}} を返す。"""
    rows = ordered_rows(doc)
    headers = [(i, numeric_cells(c)) for i, (_p, _y, c) in enumerate(rows)
               if is_header(numeric_cells(c))]

    sections: dict[str, dict[int, list[int]]] = {"A": {}, "B": {}}
    section = "A"
    seen_first = False

    for h, (idx, nums) in enumerate(headers):
        # 番号が 1 に戻ったら冊子が変わる (問題A -> 問題B)。戻るのは一度だけ。
        if nums[0][1] == 1:
            if seen_first and section == "A":
                section = "B"
            seen_first = True

        end = headers[h + 1][0] if h + 1 < len(headers) else len(rows)

        # この header と次の header の間にある解答行を全部拾う。
        # 応用能力は解答が2行に積まれており、その間に「解答」ラベル行が挟まるので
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


def parse_structure(doc: pymupdf.Document) -> dict[str, list[dict]]:
    """注意事項の文から 必須/選択 の区分を読む。

    ここも版面順 (座標順) で読むこと。PDF の内部テキスト順では
    問題B の注意事項が問題A より先に来る年度がある。
    全角数字が混じる年度 (R6 の `No.1０からNo.2１`) があるため NFKC 正規化する。
    """
    blocks: dict[str, list[dict]] = {"A": [], "B": []}
    section = "A"
    seen_first = False

    for _pno, _y, cells in ordered_rows(doc):
        line = unicodedata.normalize("NFKC", "".join(t for _x, t in cells)).strip()
        m = NOTE_RE.search(line)
        if not m:
            continue
        lo, hi = int(m.group(1)), int(m.group(2))
        choose = m.group(4) or m.group(5)
        if lo == 1:
            if seen_first and section == "A":
                section = "B"
            seen_first = True
        entry = {
            "range": [lo, hi],
            "total": hi - lo + 1,
            "mode": "選択" if choose else "必須",
            "answer_count": int(choose) if choose else hi - lo + 1,
            "applied": "応用能力" in line,
        }
        blocks[section].append(entry)
    return blocks


# --------------------------------------------------------------------------- io

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_year(year: str) -> dict:
    pdf = PDF_DIR / f"{year}_1kan_01_kaitou.pdf"

    if year in MANUAL:
        man = MANUAL[year]
        answers = {"A": man["A"], "B": man["B"]}
        structure = man["structure"]
        kind, method = "scanned-visual", "dual-independent-read"
    else:
        doc = pymupdf.open(pdf)
        answers = parse_answers(doc)
        structure = parse_structure(doc)
        doc.close()
        kind, method = "pdf-text", "coordinate-aligned-table"

    # n_required を structure から決める
    def required_for(section: str, qno: int) -> int:
        for blk in structure.get(section, []):
            lo, hi = blk["range"]
            if lo <= qno <= hi and blk["applied"]:
                return 2
        return 1

    out_sections: dict[str, dict[str, dict]] = {}
    for sec in ("A", "B"):
        entries = {}
        for q, a in sorted(answers[sec].items()):
            entry = {"answers": sorted(a), "n_required": required_for(sec, q)}
            fix = CORRECTIONS.get((year, sec, q))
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


def validate(rec: dict) -> list[str]:
    """壊れていたら理由を返す。空リストなら OK。"""
    errs: list[str] = []
    year = rec["year"]
    A, B = rec["sections"]["A"], rec["sections"]["B"]

    if len(A) != 44:
        errs.append(f"{year} 問題A の件数が {len(A)} (期待 44)")
    if len(B) != 29:
        errs.append(f"{year} 問題B の件数が {len(B)} (期待 29)")

    for sec, data in (("A", A), ("B", B)):
        nums = sorted(int(k) for k in data)
        if nums and nums != list(range(1, len(nums) + 1)):
            errs.append(f"{year} 問題{sec} の問題番号が連番でない")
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

    # 解答数の合計は毎年 60 問
    total = sum(
        b["answer_count"] for sec in ("A", "B") for b in rec["structure"].get(sec, [])
    )
    if total != 60:
        errs.append(f"{year} 解答数の合計が {total} (期待 60)")
    return errs


def render_scanned(year: str) -> None:
    pdf = PDF_DIR / f"{year}_1kan_01_kaitou.pdf"
    out = BUILD / year
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf)
    for pno, page in enumerate(doc):
        for dpi in (200, 400):
            page.get_pixmap(dpi=dpi).save(out / f"p{pno}_{dpi}dpi.png")
    doc.close()
    print(f"  {year}: {out} にページ画像を書き出した (目視転記用)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", nargs="*", default=None, help="スキャン年度の画像を書き出す")
    args = ap.parse_args()

    ANS_DIR.mkdir(parents=True, exist_ok=True)
    STR_DIR.mkdir(parents=True, exist_ok=True)

    if args.render is not None:
        for y in (args.render or SCAN_YEARS):
            render_scanned(y)
        return 0

    all_errs: list[str] = []
    for year in SCAN_YEARS + TEXT_YEARS:
        rec = build_year(year)
        errs = validate(rec)
        all_errs += errs

        (ANS_DIR / f"{year}.yaml").write_text(
            yaml.safe_dump(rec, allow_unicode=True, sort_keys=False), encoding="utf-8"
        )
        (STR_DIR / f"{year}.json").write_text(
            json.dumps(rec["structure"], ensure_ascii=False, indent=2), encoding="utf-8"
        )

        a, b = rec["sections"]["A"], rec["sections"]["B"]
        applied = [k for k, v in b.items() if v["n_required"] == 2]
        mark = "OK " if not errs else "NG "
        print(f"  {mark}{year}: A={len(a)}問 B={len(b)}問 応用能力={len(applied)}問")
        for e in errs:
            print(f"       ! {e}", file=sys.stderr)

    return 1 if all_errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
