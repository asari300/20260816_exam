"""「問N」＋ 選択肢 (1)〜(5) の問題PDFから 設問文と選択肢 を取り出す。

版面（電気主任技術者試験）:
    A問題 … 問N ＋ (1)〜(5)
    B問題 … 問N の共通文 ＋ 小問 (a) と (b)。小問ごとに (1)〜(5) を持ち、解答欄も別
            →  **解答の単位は小問**。問15(a)・問15(b) を別の設問として返す。

数式は «テキスト層が不完全»（分数・添字・ギリシャ文字が別の行に散る／欠ける）なので、
選択肢が数式だけの設問は本文が崩れる。**数式の正は render の切り出し画像**で、ここで
返す本文は検索・突合のための best effort。壊れていても (1)〜(5) の個数は崩れない
ように、行は PyMuPDF の出力順（内容ストリーム順）のまま読む。ベースラインでまとめ直す
と分数の分子が選択肢の前に飛び出して前の選択肢・設問文に混ざるため。

返す {"no", "sub", "pages", "regions", "stem", "choices", "figure_hits"}。
regions は問全体（小問は同じ範囲を共有する）。図・画像の下端まで含める。
"""

from __future__ import annotations

import bisect
import re
import unicodedata

import pymupdf

from .plain import _heading

# 既定値。試験ごとに違う値は exam.yaml の format.question_paren で上書きする。
DEFAULTS = {
    "fig_min_size": 30.0,   # これ未満の線・図形は数式の部品とみなす（pt）
    "fig_min_hits": 10,     # 問の範囲にこの数以上の図形があれば図表ありとみなす（目安。画像が正）
    "head_tol": 10.0,       # 見出し行より少し上に出る添字・上付きを同じ問とみなす幅（pt）
    "page_foot_y": 676.0,   # これより下は柱・ページ番号
    "drop": r"^(■|-\s*\d{1,3}\s*-$)",                       # 捨てる行（印・ページ番号）
    "declares_subs": r"\(a\)\s*及び\s*\(b\)\s*(?:の\s*問\s*)?に",  # 小問に分かれる宣言
    "sub_letters": "ab",    # 小問の記号（この順に並ぶ）
}


def _opts(cfg: dict | None) -> dict:
    return {**DEFAULTS, **(cfg or {})}


# 小問の見出し。行頭にあるか直後に空白が続くもの。「上記(a)の値」のような文中の参照は
# どちらでもないので区別できる。
SUB_MARK_RE = re.compile(r"\(([a-z])\)")
CHOICE_RE = re.compile(r"\(\s*([1-9])\s*\)")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s)).strip()


def doc_lines(path, cfg: dict | None = None) -> tuple[list[dict], dict[int, list[tuple[float, float]]]]:
    """(行の並び, {page: [(y0, y1) 図・画像の範囲]}) を返す。

    行は {"page", "y0", "y1", "text"}。`cfg.start` に当たる行より前（注意事項ページ）と、
    `cfg.skip` に当たる行（見出し・注記）は落とす。
    """
    opt = _opts(cfg)
    cfg = cfg or {}
    drop = re.compile(opt["drop"])
    start = re.compile(cfg["start"]) if cfg.get("start") else None
    skips = [re.compile(r) for r in cfg.get("skip", [])]
    lines: list[dict] = []
    shapes: dict[int, list[tuple[float, float]]] = {}
    started = start is None
    with pymupdf.open(path) as doc:
        for pno, page in enumerate(doc):
            for b in page.get_text("dict")["blocks"]:
                for ln in b.get("lines", []):
                    text = _norm("".join(s["text"] for s in ln["spans"]))
                    if not text:
                        continue
                    if not started:
                        started = bool(start.match(text))
                        continue
                    if drop.match(text) or any(r.match(text) for r in skips):
                        continue
                    lines.append({"page": pno, "y0": ln["bbox"][1], "y1": ln["bbox"][3],
                                  "text": text})
            if started:
                rects = [d["rect"] for d in page.get_drawings()]
                rects += [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
                # 分数線・括弧など数式の部品（短い線）は図としては数えない
                shapes[pno] = [(r.y0, r.y1) for r in rects
                               if r.y0 < opt["page_foot_y"] and r.width < page.rect.width * 0.9
                               and max(r.width, r.height) >= opt["fig_min_size"]]
    return lines, shapes


def _join_pos(texts: list[str]) -> tuple[str, set[int]]:
    """`_join` と同じ規則で連結し、各行の開始位置も返す。"""
    out, starts = "", set()
    for t in texts:
        t = t.strip()
        if not t:
            continue
        if out and out[-1].isascii() and out[-1].isalnum() and t[0].isascii() and t[0].isalnum():
            out += " "
        starts.add(len(out))
        out += t
    return out, starts


def _sub_mark(whole: str, starts: set[int], letter: str, pos: int) -> re.Match | None:
    for m in SUB_MARK_RE.finditer(whole, pos):
        if m.group(1) == letter and (m.start() in starts or whole[m.end():m.end() + 1].isspace()):
            return m
    return None


def _choices(text: str) -> tuple[str, dict[str, str]]:
    """本文末尾の (1)〜(5) を切り出す。設問文中の「(1)〜(5)のうちから」は
    最後の (1) から連番で (5) まで繋がるものだけを選択肢とみなして避ける。"""
    marks = [(int(m.group(1)), m.start(), m.end()) for m in CHOICE_RE.finditer(text)]
    for i in range(len(marks) - 1, -1, -1):
        if marks[i][0] != 1:
            continue
        chain, want = [marks[i]], 2
        for m in marks[i + 1:]:
            if m[0] == want:
                chain.append(m)
                want += 1
        if len(chain) >= 2:
            ends = [c[1] for c in chain[1:]] + [len(text)]
            return text[:chain[0][1]].strip(), {
                str(c[0]): text[c[2]:e].strip() for c, e in zip(chain, ends)}
    return text.strip(), {}


def split_questions(lines: list[dict], shapes: dict[int, list[tuple[float, float]]],
                    want_choices: int = 5, cfg: dict | None = None) -> list[dict]:
    opt = _opts(cfg)
    head_tol, foot_y = opt["head_tol"], opt["page_foot_y"]
    declares = re.compile(opt["declares_subs"])
    anchors: list[tuple[int, int, int]] = []
    expected = 1
    for i, row in enumerate(lines):
        end = _heading(row["text"], expected)
        if end is not None:
            anchors.append((i, expected, end))
            expected += 1

    out: list[dict] = []
    # 行の持ち主は «版面の位置» で決める。内容ストリームでは図の注記が次の問の見出しより
    # 前に出ることがあり、順序だけで切ると前の問に混ざる（本文にも範囲にも）。
    # 本文に使うのは持ち主の見出し以降にストリームで出た行だけ（見出しより前に出た図の注記は
    # 範囲には数えるが、本文の途中に紛れさせない）。
    keys = [(lines[idx]["page"], lines[idx]["y0"] - head_tol) for idx, _no, _e in anchors]
    owned: dict[int, list[dict]] = {no: [] for _i, no, _e in anchors}
    bodies: dict[int, list[dict]] = {no: [] for _i, no, _e in anchors}
    for j, row in enumerate(lines):
        k = bisect.bisect_right(keys, (row["page"], row["y0"])) - 1
        if k < 0:
            continue
        idx, no, head_end = anchors[k]
        owned[no].append(row)
        if j >= idx:
            r = dict(row)
            if j == idx:
                r["text"] = r["text"][head_end:].strip()
            bodies[no].append(r)

    spans_by_no: dict[int, dict[int, list[float]]] = {}
    for no, rows in owned.items():
        spans: dict[int, list[float]] = {}
        for r in rows:
            v = spans.setdefault(r["page"], [r["y0"], r["y1"]])
            v[0], v[1] = min(v[0], r["y0"]), max(v[1], r["y1"])
        spans_by_no[no] = spans

    hits: dict[int, int] = {no: 0 for no in bodies}
    for pno, rects in shapes.items():
        owners = sorted((sp[pno][0], no) for no, sp in spans_by_no.items() if pno in sp)
        if not owners:
            continue
        for y0, y1 in rects:
            # 見出しが y0 より上にある最後の問。どの見出しより上なら、ページ先頭で
            # 前のページから続く問（そのページで最初に範囲を持つ問）。
            cand = [no for s, no in owners if s <= y0 + 1]
            no = cand[-1] if cand else owners[0][1]
            hits[no] += 1
            sp = spans_by_no[no][pno]
            nxt = [s for s, n2 in owners if s > sp[0] and n2 != no]
            limit = min(nxt) - 2 if nxt else foot_y
            sp[1] = max(sp[1], min(y1, limit))

    for no, body in bodies.items():
        spans = spans_by_no[no]
        regions = [{"page": p, "y0": v[0], "y1": v[1]} for p, v in sorted(spans.items())]
        base = {"no": no, "pages": sorted(spans), "regions": regions, "figure_hits": hits[no]}

        def item(sub: str, stem: str, choices: dict[str, str]) -> dict:
            # 数式だけの選択肢は (1)〜(5) の印字がテキスト層で崩れて拾えないことがある。
            # その場合は選択肢の本文を持たず（画像が正）、`choices_ok: False` で明示する。
            ok = len(choices) == want_choices
            return {**base, "sub": sub, "stem": stem, "choices_ok": ok,
                    "has_figure": hits[no] >= opt["fig_min_hits"],
                    "choices": choices if ok else {str(i): "" for i in range(1, want_choices + 1)}}

        # 小問に分けるのは «次の(a)及び(b)に答えよ» と宣言された問だけ。A問題の中の
        # 実験 (a)(b)(c)(d) のように、(a) で始まる箇所があっても小問ではない本文は分けない。
        whole, starts = _join_pos([r["text"] for r in body])
        decl = declares.search(whole)
        marks: list[tuple[str, int]] = []
        if decl:
            for letter in opt["sub_letters"]:
                m = _sub_mark(whole, starts, letter, marks[-1][1] + 1 if marks else decl.end())
                if not m:
                    break
                marks.append((letter, m.start()))
            if marks:   # 設定した記号の次の小問があれば、設定が足りない（黙って本文に混ぜない）
                nxt = chr(ord(marks[-1][0]) + 1)
                if _sub_mark(whole, starts, nxt, marks[-1][1] + 1):
                    raise ValueError(f"問{no}: 小問 ({nxt}) があるが format.question_paren."
                                     f"sub_letters={opt['sub_letters']!r} に無い")
        if len(marks) < 2:
            stem, choices = _choices(whole)
            out.append(item("", stem, choices))
            continue
        common = whole[:marks[0][1]].strip()
        for j, (letter, pos) in enumerate(marks):
            e = marks[j + 1][1] if j + 1 < len(marks) else len(whole)
            stem, choices = _choices(whole[pos:e])
            out.append(item(letter, f"{common}\n{stem}".strip(), choices))
    return out
