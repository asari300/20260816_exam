"""文字列処理の回帰テスト。`uv run python tests/test_text.py`（pytest があれば pytest でも可）。"""
from examkit.anki import to_anki_html
from examkit.cloze import accepted, back, front
from examkit.pdf.extract import is_running_head
from examkit.pdf.plain import _heading
from examkit.steps.cards import _supplement, answer_mark, choice_marks
from examkit.steps.validate import NUM_REF, yaml_problem


def test_running_head():
    # 折り返された文末の「い。」は本文。落としてはいけない
    assert not is_running_head("い。")
    # 案内文の直後に限り、折り返しの残りとして落とす
    assert is_running_head("い。", after_notice=True)
    assert is_running_head("※ 問題番号No.15からNo.37までの23問題のうちから")


def test_anki_html():
    assert to_anki_html("**常に $x$ と $y$**") == r"<b>常に \(x\) と \(y\)</b>"
    assert "a &lt; b" in to_anki_html("a < b")


def test_heading():
    assert _heading("問53次元グラフィックス", 5) == 2  # 問5 + 「3次元…」
    assert _heading("問1~問20", 1) is None  # 表紙の範囲表記


def test_cloze():
    assert "BCD" not in front("x [[BCD]] y")
    b = back("[[環状リスト|循環リスト]]")
    assert "環状リスト" in b and "循環リスト" in b
    assert accepted("[[環状リスト|循環リスト]]") == [["環状リスト", "循環リスト"]]


def test_symbols():
    from examkit.symbols import tokens, line
    assert tokens(r"$q_t = 0.333\,Q\,\Delta h$") == ["q_t", "Q", r"\Delta h"]
    assert tokens(r"$\rho v^2/2$") == [r"\rho", "v"]
    assert tokens(r"$p = 3\ \text{kg}$ と $\mathrm{kW}$ と $Q_{\text{OA}}$") == ["p", "Q_{OA}"]
    assert tokens(r"$\frac{a}{b}\times \ln x$") == ["a", "b", "x"]
    assert line([{"sym": "v", "desc": "流速", "unit": "m/s"}, {"sym": "x", "desc": "量"}]) \
        == "記号: $v$ 流速〔m/s〕／$x$ 量"


def test_select_blank():
    from examkit.cloze import answer_width, select_front
    q = select_front("A は[[]]である。", ["短い", "とても長い選択肢です"])
    assert "[[" not in q and "?" in q
    assert select_front("[[]]", ["短い", "とても長い選択肢です"]) == select_front(
        "[[]]", ["とても長い選択肢です", "短"])
    assert answer_width("とても長い選択肢です") > answer_width("短い")


def test_calc():
    from examkit.calc import check, evaluate
    assert abs(evaluate("(70-50)/ln(70/50)") - 59.44) < 0.01
    assert check({"expr": "(70-50)/ln(70/50)", "value": 59.4}) is None
    assert check({"expr": "2*3", "value": 7}) is not None
    assert check({"expr": "__import__('os')", "value": 1}) is not None
    assert check({"expr": "9**9**9**9", "value": 1}) is not None


def test_mcq_ruling():
    from examkit.steps.resolve import ruled
    j = {"Q-1": {"answer": 4, "reason": "理由"}, "Q-2": {"answer": 4, "reason": ""}}
    assert ruled(j, "Q-1", [4]) == "理由"
    assert ruled(j, "Q-1", [3]) is None and ruled(j, "Q-2", [4]) is None
    assert ruled(j, "Q-3", [4]) is None


def test_blank_ruling():
    from examkit.steps.resolve import blank_ruling
    j = {"Q-1": {"1": {"answer": "ワ", "reason": "理由"}, "2": {"answer": "ワ", "reason": ""}}}
    assert blank_ruling(j, "Q-1", "1", "ワ") == ("理由", True)
    assert blank_ruling(j, "Q-1", "1", "ト") == ("理由", False)      # 公式正答が変われば失効
    assert blank_ruling(j, "Q-1", "2", "ワ") == ("", True)          # 理由が空（呼び出し側でエラー）
    assert blank_ruling(j, "Q-1", "3", "ワ") is None and blank_ruling(j, "Q-2", "1", "ワ") is None


def test_choice_marks():
    # 選択肢の記号はデッキ設定で決める。既定は番号、letter なら A. B. …
    class Deck:
        def __init__(self, style):
            self.decks = {"mcq": {"choice_label": style}}

        anki = None

    for style, want in (("number", ["1", "2", "3"]), ("letter", ["A", "B", "C"]),
                        (None, ["1", "2", "3"])):
        exam = Deck(style)
        exam.anki = {"decks": {"mcq": {}} if style is None else {"mcq": {"choice_label": style}}}
        assert choice_marks(exam, "mcq", 3) == want


def test_choice_marks_mcq2_and_invalid():
    class E:
        anki = {"decks": {"mcq2": {"choice_label": "letter"}, "mcq": {"choice_label": "Letter"}}}

    assert choice_marks(E, "mcq2", 4) == ["A", "B", "C", "D"]
    assert answer_mark(E, "mcq2", "B") == "B"
    try:
        choice_marks(E, "mcq", 4)
        raise AssertionError("typo must raise")
    except ValueError:
        pass


def test_v119_regex():
    assert NUM_REF.search("選択肢1は誤り") and NUM_REF.search("(2)が正しい")
    assert NUM_REF.search("肢３") and not NUM_REF.search("〔R7 問Ⅰ(2)〕")


def test_supplement_column():
    # 解説とコラムの両方があれば、コラムは見出し付きで後に続く
    assert _supplement({"column": "補足"}, "解説") == "解説\n【コラム】補足"
    assert _supplement({}, "解説") == "解説"
    assert _supplement({"column": "補足"}, "") == "【コラム】補足"


def test_check_transcription():
    from examkit.steps.extract_questions import check_transcription
    ok = {"stem": "問", "choices": {k: "x" for k in "アイウエ"}, "pages": [3]}
    assert check_transcription(ok, 4, ["ウ"], 8) == []
    bad = {"stem": " ", "choices": {"ア": "x", "イ": "y"}, "pages": [9]}
    got = check_transcription(bad, 4, ["エ"], 8)
    assert len(got) == 4, got


def test_yaml_problem():
    assert yaml_problem("steps:\n  a:\n  - what: x\n    calc: 例: y") is not None
    assert yaml_problem("steps:\n  a: []", {"a"}) is None
    assert "b" in yaml_problem("steps:\n  b: []", {"a"})


def test_answer_columns():
    """科目横並びの解答表を座標で読む。テキスト層の (b) 行に誤った問番号が混ざっても継ぐ。"""
    import pymupdf, tempfile
    from pathlib import Path
    from examkit.pdf.anscols import read
    cfg = {"header": "^<(.+)>$", "question": r"^問(\d{1,2})(?:\(([a-z])\))?$",
           "continuation": r"^\(([a-z])\)$", "answer": "^[1-5]$", "points": r"^\d{1,2}$"}
    doc = pymupdf.open()
    page = doc.new_page()
    font = {"fontname": "japan"}
    for x, head, rows in ((60, "＜理論＞", [("問１", "3", "5"), ("問２(a)", "1", "5"), ("問９９(b)", "4", "5")]),
                          (260, "＜法規＞", [("問１", "2", "6"), ("問２(a)", "5", "6"), ("(b)", "1", "7")])):
        page.insert_text((x + 10, 60), head, **font)
        for i, (label, ans, pts) in enumerate(rows):
            y = 100 + 20 * i
            page.insert_text((x, y), label, **font)
            page.insert_text((x + 90, y), ans, **font)
            page.insert_text((x + 115, y), pts, **font)
    path = Path(tempfile.mkdtemp()) / "a.pdf"
    doc.save(path)
    got, notes = read(path, cfg, {"理論": "R", "法規": "H"})
    key = lambda items: [(i["no"], i["sub"], i["answer"], i["points"]) for i in items]
    assert key(got["R"]) == [(1, "", "3", 5), (2, "a", "1", 5), (2, "b", "4", 5)]
    assert key(got["H"]) == [(1, "", "2", 6), (2, "a", "5", 6), (2, "b", "1", 7)]
    assert len(notes) == 1 and "問99" in notes[0]


def test_paren_choices():
    from examkit.pdf.paren import _choices
    # 設問文中の「(1)～(5)のうちから」を選択肢と取り違えない
    stem, ch = _choices("正しいものを(1)~(5)のうちから選べ。(1) 10(2) 20(3) 30(4) 40(5) 50")
    assert stem.endswith("選べ。") and ch == {"1": "10", "2": "20", "3": "30", "4": "40", "5": "50"}
    assert _choices("(1) a (2) b")[1] == {"1": "a", "2": "b"}   # 個数の検証は呼び出し側


def test_heading_alone():
    assert _heading("問5", 5) == 2   # 見出しだけの行（'' は範囲表記ではない）


def _lines(*texts):
    return [{"page": 0, "y0": 100.0 + 20 * i, "y1": 110.0 + 20 * i, "text": t}
            for i, t in enumerate(texts)]


def test_paren_split_b_question():
    """B問題: 共通文 + (a)/(b) の小問に分け、小問ごとに (1)〜(5) を持つ。A問題は分けない。"""
    from examkit.pdf.paren import split_questions
    lines = _lines(
        "問1 抵抗の値を求めよ。(1)〜(5)のうちから一つ選べ。",
        "(1) 1 (2) 2 (3) 3 (4) 4 (5) 5",
        "問2 次の(a)及び(b)の問に答えよ。",
        "回路の共通文。",
        "(a) 上記の値を求めよ。",
        "(1) 10 (2) 20 (3) 30 (4) 40 (5) 50",
        "(b) 上記(a)の値を使って電流を求めよ。",
        "(1) 1 (2) 2 (3) 3 (4) 4 (5) 5")
    got = split_questions(lines, {})
    assert [(q["no"], q["sub"]) for q in got] == [(1, ""), (2, "a"), (2, "b")]
    assert got[0]["choices"]["5"] == "5" and got[0]["choices_ok"]
    a, b = got[1], got[2]
    assert "回路の共通文" in a["stem"] and "回路の共通文" in b["stem"]    # 共通文は両方に付く
    assert a["choices"]["3"] == "30" and b["choices"]["3"] == "3"
    assert "電流" in b["stem"] and "電流" not in a["stem"]


def test_paren_sub_letters_overflow():
    """設定した小問の記号より先に (c) があれば黙って本文に混ぜず、設定不足として落とす。"""
    from examkit.pdf.paren import split_questions
    lines = _lines("問1 次の(a)及び(b)の問に答えよ。", "(a) 甲", "(1) 1 (2) 2", "(b) 乙",
                   "(1) 1 (2) 2", "(c) 丙", "(1) 1 (2) 2")
    try:
        split_questions(lines, {})
    except ValueError as e:
        assert "(c)" in str(e)
    else:
        raise AssertionError("ValueError が出ていない")
    got = split_questions(lines, {}, cfg={"sub_letters": "abc"})
    assert [q["sub"] for q in got] == ["a", "b", "c"]


def test_sub_mark_false_positive():
    """「上記(a)の値」のような文中の参照は小問の見出しではない。行頭か直後が空白のものだけ。"""
    from examkit.pdf.paren import _join_pos, _sub_mark
    whole, starts = _join_pos(["上記(a)の値を使う。", "(a) 小問の本文"])
    m = _sub_mark(whole, starts, "a", 0)
    assert m and whole[m.start():].startswith("(a) 小問")
    whole, starts = _join_pos(["上記(a)の値を使う。"])
    assert _sub_mark(whole, starts, "a", 0) is None


def _stub_exam(choose=None):
    from types import SimpleNamespace as NS
    return NS(sections={"X": {}}, section_choose=lambda sec: choose or {},
              section_label=lambda sec: "科目", section_count=lambda sec: 6,
              section_choices=lambda sec: 5, section_points=lambda sec: 0 if not choose else 100,
              answers_total=4)


def test_structure_columns():
    """必須／選択の区分。配点が公表されない年度（points None）は区分の points も None。"""
    from examkit.steps.extract_answers import structure_columns, validate_columns
    items = [{"no": n, "sub": s, "answer": "1", "points": None}
             for n, s in ((1, ""), (2, ""), (3, "a"), (3, "b"), (4, "a"), (4, "b"))]
    exam = _stub_exam({"range": [3, 4], "count": 1})
    blocks = structure_columns(exam, "X", items)
    assert [(b["mode"], b["range"], b["answer_count"], b["points"]) for b in blocks] == [
        ("必須", [1, 2], 2, None), ("選択", [3, 4], 2, None)]
    # 選択問題の小問数が揃わないと満点が決まらない → 検証で落とす
    odd = structure_columns(exam, "X", items[:-1])
    assert odd[1]["answer_count"] is None
    sections = {"X": {f"{n}{s}": {"answers": [1], "n_required": 1} for n, s in
                      ((1, ""), (2, ""), (3, "a"), (3, "b"), (4, "a"), (4, "b"))}}
    rec = {"year": "R1", "sections": sections, "structure": {"X": blocks}}
    assert validate_columns(exam, rec) == []     # 解答数 = 必須2 + 選択1問×2小問 = 4


def test_table_from_manual():
    """`answers: table` の目視転記。選択範囲は exam.yaml の choose で決まり、配点計は転記側の値と突き合う。"""
    from examkit.steps.extract_answers import blocks_from_manual, structure_table
    exam = _stub_exam({"range": [3, 4], "count": 1})
    rec = {"1": {"points": 15, "each": 3, "answers": list("カリホヲロ")},
           "2": {"points": 10, "each": 2, "answers": list("イロハニホ")},
           "3": {"points": 10, "each": 2, "answers": ["ロ g", "イ c", "ホ e", "ハ b", "ニ a"]},
           "4": {"points": 10, "each": 2, "answers": list("ヌルリロニ")}}
    blocks = blocks_from_manual(exam, "X", rec)
    assert [(b["no"], b["mode"], len(b["blanks"])) for b in blocks] == [
        (1, "必須", 5), (2, "必須", 5), (3, "選択", 5), (4, "選択", 5)]
    assert blocks[2]["blanks"][0] == {"no": "1", "group": "", "answer": "ロ g", "points": 2, "remark": ""}
    # 15 + 10 + (10×2問から1問選択) = 35。配点計の取り違えは構造の満点に出る
    assert [b["points"] for b in structure_table(exam, "X", blocks)] == [25, 10]


def test_syllabus_exam():
    """過去問を持たない試験（kind: syllabus）。years も sections も scoring も無くて読める。"""
    from pathlib import Path
    from examkit.config import Exam
    from examkit.cli import NEEDS_QUESTIONS, STEPS, run_step
    cfg = {"name": "X", "stage": "Y", "kind": "syllabus",
           "fields": [{"name": "A", "weight": 30}, {"name": "B"}],
           "sources": {"syllabus": [{"name": "g.pdf", "url": "https://x/g.pdf"}]}}
    ex = Exam(slug="x", cfg=cfg, root=Path("/nonexistent"))
    assert ex.years == [] and ex.sections == {} and not ex.has_questions
    assert ex.questions_total == 0 and ex.answers_total == 0
    assert "過去問なし" in ex.catalog_label
    assert ex.field_weight("A") == "30%" and ex.field_weight("B") == ""
    assert [d["name"] for d in ex.syllabus_docs] == ["g.pdf"]
    # 過去問が前提の手順は、存在しない正典を読みに行かずに素通りする
    assert NEEDS_QUESTIONS <= set(STEPS)
    for step in sorted(NEEDS_QUESTIONS):
        assert run_step(step, [ex]) == []
    # 既定（kind を書かない試験）は従来どおり過去問あり
    old = {k: v for k, v in cfg.items() if k != "kind"} | {"years": ["R1"], "years_label": "令和1年度"}
    ex2 = Exam(slug="y", cfg=old, root=Path("/nonexistent"))
    assert ex2.has_questions and ex2.catalog_label == "令和1年度"


def test_merge_label():
    from examkit.pdf.anslist import merge_label
    # 「問」と「1」が別の語に割れた版面（ITパスポート R05）。他のセルは触らない
    assert merge_label([(106.0, "問"), (121.0, "1"), (156.0, "エ")]) == [(106.0, "問1"), (156.0, "エ")]
    assert merge_label([(100.0, "問10"), (150.0, "ア")]) == [(100.0, "問10"), (150.0, "ア")]


def test_apkg_models_follow_decks():
    """model_ids が decks より多くても（decks に無い種類は notetype を引けない）.apkg は作れる。"""
    import tempfile
    from pathlib import Path
    from types import SimpleNamespace as NS
    from examkit.anki import build_apkg
    anki = {"guid_namespace": "t", "model_ids": {"mcq": 11, "cloze": 12, "theory": 13},
            "decks": {"mcq": {"label": "択一"}, "cloze": {"label": "穴埋め"}}}
    exam = NS(anki=anki, notetype=lambda kind: "T" + anki["decks"][kind]["label"])
    card = {"id": "S-1", "deck": "D::択一", "front": "q", "back": "a", "tags": []}
    with tempfile.TemporaryDirectory() as d:
        out = build_apkg(exam, {"mcq": [card]}, Path(d) / "x.apkg")
        assert out.stat().st_size > 0


def test_scope_own():
    """`scope: own` は説明文だけを変える。書かなければ従来どおり（公式シラバス準拠）。"""
    from pathlib import Path
    from examkit.config import Exam
    from examkit.steps.theory import about, weights_html
    base = {"kind": "syllabus", "fields": [{"name": "f", "weight": 5}]}
    std, own = Exam("t", dict(base), Path(".")), Exam("t", {**base, "scope": "own"}, Path("."))
    assert not std.own_scope and own.own_scope
    assert "シラバス" in about(std) and "シラバス" not in about(own)
    assert "出題分野と比率" in weights_html(std) and "出題分野と比率" not in weights_html(own)
    assert "シラバス" not in own.catalog_label and "シラバス" in std.catalog_label


def test_code_block():
    """行頭の ``` で挟んだ範囲は字下げと `**` を保つ。囲みが無ければ従来どおり（連続する空白は1つ）。"""
    src = "出力は [[]] である。\n```\ndef f(*a, **k):\n    return a < k\n```\n以上"
    html = to_anki_html(src)
    assert '<pre class="code">def f(*a, **k):<br>    return a &lt; k</pre>' in html
    assert "<b>" not in html and html.endswith("</pre>以上")
    assert to_anki_html("a    b\n  c") == "a b<br> c"
    # 裏面の答えは、コードの中でも <b> になる
    from examkit.cloze import back
    assert "<b>x</b>" in to_anki_html(back("```\nprint([[x]])\n```"))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
