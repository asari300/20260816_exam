"""Anki 向けの出力。フィールドHTML・TSV・.apkg の作法をここに閉じ込める。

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
import zlib

import genanki

from .cloze import CODE_BOLD, FENCE_RE

MATH_RE = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.S)


BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.S)


def _esc_text(s: str) -> str:
    """数式の外。HTMLエスケープだけ行う（`**強調**` の変換は連結後に1回）。

    エスケープを先に済ませてから <b> を入れるので、原稿中の `<` が
    タグとして解釈されることはない。
    """
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _esc_math(s: str) -> str:
    """数式内は HTML エスケープせず、不等号だけ TeX のマクロに置き換える。"""
    return s.replace("<", r"\lt ").replace(">", r"\gt ").replace("&", r"\&")


def _inline(src: str) -> str:
    """数式の外をエスケープし、`$...$` を MathJax の区切りにする（強調・改行は含まない）。"""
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
    return "".join(out)


def _code_html(body: str) -> str:
    """コードブロック1つぶん。字下げは `<pre>` が保つ。強調は裏面の答え（CODE_BOLD）だけ。"""
    html = _inline(body.replace("\r\n", "\n").replace("\t", "    "))
    html = html.replace(CODE_BOLD[0], "<b>").replace(CODE_BOLD[1], "</b>").replace("\n", "<br>")
    return f'<pre class="code">{html}</pre>'


def to_anki_html(src: str) -> str:
    """原稿 1 フィールドぶんを Anki のフィールド HTML にする。

    行頭の ``` で挟んだ範囲は、字下げ・連続する空白・`**` をそのまま保つコードブロックにする。
    """
    blocks: list[str] = []

    def hold(m) -> str:
        blocks.append(m.group(1))
        return f"\x00{len(blocks) - 1}\x00"

    src = FENCE_RE.sub(hold, src)
    out = [_inline(src)]

    # 強調は数式をまたぐ（`**常に $x$**`）ので、連結してから1回だけ変換する。
    html = BOLD_RE.sub(r"<b>\1</b>", "".join(out))
    # 改行は <br>。TSV に生の改行・タブを残さない。
    html = html.replace("\r\n", "\n").replace("\r", "\n")
    html = re.sub(r"\n{2,}", "<br><br>", html)
    html = html.replace("\n", "<br>").replace("\t", " ")
    html = re.sub(r"[ 　]+", " ", html).strip()
    return re.sub(r"\x00(\d+)\x00", lambda m: _code_html(blocks[int(m.group(1))]), html)


def tag(*parts: str) -> str:
    """タグを作る。Anki のタグは空白で区切られるので、タグ内に空白を入れない。"""
    joined = "::".join(p.strip() for p in parts if p and p.strip())
    return re.sub(r"[\s　]+", "_", joined)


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


# --------------------------------------------------------------------------- 出力

def deck_id(name: str) -> int:
    """デッキ名から決まる安定したID。

    連番で振ると «カードを1枚足しただけで順番が変わり、別デッキ扱いになって
    学習履歴が切れる»。名前のハッシュから決めれば、増減しても同じ名前のデッキは
    同じIDのままになる。
    """
    return 1_500_000_000 + zlib.crc32(name.encode("utf-8")) % 500_000_000


COLUMNS = ["デッキ", "ID", "表", "裏", "補足", "タグ"]


def write_tsv(path, notetype: str, cards: list[dict]) -> None:
    lines = [tsv_header(notetype, COLUMNS, tags_col=len(COLUMNS))]
    for c in cards:
        lines.append("\t".join([
            c["deck"], c["id"], to_anki_html(c["front"]), to_anki_html(c["back"]),
            to_anki_html(c.get("extra") or ""), " ".join(c["tags"])]))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


CARD_CSS = """.card{font-family:"Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;
font-size:19px;line-height:1.8;text-align:left;color:#1a1a1a;background:#fff;padding:1em}
.id{font-size:.7em;color:#8a94a0}
.extra{margin-top:.9em;padding-top:.7em;border-top:1px solid #e2e6ea;
font-size:.88em;color:#5b6570}
pre.code{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.85em;line-height:1.5;
white-space:pre;overflow-x:auto;margin:.6em 0;padding:.5em .8em;
border-left:3px solid #0b5fa5;background:rgba(127,127,127,.12)}
hr#answer{border:0;border-top:2px solid #0b5fa5;margin:1em 0}
"""

FIELDS = [{"name": n} for n in ("ID", "表", "裏", "補足")]
TEMPLATES = [{
    "name": "Card 1",
    "qfmt": '<div class="id">{{ID}}</div>{{表}}',
    "afmt": '{{FrontSide}}<hr id="answer">{{裏}}'
            '{{#補足}}<div class="extra">{{補足}}</div>{{/補足}}',
}]


def build_apkg(exam, groups: dict[str, list[dict]], path):
    """種別ごとのカード束を1つの .apkg にまとめる。

    ノートタイプIDと guid の名前空間は exam.yaml に固定してある。
    どちらも変えると Anki 側で «別のカード» として扱われ学習履歴が切れる。
    """
    namespace = exam.anki["guid_namespace"]
    models = {kind: genanki.Model(mid, exam.notetype(kind), fields=FIELDS,
                                  templates=TEMPLATES, css=CARD_CSS)
              for kind, mid in exam.anki["model_ids"].items()
              if kind in exam.anki["decks"]}          # decks に挙げた種類だけ作る

    class Note(genanki.Note):
        @property
        def guid(self):                       # ID だけをハッシュして同一性を保つ
            return genanki.guid_for(namespace, self.fields[0])

    decks: dict[str, genanki.Deck] = {}
    for kind, cards in groups.items():
        for c in cards:
            deck = decks.setdefault(c["deck"], genanki.Deck(deck_id(c["deck"]), c["deck"]))
            deck.add_note(Note(
                model=models[kind],
                fields=[c["id"], to_anki_html(c["front"]), to_anki_html(c["back"]),
                        to_anki_html(c.get("extra") or "")],
                tags=c["tags"]))

    genanki.Package(list(decks.values())).write_to_file(str(path))
    return path
