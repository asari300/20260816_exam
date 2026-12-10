"""基礎理論ドキュメントを content/theory（原稿）から site/<slug> へ生成する。

- 原稿は `content/theory/NN-*.md`（YAML front matter 付き）。**Markdownが単一のソース**。
- `{{formula:F-XXX-000}}` は `content/theory/formulas.yaml` から展開する。
- 公式索引 `00-formulas.md` と各HTMLは自動生成物なので直接編集しない。
- 各分野ページの末尾に、その分野の過去問へのリンクを自動で付ける
  （正典から生成。理論と過去問を1つの教材として繋ぐ）。

数式は原稿では `$...$` / `$$...$$` で書き、MathJax 用の `\\(...\\)` / `\\[...\\]` に変換する。
"""

from __future__ import annotations

import json
import os
import re

import yaml

from .. import site
from ..config import item_key

FRONT_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)
SHORTCODE_RE = re.compile(r"\{\{formula:([A-Z0-9\-]+)\}\}")


# --------------------------------------------------------------------------- 公式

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


def build_formula_index(exam, data: dict) -> str:
    lines = ["---", "title: 公式集", "order: 0", "---", "",
             "# 公式集", "",
             f"> {data['meta']['note']}", "",
             f"この文書は `{exam.rel(exam.formulas)}` から自動生成される。直接編集しない。", "",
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

def questions_by_field(exam) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for path in sorted(exam.questions_dir.glob("*.json")):
        for q in json.loads(path.read_text(encoding="utf-8"))["questions"]:
            out.setdefault(q["field"], []).append(q)
    return out


def past_questions_md(exam, field: str, index: dict[str, list[dict]]) -> str:
    items = index.get(field, [])
    if not items:
        return ""
    lines = ["", "## この分野の過去問", "",
             f"{exam.years_label} {exam.stage}で **{len(items)}問** 出題されている。", "",
             "| 年度 | 問題 | 区分 | 出題内容 |", "| --- | --- | --- | --- |"]
    for q in items:
        brief = site.question_brief(exam, q).replace("|", "｜")
        mode = q["mode"] + ("・応用能力" if q["applied"] else "")
        href = f"../explanations/{q['year']}/{q['section']}-{item_key(q)}.html"
        label = exam.question_label(q)
        lines.append(f"| {exam.year_label(q['year'])} | [{label}]({href}) | {mode} | {brief} |")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- 生成

def main(exam) -> int:
    data = yaml.safe_load(exam.formulas.read_text(encoding="utf-8"))
    by_id = {f["id"]: f for f in data["formulas"]}

    exam.theory_dir.mkdir(parents=True, exist_ok=True)
    exam.theory_html.mkdir(parents=True, exist_ok=True)
    exam.assets_dir.mkdir(parents=True, exist_ok=True)
    (exam.assets_dir / "style.css").write_text(site.CSS, encoding="utf-8")
    mathjax = site.fetch_mathjax(exam.assets_dir)

    # 公式集を生成
    (exam.theory_dir / "00-formulas.md").write_text(
        build_formula_index(exam, data), encoding="utf-8")

    fields = questions_by_field(exam)
    md = site.make_md()
    pages = []

    for path in sorted(exam.theory_dir.glob("[0-9][0-9]-*.md")):
        raw = path.read_text(encoding="utf-8")
        m = FRONT_RE.match(raw)
        meta = yaml.safe_load(m.group(1)) if m else {}
        body_md = raw[m.end():] if m else raw

        body_md = SHORTCODE_RE.sub(
            lambda mo: formula_md(by_id[mo.group(1)]) if mo.group(1) in by_id
            else f"**[未定義の公式 {mo.group(1)}]**", body_md)
        if meta.get("field"):
            body_md += past_questions_md(exam, meta["field"], fields)

        pages.append({"slug": path.stem, "title": meta.get("title", path.stem),
                      "order": meta.get("order", 99),
                      "html": site.wrap_tables(md.render(body_md)),
                      "desc": meta.get("desc", "")})

    pages.sort(key=lambda p: p["order"])
    for i, p in enumerate(pages):
        prev = (f'← <a href="{pages[i-1]["slug"]}.html">{pages[i-1]["title"]}</a>' if i else "")
        nxt = (f'<a href="{pages[i+1]["slug"]}.html">{pages[i+1]["title"]}</a> →'
               if i + 1 < len(pages) else "")
        crumb = site.crumbs(("トップ", "../index.html"), ("理論編", "index.html"),
                            (p["title"], ""))
        (exam.theory_html / f"{p['slug']}.html").write_text(
            site.page(p["title"], p["html"], rel="../", mathjax=mathjax,
                      suffix=exam.name, crumb=crumb,
                      pager=f'<div class="pager"><div>{prev}</div><div>{nxt}</div></div>'),
            encoding="utf-8")

    # 理論編インデックス
    items = "\n".join(
        f'<li><a href="{p["slug"]}.html"><span class="t">{p["title"]}</span>'
        f'<span class="d">{p["desc"]}</span></a></li>' for p in pages)
    (exam.theory_html / "index.html").write_text(
        site.page("理論編", f'<h1>理論編</h1><ul class="cards">{items}</ul>',
                  rel="../", mathjax=mathjax, suffix=exam.name,
                  crumb=site.crumbs(("トップ", "../index.html"), ("理論編", ""))),
        encoding="utf-8")

    write_md_index(exam, pages)
    write_top(exam, pages, data, mathjax)

    print(f"  理論 {len(pages)} ページ -> {exam.rel(exam.theory_html)}")
    print(f"  公式 {len(data['formulas'])} 件 / 定数 {len(data['constants'])} 件")
    return 0


def write_md_index(exam, pages: list[dict]) -> None:
    """原稿を直接読む人向けの索引（`content/theory/README.md`）。"""
    def link_to(path) -> str:
        return os.path.relpath(path, exam.theory_dir).replace(os.sep, "/")

    basis = (f"{exam.years_label} {exam.stage}の過去問を一次資料として作成した基礎理論。"
             if exam.has_questions else
             "範囲を自分で決めて作成した理論とオリジナル問題。" if exam.own_scope else
             "公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。")
    lines = [f"# {exam.title} 学習教材（Markdown版）", "",
             basis, "",
             f"HTML版は `{link_to(exam.site_dir / 'index.html')}`、"
             f"Ankiデッキは `{link_to(exam.dist_dir)}/` にある。", "",
             "## 目次", ""]
    for p in pages:
        lines.append(f"- [{p['title']}]({p['slug']}.md)"
                     + (f" — {p['desc']}" if p["desc"] else ""))
    lines += ["", "## 出典", "",
              f"`{link_to(exam.sources_dir / 'SOURCES.md')}` を参照。生成物は個人の学習用。", ""]
    (exam.theory_dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


def about(exam) -> str:
    """教材の作り方の説明。設問文を持てるかどうかで書くべきことが違う。"""
    if not exam.has_questions and exam.own_scope:
        return ("この教材は特定の試験の対策ではなく、取り上げる範囲を自分で決めている。"
                "理論は公式ドキュメントと実行結果に基づいて書き、問題はすべて原稿のオリジナル。"
                "択一・穴埋めは解答を伏せて解き直し、原稿の正答と突合してある。")
    if not exam.has_questions:
        return ("この試験は過去問が公表されていないので、公式のシラバス（試験ガイド）の出題範囲に沿って"
                "理論を書き、問題はすべて原稿のオリジナル。ベンダーの例題は写していない。"
                "択一・穴埋めは解答を伏せて解き直し、原稿の正答と突合してある。")
    if exam.questions_mode == "image" and exam.unit != "blank":
        return ("問題冊子は公式PDFがスキャン画像で、設問文の機械抽出ができない。"
                "そのため設問文と選択肢はページ画像を見て転記し、正答は公式の解答例から"
                "機械的に取り出して、転記した選択肢の中に実在することを全問で検算済み。"
                "原本はページ画像で併載している。")
    if exam.questions_mode == "image":
        return ("問題冊子は公式PDFがスキャン画像で、設問文の機械抽出ができない。"
                "そのため正答・配点・掲載ページを公式の標準解答から機械的に取り出し、"
                "設問そのものは公式PDFのページ画像で読む形にしてある。"
                "配点の合計が公表の配点計と一致することを全問で検算済み。")
    return (f"問題文・正答肢はすべて公式PDFから機械的に抽出し、"
            f"解説の正答は公式正答肢と全{exam.questions_total}問で突合してある。")


def weights_html(exam) -> str:
    """出題分野と比率（シラバスが公表する試験だけ。比率を持つ分野が無ければ空）。"""
    items = [f"<li>{site.esc(f['name'])} {site.esc(exam.field_weight(f['name']))}</li>"
             for f in exam.fields if exam.field_weight(f["name"])]
    head = "分野の配分（カード枚数の目安）" if exam.own_scope else "出題分野と比率"
    return f"<h2>{head}</h2><ul>{''.join(items)}</ul>" if items else ""


def write_top(exam, pages: list[dict], data: dict, mathjax: str) -> None:
    """試験のトップページ（`site/<slug>/index.html`）。"""
    dist = os.path.relpath(exam.dist_dir, exam.site_dir).replace(os.sep, "/")
    src = os.path.relpath(exam.sources_dir / "SOURCES.md", exam.site_dir).replace(os.sep, "/")
    nf, nc = len(data["formulas"]), len(data["constants"])
    body = (f"<h1>{site.esc(exam.title)} 学習教材</h1>"
            f"<p>{site.esc(exam.subtitle)}</p>"
            f'<ul class="cards">'
            f'<li><a href="theory/index.html"><span class="t">理論編</span>'
            f'<span class="d">全{len(pages) - 1}分野＋公式集</span></a></li>'
            f'<li><a href="theory/00-formulas.html"><span class="t">公式集</span>'
            f'<span class="d">公式{nf}件・定数{nc}件</span></a></li>'
            + (f'<li><a href="explanations/index.html"><span class="t">過去問解説</span>'
               f'<span class="d">{site.esc(exam.years_label)}・{exam.questions_total}問'
               f'（年度別／分野別）</span></a></li>' if exam.has_questions else "")
            + f"</ul>"
            f"{weights_html(exam)}"
            f"<h2>Ankiデッキ</h2>"
            f"<p>暗記用のカードは <code>{dist}/</code> にある（TSV と .apkg）。"
            f"取り込み方は <code>{dist}/IMPORT.md</code> を参照。</p>"
            f"<h2>この教材について</h2>"
            f"<p>{about(exam)}出典は <code>{src}</code>。個人の学習用。</p>")
    (exam.site_dir / "index.html").write_text(
        site.page("トップ", body, rel="", mathjax=mathjax, suffix=exam.name,
                  crumb=site.crumbs(("試験一覧", "../index.html"), (exam.title, ""))),
        encoding="utf-8")
