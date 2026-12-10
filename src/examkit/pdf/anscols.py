"""複数の科目が «横に並んだ表» で1枚に公表される解答PDFを読む。

    ＜理 論＞      ＜電 力＞      ＜機 械＞      ＜法 規＞
    問 解答 配点   問 解答 配点   問 解答 配点   問 解答 配点
    問1  2   5     問1  2   5     問1  5   5     問1  5   6
    問15(a) 2 5    問15(a) 5 5    …
       (b)  2 5       (b)  5 5

`get_text()` の順序は列→行で崩れるので信用しない。**座標で読む**。
  1. 見出し（`header` に当たる語）の x 中心を列の中心とし、隣どうしの中点を列の境界にする
  2. 列ごとに語を y で行にまとめ、行の先頭セル=問番号、続くセル=解答（・配点）

小問 (a)(b)。2つ目以降の小問の行は問番号を省略して `(b)` とだけ印字される。
年度によってはテキスト層のその行に別の問番号が混ざっている（版面は正しいのに
テキスト層だけ «問16(b)» となっている）ので、**(a) でない小問は直前の問番号を継ぐ**。
継いだ結果は `notes` に残す。
"""

from __future__ import annotations

import re
from collections import defaultdict

import pymupdf

from .anstable import nfkc

ROW_TOL = 4.0
ANS_X_TOL = 10.0   # 解答の列の中央値からこれ以上ずれたセルは解答ではない（pt）


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", nfkc(s))


def read(path, cfg: dict, columns: dict[str, str]) -> tuple[dict[str, list[dict]], list[str]]:
    """({科目キー: [{no, sub, answer, points}]}, notes) を返す。

    cfg = exam.yaml の format.answer_columns。columns = {見出しの文字列(空白なし): 科目キー}。
    """
    head_re = re.compile(cfg["header"])
    q_re = re.compile(cfg["question"])
    cont_re = re.compile(cfg["continuation"])
    a_re = re.compile(cfg["answer"])
    p_re = re.compile(cfg["points"]) if cfg.get("points") else None
    first_sub = cfg.get("first_sub", "a")

    out: dict[str, list[dict]] = {k: [] for k in columns.values()}
    notes: list[str] = []
    doc = pymupdf.open(path)
    try:
        for page in doc:
            words = [(x0, y0, x1, nfkc(t)) for x0, y0, x1, _y1, t, *_ in page.get_text("words")
                     if t.strip()]
            heads = []
            for x0, y0, x1, t in words:
                m = head_re.match(_squash(t))
                if m and _squash(m.group(1)) in columns:
                    heads.append(((x0 + x1) / 2, y0, columns[_squash(m.group(1))]))
            if not heads:
                continue
            heads.sort()
            bounds = [(a[0] + b[0]) / 2 for a, b in zip(heads, heads[1:])]
            top = min(h[1] for h in heads)

            cols: dict[str, dict[float, list[tuple[float, str]]]] = {h[2]: defaultdict(list)
                                                                      for h in heads}
            for x0, y0, x1, t in words:
                if y0 <= top + ROW_TOL:
                    continue
                i = sum(1 for b in bounds if (x0 + x1) / 2 >= b)
                rows = cols[heads[i][2]]
                key = next((k for k in rows if abs(k - y0) <= ROW_TOL), y0)
                rows[key].append((x0, t))

            for sec, rows in cols.items():
                prev_no = None
                parsed: list[tuple[str, int, str, list[tuple[float, str]]]] = []
                for _y, cells in sorted(rows.items()):
                    cells = sorted(cells)
                    if (len(cells) > 1 and re.fullmatch(r"問\d+", cells[0][1])
                            and cont_re.match(cells[1][1])):  # 「問15」「(a)」と割れた語
                        cells = [(cells[0][0], cells[0][1] + cells[1][1])] + cells[2:]
                    label = cells[0][1]
                    if m := q_re.match(label):
                        no, sub = int(m.group(1)), m.group(2) or ""
                    elif m := cont_re.match(label):
                        no, sub = None, m.group(1)
                    else:
                        continue  # 「問 解答 配点」の見出し行など
                    if sub and sub != first_sub:
                        if prev_no is None:
                            raise ValueError(f"{path}: {sec} 小問({sub})の前に問が無い")
                        if no is not None and no != prev_no:
                            notes.append(f"{sec}: 印字 {label} を 問{prev_no}({sub}) として読んだ"
                                         "（(b) 行は直前の問番号を継ぐ）")
                        no = prev_no
                    if no is None:
                        raise ValueError(f"{path}: {sec} 問番号の無い行 {label!r}")
                    parsed.append((label, no, sub, cells[1:]))
                    prev_no = no
                if not parsed:
                    continue
                # 解答の列の位置は、その科目の行の «ラベルの次のセル» の x の中央値。配点が
                # 同じ数字（1〜5）でも、解答が欠けた行で配点を解答と読まないようにする。
                xs = sorted(r[0] for _l, _n, _s, rest in parsed for r in rest[:1])
                ax = xs[len(xs) // 2] if xs else 0.0
                for label, no, sub, rest in parsed:
                    if not rest or not a_re.match(rest[0][1]) or abs(rest[0][0] - ax) > ANS_X_TOL:
                        raise ValueError(f"{path}: {sec} {label} の解答が読めない "
                                         f"{[t for _x, t in rest]}")
                    pts = None
                    if p_re and len(rest) > 1 and p_re.match(rest[1][1]):
                        pts = int(rest[1][1])
                    out[sec].append({"no": no, "sub": sub, "answer": rest[0][1], "points": pts})
    finally:
        doc.close()
    return out, notes
