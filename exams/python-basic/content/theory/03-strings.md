---
title: 文字列と書式化
order: 3
field: 文字列と書式化
desc: str は不変の Unicode 文字列・添字とスライス・文字と文字コード（ord/chr・bytes・encode/decode）・文字列メソッド（検索・分割・結合・空白除去・is 系）・比較と並べ替え・f 文字列と format() と % 書式
---

# 文字列と書式化

この章を終えると、次のことができる。

- 文字列が**不変**であることの意味と、文字列と `bytes` の違いを説明できる
- 添字・スライス・メソッドを組み合わせて、文字列の加工結果を実行せずに言える
- 文字列の比較と並べ替えが**文字コード（コードポイント）順**であることを踏まえて結果を予測できる
- f 文字列・`format()`・`%` で、桁・寄せ・符号・パーセントなどの書式を指定できる

---

## 1. 文字列の基本

`str` は **Unicode の文字（コードポイント）の並び**で、**不変**（immutable）だ。

```python
s = "Python"
print(len(s), s[0], s[-1], s[1:4], s[:2], s[2:], s[::2], s[::-1])
print(s[10:20] == "", "th" in s, "TH" in s)
try:
    s[10]
except IndexError as e:
    print("IndexError:", e)
try:
    s[0] = "J"
except TypeError as e:
    print("TypeError:", e)
```

```text
6 P n yth Py thon Pto nohtyP
True True False
IndexError: string index out of range
TypeError: 'str' object does not support item assignment
```

- 添字は 0 始まりで、**負の添字は後ろから**（`-1` が最後）。
- **スライス** `s[start:stop:step]` は、`stop` を含まない。範囲を超えても**エラーにならず**、あるぶんだけ返す（`s[10:20]` は空文字列）。ただし、**1つの添字**が範囲外だと `IndexError`。`s[::-1]` は逆順。
- `in` は**部分文字列**かどうかを調べる。大文字と小文字は区別される。
- **不変**なので、一部だけを書き換えることはできない。`"J" + s[1:]` のように新しい文字列を作る。メソッドも、元の文字列を変えずに**新しい文字列を返す**。

```python
s = "hello"
t = s.upper()
print(s, t)
s = "J" + s[1:]
print(s)
print("ab" "cd", "ab" + "cd", "ab" * 3, "-" * 10)
```

```text
hello HELLO
Jello
abcd abcd ababab ----------
```

隣り合った文字列リテラルは、`+` なしでも**連結される**。

引用符の使い分け・エスケープ（`\n` `\t` `\\` `\'`）・三重引用符・raw 文字列は第1章で扱った。

---

## 2. 文字と文字コード

**`str`（文字の列）と `bytes`（バイトの列）は別の型**で、混ぜて使えない。文字を保存・送信するときに `bytes` に変換（**エンコード**）し、読み込むときに文字列に戻す（**デコード**）。

```python
print(ord("A"), ord("あ"), chr(97), chr(0x3042), "\u3042")
print(len("あ"), len("あ".encode("utf-8")), "あ".encode("utf-8"))
b = "Aあ".encode("utf-8")
print(b, len(b), b[0], list(b))
print(b.decode("utf-8"), b"abc".decode("ascii"))
try:
    "あ".encode("ascii")
except UnicodeEncodeError as e:
    print("UnicodeEncodeError")
try:
    b"\xff".decode("utf-8")
except UnicodeDecodeError as e:
    print("UnicodeDecodeError")
print(b"\xff".decode("utf-8", errors="replace"), "あ".encode("ascii", errors="ignore"))
print(b"a" == "a", type(b"a"[0]).__name__)
try:
    b"a" + "a"
except TypeError as e:
    print("TypeError:", e)
```

```text
65 12354 a あ あ
1 3 b'\xe3\x81\x82'
b'A\xe3\x81\x82' 4 65 [65, 227, 129, 130]
Aあ abc
UnicodeEncodeError
UnicodeDecodeError
� b''
False int
TypeError: can't concat str to bytes
```

- `ord(文字)` は文字の**コードポイント**（整数）、`chr(整数)` はその逆。`"\u3042"` のように、コードポイントを直接書くこともできる。
- `len()` は**バイト数ではなく文字数**。日本語1文字は UTF-8 で3バイトになる。
- `bytes` の添字は**整数**（`b[0]` は `65`）で、1文字の `bytes` ではない。
- 変換できないとき `UnicodeEncodeError` / `UnicodeDecodeError` が起きる。`errors="replace"` や `"ignore"` で握りつぶせるが、**情報が失われる**。
- **`str` と `bytes` の `==` は常に `False`**（エラーにならない）。
- `encode()` / `decode()` の既定は UTF-8。ファイルの読み書きでの文字コードの扱いは第10章。

コードポイントの数と「見た目の1文字」は一致するとは限らない。

```python
import unicodedata
a = "\u00e9"
b = "e\u0301"
print(a, b, len(a), len(b), a == b)
print(unicodedata.normalize("NFC", b) == a, len("😀"))
```

```text
é é 1 2 False
True 1
```

「é」を1つのコードポイントで書いた場合と、「e」＋結合文字で書いた場合は、見た目が同じでも `len` と `==` の結果が違う。必要なら `unicodedata.normalize` で正規化してから比べる。

---

## 3. 文字列メソッド

文字列のメソッドはすべて**新しい値を返す**（元は変わらない）。

### 大文字・小文字

```python
s = "hello World"
print(s.lower(), s.upper(), s.capitalize(), s.title(), s.swapcase())
print("they're".title(), "straße".upper(), "STRASSE".casefold() == "straße".casefold())
```

```text
hello world HELLO WORLD Hello world Hello World HELLO wORLD
They'Re STRASSE True
```

- `capitalize()` は先頭だけ大文字にし、**残りを小文字にする**。`title()` は各単語の先頭を大文字にする（アポストロフィの後も別の単語とみなされることがある）。
- 大文字小文字を無視した比較には、`lower()` より強力な `casefold()` を使う。

### 検索

```python
s = "banana"
print(s.find("an"), s.find("an", 2), s.rfind("an"), s.find("x"))
print(s.index("an"), s.count("an"), s.count("a", 2))
print(s.startswith("ba"), s.endswith(("na", "xx")), s.startswith("an", 1))
try:
    s.index("x")
except ValueError as e:
    print("ValueError:", e)
if s.find("b"):
    print("先頭に見つかったのに、ここは実行されない")
```

```text
1 3 3 -1
1 2 2
True True True
ValueError: substring not found
```

- `find` は見つからないと **`-1`** を返す。`index` は `ValueError`。`rfind` / `rindex` は**右から**探す。
- 第2・第3引数で探索範囲（開始・終了）を限定できる。`count` は**重ならない**出現を数える。
- `startswith` / `endswith` は、**タプル**で複数の候補を渡せる。
- **`find` は「見つかった位置」**を返す。先頭（位置 0）で見つかると `0` で偽になる。`if s.find(x):` ではなく `if x in s:` か `!= -1` と書く。

### 分割・結合

```python
print("a b  c".split(), "a b  c".split(" "), "a,b,,c".split(","))
print("a,b,c".split(",", 1), "a,b,c".rsplit(",", 1), "x=1=2".partition("="))
print("l1\nl2\r\nl3".splitlines(), ",".join(["a", "b", "c"]), "".join(["x", "y"]))
try:
    ",".join([1, 2])
except TypeError as e:
    print("TypeError:", e)
print(",".join(str(n) for n in range(4)))
```

```text
['a', 'b', 'c'] ['a', 'b', '', 'c'] ['a', 'b', '', 'c']
['a', 'b,c'] ['a,b', 'c'] ('x', '=', '1=2')
['l1', 'l2', 'l3'] a,b,c xy
TypeError: sequence item 0: expected str instance, int found
0,1,2,3
```

- **引数なしの `split()`** は、連続する空白をまとめて1つの区切りとみなし、前後の空白は無視する。**`split(" ")` は空白1つずつで切る**ので、空文字列の要素が出る。
- `split(区切り, 最大分割回数)`。`rsplit` は右から。`partition` は「前・区切り・後」の3つ組を返す。
- `区切り.join(列)` は、**文字列の列**を区切りでつなぐ。数を混ぜると `TypeError`。**メソッドは区切りの側にある**（リストの側ではない）。

### 空白・文字の除去と置換

```python
s = "  hi \n"
print(repr(s.strip()), repr(s.lstrip()), repr(s.rstrip()))
print("xxhixx".strip("x"), "abcba".strip("ab"), "www.a.com".lstrip("w."))
print("file.txt".removesuffix(".txt"), "test_x".removeprefix("test_"))
print("a-b-c".replace("-", "+"), "a-b-c".replace("-", "+", 1))
print("7".zfill(3), "ab".center(6, "*"), "ab".ljust(5, "."), "ab".rjust(5))
```

```text
'hi' 'hi \n' '  hi'
hi c a.com
file x
a+b+c a+b-c
007 **ab** ab...    ab
```

- `strip` の引数は**文字の集合**で、並びではない。`"abcba".strip("ab")` は `a` か `b` でなくなるまで両端から削るので `"c"`。接頭辞・接尾辞を取り除きたいときは `removeprefix` / `removesuffix`（3.9 で追加）。
- `replace(旧, 新, 回数)`。回数を省くとすべて置換する。
- `zfill` `center` `ljust` `rjust` は、幅をそろえる。

### 文字の種類を調べる is 系メソッド

```python
tests = ["abc", "ABC", "abc123", "123", "", " ", "Hello", "²", "三"]
for t in tests:
    print(repr(t), t.isalpha(), t.isdigit(), t.isalnum(), t.islower(), t.isupper(), t.isspace())
print("1".isdecimal(), "²".isdigit(), "²".isdecimal(), "三".isnumeric(), "Hello World".istitle())
```

```text
'abc' True False True True False False
'ABC' True False True False True False
'abc123' False False True True False False
'123' False True True False False False
'' False False False False False False
' ' False False False False False True
'Hello' True False True False False False
'²' False True True False False False
'三' True False True False False False
True True False True True
```

- `isalpha`（文字）、`isdigit`（数字）、`isalnum`（文字か数字）、`islower`、`isupper`、`isspace` は、**空文字列に対して常に `False`**。
- `islower()` は「**大小の区別がある文字が1つ以上あり、すべて小文字**」なので、`"abc123"` は真、`"123"` は偽。
- `isdigit()` は上付きの `²` なども真にする。`isdecimal()` は10進の数字だけ、`isnumeric()` は漢数字なども含む。`int("²")` は `ValueError` になるので、「`isdigit()` なら `int()` できる」は成り立たない。
- 複数の判定は `and` `or` で組み合わせる（例: `s.isalpha() and s.isupper()`）。

---

## 4. 比較と並べ替え

文字列は、**先頭から1文字ずつ、コードポイントの大小**で比べる（辞書順）。

```python
print("a" < "b", "Z" < "a", "apple" < "apple pie", "10" < "9", "A" < "a")
print(sorted("hello"), sorted(["banana", "Apple", "cherry"]))
print(sorted(["banana", "Apple", "cherry"], key=str.lower))
print(sorted(["b", "a", "C"], reverse=True), "".join(sorted("hello")))
print("abc" == "abc", "abc" != "abd")
```

```text
True True True True True
['e', 'h', 'l', 'l', 'o'] ['Apple', 'banana', 'cherry']
['Apple', 'banana', 'cherry']
['b', 'a', 'C'] ehllo
True True
```

- **英字（ASCII）では大文字が小文字より前**に並ぶ（`"Z" < "a"`）。コードポイント順なので、`"É"`（U+00C9）のようにコードポイントが大きい大文字は `"a"` より後になる。**数字の文字列は数値順にならない**（`"10" < "9"`）。長さの違いは、短いほうが接頭辞なら短いほうが小さい。
- `sorted(文字列)` は、**文字のリスト**を返す（文字列ではない）。文字列にするには `"".join(...)`。
- 大文字小文字を無視して並べるには、`key=str.lower`（第5章で `key` を扱う）。
- 標準の比較は**コードポイント順**で、言語ごとの辞書順（日本語の五十音順など）とは限らない。〔補足〕 ロケールに応じた並べ替えの方法（`locale` モジュールなど）は、この教材では実行して確かめていない。

---

## 5. 書式化

### f 文字列（3.6 で追加）

文字列リテラルの前に `f` を付け、`{式}` の部分に値を埋め込む。式は**実行時に評価される**。

```python
name, n, price = "Alice", 3, 1234.5
print(f"{name} は {n} 個で {n * price} 円")
print(f"{name!r}, {name!s}, {price=}")
print(f"{{波括弧}} {n}")
```

```text
Alice は 3 個で 3703.5 円
'Alice', Alice, price=1234.5
{波括弧} 3
```

- `{式!r}` は `repr()` の結果、`!s` は `str()`。`{式=}`（3.8 で追加）は「`式=値`」の形で出力する（デバッグ向け）。
- 波括弧そのものは `{{` `}}` と重ねて書く。

**書式指定**は `{式:指定}` で、`[[塗り]寄せ][符号][#][0][幅][,または_][.精度][型]` の順に書く。

```python
print(f"[{42:5d}] [{42:<5}] [{42:^5}] [{42:>5}] [{42:05d}] [{'ab':*^6}]")
print(f"{3.14159:.2f} {2.5:.0f} {1234567:,} {1234567.891:,.2f} {0.256:.1%}")
print(f"{255:x} {255:#x} {255:08b} {255:o} {1e6:e} {1234.5:10.1f}|")
print(f"{3:+d} {-3:+d} {3: d} {'abc':>6} {'abc':.2}")
w, p = 8, 3
print(f"[{3.14159:{w}.{p}f}]")
```

```text
[   42] [42   ] [ 42  ] [   42] [00042] [**ab**]
3.14 2 1,234,567 1,234,567.89 25.6%
ff 0xff 11111111 377 1.000000e+06     1234.5|
+3 -3  3    abc ab
[   3.142]
```

- 型の記号: `d`（10進整数）、`f`（固定小数点）、`e`（指数）、`%`（百分率。100 倍して `%` を付ける）、`x` `o` `b`（16・8・2進）、`s`（文字列）。
- **幅**は最小幅（それより長ければ、はみ出す）。数値は**右寄せ**、文字列は**左寄せ**が既定。`<` 左・`^` 中央・`>` 右。`0` を付けると、0 で埋める。`,` は3桁区切り。
- 精度 `.2f` は小数点以下 2 桁（丸めは第1章の通り偶数側）。文字列に `.2` を付けると**先頭 2 文字**で切る。
- 幅や精度も `{w}` `{p}` のように**入れ子で指定**できる。

**版による違い（3.12）**: f 文字列の中の式で、**外側と同じ種類の引用符**を使うことが、3.12 から許される（PEP 701）。3.11 までは構文エラー。

```python until=3.12
src = 'd = {"k": 1}\nprint(f"{d["k"]}")'
try:
    exec(src)
except SyntaxError:
    print("SyntaxError")
d = {"k": 1}
print(f"{d['k']}")
```

```text
SyntaxError
1
```

```python since=3.12
d = {"k": 1}
print(f"{d["k"]}", f"{'/'.join(['a', 'b'])}")
```

```text
1 a/b
```

古い版の互換が必要なら、内側は別の引用符にする。

### str.format()（3.0 以降の方式）

```python
print("{} と {}".format("A", "B"), "{1} {0} {1}".format("x", "y"))
print("{name} は {age} 歳".format(name="Bob", age=30))
print("{:>8.2f}|{:,}".format(3.14159, 1000000))
point = {"x": 1, "y": 2}
print("{p[x]},{p[y]}".format(p=point), "{0.real}".format(3 + 4j))
print("{:{}}".format("ab", 5) + "|", "{{x}}".format())
```

```text
A と B y x y
Bob は 30 歳
    3.14|1,000,000
1,2 3.0
ab   | {x}
```

`{}` に位置・名前・添字を指定できる。書式指定の部分は f 文字列と同じ文法。波括弧そのものを出すときに `{{` `}}` と重ねる点も同じ。テンプレートを**後から**（別の場所で）値と組み合わせたいときは、`format` を使う。

### % 演算子（古い書式）

```python
print("%s は %d 歳, %5.2f, %05d, %x, %%" % ("Carol", 30, 3.14159, 42, 255))
print("%(a)s-%(b)s" % {"a": 1, "b": 2}, "%r" % "x", "%s" % [1, 2])
try:
    print("%s と %s" % "ab")
except TypeError as e:
    print("TypeError:", str(e).startswith("not enough arguments"))
print("%s" % (5,), "%s と %s" % ("a", "b"))
```

```text
Carol は 30 歳,  3.14, 00042, ff, %
1-2 'x' [1, 2]
TypeError: True
5 a と b
```

- `%s`（文字列化）、`%d`（整数）、`%f`（小数）、`%x`（16進）、`%r`、`%%`（% 自身）。値が複数のときは**タプル**、名前付きは辞書を渡す。
- 値が**タプルかもしれない**ときは `% (値,)` と書く。単一の引数をタプルで渡すと、展開されてしまう。
- 引数が足りないときの `TypeError` のメッセージは、3.15 で末尾に `(got 1)` のような個数が付く（3.14 までは付かない）。

```python since=3.15
try:
    "%s と %s" % "ab"
except TypeError as e:
    print(e)
```

```text
not enough arguments for format string (got 1)
```

- 新しいコードは f 文字列を使う。`%` と `format()` は既存のコードを読むために覚える。

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| `s[0] = "J"` で書き換える | `TypeError`。文字列は不変。新しい文字列を作る |
| メソッドが元の文字列を変える | 変えない。**戻り値を使う**（`s.upper()` だけでは何も起きない） |
| `s[10:20]` もエラー | スライスは**エラーにならない**（空）。単一の添字 `s[10]` は `IndexError` |
| `if s.find(x):` | 位置 0 で偽、見つからない `-1` は真。`x in s` を使う |
| `split(" ")` と `split()` が同じ | `split()` は連続空白をまとめ前後を無視。`split(" ")` は空文字列の要素が出る |
| `"abcba".strip("ab")` は接頭辞の除去 | **文字の集合**。接頭辞は `removeprefix` |
| `",".join([1, 2])` | `TypeError`。要素は `str` でなければならない |
| `len("日本語") == 9` | `3`（文字数）。バイト数は `len(s.encode("utf-8"))` |
| `str` と `bytes` を比べる・足す | `==` は常に偽、`+` は `TypeError`。`encode`・`decode` で変換 |
| `"10" < "9"` が数値の比較 | 辞書順なので真。数値は `int` に直してから |
| `"Z" < "a"` は偽 | 真。ASCII の英字は大文字が前（コードポイント順） |
| `isdigit()` なら `int()` できる | `"²".isdigit()` は真だが `int("²")` は失敗 |
| `"".isalpha()` は真 | 空文字列では、`isalpha` などの is 系は偽（`"".isspace()` も偽） |
| `"%s と %s" % "ab"` | `TypeError`。1つだけ渡す値がタプルになりうるなら `% (x,)` |
| `title()` が単語頭だけ大文字にする | アポストロフィの後も大文字になる（`"they're".title()`） |
| 同じ文字に見えるのに `==` が偽 | 結合文字などで、コードポイントが違う。`unicodedata.normalize` |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| 文字列メソッドの一覧と仕様（`find` `split` `strip` `is*` `casefold` など） | <https://docs.python.org/3/library/stdtypes.html#string-methods> |
| テキストシーケンス型 `str`・不変性・スライス | <https://docs.python.org/3/library/stdtypes.html#text-sequence-type-str> |
| `bytes` と `bytearray` | <https://docs.python.org/3/library/stdtypes.html#binary-sequence-types-bytes-bytearray-memoryview> |
| `ord` `chr` `sorted` | <https://docs.python.org/3/library/functions.html> |
| `removeprefix` `removesuffix`（3.9 で追加） | <https://peps.python.org/pep-0616/> |
| f 文字列・書式指定ミニ言語 | <https://docs.python.org/3/reference/lexical_analysis.html#f-strings> ・ <https://docs.python.org/3/library/string.html#formatspec> |
| f 文字列の文法の改定（3.12。同じ引用符・複数行の式） | <https://peps.python.org/pep-0701/> |
| `str.format()` の書式文字列の文法 | <https://docs.python.org/3/library/string.html#formatstrings> |
| `%` による書式化（printf 風） | <https://docs.python.org/3/library/stdtypes.html#printf-style-string-formatting> |
| Unicode の扱いの解説（HOWTO） | <https://docs.python.org/3/howto/unicode.html> |
| `unicodedata` | <https://docs.python.org/3/library/unicodedata.html> |
| チュートリアル（文字列・出力の整形） | <https://docs.python.org/3/tutorial/introduction.html#text> ・ <https://docs.python.org/3/tutorial/inputoutput.html#fancier-output-formatting> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
