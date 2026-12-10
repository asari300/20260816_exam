---
title: 実行モデル・字句・型と演算子
order: 1
field: 実行モデル・字句・型と演算子
desc: Python プログラムが動く仕組み（言語仕様と CPython）・インデントと文・識別子とキーワード・リテラル・名前と値の束縛・型と型変換・算術と比較と論理の演算子（優先順位・負数の割り算・浮動小数点・連鎖比較）
---

# 実行モデル・字句・型と演算子

この教材の例は、すべて公式の Docker イメージ（`python:3.10-slim` から `python:3.15-slim`）で実行し、出力を貼った。**版で結果が変わる所は版を書く**。何も書いていない例は 3.10 から 3.15 まで同じ出力になることを確かめてある。最新の安定版は 3.15（公式ドキュメントは 3.15.3）。

この章を終えると、次のことができる。

- 「言語の約束」と「CPython という実装の都合」を区別して説明できる
- 代入が「値のコピー」ではなく「名前を値に結びつけること」だと理解し、`is` と `==` を使い分けられる
- 整数の割り算・剰余・丸め・浮動小数点の誤差の結果を、実行せずに言える
- `and` `or` `not` の戻り値、連鎖比較、演算子の優先順位から式の値を追える

---

## 1. Python プログラムはどう動くか

**言語としての Python** と、それを動かす **処理系** は別のものだ。言語の仕様は公式の言語リファレンスに書かれ、いちばん広く使われる処理系が **CPython**（C で書かれた公式の実装）だ。ほかに PyPy などがある。この教材は、仕様に書かれた振る舞いと、CPython だけの都合を区別して書く。

```python
import sys
print(sys.implementation.name)
print(sys.version_info >= (3, 10))
```

```text
cpython
True
```

CPython はソースを読み込んで **バイトコード** にコンパイルし、それを **仮想マシン** が実行する。「インタープリタ型」と言っても、1行ずつ解釈するわけではない。バイトコードの形式は版ごとに変わる**実装の都合**で、言語の約束ではない。

実行のしかたは大きく4つある。

| 方法 | 書き方 | 用途 |
| --- | --- | --- |
| スクリプト | `python file.py` | プログラムを動かす |
| 1行 | `python -c "コード"` | ちょっと試す・シェルから使う |
| モジュール | `python -m モジュール名` | 標準ライブラリやインストール済みの道具を呼ぶ（`-m venv`、`-m unittest` など） |
| 対話モード | 引数なしの `python` | 式を打つとその値がすぐ表示される |

```sh
python -c "print(6 * 7)"
python -m json.tool --help | head -n 1
```

```text
42
usage: python -m json.tool [-h] [--sort-keys] [--no-ensure-ascii]
```

`python -c` の引数は、1つの文字列としてそのままプログラムになる。`python -m 名前` は、モジュールの検索パス（第7章）から名前を探して、スクリプトとして実行する。

---

## 2. 文・式・インデント・キーワード

- **式**は値を持つもの（`1 + 2`、`len(s)`）。**文**は値を持たず、動作を表す（代入、`if`、`def`、`import`）。
- 式は、そのまま1つの文にもなる（`print("a")` は式文）。
- **ブロック**（`if` や `def` の中身）は **インデント** で表す。`{}` は使わない。同じブロックの行は同じ深さにそろえる。

```python
for src in ["if True:\nprint(1)", "if True:\n    x = 1\n  y = 2", "x = 1\n    y = 2"]:
    try:
        compile(src, "t", "exec")
    except SyntaxError as e:
        print(type(e).__name__, "-", e.msg)
```

```text
IndentationError - expected an indented block after 'if' statement on line 1
IndentationError - unindent does not match any outer indentation level
IndentationError - unexpected indent
```

インデントの誤りは **構文エラー**（`IndentationError` は `SyntaxError` の子クラス）で、**実行前に**見つかる。インデントの幅は同じブロックの中でそろっていればよく、4スペースが標準の流儀だ。タブとスペースを混ぜて、タブの幅の取り方しだいで深さが変わってしまう書き方をすると `TabError` になる（混ぜないのが無難）。

**行継続**は、括弧の中なら自然に次の行へ続けられる。括弧が無いときは行末に `\` を置く。

```python
total = (1 +
         2 +
         3)
long = 1 + \
       2
print(total, long)
```

```text
6 3
```

**識別子**（変数・関数・クラスなどの名前）は、英字・数字・`_` を使い、数字で始められない。Unicode の文字も使えるが、一般には英数字を勧める。大文字と小文字は区別される。**キーワード**（予約語）は名前に使えない。

```python
import keyword
for name in ["abc", "_x", "1a", "変数", "class", "my-var"]:
    print(name, name.isidentifier(), keyword.iskeyword(name))
print(len(keyword.kwlist) > 30)
```

```text
abc True False
_x True False
1a False False
変数 True False
class True True
my-var False False
True
```

`isidentifier()` が `True` でも、`class` のようなキーワードなら名前に使えない（`keyword.iskeyword`）。

`match` `case` `_` などは**ソフトキーワード**で、特定の文脈（`match` 文など）でだけキーワードとして働き、それ以外では普通の名前として使える。一覧は版によって増える。

```python until=3.12
import keyword
print(keyword.softkwlist)
```

```text
['_', 'case', 'match']
```

```python since=3.12 until=3.15
import keyword
print(keyword.softkwlist)
```

```text
['_', 'case', 'match', 'type']
```

```python since=3.15
import keyword
print(keyword.softkwlist)
```

```text
['_', 'case', 'lazy', 'match', 'type']
```

3.12 で `type`（`type` 文。第12章）が、3.15 で `lazy`（遅延インポート。PEP 810）が加わった。つまり `type = 5` や `match = 1` と書いても動く。組み込み関数の名前（`list`、`str`、`max`、`id` など）はキーワードではないので代入で上書きできてしまう（第5章の「落としやすい点」）。

```python
type = 5
match = 1
print(type + match)
del type
print(type(3))
```

```text
6
<class 'int'>
```

**コメント**は `#` から行末まで。文字列の中の `#` はコメントではない。

---

## 3. リテラル

**リテラル**はソースにそのまま書いた値だ。

```python
print(1_000_000, 0b1010, 0o17, 0xFF)
print(3.14, .5, 1e3, 2.5e-3)
print('単引用符', "二重引用符", """三重引用符は
複数行を書ける""")
print(True, False, None)
print(type(10), type(10.0), type("10"), type(True), type(None))
```

```text
1000000 10 15 255
3.14 0.5 1000.0 0.0025
単引用符 二重引用符 三重引用符は
複数行を書ける
True False None
<class 'int'> <class 'float'> <class 'str'> <class 'bool'> <class 'NoneType'>
```

- 整数は `1_000_000` のように **`_` で桁を区切れる**（読みやすさのためだけ）。`0b` 2進、`0o` 8進、`0x` 16進。**整数の大きさに上限はない**（メモリの許す限り。下の例）。
- 10進の数で小数点か `e` を含むもの（`3.14` `1e3`）は `float`（浮動小数点数。倍精度）。`0xE1` のような16進は `e` を含んでも `int`。
- 文字列は `'...'` でも `"..."` でもよく、中に引用符を含めたいときは反対の引用符で囲む。三重引用符は改行を含められる。エスケープは `\n`（改行）、`\t`（タブ）、`\\`（バックスラッシュ）、`\'`、`\"`。
- `True` `False` は `bool`、`None` は「値が無い」ことを表す唯一の値（型は `NoneType`）。

```python
n = 10 ** 5000
print(n.bit_length())
try:
    str(n)
except ValueError as e:
    print("ValueError:", "Exceeds the limit" in str(e))
import sys
sys.set_int_max_str_digits(0)
print(len(str(n)))
```

```text
16610
ValueError: True
5001
```

整数そのものは桁数に上限がないが、**10進数の文字列との相互変換には、CPython が上限（既定は 4300 桁）を設けている**（巨大な数を文字列に変換させる攻撃への対策。3.11 で入り、3.10 の後のパッチ版にも取り込まれた）。2進・8進・16進の変換には上限が無い。これは CPython の実装上の約束で、言語の仕様ではない。

```python
print("it's", 'say "hi"', 'it\'s', "a\tb\\c")
print(r"C:\new\table")
print(len("a\nb"), len(r"a\nb"))
```

```text
it's say "hi" it's a	b\c
C:\new\table
3 4
```

先頭に `r` を付けた **raw 文字列**は、バックスラッシュをそのまま文字として扱う（正規表現やパスで使う。第3章）。

---

## 4. 変数は「名前」で、代入は「束縛」

Python の変数は、箱に値を入れるのではなく、**名前を値（オブジェクト）に結びつける** ものだ。代入 `a = b` は、`b` が指しているオブジェクトに `a` という名前も付けるだけで、コピーは作らない。

```python
a = [1, 2, 3]
b = a
b.append(4)
print(a, b, a is b)

c = [1, 2, 3, 4]
print(a == c, a is c)
```

```text
[1, 2, 3, 4] [1, 2, 3, 4] True
True False
```

- `==` は **値が等しいか**、`is` は **同じオブジェクトか**（同一性）を調べる。
- 同じ可変オブジェクトに2つの名前が付いていると（**エイリアス**）、片方を変えるともう片方にも見える。コピーが必要なら明示する（第4章）。
- 整数・文字列・タプルのような**不変**オブジェクトは、中身を変えられない。`x += 1` は、`x` を新しい値に付け替える。

```python
x = 10
y = x
x += 1
print(x, y)
a, b = 1, 2
a, b = b, a
print(a, b)
first, *rest = [10, 20, 30]
print(first, rest)
p = q = []
print(p is q)
```

```text
11 10
2 1
10 [20, 30]
True
```

- `a, b = b, a` の入れ替えは、右辺を先に全部評価してから束縛するので成り立つ。
- `p = q = []` は、**同じ**空リストに2つの名前を付ける。「それぞれ別のリスト」ではない。
- 名前は `del x` で消せる。存在しない名前を参照すると `NameError`。

`is` を整数や文字列の比較に使ってはいけない。同じ値のオブジェクトが同一かどうかは、**言語が保証していない**。

```python
x = int("256")
y = int("256")
print(x == y, x is y)
x = int("100000")
y = int("100000")
print(x == y, x is y)
```

```text
True True
True False
```

CPython は小さな整数（-5 から 256）を使い回すので、上の1つ目は同一になる。これは **CPython の実装の都合**（小整数キャッシュ）で、言語の保証ではない。文字列の「インターン」（同じ内容の文字列を共有すること）も同じ種類の実装の都合だ。**値の比較は `==`**、`is` を使うのは `x is None` のような**シングルトン**との比較だけにする。整数・文字列などのリテラルとの `is` は、コンパイル時に `SyntaxWarning` が出る（`None` `True` `False` `...` との比較は出ない）。警告の文面は版で違い、3.11 までは «with a literal»、3.12 からは «with 'int' literal» のように型名が入る。

```python until=3.12
import warnings
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    compile("x = 1\nprint(x is 1)", "t", "exec")
print(w[0].category.__name__, w[0].message)
```

```text
SyntaxWarning "is" with a literal. Did you mean "=="?
```

```python since=3.12
import warnings
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    compile("x = 1\nprint(x is 1)", "t", "exec")
print(w[0].category.__name__, w[0].message)
```

```text
SyntaxWarning "is" with 'int' literal. Did you mean "=="?
```

---

## 5. 型と型変換

Python は **動的型付け**で、型は名前ではなく**値（オブジェクト）が持つ**。名前には後から別の型の値を結びつけられる。ただし**強い型付け**でもあり、暗黙に型を変換しすぎない。

```python
v = 5
print(type(v).__name__)
v = "five"
print(type(v).__name__)
try:
    print("5" + 5)
except TypeError as e:
    print("TypeError:", e)
print("5" * 3, [0] * 3, "5" + str(5), int("5") + 5)
```

```text
int
str
TypeError: can only concatenate str (not "int") to str
555 [0, 0, 0] 55 10
```

- `+` は数値どうしなら加算、文字列どうしなら連結。**文字列と数値を `+` で混ぜると `TypeError`**。`*` は「文字列やリストの繰り返し」にも使える。
- 型の確認には `isinstance(値, 型)` を使う。`type(x) == int` は、サブクラスを区別してしまう。

```python
print(isinstance(True, int), True + True, issubclass(bool, int))
print(isinstance(3, (int, float)), type(True) is bool)
```

```text
True 2 True
True True
```

**`bool` は `int` のサブクラス**で、`True` は 1、`False` は 0 として計算にも使える。

**型変換**は、型の名前を関数のように呼ぶ。

```python
print(int("42"), int(" 42 "), int("1_000"), int(3.9), int(-3.9))
print(float("1e3"), float(3), str(3.0), str(True))
print(int("ff", 16), int("0x1f", 0), int(True))
for s in ["3.5", "abc", ""]:
    try:
        int(s)
    except ValueError as e:
        print("ValueError:", e)
print(bool(0), bool(0.0), bool(""), bool([]), bool(None), bool("0"), bool("False"))
```

```text
42 42 1000 3 -3
1000.0 3.0 3.0 True
255 31 1
ValueError: invalid literal for int() with base 10: '3.5'
ValueError: invalid literal for int() with base 10: 'abc'
ValueError: invalid literal for int() with base 10: ''
False False False False False True True
```

- `int(小数)` は **0 に向かって切り捨てる**（`-3.9` は `-3`）。四捨五入ではない。
- `int("3.5")` のように、小数の書かれた文字列は `ValueError`。`int(float("3.5"))` と二段にする。
- **偽として扱われる値**（偽値）は、`False`・`None`・数の 0（`0` `0.0`）・空のもの（`""` `[]` `()` `{}` `set()`）。それ以外は真。文字列 `"0"` や `"False"` は空でないので**真**。

**`input()` は常に文字列を返す**。数として使うなら変換する。

```python
import io, sys
sys.stdin = io.StringIO("20\n22\n")
a = input("1つ目: ")
b = input("2つ目: ")
print(repr(a), a + b, int(a) + int(b))
```

```text
1つ目: 2つ目: '20' 2022 42
```

プロンプトの文字列は標準出力に出るので、出力の1行目に `1つ目: 2つ目: ` が続いている。文字列どうしの `+` は連結なので `'2022'`、数に変換してから足すと `42`。

`print()` は、`sep`（区切り。既定は空白）と `end`（末尾。既定は改行）をキーワード引数で変えられる。

```python
print(1, 2, 3, sep="-", end="!\n")
print("a", "b", sep="")
```

```text
1-2-3!
ab
```

---

## 6. 演算子

### 算術演算子

| 演算子 | 意味 | 例 | 結果 |
| --- | --- | --- | --- |
| `+` `-` `*` | 加減乗 | `3 * 4` | `12` |
| `/` | **真の除算**（`int` `float` どうしなら常に `float`） | `7 / 2` | `3.5` |
| `//` | **切り下げ除算**（床関数） | `7 // 2` | `3` |
| `%` | 剰余 | `7 % 3` | `1` |
| `**` | べき乗 | `2 ** 10` | `1024` |

```python
print(7 / 2, 4 / 2, 7 // 2, 7 % 3, 2 ** 10)
print(-7 // 2, -7 % 3, 7 // -2, 7 % -3)
print(divmod(-7, 2), int(-7 / 2))
print(7.5 // 2, 7.5 % 2)
print(2 ** -1, 2 ** 100)
print(-2 ** 2, (-2) ** 2, 2 ** 3 ** 2)
try:
    1 / 0
except ZeroDivisionError as e:
    print("ZeroDivisionError:", e)
```

```text
3.5 2.0 3 1 1024
-4 2 -4 -2
(-4, 1) -3
3.0 1.5
0.5 1267650600228229401496703205376
-4 4 512
ZeroDivisionError: division by zero
```

- `/` は割り切れても `float`（`4 / 2` は `2.0`）。
- **`//` は負の無限大の方向に丸める**（`-7 // 2` は `-4`。`-3` ではない）。**剰余 `%` の符号は右辺（割る数）と同じ**になる。整数なら `a == (a // b) * b + a % b` がいつでも成り立つ（`float` では誤差があり、等しいとは限らない）。C 言語や Java のように 0 に向かって丸めるのとは違う。0 に向けたいなら `int(-7 / 2)` のように `int()` を通す。
- 0 での除算・剰余は `ZeroDivisionError`（`//` と `%` でも）。
- `**` は右結合（`2 ** 3 ** 2` は `2 ** (3 ** 2)` で `512`）。単項マイナスより**強く**結びつくので、`-2 ** 2` は `-(2 ** 2)` で `-4`。
- 整数の `**` に負の指数を使うと `float` になる。

### 浮動小数点数の誤差

`float` は2進数で値を持つので、**多くの小数は正確に表せない**（0.1 は無限に続く2進小数になる）。

```python
print(0.1 + 0.2, 0.1 + 0.2 == 0.3)
print(round(0.1 + 0.2, 10) == 0.3)
import math
print(math.isclose(0.1 + 0.2, 0.3))
from decimal import Decimal
print(Decimal("0.1") + Decimal("0.2"))
print(round(2.5), round(3.5), round(-2.5), round(2.675, 2), round(1234, -2))
print(f"{2.5:.0f}", f"{0.125:.2f}")
```

```text
0.30000000000000004 False
True
True
0.3
2 4 -2 2.67 1200
2 0.12
```

- 等しいかは `==` でなく `math.isclose()` で調べる。金額のように正確な10進数が要るときは `decimal` を使う（第11章）。
- **`round()` は「偶数への丸め」（銀行丸め）**: `round(2.5)` は `2`、`round(3.5)` は `4`。小数の桁指定では、2進表現の誤差のため `round(2.675, 2)` が `2.67`（2.68 ではない）になる。第2引数に負の数を渡すと、整数の桁（`round(1234, -2)` は `1200`）を丸める。
- 書式指定 `f"{2.5:.0f}"` も、ちょうど中間の値は偶数側に丸める（`0.125` は2進で正確に表せるので `0.12`）。
- 整数の結果が欲しいときは `int()`（切り捨て）、`round()`（偶数丸め）、`math.floor` / `math.ceil` / `math.trunc`（第11章）を使い分ける。

### 比較・論理演算子

比較演算子は `==` `!=` `<` `<=` `>` `>=`、そして `is` `is not` `in` `not in`。結果は `bool`。

**比較は連鎖できる**。`a < b < c` は `a < b and b < c` と同じで、`b` は**一度だけ**評価される。

```python
x = 5
print(1 < x < 10, 1 < x > 3, 3 == 3.0 == 3)
print(1 < 3 > 2, 1 == 1 < 2)
print(not 1 == 2, not (1 == 2))
```

```text
True True True
True True
True True
```

**`and` `or` は短絡評価**で、**真偽値ではなく、決め手になったオペランドそのもの**を返す。

```python
print(0 or "既定値", "" or [] or None, 5 and 7, 0 and 1 / 0)
print("a" and "b", None and "b", [] or [1])
print(True or False and False, (True or False) and False)
print(not "abc", not "")
```

```text
既定値 None 7 0
b None [1]
True False
False True
```

- `a or b` は、`a` が真なら `a`、そうでなければ `b`。**`x or 既定値`** は定番の書き方だが、`x` が `0` や空文字のときも既定値になるので注意。
- `and` は `or` より優先順位が高い。`not` は比較より低い（`not 1 == 2` は `not (1 == 2)`）。
- `and` `or` `not` のうち、結果がいつも `bool` になるのは `not` だけ。

### 優先順位（強い順）

| 強さ | 演算子 |
| --- | --- |
| 強 | `(...)`、添字・属性・呼び出し `x[i]` `x.a` `f()` |
| | `**` |
| | 単項 `+x` `-x` `~x` |
| | `*` `/` `//` `%` |
| | `+` `-` |
| | シフト `<<` `>>`、ビット `&` → `^` → 縦棒（OR） |
| | 比較・`in`・`is`（連鎖できる） |
| | `not` |
| | `and` |
| | `or` |
| | 条件式 `A if C else B` |
| | `lambda` |
| 弱 | 代入式 `:=`（第2章） |

迷ったら括弧を付ける。**単項演算子**は1つのオペランドをとる（`-x`、`not x`）。**二項演算子**は2つをとる（`x - y`）。同じ強さの算術演算子は、`**` を除いて左から結合する（`**` と条件式は右から。比較は連鎖する）。

### 複合代入

`x += 1` のように、演算と代入を合わせた形がある（`-=` `*=` `/=` `//=` `%=` `**=` など）。

```python
n = 10
n += 5
n //= 4
n **= 2
print(n)
s = "ab"
s *= 3
print(s)
```

```text
9
ababab
```

文字列やリストに対する `+=` は、リストでは**その場で変更**し、文字列（不変）では新しいオブジェクトに付け替える。この違いは第4章でもう一度出てくる。

### ビット演算（参考）

`&`（AND）、`|`（OR）、`^`（XOR）、`~`（反転）、`<<` `>>`（シフト）は整数のビットを扱う。

```python
print(0b1100 & 0b1010, 0b1100 | 0b1010, 0b1100 ^ 0b1010, 1 << 4, 255 >> 4)
print(bin(10), hex(255), oct(8))
```

```text
8 14 6 16 15
0b1010 0xff 0o10
```

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| `a = b` は値のコピー | 同じオブジェクトに名前が2つ付くだけ。可変オブジェクトは片方の変更が両方に見える |
| `is` で値を比べる | `==` が値、`is` は同一性。小整数キャッシュや文字列のインターンは CPython の実装の都合 |
| `-7 // 2 == -3` | `-4`（切り下げ）。`%` の符号は右辺と同じなので `-7 % 3` は `2` |
| `7 / 2 == 3` | `3.5`。`/` は常に `float` |
| `0.1 + 0.2 == 0.3` | `False`。`math.isclose` か `decimal` |
| `round(2.5) == 3` | `2`（偶数丸め）。`round(2.675, 2)` は `2.67` |
| `int(-3.9) == -4` | `-3`（0 に向かう）。`math.floor` なら `-4` |
| `-2 ** 2 == 4` | `-4`。`**` は単項マイナスより強い |
| `a < b < c` は `(a < b) < c` | `a < b and b < c`。`1 < 3 > 2` も `True` |
| `x or 既定値` で 0 も有効値 | `0` や `""` も偽。`x if x is not None else 既定値` を使う |
| `input()` が数を返す | **文字列**。`int()` や `float()` で変換する |
| `bool("False")` は偽 | 空でない文字列は**真** |
| `p = q = []` は別々のリスト | 同じリスト |
| `print` の返す値 | `None`。`x = print(1)` の `x` は `None` |
| 組み込み名の上書き | `list = [1]` の後は `list(...)` が呼べなくなる。キーワードでないので警告もない |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| 字句構造（インデント・行継続・識別子・キーワード・ソフトキーワード・リテラル） | <https://docs.python.org/3/reference/lexical_analysis.html> |
| 実行モデル（名前の束縛・スコープ・名前解決） | <https://docs.python.org/3/reference/executionmodel.html> |
| データモデル（オブジェクトの同一性・型・値・不変と可変） | <https://docs.python.org/3/reference/datamodel.html> |
| 式（算術・比較の連鎖・ブール演算・優先順位・値の比較） | <https://docs.python.org/3/reference/expressions.html> |
| 組み込み型（数値型・真偽値の判定・`int` `float` の演算） | <https://docs.python.org/3/library/stdtypes.html> |
| 組み込み関数（`round` `divmod` `int` `isinstance` `input` `print`） | <https://docs.python.org/3/library/functions.html> |
| 浮動小数点数の誤差の説明（チュートリアル） | <https://docs.python.org/3/tutorial/floatingpoint.html> |
| 電卓としての Python（チュートリアル 数値・文字列・リスト） | <https://docs.python.org/3/tutorial/introduction.html> |
| インタープリタの起動方法（`-c` `-m`） | <https://docs.python.org/3/using/cmdline.html> |
| `keyword` モジュール | <https://docs.python.org/3/library/keyword.html> |
| 3.12 で `type` がソフトキーワードに（`type` 文） | <https://peps.python.org/pep-0695/> |
| 3.15 で `lazy` がソフトキーワードに（遅延インポート） | <https://peps.python.org/pep-0810/> |
| 10進数の文字列との変換の桁数の上限（CPython） | <https://docs.python.org/3/library/stdtypes.html#int-max-str-digits> |
| バイトコード・CPython の用語 | <https://docs.python.org/3/glossary.html#term-bytecode> ・ <https://docs.python.org/3/glossary.html#term-CPython> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
