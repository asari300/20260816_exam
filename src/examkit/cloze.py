"""穴埋め問題の記法と、空欄の LaTeX 描画。

原稿では空欄を `[[答え]]` と書く。1つの文に何か所あってもよい。

    text: 8ビットの2の補数で表せる整数は [[-128]] 以上 [[127]] 以下である。

表面では `[[…]]` が **□で囲んだ ?** に、裏面では答えに置き換わる。

同じものを指す標準的な書き方が複数ある用語は、`|` で並べて宣言する。

    text: 末尾の次が先頭に戻るリストを [[環状リスト|循環リスト]] という。

先頭が正式名で、箱の幅も裏面の見出しもこれで決まる。以降は «認める別表記» で、
裏面に括弧で併記され、再解答の突合ではどれに当たっても一致とする。
**別表記を宣言するのは «同じものの呼び方が実際に複数ある» ときだけ。**
別の概念や、言葉足らずな答えを通すために並べてはいけない —— そうした瞬間に
手順4-b は「原稿の誤りを見つける」という役目を失う。

箱の横幅は答えの «見た目の幅» に合わせる。幅を固定すると、
短い答えに長い箱・長い答えに短い箱が付いて、箱の長さと答えが食い違う。
逆に幅を答えに合わせておけば「何文字くらいか」が手がかりになり、
実際の試験（空欄に入る語句を選ぶ・書く）に近い負荷で思い出す練習になる。

**答えの文字列そのものは表面に出さない。** LaTeX には
`\\phantom{答え}` で «見えないが幅を持つ» 箱を作る方法があるが、それを使うと
答えがフィールドのHTMLに残り、ソースを見れば読めてしまう。そこで幅は
Python 側で1文字ずつ足して `em` で与える。

数式は原稿と同じく `$...$` で書く。Anki 用の `\\(...\\)` への変換は
`anki.to_anki_html` が行うので、ここでは `$...$` のまま組み立てる。
"""

from __future__ import annotations

import re
import unicodedata

BLANK_RE = re.compile(r"\[\[(.+?)\]\]", re.S)

# コードブロック（行頭の ``` で挟んだ範囲）。anki.to_anki_html が <pre> にして字下げを保つ。
# ブロックの中では `**` を強調に変換しない（`**kwargs` や `2 ** 3` がコードに出てくるため）。
FENCE_RE = re.compile(r"\n?^```[^\n]*\n(.*?)\n?^```[ \t]*(?:\n|$)", re.S | re.M)
CODE_BOLD = ("\x01", "\x02")      # ブロックの中の強調。裏面で答えを太字にするのに使う

# 全角は1文字1em、半角はおよそ 0.55em。数式の記号（$ \ { }）は
# 表示に出ないので幅に数えない。
WIDE_EM = 1.0
NARROW_EM = 0.55
MIN_EM = 1.4        # これより狭いと箱に見えない
MAX_EM = 10.0       # 長い答えでも1行に収まる上限
QUESTION_EM = 0.4   # 箱の中の「?」そのものの幅
MIN_PAD_EM = 0.15

_MATH_SYMBOLS = re.compile(r"[$\\{}]")


def variants(blank: str) -> list[str]:
    """`主|別名1|別名2` を分解する。先頭が正式名。"""
    return [v.strip() for v in blank.split("|") if v.strip()]


def answer_width(answer: str) -> float:
    """答えの見た目の幅（em）。全角・半角を区別して足す。"""
    core = _MATH_SYMBOLS.sub("", answer)
    width = sum(WIDE_EM if unicodedata.east_asian_width(ch) in "WF" else NARROW_EM
                for ch in core)
    return min(max(width, MIN_EM), MAX_EM)


def blank_tex(answer: str) -> str:
    """空欄1つぶんの LaTeX。答えの幅に合わせた □ の中に ? を置く。"""
    pad = round(max((answer_width(answer) - QUESTION_EM) / 2, MIN_PAD_EM), 2)
    return rf"\boxed{{\hspace{{{pad}em}}\text{{?}}\hspace{{{pad}em}}}}"


def answers(text: str) -> list[str]:
    """本文に現れる順の «正式名» の並び。"""
    return [variants(m.group(1))[0] for m in BLANK_RE.finditer(text)]


def accepted(text: str) -> list[list[str]]:
    """空欄ごとの «認める書き方» の並び。突合はこれに当たれば一致とする。"""
    return [variants(m.group(1)) for m in BLANK_RE.finditer(text)]


def front(text: str) -> str:
    """表面。`[[…]]` を □? に置き換える。答えは1文字も残さない。

    箱の幅は正式名で決める。別表記の方が長くても、覚えるべきは正式名なので。
    """
    return BLANK_RE.sub(lambda m: f"${blank_tex(variants(m.group(1))[0])}$", text)


def back(text: str) -> str:
    """裏面。`[[…]]` を答えに置き換え、どこが空欄だったか分かるようにする。

    答えは数式を含んでいても `**強調**` で囲む（強調の変換は数式を
    連結した後に行うので、`**$x$**` も <b> になる）。
    別表記を宣言してあるときは括弧で併記する（どちらの呼び方も試験に出るため）。
    """
    fences = [m.span() for m in FENCE_RE.finditer(text)]

    def one(m: re.Match) -> str:
        vs = variants(m.group(1))
        o, c = CODE_BOLD if any(a <= m.start() < b for a, b in fences) else ("**", "**")
        return f"{o}{vs[0]}{c}" + (f"（{'・'.join(vs[1:])}）" if len(vs) > 1 else "")

    return BLANK_RE.sub(one, text)


SELECT_BLANK = "[[]]"


def select_front(question: str, choices: list[str]) -> str:
    """穴埋め選択の設問。空の `[[]]` を □? にする。

    箱の幅は最長の選択肢に合わせる。正答の幅に合わせると、箱の長さが答えの手がかりになる。
    """
    if SELECT_BLANK not in question:
        return question
    widest = max(choices, key=lambda c: answer_width(str(c)))
    return question.replace(SELECT_BLANK, f"${blank_tex(str(widest))}$")


def masked(text: str) -> str:
    """再解答パック用。空欄を `［1：____］` のように番号付きで示す。

    パックは Markdown なので LaTeX は描画されない。答えの幅も見せない
    （幅が手がかりになってしまうと «伏せて解き直す» 検証の意味が薄れる）。
    """
    n = 0

    def one(_m: re.Match) -> str:
        nonlocal n
        n += 1
        return f"［{n}：____］"

    return BLANK_RE.sub(one, text)


def normalize(s: str) -> str:
    """突合用の正規化。表記の揺れ（全角半角・空白）だけを吸収する。"""
    return re.sub(r"[\s　]+", "", unicodedata.normalize("NFKC", str(s)))
