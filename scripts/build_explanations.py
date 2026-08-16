#!/usr/bin/env python3
"""過去問の解説を 1問1ページ の HTML で生成する（令和3〜7年度・365ページ）。

各ページの構成:
  パンくず / 年度・区分・問題番号 / 分野 / 必須か選択か
  → 問題（PDFから切り出した画像 ＋ 抽出テキスト）
  → 「正答と解説を表示」（details。自己採点できるよう既定で閉じる）
      正答 / 選択肢ごとの解説 / 関連理論・公式へのリンク
  → 前後ナビ・年度インデックスへ戻る

解説の原稿は doc/data/explanations/{年度}.yaml。まだ書けていない問題も
ページ自体は生成し、「解説準備中」と明示する（リンク切れを作らないため）。
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
EXAMS = ROOT / "doc" / "data" / "exams"
EXPL = ROOT / "doc" / "data" / "explanations"
OUT = ROOT / "doc" / "html" / "explanations"
FORMULAS = ROOT / "doc" / "data" / "theory" / "formulas.yaml"

YEARS = ["R3", "R4", "R5", "R6", "R7"]
JP_YEAR = {"R3": "令和3年度", "R4": "令和4年度", "R5": "令和5年度",
           "R6": "令和6年度", "R7": "令和7年度"}
FIELD_PAGE = {
    "原論": "01-genron", "電気工学": "02-denki", "建築学": "03-kenchiku",
    "空調設備": "04-kucho", "衛生設備": "05-eisei", "機器・材料": "06-kizai",
    "設計図書": "07-sekkeizusho", "施工管理法": "08-sekokanri", "法規": "09-hoki",
}

SHELL = """<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | 1級管工事施工管理技士</title>
<link rel="stylesheet" href="{rel}assets/style.css">
<link rel="stylesheet" href="{rel}assets/explain.css">
<script>window.MathJax={{tex:{{inlineMath:[['\\\\(','\\\\)']],displayMath:[['\\\\[','\\\\]']]}},
svg:{{fontCache:'global'}}}};</script>
<script id="MathJax-script" async src="{rel}assets/tex-svg.js"></script>
</head><body><div class="wrap">
{crumb}
{body}
</div></body></html>
"""

CSS = """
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
.why{color:var(--muted);font-size:.92rem;display:block;margin-top:.15rem}
.stem{white-space:pre-wrap;line-height:1.9}
.todo{color:#b8860b;font-weight:700}
.note{border-left:4px solid #b8860b;background:var(--quote);padding:.6rem .9rem;
border-radius:0 6px 6px 0;margin:.8rem 0;font-size:.92rem}
table.idx{font-size:.9rem}
table.idx td.no{white-space:nowrap}
.done{color:#2e7d32}.undone{color:#b8860b}
"""


def esc(s: str) -> str:
    return html.escape(s or "", quote=False)


def load_expl() -> dict[str, dict]:
    out: dict[str, dict] = {}
    if EXPL.exists():
        for path in sorted(EXPL.glob("R*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            out.update(data.get("questions") or {})
    return out


def load_formula_names() -> dict[str, str]:
    data = yaml.safe_load(FORMULAS.read_text(encoding="utf-8"))
    return {f["id"]: f["name"] for f in data["formulas"]}


def mode_tags(q: dict) -> str:
    tags = [f'<span class="tag">{esc(q["field"])}</span>']
    cls = "req" if q["mode"] == "必須" else "sel"
    tags.append(f'<span class="tag {cls}">{esc(q["mode"])}問題</span>')
    if q["applied"]:
        tags.append('<span class="tag app">施工管理法（応用能力）四肢択二</span>')
    if q.get("has_figure"):
        tags.append('<span class="tag">図表あり</span>')
    return "".join(tags)


def question_html(q: dict, expl: dict, fnames: dict[str, str]) -> str:
    imgs = "".join(
        f'<div class="qimg"><img src="../../assets/figs/{i}" alt="{q["id"]} 問題文" loading="lazy"></div>'
        for i in q.get("images", []))

    accepted = q.get("accepted") or q["answers"]
    parts = [
        f'<h1>{JP_YEAR[q["year"]]} 問題{q["section"]} No.{q["no"]}</h1>',
        f'<div class="qhead">{mode_tags(q)}</div>',
        imgs,
        '<details><summary>抽出テキスト（検索・読み上げ用）</summary>'
        f'<div class="stem">{esc(q["stem"])}</div><ol class="choices">'
        + "".join(f"<li>{esc(v)}</li>" for _k, v in sorted(q["choices"].items()))
        + "</ol></details>",
    ]

    if q.get("note"):
        parts.append(f'<div class="note">公式訂正: {esc(q["note"])}</div>')

    e = expl.get(q["id"]) or {}
    ans_txt = "・".join(f"({a})" for a in accepted)
    body = [f'<div class="correct">正答 {ans_txt}'
            + (f'（{q["n_required"]}つ選ぶ）' if q["n_required"] > 1 else "") + "</div>"]

    if e.get("summary"):
        body.append(f"<p><strong>{esc(e['summary'])}</strong></p>")
    if e.get("explanation"):
        body.append(f"<p>{esc(e['explanation'])}</p>")

    ch = e.get("choices") or {}
    if ch:
        lis = []
        for k, v in sorted(q["choices"].items()):
            ok = int(k) in accepted
            why = ch.get(int(k)) or ch.get(k) or ""
            lis.append(f'<li class="{"ok" if ok else ""}">{esc(v)}'
                       f'<span class="why">{esc(why)}</span></li>')
        body.append('<h3>選択肢ごとの検討</h3><ol class="choices">' + "".join(lis) + "</ol>")
    else:
        body.append('<p class="todo">解説は準備中です。</p>')

    links = []
    page = FIELD_PAGE.get(q["field"])
    if page:
        links.append(f'<a href="../../theory/{page}.html">{esc(q["field"])}の理論</a>')
    for fid in e.get("formulas") or []:
        links.append(f'<a href="../../theory/00-formulas.html">{esc(fnames.get(fid, fid))}</a>')
    if links:
        body.append("<h3>関連</h3><p>" + " ／ ".join(links) + "</p>")

    body.append(f'<p style="font-size:.85rem;color:var(--muted)">出典: '
                f'<a href="../../../pdf/pipes/{q["source_pdf"]}#page={q["pages"][0]+1}">'
                f'{q["source_pdf"]} p.{q["pages"][0]+1}</a></p>')

    parts.append('<details class="ans"><summary>正答と解説を表示</summary>'
                 f'<div class="ansbody">{"".join(body)}</div></details>')
    return "\n".join(parts)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    (ROOT / "doc" / "html" / "assets" / "explain.css").write_text(CSS, encoding="utf-8")
    expl = load_expl()
    fnames = load_formula_names()

    all_q: list[dict] = []
    for y in YEARS:
        all_q += json.loads((EXAMS / f"{y}.json").read_text(encoding="utf-8"))["questions"]

    by_year: dict[str, list[dict]] = {}
    for q in all_q:
        by_year.setdefault(q["year"], []).append(q)

    written = 0
    for year, qs in by_year.items():
        (OUT / year).mkdir(parents=True, exist_ok=True)
        qs.sort(key=lambda q: (q["section"], q["no"]))
        for i, q in enumerate(qs):
            crumb = (f'<nav class="crumb"><a href="../../index.html">トップ</a> ／ '
                     f'<a href="../index.html">過去問解説</a> ／ '
                     f'<a href="index.html">{JP_YEAR[year]}</a> ／ '
                     f'問題{q["section"]} No.{q["no"]}</nav>')
            prev = (f'← <a href="{qs[i-1]["section"]}-{qs[i-1]["no"]:02d}.html">'
                    f'問題{qs[i-1]["section"]} No.{qs[i-1]["no"]}</a>' if i else "")
            nxt = (f'<a href="{qs[i+1]["section"]}-{qs[i+1]["no"]:02d}.html">'
                   f'問題{qs[i+1]["section"]} No.{qs[i+1]["no"]}</a> →'
                   if i + 1 < len(qs) else "")
            body = question_html(q, expl, fnames) + (
                f'<div class="pager"><div>{prev}</div>'
                f'<div><a href="index.html">{JP_YEAR[year]}の一覧</a></div>'
                f'<div>{nxt}</div></div>')
            (OUT / year / f'{q["section"]}-{q["no"]:02d}.html').write_text(
                SHELL.format(title=f'{JP_YEAR[year]} 問題{q["section"]} No.{q["no"]}',
                             rel="../../", crumb=crumb, body=body), encoding="utf-8")
            written += 1

        rows = []
        for q in qs:
            done = "done" if (expl.get(q["id"]) or {}).get("choices") else "undone"
            mark = "解説あり" if done == "done" else "準備中"
            rows.append(
                f'<tr><td class="no"><a href="{q["section"]}-{q["no"]:02d}.html">'
                f'問題{q["section"]} No.{q["no"]}</a></td>'
                f'<td>{esc(q["field"])}</td><td>{esc(q["mode"])}'
                f'{"・応用能力" if q["applied"] else ""}</td>'
                f'<td>{"・".join(str(a) for a in (q.get("accepted") or q["answers"]))}</td>'
                f'<td>{esc(q["stem"][:40])}…</td>'
                f'<td class="{done}">{mark}</td></tr>')
        idx = (f"<h1>{JP_YEAR[year]} 第一次検定</h1>"
               f"<p>全{len(qs)}問（問題A 44問・問題B 29問）／解答60問・1問1点</p>"
               '<div class="tablewrap"><table class="idx"><thead><tr>'
               "<th>問題</th><th>分野</th><th>区分</th><th>正答</th><th>出題内容</th><th>解説</th>"
               "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
        crumb = ('<nav class="crumb"><a href="../../index.html">トップ</a> ／ '
                 f'<a href="../index.html">過去問解説</a> ／ {JP_YEAR[year]}</nav>')
        (OUT / year / "index.html").write_text(
            SHELL.format(title=f"{JP_YEAR[year]} 一覧", rel="../../", crumb=crumb, body=idx),
            encoding="utf-8")

    # 分野別インデックス（年度をまたいで同じ論点を続けて解ける。実際の学習で最も使う導線）
    by_field: dict[str, list[dict]] = {}
    for q in all_q:
        by_field.setdefault(q["field"], []).append(q)
    (OUT / "by-field").mkdir(exist_ok=True)
    for field, qs in by_field.items():
        qs.sort(key=lambda q: (q["year"], q["section"], q["no"]))
        rows = "".join(
            f'<tr><td class="no"><a href="../{q["year"]}/{q["section"]}-{q["no"]:02d}.html">'
            f'{JP_YEAR[q["year"]][2:]} 問題{q["section"]} No.{q["no"]}</a></td>'
            f'<td>{esc(q["mode"])}{"・応用能力" if q["applied"] else ""}</td>'
            f'<td>{"・".join(str(a) for a in (q.get("accepted") or q["answers"]))}</td>'
            f'<td>{esc(q["stem"][:46])}…</td></tr>' for q in qs)
        page = FIELD_PAGE.get(field, "")
        link = (f'<p>この分野の理論: <a href="../../theory/{page}.html">{esc(field)}</a></p>'
                if page else "")
        body = (f"<h1>{esc(field)} の過去問（分野別）</h1>"
                f"<p>令和3〜7年度 第一次検定から {len(qs)} 問。{link}</p>"
                '<div class="tablewrap"><table class="idx"><thead><tr>'
                "<th>出題</th><th>区分</th><th>正答</th><th>出題内容</th>"
                "</tr></thead><tbody>" + rows + "</tbody></table></div>")
        crumb = ('<nav class="crumb"><a href="../../index.html">トップ</a> ／ '
                 f'<a href="../index.html">過去問解説</a> ／ 分野別 ／ {esc(field)}</nav>')
        (OUT / "by-field" / f"{page or field}.html").write_text(
            SHELL.format(title=f"{field}の過去問", rel="../../", crumb=crumb, body=body),
            encoding="utf-8")

    done = sum(1 for q in all_q if (expl.get(q["id"]) or {}).get("choices"))
    cards = "".join(
        f'<li><a href="{y}/index.html"><span class="t">{JP_YEAR[y]}</span>'
        f'<span class="d">{len(by_year[y])}問</span></a></li>' for y in YEARS)
    fcards = "".join(
        f'<li><a href="by-field/{FIELD_PAGE.get(f, f)}.html"><span class="t">{esc(f)}</span>'
        f'<span class="d">{len(by_field[f])}問</span></a></li>'
        for f in sorted(by_field, key=lambda x: -len(by_field[x])))
    crumb = '<nav class="crumb"><a href="../index.html">トップ</a> ／ 過去問解説</nav>'
    top = (f"<h1>過去問解説</h1><p>令和3〜7年度 第一次検定 全{len(all_q)}問。"
           f"解説作成済み {done} 問 / {len(all_q)} 問。</p>"
           f'<h2>年度別</h2><ul class="cards">{cards}</ul>'
           f'<h2>分野別（年度横断）</h2>'
           f'<p>同じ論点を年度をまたいで続けて解ける。弱い分野を潰すのに向く。</p>'
           f'<ul class="cards">{fcards}</ul>')
    (OUT / "index.html").write_text(
        SHELL.format(title="過去問解説", rel="../", crumb=crumb, body=top), encoding="utf-8")

    print(f"  解説 {written} ページ（解説本文あり {done} 問）-> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
