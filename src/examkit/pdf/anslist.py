"""「問番号｜正解」の2列表で公表される標準解答PDFを読む。

`pdf/anstable.py` が読む「番号・解答・配点」の表と違い、この版面は
問題番号と正解記号の2つしか列を持たない。しかし内部テキスト順は
やはり信用できない — 「問1 イ 問11 ア」のように1行に2組が横並びに
なっている版面では、フラットな抽出結果は「問1 問11 イ ア」のように
列がバラバラに連結される。そこで anstable.py と同じ考え方で
**座標（y で行、x で列）に立ち返って読む**。

    問番号  正解        問番号  正解
    問1     イ          問11    ア
    問2     ウ          問12    エ
     …                   …
    問10    ウ          問20    イ

「その行で問番号のセルより右にある最初の正解記号セル」を対応する解答と
みなせば、列がいくつ並んでいても、版面の内部テキスト順に関わらず正しく読める。
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict

import pymupdf

from .anstable import nfkc

ROW_TOL = 4.0   # 同一行とみなす y 差


def rows_of(page: pymupdf.Page) -> list[tuple[float, list[tuple[float, str]]]]:
    """語を y でまとめ、(y, [(x0, text), ...]) を x の昇順で返す。"""
    buckets: dict[float, list[tuple[float, str]]] = defaultdict(list)
    for x0, y0, _x1, _y1, text, *_ in page.get_text("words"):
        text = nfkc(text)
        if not text:
            continue
        key = next((k for k in buckets if abs(k - y0) <= ROW_TOL), round(y0, 1))
        buckets[key].append((x0, text))
    return [(y, sorted(cells)) for y, cells in sorted(buckets.items())]


def merge_label(cells: list[tuple[float, str]]) -> list[tuple[float, str]]:
    """「問」と「1」が別の語に割れている版面（ITパスポート R05）を「問1」に直す。"""
    out: list[tuple[float, str]] = []
    for x0, t in cells:
        if out and out[-1][1] == "問" and re.fullmatch(r"\d+", t):
            out[-1] = (out[-1][0], "問" + t)
        else:
            out.append((x0, t))
    return out


def read(path, cfg: dict) -> dict[int, str]:
    """{問番号: 正答の記号} を返す。cfg は exam.yaml の format.answer_list。"""
    q_re = re.compile(cfg.get("question", r"^問\s*(\d{1,2})$"))
    a_re = re.compile(cfg.get("answer", r"^[ア-ン]$"))

    doc = pymupdf.open(path)
    try:
        out: dict[int, str] = {}
        for page in doc:
            for _y, cells in rows_of(page):
                cells = merge_label(cells)
                for i, (_x0, text) in enumerate(cells):
                    m = q_re.match(text)
                    if not m:
                        continue
                    no = int(m.group(1))
                    ans = next((t for _x1, t in cells[i + 1:] if a_re.match(t)), None)
                    if ans is None:
                        continue
                    if no in out:
                        raise ValueError(
                            f"{path}: 問{no} の正答が二度読めた"
                            "（座標の突き合わせが崩れている）")
                    out[no] = ans
        return out
    finally:
        doc.close()


def read_cover(path, cfg: dict) -> dict:
    """問題冊子の表紙から出題構成を読む。cfg は exam.yaml の format.cover。

    返り値 {"range": [lo, hi], "mode": "必須", "exam_count": 60, "published": 20}
    読めない項目は None。
    """
    doc = pymupdf.open(path)
    try:
        text = doc[0].get_text()
    finally:
        doc.close()

    # 表紙は行の折り返しや空白の入り方が年度で揺れるので、正規化して1行に潰してから当てる。
    norm = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text))

    out: dict = {"range": None, "mode": None, "exam_count": None, "published": None}

    if m := re.search(cfg["range"], norm):
        out["range"] = [int(m.group(1)), int(m.group(2))]

    if m := re.search(cfg["mode"], norm):
        mode = m.group(1)
        # structure の語彙は既存2試験と揃えてある（必須／選択）。
        # 「全問必須」のような掲示上の言い回しはここで読み替える。
        out["mode"] = "必須" if "必須" in mode else mode

    if cfg.get("published") and (m := re.search(cfg["published"], norm)):
        out["exam_count"] = int(m.group(1))
        out["published"] = int(m.group(2))

    return out
