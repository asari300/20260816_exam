---
title: 標準ライブラリめぐり
order: 11
field: 標準ライブラリめぐり
desc: math（ceil・floor・trunc・sqrt）と random（seed・choice・sample）・sys と os と shutil と subprocess と argparse・正規表現 re・datetime・collections・itertools・functools・decimal と fractions と statistics・enum・テンプレートと整形・zlib と struct と threading
---

# 標準ライブラリめぐり

Python は **「電池付属」**（batteries included）と言われ、標準ライブラリだけで多くの仕事ができる。この章では、よく使うモジュールを**道具の見取り図**として一通り見る。各モジュールの全機能は、公式ドキュメントで調べる。

この章を終えると、次のことができる。

- `math` の丸め系の関数（`floor` `ceil` `trunc`）と、`random` の乱数・`seed` による再現を使い分けられる
- 正規表現・日付・コレクション・反復の道具から、目的に合うものを選べる
- 浮動小数点の誤差を避けたいとき `decimal` `fractions` を使える

---

## 1. math と random

```python
import math
print(math.sqrt(16), math.sqrt(2), math.pi, math.e)
print(math.floor(2.7), math.floor(-2.7), math.ceil(2.1), math.ceil(-2.1), math.trunc(2.7), math.trunc(-2.7))
print(int(-2.7), round(-2.7), round(2.5), math.isclose(0.1 + 0.2, 0.3))
print(math.gcd(12, 18), math.factorial(5), math.hypot(3, 4), math.inf > 10 ** 100, math.isnan(math.nan), math.nan == math.nan)
try:
    math.sqrt(-1)
except ValueError as e:
    print("ValueError")
```

```text
4.0 1.4142135623730951 3.141592653589793 2.718281828459045
2 -3 3 -2 2 -2
-2 -3 2 True
6 120 5.0 True True False
ValueError
```

| 関数 | 動作 | `2.7` | `-2.7` |
| --- | --- | --- | --- |
| `math.floor` | 負の無限大に向けて切り下げ | `2` | `-3` |
| `math.ceil` | 正の無限大に向けて切り上げ | `3` | `-2` |
| `math.trunc` / `int()` | **小数部を捨てる**（0 に向かう） | `2` | `-2` |
| `round` | 最も近い整数（ちょうど中間は偶数側） | `3` | `-3` |

`math.sqrt` は平方根（負の数は `ValueError`）。`math.nan` は自分自身とも等しくない。

`math.isclose(a, b)` の既定は**相対誤差**（`rel_tol=1e-09`）だけで比べるので、`0` に近い値と `0` の比較には絶対誤差 `abs_tol` を渡す。

```python
import math
print(math.isclose(0, 1e-12), math.isclose(0, 1e-12, abs_tol=1e-9))
```

```text
False True
```

**`random`** は擬似乱数を作る。**擬似**乱数とは、**初期値（シード）から決まった式で作る、見かけ上ばらばらの数列**のこと。`seed()` で初期値を決めると、**同じ列を再現できる**。

```python
import random
random.seed(42)
a = [random.random() for _ in range(2)]
random.seed(42)
b = [random.random() for _ in range(2)]
print(a == b, 0 <= a[0] < 1)

random.seed(1)
print(random.randint(1, 6), random.randrange(0, 10, 2), random.choice(["a", "b", "c"]))
print(random.sample(range(10), 3), random.sample([1, 2, 3], 3))
x = [1, 2, 3, 4]
random.shuffle(x)
print(sorted(x), len(random.sample(x, 2)))
try:
    random.sample([1, 2], 3)
except ValueError as e:
    print("ValueError:", e)
```

```text
True True
2 8 a
[4, 1, 7] [2, 3, 1]
[1, 2, 3, 4] 2
ValueError: Sample larger than population or is negative
```

- `random()` は `0.0` 以上 `1.0` **未満**の小数。`randint(a, b)` は **`b` を含む**整数（`randrange(a, b)` は含まない）。
- `choice(列)` は**1つ**選ぶ（何度も呼べば、同じ要素が出ることがある）。`sample(列, k)` は**重複なしで k 個**。`shuffle(リスト)` は**その場で**並べ替える（戻り値は `None`）。
- `seed` の値が同じなら、同じ順番の数が出る（テストの再現に使う）。シードを指定しなければ、実行のたびに変わる。**セキュリティ用途（パスワードなど）には `random` を使わず `secrets` を使う**。
- 〔補足〕 同じシードでの数列の値そのものは、Python の版を越えて変わらないとは言い切れない。上の例は、ここで試した 3.10〜3.15 では一致した。
- `random.sample` に**集合**を渡す形は、3.11 で削除された（シーケンスだけ）。

```python until=3.11
import random, warnings
warnings.simplefilter("ignore")
print(len(random.sample({1, 2, 3}, 2)))
```

```text
2
```

```python since=3.11
import random
try:
    random.sample({1, 2, 3}, 2)
except TypeError as e:
    print("TypeError")
print(len(random.sample(sorted({1, 2, 3}), 2)))
```

```text
TypeError
2
```

---

## 2. システム・プログラム・コマンドライン

```python
import os, sys, shutil, subprocess, tempfile
print(sys.argv, os.name in ("posix", "nt"), sys.platform.startswith("linux"))
os.environ["MY_VAR"] = "hello"
print(os.environ.get("MY_VAR"), os.environ.get("NO_SUCH", "なし"), os.getenv("NO_SUCH"))
d = tempfile.mkdtemp()
os.chdir(d)
open("a.txt", "w").write("x")
shutil.copy("a.txt", "b.txt")
os.makedirs("sub/deep", exist_ok=True)
print(sorted(os.listdir(".")), os.path.exists("b.txt"), os.path.splitext("x/y.tar.gz"), os.path.basename("x/y.txt"))
shutil.rmtree("sub")
r = subprocess.run([sys.executable, "-c", "import sys; print('子', sys.argv[1:]); sys.exit(3)", "p", "q"],
                   capture_output=True, text=True)
print(r.returncode, r.stdout.strip())
```

```text
['main.py'] True True
hello なし None
['a.txt', 'b.txt', 'sub'] True ('x/y.tar', '.gz') y.txt
3 子 ['p', 'q']
```

- **`sys.argv`**: コマンドライン引数のリスト（0番目はスクリプト名）。`sys.exit(コード)` で終了（0 が成功）。
- `os.environ`: 環境変数の辞書。`os.getcwd` `os.listdir` `os.makedirs` など。パスの組み立ては `pathlib`（第10章）が新しい。`shutil` は、ファイルのコピー・移動・ディレクトリごとの削除（`rmtree`）・圧縮。
- **`subprocess.run([...])`** で別のプログラムを実行できる。引数は**リストで渡す**のが安全。`capture_output=True` で出力を受け取り、`returncode` で終了コードが分かる。

**`argparse`** は、コマンドライン引数の解析・ヘルプの自動生成をする。

```python
import argparse
p = argparse.ArgumentParser(prog="tool", description="例")
p.add_argument("path")
p.add_argument("-n", "--count", type=int, default=1)
p.add_argument("-v", "--verbose", action="store_true")
print(p.parse_args(["a.txt", "-n", "3", "-v"]))
print(p.parse_args(["b.txt"]))
try:
    p.parse_args(["-n", "x"])
except SystemExit as e:
    print("SystemExit", e.code)
```

```text
Namespace(path='a.txt', count=3, verbose=True)
Namespace(path='b.txt', count=1, verbose=False)
usage: tool [-h] [-n COUNT] [-v] path
tool: error: argument -n/--count: invalid int value: 'x'
SystemExit 2
```

---

## 3. 正規表現 re

**正規表現**は、文字列のパターンを書く記法。**パターンは raw 文字列 `r"..."`** で書く（バックスラッシュをそのまま渡せる）。

```python
import re
text = "tel: 03-1234-5678, 090-9999-0000"
print(re.search(r"\d{2,3}-\d{4}-\d{4}", text).group(), re.match(r"tel", text) is not None, re.match(r"\d", text))
print(re.findall(r"\d+", text), re.sub(r"\d", "#", "a1b22"), re.split(r"[,\s]+", "a, b  c"))
m = re.search(r"(\w+)@(\w+)\.com", "mail: bob@example.com")
print(m.group(0), m.group(1), m.groups(), m.start(), m.span())
m = re.search(r"(?P<year>\d{4})-(?P<month>\d{2})", "on 2026-12-11")
print(m.group("year"), m["month"], m.groupdict())
print(re.findall(r"<.+>", "<a><b>"), re.findall(r"<.+?>", "<a><b>"))
pat = re.compile(r"^[a-z]+$", re.IGNORECASE)
print(bool(pat.match("Hello")), bool(pat.match("Hello1")), pat.fullmatch("abc") is not None)
```

```text
03-1234-5678 True None
['03', '1234', '5678', '090', '9999', '0000'] a#b## ['a', 'b', 'c']
bob@example.com bob ('bob', 'example') 6 (6, 21)
2026 12 {'year': '2026', 'month': '12'}
['<a><b>'] ['<a>', '<b>']
True False True
```

- `search` は**文字列のどこか**で最初に合う所、`match` は**先頭**から合うか、`fullmatch` は**全体**が合うか。合わなければ `None`（結果を使う前に確かめる）。`findall` は合った全部のリスト、`sub` は置換、`split` は分割。
- `()` で**グループ**にして取り出せる（`group(1)`、名前付きは `(?P<名前>...)`）。`.` は改行以外の1文字、`*`（0回以上）`+`（1回以上）`?`（0または1回）は**欲張り**（最長一致）。後ろに `?` を付けると**最短一致**（`<.+?>`）。
- `\d` 数字、`\w` 単語を作る文字、`\s` 空白、`^` `$` 先頭・末尾、`[...]` 文字クラス。`re.compile` で一度コンパイルしておくと、繰り返し使うときに便利。

---

## 4. 日付と時間

```python
from datetime import date, datetime, timedelta
d = date(2026, 12, 11)
dt = datetime(2026, 12, 11, 9, 30)
print(d, d.weekday(), d.isoformat(), d + timedelta(days=30), d - date(2026, 1, 1))
print(dt.strftime("%Y/%m/%d %H:%M"), datetime.strptime("2026-03-01 07:05", "%Y-%m-%d %H:%M"))
print(date.fromisoformat("2026-02-28") + timedelta(days=1), dt.replace(hour=0, minute=0), (dt - timedelta(hours=10)).day)
print(f"{dt:%Y年%m月%d日}", (datetime(2026, 3, 1) - datetime(2026, 2, 1)).days)
```

```text
2026-12-11 4 2026-12-11 2027-01-10 344 days, 0:00:00
2026/12/11 09:30 2026-03-01 07:05:00
2026-03-01 2026-12-11 00:00:00 10
2026年12月11日 28
```

- `date`（日付）・`time`（時刻）・`datetime`（両方）・`timedelta`（差）。日付どうしの引き算は `timedelta`、`timedelta` を足すと日付が進む。`weekday()` は月曜が 0。
- `strftime(書式)` で文字列に、`strptime(文字列, 書式)` で日時に。`%Y` `%m` `%d` `%H` `%M` `%S`。
- **タイムゾーン情報を持たない「ナイーブ」な日時**と、持つ「アウェア」な日時は、混ぜて引き算したり大小を比べたりすると `TypeError` になる（`==` はエラーにならず、いつも `False`）。現在時刻は `datetime.now()`。**`datetime.utcnow()` は 3.12 で非推奨**（`datetime.now(timezone.utc)` を使う）。

```python until=3.12
import warnings
from datetime import datetime
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    datetime.utcnow()
print(len(w))
```

```text
0
```

```python since=3.12
import warnings
from datetime import datetime
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    datetime.utcnow()
print(w[0].category.__name__)
```

```text
DeprecationWarning
```


---

## 5. collections・itertools・functools

```python
from collections import Counter, defaultdict, deque, namedtuple
c = Counter("abracadabra")
print(c.most_common(2), c["a"], c["z"])
dd = defaultdict(list)
for k, v in [("a", 1), ("b", 2), ("a", 3)]:
    dd[k].append(v)
print(dict(dd), dd["new"])
q = deque([1, 2, 3], maxlen=3)
q.append(4)
q.appendleft(0)
print(q, q.popleft())
Point = namedtuple("Point", "x y")
p = Point(1, 2)
print(p, p.x, p[1], p._replace(x=9), tuple(p) == (1, 2))
```

```text
[('a', 5), ('b', 2)] 5 0
{'a': [1, 3], 'b': [2]} []
deque([2, 3], maxlen=3) 0
Point(x=1, y=2) 1 2 Point(x=9, y=2) True
```

- **`Counter`** は数え上げ。**`defaultdict(型)`** は、無いキーを読むと既定値を作って入れる。**`deque`** は両端の追加・削除が速い（キュー用）。**`namedtuple`** は、名前でも添字でも読める不変のタプル。

```python
import itertools as it, functools
print(list(it.islice(it.count(10), 3)), list(it.chain([1], "ab")), list(it.product("ab", [1, 2])))
print(list(it.permutations([1, 2, 3], 2))[:3], list(it.combinations("abc", 2)))
data = [("a", 1), ("a", 2), ("b", 3)]
print([(k, [v for _, v in g]) for k, g in it.groupby(data, key=lambda t: t[0])])
print(list(it.accumulate([1, 2, 3, 4])), list(it.zip_longest("ab", [1, 2, 3], fillvalue="-")), list(it.pairwise([1, 2, 4])))
print(functools.reduce(lambda a, b: a * b, [1, 2, 3, 4]), functools.partial(int, base=2)("101"))
```

```text
[10, 11, 12] [1, 'a', 'b'] [('a', 1), ('a', 2), ('b', 1), ('b', 2)]
[(1, 2), (1, 3), (2, 1)] [('a', 'b'), ('a', 'c'), ('b', 'c')]
[('a', [1, 2]), ('b', [3])]
[1, 3, 6, 10] [('a', 1), ('b', 2), ('-', 3)] [(1, 2), (2, 4)]
24 5
```

- `itertools` は、反復を組み立てる道具（無限の `count`、直積 `product`、順列 `permutations`、組合せ `combinations`、同じキーの連続をまとめる `groupby`（**事前に並べ替える**）、`pairwise`（3.10 で追加））。
- `functools.reduce` は畳み込み、`partial` は引数を一部固定した新しい関数を作る（第5章）。

3.12 で **`itertools.batched`**（n 個ずつに区切る）が追加された。

```python until=3.12
import itertools
print(hasattr(itertools, "batched"))
```

```text
False
```

```python since=3.12
import itertools
print(list(itertools.batched("abcdefg", 3)))
```

```text
[('a', 'b', 'c'), ('d', 'e', 'f'), ('g',)]
```

---

## 6. 数値・列挙・整形

```python
from decimal import Decimal, getcontext
from fractions import Fraction
import statistics, enum
print(Decimal("0.1") + Decimal("0.2"), Decimal("2.675").quantize(Decimal("0.01")), Decimal(0.1) == Decimal("0.1"))
print(Fraction(1, 3) + Fraction(1, 6), Fraction("0.25"), float(Fraction(1, 8)))
print(statistics.mean([1, 2, 3, 4]), statistics.median([3, 1, 2, 10]), statistics.stdev([2, 4, 4, 4, 5, 5, 7, 9]))

class Color(enum.Enum):
    RED = 1
    GREEN = 2

print(Color.RED, Color(2), Color["RED"].value, Color.GREEN.name, [c.name for c in Color], Color.RED is Color(1))
```

```text
0.3 2.68 False
1/2 1/4 0.125
2.5 2.5 2.138089935299395
Color.RED Color.GREEN 1 GREEN ['RED', 'GREEN'] True
```

- **`decimal.Decimal`** は10進数の正確な計算（**文字列から作る**。`Decimal(0.1)` は2進の誤差を含む値になる）。`quantize` で桁を丸める。**`fractions.Fraction`** は分数。
- `statistics` は平均・中央値・標準偏差。`enum.Enum` は、名前付きの定数の集まり（比較は `is` でよい）。

```python
import textwrap, pprint
from string import Template
print(Template("$who likes $what").substitute(who="tim", what="cheese"))
print(textwrap.fill("The quick brown fox jumps over the lazy dog", width=20))
pprint.pprint({"b": [1, 2, 3], "a": {"x": 1, "y": [10, 20, 30, 40, 50, 60, 70, 80]}}, width=30)
```

```text
tim likes cheese
The quick brown fox
jumps over the lazy
dog
{'a': {'x': 1,
       'y': [10,
             20,
             30,
             40,
             50,
             60,
             70,
             80]},
 'b': [1, 2, 3]}
```

---

## 7. その他の道具

```python
import zlib, struct, threading, timeit
raw = b"abc" * 100
z = zlib.compress(raw)
print(len(raw), len(z) < len(raw), zlib.decompress(z) == raw)
packed = struct.pack("<hI", -2, 1000)
print(packed, struct.unpack("<hI", packed), struct.calcsize("<hI"))
results = []
t = threading.Thread(target=lambda: results.append(sum(range(1000))))
t.start()
t.join()
print(results, timeit.timeit("sum(range(100))", number=1000) > 0)
```

```text
300 True True
b'\xfe\xff\xe8\x03\x00\x00' (-2, 1000) 6
[499500] True
```

- **`zlib` / `gzip` / `zipfile`** はデータ圧縮、**`struct`** はバイナリのレコード（`<` はリトルエンディアン、`h` は2バイト整数、`I` は4バイト整数）の読み書き。
- **`threading`** はスレッドによる並行処理。**CPython では、通常ビルドだと一度に Python のバイトコードを実行できるスレッドは1つ**（GIL）なので、計算の並列化には向かず、待ち時間が長い処理（入出力）に向く。〔補足〕 GIL を無効にできる別ビルド（free-threaded）もあるが、この教材では扱わず、動かしてもいない。
- **`timeit`** は短いコードの実行時間を測る。結果の数値は環境で変わる。
- **`urllib.request` `http.client`**（インターネットアクセス）・`smtplib`・`sqlite3`（組み込みの SQL データベース）・`unittest` `logging`（第12章）などもある。〔補足〕 ネットワークを使うものは、この教材の実行環境（ネットワークなし）では動かしていない。

3.11 で、設定ファイル形式 TOML を読む **`tomllib`** が標準ライブラリに入った。

```python until=3.11
try:
    import tomllib
except ModuleNotFoundError:
    print("tomllib は 3.11 から")
```

```text
tomllib は 3.11 から
```

```python since=3.11
import tomllib
print(tomllib.loads('name = "demo"\nport = 8080\ntags = ["a", "b"]\n'))
```

```text
{'name': 'demo', 'port': 8080, 'tags': ['a', 'b']}
```

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| `math.floor(-2.7)` が `-2` | `-3`。`-2` になるのは `math.trunc` / `int()` |
| `randint(1, 6)` は 6 を含まない | **含む**。`randrange(1, 6)` は含まない |
| `random.shuffle` が新しいリストを返す | その場で並べ替え、`None` を返す |
| `random.sample` が重複を返す | 重複なし。要素数を超える k は `ValueError` |
| 乱数でパスワードを作る | `random` は予測できる。`secrets` を使う |
| `re.match` が文字列中のどこでも探す | **先頭**から。どこでもは `re.search` |
| パターンを普通の文字列で書く | `r"\d+"` と raw 文字列で。普通の文字列だと `\` の扱いで混乱する |
| `.+` が最短で止まる | **欲張り**。`.+?` で最短 |
| 合わなかった `match` の `.group()` | `None` に対する呼び出しで `AttributeError`。先に `None` を確かめる |
| ナイーブとアウェアの日時を引き算・大小比較する | `TypeError`（`==` は `False`）。どちらかにそろえる |
| `itertools.groupby` で並べ替えなしにまとめる | **連続した**同じキーだけがまとまる。先に `sorted` |
| `Decimal(0.1)` で正確な 0.1 | 2進の誤差を持つ。`Decimal("0.1")` |
| 自作ファイル名が標準モジュールと同名 | 隠れる（第7章） |
| スレッドで計算が速くなる | CPython では通常、速くならない（GIL） |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| `math`（`floor` `ceil` `trunc` `sqrt` `isclose` `gcd`） | <https://docs.python.org/3/library/math.html> |
| `random`（`seed` `random` `randint` `randrange` `choice` `sample` `shuffle`・3.11 の変更・セキュリティの注意） | <https://docs.python.org/3/library/random.html> ・ <https://docs.python.org/3/library/secrets.html> |
| `sys` `os` `shutil` `subprocess` `argparse` | <https://docs.python.org/3/library/sys.html> ・ <https://docs.python.org/3/library/os.html> ・ <https://docs.python.org/3/library/shutil.html> ・ <https://docs.python.org/3/library/subprocess.html> ・ <https://docs.python.org/3/library/argparse.html> |
| `re`（`search` `match` `fullmatch` `findall` `sub`・グループ・欲張り） | <https://docs.python.org/3/library/re.html> |
| `datetime`（`strftime` `strptime`・ナイーブとアウェア・`utcnow` の非推奨） | <https://docs.python.org/3/library/datetime.html> |
| `collections` | <https://docs.python.org/3/library/collections.html> |
| `itertools`（`pairwise` 3.10・`batched` 3.12） | <https://docs.python.org/3/library/itertools.html> |
| `functools` | <https://docs.python.org/3/library/functools.html> |
| `decimal` `fractions` `statistics` `enum` | <https://docs.python.org/3/library/decimal.html> ・ <https://docs.python.org/3/library/fractions.html> ・ <https://docs.python.org/3/library/statistics.html> ・ <https://docs.python.org/3/library/enum.html> |
| `string.Template` `textwrap` `pprint` | <https://docs.python.org/3/library/string.html#template-strings-strings> ・ <https://docs.python.org/3/library/textwrap.html> ・ <https://docs.python.org/3/library/pprint.html> |
| `zlib` `struct` `threading` `timeit` `tomllib`（3.11） | <https://docs.python.org/3/library/zlib.html> ・ <https://docs.python.org/3/library/struct.html> ・ <https://docs.python.org/3/library/threading.html> ・ <https://docs.python.org/3/library/timeit.html> ・ <https://docs.python.org/3/library/tomllib.html> |
| チュートリアル（標準ライブラリめぐり 第1部・第2部） | <https://docs.python.org/3/tutorial/stdlib.html> ・ <https://docs.python.org/3/tutorial/stdlib2.html> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
