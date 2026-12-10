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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
