"""生成HTMLの共通部分 — 外枠・スタイル・Markdown・MathJax。

理論ページも解説ページも同じ外枠に載せる。試験名以外は試験に依存しないので、
配色やナビの見た目を変えるときはここ1か所を直せば全ページに効く。
"""

from __future__ import annotations

import html
import re
import urllib.request
from pathlib import Path

from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin

MATHJAX_URL = "https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"
MATHJAX_FILE = "tex-svg.js"


def esc(s: str) -> str:
    return html.escape(s or "", quote=False)


def question_brief(exam, q: dict, limit: int = 44) -> str:
    """一覧に出す «その問題の中身» の一行。

    設問文を持てる試験は冒頭を、持てない試験（スキャン画像のみ）は
    配点と空欄数を出す。どちらの試験でも一覧の情報量が空にならないようにする。
    """
    if q.get("stem"):
        return q["stem"][:limit] + "…"
    parts = []
    if q.get("points"):
        parts.append(f'{q["points"]}点')
    if q.get("n_blanks"):
        parts.append(f'空欄{q["n_blanks"]}')
    if len(q.get("pages") or []) > 1:
        parts.append(f'{q["pages"][0]}〜{q["pages"][-1]}ページ')
    elif q.get("pages"):
        parts.append(f'{q["pages"][0]}ページ')
    return "・".join(parts)


def rich(s: str) -> str:
    """`**強調**` だけを解釈する。原稿はYAMLの素の文章なので他の記法は使わない。"""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(s))


# --------------------------------------------------------------------------- スタイル

CSS = """
:root{--bg:#fff;--fg:#1a1a1a;--muted:#5b6570;--line:#e2e6ea;--accent:#0b5fa5;
--quote:#f6f8fa;--mark:#fff6d5}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){
--bg:#14171a;--fg:#e6e8ea;--muted:#9aa4ae;--line:#2b3138;--accent:#6db3f2;
--quote:#1c2126;--mark:#3a3320}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);line-height:1.85;
font-family:"Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic",sans-serif}
.wrap{max-width:52rem;margin:0 auto;padding:2rem 1.2rem 6rem}
nav.crumb{font-size:.85rem;color:var(--muted);margin-bottom:1.5rem}
nav.crumb a{color:var(--muted)}
h1{font-size:1.7rem;border-bottom:2px solid var(--accent);padding-bottom:.4rem;margin-top:0}
h2{font-size:1.3rem;margin-top:2.4rem;border-left:5px solid var(--accent);padding-left:.6rem}
h3{font-size:1.08rem;margin-top:1.8rem;color:var(--accent)}
a{color:var(--accent)}
table{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.92rem}
th,td{border:1px solid var(--line);padding:.4rem .6rem;text-align:left}
th{background:var(--quote)}
blockquote{background:var(--quote);border-left:4px solid var(--accent);
margin:1.2rem 0;padding:.8rem 1rem;border-radius:0 6px 6px 0}
blockquote table{margin:.6rem 0}
code{background:var(--quote);padding:.1rem .35rem;border-radius:4px;font-size:.9em}
.tablewrap{overflow-x:auto}
.pager{display:flex;justify-content:space-between;gap:1rem;margin-top:3rem;
border-top:1px solid var(--line);padding-top:1rem;font-size:.9rem}
.cards{display:grid;gap:.8rem;grid-template-columns:repeat(auto-fill,minmax(15rem,1fr));
list-style:none;padding:0}
.cards li{border:1px solid var(--line);border-radius:8px}
.cards a{display:block;padding:.9rem 1rem;text-decoration:none}
.cards .t{font-weight:700}.cards .d{color:var(--muted);font-size:.85rem}
mark{background:var(--mark);color:inherit}
"""

EXPLAIN_CSS = """
.source{font-size:.85rem;color:var(--muted)}
.qhead{display:flex;flex-wrap:wrap;gap:.4rem;align-items:center;margin:.2rem 0 1rem}
.tag{font-size:.78rem;border:1px solid var(--line);border-radius:999px;
padding:.12rem .6rem;color:var(--muted)}
.tag.req{border-color:#c0392b;color:#c0392b}
.tag.sel{border-color:#2c81c0;color:#2c81c0}
.tag.app{border-color:#b8860b;color:#b8860b;font-weight:700}
.qimg{border:1px solid var(--line);border-radius:8px;margin:1rem 0;overflow-x:auto;background:#fff}
.qimg img{display:block;width:100%;height:auto;max-width:100%}
details.ans{border:1px solid var(--line);border-radius:8px;margin-top:1.5rem;background:var(--quote)}
details.ans>summary{cursor:pointer;padding:.9rem 1rem;font-weight:700;color:var(--accent)}
details.ans[open]>summary{border-bottom:1px solid var(--line)}
.ansbody{padding:.4rem 1.1rem 1.2rem}
.correct{font-size:1.25rem;font-weight:700;color:#c0392b;margin:.6rem 0}
ol.choices{padding-left:1.4rem}
ol.choices li{margin:.55rem 0}
ol.choices li.ok{background:var(--mark);border-radius:4px;padding:.2rem .35rem}
ul.choices.sym{list-style:none;padding-left:0}
ul.choices.sym>li{margin:.55rem 0}
ul.choices.sym>li.ok{background:var(--mark);border-radius:4px;padding:.2rem .35rem}
.clabel{display:inline-block;min-width:1.7em;font-weight:700;color:var(--accent)}
.why{color:var(--muted);font-size:.92rem;display:block;margin-top:.15rem}
.stem{white-space:pre-wrap;line-height:1.9}
.todo{color:#b8860b;font-weight:700}
.note{border-left:4px solid #b8860b;background:var(--quote);padding:.6rem .9rem;
border-radius:0 6px 6px 0;margin:.8rem 0;font-size:.92rem}
table.idx{font-size:.9rem}
table.idx td.no{white-space:nowrap}
.done{color:#2e7d32}.undone{color:#b8860b}
ol.steps{padding-left:1.4rem;margin:.6rem 0}
ol.steps li{margin:.5rem 0}
ol.steps .stepwhat{display:block;font-weight:700;font-size:.92rem}
ol.steps .stepcalc{display:block;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
font-size:.95rem;background:var(--bg);border:1px solid var(--line);border-radius:5px;
padding:.35rem .6rem;margin-top:.25rem;overflow-x:auto;white-space:pre}
.trap{border:1px solid var(--line);border-radius:8px;padding:.9rem 1.1rem;margin:1rem 0;
background:var(--quote)}
.trap h3{margin:0 0 .6rem;font-size:1.02rem}
.trap dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:.3rem .7rem}
.trap dt{font-weight:700;white-space:nowrap}
.trap dt.x{color:#c0392b}.trap dt.o{color:#2e7d32}
.trap dd{margin:0}
.trap .src{margin-top:.7rem;font-size:.88rem;color:var(--muted)}
.trap .src a{margin-right:.5rem}
.trap code{background:var(--bg);border:1px solid var(--line);border-radius:4px;
padding:.05rem .35rem;font-size:.88em}
"""


# --------------------------------------------------------------------------- 外枠

SHELL = """<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}{suffix}</title>
{links}{mathjax}
</head><body><div class="wrap">
{crumb}{body}{pager}
</div></body></html>
"""


MATHJAX_HEAD = """
<script>window.MathJax={tex:{inlineMath:[['\\\\(','\\\\)']],displayMath:[['\\\\[','\\\\]']]},
svg:{fontCache:'global'}};</script>
<script id="MathJax-script" async src="%s"></script>"""


def mathjax_head(rel: str, mathjax: str | None) -> str:
    """同梱できていればローカル、失敗していれば CDN を指す。None なら読み込まない。"""
    if not mathjax:
        return ""
    src = mathjax if mathjax.startswith("http") else f"{rel}assets/{mathjax}"
    return MATHJAX_HEAD % src


def page(title: str, body: str, *, rel: str, mathjax: str | None, suffix: str = "",
         crumb: str = "", pager: str = "", css: tuple[str, ...] = ("style.css",)) -> str:
    links = "\n".join(f'<link rel="stylesheet" href="{rel}assets/{c}">' for c in css)
    return SHELL.format(title=title, suffix=f" | {suffix}" if suffix else "",
                        links=links, mathjax=mathjax_head(rel, mathjax),
                        crumb=crumb + "\n" if crumb else "",
                        body=body, pager="\n" + pager if pager else "")


def crumbs(*items: tuple[str, str]) -> str:
    """`(ラベル, href)` の並びをパンくずにする。href が空なら現在地。"""
    parts = [f'<a href="{h}">{esc(t)}</a>' if h else esc(t) for t, h in items]
    return '<nav class="crumb">' + " ／ ".join(parts) + "</nav>"


# --------------------------------------------------------------------------- Markdown

def make_md() -> MarkdownIt:
    """dollarmath は `<span class="math">生TeX</span>` を吐くだけで区切り記号を付けない。
    そのままでは MathJax が拾わないので、`\\(...\\)` / `\\[...\\]` を出すよう差し替える。
    （Anki 側と同じ区切りに揃えておくと、後で数式を使い回せる）
    """
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    md.use(dollarmath_plugin, double_inline=True)

    def inline(tokens, idx, *_):
        return "\\(" + tokens[idx].content + "\\)"

    def block(tokens, idx, *_):
        return '<div class="math-block">\\[' + tokens[idx].content + "\\]</div>\n"

    md.renderer.rules["math_inline"] = inline
    md.renderer.rules["math_inline_double"] = inline
    md.renderer.rules["math_block"] = block
    md.renderer.rules["math_block_label"] = block
    return md


def wrap_tables(html_: str) -> str:
    return html_.replace("<table>", '<div class="tablewrap"><table>').replace(
        "</table>", "</table></div>")


def fetch_mathjax(assets: Path) -> str:
    """MathJax を同梱する。file:// で開いてもオフラインで数式が出るようにする。"""
    assets.mkdir(parents=True, exist_ok=True)
    dest = assets / MATHJAX_FILE
    if dest.exists() and dest.stat().st_size > 100_000:
        return dest.name
    try:
        req = urllib.request.Request(MATHJAX_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        if len(data) > 100_000:
            dest.write_bytes(data)
            print(f"  MathJax を同梱 ({len(data)//1024} KB)")
            return dest.name
    except Exception as e:                                  # noqa: BLE001
        print(f"  MathJax の取得に失敗 ({e}) — CDN を参照する")
    return MATHJAX_URL


# --------------------------------------------------------------------------- 試験一覧

def write_repo_index(root: Path, exams: list) -> Path:
    """`site/index.html` — このリポジトリが扱う試験の一覧。

    試験が1つでも置いておく。増えたときに入口が変わらないようにするため。
    """
    items = []
    for e in exams:
        if not (e.site_dir / "index.html").exists():
            continue
        items.append(f'<li><a href="{e.slug}/index.html"><span class="t">{esc(e.title)}</span>'
                     f'<span class="d">{esc(e.catalog_label)}</span></a></li>')
    body = ("<h1>資格試験 学習教材</h1>"
            "<p>過去問PDFを一次資料として、理論書・解説・Ankiデッキを生成している。</p>"
            f'<ul class="cards">{"".join(items)}</ul>')
    out = root / "site" / "index.html"
    (out.parent / "assets").mkdir(parents=True, exist_ok=True)
    (out.parent / "assets" / "style.css").write_text(CSS, encoding="utf-8")
    out.write_text(page("資格試験 学習教材", body, rel="", mathjax=None), encoding="utf-8")
    return out
