#!/usr/bin/env python3
"""基礎理論ドキュメントを doc/md（原稿）から doc/html へ生成する。

- 原稿は `doc/md/NN-*.md`（YAML front matter 付き）。**Markdownが単一のソース**。
- `{{formula:F-XXX-000}}` は doc/data/theory/formulas.yaml から展開する。
- 公式索引 `doc/md/00-formulas.md` と各HTMLは自動生成物なので直接編集しない。
- 各分野ページの末尾に、その分野の過去問へのリンクを自動で付ける
  （doc/data/exams から生成。理論と過去問を1つの教材として繋ぐ）。

数式は原稿では `$...$` / `$$...$$` で書き、MathJax 用の `\\(...\\)` / `\\[...\\]` に変換する。
"""

from __future__ import annotations

import json
import re
import shutil
import urllib.request
from pathlib import Path

import yaml
from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin

ROOT = Path(__file__).resolve().parent.parent
MD_DIR = ROOT / "doc" / "md"
HTML_DIR = ROOT / "doc" / "html"
THEORY_HTML = HTML_DIR / "theory"
ASSETS = HTML_DIR / "assets"
EXAMS = ROOT / "doc" / "data" / "exams"
FORMULAS = ROOT / "doc" / "data" / "theory" / "formulas.yaml"

MATHJAX_URL = "https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"

FRONT_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)
SHORTCODE_RE = re.compile(r"\{\{formula:([A-Z0-9\-]+)\}\}")


# --------------------------------------------------------------------------- 公式

def load_formulas() -> tuple[dict, dict]:
    data = yaml.safe_load(FORMULAS.read_text(encoding="utf-8"))
    return data, {f["id"]: f for f in data["formulas"]}


def formula_md(f: dict) -> str:
    """公式1件を Markdown の塊にする。記号・単位・適用条件まで必ず出す。"""
    out = [f"> **{f['name']}**　`{f['id']}`", ">",
           f"> $$ {f['latex']} $$", ">"]
    if f.get("vars"):
        out.append("> | 記号 | 意味 | 単位 |")
        out.append("> | --- | --- | --- |")
        for v in f["vars"]:
            note = f"（{v['note']}）" if v.get("note") else ""
            out.append(f"> | ${v['sym']}$ | {v['desc']}{note} | {v.get('unit','-')} |")
        out.append(">")
    if f.get("conditions"):
        out.append(f"> **適用条件**: {f['conditions']}")
        out.append(">")
    if f.get("note"):
        out.append(f"> **ポイント**: {f['note']}")
    return "\n".join(out) + "\n"


def build_formula_index(data: dict) -> str:
    lines = ["---", "title: 公式集", "order: 0", "---", "",
             "# 公式集", "",
             f"> {data['meta']['note']}", "",
             "この文書は `doc/data/theory/formulas.yaml` から自動生成される。直接編集しない。", "",
             "## 基準値・定数", "",
             "| 記号 | 名称 | 値 | 単位 | 備考 |", "| --- | --- | ---: | --- | --- |"]
    for c in data["constants"]:
        sym = f"${c['symbol']}$" if c["symbol"] != "-" else ""
        lines.append(f"| {sym} | {c['name']} | {c['value']} | {c['unit']} | {c.get('note','')} |")
    lines.append("")

    by_field: dict[str, list[dict]] = {}
    for f in data["formulas"]:
        by_field.setdefault(f["field"], []).append(f)
    for field, items in by_field.items():
        lines += [f"## {field}", ""]
        topic = None
        for f in items:
            if f["topic"] != topic:
                topic = f["topic"]
                lines += [f"### {topic}", ""]
            lines += [formula_md(f), ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- 過去問リンク

def questions_by_field() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for path in sorted(EXAMS.glob("R*.json")):
        for q in json.loads(path.read_text(encoding="utf-8"))["questions"]:
            out.setdefault(q["field"], []).append(q)
    return out


def past_questions_md(field: str, index: dict[str, list[dict]]) -> str:
    items = index.get(field, [])
    if not items:
        return ""
    lines = ["", "## この分野の過去問", "",
             f"令和3〜7年度 第一次検定で **{len(items)}問** 出題されている。", "",
             "| 年度 | 問題 | 区分 | 出題内容 |", "| --- | --- | --- | --- |"]
    for q in items:
        stem = q["stem"][:44].replace("|", "｜")
        mode = q["mode"] + ("・応用能力" if q["applied"] else "")
        href = f"../explanations/{q['year']}/{q['section']}-{q['no']:02d}.html"
        lines.append(f"| {q['year']} | [問題{q['section']} No.{q['no']}]({href}) | {mode} | {stem}… |")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- HTML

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

SHELL = """<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | 1級管工事施工管理技士</title>
<link rel="stylesheet" href="{rel}assets/style.css">
<script>window.MathJax={{tex:{{inlineMath:[['\\\\(','\\\\)']],displayMath:[['\\\\[','\\\\]']]}},
svg:{{fontCache:'global'}}}};</script>
<script id="MathJax-script" async src="{rel}assets/{mathjax}"></script>
</head><body><div class="wrap">
<nav class="crumb"><a href="{rel}index.html">トップ</a> ／ <a href="{rel}theory/index.html">理論編</a> ／ {title}</nav>
{body}
<div class="pager"><div>{prev}</div><div>{next}</div></div>
</div></body></html>
"""


def render_shell(title: str, body: str, rel: str, mathjax: str,
                 prev: str = "", next_: str = "") -> str:
    return SHELL.format(title=title, body=body, rel=rel, mathjax=mathjax,
                        prev=prev, next=next_)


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


def wrap_tables(html: str) -> str:
    return html.replace("<table>", '<div class="tablewrap"><table>').replace(
        "</table>", "</table></div>")


def fetch_mathjax() -> str:
    """MathJax を同梱する。file:// で開いてもオフラインで数式が出るようにする。"""
    ASSETS.mkdir(parents=True, exist_ok=True)
    dest = ASSETS / "tex-svg.js"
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
    return None


def main() -> int:
    data, _by_id = load_formulas()
    MD_DIR.mkdir(parents=True, exist_ok=True)
    THEORY_HTML.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "style.css").write_text(CSS, encoding="utf-8")

    mathjax = fetch_mathjax() or MATHJAX_URL
    if mathjax == MATHJAX_URL:                              # CDN フォールバック
        shell_mathjax = MATHJAX_URL
    else:
        shell_mathjax = mathjax

    # 公式集を生成
    (MD_DIR / "00-formulas.md").write_text(build_formula_index(data), encoding="utf-8")

    fields = questions_by_field()
    md = make_md()
    pages = []

    for path in sorted(MD_DIR.glob("[0-9][0-9]-*.md")):
        raw = path.read_text(encoding="utf-8")
        m = FRONT_RE.match(raw)
        meta = yaml.safe_load(m.group(1)) if m else {}
        body_md = raw[m.end():] if m else raw

        body_md = SHORTCODE_RE.sub(
            lambda mo: formula_md(_by_id[mo.group(1)]) if mo.group(1) in _by_id
            else f"**[未定義の公式 {mo.group(1)}]**", body_md)
        if meta.get("field"):
            body_md += past_questions_md(meta["field"], fields)

        pages.append({"slug": path.stem, "title": meta.get("title", path.stem),
                      "order": meta.get("order", 99), "html": wrap_tables(md.render(body_md)),
                      "desc": meta.get("desc", "")})

    pages.sort(key=lambda p: p["order"])
    for i, p in enumerate(pages):
        prev = (f'← <a href="{pages[i-1]["slug"]}.html">{pages[i-1]["title"]}</a>' if i else "")
        nxt = (f'<a href="{pages[i+1]["slug"]}.html">{pages[i+1]["title"]}</a> →'
               if i + 1 < len(pages) else "")
        (THEORY_HTML / f"{p['slug']}.html").write_text(
            render_shell(p["title"], p["html"], "../", shell_mathjax, prev, nxt),
            encoding="utf-8")

    # 理論編インデックス
    items = "\n".join(
        f'<li><a href="{p["slug"]}.html"><span class="t">{p["title"]}</span>'
        f'<span class="d">{p["desc"]}</span></a></li>' for p in pages)
    (THEORY_HTML / "index.html").write_text(
        render_shell("理論編", f"<h1>理論編</h1><ul class=\"cards\">{items}</ul>",
                     "../", shell_mathjax), encoding="utf-8")

    # doc/md の索引（Markdown を直接読む人向け）
    md_index = ["# 1級管工事施工管理技士 学習教材（Markdown版）", "",
                "令和3〜7年度 第一次検定の過去問を一次資料として作成した基礎理論。", "",
                "HTML版は `../html/index.html`、Ankiデッキは `../anki/` にある。", "",
                "## 目次", ""]
    for p in pages:
        md_index.append(f"- [{p['title']}]({p['slug']}.md)"
                        + (f" — {p['desc']}" if p["desc"] else ""))
    md_index += ["", "## 出典", "",
                 "`../pdf/pipes/SOURCES.md` を参照。生成物は個人の学習用。", ""]
    (MD_DIR / "README.md").write_text("\n".join(md_index), encoding="utf-8")

    # トップ
    nf = len(data["formulas"])
    top = (f"<h1>1級管工事施工管理技士 学習教材</h1>"
           f"<p>令和3〜7年度 第一次検定の過去問を一次資料として作成した学習教材。</p>"
           f"<ul class=\"cards\">"
           f'<li><a href="theory/index.html"><span class="t">理論編</span>'
           f'<span class="d">全{len(pages) - 1}分野＋公式集</span></a></li>'
           f'<li><a href="theory/00-formulas.html"><span class="t">公式集</span>'
           f'<span class="d">公式{nf}件・定数{len(data["constants"])}件</span></a></li>'
           f'<li><a href="explanations/index.html"><span class="t">過去問解説</span>'
           f'<span class="d">令和3〜7年度・365問（年度別／分野別）</span></a></li>'
           f"</ul>"
           f"<h2>Ankiデッキ</h2>"
           f"<p>暗記用のカードは <code>doc/anki/</code> にある（TSV と .apkg）。"
           f"取り込み方は <code>doc/anki/IMPORT.md</code> を参照。</p>"
           f"<h2>この教材について</h2>"
           f"<p>問題文・正答肢はすべて公式PDFから機械的に抽出し、"
           f"解説の正答は公式正答肢と全365問で突合してある。"
           f"出典は <code>doc/pdf/pipes/SOURCES.md</code>。個人の学習用。</p>")
    (HTML_DIR / "index.html").write_text(
        render_shell("トップ", top, "", shell_mathjax), encoding="utf-8")

    print(f"  理論 {len(pages)} ページ -> {THEORY_HTML}")
    print(f"  公式 {len(data['formulas'])} 件 / 定数 {len(data['constants'])} 件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
