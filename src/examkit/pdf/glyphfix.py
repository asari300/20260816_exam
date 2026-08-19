"""壊れた ToUnicode CMap を持つサブセットフォントの文字を、字形の照合で復元する。

背景
----
問題PDFには同じ書体のサブセットフォントが複数埋め込まれており、その一部は
ToUnicode CMap が壊れている。壊れ方はファイルごと・フォントごとに **バラバラ** で、
一定のオフセットではない。実測例:

    R7 問題A: '@' として抽出される字は実際には '5'
              '9' + 数字 は選択肢マーカー ⑴⑵⑶⑷
    R7 問題B: '=' + 数字 が選択肢マーカー
    その他    ':' ';' '<' '>' '?' や 'C'〜'T' が数字として現れる

対策
----
同じPDFの **正常なフォント** には正しく写像された数字が大量にあるので、
それを参照字形として使い、壊れた文字の描画結果とビットマップ照合して復元する。
書体が同一なので照合は安定する。人手のマッピング表を持たなくて済む。
"""

from __future__ import annotations

import numpy as np
import pymupdf

# ToUnicode が壊れているサブセットフォント。末尾のドットが目印。
BROKEN_FONT_HINT = (".",)

# 壊れフォント由来で「本文に現れたら怪しい」文字。
# 数字も含める — あるファイルでは '9' が 「 (かぎ括弧) だったりする。
# 仮名・漢字はこのフォントでも正しく写像されていることが多いので対象外。
SUSPECT = (set(":;<=>?@!\"#$%&'*+/0123456789")
           | set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
           | {"\x1a", "\x1b", "\x02", "\x03", "\x04"})

RENDER_DPI = 300
CELL = 24          # 正規化後のセルサイズ (px)
RUBY_MAX_SIZE = 8.0

# 参照字形として使う文字。数字だけでなく、壊れフォントに巻き込まれやすい
# 括弧類も入れる (「廃棄物の…に関する法律」上 の 「 」 が '9' '<' として出る例がある)。
REF_CHARS = "0123456789「」（）〔〕・、。×+-±※〜"


def is_broken_font(name: str) -> bool:
    return name.endswith(BROKEN_FONT_HINT)


def _page_gray(page: pymupdf.Page) -> tuple[np.ndarray, float]:
    """ページを1回だけレンダリングしてグレースケール配列にする。"""
    pix = page.get_pixmap(dpi=RENDER_DPI, colorspace=pymupdf.csGRAY)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
    return arr, RENDER_DPI / 72.0


def _crop(arr: np.ndarray, bbox, scale: float) -> np.ndarray | None:
    """文字のbboxを切り出し、CELLx CELL に正規化して返す。"""
    x0, y0, x1, y1 = (v * scale for v in bbox)
    x0, y0 = max(int(x0), 0), max(int(y0), 0)
    x1, y1 = min(int(x1) + 1, arr.shape[1]), min(int(y1) + 1, arr.shape[0])
    if x1 - x0 < 3 or y1 - y0 < 3:
        return None
    sub = 255 - arr[y0:y1, x0:x1].astype(np.float32)   # インク=大きい値

    # 余白を落として字形だけにする (数字は幅が違うので、これをしないと照合がぶれる)
    rows = np.where(sub.max(axis=1) > 40)[0]
    cols = np.where(sub.max(axis=0) > 40)[0]
    if len(rows) == 0 or len(cols) == 0:
        return None
    sub = sub[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]

    # 最近傍で CELL x CELL に伸縮
    ri = (np.linspace(0, sub.shape[0] - 1, CELL)).round().astype(int)
    ci = (np.linspace(0, sub.shape[1] - 1, CELL)).round().astype(int)
    cell = sub[np.ix_(ri, ci)]
    norm = np.linalg.norm(cell)
    return cell / norm if norm > 0 else None


def _chars(page: pymupdf.Page):
    """(char, font, size, bbox) を返す。ルビは除外する。"""
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                if span["size"] < RUBY_MAX_SIZE:
                    continue
                for ch in span["chars"]:
                    yield ch["c"], span["font"], span["size"], ch["bbox"]


def build_references(doc: pymupdf.Document) -> dict[str, list[np.ndarray]]:
    """正常なフォントの字形を参照として集める。

    同じPDF内の正常フォントから採るので書体が一致し、照合が安定する。
    """
    refs: dict[str, list[np.ndarray]] = {d: [] for d in REF_CHARS}
    for page in doc:
        need = [d for d, v in refs.items() if len(v) < 12]
        if not need:
            break
        arr, scale = _page_gray(page)
        for ch, font, _size, bbox in _chars(page):
            if ch in refs and not is_broken_font(font) and len(refs[ch]) < 12:
                cell = _crop(arr, bbox, scale)
                if cell is not None:
                    refs[ch].append(cell)
    return {d: v for d, v in refs.items() if v}


def build_repair_map(doc: pymupdf.Document, refs: dict[str, list[np.ndarray]],
                     min_score: float = 0.86) -> dict[tuple[str, str], str]:
    """{(font, 壊れた文字): 正しい数字} を字形照合で作る。

    同じ (font, char) は何度も出てくるので、票を集めて多数決する。
    """
    votes: dict[tuple[str, str], dict[str, int]] = {}
    for page in doc:
        arr, scale = _page_gray(page)
        for ch, font, _size, bbox in _chars(page):
            if not is_broken_font(font) or ch not in SUSPECT:
                continue
            key = (font, ch)
            if sum(votes.get(key, {}).values()) >= 8:      # 十分な票が集まったら打ち切り
                continue
            cell = _crop(arr, bbox, scale)
            if cell is None:
                continue
            best, best_score = None, 0.0
            for digit, samples in refs.items():
                score = max(float((cell * s).sum()) for s in samples)
                if score > best_score:
                    best, best_score = digit, score
            if best is not None and best_score >= min_score:
                votes.setdefault(key, {}).setdefault(best, 0)
                votes[key][best] += 1

    return {k: max(v.items(), key=lambda kv: kv[1])[0] for k, v in votes.items() if v}


# 字形照合では埋められない分の手当て。
#
# 「 」 はコーパス内のどのPDFでも壊れフォントにしか入っていないため、
# 参照字形が1つも採れず照合できない。記号フォント ZZ-PIStd-819 も同様に
# JIS X 0208 順の漢字へ化けており、参照が存在しない。
# いずれもレンダリング画像と突き合わせて確認済み。
HAND_MAP: dict[tuple[str | None, str], str] = {
    # 制御文字は本文に出るはずがなく、全ファイルで開き/閉じの数が一致している。
    # 例: \x1a定理の名称\x1bと\x1a流速値\x1b -> 「定理の名称」と「流速値」
    (None, "\x1a"): "「",
    (None, "\x1b"): "」",
    # 記号フォント。例: 6 姶10⁵Pa -> 6×10⁵Pa / C 挨(1 愛η) -> C−(1+η)
    ("ZZ-PIStd-819", "姶"): "×",
    ("ZZ-PIStd-819", "愛"): "+",
    ("ZZ-PIStd-819", "挨"): "−",
    ("ZZ-PIStd-819", "穐"): "=",
    ("ZZ-PIStd-819", "唖"): "※",
}


def apply_hand_map(text: str, font: str) -> str:
    out = []
    for ch in text:
        out.append(HAND_MAP.get((font, ch)) or HAND_MAP.get((None, ch)) or ch)
    return "".join(out)


# コーパス単位のキャッシュ。1回の実行で複数の試験を処理するので、
# パスの組でキーを持つこと（単一のグローバルにすると別の試験の字形を掴む）。
_LIBRARY: dict[tuple[str, ...], dict[str, list[np.ndarray]]] = {}


def reference_library(paths) -> dict[str, list[np.ndarray]]:
    """複数のPDFから参照字形を寄せ集めて共有ライブラリにする。

    ある年度では 「 」 が壊れフォントにしか入っておらず、そのPDF単体では
    参照字形が採れない。別年度のPDFでは正常に写像されているので、
    コーパス全体から集めれば埋められる。
    """
    paths = list(paths)
    key = tuple(str(p) for p in paths)
    if key not in _LIBRARY:
        pooled: dict[str, list[np.ndarray]] = {}
        for path in paths:
            doc = pymupdf.open(path)
            try:
                for ch, cells in build_references(doc).items():
                    pooled.setdefault(ch, []).extend(cells[:6])
            finally:
                doc.close()
        _LIBRARY[key] = pooled
    return _LIBRARY[key]


def repair_doc(doc: pymupdf.Document,
               shared: dict[str, list[np.ndarray]] | None = None) -> dict[tuple[str, str], str]:
    """このPDF用の修復マップを作る。自前の参照字形に共有ライブラリを足す。"""
    refs = {k: list(v) for k, v in build_references(doc).items()}
    for ch, cells in (shared or {}).items():
        refs.setdefault(ch, []).extend(cells)
    if not refs:
        return {}
    return build_repair_map(doc, refs)
