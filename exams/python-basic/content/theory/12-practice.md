---
title: テスト・デバッグ・型ヒント・開発の進め方
order: 12
field: テスト・デバッグ・型ヒント・開発の進め方
desc: トレースバックの読み方とデバッグ（print・pdb・breakpoint・logging）・単体テストの考え方（unittest・doctest・assert）・型ヒントと型チェッカー（3.9〜3.12 の書き方の変化）・コードの書き方（PEP 8）・バージョン管理と共同開発・AI の支援を受けた開発での確認
---

# テスト・デバッグ・型ヒント・開発の進め方

この章を終えると、次のことができる。

- トレースバックを読み、エラーの原因になった場所を特定できる。`print` `pdb` `logging` を使い分けられる
- 単体テストの用語（テストケース・期待値・実測値など）を説明し、`unittest` でテストを書いて実行できる
- 型ヒントの書き方と、**実行時には検査されない**こと、型チェッカーの役割を説明できる
- ブランチを使った共同開発の流れと、AI が生成したコードを確認する手順を説明できる

---

## 1. デバッグ

**デバッグ**は、プログラムの不具合（バグ）の原因を見つけて直すこと。エラーの種類（第8章）で、手がかりが変わる。

| 種類 | 手がかり |
| --- | --- |
| 構文エラー | 実行前に出る。メッセージが示す行（またはその直前）を見る |
| 実行時エラー（例外） | トレースバックの**最後の行**が例外の種類と理由、**その上**が呼び出しの経路 |
| 論理エラー | エラーは出ない。**期待した結果**と**実際の結果**を比べて、どこで食い違うか追う |

### トレースバックの読み方

```sh
cat > tr.py <<'EOF'
def load(text):
    return int(text)

def parse(items):
    result = []
    for t in items:
        result.append(load(t))
    return result

def main():
    print(parse(["1", "2", "x"]))

main()
EOF
python tr.py 2>&1 | grep -v '^    '
```

```text
Traceback (most recent call last):
  File "tr.py", line 13, in <module>
  File "tr.py", line 11, in main
  File "tr.py", line 7, in parse
  File "tr.py", line 2, in load
ValueError: invalid literal for int() with base 10: 'x'
```

- 経路は上から下へ、**呼び出しの外側から内側**の順に並び、**いちばん下が最も新しい呼び出し**（`most recent call last`）。最後の行が、例外の種類と理由。例外が実際に起きた場所は、その直前の **最後の `File` 行**（いちばん内側の呼び出し）で、それより上の `File` 行は、そこへ至る呼び出しの経路にすぎない。
- 各 `File "...", line N, in 関数名` が、呼び出しの経路の1段。**自分のコードで最も内側の行**から調べ始める。
- 3.11 以降は、各行の下に `^^^^` で**式のどの部分か**も示される（上の出力から、ソース行と一緒に除いている）。
- 内包表記の中で起きた例外は、**3.11 までは `<listcomp>` という段が1つ増える**。3.12 からは内包表記が呼び出しの段を作らなくなり（PEP 709）、トレースバックに出ない。

```python until=3.12
import traceback
def f():
    return [1 / 0 for _ in range(1)]
try:
    f()
except ZeroDivisionError as e:
    print([fs.name for fs in traceback.extract_tb(e.__traceback__)])
```

```text
['<module>', 'f', '<listcomp>']
```

```python since=3.12
import traceback
def f():
    return [1 / 0 for _ in range(1)]
try:
    f()
except ZeroDivisionError as e:
    print([fs.name for fs in traceback.extract_tb(e.__traceback__)])
```

```text
['<module>', 'f']
```

### print・pdb・logging

**`print`** による確認は手軽だが、後で消す手間が出る。**標準デバッガ `pdb`** は、実行を止めて変数を見たり、1行ずつ進めたりできる。コードに **`breakpoint()`** と書くと、そこで `pdb` が起動する（3.7 以降）。

```sh
cat > calc.py <<'EOF'
def total(xs):
    s = 0
    for x in xs:
        s += x
    return s

print(total([1, 2, 3]))
EOF
printf 'b 4\nc\np x, s\nn\np s\nq\n' | python -m pdb calc.py
```

```text
> calc.py(1)<module>()
-> def total(xs):
(Pdb) Breakpoint 1 at calc.py:4
(Pdb) > calc.py(4)total()
-> s += x
(Pdb) (1, 0)
(Pdb) > calc.py(3)total()
-> for x in xs:
(Pdb) 1
(Pdb) 
```

| pdb の命令 | 動作 |
| --- | --- |
| `b 行番号` / `c` | ブレークポイントを置く / 次の停止点まで続ける |
| `n` / `s` | 次の行へ（関数の呼び出しは1行として進む） / 関数の中へ入る |
| `p 式` / `l` | 式の値を表示 / 周りのソースを表示 |
| `q` | 終了 |

上は、命令を標準入力から流し込んで動かした結果（対話では1つずつ打つ）。`breakpoint()` は環境変数 `PYTHONBREAKPOINT=0` で無効にできる。**`breakpoint()` の次に止まる行は、3.12 までと 3.13 以降で違う**。

```sh until=3.13
cat > t.py <<'EOF'
x = 1
breakpoint()
print("after")
EOF
PYTHONBREAKPOINT=0 python t.py
printf 'p x\nc\n' | python t.py
```

```text
after
> t.py(3)<module>()
-> print("after")
(Pdb) 1
(Pdb) after
```

```sh since=3.13
cat > t.py <<'EOF'
x = 1
breakpoint()
print("after")
EOF
PYTHONBREAKPOINT=0 python t.py
printf 'p x\nc\n' | python t.py
```

```text
after
> t.py(2)<module>()
-> breakpoint()
(Pdb) 1
(Pdb) after
```

3.12 まではその次の行（3 行目）で止まり、3.13 からは `breakpoint()` を書いた行（2 行目）で止まる。

**`logging`** は、`print` に代わる**記録**の仕組み。重大度（**レベル**）の付いたメッセージを、出力先・書式ごと設定して出せる。

```python
import logging, io
buf = io.StringIO()
logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s", stream=buf)
log = logging.getLogger("app")
log.debug("デバッグ")
log.info("情報")
log.warning("警告")
log.error("エラー")
try:
    1 / 0
except ZeroDivisionError:
    log.exception("例外")
lines = buf.getvalue().splitlines()
print(lines[:3], "Traceback" in buf.getvalue())
print([logging.getLevelName(n) for n in (10, 20, 30, 40, 50)], logging.getLogger().level == logging.INFO)
```

```text
['INFO:app:情報', 'WARNING:app:警告', 'ERROR:app:エラー'] True
['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'] True
```

- レベルは `DEBUG`（10） < `INFO`（20） < `WARNING`（30） < `ERROR`（40） < `CRITICAL`（50）。**設定したレベル以上**のメッセージだけが出る。**何も設定しないときの既定は `WARNING`**。`DEBUG` は出ない。
- `log.exception(...)` は `except` の中で使い、**トレースバックも一緒に**記録する（レベルは `ERROR`）。

---

## 2. テストの考え方と unittest

- **単体テスト**（unit test）: プログラムの**小さな単位**（関数・メソッド）が、期待どおり動くかを確かめる自動テスト。
- **テストケース**: 1つの入力条件と**期待結果**を確かめる1つのテスト。複数のテストケースをまとめたものが**テストスイート**。
- **期待結果**（expected）と**実測結果**（actual）を比べ、食い違えば失敗。

```python
import unittest, io

def clamp(x, lo, hi):
    return max(lo, min(x, hi))

class TestClamp(unittest.TestCase):
    def setUp(self):
        self.lo, self.hi = 0, 10

    def test_inside(self):
        self.assertEqual(clamp(5, self.lo, self.hi), 5)

    def test_below(self):
        self.assertEqual(clamp(-3, self.lo, self.hi), 0)

    def test_boundary(self):
        self.assertEqual(clamp(10, self.lo, self.hi), 10)

    def test_wrong_expectation(self):
        self.assertEqual(clamp(15, self.lo, self.hi), 15)

    def test_error(self):
        with self.assertRaises(TypeError):
            clamp("a", 0, 10)

    def test_bug(self):
        raise KeyError("テスト中の想定外の例外")

suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestClamp)
res = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
print(res.testsRun, len(res.failures), len(res.errors), res.wasSuccessful())
for case, tb in res.failures:
    print("失敗:", case.id().split(".")[-1], "|", tb.strip().splitlines()[-1])
for case, tb in res.errors:
    print("エラー:", case.id().split(".")[-1], "|", tb.strip().splitlines()[-1])
```

```text
6 1 1 False
失敗: test_wrong_expectation | AssertionError: 10 != 15
エラー: test_bug | KeyError: 'テスト中の想定外の例外'
```

- テストは `unittest.TestCase` の**サブクラス**に、小文字の `test` で始まる名前のメソッドとして書く（`Test_x` のように大文字で始まる名前や、`a_test` のように `test` が途中にあるだけの名前は、自動では実行されない）。`setUp`（各テストの前）と `tearDown`（後）で準備と後片付けをする。
- 主な検査: `assertEqual(実測, 期待)`、`assertTrue` `assertIn` `assertIsNone`、例外の検査は `with self.assertRaises(例外):`。
- 結果は**3種類**: 成功、**失敗**（`assert` が偽。期待と実測が違う）、**エラー**（テスト中に想定外の例外）。失敗とエラーは数え方も別。
- **`assert` 文**（第8章）も簡単な確認に使えるが、`unittest` の `assertEqual` は食い違いの内容を表示してくれる。

ファイルに書いて、コマンドで実行する。

```sh
cat > test_calc.py <<'EOF'
import unittest

def add(a, b):
    return a + b

class TestAdd(unittest.TestCase):
    def test_ints(self):
        self.assertEqual(add(1, 2), 3)
    def test_str(self):
        self.assertEqual(add("a", "b"), "ab")
    def test_error(self):
        with self.assertRaises(TypeError):
            add(1, "a")
EOF
python -m unittest
```

```text
...
----------------------------------------------------------------------
Ran 3 tests in 0.000s

OK
```

`python -m unittest` は、カレントディレクトリの `test*.py` を探して実行する。進捗の `.`（成功）、`F`（失敗）、`E`（エラー）が出る。

**`doctest`** は、docstring に書いた対話モードの例を、そのままテストにする。ドキュメントとテストを兼ねられる。

```python
import doctest

def square(n):
    """n の2乗を返す。

    >>> square(3)
    9
    >>> square(-2)
    4
    """
    return n * n

print(doctest.testmod())
```

```text
TestResults(failed=0, attempted=2)
```

**良いテストの要点**（一般的な指針）: 1つのテストは1つのことを確かめる。**境界の値**（0・空・最大・最小）を試す。**例外が出るべき入力**も試す。テストはお互いに独立にして、実行順に依存させない。なお、サードパーティの `pytest` も広く使われるが、ネットワークを使うインストールが要るので、この教材では扱わない。

---

## 3. 型ヒント

**型ヒント**（型注釈）は、変数・引数・戻り値の**期待する型**をコードに書き添えたもの。実行時には**検査されない**（第5章）。読み手への説明と、**型チェッカー**（`mypy` `pyright` などのサードパーティの道具）や編集支援のために使う。

```python
def greet(name: str, times: int = 1) -> str:
    return ("hi " + name) * times

count: int = 0
names: list[str] = ["a"]
scores: dict[str, int] = {"a": 1}
pair: tuple[int, str] = (1, "x")
maybe: int | None = None

def double(x: int) -> int:
    return x * 2

print(greet("A", 2), greet.__annotations__)
print(double(4), double("ab"), double.__annotations__["x"])
import typing
print(typing.get_type_hints(greet) == greet.__annotations__)
```

```text
hi Ahi A {'name': <class 'str'>, 'times': <class 'int'>, 'return': <class 'str'>}
8 abab <class 'int'>
True
```

型チェッカーは、プログラムを**実行せずに**、型の食い違いを見つける。たとえば `greet(5)` は、`name: str` に整数を渡しているので警告する。〔補足〕 型チェッカー自体は、この教材では動かしていない（サードパーティ）。

| 書き方 | 意味 | 使える版 |
| --- | --- | --- |
| `list[int]` `dict[str, int]` `tuple[int, ...]` | 標準のコレクションを直接ジェネリクスに | **3.9** から |
| `int` か `None`（`Optional[int]` と同じ）を縦棒で書く記法（下の `maybe`） | 型の**ユニオン** | **3.10** から |
| `def f[T](x: T) -> T:` ・ `type Pair = tuple[int, int]` | 型変数・型エイリアスの新しい構文 | **3.12** から |
| `typing.Any` / `Callable` / `Iterable` / `Self`（3.11） | 何でも / 呼び出し可能 / 反復可能 / 自分自身の型 | `typing` モジュール |

```python until=3.12
try:
    compile("def first[T](xs: list[T]) -> T:\n    return xs[0]\ntype Pair = tuple[int, int]", "t", "exec")
    print("ok")
except SyntaxError:
    print("SyntaxError")
```

```text
SyntaxError
```

```python since=3.12
def first[T](xs: list[T]) -> T:
    return xs[0]

type Pair = tuple[int, int]
p: Pair = (1, 2)
print(first(["a", "b"]), first([1, 2]), Pair.__value__, p)
```

```text
a 1 tuple[int, int] (1, 2)
```

**注釈の評価のタイミング**も版で違う（第5章）。**`from __future__ import annotations`** を先頭に書くと、注釈は**文字列として**保存され、未定義の名前も書ける（どの版でも同じ）。3.14 からは、注釈は標準で遅延評価される（PEP 649）。

```python
from __future__ import annotations

class Node:
    def next(self) -> Node:
        return self

def f(x: int, y: UndefinedName) -> None:
    pass

print(f.__annotations__)
```

```text
{'x': 'int', 'y': 'UndefinedName', 'return': 'None'}
```

---

## 4. コードの書き方とコーディング規約

読みやすいコードは、デバッグもテストも楽にする。Python の標準的なスタイルガイドが **PEP 8**、docstring の書き方が **PEP 257**。

| 項目 | 規約 |
| --- | --- |
| インデント | **スペース4つ** |
| 行の長さ | 79 文字以内（目安） |
| 変数・関数・モジュール名 | `snake_case`（小文字と `_`） |
| クラス名 | `CapWords`（`UserAccount`） |
| 定数 | `UPPER_CASE` |
| 例外クラス | `...Error` で終える |
| インポート | ファイルの先頭。標準ライブラリ → サードパーティ → 自作の順 |
| 比較 | `None` との比較は `is None`。`== True` と書かない |
| docstring | 関数・クラス・モジュールの最初に `"""説明"""` |

規約の確認や整形を自動で行う**リンタ**・**フォーマッタ**（`ruff` `black` など）はサードパーティの道具で、この教材では動かしていない〔補足〕。

---

## 5. バージョン管理と共同開発

**バージョン管理システム**（`git` など）は、ファイルの変更履歴を記録する。**共有リポジトリ**に履歴を置くと、複数人が同じプロジェクトを同時に進められる。

- **コミット**: 変更のひとまとまりを、説明つきで履歴に記録する。
- **ブランチ**: 履歴の**分かれ道**。本流（`main`）に影響を与えずに、別の作業（機能の追加・修正）を**並行して**進められる。終わったら本流に**マージ**（取り込み）する。
- **レビュー**: マージの前に、他の人が変更を読んで確認する。**プルリクエスト**（変更を取り込んでほしいという依頼と議論の場）で行うことが多い。**テストを通す**ことも条件にすることが多い。
- `.gitignore` に、履歴に入れないファイル（仮想環境・`__pycache__` など。第7章）を書く。**パスワードや鍵はコミットしない**。

```console
$ git init -q -b main
$ git add app.py
$ git commit -q -m "初期版"
$ git switch -q -c feature/greeting
$ (app.py を編集)
$ git commit -q -am "挨拶を日本語にする"
$ git switch -q main
$ git merge -q --no-ff feature/greeting -m "greeting を取り込む"
$ git log --format=%s --topo-order
greeting を取り込む
挨拶を日本語にする
初期版
$ git branch
  feature/greeting
* main
```

上は、実際に（git 2.53.0 で）実行した流れ。`git` コマンドの詳細はこの教材の範囲外で、ここでは概念の確認に使った。**チームで読みやすい**ことも大事で、コミットのメッセージ・レビューのコメント・README・`requirements.txt`（第7章）が、他の人（と未来の自分）との**連絡手段**になる。

---

## 6. AI の支援を受けた開発

〔補足〕 この節は、一般的な開発の指針であり、Python の仕様ではない（実行して確かめたものではなく、カードの根拠にはしない）。

AI のコード生成ツールは、コードの下書き・テストの雛形・既存コードの説明や改善案に使える。ただし、**出力は正しいとは限らない**。**責任は、それを採用した開発者にある**。

1. **生成されたコードを、そのまま取り込まない。実行して、テストで確かめる**。存在しない関数や引数、古い API、微妙な境界の誤りが混ざりうる。
2. 読んで**理解できる**ことを確かめる。説明できないコードは取り込まない。
3. 性質（入力の境界・例外・性能・セキュリティ）を**自分でテストする**。生成してもらったテストも、期待値が正しいかを確認する。
4. **秘密の情報**（パスワード・鍵・個人情報・社外秘のコード）を、外部のツールに入力しない。ツールの利用方針を守る。
5. **ライセンス**や出典に注意する。リンタ・型チェッカー・コードレビューを、人間のコードと同じように通す。

```python
def average(xs):
    return sum(xs) / (len(xs) - 1)

import io, unittest
class T(unittest.TestCase):
    def test_average(self):
        self.assertEqual(average([2, 4, 6]), 4)

res = unittest.TextTestRunner(stream=io.StringIO()).run(
    unittest.defaultTestLoader.loadTestsFromTestCase(T))
print(res.wasSuccessful(), res.failures[0][1].strip().splitlines()[-1])
```

```text
False AssertionError: 6.0 != 4
```

もっともらしい下書き（上の `len(xs) - 1`）でも、**期待値を決めたテストを1つ書く**だけで、誤りに気づける。

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| トレースバックの先頭から読む | 経路は外側から内側、**最後の行**が例外の種類と理由 |
| `print` を消し忘れる | `logging` を使えば、レベルで出し分けられる |
| 論理エラーは例外で分かる | **出ない**。期待値とのテストで見つける |
| `logging` の既定のレベル | `WARNING`。`INFO` と `DEBUG` は出ない |
| テストの「失敗」と「エラー」が同じ | 失敗は `assert` が偽、エラーは想定外の例外 |
| テスト関数の名前が何でもよい | `unittest` では `test` で始める |
| テストが実行順に依存 | 独立させる（`setUp` で準備） |
| 型ヒントで実行時に型エラー | 出ない。**型チェッカー**が実行せずに検査する |
| ユニオンを縦棒で書く記法が全版で使える | **3.10** から。3.9 以前は `Optional[int]`（`list[int]` は 3.9 から） |
| 型ヒントを書いたので型が安全 | 書いただけでは検査されない。チェッカーを動かす |
| `assert` を入力の検査に使う | `-O` で消える（第8章）。`if` と `raise` |
| AI の出力を実行せず取り込む | テストと理解で確認。責任は採用した人にある |
| 本流（`main`）で直接作業する | ブランチで作業してレビューを経て取り込む |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| 内包表記が呼び出しの段を作らなくなった（3.12） | <https://peps.python.org/pep-0709/> |
| トレースバックの読み方・エラーメッセージの位置表示（3.11〜） | <https://docs.python.org/3/tutorial/errors.html> ・ <https://docs.python.org/3/whatsnew/3.11.html> |
| `pdb`（命令と使い方）・`breakpoint()`・`PYTHONBREAKPOINT` | <https://docs.python.org/3/library/pdb.html> ・ <https://docs.python.org/3/library/functions.html#breakpoint> |
| `breakpoint()` の停止位置の変更（3.13） | <https://docs.python.org/3/whatsnew/3.13.html> |
| `logging`（レベル・`basicConfig`・`exception`・既定のレベル） | <https://docs.python.org/3/library/logging.html> ・ <https://docs.python.org/3/howto/logging.html> |
| `unittest`（`TestCase`・`assertEqual`・`assertRaises`・`setUp`・コマンドライン） | <https://docs.python.org/3/library/unittest.html> |
| `doctest` | <https://docs.python.org/3/library/doctest.html> |
| 型ヒントの標準ライブラリ・`list[int]`（3.9）・ユニオンの縦棒の記法（3.10）・型パラメータ構文（3.12） | <https://docs.python.org/3/library/typing.html> ・ <https://peps.python.org/pep-0585/> ・ <https://peps.python.org/pep-0604/> ・ <https://peps.python.org/pep-0695/> |
| 型ヒントの導入と、実行時に検査されないこと | <https://peps.python.org/pep-0484/> ・ <https://docs.python.org/3/library/typing.html#module-typing> |
| 注釈を文字列にする `__future__`・3.14 の遅延評価 | <https://peps.python.org/pep-0563/> ・ <https://peps.python.org/pep-0649/> ・ <https://peps.python.org/pep-0749/> |
| コーディング規約・docstring の規約 | <https://peps.python.org/pep-0008/> ・ <https://peps.python.org/pep-0257/> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行。git の流れだけは実機（git 2.53.0）で実行 |
