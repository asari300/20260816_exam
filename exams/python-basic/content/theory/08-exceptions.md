---
title: 例外
order: 8
field: 例外
desc: 例外の考え方と主な組み込み例外・try と except（複数・タプル・as・順序）・else と finally の流れ・例外の階層と args・raise と再送出と連鎖・例外の伝播・独自の例外クラス・例外グループと add_note（3.11）・assert
---

# 例外

この章を終えると、次のことができる。

- 構文エラー・実行時エラー（例外）・論理エラーを区別し、典型的な操作と例外の組み合わせを言える
- `try` / `except` / `else` / `finally` の実行の流れを、例外が起きた場合・起きなかった場合の両方でトレースできる
- 例外の**階層**を理解して、`except` の並び順と、捕まえる範囲を決められる
- `raise` で例外を送出・再送出し、独自の例外クラスを定義できる

---

## 1. 例外とは

プログラムの途中で処理を続けられない事態が起きると、Python は**例外**（exception）を送出（raise）して、通常の流れを中断する。どこにも捕まえる処理がなければ、プログラムは **トレースバック**（どこで何が起きたかの記録）を出して終了する。

| エラーの種類 | 起きるとき | 例 |
| --- | --- | --- |
| **構文エラー**（`SyntaxError`） | **実行前**に、文法が間違っているとき | `if x = 1:` 、インデントの誤り |
| **実行時エラー**（例外） | 実行中に、操作が成り立たないとき | `1 / 0`、`int("a")`、存在しないキー |
| **論理エラー** | エラーは出ないが、**結果が意図と違う** | `<` と `<=` の取り違え、計算式の誤り |

構文エラーは、そのファイルが**動き出す前**に見つかる。例外は、**その行に到達したとき**に初めて起きる。論理エラーは、プログラムが検出できないので、テスト（第12章）とデバッグで見つける。

### よく出る組み込み例外

```python
cases = {
    "ValueError": lambda: int("abc"),
    "TypeError": lambda: "1" + 1,
    "ZeroDivisionError": lambda: 1 / 0,
    "IndexError": lambda: [1, 2][5],
    "KeyError": lambda: {"a": 1}["b"],
    "NameError": lambda: undefined_name,
    "AttributeError": lambda: "abc".no_such,
    "FileNotFoundError": lambda: open("/no/such/file"),
    "ModuleNotFoundError": lambda: __import__("no_such_module"),
    "StopIteration": lambda: next(iter([])),
    "AssertionError": lambda: exec("assert 1 == 2"),
    "RecursionError": lambda: (lambda f: f(f))(lambda f: f(f)),
}
for expected, fn in cases.items():
    try:
        fn()
    except Exception as e:
        print(f"{expected:20}", type(e).__name__ == expected)
```

```text
ValueError           True
TypeError            True
ZeroDivisionError    True
IndexError           True
KeyError             True
NameError            True
AttributeError       True
FileNotFoundError    True
ModuleNotFoundError  True
StopIteration        True
AssertionError       True
RecursionError       True
```

| 例外 | 起きる典型的な操作 |
| --- | --- |
| `ValueError` | 型は正しいが**値**が不適切（`int("abc")`、`math.sqrt(-1)`） |
| `TypeError` | **型**が不適切（`"1" + 1`、`len(5)`、引数の数の違い） |
| `ZeroDivisionError` | 0 で割る（`/` `//` `%`） |
| `IndexError` | 範囲外の**添字**（リスト・タプル・文字列） |
| `KeyError` | 辞書に**無いキー** |
| `NameError` | 定義されていない名前 |
| `AttributeError` | 無い属性・メソッド（`"abc".no_such`） |
| `FileNotFoundError` | 存在しないファイルを開く（第10章） |
| `ModuleNotFoundError` | 存在しないモジュールを `import`（`ImportError` の子） |
| `StopIteration` | 尽きたイテレータに `next`（第6章） |

---

## 2. try と except

```python
def to_int(text):
    try:
        return int(text)
    except ValueError:
        return None

print(to_int("42"), to_int("x"))

for value in ("10", "0", "abc", None):
    try:
        print(100 // int(value))
    except ZeroDivisionError:
        print("0 では割れない")
    except (ValueError, TypeError) as e:
        print("変換できない:", type(e).__name__)
```

```text
42 None
10
0 では割れない
変換できない: ValueError
変換できない: TypeError
```

- `try:` のブロックで例外が起きると、その場で中断し、**型が合う最初の `except`** に移る。合わなければ、さらに外へ伝わる。例外が起きなければ、`except` は読み飛ばされる。
- **1つの `except` に複数の型をタプルで書ける**（`except (ValueError, TypeError):`）。
- **`as 名前`** で、例外オブジェクトを変数に受け取れる。この変数は **`except` ブロックの終わりで削除される**（ブロックの外では使えない）。
- **具体的な型だけを捕まえる**。何でも握りつぶす `except:`（型なし）は、`KeyboardInterrupt`（Ctrl-C）や `SystemExit` まで捕まえてしまうので避ける。広く捕まえるなら `except Exception:`。

```python
try:
    1 / 0
except ZeroDivisionError as e:
    err = e
    print("中:", e)
try:
    print(e)
except NameError as ne:
    print("NameError:", ne)
print(err.args)
```

```text
中: division by zero
NameError: name 'e' is not defined
('division by zero',)
```

**`except` の並びは、上から順に調べて最初に合ったものだけが実行される**。親クラスの例外を先に書くと、子クラスの `except` には**決して到達しない**。具体的なもの（子）を先、一般的なもの（親）を後に書く。

```python
def classify(exc):
    try:
        raise exc
    except Exception:
        return "Exception（広い）"
    except ValueError:
        return "ValueError（届かない）"

print(classify(ValueError("x")))

def classify2(exc):
    try:
        raise exc
    except ValueError:
        return "ValueError（狭い）"
    except Exception:
        return "Exception（広い）"

print(classify2(ValueError("x")), classify2(KeyError("k")))
```

```text
Exception（広い）
ValueError（狭い） Exception（広い）
```

### よくある誤り: `except A or B`

```python
try:
    int("x")
except ValueError or TypeError:
    print("ValueError は捕まる")
try:
    len(5)
except ValueError or TypeError:
    print("ここには来ない")
except Exception as e:
    print("TypeError は捕まらない:", type(e).__name__)
```

```text
ValueError は捕まる
TypeError は捕まらない: TypeError
```

`ValueError or TypeError` は、式として `ValueError`（真）に評価されるので、`ValueError` だけを指す。複数なら**タプル** `(ValueError, TypeError)`。

**版による違い（3.14）**: 3.14 から、`as` を使わなければ、タプルの括弧なしで `except ValueError, TypeError:` と書ける（PEP 758）。3.13 までは構文エラー。互換のため、括弧付きで書くのが無難。

```python until=3.14
try:
    compile("try:\n    pass\nexcept ValueError, TypeError:\n    pass", "t", "exec")
    print("ok")
except SyntaxError:
    print("SyntaxError")
```

```text
SyntaxError
```

```python since=3.14
try:
    compile("try:\n    pass\nexcept ValueError, TypeError:\n    pass", "t", "exec")
    print("ok")
except SyntaxError:
    print("SyntaxError")
```

```text
ok
```

---

## 3. else と finally

```python
def run(x):
    print("開始", x)
    try:
        r = 10 / x
    except ZeroDivisionError:
        print("except")
        return "失敗"
    else:
        print("else")
        return r
    finally:
        print("finally")

print(run(2))
print(run(0))
```

```text
開始 2
else
finally
5.0
開始 0
except
finally
失敗
```

| ブロック | 実行されるとき |
| --- | --- |
| `try` | 常に最初に実行（途中で例外が起きれば中断） |
| `except` | `try` で**合う型の例外が起きたとき** |
| **`else`** | `try` が**例外なく最後まで進んだとき**（`except` の後に書く） |
| **`finally`** | **例外の有無にかかわらず、最後に**（`return` や `break` で抜けるときも。`sys.exit()` でも実行される。`os._exit()` でプロセスを即座に終わらせたときと、強制終了では実行されない） |

- `else` は「例外が起きなかったときだけ実行したい処理」を置く場所。`else` の中で起きた例外は、同じ `try` の `except` では**捕まらない**。
- `finally` は、ファイルを閉じるなどの**後片付け**に使う。例外が捕まらなくても、実行されてから例外が上へ伝わる。

```python
def f():
    try:
        return "try"
    finally:
        print("finally は return の前に実行される")

print(f())

for i in range(3):
    try:
        if i == 1:
            continue
        print("処理", i)
    finally:
        print("後片付け", i)
```

```text
finally は return の前に実行される
try
処理 0
後片付け 0
後片付け 1
処理 2
後片付け 2
```

```python until=3.14
def g():
    try:
        raise ValueError("握りつぶされる")
    finally:
        return "finally の return"

print(g())
```

```text
finally の return
```

```python since=3.14
def g():
    try:
        raise ValueError("握りつぶされる")
    finally:
        return "finally の return"

print(g())
```

```text
main.py:5: SyntaxWarning: 'return' in a 'finally' block
  return "finally の return"
finally の return
```

**`finally` の中の `return` は、送出中の例外を握りつぶし**、`try` の `return` の値も上書きする。`finally` では `return` を書かない。**3.14 から**、`finally` の中の `return`（と `break` `continue` で `finally` を抜けること）は、コンパイル時に `SyntaxWarning` が出る（PEP 765）。上の2つ目の出力の先頭行がその警告。

### 実行の流れ（トレース）

| 状況 | 実行される順序 |
| --- | --- |
| 例外なし | `try` → `else` → `finally` |
| 例外が起き、`except` で捕まる | `try`（途中まで）→ `except` → `finally` |
| 例外が起きたが、どの `except` にも合わない | `try`（途中まで）→ `finally` → 例外が外へ伝わる |
| `except` の中で別の例外が起きる | `finally` を実行したのち、その例外が外へ |

---

## 4. 例外の階層

組み込み例外はすべて**クラス**で、継承の木になっている。親クラスの `except` は、**子クラスの例外も捕まえる**。

```python
print(ZeroDivisionError.__mro__)
print(KeyError.__mro__[1].__name__, FileNotFoundError.__mro__[1].__name__)
for cls in (ZeroDivisionError, KeyError, IndexError, FileNotFoundError, KeyboardInterrupt, SystemExit, StopIteration):
    print(cls.__name__.ljust(18), issubclass(cls, Exception), issubclass(cls, BaseException))
print(issubclass(KeyError, LookupError), issubclass(IndexError, LookupError), issubclass(ZeroDivisionError, ArithmeticError))
try:
    [][0]
except LookupError as e:
    print("LookupError で IndexError も捕まる:", type(e).__name__)
```

```text
(<class 'ZeroDivisionError'>, <class 'ArithmeticError'>, <class 'Exception'>, <class 'BaseException'>, <class 'object'>)
LookupError OSError
ZeroDivisionError  True True
KeyError           True True
IndexError         True True
FileNotFoundError  True True
KeyboardInterrupt  False True
SystemExit         False True
StopIteration      True True
True True True
LookupError で IndexError も捕まる: IndexError
```

主な階層（抜粋）:

```text
BaseException
 ├─ KeyboardInterrupt, SystemExit, GeneratorExit
 └─ Exception
     ├─ ArithmeticError ─ ZeroDivisionError, OverflowError
     ├─ LookupError ─ IndexError, KeyError
     ├─ OSError ─ FileNotFoundError, PermissionError, ...
     ├─ ValueError ─ UnicodeError ─ UnicodeDecodeError, UnicodeEncodeError
     ├─ TypeError, AttributeError
     ├─ NameError ─ UnboundLocalError
     ├─ RuntimeError ─ RecursionError
     └─ StopIteration, AssertionError, ImportError ─ ModuleNotFoundError, ...
```

- **`BaseException`** が頂点。Ctrl-C（`KeyboardInterrupt`）、`sys.exit()`（`SystemExit`）は **`Exception` の子ではない**。だから `except Exception:` では捕まらず、プログラムを止められる。
- 自分で例外クラスを作るときは、ふつう **`Exception`** を継承する（後述）。

### 例外オブジェクトの中身

```python
try:
    int("12x")
except ValueError as e:
    print(e.args, str(e), repr(e))
try:
    {"a": 1}["zz"]
except KeyError as e:
    print(e.args, str(e), e.args[0])
try:
    open("/no/such/file")
except OSError as e:
    print(type(e).__name__, e.errno, e.strerror, e.filename)
e = ValueError("a", 2, [3])
print(e.args, e.__traceback__)
```

```text
("invalid literal for int() with base 10: '12x'",) invalid literal for int() with base 10: '12x' ValueError("invalid literal for int() with base 10: '12x'")
('zz',) 'zz' zz
FileNotFoundError 2 No such file or directory /no/such/file
('a', 2, [3]) None
```

- **`args`** は、例外を作ったときの引数のタプル。`str(e)` は、引数が1つならその文字列。**`KeyError` の `str` は、キーに引用符が付く**。`OSError` 系には `errno` `strerror` `filename` もある（値や文言は OS によって違う。上は Linux）。
- 送出前の例外オブジェクトには、まだトレースバック（`__traceback__`）が無い（`None`）。

---

## 5. raise: 例外を送出する

```python
def set_age(age):
    if not isinstance(age, int):
        raise TypeError("age は整数")
    if age < 0:
        raise ValueError(f"age は 0 以上: {age}")
    return age

for a in (5, -1, "x"):
    try:
        print(set_age(a))
    except (TypeError, ValueError) as e:
        print(type(e).__name__, e)

try:
    raise ValueError
except ValueError as e:
    print(repr(e), e.args)
```

```text
5
ValueError age は 0 以上: -1
TypeError age は整数
ValueError() ()
```

`raise 例外クラス` と `raise 例外クラス("メッセージ")` が使える。クラスだけを渡すと、引数なしのインスタンスが作られる。

### 再送出（bare `raise`）

`except` の中の **引数なしの `raise`** は、いま処理中の例外を**そのまま再送出**する。ログを残すなど、一部の処理をしてから、上に任せたいときに使う。

```python
def process():
    try:
        {}["k"]
    except KeyError:
        print("ログ: キーが無い")
        raise

try:
    process()
except KeyError as e:
    print("呼び出し側で捕まえた:", repr(e))
```

```text
ログ: キーが無い
呼び出し側で捕まえた: KeyError('k')
```

### 例外の伝播

捕まえられなかった例外は、**呼び出した側へ次々と伝わっていく**。途中の `finally` は実行される。

```python
def level3():
    print("3 開始")
    try:
        return 1 / 0
    finally:
        print("3 finally")

def level2():
    print("2 開始")
    level3()
    print("2 終了（ここには来ない）")

def level1():
    try:
        level2()
    except ZeroDivisionError:
        print("1 で捕まえた")
    print("1 終了")

level1()
```

```text
2 開始
3 開始
3 finally
1 で捕まえた
1 終了
```

### 連鎖: `raise ... from`

```python
def load(text):
    try:
        return int(text)
    except ValueError as e:
        raise RuntimeError("設定が読めない") from e

try:
    load("x")
except RuntimeError as e:
    print(repr(e), "| cause:", repr(e.__cause__), "| suppress:", e.__suppress_context__)

try:
    try:
        1 / 0
    except ZeroDivisionError:
        raise KeyError("後から")
except KeyError as e:
    print("context:", repr(e.__context__), "cause:", e.__cause__)

try:
    try:
        1 / 0
    except ZeroDivisionError:
        raise KeyError("元を隠す") from None
except KeyError as e:
    print("context:", repr(e.__context__), "suppress:", e.__suppress_context__)
```

```text
RuntimeError('設定が読めない') | cause: ValueError("invalid literal for int() with base 10: 'x'") | suppress: True
context: ZeroDivisionError('division by zero') cause: None
context: ZeroDivisionError('division by zero') suppress: True
```

- **`raise 新 from 元`**: 元の例外を**原因**（`__cause__`）として明示する。トレースバックに「上の例外が直接の原因で」と出る。
- `except` の中で別の例外を `raise` すると、元の例外が自動で `__context__` に残る（「処理中に別の例外が起きた」と出る）。
- **`from None`**: 元の例外の表示を抑える。

---

## 6. 独自の例外クラス

アプリ固有の異常を表すために、**`Exception` のサブクラス**を定義する。名前は `...Error` で終えるのが慣習。

```python
class AppError(Exception):
    """このアプリの例外の基底。"""

class ValidationError(AppError):
    def __init__(self, field, message):
        super().__init__(f"{field}: {message}")
        self.field = field
        self.message = message

class NotFound(AppError):
    pass

def check(data):
    if "name" not in data:
        raise ValidationError("name", "必須です")
    if data["name"] == "":
        raise NotFound("空の名前")

for d in ({}, {"name": ""}, {"name": "A"}):
    try:
        check(d)
        print("OK")
    except ValidationError as e:
        print("検証エラー:", e, "| field =", e.field, "| args =", e.args)
    except AppError as e:
        print("アプリのエラー:", type(e).__name__, e)

print(ValidationError.__mro__[1].__name__, issubclass(NotFound, AppError), issubclass(NotFound, Exception))
```

```text
検証エラー: name: 必須です | field = name | args = ('name: 必須です',)
アプリのエラー: NotFound 空の名前
OK
AppError True True
```

- 基底の例外（`AppError`）を1つ作り、個別の例外をその子にすると、**呼び出し側が `except AppError:` で一括して捕まえられる**。
- 詳しい情報を持たせたいときは、`__init__` で `super().__init__(...)` を呼んでメッセージを渡し、追加の属性を保存する。`__init__` で `super().__init__` を呼ばなければ、`args` には例外を作るときに渡した引数がそのまま入る。`super().__init__(...)` を呼ぶと、`args` はそこで渡した値に置き換わる（引数なしなら空になる）。`str(e)` に出したい文を自分で組み立てるときは、`super().__init__(文)` で渡す。

```python
class E1(Exception):
    def __init__(self, field):
        self.field = field

class E2(Exception):
    def __init__(self, field):
        super().__init__(f"bad {field}")

class E3(Exception):
    def __init__(self, field):
        super().__init__()

print(E1("x").args, E2("x").args, E3("x").args)
```

```text
('x',) ('bad x',) ()
```
- 例外クラスの定義を `pass` だけで済ませても、十分に役に立つ。

---

## 7. 例外グループと `add_note`（3.11 から）

**3.11** で、複数の関係ない例外をまとめて送出する **`ExceptionGroup`** と、それを選んで捕まえる **`except*`** が加わった。また、例外に補足の説明文を付ける **`add_note()`** も 3.11 で追加された。

```python until=3.11
for name in ("ExceptionGroup", "BaseExceptionGroup"):
    print(name, name in dir(__builtins__))
print(hasattr(ValueError("x"), "add_note"))
```

```text
ExceptionGroup False
BaseExceptionGroup False
False
```

```python since=3.11
try:
    raise ExceptionGroup("まとめ", [ValueError("v"), TypeError("t"), KeyError("k")])
except* ValueError as eg:
    print("ValueError 側:", [repr(x) for x in eg.exceptions])
except* (TypeError, KeyError) as eg:
    print("残り:", sorted(type(x).__name__ for x in eg.exceptions))

e = ValueError("元のメッセージ")
e.add_note("補足1")
e.add_note("補足2")
print(e.__notes__)
```

```text
ValueError 側: ["ValueError('v')"]
残り: ['KeyError', 'TypeError']
['補足1', '補足2']
```

3.10 では `ExceptionGroup` も `add_note` も存在しない（上の出力）。`except*` は、グループの中から**該当する例外だけを取り出して**それぞれの節で処理する。主に並行処理（`asyncio` のタスクグループ）で使う。

---

## 8. assert

`assert 条件, メッセージ` は、条件が偽のとき `AssertionError` を送出する。**プログラムの内部の前提を確かめる**（ユーザー入力の検査には使わない）。

```python
def average(xs):
    assert len(xs) > 0, "空のリストは不可"
    return sum(xs) / len(xs)

print(average([1, 2, 3]))
try:
    average([])
except AssertionError as e:
    print("AssertionError:", e)
```

```text
2.0
AssertionError: 空のリストは不可
```

`assert` の条件とメッセージを**まとめて括弧で囲んで**タプルにすると、空でないタプルは真なので、**条件が何であっても通ってしまう**（コンパイル時に `SyntaxWarning` が出るが、警告なので実行は続く。警告をエラーにする `python -W error` で実行すると `SyntaxError` で止まる）。`assert 条件, "メッセージ"` と、カンマを括弧の外に書く。

```python
import warnings
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    exec("assert (1 == 2, 'メッセージ')")
print("通った", len(w), w[0].category.__name__)
```

```text
通った 1 SyntaxWarning
```

`python -O`（最適化）で実行すると、`assert` 文は**削除される**。だから、必ず必要な検査には `if` と `raise` を使う（第12章）。

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| `except:`（型なし）で何でも捕まえる | `KeyboardInterrupt` や `SystemExit` まで捕まえる。`except Exception:` を最低限に、できれば具体的な型を |
| `except Exception: pass` | エラーを**握りつぶす**。ログに残すか再送出する |
| 親を先に `except` する | 子の `except` に到達しない。具体的なものを先に書く |
| `except A or B:` | `A` だけ。複数は `(A, B)` のタプル |
| `as e` の `e` を後で使う | `except` ブロックを出ると**削除される**。必要なら別の変数に入れる |
| `finally` の中で `return` | 例外を握りつぶし、`try` の戻り値も上書きする |
| `else` に書いた処理の例外 | 同じ `try` の `except` では**捕まらない** |
| `KeyError` の表示を見て原因を判断 | `str(KeyError("a"))` は `'a'`（引用符付き）。`args[0]` で中身 |
| `raise` と `raise e` | 引数なしの `raise` は処理中の例外を再送出。`from` で原因を示す |
| `except` の中で別の例外を出して元が消える | `__context__` に残る。意図して示すなら `from 元`、隠すなら `from None` |
| `assert` で入力検査 | `-O` で消える。検査には `if` + `raise` |
| 独自例外で `super().__init__()` を呼ばないと `args` が空になる | 空にならない。渡した引数が `args` に入る（引数なしで `super().__init__()` を呼ぶと空になる）。表示する文を自分で作るときは `super().__init__(文)` |
| `StopIteration` と `RuntimeError` | ジェネレータ内で `StopIteration` を出すと `RuntimeError` に変わる（第6章） |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| 組み込み例外の一覧と階層・`args`・`__cause__` `__context__` | <https://docs.python.org/3/library/exceptions.html> |
| `try` 文（`except` の順序・`else` `finally`・`finally` 内の `return`） | <https://docs.python.org/3/reference/compound_stmts.html#the-try-statement> |
| `raise` 文（再送出・`from`・連鎖） | <https://docs.python.org/3/reference/simple_stmts.html#the-raise-statement> |
| `assert` 文と `-O` | <https://docs.python.org/3/reference/simple_stmts.html#the-assert-statement> |
| 警告をエラーにする `-W error`（SyntaxWarning が SyntaxError になる） | <https://docs.python.org/3/using/cmdline.html#cmdoption-W> |
| `finally` の中の `return` への警告（3.14） | <https://peps.python.org/pep-0765/> |
| 例外グループ・`except*`・`add_note`（3.11） | <https://peps.python.org/pep-0654/> ・ <https://peps.python.org/pep-0678/> |
| `except` の括弧を省ける（3.14） | <https://peps.python.org/pep-0758/> |
| チュートリアル（エラーと例外） | <https://docs.python.org/3/tutorial/errors.html> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
