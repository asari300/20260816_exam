"""手順4(a) 機械検証。カードと解説・正典データを機械的に検査する。

1件でも ERROR があれば終了コード1を返す（ビルドを止めるため）。
結果は `reports/<slug>/validate_report.md` と .json に出す。

意味検証（手順4(b) 再解答パス）は `steps/resolve.py` が担当する。
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import yaml

from .. import calc, cloze, symbols

MATH_INLINE = re.compile(r"\\\(|\\\)")
MATH_BLOCK = re.compile(r"\\\[|\\\]")
ALLOWED_TAGS = {"br", "b", "i", "u", "sub", "sup", "span", "div",
                "ul", "ol", "li", "table", "tr", "td", "th", "img", "code", "hr", "pre"}


# letter 形式の択一で、解説が選択肢を番号で呼んでいるもの。出典〔R7 問Ⅰ(2)〕は除く。
NUM_REF = re.compile(r"選択肢\s*[0-9０-９]|肢[1-4１-４]|(?<![問ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ])[（(][1-4１-４][)）]")


def strip_math(s: str) -> tuple[str, list[str]]:
    """数式部分を抜き出し、残りのテキストと数式リストを返す。"""
    maths = re.findall(r"\\\((.*?)\\\)|\\\[(.*?)\\\]", s, re.S)
    flat = [a or b for a, b in maths]
    rest = re.sub(r"\\\(.*?\\\)|\\\[.*?\\\]", "", s, flags=re.S)
    return rest, flat


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", str(s))
    return re.sub(r"[\s　]+", "", s)


def yaml_problem(text: str, qids: set[str] | None = None) -> str | None:
    """YAML が読めない、または `steps` の id が正典に無いとき、その理由を返す。"""
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        return str(e).replace("\n", " ")
    if qids is not None:
        bad = [k for k in ((data or {}).get("steps") or {}) if k not in qids]
        if bad:
            return f"正典に無い id: {bad[:5]}（{len(bad)} 件）"
    return None


class Validator:
    """1つの試験を検査する。指摘は実行ごとに独立して溜める。"""

    def __init__(self, exam):
        self.exam = exam
        self.findings: list[dict] = []

    def add(self, check: str, severity: str, where: str, msg: str, hint: str = "") -> None:
        self.findings.append({"check": check, "severity": severity, "where": where,
                              "message": msg, "hint": hint})

    # ----------------------------------------------------------------- TSV
    def check_tsv(self, path: Path) -> int:
        if not path.exists():
            self.add("V100", "ERROR", path.name, "TSVが存在しない")
            return 0
        lines = path.read_text(encoding="utf-8").split("\n")

        # ヘッダ指令は1行目から連続していること
        if not lines[0].startswith("#separator:tab"):
            self.add("V101", "ERROR", path.name, "1行目が #separator:tab ではない",
                     "ヘッダ指令はファイル先頭から連続していないと効かない")
        header = [ln for ln in lines[:8] if ln.startswith("#")]
        if not any(ln.startswith("#html:true") for ln in header):
            self.add("V101", "ERROR", path.name, "#html:true がない")
        ncol = 0
        for ln in header:
            if ln.startswith("#columns:"):
                ncol = len(ln[len("#columns:"):].split("\t"))
        if ncol == 0:
            self.add("V101", "ERROR", path.name, "#columns: がない")

        body = [ln for ln in lines[len(header):] if ln.strip()]
        ids = []
        for i, ln in enumerate(body, start=len(header) + 1):
            if ln.startswith("#"):
                self.add("V103", "ERROR", f"{path.name}:{i}",
                         "データ行が # で始まる（Ankiに黙って捨てられる）",
                         "第1列をデッキ名にして英数字始まりにする")
            cells = ln.split("\t")
            if ncol and len(cells) != ncol:
                self.add("V102", "ERROR", f"{path.name}:{i}",
                         f"列数が {len(cells)}（#columns は {ncol}）")
                continue
            ids.append(cells[1])

            for cell in cells:
                rest, maths = strip_math(cell)
                # 数式区切りの対応
                if len(MATH_INLINE.findall(cell)) % 2:
                    self.add("V105", "ERROR", f"{path.name}:{i}", r"\( と \) の数が合わない")
                if len(MATH_BLOCK.findall(cell)) % 2:
                    self.add("V105", "ERROR", f"{path.name}:{i}", r"\[ と \] の数が合わない")
                # 数式内のタブ・改行
                for m in maths:
                    if "\t" in m or "\n" in m:
                        self.add("V106", "ERROR", f"{path.name}:{i}", "数式内にタブ/改行がある")
                    if "<" in m or ">" in m:
                        self.add("V107", "ERROR", f"{path.name}:{i}",
                                 r"数式内に生の < > がある（\lt \gt を使う）")
                # 数式外の未エスケープ
                for m in re.finditer(r"<\s*/?\s*([A-Za-z][A-Za-z0-9]*)", rest):
                    if m.group(1).lower() not in ALLOWED_TAGS:
                        self.add("V107", "ERROR", f"{path.name}:{i}",
                                 f"未許可のHTMLタグ <{m.group(1)}>")
                if re.search(r"&(?!amp;|lt;|gt;|quot;|#)", rest):
                    self.add("V107", "WARN", f"{path.name}:{i}", "未エスケープの & がある")
            # タグ列に空白（全角含む）が入っていないか
            for t in cells[-1].split(" "):
                if t and re.search(r"[\s　]", t):
                    self.add("V109", "ERROR", f"{path.name}:{i}", f"タグに空白が含まれる: {t!r}")

        dup = [k for k, v in Counter(ids).items() if v > 1]
        if dup:
            self.add("V111", "ERROR", path.name, f"IDの重複: {dup[:5]}")
        return len(body)

    # ----------------------------------------------------------------- 原稿
    def check_theory_md(self) -> None:
        """理論書の原稿の数式に生の `<` `>` が無いか。

        原稿は `html: True` で描画されるので、数式の «中» に生の `<` を置くと
        そこから先が HTML タグとして食われ、**本文が消える**。
        Anki 側の V107 と同じ検査を原稿にも掛ける（`\\lt` `\\gt` を使うこと）。
        """
        math = re.compile(r"\$\$(.+?)\$\$|\$([^$\n]+?)\$", re.S)
        for md in sorted(self.exam.theory_dir.glob("[0-9][0-9]-*.md")):
            if md.name.startswith("00-"):        # 公式索引は生成物
                continue
            # 行ごとだと複数行の $$ ... $$ を見逃すので、全文に掛けて行番号は位置から出す
            text = md.read_text(encoding="utf-8")
            for m in math.finditer(text):
                body = m.group(1) or m.group(2)
                if "<" in body or ">" in body:
                    i = text.count("\n", 0, m.start()) + 1
                    self.add("V108", "ERROR", f"{md.name}:{i}",
                             f"数式内に生の < > がある: {body.strip()[:40]}",
                             r"HTMLに食われて本文が消える。\lt \gt を使う")
        self.check_formulas_yaml()

    def check_formulas_yaml(self) -> None:
        """formulas.yaml の数式（理論書へ `$...$` として展開される）に生の `<` `>` が無いか。"""
        if not self.exam.formulas.exists():
            return
        data = yaml.safe_load(self.exam.formulas.read_text(encoding="utf-8")) or {}
        items = [(f["id"], "latex", f.get("latex")) for f in data.get("formulas") or []]
        for f in data.get("formulas") or []:
            items += [(f["id"], f"vars.{v.get('sym')}", v.get("sym")) for v in f.get("vars") or []]
        items += [(c.get("name", "?"), "symbol", c.get("symbol")) for c in data.get("constants") or []]
        for fid, where, val in items:
            if val and ("<" in str(val) or ">" in str(val)):
                self.add("V108", "ERROR", f"formulas.yaml:{fid}",
                         f"{where} に生の < > がある: {str(val).strip()[:40]}",
                         r"HTMLに食われて本文が消える。\lt \gt を使う")

    def check_traps_md(self) -> None:
        """頻出論点の原稿に `$...$` の数式が無いか。

        頻出論点ページは `site.rich()`（強調だけを解釈する）で描画されるので、
        Markdown も MathJax も通らない。`$...$` と書くとそのまま文字として出る。
        数式が要るなら平文に書き直すこと。
        """
        src = self.exam.expl_dir / "_traps.yaml"
        if not src.exists():
            return
        groups = (yaml.safe_load(src.read_text(encoding="utf-8")) or {}).get("groups") or []
        for g in groups:
            for t in g.get("traps") or []:
                for key in ("title", "wrong", "right", "why"):
                    text = str(t.get(key) or "")
                    if "$" in text or "\\(" in text:
                        self.add("V110", "ERROR", f"_traps.yaml/{t.get('title', '')[:20]}",
                                 f"{key} に数式記法がある（このページでは展開されない）",
                                 "平文に書き直す")

    def load(self, path: Path) -> dict:
        """原稿を読む。無い原稿は «その試験では作らないもの» として空扱いにする。"""
        if not path.exists():
            return {}
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    def check_sources(self) -> None:
        exam = self.exam
        formulas = yaml.safe_load(exam.formulas.read_text(encoding="utf-8"))["formulas"]
        formula_ids = {f["id"] for f in formulas}

        # 公式集は単一ソースなので、IDだけでなく «名称» の重複も許さない
        # （IDが違えば別カードになってしまい、同じ公式が2枚出題される）
        for key in ("id", "name"):
            dup = [k for k, v in Counter(f[key] for f in formulas).items() if v > 1]
            if dup:
                self.add("V113", "ERROR", "formulas.yaml", f"公式の{key}が重複: {dup}")

        fronts: dict[str, str] = {}

        mcq = self.load(exam.cards_dir / "mcq_cards.yaml")
        for c in mcq.get("cards") or []:
            cid = c["id"]
            if c["field"] not in exam.field_names:
                self.add("V115", "ERROR", cid, f"未定義の分野: {c['field']!r}")
            ch = c.get("choices") or []
            if len(ch) != 4:
                self.add("V004", "ERROR", cid, f"選択肢が {len(ch)} 個（4個であること）")
            if len(set(norm(x) for x in ch)) != len(ch):
                self.add("V004", "ERROR", cid, "選択肢に重複がある")
            ans = c["answer"] if isinstance(c["answer"], list) else [c["answer"]]
            for a in ans:
                if not 1 <= a <= len(ch):
                    self.add("V005", "ERROR", cid, f"正答 {a} が選択肢の範囲外")
            if not c.get("explanation"):
                self.add("V001", "WARN", cid, "explanation が空")
            key = norm(c["question"])
            if key in fronts:
                self.add("V112", "ERROR", cid, f"設問文が {fronts[key]} と重複")
            fronts[key] = cid

        # 四肢択二は正答がちょうど2つ・相異なることが必須
        m2 = self.load(exam.cards_dir / "mcq2_cards.yaml")
        for kind, data in (("mcq", mcq), ("mcq2", m2)):
            deck = exam.anki["decks"].get(kind) or {}
            style = deck.get("choice_label") or "number"
            if style not in ("number", "letter"):
                self.add("V119", "ERROR", kind, f"choice_label は number か letter（指定: {style!r}）")
            elif style == "letter":
                for c in data.get("cards") or []:
                    for key in ("explanation", "column"):
                        m = NUM_REF.search(str(c.get(key) or ""))
                        if m:
                            self.add("V119", "ERROR", c["id"],
                                     f"{key} が選択肢を番号で参照している: {m.group(0)!r}（letter の試験は A〜D で書く）")
        for c in m2.get("cards") or []:
            cid = c["id"]
            if c["field"] not in exam.field_names:
                self.add("V115", "ERROR", cid, f"未定義の分野: {c['field']!r}")
            ch = c.get("choices") or []
            if len(ch) != 4:
                self.add("V004", "ERROR", cid, f"選択肢が {len(ch)} 個（4個であること）")
            ans = c["answer"] if isinstance(c["answer"], list) else [c["answer"]]
            if len(ans) != 2 or len(set(ans)) != 2:
                self.add("V007", "ERROR", cid, f"正答は相異なる2つであること: {ans}")
            for a in ans:
                if not 1 <= a <= len(ch):
                    self.add("V005", "ERROR", cid, f"正答 {a} が選択肢の範囲外")
            key = norm(c["question"])
            if key in fronts:
                self.add("V112", "ERROR", cid, f"設問文が {fronts[key]} と重複")
            fronts[key] = cid

        th = self.load(exam.cards_dir / "theory_cards.yaml")
        tfronts: dict[str, str] = {}
        for c in th.get("cards") or []:
            cid = c["id"]
            if c["field"] not in exam.field_names:
                self.add("V115", "ERROR", cid, f"未定義の分野: {c['field']!r}")
            if not c.get("back"):
                self.add("V001", "ERROR", cid, "back が空")
            key = norm(c["front"])
            if key in tfronts:
                self.add("V112", "ERROR", cid, f"表面が {tfronts[key]} と重複")
            tfronts[key] = cid

        # 穴埋めカード。空欄が無いものはただの文で、カードとして成立しない。
        # 重複は «空欄を □? にした表面» で見る。同じ文でも抜く語が違えば別の問題として
        # 成立するので、本文が同じというだけでは弾かない。
        cz = self.load(exam.cards_dir / "cloze_cards.yaml")
        zfronts: dict[str, str] = {}
        for c in cz.get("cards") or []:
            cid = c["id"]
            text = c.get("text") or ""
            blanks = cloze.answers(text)
            if not blanks:
                self.add("V116", "ERROR", cid, "空欄 [[…]] が1つも無い")
            if text.count("[[") != text.count("]]"):
                self.add("V116", "ERROR", cid, "空欄の括弧 [[ ]] が対応していない")
            if any(not a.strip() for a in blanks):
                self.add("V116", "ERROR", cid, "空欄の答えが空")
            # 別表記は `主|別名` の形。空の要素や、同じ書き方の重複を弾く。
            for forms in cloze.accepted(text):
                if any(not f.strip() for f in forms):
                    self.add("V116", "ERROR", cid, f"別表記が空: {forms}")
                if len({norm(f) for f in forms}) != len(forms):
                    self.add("V116", "ERROR", cid, f"別表記が重複: {forms}")
            if c["field"] not in exam.field_names:
                self.add("V115", "ERROR", cid, f"未定義の分野: {c['field']!r}")
            key = norm(cloze.front(text))
            if key in zfronts:
                self.add("V112", "ERROR", cid, f"本文と空欄の位置が {zfronts[key]} と重複")
            zfronts[key] = cid

        # 記号・検算・穴埋め選択。4種類のカード共通の検査。
        gloss = symbols.glossary(exam)
        for kind, data in (("mcq", mcq), ("mcq2", m2), ("theory", th), ("cloze", cz)):
            for c in data.get("cards") or []:
                cid = c["id"]
                for s in c.get("symbols") or []:
                    if not (s.get("sym") and s.get("desc")):
                        self.add("V120", "ERROR", cid, f"symbols の項目に sym/desc が無い: {s}")
                missing = symbols.resolve(kind, c, gloss)[1]
                if missing:
                    self.add("V120", "ERROR", cid,
                             f"意味が決まらない記号: {missing}",
                             "公式集の vars に無い／定義が複数。カードの symbols: に書く")
                for item in c.get("calc") or []:
                    err = calc.check(item)
                    if err:
                        self.add("V121", "ERROR", cid, f"検算が合わない: {err}")
                if kind in ("mcq", "mcq2"):
                    q = c.get("question") or ""
                    rest = q.replace(cloze.SELECT_BLANK, "")
                    if q.count(cloze.SELECT_BLANK) > 1 or cloze.BLANK_RE.search(rest):
                        self.add("V122", "ERROR", cid,
                                 "穴埋め選択は空の [[]] をちょうど1つ（答え入りの [[…]] は不可）")

        # ID は Anki 上のカードの同一性。TSV はファイル別でも .apkg は1つで、
        # ファイルをまたいで ID が重複すると同じ guid の別カードが衝突する。
        card_ids = (Counter(c["id"] for c in mcq.get("cards") or [])
                    + Counter(c["id"] for c in m2.get("cards") or [])
                    + Counter(c["id"] for c in th.get("cards") or [])
                    + Counter(c["id"] for c in cz.get("cards") or []))
        dup = [k for k, v in card_ids.items() if v > 1]
        if dup:
            self.add("V118", "ERROR", "cards", f"カードIDがファイル間で重複: {dup[:5]}")

        # 解説が参照する公式IDが実在するか
        for p in sorted(exam.expl_dir.glob("[!_]*.yaml")):
            for qid, v in (yaml.safe_load(p.read_text(encoding="utf-8"))["questions"]).items():
                for fid in v.get("formulas") or []:
                    if fid not in formula_ids:
                        self.add("V207", "ERROR", qid, f"未定義の公式ID {fid}")

    def check_no_question_refs(self) -> None:
        """過去問を持たない試験（kind: syllabus）のカードは過去問IDを参照できない。

        正典が無いので参照先が存在しない。出題元を示す `source:` は書かない
        （ベンダーの例題を写していない、という前提もここで守る）。
        """
        for name in ("mcq_cards", "mcq2_cards", "theory_cards", "cloze_cards"):
            for c in self.load(self.exam.cards_dir / f"{name}.yaml").get("cards") or []:
                if c.get("source") or c.get("sources"):
                    self.add("V125", "ERROR", c["id"],
                             "過去問を持たない試験のカードに source: がある",
                             "過去問IDは参照できない。消す")

    # ----------------------------------------------------------------- 正典
    def check_exams(self) -> None:
        """正典の検査。出題形式によって «正しさの意味» が違うので分けて見る。"""
        exam = self.exam
        total = 0
        for p in sorted(exam.questions_dir.glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            qs = data["questions"]
            total += len(qs)
            for sec in exam.sections:
                want = exam.section_count(sec)
                got = sum(1 for q in qs if q["section"] == sec)
                if got != want:
                    self.add("V002", "ERROR", f"{data['year']}-{sec}",
                             f"問題数 {got}（期待 {want}）")
            for q in qs:
                if not q.get("images"):
                    self.add("V114", "ERROR", q["id"], "問題画像がない",
                             "render を走らせる（build --extract か examkit render）")
            if exam.unit == "blank":
                self.check_blanks(data, qs)
            else:
                self.check_choices(data, qs)
        if total != exam.questions_total:
            self.add("V002", "ERROR", "questions",
                     f"総問題数 {total}（期待 {exam.questions_total}）")

    def check_choices(self, data: dict, qs: list[dict]) -> None:
        exam = self.exam
        for q in qs:
            want = exam.section_choices(q["section"])
            n = len(q["choices"])
            if want is None:
                if n < 2:
                    self.add("V004", "ERROR", q["id"], f"選択肢 {n} 個")
            elif n != want:
                self.add("V004", "ERROR", q["id"], f"選択肢 {n} 個（期待 {want}）")
            acc = q.get("accepted") or q["answers"]
            # 正答が «選択肢のキーとして実在するか» を見る。番号の試験は 1..4 の
            # 範囲チェックの言い換えで、記号の試験（キーが ア〜）にもそのまま効く。
            if not acc or not all(str(a) in q["choices"] for a in acc):
                self.add("V005", "ERROR", q["id"], f"正答が選択肢に無い: {acc}")
            if len(q["answers"]) != q["n_required"]:
                self.add("V006", "ERROR", q["id"],
                         f"正答数 {len(q['answers'])} != 必要数 {q['n_required']}")
            if q["n_required"] == 2 and len(set(q["answers"])) != 2:
                self.add("V007", "ERROR", q["id"], "正答が2つの相異なる値でない")
            if q["field"] not in exam.field_names:
                self.add("V115", "ERROR", q["id"], f"未定義の分野: {q['field']!r}")
        s = sum(b["answer_count"] for sec in exam.sections for b in data["structure"][sec])
        if s != exam.answers_total:
            self.add("V004", "ERROR", data["year"],
                     f"解答数の合計が {s}（期待 {exam.answers_total}）")

    def check_blanks(self, data: dict, qs: list[dict]) -> None:
        """空欄ごとに配点がある試験。正しさは «公表された配点計との一致» で見る。"""
        exam = self.exam
        kinds = [re.compile(k["pattern"]) for k in exam.answer_kinds]
        for q in qs:
            blanks = q.get("blanks") or []
            if not blanks:
                self.add("V004", "ERROR", q["id"], "空欄が1つも無い")
                continue
            if len(blanks) != q["n_blanks"]:
                self.add("V004", "ERROR", q["id"],
                         f"空欄数 {len(blanks)} != n_blanks {q['n_blanks']}")
            got = sum(b["points"] or 0 for b in blanks)
            if got != q["points"]:
                self.add("V005", "ERROR", q["id"],
                         f"配点の合計 {got} != 公表の配点 {q['points']}",
                         "標準解答表の読み取りが崩れている")
            for b in blanks:
                if not b.get("answer"):
                    self.add("V005", "ERROR", q["id"], f"空欄{b['no']} の正答が空")
                elif kinds and not any(rx.match(b["answer"]) for rx in kinds):
                    self.add("V005", "ERROR", q["id"],
                             f"空欄{b['no']} の正答の書き方が想定外: {b['answer']!r}")
            if not q.get("pages"):
                self.add("V114", "ERROR", q["id"], "掲載ページが空",
                         "manual/pages.yaml に転記すること")
        for sec in exam.sections:
            want = exam.section_points(sec)
            blocks = data["structure"][sec]
            got = sum(b["points"] for b in blocks if b["points"] is not None)
            if want and got != want:
                self.add("V004", "ERROR", f"{data['year']}-{sec}",
                         f"課目の満点が {got}（期待 {want}）")

    def check_explanations(self) -> None:
        exam = self.exam
        qs = {q["id"]: q for p in exam.questions_dir.glob("*.json")
              for q in json.loads(p.read_text(encoding="utf-8"))["questions"]}
        seen = set()
        for p in sorted(exam.expl_dir.glob("*.yaml")):
            msg = yaml_problem(p.read_text(encoding="utf-8"),
                               set(qs) if p.name.startswith("_steps") else None)
            if msg:
                self.add("V123", "ERROR", p.name, msg)
        for p in sorted(exam.expl_dir.glob("[!_]*.yaml")):
            if yaml_problem(p.read_text(encoding="utf-8")):
                continue  # V123 で報告済み
            for qid, v in (yaml.safe_load(p.read_text(encoding="utf-8"))["questions"]).items():
                seen.add(qid)
                if qid not in qs:
                    self.add("V001", "ERROR", qid, "正典に存在しない問題の解説がある")
                    continue
                if exam.unit == "blank":
                    self.check_expl_blanks(qid, qs[qid], v)
                else:
                    self.check_expl_choices(qid, qs[qid], v)
        # 本文中の問題ID（相互参照）が正典に無ければリンクにならない。小問を持つ問の
        # 「R07A-RIRON-15」のように問番号だけ書いたものもここに掛かる。
        ref = re.compile(exam.qid_re)
        for p in sorted(exam.expl_dir.glob("[!_]*.yaml")):
            bad = sorted({m for m in ref.findall(p.read_text(encoding="utf-8")) if m not in qs})
            if bad:
                self.add("V124", "WARN", p.name, f"解説本文に正典に無い問題ID {bad}",
                         "リンクにならない。小問は R07A-RIRON-15a のように記号まで書く")
        missing = set(qs) - seen
        if missing:
            self.add("V001", "WARN", "explanations", f"解説のない問題 {len(missing)} 件")

    def check_expl_choices(self, qid: str, q: dict, v: dict) -> None:
        ch = v.get("choices") or {}
        if len(ch) != len(q["choices"]):
            self.add("V004", "ERROR", qid,
                     f"解説の選択肢が {len(ch)} 件（正典は {len(q['choices'])} 件）")
        acc = {str(a) for a in (q.get("accepted") or q["answers"])}
        marked = {str(k) for k, t in ch.items() if str(t).startswith("正答")}
        if marked != acc:
            self.add("V008", "ERROR", qid,
                     f"解説の「正答」印 {sorted(marked)} が正答肢 {sorted(acc)} と食い違う",
                     f"{self.exam.rel(self.exam.expl_dir)}/ の choices を修正する")

    def check_expl_blanks(self, qid: str, q: dict, v: dict) -> None:
        """空欄ごとの解説は «正典に無い空欄» を指していないことを見る。"""
        have = {str(b["no"]) for b in q.get("blanks") or []}
        for k in (v.get("blanks") or {}):
            if str(k) not in have:
                self.add("V008", "ERROR", qid,
                         f"正典に無い空欄 {k} の解説がある（空欄は {sorted(have)}）")

def main(exam) -> int:
    v = Validator(exam)
    exam.reports_dir.mkdir(parents=True, exist_ok=True)
    counts = {p.name: v.check_tsv(p) for p in sorted(exam.dist_dir.glob("*.tsv"))}
    v.check_sources()
    v.check_theory_md()
    v.check_traps_md()
    if exam.has_questions:
        v.check_exams()
        v.check_explanations()
    else:
        v.check_no_question_refs()

    errors = [f for f in v.findings if f["severity"] == "ERROR"]
    warns = [f for f in v.findings if f["severity"] == "WARN"]

    lines = ["# 機械検証レポート（手順4-a）", "",
             f"- 対象: {exam.title}",
             "- カード: " + " / ".join(f"{k} {n}枚" for k, n in counts.items()),
             f"- **ERROR {len(errors)} 件 / WARN {len(warns)} 件**", ""]
    if v.findings:
        by = Counter(f["check"] for f in v.findings)
        lines += ["## チェック別内訳", "", "| ID | 件数 |", "| --- | ---: |"]
        lines += [f"| {k} | {n} |" for k, n in sorted(by.items())]
        lines += ["", "## 詳細", ""]
        for f in v.findings[:200]:
            hint = f"　→ {f['hint']}" if f["hint"] else ""
            lines.append(f"- `{f['check']}` **{f['severity']}** "
                         f"{f['where']}: {f['message']}{hint}")
    else:
        lines.append("指摘なし。すべての検査を通過した。")

    (exam.reports_dir / "validate_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    (exam.reports_dir / "validate_report.json").write_text(
        json.dumps({"exam": exam.slug, "counts": counts, "findings": v.findings},
                   ensure_ascii=False, indent=1), encoding="utf-8")

    for k, n in counts.items():
        print(f"  {k}: {n} 枚")
    print(f"  ERROR {len(errors)} / WARN {len(warns)}"
          f"  -> {exam.rel(exam.reports_dir)}/validate_report.md")
    for f in errors[:15]:
        print(f"    ! {f['check']} {f['where']}: {f['message']}", file=sys.stderr)
    return 1 if errors else 0
