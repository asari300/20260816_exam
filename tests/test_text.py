"""文字列処理の回帰テスト。`uv run python tests/test_text.py`（pytest があれば pytest でも可）。"""
from examkit.anki import to_anki_html
from examkit.cloze import accepted, back, front
from examkit.pdf.extract import is_running_head
from examkit.pdf.plain import _heading
from examkit.steps.cards import _supplement, choice_marks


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


def test_supplement_column():
    # 解説とコラムの両方があれば、コラムは見出し付きで後に続く
    assert _supplement({"column": "補足"}, "解説") == "解説\n【コラム】補足"
    assert _supplement({}, "解説") == "解説"
    assert _supplement({"column": "補足"}, "") == "【コラム】補足"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
