---
title: 関数（引数・スコープ・クロージャ・lambda）
order: 5
field: 関数（引数・スコープ・クロージャ・lambda）
desc: def と return・None・複数の戻り値・位置引数とキーワード引数・既定値（可変な既定値の罠）・*args と **kwargs・位置専用とキーワード専用・引数の渡され方・スコープ（LEGB・global・nonlocal・シャドーイング）・クロージャと遅延束縛・lambda・map と filter・再帰
---

# 関数（引数・スコープ・クロージャ・lambda）

この章を終えると、次のことができる。

- 引数の種類（位置・キーワード・既定値・`*args`・`**kwargs`・位置専用・キーワード専用）を組み合わせた定義と呼び出しを正しく書ける
- 名前がどのスコープで解決されるか（LEGB）を、`global` `nonlocal` の有無も含めて言える
- **可変な既定値**と**クロージャの遅延束縛**という、2大落とし穴の原因を説明できる
- `lambda`・`map`・`filter`・`sorted(key=...)` を読み書きできる

---

## 1. 関数の定義と戻り値

```python
def area(w, h=1):
    """長方形の面積を返す。"""
    return w * h

print(area(3, 4), area(5), area.__name__, area.__doc__)

def no_return(x):
    x + 1

def early(x):
    if x < 0:
        return "負"
    return "非負"

def pair(a, b):
    return a + b, a - b

print(no_return(1), early(-1), early(1))
s, d = pair(5, 3)
print(pair(5, 3), s, d)
```

```text
12 5 area 長方形の面積を返す。
None 負 非負
(8, 2) 8 2
```

- `def 名前(引数):` で定義する。本体はインデントしたブロック。関数名は変数と同じ規則（第1章）。
- **`return` は関数をその場で終わらせ**、値を呼び出し元に返す。`return` が無い、または値なしの `return` なら **`None`** が返る。`print()` で表示することと、`return` で返すことは別だ。
- 複数の値を返すのは、**タプルを返している**（`return a + b, a - b`）。受け取り側でアンパックできる。
- 関数もオブジェクトで、`__name__` や、最初に書いた文字列（**docstring**）が `__doc__` に入る。

関数は**値**なので、変数に代入したり、引数に渡したり、リストに入れたりできる。

```python
def twice(f, x):
    return f(f(x))

def inc(n):
    return n + 1

g = inc
print(twice(inc, 5), g is inc, [fn(1) for fn in (inc, str, float)])
```

```text
7 True [2, '1', 1.0]
```

---

## 2. 引数

### 位置引数・キーワード引数・既定値

```python
def power(base, exp=2):
    return base ** exp

print(power(3), power(3, 3), power(exp=3, base=2), power(2, exp=5))
for bad in ("power()", "power(1, 2, 3)", "power(1, base=2)", "power(1, x=2)"):
    try:
        eval(bad)
    except TypeError as e:
        print(bad, "->", e)
```

```text
9 27 8 32
power() -> power() missing 1 required positional argument: 'base'
power(1, 2, 3) -> power() takes from 1 to 2 positional arguments but 3 were given
power(1, base=2) -> power() got multiple values for argument 'base'
power(1, x=2) -> power() got an unexpected keyword argument 'x'
```

- **位置引数**は並びで対応づけ、**キーワード引数** `名前=値` は名前で対応づける。キーワード引数は順序が自由だが、**値を直接書く位置引数のあとに**書く（`power(2, exp=5)` はよいが、`power(exp=5, 2)` は構文エラー）。
- 既定値の付いた引数は、省略できる。**位置で渡せる引数では、既定値の付いた引数のあとに既定値なしの引数は置けない**（`def f(a=1, b)` は構文エラー）。`*` より後のキーワード専用の引数は、この制限を受けない（`def f(a=1, *, b)` は書ける）。
- 足りない・多い・重複・存在しない名前の引数は `TypeError` になる。

組み込みの `print()` もキーワード引数で `sep`（区切り）と `end`（末尾）を受け取る（第1章）。

### 既定値は定義時に一度だけ評価される

**既定値の式は、`def` を実行したとき一度だけ評価される**。呼び出しのたびに評価し直されない。

```python
def add_to(x, lst=[]):
    lst.append(x)
    return lst

print(add_to(1), add_to(2), add_to(3, []))

def add_to_fixed(x, lst=None):
    if lst is None:
        lst = []
    lst.append(x)
    return lst

print(add_to_fixed(1), add_to_fixed(2))
print(add_to.__defaults__)

import itertools
counter = itertools.count()
def stamp(n=next(counter)):
    return n
print(stamp(), stamp(), next(counter))
```

```text
[1, 2] [1, 2] [3]
[1] [2]
([1, 2],)
0 0 1
```

可変な既定値（リスト・辞書・集合）は、**呼び出しをまたいで同じオブジェクトを使い回す**ので、前の呼び出しの結果が残る。「無いことを表す `None`」を既定値にして、関数の中で新しく作る（上の `add_to_fixed`）。不変な既定値（数・文字列・`None`・タプル）は問題ない。

### `*args` と `**kwargs`

```python
def show(a, b=0, *args, **kwargs):
    print(a, b, args, kwargs)

show(1)
show(1, 2, 3, 4, x=5, y=6)
nums = [10, 20, 30]
opts = {"b": 1, "z": 2}
show(*nums)
show(0, **opts)

def total(*numbers):
    return sum(numbers), type(numbers).__name__

print(total(1, 2, 3), total())
```

```text
1 0 () {}
1 2 (3, 4) {'x': 5, 'y': 6}
10 20 (30,) {}
0 1 () {'z': 2}
(6, 'tuple') (0, 'tuple')
```

- 定義の `*args` は、**余った位置引数を `tuple` に集める**。`**kwargs` は、**余ったキーワード引数を `dict` に集める**。名前は慣習で、`*` と `**` が本体。
- 呼び出しの `*列` は、反復可能オブジェクトを**位置引数に展開**、`**辞書` は**キーワード引数に展開**する。
- 並びの順序は、**通常の引数 → 既定値付き → `*args` → `**kwargs`**。

### 位置専用（`/`）とキーワード専用（`*`）

```python
def f(a, b, /, c, *, d):
    return (a, b, c, d)

print(f(1, 2, 3, d=4), f(1, 2, c=3, d=4))
for bad in ("f(a=1, b=2, c=3, d=4)", "f(1, 2, 3, 4)"):
    try:
        eval(bad)
    except TypeError as e:
        print("TypeError")
print(sorted(("b", "a"), key=None, reverse=True))
```

```text
(1, 2, 3, 4) (1, 2, 3, 4)
TypeError
TypeError
['b', 'a']
```

- **`/` より前**の引数は**位置でしか渡せない**（位置専用。3.8 で追加）。**`*`（または `*args`）より後**の引数は**キーワードでしか渡せない**（キーワード専用）。`/` と `*` の間は、どちらでもよい。
- 組み込み関数にも多い（`sorted(iterable, /, *, key=None, reverse=False)`）。API を明確にしたいときに使う。

### 引数の渡され方（オブジェクト参照渡し）

関数に渡されるのは、**オブジェクトへの参照**（名前の束縛）だ。仮引数の名前は、呼び出し側の値に結びつけられる。

```python
def rebind(x):
    x = [0]

def mutate(x):
    x.append(0)

def counter_up(n):
    n += 1
    return n

a = [1]
rebind(a)
print(a)
mutate(a)
print(a)
k = 5
counter_up(k)
print(k)
```

```text
[1]
[1, 0]
5
```

- 仮引数に**別の値を代入しても**（`x = [0]`）、呼び出し側には届かない（名前が付け替わるだけ）。
- **可変オブジェクトを変更する**（`x.append(0)`）と、呼び出し側からも見える。
- 整数や文字列のような不変オブジェクトは、関数の中で変更できない。結果は `return` で返す。

---

## 3. スコープと名前の解決

名前の検索は、内側から外側へ **L**ocal（関数内）→ **E**nclosing（外側の関数）→ **G**lobal（モジュール）→ **B**uilt-in（組み込み）の順に行う（**LEGB**）。

```python
x = "global"

def outer():
    x = "enclosing"
    def inner():
        return x
    return inner()

def read_global():
    return x

def local_shadow():
    x = "local"
    return x

print(outer(), read_global(), local_shadow(), x)
print(len, "len" in dir(__builtins__))
```

```text
enclosing global local global
<built-in function len> True
```

- 関数の中で名前に**代入すると、その名前はその関数のローカル**になる（外の同名の変数は変わらない。これが**シャドーイング**）。読むだけなら外側の名前が見える。
- 名前が見つからないと `NameError`。

### `global` と `nonlocal`

```python
count = 0

def bad():
    count += 1

def good():
    global count
    count += 1

try:
    bad()
except UnboundLocalError as e:
    print("UnboundLocalError", issubclass(UnboundLocalError, NameError))
good(); good()
print(count)

def make():
    n = 0
    def inc():
        nonlocal n
        n += 1
        return n
    return inc

c = make()
print(c(), c(), c())
```

```text
UnboundLocalError True
2
1 2 3
```

- 関数の中のどこかに `count += 1`（代入）があると、`count` は**その関数全体でローカル**と決まる。代入より前に読むと `UnboundLocalError`（`NameError` の子クラス）。エラーメッセージは 3.11 で変わった。

```python until=3.11
count = 0
def bad():
    count += 1
try:
    bad()
except UnboundLocalError as e:
    print(e)
```

```text
local variable 'count' referenced before assignment
```

```python since=3.11
count = 0
def bad():
    count += 1
try:
    bad()
except UnboundLocalError as e:
    print(e)
```

```text
cannot access local variable 'count' where it is not associated with a value
```

- **`global 名前`** で、モジュールの変数に代入できると宣言する。**`nonlocal 名前`** で、**外側の関数**の変数に代入できると宣言する。
- 読むだけなら宣言は要らない。**変更**（`lst.append(1)` のようなメソッド呼び出し）は代入ではないので、宣言なしで外側のリストを変えられる。
- **グローバル変数の多用は避ける**。どの関数が値を書き換えるか追えず、テストもしにくい。値は引数で渡して、戻り値で受け取る。

**組み込みの名前を上書きしない**（`list = [1, 2]`、`sum = 0`、`input = ...`）。そのスコープでは本来の関数が呼べなくなる。

```python
nums = [3, 4]
sum = 0
for n in nums:
    sum += n
try:
    print(sum(nums))
except TypeError as e:
    print("TypeError:", e)
del sum
print(sum(nums))
```

```text
TypeError: 'int' object is not callable
7
```

---

## 4. クロージャ

**クロージャ**は、外側の関数の変数を**覚えたまま**返される内側の関数だ。

```python
def make_multiplier(n):
    def multiply(x):
        return x * n
    return multiply

double = make_multiplier(2)
triple = make_multiplier(3)
print(double(5), triple(5), double.__closure__[0].cell_contents)

def accumulator():
    total = 0
    def add(x):
        nonlocal total
        total += x
        return total
    return add

acc = accumulator()
print(acc(10), acc(5), accumulator()(1))
```

```text
10 15 2
10 15 1
```

- `make_multiplier` が終わった後も、`multiply` は `n` を使える。値でなく**変数（セル）そのもの**を覚えている。呼び出しごとに別のセルができるので、`double` と `triple` は別々の `n` を持つ。
- `nonlocal` を使うと、内側の関数が覚えた変数を更新できる（状態を持つ関数）。

### 遅延束縛

クロージャは**変数を**覚えるので、変数の値は**呼び出したとき**の値になる。ループで関数を作るときの典型的な落とし穴だ。

```python
funcs = [lambda: i for i in range(3)]
print([f() for f in funcs])

funcs = [lambda i=i: i for i in range(3)]
print([f() for f in funcs])

def make(i):
    return lambda: i

funcs = [make(i) for i in range(3)]
print([f() for f in funcs])

from functools import partial
funcs = [partial(int.__add__, i) for i in range(3)]
print([f(10) for f in funcs])
```

```text
[2, 2, 2]
[0, 1, 2]
[0, 1, 2]
[10, 11, 12]
```

最初のリストは、3つの `lambda` がすべて**同じ変数 `i`** を指していて、ループが終わった後の `i`（`2`）を返す。直し方は、**既定値で呼び出し時の値を固定する**（`i=i`）、**関数の引数として渡す**（`make(i)`）、`functools.partial` で引数を固定する、のいずれか。

---

## 5. lambda

`lambda 引数: 式` は、**1つの式だけ**を持つ名前のない関数をその場で作る。式の値が戻り値になる。

```python
add = lambda a, b=1: a + b
print(add(2), add(2, 5), add.__name__, (lambda x: x * 2)(4))
pairs = [("b", 2), ("a", 3), ("c", 1)]
print(sorted(pairs), sorted(pairs, key=lambda p: p[1]), max(pairs, key=lambda p: p[1]))
print(sorted(["bb", "a", "ccc"], key=len, reverse=True))
for src in ("lambda x: return x", "lambda x: y = x", "lambda x: x + 1"):
    try:
        compile(src, "t", "eval")
        print("ok")
    except SyntaxError:
        print("SyntaxError", src)
```

```text
3 7 <lambda> 8
[('a', 3), ('b', 2), ('c', 1)] [('c', 1), ('b', 2), ('a', 3)] ('a', 3)
['ccc', 'bb', 'a']
SyntaxError lambda x: return x
SyntaxError lambda x: y = x
ok
```

- 本体は**式1つだけ**で、`return` も代入文も書けない（文は書けない）。複数の文や、名前を付けて何度も使うなら、`def` を使う。
- `sorted` `min` `max` の `key=` や、`map` `filter` に渡す短い関数に向く。
- 関数を引数に受け取る関数（`map` `filter` `sorted` など）や、関数を返す関数を**高階関数**という。PEP 8 は、lambda を変数に代入するのでなく `def` を使うことを勧める。
- 関数のオブジェクトは名前を `<lambda>` に持つ（出力の `<lambda>`）。トレースバックで読みにくいのも、`def` が勧められる理由だ。

### map と filter

```python
nums = [1, 2, 3, 4, 5, 6]
m = map(lambda x: x * x, nums)
f = filter(lambda x: x % 2 == 0, nums)
print(type(m).__name__, type(f).__name__)
print(list(m), list(f), list(m))
print(list(map(str.upper, ["a", "b"])), list(map(lambda a, b: a + b, [1, 2], [10, 20, 30])))
print([x * x for x in nums], [x for x in nums if x % 2 == 0])
print(list(filter(None, [0, 1, "", "a", None, []])))
```

```text
map filter
[1, 4, 9, 16, 25, 36] [2, 4, 6] []
['A', 'B'] [11, 22]
[1, 4, 9, 16, 25, 36] [2, 4, 6]
[1, 'a']
```

- **Python 3 の `map` と `filter` は、リストではなく、イテレータ（遅延評価のオブジェクト）を返す**。中身を取り出すには `list(...)` などで消費する。1度消費すると**空になる**（`list(m)` の2回目）。
- 複数のリストを渡した `map` は、**短いほうに合わせて**止まる。`filter(None, 列)` は、真の要素だけを残す。
- 内包表記（第4章）でも同じことが書け、`lambda` が要らないぶん読みやすいことが多い。

---

## 6. 再帰と呼び出しの深さ

関数は**自分自身を呼べる**（再帰）。終了条件が無い、または深すぎるとスタックを使い果たす。

```python
def fact(n):
    return 1 if n <= 1 else n * fact(n - 1)

def forever(n):
    return forever(n + 1)

print(fact(5), fact(20))
try:
    forever(0)
except RecursionError as e:
    print(type(e).__name__, issubclass(RecursionError, RuntimeError))
import sys
print(sys.getrecursionlimit())
```

```text
120 2432902008176640000
RecursionError True
1000
```

Python の再帰の深さには上限があり（CPython の既定は 1000。`sys.getrecursionlimit()`）、超えると `RecursionError` になる。深い再帰が要るときは、ループに書き直す。〔補足〕 CPython が末尾呼び出しの最適化をしないことは、この教材では公式ドキュメントで確かめていない（下の「落としやすい点」の表も同じ）。

---

## 7. docstring と注釈

```python
def greet(name: str, times: int = 1) -> str:
    """name に挨拶する。"""
    return ("こんにちは、" + name + "。") * times

print(greet("A"), greet.__annotations__)
print(greet("B", 2))
```

```text
こんにちは、A。 {'name': <class 'str'>, 'times': <class 'int'>, 'return': <class 'str'>}
こんにちは、B。こんにちは、B。
```

引数の `: 型` と戻り値の `-> 型` は**注釈（アノテーション）**で、`__annotations__` に記録されるだけで、**実行時には検査されない**。型ヒントの意味と使い方は第12章。

**版による違い（3.14）**: 注釈の式は、3.13 までは `def` を実行した時点で評価されるが、3.14 からは**遅延評価**される（PEP 649・749）。まだ定義されていない名前を注釈に書いたときの挙動が変わる。

```python until=3.14
try:
    def f(x: Undefined) -> None:
        pass
    print("定義できた")
except NameError as e:
    print("NameError:", e)
```

```text
NameError: name 'Undefined' is not defined
```

```python since=3.14
def f(x: Undefined) -> None:
    pass
print("定義できた")
try:
    f.__annotations__
except NameError as e:
    print("NameError:", e)
```

```text
定義できた
NameError: name 'Undefined' is not defined
```

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| `def f(x, lst=[])` | 既定値は**定義時に1回**評価。リストを使い回す。`None` を既定値にして中で作る |
| 関数の中で外の変数に代入 | ローカルが新しくできる。`global` / `nonlocal` が要る。読むだけなら不要 |
| 代入より前に読む | `UnboundLocalError`。関数のどこかに代入があると、その名前は全体でローカル |
| `print()` と `return` を混同 | `return` が無い関数は `None` を返す。`x = print(1)` の `x` は `None` |
| 引数の再代入が呼び出し側に届く | 届かない（名前の付け替え）。可変オブジェクトの**変更**は届く |
| ループで作った `lambda` が最後の値を返す | クロージャは変数を覚える（遅延束縛）。`i=i` で固定 |
| `map` / `filter` がリスト | **イテレータ**。`list()` で消費する。1回しか使えない |
| `lambda` に文を書く | 式1つだけ。`return` も代入文も不可 |
| `*args` がリスト | **タプル**。`**kwargs` は辞書 |
| `def f(a=1, b)` | 構文エラー。位置で渡す引数では、既定値付きのあとに既定値なしは置けない（`*` より後のキーワード専用は別） |
| `list`・`sum`・`id` を変数名にする | 組み込みを隠す（シャドーイング）。以降その関数が呼べない |
| 位置専用の引数をキーワードで渡す | `TypeError`。`/` より前は位置でしか渡せない |
| 再帰の深さが無制限 | 既定 1000 で `RecursionError`（CPython） |
| 型ヒントで実行時に型エラー | 注釈は検査されない |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| `def` 文・既定値の評価のタイミング・引数の種類 | <https://docs.python.org/3/reference/compound_stmts.html#function-definitions> |
| 呼び出しの文法・`*` と `**` による展開・引数と仮引数の対応 | <https://docs.python.org/3/reference/expressions.html#calls> |
| 位置専用引数 `/`（3.8） | <https://peps.python.org/pep-0570/> |
| キーワード専用引数 | <https://peps.python.org/pep-3102/> |
| 名前の解決・スコープ・`global` `nonlocal`・`UnboundLocalError` | <https://docs.python.org/3/reference/executionmodel.html#naming-and-binding> |
| `nonlocal` の導入 | <https://peps.python.org/pep-3104/> |
| `lambda` の文法 | <https://docs.python.org/3/reference/expressions.html#lambda> |
| `map` `filter` が反復子を返すこと | <https://docs.python.org/3/library/functions.html#map> ・ <https://docs.python.org/3/library/functions.html#filter> |
| 再帰の深さの上限 | <https://docs.python.org/3/library/sys.html#sys.getrecursionlimit> |
| 関数のコーディングスタイル（lambda への代入など） | <https://peps.python.org/pep-0008/> |
| チュートリアル（関数の定義・引数・lambda・docstring・注釈） | <https://docs.python.org/3/tutorial/controlflow.html#defining-functions> ・ <https://docs.python.org/3/tutorial/controlflow.html#more-on-defining-functions> |
| 注釈の遅延評価（3.14） | <https://peps.python.org/pep-0649/> ・ <https://peps.python.org/pep-0749/> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
