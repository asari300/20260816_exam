"""問題PDFから 設問文と選択肢 を取り出す。

このPDFには4つの落とし穴があり、素直に `page.get_text()` すると壊れる。

1. **ルビ (振り仮名) が本文に混ざる**
   「下図に示す」が `下 か 図 ず に示 しめ す` のように抽出される。
   ルビは本文 9.9pt に対して 5.0pt なので、サイズで切り分ける。
   ただし上付き文字 (m³ の 3) も同じ小サイズなので、数字なら残す。

2. **ルビが行構造を壊す**
   ルビが入ると dict の "lines" が1文字ごとに分断される。
   そのため spans を **ベースラインの y でまとめ直して** 視覚上の行を復元する。

3. **一部のサブセットフォントの ToUnicode が壊れている**
   数字が ':' ';' '<' '@' 'C' 'F' などとして出てくる。壊れ方はファイルごとに違う。
   `glyphfix` が字形照合でファイルごとの復元表を作るので、それを適用する。

4. **選択肢マーカー ⑴⑵⑶⑷ も壊れフォント由来**
   ファイルにより '9' だったり '=' だったりする。しかも本文と同じ視覚行に載るので、
   文字列を組み立てた後の正規表現では拾えない。
   「行頭にあり、直後が 1〜4 の数字」というパターンが何度も繰り返されることを使って、
   **ファイルごとにマーカー字形を統計的に特定** する。
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter

import pymupdf

from .glyphfix import (RUBY_MAX_SIZE, apply_hand_map, is_broken_font,
                       reference_library, repair_doc)

SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
MARKER_CHARS = "⑴⑵⑶⑷①②③④"

ANCHOR_RE = re.compile(r"【\s*No\s*[.．]?\s*(\d{1,2})\s*】")

# マーカー字形の «候補» を探すときは保守的に (直後がさらに数字なら本文中の数値とみなす)
MARKER_PROBE_RE = re.compile(r"\s*([1-4])(?![0-9])")
# マーカー字形が確定した後は、直後の1桁をそのまま選択肢番号として読む。
# 選択肢本文が数字で始まること (⑴ 16 Pa) があるので、ここで先読みをしてはいけない。
LEADING_CHOICE_RE = re.compile(r"\s*([1-4])")

BASELINE_TOL = 3.0
MIN_MARKER_HITS = 10


# --------------------------------------------------------------------------- 行の組み立て

def _rows(page: pymupdf.Page, repair: dict[tuple[str, str], str]):
    """ページの span を視覚上の行にまとめる。

    各行は (y, [(x, text, font, is_unmapped_broken_char), ...])。
    """
    rows: dict[float, list[tuple[float, str, str, bool]]] = {}
    supers: list[tuple[float, float, str]] = []     # (y, x, 上付き文字)

    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                text, font = span["text"], span["font"]
                key = round(span["origin"][1] / BASELINE_TOL) * BASELINE_TOL

                if span["size"] < RUBY_MAX_SIZE:
                    # 小さい文字。数字なら上付き (m³ の 3) なので後で本文行に寄せる。
                    # それ以外はルビなので捨てる。
                    if text.strip().isdigit():
                        supers.append((span["origin"][1], span["bbox"][0],
                                       text.strip().translate(SUPERSCRIPT)))
                    continue

                unmapped = False
                if is_broken_font(font):
                    fixed = "".join(repair.get((font, c), c) for c in text)
                    unmapped = len(text) == 1 and fixed == text
                    text = fixed
                text = apply_hand_map(text, font)
                rows.setdefault(key, []).append((span["bbox"][0], text, font, unmapped))

    # 上付き文字は自分のベースラインが本文より «上» にある。
    # そのため「一番近い行」ではなく「自分より下にある最初の本文行」に寄せる。
    # (近さで選ぶと1行上の行末に吸い寄せられ、m³ の 3 が前の行に紛れ込む)
    base_keys = sorted(rows)
    for y, x, text in supers:
        below = [k for k in base_keys if k >= y - 1.0]
        if not below:
            continue
        key = below[0]
        if key - y <= 14.0:
            rows[key].append((x, text, "", False))

    return [(y, sorted(rows[y], key=lambda c: c[0])) for y in sorted(rows)]


def find_marker_glyphs(doc: pymupdf.Document, repair) -> set[tuple[str, str]]:
    """選択肢マーカーとして使われている (font, 字) をファイル単位で特定する。

    「行頭の壊れフォント1文字 + 直後が 1〜4」が繰り返し現れるものをマーカーとみなす。
    """
    counts: Counter[tuple[str, str]] = Counter()
    for page in doc:
        for _y, cells in _rows(page, repair):
            if not cells:
                continue
            _x, text, font, unmapped = cells[0]
            if not unmapped or len(text) != 1:
                continue
            rest = "".join(c[1] for c in cells[1:])
            if MARKER_PROBE_RE.match(rest):
                counts[(font, text)] += 1
    return {k for k, v in counts.items() if v >= MIN_MARKER_HITS}


def page_lines(page: pymupdf.Page, repair, markers: set[tuple[str, str]]) -> list[dict]:
    """ページを ``{"y", "text", "marker"}`` の並びにする。"""
    out: list[dict] = []
    for y, cells in _rows(page, repair):
        marker: int | None = None

        if cells and (cells[0][2], cells[0][1]) in markers:
            rest = "".join(c[1] for c in cells[1:])
            if m := LEADING_CHOICE_RE.match(rest):
                marker = int(m.group(1))
                cells = [(cells[0][0], rest[m.end():], "", False)]

        text = "".join(c[1] for c in cells).strip()

        if marker is None and text and text[0] in MARKER_CHARS:
            marker = MARKER_CHARS.index(text[0]) % 4 + 1
            text = text[1:].strip()
        if marker is None and (m := re.match(r"[(（]\s*([1-4])\s*[)）]\s*", text)):
            marker = int(m.group(1))
            text = text[m.end():].strip()

        if text or marker:
            out.append({"y": y, "text": text, "marker": marker})
    return out


def is_running_head(text: str, after_notice: bool = False) -> bool:
    """柱・ページ番号・受験上の注意書きなど、設問本文でない行か。

    「※ 問題番号No.15 からNo.37 までの23問題のうちから…」のような
    区分の案内はページ末尾に置かれるため、直前の問題の最後の選択肢に
    そのまま吸い込まれてしまう。ここで落とす。
    """
    t = text.strip()
    if t in {"", "問題Ａ", "問題Ｂ"}:
        return True
    if re.fullmatch(r"[―—\-‐]\s*\d+\s*[―—\-‐]", t):
        return True
    n = unicodedata.normalize("NFKC", t)
    if re.match(r"^[※＊*]?\s*問題番号\s*No", n):
        return True
    # マークシートの記入方法の案内。応用能力の区分の直前に現れ、
    # そのままだと1つ前の問題の最後の選択肢に吸い込まれる。
    if re.search(r"ぬりつぶ|当該問題番号の解答記入欄|正解となりま|の正解は、", n):
        return True
    # 上の案内文が行末で折り返された残り（「せん。」など）。直前の行が
    # 案内文として落とされたときだけ見る。常に落とすと、選択肢の折り返し
    # 末尾（「い。」など）まで消えて文が途中で切れる。
    return after_notice and bool(re.fullmatch(r"[ぁ-んー]{1,3}[。、]?", n))


def is_notice(text: str) -> bool:
    """is_running_head のうち、マークシート等の案内文（折り返しうる行）か。"""
    n = unicodedata.normalize("NFKC", text.strip())
    return bool(
        re.match(r"^[※＊*]?\s*問題番号\s*No", n)
        or re.search(r"ぬりつぶ|当該問題番号の解答記入欄|正解となりま|の正解は、", n)
    )


def doc_lines(path, shared=None) -> list[dict]:
    """PDF全体を行の並びにする。各要素に page/y/text/marker を持つ。

    ``shared`` にコーパス全体の参照字形ライブラリを渡すと、
    そのPDF単体では参照が採れない字 (「 」 など) も復元できる。
    """
    doc = pymupdf.open(path)
    repair = repair_doc(doc, shared)
    markers = find_marker_glyphs(doc, repair)
    out = []
    for pno, page in enumerate(doc):
        notice = False  # 直前の行が案内文として落とされたか
        for row in page_lines(page, repair, markers):
            if row["marker"] is None and is_running_head(row["text"], notice):
                # 柱・ページ番号では折り返しの残りは続かない
                notice = is_notice(row["text"]) or (notice and len(row["text"].strip()) <= 4)
                continue
            notice = False
            out.append({**row, "page": pno})
    doc.close()
    return out


# --------------------------------------------------------------------------- 問題への分割

def split_questions(lines: list[dict]) -> list[dict]:
    anchors = [(i, int(m.group(1)))
               for i, row in enumerate(lines)
               if (m := ANCHOR_RE.search(row["text"]))]

    questions = []
    for k, (idx, no) in enumerate(anchors):
        end = anchors[k + 1][0] if k + 1 < len(anchors) else len(lines)
        body = [dict(r) for r in lines[idx:end]]
        body[0]["text"] = ANCHOR_RE.sub("", body[0]["text"]).strip()

        stem_parts: list[str] = []
        choices: dict[int, list[str]] = {}
        current: int | None = None
        for row in body:
            mk = row["marker"]
            # 選択肢は 1,2,3,4 の順に一度ずつ現れる。それ以外は本文中の数字。
            if mk is not None and mk == len(choices) + 1:
                current = mk
                choices[mk] = [row["text"]]
            elif current is not None:
                choices[current].append(row["text"])
            else:
                stem_parts.append(row["text"])

        # ページごとの y 範囲。解説ページで PDF の該当箇所を切り出すのに使う
        # （図表を含む問題は本文だけでは意味が通らないため）。
        spans: dict[int, list[float]] = {}
        for r in body:
            lo_hi = spans.setdefault(r["page"], [r["y"], r["y"]])
            lo_hi[0] = min(lo_hi[0], r["y"])
            lo_hi[1] = max(lo_hi[1], r["y"])

        questions.append({
            "no": no,
            "pages": sorted(spans),
            "regions": [{"page": p, "y0": v[0], "y1": v[1]} for p, v in sorted(spans.items())],
            "stem": _join(stem_parts),
            "choices": {k2: _join(v) for k2, v in sorted(choices.items())},
        })
    return questions


def _join(parts: list[str]) -> str:
    """日本語の行は詰めて繋ぐ。ASCII 同士の間だけ空白を残す。"""
    out = ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if out and out[-1].isascii() and out[-1].isalnum() and part[0].isascii() and part[0].isalnum():
            out += " "
        out += part
    return unicodedata.normalize("NFKC", out).replace("　", " ").strip()
