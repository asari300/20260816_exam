#!/usr/bin/env python3
"""Ankiカードを生成する（TSV と .apkg の両方）。

カードは3種類。
  公式カード  doc/data/theory/formulas.yaml から自動生成（記号・単位・適用条件つき）
  理論カード  doc/data/cards/theory_cards.yaml（手書き）
  択一カード  doc/data/cards/mcq_cards.yaml（手書き・四肢択一）

出力
  doc/anki/kankoji_formula.tsv / kankoji_theory.tsv / kankoji_mcq.tsv
  doc/anki/1級管工事施工管理技士.apkg
  doc/anki/COUNTS.md, IMPORT.md

ノートタイプごとにファイルを分けている。1ファイルに複数のノートタイプを混ぜると
`#notetype column` の経路に入り、インポート画面のドロップダウンに
上書きされる既知の不具合を踏むため。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

from kankoji.ankifmt import to_anki_html, tag, tsv_header

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "doc" / "data" / "cards"
FORMULAS = ROOT / "doc" / "data" / "theory" / "formulas.yaml"
EXAMS = ROOT / "doc" / "data" / "exams"
OUT = ROOT / "doc" / "anki"

DECK_ROOT = "1級管工事施工管理技士"

# 一度だけ生成してハードコードした ID。これを変えるとAnki側で別デッキ・別ノートタイプ
# として扱われ、学習履歴が切れるので絶対に再生成しないこと。
MODEL_IDS = {"formula": 1739284510, "theory": 1739284511, "mcq": 1739284512}
DECK_IDS = {
    "公式": 1893054720, "原論": 1893054721, "電気工学": 1893054722,
    "建築学": 1893054723, "空調設備": 1893054724, "衛生設備": 1893054725,
    "機器・材料": 1893054726, "設計図書": 1893054727, "施工管理法": 1893054728,
    "法規": 1893054729, "択一": 1893054730,
}

FIELD_ORDER = ["原論", "電気工学", "建築学", "空調設備", "衛生設備",
               "機器・材料", "設計図書", "施工管理法", "法規"]


# --------------------------------------------------------------------------- 収集

def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}


def formula_cards() -> list[dict]:
    """公式集から「名称→式」と「式の使いどころ」の2枚ずつを作る。"""
    data = load_yaml(FORMULAS)
    out: list[dict] = []

    for f in data["formulas"]:
        vars_txt = "　".join(
            f"${v['sym']}$：{v['desc']}〔{v.get('unit', '-')}〕" for v in (f.get("vars") or []))
        back = f"$${f['latex']}$$"
        if vars_txt:
            back += "\n" + vars_txt
        out.append({
            "id": f["id"], "deck": f"{DECK_ROOT}::公式::{f['field']}",
            "front": f"【{f['topic']}】{f['name']}　の式は？",
            "back": back,
            "extra": f.get("conditions", ""),
            "tags": [tag("分野", f["field"]), tag("形式", "公式"), tag("公式", f["id"])],
        })
        if f.get("note"):
            out.append({
                "id": f["id"] + "-P", "deck": f"{DECK_ROOT}::公式::{f['field']}",
                "front": f"【{f['topic']}】{f['name']}　を使うときの要点・引っかけは？",
                "back": f["note"],
                "extra": f"$${f['latex']}$$",
                "tags": [tag("分野", f["field"]), tag("形式", "公式"),
                         tag("公式", f["id"]), tag("要点")],
            })

    for c in data["constants"]:
        sym = f"（$={c['symbol']}$）" if c["symbol"] != "-" else ""
        out.append({
            "id": "K-" + c["name"], "deck": f"{DECK_ROOT}::公式::定数",
            "front": f"{c['name']}{sym} の値は？",
            "back": f"**{c['value']} {c['unit']}**",
            "extra": c.get("note", ""),
            "tags": [tag("形式", "定数")],
        })
    return out


def theory_cards() -> list[dict]:
    data = load_yaml(CARDS / "theory_cards.yaml")
    out = []
    for c in data.get("cards", []):
        out.append({
            "id": c["id"], "deck": f"{DECK_ROOT}::理論::{c['field']}",
            "front": c["front"], "back": c["back"], "extra": c.get("note", ""),
            "tags": [tag("分野", c["field"]), tag("形式", "理論"),
                     tag("重要度", c.get("importance", "B"))]
                    + [tag("論点", t) for t in (c.get("topics") or [])],
        })
    return out


def mcq_cards() -> list[dict]:
    data = load_yaml(CARDS / "mcq_cards.yaml")
    out = []
    for c in data.get("cards", []):
        ans = c["answer"] if isinstance(c["answer"], list) else [c["answer"]]
        body = c["question"] + "\n" + "\n".join(
            f"({i + 1}) {t}" for i, t in enumerate(c["choices"]))
        out.append({
            "id": c["id"], "deck": f"{DECK_ROOT}::択一::{c['field']}",
            "front": body,
            "back": "**正答 " + "・".join(f"({a})" for a in ans) + "**",
            "extra": c.get("explanation", ""),
            "tags": [tag("分野", c["field"]), tag("形式", "択一"),
                     tag("重要度", c.get("importance", "B"))],
        })
    return out


# --------------------------------------------------------------------------- 出力

def write_tsv(path: Path, notetype: str, cards: list[dict]) -> None:
    cols = ["デッキ", "ID", "表", "裏", "補足", "タグ"]
    lines = [tsv_header(notetype, cols, tags_col=len(cols))]
    for c in cards:
        row = [c["deck"], c["id"], to_anki_html(c["front"]), to_anki_html(c["back"]),
               to_anki_html(c.get("extra") or ""), " ".join(c["tags"])]
        lines.append("\t".join(row))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


CSS = """.card{font-family:"Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;
font-size:19px;line-height:1.8;text-align:left;color:#1a1a1a;background:#fff;padding:1em}
.id{font-size:.7em;color:#8a94a0}
.extra{margin-top:.9em;padding-top:.7em;border-top:1px solid #e2e6ea;
font-size:.88em;color:#5b6570}
hr#answer{border:0;border-top:2px solid #0b5fa5;margin:1em 0}
"""


def build_apkg(groups: dict[str, list[dict]]) -> Path | None:
    try:
        import genanki
    except ImportError:
        print("  genanki が無いため .apkg は生成しない", file=sys.stderr)
        return None

    fields = [{"name": n} for n in ("ID", "表", "裏", "補足")]
    tmpl = [{
        "name": "Card 1",
        "qfmt": '<div class="id">{{ID}}</div>{{表}}',
        "afmt": '{{FrontSide}}<hr id="answer">{{裏}}'
                '{{#補足}}<div class="extra">{{補足}}</div>{{/補足}}',
    }]
    models = {k: genanki.Model(v, f"管工事{ {'formula':'公式','theory':'理論','mcq':'過去問型'}[k] }",
                               fields=fields, templates=tmpl, css=CSS)
              for k, v in MODEL_IDS.items()}

    decks: dict[str, "genanki.Deck"] = {}
    nid = 0
    for kind, cards in groups.items():
        for c in cards:
            name = c["deck"]
            if name not in decks:
                nid += 1
                decks[name] = genanki.Deck(1893054800 + nid, name)

            class Note(genanki.Note):
                @property
                def guid(self):                       # ID だけをハッシュして同一性を保つ
                    return genanki.guid_for("kankoji", self.fields[0])

            decks[name].add_note(Note(
                model=models[kind],
                fields=[c["id"], to_anki_html(c["front"]), to_anki_html(c["back"]),
                        to_anki_html(c.get("extra") or "")],
                tags=c["tags"]))

    path = OUT / f"{DECK_ROOT}.apkg"
    genanki.Package(list(decks.values())).write_to_file(str(path))
    return path


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    groups = {"formula": formula_cards(), "theory": theory_cards(), "mcq": mcq_cards()}

    write_tsv(OUT / "kankoji_formula.tsv", "管工事公式", groups["formula"])
    write_tsv(OUT / "kankoji_theory.tsv", "管工事理論", groups["theory"])
    write_tsv(OUT / "kankoji_mcq.tsv", "管工事過去問型", groups["mcq"])

    apkg = build_apkg(groups)
    total = sum(len(v) for v in groups.values())

    counts = ["# カード枚数", "", "| 種別 | 枚数 |", "| --- | ---: |"]
    for k, label in (("formula", "公式カード"), ("theory", "理論カード"), ("mcq", "択一カード")):
        counts.append(f"| {label} | {len(groups[k])} |")
    counts += [f"| **合計** | **{total}** |", ""]
    (OUT / "COUNTS.md").write_text("\n".join(counts), encoding="utf-8")

    (OUT / "IMPORT.md").write_text(IMPORT_DOC, encoding="utf-8")

    for k, label in (("formula", "公式"), ("theory", "理論"), ("mcq", "択一")):
        print(f"  {label}カード {len(groups[k]):4d} 枚")
    print(f"  合計 {total} 枚 -> {OUT}")
    if apkg:
        print(f"  .apkg {apkg.stat().st_size // 1024} KB")
    return 0


IMPORT_DOC = """# Anki への取り込み方

## TSV（推奨・差分更新しやすい）

1. Anki の「ファイル → 読み込み」で `kankoji_*.tsv` を選ぶ。
2. ファイル先頭のヘッダ指令でノートタイプ・デッキ・タグ列が自動設定される。
   **インポート画面でノートタイプやデッキのドロップダウンを触らないこと。**
   触るとファイル側の指定が上書きされる（Anki の既知の挙動）。
3. 「既存のノートを更新」を選べば、同じIDのカードは学習履歴を保ったまま更新される。

3ファイルはノートタイプが異なるので、それぞれ別に読み込む。

## .apkg（そのまま使える）

`1級管工事施工管理技士.apkg` をダブルクリックするか、
Anki の「ファイル → 読み込み」で開く。デッキ階層・カードテンプレート・CSS 込み。

## 数式について

数式は MathJax の記法（`\\(...\\)` / `\\[...\\]`）で入っている。
Anki 2.1 以降・AnkiMobile・AnkiDroid では **追加インストールなしで描画される**。
LaTeX のインストールは不要。

## デッキ構成

```
1級管工事施工管理技士
├── 公式::（分野別）／公式::定数
├── 理論::（9分野）
└── 択一::（9分野）
```

タグは `分野::流体工学` `形式::公式` `重要度::A` のように階層化してある。
"""


if __name__ == "__main__":
    raise SystemExit(main())
