"""Ankiカードを生成する（TSV と .apkg の両方）。

作れるカードは4種類。

  公式カード      content/theory/formulas.yaml から自動生成（記号・単位・適用条件つき）
  理論カード      content/cards/theory_cards.yaml（手書き）
  択一カード      content/cards/mcq_cards.yaml（手書き・四肢択一）
  応用能力カード  content/cards/mcq2_cards.yaml（手書き・四肢択二）
  穴埋めカード    content/cards/cloze_cards.yaml（手書き・空欄は `[[答え]]`）

**どれを作るかは exam.yaml の `anki.decks` に挙がっているものだけ。**
設問文をPDFから取れない試験では択一カードが作れないので、そこに挙げない。

出力は `dist/<slug>/`。デッキ名・ノートタイプID・ファイル名は exam.yaml が持つ。

ノートタイプごとにファイルを分けている。1ファイルに複数のノートタイプを混ぜると
`#notetype column` の経路に入り、インポート画面のドロップダウンに
上書きされる既知の不具合を踏むため。
"""

from __future__ import annotations

import shutil
from pathlib import Path

import yaml

from .. import cloze, symbols
from ..anki import build_apkg, tag, write_tsv


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}


# --------------------------------------------------------------------------- 収集

def formula_cards(exam) -> list[dict]:
    """公式集から「名称→式」と「式の使いどころ」の2枚ずつを作る。"""
    data = load_yaml(exam.formulas)
    out: list[dict] = []

    for f in data["formulas"]:
        vars_txt = "　".join(
            f"${v['sym']}$：{v['desc']}〔{v.get('unit', '-')}〕" for v in (f.get("vars") or []))
        back = f"$${f['latex']}$$"
        if vars_txt:
            back += "\n" + vars_txt
        out.append({
            "id": f["id"], "deck": exam.deck("formula", f["field"]),
            "front": f"【{f['topic']}】{f['name']}　の式は？",
            "back": back,
            "extra": f.get("conditions", ""),
            "tags": [tag("分野", f["field"]), tag("形式", "公式"), tag("公式", f["id"])],
        })
        if f.get("note"):
            out.append({
                "id": f["id"] + "-P", "deck": exam.deck("formula", f["field"]),
                "front": f"【{f['topic']}】{f['name']}　を使うときの要点・引っかけは？",
                "back": f["note"],
                "extra": f"$${f['latex']}$$",
                "tags": [tag("分野", f["field"]), tag("形式", "公式"),
                         tag("公式", f["id"]), tag("要点")],
            })

    for c in data["constants"]:
        sym = f"（$={c['symbol']}$）" if c["symbol"] != "-" else ""
        out.append({
            "id": "K-" + c["name"], "deck": exam.deck("formula", "定数"),
            "front": f"{c['name']}{sym} の値は？",
            "back": f"**{c['value']} {c['unit']}**",
            "extra": c.get("note", ""),
            "tags": [tag("形式", "定数")],
        })
    return out


def _with_symbols(kind: str, c: dict, back: str, gloss: dict) -> str:
    """裏面の末尾に「記号: …」を足す。数式に記号が無ければそのまま。"""
    sym = symbols.line(symbols.resolve(kind, c, gloss)[0])
    return back + "\n" + sym if sym else back


def theory_cards(exam) -> list[dict]:
    data = load_yaml(exam.cards_dir / "theory_cards.yaml")
    gloss = symbols.glossary(exam)
    return [{
        "id": c["id"], "deck": exam.deck("theory", c["field"]),
        "front": c["front"], "back": _with_symbols("theory", c, c["back"], gloss), "extra": c.get("note", ""),
        "tags": [tag("分野", c["field"]), tag("形式", "理論"),
                 tag("重要度", c.get("importance", "B"))]
                + [tag("論点", t) for t in (c.get("topics") or [])],
    } for c in data.get("cards", [])]


LETTERS = "ABCDEFGHIJ"


def choice_style(exam, kind: str) -> str:
    """デッキ設定 `choice_label` を "number" / "letter" に正規化する。他の値は誤記なので落とす。"""
    v = (exam.anki["decks"][kind].get("choice_label") or "number")
    if v not in ("number", "letter"):
        raise ValueError(f"{kind}.choice_label は number か letter（指定: {v!r}）")
    return v


def choice_marks(exam, kind: str, n: int) -> list[str]:
    """選択肢の記号。number = 1..n / letter = A..J"""
    if choice_style(exam, kind) == "letter":
        return [LETTERS[i] for i in range(n)]
    return [str(i + 1) for i in range(n)]


def answer_mark(exam, kind: str, mark: str) -> str:
    """正答の表示。number は (3)、letter は C。"""
    return mark if choice_style(exam, kind) == "letter" else f"({mark})"


def choice_line(exam, kind: str, mark: str, text: str) -> str:
    return f"{mark}. {text}" if choice_style(exam, kind) == "letter" else f"({mark}) {text}"


def _supplement(card: dict, base: str) -> str:
    """回答後に見える補足欄。関連コラム（`column:`）があれば見出しを付けて併記する。"""
    column = (card.get("column") or "").strip()
    parts = [base.strip()]
    if column:
        parts.append("【コラム】" + column)
    return "\n".join(p for p in parts if p)


def mcq_cards(exam) -> list[dict]:
    data = load_yaml(exam.cards_dir / "mcq_cards.yaml")
    gloss = symbols.glossary(exam)
    out = []
    for c in data.get("cards", []):
        ans = c["answer"] if isinstance(c["answer"], list) else [c["answer"]]
        marks = choice_marks(exam, "mcq", len(c["choices"]))
        body = cloze.select_front(c["question"], c["choices"]) + "\n" + "\n".join(
            choice_line(exam, "mcq", m, t) for m, t in zip(marks, c["choices"]))
        out.append({
            "id": c["id"], "deck": exam.deck("mcq", c["field"]),
            "front": body,
            "back": _with_symbols("mcq", c, "**正答 " + "・".join(
                answer_mark(exam, "mcq", marks[a - 1]) for a in ans) + "**", gloss),
            "extra": _supplement(c, c.get("explanation", "")),
            "tags": [tag("分野", c["field"]), tag("形式", "択一"),
                     tag("重要度", c.get("importance", "B"))],
        })
    return out


def mcq2_cards(exam) -> list[dict]:
    """四肢択二のカード。

    この区分には «全体とは別の足切り» があり、しかも1問1点・部分点なしなので、
    独立した練習トラックとして別デッキにする（exam.yaml の scoring.gates）。
    """
    data = load_yaml(exam.cards_dir / "mcq2_cards.yaml")
    gloss = symbols.glossary(exam)
    out = []
    for c in data.get("cards", []):
        ans = sorted(c["answer"])
        marks = choice_marks(exam, "mcq2", len(c["choices"]))
        body = (cloze.select_front(c["question"], c["choices"]) + "\n（適当でないものは二つある。二つとも答えよ）\n"
                + "\n".join(choice_line(exam, "mcq2", m, t)
                             for m, t in zip(marks, c["choices"])))
        out.append({
            "id": c["id"], "deck": exam.deck("mcq2", c["field"]),
            "front": body,
            "back": _with_symbols("mcq2", c, "**正答 " + "・".join(
                answer_mark(exam, "mcq2", marks[a - 1]) for a in ans) + "**", gloss),
            "extra": _supplement(c, c.get("explanation", "")),
            "tags": [tag("分野", c["field"]), tag("形式", "応用能力"), tag("四肢択二"),
                     tag("重要度", c.get("importance", "A"))],
        })
    return out


def cloze_cards(exam) -> list[dict]:
    """穴埋めカード。

    択一は «与えられた4つから選ぶ» 練習だが、穴埋めは «自分で思い出す» 練習で、
    定義や数値のように «選択肢を見れば分かるが、白紙からは出てこない» ところに効く。
    空欄の作り方（□の中に ?、幅は答えに合わせる）は `examkit/cloze.py` に閉じてある。
    """
    data = load_yaml(exam.cards_dir / "cloze_cards.yaml")
    gloss = symbols.glossary(exam)
    return [{
        "id": c["id"], "deck": exam.deck("cloze", c["field"]),
        "front": cloze.front(c["text"]),
        "back": _with_symbols("cloze", c, cloze.back(c["text"]), gloss),
        "extra": _supplement(c, c.get("note", "")),
        "tags": [tag("分野", c["field"]), tag("形式", "穴埋め"),
                 tag("重要度", c.get("importance", "B"))]
                + [tag("論点", t) for t in (c.get("topics") or [])],
    } for c in data.get("cards", [])]


LABELS = {"formula": "公式カード", "theory": "理論カード",
          "mcq": "択一カード", "mcq2": "応用能力カード（四肢択二）",
          "cloze": "穴埋めカード"}
BUILDERS = {"formula": formula_cards, "theory": theory_cards,
            "mcq": mcq_cards, "mcq2": mcq2_cards, "cloze": cloze_cards}
FILE_NAMES = {"formula": "formula", "theory": "theory", "mcq": "mcq", "mcq2": "ouyou",
              "cloze": "cloze"}


def main(exam) -> int:
    exam.dist_dir.mkdir(parents=True, exist_ok=True)
    kinds = [k for k in exam.anki["decks"] if k in BUILDERS]
    unknown = [k for k in exam.anki["decks"] if k not in BUILDERS]
    if unknown:
        # 黙って飛ばすと «作ったつもりが作られていない» デッキになるので落とす。
        print(f"  デッキ種別の作り方が分からない: {unknown}"
              f"（anki.decks から外すか、作り方を足すこと）")
        return 1
    groups = {k: BUILDERS[k](exam) for k in kinds}

    for kind, cards in groups.items():
        write_tsv(exam.dist_dir / exam.tsv_name(FILE_NAMES[kind]),
                  exam.notetype(kind), cards)

    apkg = build_apkg(exam, groups, exam.dist_dir / f"{exam.anki['deck_root']}.apkg")
    total = sum(len(v) for v in groups.values())

    counts = ["# カード枚数", "", "| 種別 | 枚数 |", "| --- | ---: |"]
    counts += [f"| {LABELS[k]} | {len(groups[k])} |" for k in groups]
    counts += [f"| **合計** | **{total}** |", ""]
    (exam.dist_dir / "COUNTS.md").write_text("\n".join(counts), encoding="utf-8")

    # 取り込み方の説明は試験ごとの原稿。エンジンは中身を知らない。
    doc = exam.content_dir / "anki-import.md"
    if doc.exists():
        shutil.copyfile(doc, exam.dist_dir / "IMPORT.md")

    for k in groups:
        print(f"  {LABELS[k]} {len(groups[k]):4d} 枚")
    print(f"  合計 {total} 枚 -> {exam.rel(exam.dist_dir)}")
    if apkg:
        print(f"  .apkg {apkg.stat().st_size // 1024} KB")
    return 0
