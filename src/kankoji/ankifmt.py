"""Anki のフィールドに入れる HTML を作る。Anki 固有の作法をここに閉じ込める。

原稿（YAML）は素直な日本語＋`$...$` の数式で書き、変換はすべてここで行う。
Anki 26.x の実装を踏まえた注意点:

- 数式の区切りは **`\\(...\\)` と `\\[...\\]`**。`$...$` は使えない。
- `#html:true` ではフィールドが生HTMLとして格納されるので、
  数式の外の `&` `<` `>` は自前でエスケープする。
- 数式の «中» では `<` `>` をそのまま置くとHTMLに食われるので `\\lt` `\\gt` にする。
- 数式の中にタブ・改行を入れてはいけない（MathJaxが壊れる）。
- 改行は `<br>`。TSVなのでフィールド内に生のタブ・改行を入れてはいけない。
- 行頭が `#` の行は «コメント扱いで黙って捨てられる» ため、
  第1列をデッキ名にして、データ行が必ず英数字で始まるようにする。
"""

from __future__ import annotations

import re

MATH_RE = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.S)


BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.S)


def _esc_text(s: str) -> str:
    """数式の外。HTMLエスケープしたうえで `**強調**` だけ <b> に変換する。

    エスケープを先に済ませてから <b> を入れるので、原稿中の `<` が
    タグとして解釈されることはない。
    """
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return BOLD_RE.sub(r"<b>\1</b>", s)


def _esc_math(s: str) -> str:
    """数式内は HTML エスケープせず、不等号だけ TeX のマクロに置き換える。"""
    return s.replace("<", r"\lt ").replace(">", r"\gt ").replace("&", r"\&")


def to_anki_html(src: str) -> str:
    """原稿 1 フィールドぶんを Anki のフィールド HTML にする。"""
    out: list[str] = []
    pos = 0
    for m in MATH_RE.finditer(src):
        out.append(_esc_text(src[pos:m.start()]))
        if m.group(1) is not None:                     # $$...$$ -> 別行立て
            out.append(r"\[" + _esc_math(m.group(1).strip()) + r"\]")
        else:                                          # $...$ -> 行内
            out.append(r"\(" + _esc_math(m.group(2).strip()) + r"\)")
        pos = m.end()
    out.append(_esc_text(src[pos:]))

    html = "".join(out)
    # 改行は <br>。TSV に生の改行・タブを残さない。
    html = html.replace("\r\n", "\n").replace("\r", "\n")
    html = re.sub(r"\n{2,}", "<br><br>", html)
    html = html.replace("\n", "<br>").replace("\t", " ")
    return re.sub(r"[ 　]+", " ", html).strip()


def tag(*parts: str) -> str:
    """タグを作る。Anki のタグは空白で区切られるので、タグ内に空白を入れない。"""
    joined = "::".join(p.strip() for p in parts if p and p.strip())
    return re.sub(r"[\s　]+", "_", joined)


HEADER_KEYS = ("separator", "html", "notetype", "deck column", "tags column", "columns")


def tsv_header(notetype: str, columns: list[str], tags_col: int) -> str:
    """ファイル先頭のヘッダ指令。1行目から連続していないと効かない。

    デッキ列を «1列目» に置くことで、データ行の先頭が必ず英数字になり、
    「行頭 `#` の行が捨てられる」事故を構造的に防ぐ。
    """
    return "\n".join([
        "#separator:tab",
        "#html:true",
        f"#notetype:{notetype}",
        "#deck column:1",
        f"#tags column:{tags_col}",
        "#columns:" + "\t".join(columns),
    ])
