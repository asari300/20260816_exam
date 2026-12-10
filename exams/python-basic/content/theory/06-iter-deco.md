---
title: イテレータ・ジェネレータ・デコレータ
order: 6
field: イテレータ・ジェネレータ・デコレータ
desc: 反復可能オブジェクトとイテレータの違い・iter と next と StopIteration・for 文の仕組み・イテレータの使い切り・自作イテレータ・ジェネレータ関数（yield・遅延評価・yield from）・ジェネレータ式・デコレータ（@ 記法・functools.wraps・引数付き・重ねる順序）
---

# イテレータ・ジェネレータ・デコレータ

この章を終えると、次のことができる。

- **反復可能オブジェクト**（iterable）と**イテレータ**（iterator）の違いを説明し、`for` 文の裏で起きていることを書き下せる
- ジェネレータが**使い切り**であることと、**遅延評価**であることの意味を、出力で示せる
- `yield` を使ったジェネレータ関数を書き、その動きを追える
- デコレータが `f = デコレータ(f)` の略記であることを理解し、`functools.wraps` 付きで書ける

---

## 1. 反復可能オブジェクトとイテレータ

- **反復可能オブジェクト**（iterable）: `for` で要素を取り出せるもの。リスト・タプル・文字列・辞書・集合・`range`・ファイルなど。`iter()` に渡すと**イテレータ**が得られる。
- **イテレータ**（iterator）: `next()` で**次の要素を1つずつ**返し、尽きると `StopIteration` を起こすオブジェクト。**自分自身を `iter()` で返す**。

```python
nums = [10, 20, 30]
it = iter(nums)
print(type(it).__name__, next(it), next(it), next(it))
try:
    next(it)
except StopIteration:
    print("StopIteration")
print(next(it, "既定値"))
print(iter(it) is it, iter(nums) is nums, iter(nums) is iter(nums))
```

```text
list_iterator 10 20 30
StopIteration
既定値
True False False
```

- リスト自体はイテレータではない（`next(nums)` は `TypeError`）。`iter(リスト)` のたびに**新しいイテレータ**ができ、それぞれが自分の位置を持つ。
- イテレータは**使い切り**。尽きたあとで `next` しても `StopIteration` のまま、元には戻らない。`next(it, 既定値)` は、尽きたとき例外でなく既定値を返す。

`for 変数 in 反復可能:` は、次の動きを自動で行っている。

```python
def my_for(iterable, body):
    it = iter(iterable)
    while True:
        try:
            item = next(it)
        except StopIteration:
            break
        body(item)

my_for("ab", print)
for x in range(2):
    print(x, end=" ")
print()
```

```text
a
b
0 1 
```

したがって、`for` に渡せるのは反復可能なもの（`iter()` に渡せるもの）だけで、整数などは `TypeError`。リスト・タプル・集合の変換 `list()` `tuple()` `set()` `sum()` `max()` `in` なども、同じ仕組みで反復する。

```python
for bad in (lambda: next([1, 2]), lambda: [x for x in 5]):
    try:
        bad()
    except TypeError as e:
        print("TypeError:", e)
```

```text
TypeError: 'list' object is not an iterator
TypeError: 'int' object is not iterable
```

### 使い切りの落とし穴

```python
nums = [1, 2, 3]
it = iter(nums)
print(list(it), list(it))
sq = map(lambda x: x * x, nums)
print(sum(sq), sum(sq))
for x in nums:
    pass
for x in nums:
    print(x, end=" ")
print()
```

```text
[1, 2, 3] []
14 0
1 2 3 
```

リストは何度でも回せるが、`iter()` で作ったイテレータや、`map` `filter` `zip` `enumerate` ・ジェネレータが返すものは**一度だけ**。2回目は空になる。複数回使うなら、`list()` に変換して保存する。

### 自作のイテレータ

クラスに `__iter__`（自分自身を返す）と `__next__`（次の値を返す。尽きたら `StopIteration` を起こす）を定義すると、イテレータになる。

```python
class Countdown:
    def __init__(self, start):
        self.n = start

    def __iter__(self):
        return self

    def __next__(self):
        if self.n <= 0:
            raise StopIteration
        self.n -= 1
        return self.n + 1

c = Countdown(3)
print(list(c), list(c))
print([x for x in Countdown(2)])

class Bag:
    def __init__(self, *items):
        self.items = items
    def __iter__(self):
        return iter(self.items)

b = Bag(1, 2)
print(list(b), list(b))
```

```text
[3, 2, 1] []
[2, 1]
[1, 2] [1, 2]
```

- `Countdown` は**イテレータ**（自分自身が状態を持つ）なので、1度回すと空になる。
- `Bag` は**反復可能オブジェクト**で、`__iter__` のたびに**新しいイテレータ**を返すから、何度でも回せる。

---

## 2. ジェネレータ

**ジェネレータ関数**は、`return` の代わりに **`yield`** で値を1つずつ返す関数だ。呼び出しても本体は動かず、**ジェネレータ（イテレータの一種）**が返ってくる。`next` されるたびに、前回の `yield` の次から再開し、次の `yield` まで進んで止まる。

```python
def count_up(n):
    print("開始")
    i = 1
    while i <= n:
        yield i
        print("再開", i)
        i += 1
    print("終了")

g = count_up(2)
print(type(g).__name__)
print(next(g))
print(next(g))
try:
    next(g)
except StopIteration:
    print("StopIteration")
```

```text
generator
開始
1
再開 1
2
再開 2
終了
StopIteration
```

- 関数を呼んだ時点では何も出力されない（`開始` は最初の `next` で出る）。**ローカル変数も実行位置も、`yield` の間は保持される**。
- 関数が終わる（`return` または末尾に達する）と `StopIteration` になる。**`return 値`** の値は、`StopIteration` の `value` に入る。
- 一度に1つずつ作るので、**巨大な（または無限の）列を、メモリに全部置かずに**扱える。これが**遅延評価**。

```python
def naturals():
    n = 0
    while True:
        yield n
        n += 1

from itertools import islice
print(list(islice(naturals(), 5)))

def evens(limit):
    for n in naturals():
        if n >= limit:
            return
        if n % 2 == 0:
            yield n

print(list(evens(8)), sum(evens(8)))
g = evens(4)
print(list(g), list(g))
```

```text
[0, 1, 2, 3, 4]
[0, 2, 4, 6] 12
[0, 2] []
```

- 無限ジェネレータは、`islice` などで切り出して使う（`list(naturals())` は終わらない）。
- ジェネレータも**使い切り**。2回目の `list(g)` は空リスト。もう一度必要なら、ジェネレータ関数を**呼び直して**新しいジェネレータを作る。

ジェネレータの本体は、取り出すまで**実行されない**ので、中の例外も取り出したときに初めて起きる。

```python
def risky():
    print("本体が動いた")
    raise ValueError("後で起きる")
    yield 1

g = risky()
print("作っただけ")
try:
    next(g)
except ValueError as e:
    print("ValueError:", e)
```

```text
作っただけ
本体が動いた
ValueError: 後で起きる
```

**ジェネレータ式**は、内包表記（第4章）の `[ ]` を `( )`（丸括弧）に替えたもの。要素を遅延して作る。

```python
squares = (x * x for x in range(1, 4))
print(next(squares), list(squares), list(squares))
print(sum(x * x for x in range(1000)))
lst = [x * x for x in range(1000)]
gen = (x * x for x in range(1000))
import sys
print(sys.getsizeof(gen) < sys.getsizeof(lst))
```

```text
1 [4, 9] []
332833500
True
```

ジェネレータ式で**作った時点で評価される**のは、いちばん左の `for` の反復可能オブジェクトだけ。ほかの式（要素の式・`if` の条件）は、取り出すたびに評価される。

```python
n = 2
g = (x * n for x in range(3))
n = 10
print(list(g))
try:
    (x for x in undefined_name)
except NameError:
    print("作った時点で NameError")
```

```text
[0, 10, 20]
作った時点で NameError
```

### yield from と return

`yield from 反復可能` は、別の反復可能オブジェクトの要素を**そのまま順に返す**。

```python
def chain(*its):
    for it in its:
        yield from it

def with_result():
    yield 1
    return "完了"

print(list(chain([1, 2], "ab", range(2))))
g = with_result()
print(next(g))
try:
    next(g)
except StopIteration as e:
    print("value =", e.value)

def sub():
    yield "a"
    return "sub の結果"

def outer():
    r = yield from sub()
    yield r

print(list(outer()))
```

```text
[1, 2, 'a', 'b', 0, 1]
1
value = 完了
['a', 'sub の結果']
```

`r = yield from sub()` は、サブジェネレータの `return` の値を受け取る。

### ジェネレータの中の `StopIteration`

```python
def bad():
    yield 1
    raise StopIteration

g = bad()
next(g)
try:
    next(g)
except RuntimeError as e:
    print("RuntimeError:", e)
```

```text
RuntimeError: generator raised StopIteration
```

ジェネレータの中で `StopIteration` を起こすと、自動で `RuntimeError` に変わる（3.7 以降。PEP 479）。ジェネレータを終わらせるには、`return` を使う。

### send（参考）

`g.send(値)` は、止まっている `yield` 式に値を渡して再開する（`x = yield` と書く）。最初に呼ぶ前に `next(g)`（または `send(None)`）が必要。この教材では詳しく扱わない。

```python
def acc():
    total = 0
    while True:
        x = yield total
        total += x

g = acc()
next(g)
print(g.send(5), g.send(10))
g.close()
```

```text
5 15
```

---

## 3. デコレータ

**デコレータ**は、**関数を受け取って、関数を返す関数**で、元の関数に機能を足す。関数定義の前に `@名前` を書く。

```python
def shout(func):
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        return result.upper()
    return wrapper

@shout
def greet(name):
    """挨拶する。"""
    return "hello, " + name

def greet2(name):
    return "hello, " + name
greet2 = shout(greet2)

print(greet("bob"), greet2("bob"))
print(greet.__name__, greet.__doc__)
```

```text
HELLO, BOB HELLO, BOB
wrapper None
```

- `@shout` を付けて `def greet` と書くのは、`greet = shout(greet)` と書くのと**同じ**。`greet` という名前は、返ってきた `wrapper` に結びつく。
- `wrapper(*args, **kwargs)` で、**どんな引数でも**受けて元の関数に渡せば、デコレータが引数の形に依存しない。
- 上の出力のとおり、**名前と docstring が `wrapper` のものになってしまう**。直すのが `functools.wraps`。

```python
import functools

def logged(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print("呼び出し:", func.__name__, args, kwargs)
        return func(*args, **kwargs)
    return wrapper

@logged
def add(a, b=0):
    """足し算。"""
    return a + b

print(add(1, b=2), add.__name__, add.__doc__, add.__wrapped__(3, 4))
```

```text
呼び出し: add (1,) {'b': 2}
3 add 足し算。 7
```

`@functools.wraps(func)` をラッパーに付けると、元の関数の `__name__` `__doc__` などが引き継がれ、`__wrapped__` に元の関数が残る。**デコレータを書くときはいつも付ける**。

### 引数付きのデコレータ

`@repeat(3)` のように引数を取るデコレータは、**デコレータを返す関数**（デコレータ工場）として書く。つまり関数が3重になる。

```python
import functools

def repeat(times):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return [func(*args, **kwargs) for _ in range(times)]
        return wrapper
    return decorator

@repeat(3)
def hello(name):
    return "hi " + name

print(hello("x"))
```

```text
['hi x', 'hi x', 'hi x']
```

`@repeat(3)` は、まず `repeat(3)` を評価してデコレータを得て、それを `hello` に適用する（`hello = repeat(3)(hello)`）。

### 複数のデコレータを重ねる

```python
def tag(name):
    def deco(func):
        def wrapper():
            return f"<{name}>" + func() + f"</{name}>"
        return wrapper
    return deco

@tag("b")
@tag("i")
def text():
    return "文"

print(text())
```

```text
<b><i>文</i></b>
```

**下のデコレータから先に適用**される（`text = tag("b")(tag("i")(text))`）。上のものが外側になる。出力は外側の `b` が最も外。

### 状態を持つデコレータと、標準のデコレータ

```python
import functools

def count_calls(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        wrapper.calls += 1
        return func(*args, **kwargs)
    wrapper.calls = 0
    return wrapper

@count_calls
def f():
    pass

f(); f(); f()
print(f.calls)

@functools.lru_cache(maxsize=None)
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(30), fib.cache_info().hits > 0)
```

```text
3
832040 True
```

標準ライブラリにも、`functools.lru_cache`（結果のキャッシュ）、`functools.cache`（3.9 で追加。上限なし）、クラスの中で使う `@staticmethod` `@classmethod` `@property`（第9章）などのデコレータがある。クラスにも、クラスを受け取って返すデコレータを付けられる（`@dataclass` など。第9章）。

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| リストはイテレータ | 反復可能だが、イテレータではない（`next(リスト)` は `TypeError`）。`iter()` で作る |
| ジェネレータを2回使う | **1回で空**。`list()` に保存するか、関数を呼び直す |
| `map` / `filter` / `zip` を保存して何度も使う | イテレータなので1回だけ（`sum(sq)` の2回目は 0） |
| ジェネレータ関数を呼ぶと本体が動く | 動かない。最初の `next` で動き出す |
| 例外がすぐ出ると思う | ジェネレータ内の例外は、**取り出したときに**出る（遅延評価） |
| `return 値` がジェネレータの要素になる | 要素ではない。`StopIteration.value`（`yield from` の結果） |
| ジェネレータ内で `raise StopIteration` | `RuntimeError` に変わる（3.7 以降）。終わるなら `return` |
| デコレータの後で `__name__` が変わる | `functools.wraps` を忘れている |
| `@deco(3)` と `@deco` は同じ形 | 引数付きは「デコレータを返す関数」の**3重の入れ子** |
| 重ねたデコレータは上から適用 | **下から**適用。上のものが外側 |
| イテレータの `__iter__` が新しいものを返す | イテレータは**自分自身**を返す（使い切り）。反復可能オブジェクトは新しいイテレータを返す |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| イテレータ型・ジェネレータ型・`iter` と `next` の約束 | <https://docs.python.org/3/library/stdtypes.html#iterator-types> |
| `iter()` `next()`（既定値の扱い） | <https://docs.python.org/3/library/functions.html#iter> ・ <https://docs.python.org/3/library/functions.html#next> |
| `yield` 式・ジェネレータ関数・`yield from`・`send` `close` | <https://docs.python.org/3/reference/expressions.html#yield-expressions> |
| ジェネレータ内の `StopIteration` が `RuntimeError` になる（3.7） | <https://peps.python.org/pep-0479/> |
| ジェネレータ式 | <https://docs.python.org/3/reference/expressions.html#generator-expressions> |
| デコレータの文法（`@` は関数定義の略記） | <https://docs.python.org/3/reference/compound_stmts.html#function-definitions> |
| `functools.wraps` `lru_cache` `cache` | <https://docs.python.org/3/library/functools.html> |
| `itertools.islice` | <https://docs.python.org/3/library/itertools.html#itertools.islice> |
| チュートリアル（反復子・ジェネレータ・ジェネレータ式） | <https://docs.python.org/3/tutorial/classes.html#iterators> ・ <https://docs.python.org/3/tutorial/classes.html#generators> |
| 用語集（iterable・iterator・generator・decorator） | <https://docs.python.org/3/glossary.html#term-iterable> ・ <https://docs.python.org/3/glossary.html#term-iterator> ・ <https://docs.python.org/3/glossary.html#term-decorator> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
