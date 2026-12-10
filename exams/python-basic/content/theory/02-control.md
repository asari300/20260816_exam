---
title: 制御構造
order: 2
field: 制御構造
desc: if・elif・else と条件式・while と番兵・for と反復可能オブジェクト・range・break/continue/pass・ループの else・入れ子のループ・代入式（:=）・match 文（構造的パターンマッチ）
---

# 制御構造

この章を終えると、次のことができる。

- 条件分岐とループを組み合わせたプログラムを、実行せずにトレース（変数の値を順に追うこと）できる
- `range()` が作る数列を、開始・終了・刻みから正確に言える
- ループの `else` が**いつ実行されるか**を説明できる
- `match` 文が `if`–`elif` と**どこが違うか**を説明し、パターンを書ける

---

## 1. 条件分岐 if / elif / else

```python
def grade(score):
    if score >= 80:
        return "A"
    elif score >= 60:
        return "B"
    else:
        return "C"

print([grade(s) for s in (95, 80, 79, 60, 59)])
```

```text
['A', 'A', 'B', 'B', 'C']
```

- 条件は**上から順に**調べ、最初に真になった枝だけを実行し、残りは調べない。`elif` と `else` は省略できる。
- 条件には、真偽値でなくても**どんな値**でも書ける。偽値（`0` `""` `[]` `None` など。第1章）は偽、それ以外は真。
- 「どの枝も実行されない」ことがある（`else` が無く、すべての条件が偽のとき）。

```python
items = []
if items:
    print("あり")
else:
    print("空")

x = None
if x is None:
    print("未設定")
if not x:
    print("偽値（None でも 0 でも空でも入る）")
```

```text
空
未設定
偽値（None でも 0 でも空でも入る）
```

**条件式**（三項演算子）は、式として値を返す。

```python
age = 20
label = "成人" if age >= 18 else "未成年"
print(label)
print("A" if age > 30 else "B" if age > 10 else "C")
```

```text
成人
B
```

`値1 if 条件 else 値2` の形で、条件が真なら値1、偽なら値2。

条件の中で代入記号 `=` を書いても（`if x = 5:`）、**構文エラー**になる。比較は `==`。

```python
try:
    compile("if x = 5:\n    pass", "t", "exec")
except SyntaxError as e:
    print(type(e).__name__)
```

```text
SyntaxError
```

### 複数の条件を組み合わせる

```python
x = 15
if x > 10 and x < 20:
    print("10 より大きく 20 より小さい")
if 10 < x < 20:
    print("連鎖比較でも同じ")
if x % 3 == 0 or x % 5 == 0:
    print("3 か 5 の倍数")
if x == 5 or 15:
    print("常に真（15 が真だから）")
if x in (5, 15):
    print("x は 5 か 15")
```

```text
10 より大きく 20 より小さい
連鎖比較でも同じ
3 か 5 の倍数
常に真（15 が真だから）
x は 5 か 15
```

`x == 5 or 15` は `(x == 5) or 15` と読まれ、右辺の `15` が真なので**いつでも真**になる。複数の候補との比較は `x in (5, 15)` と書く。

ブロックは入れ子にできる。インデントの深さがそのまま構造になる。

```python
n = 12
if n > 0:
    if n % 2 == 0:
        print("正の偶数")
    else:
        print("正の奇数")
else:
    print("0 以下")
```

```text
正の偶数
```

---

## 2. while ループ

```python
n = 3
while n > 0:
    print(n)
    n -= 1
print("終了", n)
```

```text
3
2
1
終了 0
```

条件が真の間、ブロックを繰り返す。**ループを制御する変数**（ここでは `n`）を、ループの前で初期化し、ループの中で更新する。更新を忘れると**無限ループ**になる。

```python
total = 0
for text in ["3", "4", "stop", "9"]:
    if text == "stop":
        break
    total += int(text)
print(total)
```

```text
7
```

入力の終わりを示す特別な値を**番兵**（sentinel）という。上は `"stop"` が番兵。`while True:` で無限ループを書き、中で `break` する形もよく使う。

### break / continue / pass

| 文 | 動作 |
| --- | --- |
| `break` | **一番内側の**ループを、その場で終わらせる |
| `continue` | 今回の残りを飛ばして、次の繰り返し（`while` なら条件の判定）へ進む |
| `pass` | 何もしない。ブロックに文が1つは要る所に置く |

```python
for i in range(1, 8):
    if i % 2 == 0:
        continue
    if i > 5:
        break
    print(i, end=" ")
print()

def todo():
    pass

class Empty:
    pass

print(todo(), Empty.__name__)
```

```text
1 3 5 
None Empty
```

`continue` を `while` で使うときは、**更新の文より前に置くと更新が飛ばされて**無限ループになりやすい。

### 代入式（ウォルラス演算子 `:=`、3.8 で追加）

**式の中で名前に値を束縛できる**。値を一度だけ計算して、条件にも本体にも使いたいときに便利だ。

```python
data = [4, 8, 15, 16]
if (n := len(data)) > 3:
    print("3 つより多い:", n)

import io
f = io.StringIO("a\nb\n\nc\n")
while (line := f.readline().strip()) != "":
    print("行:", line)
```

```text
3 つより多い: 4
行: a
行: b
```

```python
for src in ["x := 1", "(x := 1)", "y = x := 1"]:
    try:
        compile(src, "t", "exec")
        print("ok  ", src)
    except SyntaxError:
        print("error", src)
```

```text
error x := 1
ok   (x := 1)
error y = x := 1
```

代入式は、**単独の文としては書けない**（括弧で囲めば式文になる）。右辺の代入に使うときも括弧が要る。

---

## 3. for ループと range

`for` は、**反復可能オブジェクト**（iterable。リスト・タプル・文字列・辞書・集合・`range`・ファイル・ジェネレータなど）から**要素を1つずつ取り出して**、ループ変数に束縛する。

```python
for ch in "abc":
    print(ch, end=" ")
print()
for key in {"x": 1, "y": 2}:
    print(key, end=" ")
print()
for i, v in enumerate(["a", "b"], start=1):
    print(i, v)
for a, b in zip([1, 2, 3], "xy"):
    print(a, b)
```

```text
a b c 
x y 
1 a
2 b
1 x
2 y
```

- 辞書をそのまま回すと**キー**が取れる（値は `.values()`、組は `.items()`。第4章）。
- `enumerate(列, start=n)` は `(番号, 要素)` の組を作る。`zip(a, b)` は**短いほう**に合わせて止まる。
- ループ変数は、`for` が終わっても**残る**。要素が空のときは、一度も束縛されない。

```python
for i in range(3):
    pass
print(i)
for j in []:
    pass
try:
    print(j)
except NameError as e:
    print("NameError:", e)
```

```text
2
NameError: name 'j' is not defined
```

`zip` は、長さが違うときにエラーにしたい場合 `strict=True`（3.10 で追加）を渡す。

```python
try:
    list(zip([1, 2, 3], "xy", strict=True))
except ValueError as e:
    print("ValueError:", e)
```

```text
ValueError: zip() argument 2 is shorter than argument 1
```

### range(): 整数の数列

`range(stop)`、`range(start, stop)`、`range(start, stop, step)` の3つの形がある。**`stop` は含まない**。`start` の既定は 0、`step` の既定は 1。

```python
print(list(range(5)))
print(list(range(2, 6)))
print(list(range(0, 10, 3)))
print(list(range(5, 0, -1)))
print(list(range(5, 5)), list(range(5, 0)))
r = range(10, 0, -2)
print(r, len(r), r[0], r[-1], 6 in r, list(r[1:3]))
```

```text
[0, 1, 2, 3, 4]
[2, 3, 4, 5]
[0, 3, 6, 9]
[5, 4, 3, 2, 1]
[] []
range(10, 0, -2) 5 10 2 True [8, 6]
```

- 「`stop` を含まない」ので、`range(n)` は `n` 個の要素（0 から n-1）を作る。**境界の1つずれ**（off-by-one）に注意。
- `step` が負なら、`start > stop` のときだけ要素ができる。**step は 0 にできない**（`ValueError`）。
- `range` は**数列を全部は作らず**、必要な値をその都度計算する。添字も `in` も使え、巨大な範囲でもメモリを食わない（`len` は長さが `sys.maxsize` を超えると `OverflowError`）。リストにしたいときは `list(range(...))`。
- `range` に浮動小数点数は渡せない（`TypeError`）。

```python
try:
    range(0, 1, 0.1)
except TypeError as e:
    print("TypeError:", e)
try:
    range(1, 5, 0)
except ValueError as e:
    print("ValueError:", e)
```

```text
TypeError: 'float' object cannot be interpreted as an integer
ValueError: range() arg 3 must not be zero
```

### 入れ子のループ

```python
for i in range(1, 4):
    for j in range(1, 4):
        if j > i:
            break
        print(i * j, end=" ")
    print()
```

```text
1 
2 4 
3 6 9 
```

内側の `break` は内側のループだけを抜ける。外側まで一気に抜けたいときは、フラグを使うか、関数にして `return` する。

```python
def find_pair(rows, target):
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v == target:
                return (r, c)
    return None

print(find_pair([[1, 2], [3, 4]], 3), find_pair([[1, 2]], 9))
```

```text
(1, 0) None
```

---

## 4. ループの else

`while` と `for` には `else` を付けられる。**ループが `break` で中断されずに最後まで回ったときだけ**実行される。

```python
def has_even(nums):
    for n in nums:
        if n % 2 == 0:
            print("偶数あり:", n)
            break
    else:
        print("偶数なし")

has_even([1, 3, 4])
has_even([1, 3, 5])
has_even([])
```

```text
偶数あり: 4
偶数なし
偶数なし
```

- 条件が最初から偽の `while` や、空の `for` も、「`break` されなかった」ので `else` が実行される。
- 「探して見つからなかったとき」の処理を、フラグ変数なしで書ける。`else` は「ループが条件に当たらなかった」と読むとよい。
- `return` や例外でループを抜けたときは、もちろん `else` も実行されない。

```python
n = 0
while n < 3:
    n += 1
else:
    print("while の else:", n)
```

```text
while の else: 3
```

---

## 5. match 文（構造的パターンマッチ、3.10 で追加）

`match` は、値を**パターン**と順に突き合わせ、最初に合った `case` のブロックを実行する。`if`–`elif` が「条件式の真偽」を調べるのに対して、**値の形（構造）に合わせて取り出し（分解）もできる**のが特徴だ。

```python
def http(status):
    match status:
        case 200:
            return "OK"
        case 301 | 302:
            return "リダイレクト"
        case 404:
            return "見つからない"
        case _:
            return "その他"

print([http(s) for s in (200, 302, 404, 500)])
```

```text
['OK', 'リダイレクト', '見つからない', 'その他']
```

- `case 301 | 302` は **or パターン**（どちらかに合えばよい）。数や文字列のリテラルとは `==` で比べるので、`case 1:` は `1.0` にも `True` にも合う。`None` `True` `False` だけは `is` で比べる。
- `case _` は**ワイルドカード**で、何にでも合う。既定の枝として最後に置く。どれにも合わず `_` も無いとき、`match` は何もせずに終わる（エラーにはならない）。
- `match` と `case` は**ソフトキーワード**なので、変数名にも使える。

### 構造を分解する

```python
def show(cmd):
    match cmd:
        case []:
            return "空"
        case [x]:
            return f"1つ: {x}"
        case [x, y]:
            return f"2つ: {x}, {y}"
        case ["go", *rest]:
            return f"go と残り {rest}"
        case {"type": "point", "x": px, "y": py}:
            return f"点 ({px}, {py})"
        case str() as s:
            return f"文字列 {s!r}"
        case _:
            return "不明"

for c in ([], [1], [1, 2], ["go", 3, 4], {"type": "point", "x": 1, "y": 2, "z": 0}, "hi", 3.5):
    print(show(c))
```

```text
空
1つ: 1
2つ: 1, 2
go と残り [3, 4]
点 (1, 2)
文字列 'hi'
不明
```

- `[x, y]` のような**シーケンスパターン**は、長さと要素に合わせて名前に束縛する。`*rest` は残りを集める。**文字列とバイト列は、シーケンスパターンの対象にならない**（1文字ずつには分解されない）。
- `{"key": 変数}` の**マッピングパターン**は、指定したキーを持つ辞書に合う。**余分なキーがあっても合う**。
- `型()` が**クラスパターン**で、`isinstance` と同様に調べる（`str() as s` は「`str` なら `s` に束縛」）。
- ガード（`case パターン if 条件:`）で、パターンに合ったうえでさらに条件を付けられる。

```python
def sign(n):
    match n:
        case int() if n < 0:
            return "負"
        case 0:
            return "零"
        case int():
            return "正"

print(sign(-3), sign(0), sign(8))
```

```text
負 零 正
```

### パターンの落とし穴

**名前だけのパターンは「比較」ではなく「束縛」**になる。定数と比べたいときは、ドットを含む名前（`Color.RED`）か、リテラルを書く。

```python
RED = 1

def bad(v):
    match v:
        case RED:
            return "RED に合った"

print(bad(99))
```

```text
RED に合った
```

`case RED:` は、`RED` の値と比べるのではなく、**何にでも合って `RED` に束縛する**（どんな値でも合ってしまう）。そのため、これより後ろに `case` を書くと構文エラーになる。

```python
src = """
match 1:
    case x:
        pass
    case 2:
        pass
"""
try:
    compile(src, "t", "exec")
except SyntaxError as e:
    print(e.msg)
```

```text
name capture 'x' makes remaining patterns unreachable
```

```python
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2

def name(c):
    match c:
        case Color.RED:
            return "赤"
        case Color.GREEN:
            return "緑"

print(name(Color.GREEN))
```

```text
緑
```

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| `range(5)` は 1 から 5 | `0, 1, 2, 3, 4`。`stop` は含まない。要素数は `stop - start`（step 1 のとき） |
| `range(5, 0)` が逆順 | **空**。逆順は `range(5, 0, -1)` |
| `if x == 1 or 2:` | 常に真。`x in (1, 2)` と書く |
| `if x = 5:` | 構文エラー。比較は `==` |
| ループ変数はループ内だけ | ループの後も**残る**（空の反復なら未定義で `NameError`） |
| `for` の途中でリストを変更 | 要素の飛ばしや重複が起きる。コピーを回すか、新しいリストを作る（第4章） |
| `break` で外側まで抜ける | 一番**内側**だけ。関数にして `return`、またはフラグ |
| ループの `else` は「ループが空のとき」 | **`break` されなかったとき**。空のループや条件が最初から偽でも実行される |
| `case RED:` で定数と比較 | 束縛になり何にでも合う。`Color.RED` のようにドット付き、またはリテラル |
| `match` は `switch` と同じ | 値の等値比較だけでなく、構造の分解ができる。**フォールスルーしない**（合った枝だけ実行） |
| `zip` は全要素を回す | 短いほうで止まる。長さの違いをエラーにするには `strict=True`（3.10） |
| `while` で更新を忘れる | 無限ループ。`continue` の位置にも注意 |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| `if` `while` `for` 文の文法とループの `else` | <https://docs.python.org/3/reference/compound_stmts.html> |
| `break` `continue` `pass` | <https://docs.python.org/3/reference/simple_stmts.html> |
| `match` 文・パターンの種類・名前の束縛と値パターンの違い | <https://docs.python.org/3/reference/compound_stmts.html#the-match-statement> |
| `match` の導入（3.10）と設計の背景 | <https://peps.python.org/pep-0634/> ・ <https://peps.python.org/pep-0636/> |
| 代入式 `:=`（3.8） | <https://peps.python.org/pep-0572/> |
| `range` の振る舞い（遅延・添字・`in`・`step` の制約） | <https://docs.python.org/3/library/stdtypes.html#range> |
| `enumerate` `zip`（`strict`、3.10 で追加） | <https://docs.python.org/3/library/functions.html#zip> ・ <https://docs.python.org/3/library/functions.html#enumerate> |
| チュートリアルの制御構造の章 | <https://docs.python.org/3/tutorial/controlflow.html> |
| 条件式（`A if C else B`） | <https://docs.python.org/3/reference/expressions.html#conditional-expressions> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
