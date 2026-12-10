---
title: クラスとオブジェクト（継承・MRO・特殊メソッド・dataclass）
order: 9
field: クラスとオブジェクト
desc: クラスとインスタンス・__init__ と self・クラス変数とインスタンス変数・メソッド（classmethod・staticmethod・property）・名前マングリング・イントロスペクション・継承と super・多重継承と MRO・特殊メソッド・比較と __eq__ と __hash__・dataclass
---

# クラスとオブジェクト（継承・MRO・特殊メソッド・dataclass）

この章を終えると、次のことができる。

- クラスとインスタンス、クラス変数とインスタンス変数の違いを説明し、複数のインスタンスにまたがる値の変化を追える
- 継承・`super()`・メソッドの上書きを使ったクラスの階層を書き、メソッド解決順序（MRO）から呼び出し順を言える
- `hasattr` `getattr` `__dict__` `__bases__` などで、オブジェクトやクラスの中身を調べられる
- `__str__` `__repr__` `__eq__` などの**特殊メソッド**と `dataclass` で、自作の型を組み込み型のように扱える

---

## 1. クラスとインスタンス

**クラス**は、データ（**属性**）とそれを扱う関数（**メソッド**）をまとめた**設計図**。そこから作った実体が**オブジェクト**（インスタンス）。属性の値の組が**状態**、メソッドが**振る舞い**になる。

```python
class Dog:
    species = "犬"

    def __init__(self, name, age=1):
        self.name = name
        self.age = age

    def bark(self, times=1):
        return f"{self.name}: " + "ワン" * times

    def __str__(self):
        return f"Dog({self.name}, {self.age})"

d = Dog("ポチ", 3)
e = Dog("タロ")
print(d.bark(2), e.age, d, [str(x) for x in (d, e)])
print(type(d).__name__, type(Dog).__name__, d.__class__ is Dog)
print(d is e, d == Dog("ポチ", 3), d.species, Dog.species)
```

```text
ポチ: ワンワン 1 Dog(ポチ, 3) ['Dog(ポチ, 3)', 'Dog(タロ, 1)']
Dog type True
False False 犬 犬
```

- `Dog(...)` を呼ぶと、新しいインスタンスが作られ、**`__init__` が自動で呼ばれる**。`__init__` の第1引数 `self` は、**そのインスタンス自身**で、呼び出しでは書かない。`__init__` は何も返さない（`None`）。
- `self.name = name` のように代入した属性は、**そのインスタンスだけ**のもの（**インスタンス変数**）。クラスの直下に書いた `species` は、全インスタンスで共有される**クラス変数**。
- クラスそのものもオブジェクトで、`Dog` を指す参照（クラスへの参照）と、`d`（インスタンスへの参照）は別のものだ。クラスの型は `type`。
- **`==` の既定は、同一性**（同じオブジェクトか）。同じ値で作った別のインスタンスは、`__eq__` を定義しない限り等しくない（`d == Dog("ポチ", 3)` は `False`）。

---

## 2. クラス変数とインスタンス変数

```python
class Counter:
    total = 0
    items = []

    def __init__(self, name):
        self.name = name
        Counter.total += 1
        self.items.append(name)

a = Counter("a")
b = Counter("b")
print(Counter.total, a.total, b.total, a.items, b.items, a.items is b.items)
a.total = 100
print(a.total, b.total, Counter.total)
b.total += 1
print(b.total, Counter.total, "total" in vars(b), "total" in vars(Counter))
Counter.total = 50
print(a.total, b.total, Counter.total)
```

```text
2 2 2 ['a', 'b'] ['a', 'b'] True
100 2 2
3 2 True True
100 3 50
```

- **読むとき**は、ふつうインスタンス → クラス → 親クラス… の順に探す。インスタンスに無ければ、クラス変数が見える（`property` などの例外は第4章）。
- **代入するとき**は、**インスタンスに新しい属性が作られる**（クラス変数は変わらない）。`a.total = 100` は `a` だけの `total` を作り、クラスの `Counter.total` を隠す。`b.total += 1` も、「読んでから、インスタンスに書く」ので、`b` の `total` ができる。
- **クラス変数を書き換えたいときは、`クラス名.変数`** で代入する。
- **リストなど可変なクラス変数**を `self.items.append` で変えると、全インスタンスに見える（上の `items`）。インスタンスごとに持たせるなら、`__init__` で `self.items = []`。

### 名前空間: `__dict__`

属性は、インスタンスやクラスの**辞書** `__dict__` に入っている。

```python
class P:
    kind = "point"
    def __init__(self, x, y):
        self.x = x
        self.y = y
    def norm1(self):
        return abs(self.x) + abs(self.y)

p = P(3, -4)
print(p.__dict__)
print(sorted(k for k in P.__dict__ if not k.startswith("__")))
p.z = 9
print(vars(p), p.norm1())
print(P.norm1(p), p.norm1.__self__ is p, type(p.norm1).__name__)
```

```text
{'x': 3, 'y': -4}
['kind', 'norm1']
{'x': 3, 'y': -4, 'z': 9} 7
7 True method
```

- 属性は**後から足せる**（`p.z = 9`）。
- `p.norm1()` は `P.norm1(p)` と同じ。**インスタンスから取り出したメソッドは、`self` が結びついた「束縛メソッド」**になる。`self` を忘れて定義すると、呼び出しで引数の数が合わず `TypeError`。

```python
class Bad:
    def hello():
        return "hi"

try:
    Bad().hello()
except TypeError as e:
    print("TypeError:", e)
```

```text
TypeError: Bad.hello() takes 0 positional arguments but 1 was given
```

---

## 3. メソッドの種類と property

| 種類 | 書き方 | 第1引数 | 使いどころ |
| --- | --- | --- | --- |
| インスタンスメソッド | `def f(self, ...)` | インスタンス | 個々の状態を使う |
| クラスメソッド | `@classmethod` `def f(cls, ...)` | **クラス** | 別の作り方（代替コンストラクタ）・クラス変数の操作 |
| 静的メソッド | `@staticmethod` `def f(...)` | なし | クラスに関係するが、状態を使わない関数 |
| プロパティ | `@property` | インスタンス | 属性のように読める計算値・検証つきの代入 |

```python
class Temp:
    def __init__(self, celsius):
        self._c = celsius

    @classmethod
    def from_f(cls, f):
        return cls((f - 32) * 5 / 9)

    @staticmethod
    def is_valid(c):
        return c >= -273.15

    @property
    def celsius(self):
        return self._c

    @celsius.setter
    def celsius(self, v):
        if not Temp.is_valid(v):
            raise ValueError("絶対零度より低い")
        self._c = v

    @property
    def fahrenheit(self):
        return self._c * 9 / 5 + 32

t = Temp.from_f(212)
print(t.celsius, t.fahrenheit, Temp.is_valid(-300))
t.celsius = 25
print(t.fahrenheit)
try:
    t.celsius = -300
except ValueError as e:
    print("ValueError:", e)
try:
    t.fahrenheit = 1
except AttributeError as e:
    print("AttributeError")
```

```text
100.0 212.0 False
77.0
ValueError: 絶対零度より低い
AttributeError
```

- `@property` は、メソッドを**属性のように（括弧なしで）読める**ようにする。`@名前.setter` を付けると、代入時の検証もできる。setter を定義しなければ**読み取り専用**になり、代入は `AttributeError`。
- 内部の値を `_c` のように**先頭に `_` を付けて**持つのは、「外から直接触らないで」という**慣習**。

### 名前マングリング（`__名前`）

名前が **`__`（アンダースコア2つ）で始まり、2つ以上で終わらない**と、クラスの中では `_クラス名__名前` に**名前が書き換えられる**。サブクラスと偶然名前が重なるのを防ぐ仕組みで、**厳密な非公開ではない**。

```python
class Account:
    def __init__(self):
        self.__balance = 100
        self._hint = "慣習の非公開"

    def show(self):
        return self.__balance

class Sub(Account):
    def __init__(self):
        super().__init__()
        self.__balance = -1

a = Account()
print(a.show(), a.__dict__)
try:
    a.__balance
except AttributeError as e:
    print("AttributeError")
print(a._Account__balance, Sub().show(), sorted(Sub().__dict__))
```

```text
100 {'_Account__balance': 100, '_hint': '慣習の非公開'}
AttributeError
100 100 ['_Account__balance', '_Sub__balance', '_hint']
```

`__balance` は `_Account__balance` として保存されるので、`a.__balance` では見つからないが、変形後の名前を書けばアクセスできる。サブクラスの `__balance`（`_Sub__balance`）は別の属性になり、親の `show()` に影響しない。

---

## 4. イントロスペクション

オブジェクトやクラスの**中身を実行時に調べる**ことを**イントロスペクション**という。

```python
class Base:
    pass

class Child(Base):
    """子クラス。"""
    x = 1
    def m(self):
        pass

c = Child()
print(hasattr(c, "x"), hasattr(c, "nope"), getattr(c, "x"), getattr(c, "nope", "既定"))
setattr(c, "y", 5)
print(c.y, vars(c), hasattr(c, "m"), callable(c.m))
delattr(c, "y")
print(isinstance(c, Child), isinstance(c, Base), isinstance(c, object), isinstance(3, (int, float)))
print(issubclass(Child, Base), type(c) is Child, type(c) is Base, isinstance(True, int))
print(Child.__name__, Child.__module__, Child.__bases__, Child.__mro__[-1].__name__, Child.__doc__)
print("x" in dir(c), [n for n in dir(Child) if not n.startswith("__")])
```

```text
True False 1 既定
5 {'y': 5} True True
True True True True
True True False True
Child __main__ (<class '__main__.Base'>,) object 子クラス。
True ['m', 'x']
```

| 道具 | 内容 |
| --- | --- |
| `hasattr(o, "名前")` / `getattr(o, "名前"[, 既定値])` / `setattr` / `delattr` | 属性の有無・取得（既定値を渡せば無くてもエラーにならない）・設定・削除 |
| `type(o)` / `isinstance(o, 型)` / `issubclass(A, B)` | 型の取得 / 型の判定（**サブクラスも含む**） / クラスの継承関係 |
| `dir(o)` / `vars(o)`（`o.__dict__`） | 使える名前の一覧（継承分を含む） / そのオブジェクトの属性の辞書 |
| `__name__` / `__module__` / `__bases__` / `__mro__` | クラス（や関数・モジュール）の名前 / 定義されたモジュール名 / **直接の親クラスのタプル** / 解決順序 |
| `callable(o)` | 呼び出せるか |

- `isinstance` は**サブクラスのインスタンスにも真**。**型の完全一致**を調べるなら `type(x) is Child` だが、ふつうは `isinstance` を使う（`isinstance(True, int)` は `True`）。
- **属性の探索順序**（`obj.名前`）: ①クラス（MRO の順）にある**データ記述子**（`property` のように `__set__` を持つもの） → ②インスタンスの `__dict__` → ③クラス（MRO の順）にあるメソッドやクラス変数 → ④どれにも無ければ `__getattr__` が定義されていればそれ、なければ `AttributeError`。`property` は `__dict__` より強く、通常のメソッドやクラス変数は `__dict__` に負ける。

```python
class A:
    @property
    def p(self):
        return "property"
    def m(self):
        return "method"

a = A()
a.__dict__["p"] = "inst p"
a.__dict__["m"] = "inst m"
print(a.p, a.m)
```

```text
property inst m
```

---

## 5. 継承とポリモーフィズム

**継承**は、既存のクラス（**親**・基底クラス）の属性とメソッドを引き継いだ新しいクラス（**子**・サブクラス）を作ること。共通部分の**再利用**と、**特殊化**（親を専門的にする）のために使う。子で同じ名前のメソッドを定義すると、**上書き**（オーバーライド）になる。

```python
class Animal:
    def __init__(self, name):
        self.name = name
    def speak(self):
        return "..."
    def intro(self):
        return f"{self.name} は {self.speak()}"

class Dog(Animal):
    def speak(self):
        return "ワン"

class Cat(Animal):
    def __init__(self, name, indoor=True):
        super().__init__(name)
        self.indoor = indoor
    def speak(self):
        return "ニャー"
    def intro(self):
        return super().intro() + ("（室内）" if self.indoor else "（外）")

for a in (Animal("何か"), Dog("ポチ"), Cat("タマ"), Cat("ミケ", indoor=False)):
    print(a.intro())
print(issubclass(Cat, Animal), isinstance(Cat("x"), Dog), Cat.__bases__[0].__name__)
```

```text
何か は ...
ポチ は ワン
タマ は ニャー（室内）
ミケ は ニャー（外）
True False Animal
```

- `super()` は、**親クラスのメソッド**を呼ぶ（`super().__init__(name)` で親の初期化）。子が `__init__` を定義すると親の `__init__` は**自動では呼ばれない**ので、必要なら呼ぶ。
- **ポリモーフィズム（多態性）**: 同じメソッド呼び出し（`a.intro()` と `a.speak()`）が、**オブジェクトの実際のクラスによって違う動き**になる。呼び出し側は、具体的なクラスを知らなくてよい。
- **抽象化**: 使う側には「何ができるか」だけを見せ、内部の実装を隠す。親クラスは共通の窓口を定め、子が中身を決める。**`abc.ABC` と `@abstractmethod`** を使うと、子が実装しないとインスタンスを作れなくなる。

```python
from abc import ABC, abstractmethod

class Shape(ABC):
    @abstractmethod
    def area(self):
        ...

class Sq(Shape):
    def __init__(self, s):
        self.s = s
    def area(self):
        return self.s ** 2

try:
    Shape()
except TypeError as e:
    print("TypeError")
print(Sq(3).area())
```

```text
TypeError
9
```

### 多重継承と MRO

クラスは**複数の親**を持てる（多重継承）。親が共通の祖先を持つ**ひし形（ダイヤモンド）**では、同じ祖先が2回呼ばれないよう、**メソッド解決順序（MRO、C3 線形化）**が決まる。`クラス.__mro__` で見られる。

```python
class A:
    def who(self):
        return ["A"]

class B(A):
    def who(self):
        return ["B"] + super().who()

class C(A):
    def who(self):
        return ["C"] + super().who()

class D(B, C):
    def who(self):
        return ["D"] + super().who()

print([k.__name__ for k in D.__mro__])
print(D().who())
print(C().who())
try:
    class Bad(A, B):
        pass
except TypeError as e:
    print("TypeError:", str(e).startswith("Cannot create a consistent method resolution"))
```

```text
['D', 'B', 'C', 'A', 'object']
['D', 'B', 'C', 'A']
['C', 'A']
TypeError: True
```

- MRO は、**子が親より先**、**`class D(B, C)` の左のクラスが右より先**、という順序を守りつつ、祖先は**最後に1回だけ**並ぶ。`D` の MRO は `D → B → C → A → object`。
- **`super()` は「親」ではなく「MRO の次のクラス」**を指す。だから、`B` の `super().who()` は、`D` から呼ばれたときは `C` に進む（`A` ではない）。各クラスが `super()` を使うと、全員が1回ずつ呼ばれる（**協調的な多重継承**）。
- 矛盾した順序（`class Bad(A, B)`: 祖先 `A` が子 `B` より前）は作れず `TypeError`。

---

## 6. 特殊メソッド

名前が `__...__` の**特殊メソッド**（ダンダーメソッド）を定義すると、組み込みの演算や関数がそのクラスで使える。直接呼ばず、**対応する構文**から呼ばれる。

| 特殊メソッド | 呼ばれる場面 |
| --- | --- |
| `__init__(self, ...)` | インスタンスの初期化（`クラス(...)`） |
| `__str__` / `__repr__` | `str(x)`・`print(x)` / `repr(x)`・デバッグ表示（`__str__` が無ければ `__repr__`） |
| `__eq__` `__lt__` など | `==` `<` など |
| `__hash__` | `hash(x)`・辞書のキー・集合の要素 |
| `__len__` `__getitem__` `__contains__` | `len(x)`・`x[i]`・`in` |
| `__iter__` `__next__` | `for`（第6章） |
| `__call__` | `x(...)`（インスタンスを関数のように呼ぶ） |
| `__add__` など | `+` など演算子 |
| `__bool__` | 真偽値の判定（無ければ `__len__`） |

```python
class Vec:
    def __init__(self, x, y):
        self.x, self.y = x, y
    def __repr__(self):
        return f"Vec({self.x}, {self.y})"
    def __str__(self):
        return f"<{self.x}, {self.y}>"
    def __eq__(self, other):
        if not isinstance(other, Vec):
            return NotImplemented
        return (self.x, self.y) == (other.x, other.y)
    def __hash__(self):
        return hash((self.x, self.y))
    def __add__(self, other):
        return Vec(self.x + other.x, self.y + other.y)
    def __len__(self):
        return 2
    def __getitem__(self, i):
        return (self.x, self.y)[i]
    def __bool__(self):
        return self.x != 0 or self.y != 0
    def __call__(self, k):
        return Vec(self.x * k, self.y * k)

v = Vec(1, 2)
print(v, repr(v), [v], f"{v}", v + Vec(3, 4), v == Vec(1, 2), v != Vec(0, 0), v == (1, 2))
print(len(v), v[0], list(v), bool(Vec(0, 0)), v(3), {v: "a"}[Vec(1, 2)], len({v, Vec(1, 2)}))
```

```text
<1, 2> Vec(1, 2) [Vec(1, 2)] <1, 2> <4, 6> True True False
2 1 [1, 2] False <3, 6> a 1
```

- **`__str__`** は読み手向けの表示（`print`・`f"{x}"`）、**`__repr__`** は**開発者向けの明確な表現**（リストの中や対話モードの表示）。`__repr__` だけ定義しておけば、`str()` もそれを使う。
- **クラスで `__eq__` だけを定義して `__hash__` を定義しないと、`__hash__` は暗黙に `None` になり、ハッシュ不能になる**（親から `__hash__` を継承していても同じ）。辞書のキーにするなら、等しいものが同じハッシュになるよう `__hash__` も定義する。
- 比較できない相手には `NotImplemented` を返す（`False` を返すのでなく）。
- `len(x)` や `x + y` などの構文から呼ばれる特殊メソッドは、**インスタンスではなくクラスから**探される。インスタンスの `__dict__` に `__len__` を入れても、`len(x)` は使わない（`x.__len__()` と直接書けば使われる）。

```python
class NoHash:
    def __eq__(self, other):
        return True

try:
    hash(NoHash())
except TypeError as e:
    print("TypeError:", e)
```

```text
TypeError: unhashable type: 'NoHash'
```

---

## 7. 初期化のパターンと dataclass

**初期化**（`__init__`）では、引数の検証・既定値・親の初期化を行う。不正な引数は `ValueError` などで拒否し、**途中までできた壊れたオブジェクト**を作らない。

```python
class Account:
    def __init__(self, owner, balance=0, tags=None):
        if not owner:
            raise ValueError("owner は必須")
        if balance < 0:
            raise ValueError("balance は 0 以上")
        self.owner = owner
        self.balance = balance
        self.tags = [] if tags is None else list(tags)

print(Account("A").tags, Account("B", 10, ["vip"]).tags)
try:
    Account("", 5)
except ValueError as e:
    print("ValueError:", e)
```

```text
[] ['vip']
ValueError: owner は必須
```

既定値に `tags=[]` と書くと、全インスタンスで1つのリストを共有してしまう（第5章）。`None` を使って、中で新しく作る。

**`dataclass`**（3.7 で追加）は、「データを持つだけのクラス」の `__init__` `__repr__` `__eq__` を、**注釈付きのクラス変数から自動で作る**。

```python
from dataclasses import dataclass, field

@dataclass
class Item:
    name: str
    price: int = 0
    tags: list = field(default_factory=list)

@dataclass(frozen=True, order=True)
class Point:
    x: int
    y: int

i = Item("pen", 100)
print(i, i == Item("pen", 100), Item("a").tags is Item("a").tags)
p = Point(1, 2)
print(p, p < Point(1, 3), hash(p) == hash(Point(1, 2)))
try:
    p.x = 5
except Exception as e:
    print(type(e).__name__)
try:
    @dataclass
    class Bad:
        xs: list = []
except ValueError as e:
    print("ValueError:", str(e)[:40])
```

```text
Item(name='pen', price=100, tags=[]) True False
Point(x=1, y=2) True True
FrozenInstanceError
ValueError: mutable default <class 'list'> for field
```

- フィールドは `名前: 型 = 既定値` の形で並べ、並びの順に `__init__` の引数になる。**可変な既定値は直接書けず**（`ValueError`）、`field(default_factory=list)` を使う。
- `frozen=True` は変更不可（代入は `FrozenInstanceError`）にし、`__hash__` も作る。`order=True` は `<` などの比較を作る。`slots=True` と `kw_only=True` は **3.10** で追加された。

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| メソッドを定義するとき `self` を書かない | 呼び出しで引数の数が合わず `TypeError`。第1引数は `self` |
| `a.total = 1` でクラス変数が変わる | **インスタンスに新しい属性**ができるだけ。クラス変数は `クラス名.変数` で書き換える |
| リストのクラス変数を `self.xs.append` | 全インスタンスで**共有**される。`__init__` で `self.xs = []` |
| `__init__` の中の可変な既定値 `tags=[]` | 全インスタンスで共有（第5章）。`None` を使う |
| 子で `__init__` を定義すれば親のも動く | 動かない。`super().__init__()` を呼ぶ |
| `super()` は親クラスを指す | **MRO の次のクラス**。多重継承では親の兄弟に進む |
| `__eq__` だけ定義して辞書のキーに使う | `__hash__` が `None` になり `TypeError`。両方定義する |
| `==` で同じ値のインスタンスが等しい | 既定は同一性。`__eq__` を定義するか `dataclass` |
| `__x` が本当に隠れる | `_Class__x` に名前が変わるだけ。**非公開の慣習**は `_x` |
| `type(x) == T` で型判定 | サブクラスを区別してしまう。`isinstance(x, T)` |
| `isinstance(True, int)` は偽 | **真**（`bool` は `int` の子） |
| `__str__` と `__repr__` は同じ | 前者は表示用、後者は明確な表現。リストの中では `__repr__` が使われる |
| `@dataclass` で `xs: list = []` | `ValueError`。`field(default_factory=list)` |
| `@property` に代入できる | setter を定義しないと `AttributeError` |
| 属性を後から足せるのは悪くない | タイプミスで新しい属性ができてもエラーにならない（`self.nmae = ...`）。気になる場合は `__slots__` や `dataclass(slots=True)` |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| クラス定義・クラスオブジェクト・インスタンス・クラス変数とインスタンス変数・名前マングリング | <https://docs.python.org/3/tutorial/classes.html> |
| データモデル（特殊メソッド・`__eq__` と `__hash__` の関係・属性の探索） | <https://docs.python.org/3/reference/datamodel.html> |
| `class` 文・`super()` | <https://docs.python.org/3/reference/compound_stmts.html#class-definitions> ・ <https://docs.python.org/3/library/functions.html#super> |
| メソッド解決順序（C3 線形化） | <https://docs.python.org/3/howto/mro.html> |
| `hasattr` `getattr` `setattr` `isinstance` `issubclass` `vars` `dir` `property` `classmethod` `staticmethod` | <https://docs.python.org/3/library/functions.html> |
| `__name__` `__module__` `__bases__` `__mro__` | <https://docs.python.org/3/library/stdtypes.html#special-attributes> |
| 抽象基底クラス | <https://docs.python.org/3/library/abc.html> |
| `dataclass`・`slots`・`kw_only`（3.10） | <https://docs.python.org/3/library/dataclasses.html> ・ <https://peps.python.org/pep-0557/> |
| 属性の探索順序（データ記述子・インスタンスの辞書・非データ記述子・クラス変数）・特殊メソッドはクラスから探される | <https://docs.python.org/3/howto/descriptor.html#invocation-from-an-instance> ・ <https://docs.python.org/3/reference/datamodel.html#special-method-lookup> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
