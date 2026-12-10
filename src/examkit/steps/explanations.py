"""過去問の解説を 1問1ページ の HTML で生成する。

各ページの構成:
  パンくず / 年度・区分・問題番号 / 分野 / 必須か選択か
  → 問題（PDFから切り出した画像 ＋ 抽出テキスト）
  → 「正答と解説を表示」（details。自己採点できるよう既定で閉じる）
      正答 / 選択肢ごとの解説 / 関連理論・公式へのリンク
  → 前後ナビ・年度インデックスへ戻る

解説の原稿は `content/explanations/{年度}.yaml`。まだ書けていない問題も
ページ自体は生成し、「解説準備中」と明示する（リンク切れを作らないため）。

問題の見せ方は exam.yaml の `format.unit` で選ぶ。**試験名では分岐しない。**

    question  1問1答。選択肢ごとの検討を並べる
    blank     空欄ごとに正答と配点がある。正答表を並べ、空欄ごとに解説を付ける
"""

from __future__ import annotations

import json
import os
import re

import yaml

from .. import site
from ..config import item_key
from ..site import esc, rich


def make_linkify(exam, ids: set[str]):
    """本文中の `R7-A-16` のような問題IDを、その解説ページへのリンクにする関数を作る。

    解説には「R6-A-28 でも同じ論点」といった相互参照を多数書いてある。
    平文のままでは辿れないので、ここでリンクに変える。
    IDの形は試験ごとに違う（年度の記法・区分の記号）ので、正典の年度と
    区分から組み立てる。ページが無いID（小問を持つ問の問番号だけ書いたもの等）は
    リンクにしない。`ids` は生成するページの問題ID。
    """
    pattern = re.compile(exam.qid_re)

    def linkify(s: str, self_id: str, rel: str = "../") -> str:
        def sub(m: re.Match) -> str:
            qid = m.group(0)
            if qid == self_id or qid not in ids:    # 自分自身・ページの無いIDはリンクにしない
                return qid
            year, sec, key = qid.split("-")
            no, sub = re.fullmatch(r"(\d+)([a-z]?)", key).groups()   # 小問 (a)(b) は 15a
            return (f'<a href="{rel}{year}/{sec}-{key}.html">'
                    f'{exam.year_label(year)} '
                    f'{exam.question_label({"section": sec, "no": int(no), "sub": sub})}</a>')
        return pattern.sub(sub, s)

    return linkify


def load_expl(exam) -> dict[str, dict]:
    """解説本体を読み、計算手順のオーバーレイを重ねる。

    計算の途中式は `_steps*.yaml` に分けてある。本体のYAMLは1問あたり
    数十行あって大きいので、後から手順だけを足したいときに
    本体を触らずに済むようにしている。1本にまとめず `_steps_R05_A.yaml` の
    ように年度・科目ごとに分けてあってもよいので、`_steps.yaml` 単体ではなく
    `_steps*.yaml` すべてを対象にする。
    """
    out: dict[str, dict] = {}
    if exam.expl_dir.exists():
        for path in sorted(exam.expl_dir.glob("[!_]*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            out.update(data.get("questions") or {})

    for steps_path in sorted(exam.expl_dir.glob("_steps*.yaml")):
        steps = (yaml.safe_load(steps_path.read_text(encoding="utf-8")) or {}).get("steps") or {}
        for qid, v in steps.items():
            if qid in out:
                out[qid]["steps"] = v
    return out


def scale(exam) -> str:
    """「解答60問・1問1点」/「配点790点・空欄ごとに採点」のような一行。"""
    if exam.unit == "blank":
        per = "・".join(f"{exam.section_label(s)} {exam.section_points(s)}点"
                        for s in exam.sections)
        return f"配点 {per}（空欄ごとに採点）"
    custom = exam.cfg.get("scoring", {}).get("scale_text")   # 配点が1問1点でない試験
    return custom or f"解答{exam.answers_total}問・1問1点"


def gate_name(exam) -> str:
    """独立した足切りが掛かる区分の名前（例: 応用能力）。無ければ空。"""
    gates = exam.cfg.get("scoring", {}).get("gates") or []
    return gates[0]["name"] if gates else ""


def mode_tags(exam, q: dict) -> str:
    tags = [f'<span class="tag">{esc(q["field"])}</span>']
    cls = "req" if q["mode"] == "必須" else "sel"
    tags.append(f'<span class="tag {cls}">{esc(q["mode"])}問題</span>')
    if q["applied"]:
        tags.append(f'<span class="tag app">{esc(gate_name(exam))}（四肢択二）</span>')
    if q.get("points"):
        tags.append(f'<span class="tag">{q["points"]}点</span>')
    if q.get("n_blanks"):
        tags.append(f'<span class="tag">空欄{q["n_blanks"]}</span>')
    if q.get("has_figure"):
        tags.append('<span class="tag">図表あり</span>')
    return "".join(tags)


def answer_brief(exam, q: dict) -> str:
    """一覧の «正答» 欄。空欄式は数が多いので先頭だけ出す。"""
    if exam.unit == "blank":
        got = [b["answer"] for b in q.get("blanks") or []]
        head = "".join(got[:8])
        return esc(head + ("…" if len(got) > 8 else ""))
    return "・".join(str(a) for a in (q.get("accepted") or q["answers"]))


def has_explanation(exam, e: dict) -> bool:
    return bool(e.get("blanks")) if exam.unit == "blank" else bool(e.get("choices"))


def images_html(q: dict) -> str:
    return "".join(
        f'<div class="qimg"><img src="../../assets/figs/{i}" alt="{q["id"]} 問題文"'
        f' loading="lazy"></div>' for i in q.get("images", []))


def related_html(exam, q: dict, e: dict, fnames: dict[str, str]) -> str:
    links = []
    page = exam.field_page(q["field"])
    if page:
        links.append(f'<a href="../../theory/{page}.html">{esc(q["field"])}の理論</a>')
    for fid in e.get("formulas") or []:
        links.append(f'<a href="../../theory/00-formulas.html">{esc(fnames.get(fid, fid))}</a>')
    return "<h3>関連</h3><p>" + " ／ ".join(links) + "</p>" if links else ""


def source_html(exam, q: dict) -> str:
    """出典表示。ページ番号は «PDFの何ページ目か» で表す（0起点の索引に +1）。

    設問文を持てない試験では1問が何ページにもまたがるので、範囲で示す。
    """
    if not q.get("pages"):
        return ""
    pdf_rel = os.path.relpath(exam.pdf_dir, exam.expl_html / q["year"]).replace(os.sep, "/")
    first = q["pages"][0] + 1
    span = (f'p.{first}〜{q["pages"][-1] + 1}'
            if exam.questions_mode == "image" and len(q["pages"]) > 1 else f'p.{first}')
    return (f'<p class="source">出典: '
            f'<a href="{pdf_rel}/{q["source_pdf"]}#page={first}">'
            f'{q["source_pdf"]} {span}</a></p>')


def steps_html(e: dict) -> str:
    """計算問題の途中式。1行1ステップで、どこで何をしたかを追えるようにする。"""
    if not e.get("steps"):
        return ""
    rows = "".join(
        f'<li><span class="stepwhat">{esc(s.get("what", ""))}</span>'
        f'<span class="stepcalc">{esc(s.get("calc", ""))}</span></li>' for s in e["steps"])
    return f'<h3>計算の手順</h3><ol class="steps">{rows}</ol>'


def question_html(exam, q: dict, expl: dict, fnames: dict[str, str], linkify) -> str:
    """1問ぶんのページ本体。採点の単位で見せ方を選ぶ。"""
    if exam.unit == "blank":
        return question_html_blanks(exam, q, expl, fnames, linkify)
    return question_html_choices(exam, q, expl, fnames, linkify)


# --------------------------------------------------------------------------- blank
# 空欄ごとに正答と配点がある試験。設問文はPDFのページ画像でしか読めないので、
# 「ページ画像を見て解く → 正答表で自己採点する」導線にしてある。

def question_html_blanks(exam, q: dict, expl: dict, fnames: dict[str, str],
                         linkify) -> str:
    e = expl.get(q["id"]) or {}
    label = f'{exam.year_label(q["year"])} {exam.question_label(q)}'
    parts = [f"<h1>{esc(label)}</h1>",
             f'<div class="qhead">{mode_tags(exam, q)}</div>',
             images_html(q)]

    notes = e.get("blanks") or {}
    rows = []
    for b in q["blanks"]:
        why = notes.get(b["no"]) or notes.get(int(b["no"]) if b["no"].isdigit() else b["no"]) or ""
        remark = b.get("remark") or ""
        rows.append(
            f'<tr><td class="no">{esc(b["no"])}</td>'
            f'<td>{esc(b.get("group") or "")}</td>'
            f'<td class="ansym">{esc(b["answer"])}</td>'
            f'<td>{b["points"]}</td>'
            f'<td>{linkify(esc(why), q["id"]) or esc(remark)}</td></tr>')
    table = ('<div class="tablewrap"><table class="idx"><thead><tr>'
             "<th>空欄</th><th>小問</th><th>正答</th><th>配点</th><th>ねらい・注意</th>"
             "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")

    body = [f'<div class="correct">配点 {q["points"]}点／空欄 {q["n_blanks"]}か所</div>']
    if e.get("summary"):
        body.append(f"<p><strong>{esc(e['summary'])}</strong></p>")
    if e.get("explanation"):
        body.append(f"<p>{linkify(esc(e['explanation']), q['id'])}</p>")
    body.append(table)
    body.append(steps_html(e))
    if not has_explanation(exam, e):
        body.append('<p class="todo">空欄ごとの解説は準備中です（正答と配点は公式発表のとおり）。</p>')
    body.append(related_html(exam, q, e, fnames))
    body.append(source_html(exam, q))

    parts.append('<details class="ans"><summary>正答と配点を表示</summary>'
                 f'<div class="ansbody">{"".join(body)}</div></details>')
    return "\n".join(parts)


# --------------------------------------------------------------------------- question

def choices_html(exam, items: list[tuple[str, str]]) -> str:
    """抽出テキスト内の選択肢一覧（正誤マークなし）。items は (記号, 本文) のリスト。

    番号の試験は `<ol>` の自動採番がそのまま 1,2,3,4 になるので今までどおり使う
    （既存2試験の出力を1バイトも変えないため、ここは元のコードと同じ形のまま）。
    記号の試験は `<ol>` の採番では ア イ ウ にならないので `<ul>` にして、
    各項目の先頭に記号を明示するラベルを置く。
    """
    if exam.choice_style == "kana":
        lis = "".join(f'<li><b class="clabel">{esc(k)}</b>{esc(v)}</li>' for k, v in items)
        return f'<ul class="choices sym">{lis}</ul>'
    lis = "".join(f"<li>{esc(v)}</li>" for _k, v in items)
    return f'<ol class="choices">{lis}</ol>'


def choice_review_html(exam, rows: list[tuple[str, str, bool, str]]) -> str:
    """選択肢ごとの検討。rows は (記号, 本文, 正答か, 解説HTML) のリスト。

    正誤の色付けは既存どおり li の class で行う。記号を見せる必要がある試験
    （kana）だけ、その手前に `<b class="clabel">` を足す。
    """
    kana = exam.choice_style == "kana"
    lis = []
    for k, v, ok, why in rows:
        label = f'<b class="clabel">{esc(k)}</b>' if kana else ""
        lis.append(f'<li class="{"ok" if ok else ""}">{label}{esc(v)}'
                   f'<span class="why">{why}</span></li>')
    tag, cls = ("ul", "choices sym") if kana else ("ol", "choices")
    return f'<{tag} class="{cls}">{"".join(lis)}</{tag}>'


def expl_lookup(ch: dict, k: str) -> str:
    """選択肢ごとの解説を引く。原稿のキーが数字でも記号でも通るようにする。"""
    try:
        v = ch.get(int(k))
    except ValueError:
        v = None
    return v or ch.get(k) or ""


def question_html_choices(exam, q: dict, expl: dict, fnames: dict[str, str],
                          linkify) -> str:
    accepted = q.get("accepted") or q["answers"]
    acc_keys = {str(a) for a in accepted}
    label = f'{exam.year_label(q["year"])} {exam.question_label(q)}'
    parts = [
        f"<h1>{esc(label)}</h1>",
        f'<div class="qhead">{mode_tags(exam, q)}</div>',
        images_html(q),
        '<details><summary>抽出テキスト（検索・読み上げ用）</summary>'
        f'<div class="stem">{esc(q["stem"])}</div>'
        + choices_html(exam, sorted(q["choices"].items()))
        + "</details>",
    ]

    if q.get("note"):
        parts.append(f'<div class="note">公式訂正: {esc(q["note"])}</div>')

    e = expl.get(q["id"]) or {}
    qid = q["id"]
    ans_txt = "・".join(exam.choice_label(a) for a in accepted)
    body = [f'<div class="correct">正答 {ans_txt}'
            + (f'（{q["n_required"]}つ選ぶ）' if q["n_required"] > 1 else "") + "</div>"]

    if e.get("summary"):
        body.append(f"<p><strong>{esc(e['summary'])}</strong></p>")
    if e.get("explanation"):
        body.append(f"<p>{linkify(esc(e['explanation']), qid)}</p>")
    body.append(steps_html(e))

    ch = e.get("choices") or {}
    if ch:
        rows = [(k, v, k in acc_keys, linkify(esc(expl_lookup(ch, k)), qid))
                for k, v in sorted(q["choices"].items())]
        body.append('<h3>選択肢ごとの検討</h3>' + choice_review_html(exam, rows))
    else:
        body.append('<p class="todo">解説は準備中です。</p>')

    body.append(related_html(exam, q, e, fnames))
    body.append(source_html(exam, q))

    parts.append('<details class="ans"><summary>正答と解説を表示</summary>'
                 f'<div class="ansbody">{"".join(body)}</div></details>')
    return "\n".join(parts)


def build_traps(exam, qindex: dict[str, dict], mathjax: str) -> int:
    """頻出論点（引っかけの型）を1ページにまとめる。

    年度別・分野別インデックスは «その問題を解く» ための導線だが、
    こちらは «同じ型の誤りを二度と踏まない» ための導線。直前期に効く。
    引用する問題は現物の選択肢を確認したものだけ。存在しないIDは弾く。
    """
    src = exam.expl_dir / "_traps.yaml"
    if not src.exists():
        return 0
    groups = (yaml.safe_load(src.read_text(encoding="utf-8")) or {}).get("groups") or []

    secs, n = [], 0
    for g in groups:
        blocks = []
        for t in g["traps"]:
            links = []
            for qid in t.get("qids") or []:
                q = qindex.get(qid)
                if q is None:                       # 原稿の書き間違いを黙って通さない
                    raise SystemExit(f"_traps.yaml: 存在しない問題ID {qid}")
                links.append(f'<a href="{q["year"]}/{q["section"]}-{item_key(q)}.html">'
                             f'{exam.year_label(q["year"])} '
                             f'{exam.question_label(q)}</a>')
            cards = "".join(f"<code>{esc(c)}</code> " for c in (t.get("cards") or []))
            src_line = (f'<div class="src">出題: {"".join(links)}'
                        + (f'　／　練習カード: {cards}' if cards else "") + "</div>")
            blocks.append(
                f'<div class="trap"><h3>{rich(t["title"])}</h3><dl>'
                f'<dt class="x">✗</dt><dd>{rich(t["wrong"])}</dd>'
                f'<dt class="o">✓</dt><dd>{rich(t["right"])}</dd>'
                f'<dt>なぜ</dt><dd>{rich(t["why"])}</dd>'
                f'</dl>{src_line}</div>')
            n += 1
        secs.append(f'<h2>{esc(g["name"])}</h2>' + "".join(blocks))

    body = ("<h1>頻出論点（引っかけの型）</h1>"
            f"<p>{esc(exam.years_label)}の実際の選択肢を突き合わせて、年度をまたいで"
            f"繰り返し問われている {n} 論点だけを抜き出したもの。"
            "「✗ の型」を見た瞬間に切れるようになれば、失点は大きく減る。</p>"
            + "".join(secs))
    write(exam, exam.expl_html / "traps.html", "頻出論点", body, "../", mathjax,
          site.crumbs(("トップ", "../index.html"), ("過去問解説", "index.html"),
                      ("頻出論点", "")))
    return n


def write(exam, path, title: str, body: str, rel: str, mathjax: str, crumb: str) -> None:
    path.write_text(
        site.page(title, body, rel=rel, mathjax=mathjax, suffix=exam.name, crumb=crumb,
                  css=("style.css", "explain.css")),
        encoding="utf-8")


def main(exam) -> int:
    exam.expl_html.mkdir(parents=True, exist_ok=True)
    exam.assets_dir.mkdir(parents=True, exist_ok=True)
    (exam.assets_dir / "explain.css").write_text(site.EXPLAIN_CSS, encoding="utf-8")
    mathjax = site.MATHJAX_FILE if (exam.assets_dir / site.MATHJAX_FILE).exists() \
        else site.MATHJAX_URL

    expl = load_expl(exam)
    fnames = {f["id"]: f["name"]
              for f in yaml.safe_load(exam.formulas.read_text(encoding="utf-8"))["formulas"]}
    all_q: list[dict] = []
    for y in exam.years:
        all_q += json.loads(
            (exam.questions_dir / f"{y}.json").read_text(encoding="utf-8"))["questions"]
    linkify = make_linkify(exam, {q["id"] for q in all_q})

    by_year: dict[str, list[dict]] = {}
    for q in all_q:
        by_year.setdefault(q["year"], []).append(q)

    order = {sec: i for i, sec in enumerate(exam.sections)}   # exam.yaml の並び順
    written = 0
    for year, qs in by_year.items():
        (exam.expl_html / year).mkdir(parents=True, exist_ok=True)
        qs.sort(key=lambda q: (order[q["section"]], q["no"], q.get("sub", "")))
        for i, q in enumerate(qs):
            label = exam.question_label(q)
            crumb = site.crumbs(("トップ", "../../index.html"),
                                ("過去問解説", "../index.html"),
                                (exam.year_label(year), "index.html"), (label, ""))
            prev = (f'← <a href="{qs[i-1]["section"]}-{item_key(qs[i-1])}.html">'
                    f'{exam.question_label(qs[i-1])}</a>' if i else "")
            nxt = (f'<a href="{qs[i+1]["section"]}-{item_key(qs[i+1])}.html">'
                   f'{exam.question_label(qs[i+1])}</a> →' if i + 1 < len(qs) else "")
            body = question_html(exam, q, expl, fnames, linkify) + (
                f'<div class="pager"><div>{prev}</div>'
                f'<div><a href="index.html">{exam.year_label(year)}の一覧</a></div>'
                f'<div>{nxt}</div></div>')
            write(exam, exam.expl_html / year / f'{q["section"]}-{item_key(q)}.html',
                  f"{exam.year_label(year)} {label}", body, "../../", mathjax, crumb)
            written += 1

        rows = []
        for q in qs:
            done = "done" if has_explanation(exam, expl.get(q["id"]) or {}) else "undone"
            rows.append(
                f'<tr><td class="no"><a href="{q["section"]}-{item_key(q)}.html">'
                f'{esc(exam.question_label(q))}</a></td>'
                f'<td>{esc(q["field"])}</td><td>{esc(q["mode"])}'
                f'{"・" + gate_name(exam) if q["applied"] else ""}</td>'
                f'<td>{answer_brief(exam, q)}</td>'
                f'<td>{esc(site.question_brief(exam, q, 40))}</td>'
                f'<td class="{done}">{"解説あり" if done == "done" else "準備中"}</td></tr>')
        breakdown = "・".join(f"{exam.section_label(s)} {exam.section_count(s)}問"
                              for s in exam.sections)
        idx = (f"<h1>{esc(exam.year_label(year))} {esc(exam.stage)}</h1>"
               f"<p>全{len(qs)}問（{esc(breakdown)}）／{esc(scale(exam))}</p>"
               '<div class="tablewrap"><table class="idx"><thead><tr>'
               "<th>問題</th><th>分野</th><th>区分</th><th>正答</th><th>出題内容</th><th>解説</th>"
               "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
        write(exam, exam.expl_html / year / "index.html",
              f"{exam.year_label(year)} 一覧", idx, "../../", mathjax,
              site.crumbs(("トップ", "../../index.html"), ("過去問解説", "../index.html"),
                          (exam.year_label(year), "")))

    # 分野別インデックス（年度をまたいで同じ論点を続けて解ける。実際の学習で最も使う導線）
    by_field: dict[str, list[dict]] = {}
    for q in all_q:
        by_field.setdefault(q["field"], []).append(q)
    (exam.expl_html / "by-field").mkdir(exist_ok=True)
    for field, qs in by_field.items():
        qs.sort(key=lambda q: (q["year"], order[q["section"]], q["no"], q.get("sub", "")))
        rows = "".join(
            f'<tr><td class="no"><a href="../{q["year"]}/{q["section"]}-{item_key(q)}.html">'
            f'{esc(exam.year_label(q["year"]))} {esc(exam.question_label(q))}</a></td>'
            f'<td>{esc(q["mode"])}{"・" + gate_name(exam) if q["applied"] else ""}</td>'
            f'<td>{answer_brief(exam, q)}</td>'
            f'<td>{esc(site.question_brief(exam, q, 46))}</td></tr>' for q in qs)
        page_slug = exam.field_page(field)
        link = (f'<p>この分野の理論: <a href="../../theory/{page_slug}.html">'
                f'{esc(field)}</a></p>' if page_slug else "")
        body = (f"<h1>{esc(field)} の過去問（分野別）</h1>"
                f"<p>{esc(exam.years_label)} {esc(exam.stage)}から {len(qs)} 問。{link}</p>"
                '<div class="tablewrap"><table class="idx"><thead><tr>'
                "<th>出題</th><th>区分</th><th>正答</th><th>出題内容</th>"
                "</tr></thead><tbody>" + rows + "</tbody></table></div>")
        write(exam, exam.expl_html / "by-field" / f"{page_slug or field}.html",
              f"{field}の過去問", body, "../../", mathjax,
              site.crumbs(("トップ", "../../index.html"), ("過去問解説", "../index.html"),
                          ("分野別", ""), (field, "")))

    ntrap = build_traps(exam, {q["id"]: q for q in all_q}, mathjax)

    done = sum(1 for q in all_q if has_explanation(exam, expl.get(q["id"]) or {}))
    cards = "".join(
        f'<li><a href="{y}/index.html"><span class="t">{esc(exam.year_label(y))}</span>'
        f'<span class="d">{len(by_year[y])}問</span></a></li>' for y in exam.years)
    fcards = "".join(
        f'<li><a href="by-field/{exam.field_page(f) or f}.html">'
        f'<span class="t">{esc(f)}</span>'
        f'<span class="d">{len(by_field[f])}問</span></a></li>'
        for f in sorted(by_field, key=lambda x: -len(by_field[x])))
    top = (f"<h1>過去問解説</h1><p>{esc(exam.years_label)} {esc(exam.stage)} "
           f"全{len(all_q)}問。解説作成済み {done} 問 / {len(all_q)} 問。</p>"
           f'<h2>年度別</h2><ul class="cards">{cards}</ul>'
           f'<h2>分野別（年度横断）</h2>'
           f'<p>同じ論点を年度をまたいで続けて解ける。弱い分野を潰すのに向く。</p>'
           f'<ul class="cards">{fcards}</ul>'
           + (f'<h2>頻出論点</h2><p>年度をまたいで繰り返し出ている引っかけの型を'
              f'{ntrap}件にまとめてある。直前期はここだけ通せばよい。</p>'
              f'<ul class="cards"><li><a href="traps.html">'
              f'<span class="t">引っかけの型</span>'
              f'<span class="d">{ntrap}論点</span></a></li></ul>' if ntrap else ""))
    write(exam, exam.expl_html / "index.html", "過去問解説", top, "../", mathjax,
          site.crumbs(("トップ", "../index.html"), ("過去問解説", "")))

    print(f"  解説 {written} ページ（解説本文あり {done} 問）-> {exam.rel(exam.expl_html)}")
    print(f"  頻出論点 {ntrap} 件")
    return 0
