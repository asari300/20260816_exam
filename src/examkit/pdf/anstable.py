"""「番号・解答・配点・備考」の表で公表される標準解答PDFを読む。

四肢択一の試験は正答肢が «選択肢番号の一覧» で公表されるが、穴埋め式の試験は
**空欄ごとに 解答記号と配点** が表で公表される。1ページに問題が横並びで
何ブロックも入るため、行を素直に読むと隣の問題の値と混ざる。
そこで **x座標で列を突き合わせる**。

    問題4                    問題5
    番号 解答 配点 備考      番号 解答 配点 備考
    1)  i) 1  ア  3 点        1) i) 1  ウ  3 点
           2  ア  3 点           ii) 2  オ  4 点

読み取りで気をつける点（実際に踏んだもの）:

- 番号欄には «小問見出し» が同居する。「(1) 1) i) 1」の並びのうち
  番号として読めるものだけを採り、残りは見出しとして持つ。
- 見出しと番号がひと語に潰れる行がある（`ii)9`）。
- 数値解答の年度では番号が記号（Ａ〜Ｊ）になり、
  番号と値がひと語に潰れることがある（`Ｆ4.31×103`）。
- 配点と備考がひと語に潰れる行がある（`3 点1, 2の順序は不問`）。

読み取りの正しさは **配点の合計が公表されている「配点計」と一致するか** で
検算できる。呼び出し側は必ずこれを確認すること。
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict

import pymupdf

ROW_TOL = 4.0          # 同一行とみなす y 差
LABEL_MARGIN = 12.0    # 列見出しの中心からこれだけ内側までを見出し領域とみなす

NO_RE = re.compile(r"^(?:\d+|[A-Za-z])$")
# 「Ｆ4.31×103」= 番号(記号) + 数値解答
SYMNUM_RE = re.compile(r"^([A-Za-z])(\d.*)$")
# 「ii)9」= 小問見出し + 番号
LABELNUM_RE = re.compile(r"^(.+?\))\s*(\d+)$")
PTS_RE = re.compile(r"(\d+)\s*点")


def nfkc(s: str) -> str:
    """全角英数字・ローマ数字を揃える。年度によって表記が混在するため。"""
    return unicodedata.normalize("NFKC", s).strip()


def rows_of(page: pymupdf.Page) -> list[tuple[float, list[tuple[float, float, str]]]]:
    """語を y でまとめ、(y, [(x0, x1, text), ...]) を上から順に返す。"""
    buckets: dict[float, list[tuple[float, float, str]]] = defaultdict(list)
    for x0, y0, x1, _y1, text, *_ in page.get_text("words"):
        text = nfkc(text)
        if not text:
            continue
        key = next((k for k in buckets if abs(k - y0) <= ROW_TOL), round(y0, 1))
        buckets[key].append((x0, x1, text))
    return [(y, sorted(cells)) for y, cells in sorted(buckets.items())]


def read_page(page: pymupdf.Page, cfg: dict) -> list[dict]:
    """1ページ分の問題ブロックを返す。表が見つからなければ空。"""
    block_re = re.compile(cfg["block"])
    columns: list[str] = cfg["columns"]
    total_word: str = cfg["total"]
    rows = rows_of(page)

    # 1) 問題見出しの行。ここに並ぶ x が、そのままブロックの左端になる。
    head_i = heads = None
    for i, (_y, cells) in enumerate(rows):
        got = [(x0, block_re.match(t)) for x0, _x1, t in cells if block_re.match(t)]
        if len(got) >= 2:
            head_i, heads = i, got
            break
    if heads is None:
        return []

    blocks = []
    for j, (x0, m) in enumerate(heads):
        blocks.append({
            "no": int(m.group(1)),
            "mode": (m.group(2) if m.lastindex and m.lastindex >= 2 else "") or "",
            "x0": x0 - 32,
            "x1": heads[j + 1][0] - 6 if j + 1 < len(heads) else float("inf"),
            "cols": {}, "blanks": [], "total": None,
        })

    # 2) 列見出しの行。ブロックごとに列の中心 x を覚える。
    for _y, cells in rows[head_i + 1:head_i + 4]:
        labels = [(x0, x1, t) for x0, x1, t in cells if t in columns]
        if len(labels) < len(blocks) * 2:
            continue
        for x0, x1, t in labels:
            for b in blocks:
                if b["x0"] <= x0 < b["x1"]:
                    b["cols"][t] = (x0 + x1) / 2
        break
    if any(set(columns) - set(b["cols"]) for b in blocks):
        return []

    # 3) 本体
    for _y, cells in rows[head_i + 1:]:
        for b in blocks:
            cs = [c for c in cells if b["x0"] <= c[0] < b["x1"]]
            if not cs:
                continue
            joined = "".join(t for _a, _b, t in cs)
            if total_word in joined:
                m = re.search(rf"{total_word}\D*(\d+)", joined) or re.search(r"(\d+)", joined)
                if m and b["total"] is None:
                    b["total"] = int(m.group(1))
                continue
            row = read_row(b, cs, columns)
            if row:
                b["blanks"].append(row)
    return [{k: v for k, v in b.items() if k not in ("x0", "x1", "cols")} for b in blocks]


def read_row(block: dict, cells: list[tuple[float, float, str]],
             columns: list[str]) -> dict | None:
    """1行を 見出し・番号・解答・配点・備考 に振り分ける。読めなければ None。"""
    c = block["cols"]
    c_no, c_ans, c_pts, c_rem = (c[k] for k in columns)
    b_na, b_ap, b_pr = (c_no + c_ans) / 2, (c_ans + c_pts) / 2, (c_pts + c_rem) / 2

    group: list[str] = []
    no: str | None = None
    answer: list[str] = []
    points: int | None = None
    remark: list[str] = []

    for x0, x1, t in cells:
        xc = (x0 + x1) / 2
        if xc < b_na:
            # 番号欄には小問見出しが同居する。番号として読めるものだけを採る。
            if NO_RE.match(t):
                no = t
            elif LABELNUM_RE.match(t):
                m = LABELNUM_RE.match(t)
                group.append(m.group(1))
                no = m.group(2)
            else:
                group.append(t)
        elif xc < b_ap:
            answer.append(t)
        elif xc < b_pr:
            m = PTS_RE.search(t)
            if m:
                points = int(m.group(1))
            elif t.isdigit():
                points = int(t)
            else:
                remark.append(t)
        else:
            remark.append(t)

    # 番号(記号)と数値解答がひと語に潰れている行を割る
    if no is None and answer:
        m = SYMNUM_RE.match(answer[0])
        if m:
            no, answer[0] = m.group(1), m.group(2)
    if no is None or not NO_RE.match(no):
        return None

    tail = "".join(remark)
    m = PTS_RE.search(tail)
    if m and points is None:                      # 配点と備考が潰れている行
        points = int(m.group(1))
    tail = re.sub(r"^\s*\d*\s*点", "", tail).strip()   # 配点の食い残しを落とす

    return {"no": no, "group": " ".join(group), "answer": "".join(answer),
            "points": points, "remark": tail}


def read(path, cfg: dict) -> list[dict]:
    """標準解答PDF 1冊ぶんの問題ブロックを、版面順に返す。"""
    doc = pymupdf.open(path)
    try:
        out: list[dict] = []
        for page in doc:
            out += read_page(page, cfg)
        return out
    finally:
        doc.close()
