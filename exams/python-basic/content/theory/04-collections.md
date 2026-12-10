---
title: コレクションと内包表記
order: 4
field: コレクションと内包表記
desc: リスト・タプル・集合・辞書の作り方と操作・可変と不変とハッシュ可能・コピー（浅い・深い）・多次元リスト・並べ替え・比較・内包表記（リスト・集合・辞書・入れ子）・アンパック
---

# コレクションと内包表記

この章を終えると、次のことができる。

- リスト・タプル・集合・辞書の**性質の違い**（順序・重複・可変・添字・要素の条件）を表で言える
- リストの操作（追加・削除・検索・並べ替え）と、スライスによるコピーの結果を予測できる
- **エイリアスと浅いコピー**が原因の不具合（`[[0] * 3] * 3` など）を見抜ける
- 内包表記を読み書きし、`for` と `if` が複数あるときの評価の順序を追える

---

## 1. 4つのコレクションの違い

| | リスト `list` | タプル `tuple` | 集合 `set` | 辞書 `dict` |
| --- | --- | --- | --- | --- |
| 書き方 | `[1, 2]` | `(1, 2)` または `1, 2` | `{1, 2}` | `{"a": 1}` |
| 空の作り方 | `[]` | `()` | **`set()`**（`{}` は辞書） | `{}` |
| 可変か | **可変** | **不変** | **可変** | **可変** |
| 順序・添字 | あり（`x[0]`） | あり | **なし**（添字で取れない） | 挿入順に並ぶ（キーで取る） |
| 重複 | 許す | 許す | **許さない** | キーは重複しない |
| 要素・キーの条件 | なし | なし | **ハッシュ可能**であること | キーは**ハッシュ可能** |

**ハッシュ可能**（hashable）とは、`hash()` で整数が得られ、値が変わらない扱いのできるオブジェクトのこと。`int` `str` `tuple`（中身もハッシュ可能なとき）などは可能で、**`list` `set` `dict` は不可**（可変だから）。集合の要素と辞書のキーにはハッシュ可能なものしか置けない。`==` で等しい数は同じキーとして扱われるので、`1` と `1.0` と `True` は辞書や集合の中で1つにまとまる（`{1, 1.0, True}` は `{1}`、`{1: "a", True: "b"}` は `{1: 'b'}`。キーは先に入れた側が残り、値は後の側に上書きされる）。

```python
for obj in (1, "a", (1, 2), (1, [2]), [1], {1}, {"a": 1}):
    try:
        hash(obj)
        print(repr(obj), "ハッシュ可能")
    except TypeError as e:
        print(repr(obj), "-", e)
```

```text
1 ハッシュ可能
'a' ハッシュ可能
(1, 2) ハッシュ可能
(1, [2]) - unhashable type: 'list'
[1] - unhashable type: 'list'
{1} - unhashable type: 'set'
{'a': 1} - unhashable type: 'dict'
```

---

## 2. リスト

```python
a = [10, 20, 30, 40, 50]
print(a[0], a[-1], a[1:3], a[::2], a[::-1], len(a), 30 in a, 99 not in a)
a.append(60)
a.insert(0, 5)
a.extend([70, 80])
print(a)
print(a.index(30), a.count(10), a.pop(), a.pop(0), a)
a.remove(20)
del a[0]
del a[1:3]
print(a)
a[1:2] = [1, 2, 3]
print(a)
a.clear()
print(a, [] == a)
```

```text
10 50 [20, 30] [10, 30, 50] [50, 40, 30, 20, 10] 5 True True
[5, 10, 20, 30, 40, 50, 60, 70, 80]
3 1 80 5 [10, 20, 30, 40, 50, 60, 70]
[30, 60, 70]
[30, 1, 2, 3, 70]
[] True
```

- 添字とスライスは文字列（第3章）と同じ規則。リストは**スライスへの代入**もできる（長さが変わってよい）。
- `append`（1つ追加）、`extend`（複数を追加）、`insert(位置, 値)`、`pop()`（最後を取り出す。`pop(i)` は位置指定）、`remove(値)`（**最初の**一致を削除。無いと `ValueError`）、`del a[i]` / `del a[i:j]`、`index(値)`、`count(値)`。
- **末尾の追加と削除は速いが、先頭への挿入・削除は遅い**（全要素をずらす）。先頭側を頻繁に操作するなら `collections.deque`（第11章）。スタックには `append` / `pop`、キューには `deque` を使う。
- 空のリストは偽。

```python
a = [3, 1, 2]
print(sorted(a), a)
r = a.sort()
print(r, a)
a.sort(reverse=True)
print(a)
words = ["banana", "Apple", "cherry", "fig"]
print(sorted(words, key=len), sorted(words, key=str.lower, reverse=True))
a.reverse()
print(a, list(reversed(a)))
print(sum(a), min(a), max(a), any([0, 1]), all([1, 0]), any([]), all([]))
```

```text
[1, 2, 3] [3, 1, 2]
None [1, 2, 3]
[3, 2, 1]
['fig', 'Apple', 'banana', 'cherry'] ['fig', 'cherry', 'banana', 'Apple']
[1, 2, 3] [3, 2, 1]
6 1 3 True False False True
```

- **`sorted(列)` は新しいリストを返し**、元を変えない。**`list.sort()` は元をその場で並べ替え、`None` を返す**。`x = x.sort()` と書くと `x` が `None` になる。
- `key=関数` で並べ替えの基準を、`reverse=True` で降順を指定する。並べ替えは**安定**（キーが等しい要素は元の順序を保つ）。
- `any` は1つでも真なら真（空なら偽）、`all` はすべて真なら真（**空なら真**）。

### コピーとエイリアス

```python
a = [1, 2, 3]
b = a
c = a[:]
d = list(a)
e = a.copy()
a.append(4)
print(a, b, c, d, e)

grid = [[0] * 3] * 3
grid[0][0] = 1
print(grid)
grid = [[0] * 3 for _ in range(3)]
grid[0][0] = 1
print(grid)
```

```text
[1, 2, 3, 4] [1, 2, 3, 4] [1, 2, 3] [1, 2, 3] [1, 2, 3]
[[1, 0, 0], [1, 0, 0], [1, 0, 0]]
[[1, 0, 0], [0, 0, 0], [0, 0, 0]]
```

- `b = a` はコピーではなく、**同じリストに別名を付ける**だけ。`a[:]`、`list(a)`、`a.copy()` は新しいリストを作る（**浅いコピー**）。
- `[[0] * 3] * 3` は、**同じ内側のリストを3回並べる**ので、1か所を変えると3行ともに見える。内包表記で行ごとに作る。

浅いコピーは**外側のリストだけ**を複製し、内側の可変オブジェクトは共有する。内側まで複製するのは `copy.deepcopy`。

```python
import copy
a = [[1, 2], [3]]
shallow = a.copy()
deep = copy.deepcopy(a)
a[0].append(99)
print(shallow, deep)
x = [1, 2]
y = x
x += [3]
print(y)
x = x + [4]
print(x, y)
```

```text
[[1, 2, 99], [3]] [[1, 2], [3]]
[1, 2, 3]
[1, 2, 3, 4] [1, 2, 3]
```

`x += [3]` はリストを**その場で拡張**する（`y` からも見える）。`x = x + [4]` は新しいリストを作って `x` に付け替えるので、`y` は変わらない。

### リストをたどりながら変更しない

```python
nums = [1, 2, 3, 4, 5, 6]
for n in nums:
    if n % 2 == 0:
        nums.remove(n)
print(nums)
nums = [1, 2, 3, 4, 5, 6]
nums = [n for n in nums if n % 2 != 0]
print(nums)
```

```text
[1, 3, 5]
[1, 3, 5]
```

`for` が回している最中に要素を削除すると、位置がずれて**要素を飛ばす**。新しいリストを作るか、コピー（`for n in nums[:]`）を回す。

### 多次元リスト

```python
m = [[1, 2, 3], [4, 5, 6]]
print(m[1][2], len(m), len(m[0]))
m[0][1] = 20
print(m, [row[0] for row in m], [list(col) for col in zip(*m)])
```

```text
6 2 3
[[1, 20, 3], [4, 5, 6]] [1, 4] [[1, 4], [20, 5], [3, 6]]
```

`m[i][j]` で行・列を指定する。`zip(*m)` は行を列に**転置**する（`*` の展開は第5章）。

---

## 3. タプル

```python
t = (1, 2, 3)
single = (1,)
not_tuple = (1)
empty = ()
packed = 4, 5
print(t[0], t[-1], t[1:], len(t), type(single).__name__, type(not_tuple).__name__, empty, packed)
a, b = packed
x, *rest = t
(p, q), r = (1, 2), 3
print(a, b, x, rest, p, q, r)
nested = ((1, 2), [3, 4])
print(nested[0][1], nested[1][0])
try:
    t[0] = 9
except TypeError as e:
    print("TypeError:", e)
nested[1].append(5)
print(nested)
```

```text
1 3 (2, 3) 3 tuple int () (4, 5)
4 5 1 [2, 3] 1 2 3
2 3
TypeError: 'tuple' object does not support item assignment
((1, 2), [3, 4, 5])
```

- **要素が1つのタプルは `(1,)`**。カンマがタプルを作るので、`(1)` はただの整数。
- 括弧なしの `4, 5` もタプル（**パック**）。左辺に並べて取り出すのが**アンパック**（`a, b = packed`）。`*` で残りを集められる。入れ子もアンパックできる。
- タプル自体は不変だが、**中に入っている可変オブジェクトは変更できる**（`nested[1].append(5)`）。不変なのは「どのオブジェクトを指すか」だけだ。

```python
t = ([1], 2)
try:
    t[0] += [9]
except TypeError as e:
    print("TypeError:", e)
print(t)
d = {(1, 2): "座標", "k": 1}
print(d[(1, 2)])
print((1, 2, 3) < (1, 2, 4), (1, 2) < (1, 2, 0), [1, 2] == [1, 2], (1, 2) == [1, 2])
```

```text
TypeError: 'tuple' object does not support item assignment
([1, 9], 2)
座標
True True True False
```

- `t[0] += [9]` は、リストへの拡張は成功してから、タプルへの再代入で失敗する。**エラーが出ても、リストは変わっている**。
- タプルは（中身がハッシュ可能なら）辞書のキーにできる。
- シーケンスの比較は、**先頭から順に要素を比べる**辞書順。タプルとリストは `==` で等しくならない。

---

## 4. 集合

```python
s = {3, 1, 2, 3, 1}
print(len(s), sorted(s), 2 in s, type({}).__name__, type(set()).__name__)
s.add(10)
s.add(1)
s.discard(99)
s.remove(10)
try:
    s.remove(99)
except KeyError as e:
    print("KeyError:", e)
print(sorted(s))
a, b = {1, 2, 3, 4}, {3, 4, 5}
print(sorted(a | b), sorted(a & b), sorted(a - b), sorted(a ^ b), {1, 2} <= a, a.isdisjoint({9}))
print(set("hello") == set("olleh"), sorted(set([3, 1, 3, 2])))
try:
    {[1, 2]}
except TypeError as e:
    print("TypeError:", "unhashable" in str(e))
```

```text
3 [1, 2, 3] True dict set
KeyError: 99
[1, 2, 3]
[1, 2, 3, 4, 5] [3, 4] [1, 2] [1, 2, 5] True True
True [1, 2, 3]
TypeError: True
```

- 集合は**重複を除き、順序と添字を持たない**。「ある値が含まれるか」の判定（`in`）が速い。
- `add`（追加）、`remove`（無いと `KeyError`）、`discard`（無くてもエラーにならない）、`pop`（任意の1つを取り出す）。
- 集合演算: `|` 和、`&` 積、`-` 差、`^` 対称差、`<=` 部分集合。
- **集合の中の順序は言語の保証がない**。整数の小さい集合が整列して見えるのは CPython の都合で、文字列の集合は実行のたびに順序が変わる（ハッシュのランダム化）。順序が要るなら `sorted(s)`。
- 重複を除いたうえで**元の順序を保つ**には、`list(dict.fromkeys(x))` を使う（辞書の挿入順は保証されている）。

```python
x = [3, 1, 3, 2, 1]
print(list(dict.fromkeys(x)), sorted(set(x)))
fs = frozenset([1, 2])
print(fs, {fs: "ok"}[frozenset([2, 1])], hash(fs) == hash(frozenset([1, 2])))
```

```text
[3, 1, 2] [1, 2, 3]
frozenset({1, 2}) ok True
```

`frozenset` は不変の集合で、ハッシュ可能なので、集合の要素や辞書のキーにできる。

---

## 5. 辞書

```python
d = {"a": 1, "b": 2}
d["c"] = 3
d["a"] = 10
print(d, d["a"], d.get("z"), d.get("z", 0), "b" in d, 2 in d, len(d))
try:
    d["z"]
except KeyError as e:
    print("KeyError:", e)
print(d.pop("b"), d.pop("zz", None), d)
del d["c"]
print(d, list(d.keys()), list(d.values()), list(d.items()))
d.update({"x": 0, "a": 1})
print(d, d.setdefault("y", 5), d.setdefault("y", 99), d)
print({"a": 1} | {"b": 2, "a": 3})
```

```text
{'a': 10, 'b': 2, 'c': 3} 10 None 0 True False 3
KeyError: 'z'
2 None {'a': 10, 'c': 3}
{'a': 10} ['a'] [10] [('a', 10)]
{'a': 1, 'x': 0, 'y': 5} 5 5 {'a': 1, 'x': 0, 'y': 5}
{'a': 3, 'b': 2}
```

- `d[キー]` は無いと `KeyError`。`d.get(キー, 既定値)` は無くてもエラーにならない（既定値は省略すると `None`）。
- `in` は**キー**を調べる（値ではない）。`update` は追加・上書き、`pop(キー)` は取り出して削除、`del d[キー]` は削除。`setdefault(キー, 値)` は無ければ入れて値を返す。
- **`|` で辞書を結合する（3.9 で追加）**。キーが重複したら右側が勝つ。
- **辞書は挿入順を保つ**（3.7 から言語の仕様）。値を上書きしても順序は変わらず、削除して入れ直すと末尾に来る。2つの辞書の `==` は順序を問わない。

```python
d = {"b": 1, "a": 2}
for k in d:
    print(k, end=" ")
for k, v in d.items():
    print(k, v, end=" ")
print()
print({"a": 1, "b": 2} == {"b": 2, "a": 1})
keys = d.keys()
d["new"] = 3
print(list(keys))
d = dict(zip(["x", "y"], [1, 2]))
print(d, dict(a=1, b=2), dict([("k", 1)]), {**d, "z": 3})
try:
    for k in d:
        d["extra"] = 1
except RuntimeError as e:
    print("RuntimeError:", e)
try:
    {[1]: "x"}
except TypeError as e:
    print("TypeError:", "unhashable" in str(e))
```

```text
b a b 1 a 2 
True
['b', 'a', 'new']
{'x': 1, 'y': 2} {'a': 1, 'b': 2} {'k': 1} {'x': 1, 'y': 2, 'z': 3}
RuntimeError: dictionary changed size during iteration
TypeError: True
```

`hash()` に渡したときのエラー文面は `unhashable type: 'list'` で、集合の要素や辞書のキーにしたときは、3.14 から文面が変わり `cannot use 'list' as a set element (unhashable type: 'list')` のように用途が前に付く（3.13 までは `unhashable type: 'list'` だけ）。

```python since=3.14
try:
    {[1, 2]}
except TypeError as e:
    print(e)
```

```text
cannot use 'list' as a set element (unhashable type: 'list')
```

```python until=3.14
try:
    {[1, 2]}
except TypeError as e:
    print(e)
```

```text
unhashable type: 'list'
```

- `for k in d` は**キー**を回す。値は `d.values()`、キーと値の組は `d.items()`。
- `keys()` `values()` `items()` は、辞書と**連動する「ビュー」**で、辞書を変えるとビューにも反映される。
- **反復中にキーの数を変える**と、ふつうは `RuntimeError`。値の更新ならよい。キーを消して別のキーを足して数が同じなら、エラーにならないこともあり、要素の取りこぼしも起こりうる（保証されない書き方なので避ける）。
- キーが**ハッシュ可能でない**（リストなど）と `TypeError`。

---

## 6. 内包表記

**内包表記**は、反復と条件から新しいコレクションを作る式だ。

```python
print([x * x for x in range(6)])
print([x for x in range(10) if x % 3 == 0])
print([x if x % 2 else -x for x in range(5)])
print({x % 3 for x in range(10)} == {0, 1, 2}, {w: len(w) for w in ["a", "bb", "ccc"]})
print({v: k for k, v in {"a": 1, "b": 2}.items()})
g = (x * 2 for x in range(3))
print(type(g).__name__, list(g), list(g))
print(sum(x for x in range(5)), max(len(w) for w in ["a", "bbb"]))
```

```text
[0, 1, 4, 9, 16, 25]
[0, 3, 6, 9]
[0, 1, -2, 3, -4]
True {'a': 1, 'bb': 2, 'ccc': 3}
{1: 'a', 2: 'b'}
generator [0, 2, 4] []
10 3
```

- 形は `[式 for 変数 in 反復可能 if 条件]`。`[ ]` はリスト、`{ }` で式だけなら**集合**、`{キー: 値 ...}` なら**辞書**。`( )` は**ジェネレータ式**（第6章）で、リストにはならない。
- 末尾の **`if` は絞り込み**（条件が偽なら要素に入れない）。**`式1 if 条件 else 式2` は、式の側に書く値の切り替え**で、`else` が必須。位置が違う。
- ジェネレータは**一度しか取り出せない**。2回目の `list(g)` は空になる。

### 入れ子の for

```python
pairs = [(x, y) for x in range(3) for y in range(2) if x != y]
print(pairs)
matrix = [[1, 2], [3, 4], [5, 6]]
print([n for row in matrix for n in row])
print([[row[i] for row in matrix] for i in range(2)])
print([[n * 2 for n in row] for row in matrix])
```

```text
[(0, 1), (1, 0), (2, 0), (2, 1)]
[1, 2, 3, 4, 5, 6]
[[1, 3, 5], [2, 4, 6]]
[[2, 4], [6, 8], [10, 12]]
```

- `for` 句を複数書くと、**左のものが外側のループ**になる（書いた順に入れ子）。`[n for row in matrix for n in row]` は、通常の二重ループで `for row ...: for n ...:` と書く順番と同じ。
- `[[...] for ...]` の入れ子は、**内側が1行分**の内包表記になる。

### 平らにする（フラット化）

```python
lists = [[1, 2], [3], [4, 5]]
a, b = [1, 2], [3, 4]
print([*a, *b, 5], [*"ab", *range(2)])
import itertools
print(list(itertools.chain(*lists)), list(itertools.chain.from_iterable(lists)))
print(sum(lists, []))
```

```text
[1, 2, 3, 4, 5] ['a', 'b', 0, 1]
[1, 2, 3, 4, 5] [1, 2, 3, 4, 5]
[1, 2, 3, 4, 5]
```

- リストの中の `*` は、反復可能オブジェクトを**その場で展開する**。`[*a, *b]` は `a + b` と同じ。
- `itertools.chain(*lists)`（`*` でリストを引数に展開）や `chain.from_iterable` で、リストのリストを1列にできる。`sum(lists, [])` も動くが、毎回リストを作り直すので大きなデータには向かない。

### 内包表記のスコープ

```python
x = "外"
squares = [x * x for x in range(3)]
print(x, squares)
```

```text
外 [0, 1, 4]
```

内包表記の `for` の変数は**内包表記の中だけ**のもので、外の同名の変数を書き換えない（`for` 文のループ変数がループの後も残る（第2章）のとは違う）。ただし内包表記の中の代入式 `:=` が束縛する名前は、内包表記を囲む側のスコープに作られ、外から見える。

```python
print([(y := n * 2) for n in range(3)], y)
```

```text
[0, 2, 4] 4
```

---

## 7. ループの技法と `del`

```python
colors = ["red", "green", "blue"]
for i, c in enumerate(colors):
    print(i, c, end="; ")
print()
for c in reversed(colors):
    print(c, end=" ")
for c in sorted(colors):
    print(c, end=" ")
print()
for name, score in zip(["a", "b"], [90, 80]):
    print(name, score, end="; ")
print()
x = [1, 2, 3, 4, 5]
del x[0]
del x[1:3]
print(x)
```

```text
0 red; 1 green; 2 blue; 
blue green red blue green red 
a 90; b 80; 
[2, 5]
```

- `enumerate` で添字と要素を、`zip` で複数の列を、`reversed` で逆順を、`sorted` で整列順を、`items()` で辞書のキーと値を同時に取り出す。
- `del 名前[...]` は、リストの要素・スライス、辞書のキーを削除する。`del x` は名前そのものを消す。

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| `b = a` でリストをコピー | 同じリストへの別名。コピーは `a[:]` `list(a)` `a.copy()`（浅い） |
| `[[0] * 3] * 3` | 内側のリストが共有される。`[[0] * 3 for _ in range(3)]` |
| 浅いコピーで入れ子も複製 | 外側だけ。内側は共有。完全に複製するのは `copy.deepcopy` |
| `x = x.sort()` | `sort()` は `None` を返す。`sorted()` は新しいリスト |
| 反復中に要素を削除 | 要素を飛ばす。新しいリストを作る |
| `(1)` が1要素のタプル | 整数。`(1,)` |
| `{}` が空の集合 | **空の辞書**。空集合は `set()` |
| 集合の順序を当てにする | 保証が無い。順序が要るなら `sorted` か、順序を保つ辞書 |
| `t[0] += [9]` はエラーなので不変 | エラーでも、中のリストは変わっている |
| `d[キー]` が無いと `None` | `KeyError`。`get` を使う |
| `in` が辞書の値を調べる | **キー**を調べる |
| 辞書の反復中に追加・削除 | ふつう `RuntimeError`（保証ではない）。キーのリストのコピー（`list(d)`）を回す |
| リストをキー・集合の要素にする | `TypeError: unhashable`。タプルか `frozenset` |
| `[x for ... if A else B]` | 構文エラー。値の切り替えは `[A if 条件 else B for ...]` |
| ジェネレータ式を何度も使う | 一度しか取り出せない（第6章） |
| `all([])` は偽 | **真**。`any([])` は偽 |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| リストの操作・シーケンスの共通操作・比較 | <https://docs.python.org/3/library/stdtypes.html#sequence-types-list-tuple-range> |
| 集合型 `set` `frozenset`・辞書型 `dict`・ビュー | <https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset> ・ <https://docs.python.org/3/library/stdtypes.html#dict> |
| 辞書の挿入順の保証（3.7）・辞書の結合演算子（3.9） | <https://docs.python.org/3/library/stdtypes.html#dict> ・ <https://peps.python.org/pep-0584/> |
| ハッシュ可能の定義 | <https://docs.python.org/3/glossary.html#term-hashable> |
| 浅いコピーと深いコピー | <https://docs.python.org/3/library/copy.html> |
| 内包表記・ジェネレータ式の文法とスコープ | <https://docs.python.org/3/reference/expressions.html#list-displays> ・ <https://docs.python.org/3/reference/expressions.html#generator-expressions> |
| `sorted` `list.sort`（安定・`key`）の説明（HOWTO） | <https://docs.python.org/3/howto/sorting.html> |
| チュートリアル（データ構造の章） | <https://docs.python.org/3/tutorial/datastructures.html> |
| 複合文のタプルのアンパックと `*` | <https://docs.python.org/3/reference/simple_stmts.html#assignment-statements> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
