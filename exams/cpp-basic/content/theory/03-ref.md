---
title: 参照と関数（参照・オーバーロード・既定引数・演算子オーバーロード）
order: 3
field: 参照と関数
desc: 左辺値参照と const 参照、引数の渡し方、ぶら下がり参照、オーバーロード解決、既定引数、配列への参照、引数の評価順序、構造化束縛、演算子オーバーロード、nodiscard
---

# 参照と関数（参照・オーバーロード・既定引数・演算子オーバーロード）

この章が終わると、次のことができる。

- **参照**（`T &`・`const T &`）の性質と、ポインタとの違いを説明できる。
- 引数を**値・参照・const 参照**のどれで渡すか判断できる。
- **ぶら下がり参照**（寿命が尽きたものを指す参照）を作る書き方を見抜ける。
- **オーバーロード解決**と**既定引数**の規則を説明できる。
- **関数の引数の評価順序は未規定**であること（g++ と clang++ で違った）を知っている。
- `operator+`・`operator<<` を書ける。

教材全体での比重は **8%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`、x86-64 Linux（LP64）。メモリの誤りを見せる例は `-g -fsanitize=address,undefined` も付けた。右辺値参照（`T &&`）とムーブは 5 章。

---

## 1. 参照

**参照は、既存のオブジェクトの別名**。宣言は `T &r = obj;`。ポインタと違って、次の性質がある。

- **宣言と同時に初期化する**（空の参照は無い）。
- **付け替えられない**。`r = z;` は `r` が指す先（元の変数）への**代入**であって、別のものを指すようにはならない。
- 使うときに `*` や `&` は要らない（`r` と書けば、指す先の値）。

```cpp
#include <iostream>
#include <string>

void swap_int(int &a, int &b) { int t = a; a = b; b = t; }
std::string make() { return "temp"; }

int main() {
    int x = 1, y = 2;
    swap_int(x, y);              // 呼び出し側は & を付けない
    std::cout << x << ' ' << y << '\n';
    int &r = x;
    int z = 99;
    r = z;                       // 付け替えではなく、x への代入
    std::cout << x << ' ' << (&r == &x) << '\n';
    const std::string &s = make();   // 一時オブジェクトを const 参照が延命する
    std::cout << s << '\n';
}
```

```text
2 1
99 1
temp
```

- **`const T &` は右辺値（一時オブジェクト）にも束縛でき、その寿命を参照の寿命まで延ばす**（`[class.temporary]`（N4861／N4950 とも 6.7.7））。`T &`（非 const）は右辺値に束縛できない。
- **ポインタとの使い分け**: 「無い」を表したい・付け替えたい・コンテナに入れたいならポインタ（または 10 章のスマートポインタ）。「必ずある」引数・戻り値には参照。

### 1-1. 引数の渡し方

| 渡し方 | 書き方 | 使いどころ |
| --- | --- | --- |
| 値 | `f(T x)` | 小さい型（`int`・`double`）。呼び出し先で変更してよい（コピーに対して） |
| const 参照 | `f(const T &x)` | **読むだけの大きな型**（`std::string`・`std::vector`）。コピーを避ける |
| 参照 | `f(T &x)` | 呼び出し元を変更する（出力引数） |
| ポインタ | `f(T *p)` | 「無い」を許す。呼び出し側に `&` が見える |

```cpp
#include <iostream>

struct Noisy {
    Noisy() { std::cout << "ctor\n"; }
    Noisy(const Noisy &) { std::cout << "copy\n"; }
};
void by_value(Noisy) {}
void by_ref(const Noisy &) {}
Noisy make() { return Noisy(); }

int main() {
    Noisy n;
    by_value(n);
    by_ref(n);
    Noisy m = make();
    (void)m;
}
```

```text
ctor
copy
ctor
```

- 値渡しは**コピーコンストラクタを呼ぶ**（`copy`）。const 参照は呼ばない。
- `make()` が一時オブジェクトを返して `m` を初期化する所は、**C++17 から省略が義務**（コピーもムーブも起きない）。出力は `ctor` が 1 回（`m` の分）だけ（`[dcl.init.general]`（N4861 —／N4950 9.4.1）・`[class.copy.elision]`（N4861 11.10.5／N4950 11.9.6））。

### 1-2. ぶら下がり参照

**ローカル変数への参照を返す**と、関数を出た時点で寿命が尽きる。**一時オブジェクトを受け取って、そのまま参照で返す**関数も、受け取った側の参照がぶら下がる。

```cpp diffcc diag
int &f() {
    int x = 1;
    return x;
}
int main() { return f(); }
```

```text
[g++ 15.3.0]
main.cpp:3:12: warning: reference to local variable 'x' returned [-Wreturn-local-addr]
[clang++ 21.1.8]
main.cpp:3:12: warning: reference to stack memory associated with local variable 'x' returned [-Wreturn-stack-address]
```

```cpp warn san
#include <iostream>
#include <string>

const std::string &id(const std::string &s) { return s; }

int main() {
    const std::string &r = id(std::string("hello world, this is long"));
    std::cout << r << '\n';           // 一時オブジェクトは行末で消えている
}
```

```text
ERROR: AddressSanitizer: heap-use-after-free
```

- 1 つ目は g++ も clang++ も警告した（`-Wreturn-local-addr`／`-Wreturn-stack-address`）。**警告で通る**ので見落としやすい。使えば未定義動作。
- 2 つ目は延命されない。**延命されるのは、一時オブジェクト（またはそのメンバ・配列の要素。`const std::string &r = mk().m;` や、参照メンバを持つ集成体の `R r{std::string("…")};`）に直接束縛したときだけ**で、関数を一度経由して返ってきた参照は延命されない。`R r(std::string("…"));` のような丸括弧の初期化（C++20 の集成体の丸括弧初期化）や、コンストラクタに渡した一時オブジェクトを参照メンバに保存した場合も延命されない（ASan が g++・clang++ とも use-after-free 系を報告した）。g++ は `-Wdangling-reference` で警告し、AddressSanitizer は `heap-use-after-free` を報告した（長い文字列はヒープに置かれるため。短い文字列だとスタックに置かれ、g++ で試すと `stack-use-after-scope` の報告だった）。

---

## 2. オーバーロード

C++ では**同じ名前の関数を、引数の型で区別して複数定義できる**（C にはできない）。呼び出しでは、**引数の型に最もよく合う**ものが選ばれる（`[over.match]`（N4861 12.4／N4950 12.2））。**戻り値の型は区別に使えない**。

```cpp
#include <iostream>

void f(int) { std::cout << "int\n"; }
void f(long) { std::cout << "long\n"; }
void f(double) { std::cout << "double\n"; }
void f(const char *) { std::cout << "cstr\n"; }
void f(bool) { std::cout << "bool\n"; }

int main() {
    f(1); f(1L); f(1.0f); f('a'); f(short{1}); f("s");
    f(nullptr == nullptr);
}
```

```text
int
long
double
int
int
cstr
bool
```

- 完全一致が最優先。次に**昇格**（`char`・`short` → `int`、`float` → `double`）、その次に**変換**（`int` → `long`・`double`、整数 → `bool`）。`f(1.0f)` は昇格で `f(double)`、`f('a')` は `f(int)`。
- 昇格より変換が劣ることが、`f(bool)` に勝手に落ちない理由。

```cpp diffcc diag
void f(int) {}
void f(long) {}
void f(double) {}
int main() { f(1u); }
```

```text
[g++ 15.3.0]
main.cpp:4:15: error: call of overloaded 'f(unsigned int)' is ambiguous
[clang++ 21.1.8]
main.cpp:4:14: error: call to 'f' is ambiguous
```

- `unsigned int` は `int`・`long`・`double` のどれへも「変換」で優劣がつかず、**あいまい**でエラー（g++・clang++ とも）。`static_cast` などで型を合わせる。
- オーバーロードは**名前空間・スコープごと**に探される（`using` や ADL が絡むと意外な関数が選ばれる。1 章）。メンバ関数の `const` の有無もオーバーロードになる（4 章）。

### 2-1. 既定引数

引数に**既定値**を付けられる。**後ろの引数から**連続して付ける。**呼び出しのたびに式が評価される**。

```cpp
#include <iostream>

int area(int w, int h = 2, int d = 1) { return w * h * d; }

int counter = 0;
int next() { return ++counter; }
int g(int a = next()) { return a; }

int main() {
    std::cout << area(3) << ' ' << area(3, 4) << ' ' << area(3, 4, 5) << '\n';
    std::cout << g() << g() << g(7) << '\n';
}
```

```text
6 12 60
127
```

- 既定値は**宣言に 1 回だけ**書く（ヘッダに書き、定義側には書かない。再度書くとエラー。`[dcl.fct.default]`（N4861 9.3.3.6／N4950 9.3.4.7））。
- オーバーロードと併用すると、`f(int)` と `f(int, int = 0)` のように**あいまいになる**組み合わせが作れる。**どちらかにする**。
- 仮想関数の既定引数は、**静的な型**で決まる（6 章）。

---

## 3. 配列と引数

C と同じく、配列を引数にすると**先頭へのポインタ**になり、大きさが消える（`sizeof` がポインタの大きさ）。C++ は**配列への参照**を引数にできて、テンプレートと組み合わせると大きさが推論される。

```cpp warn
#include <iostream>

template <std::size_t N>
std::size_t len(const int (&)[N]) { return N; }

std::size_t ptr_size(const int a[3]) { return sizeof a; }   // 仮引数の配列はポインタ

int main() {
    int a[5] = {};
    std::cout << sizeof a << ' ' << len(a) << ' ' << ptr_size(a) << '\n';
}
```

```text
20 5 8
```

- `ptr_size` の `sizeof a` は 8（ポインタ）。どちらのコンパイラも警告する（`-Wsizeof-array-argument`）。
- 実際には**配列を直接渡すより `std::span`（C++20）・`std::vector`・`std::array`** を使う（8 章）。

---

## 4. 引数の評価順序

**関数の引数の評価順序は未規定**（どちらを先に評価してもよく、実装が決める。`[intro.execution]`（N4861／N4950 とも 6.9.1）・`[expr.call]`（N4861 7.6.1.2／N4950 7.6.1.3））。C++17 で、`<<`・`>>`・`.`・`->`・`[]` などは**左のオペランドが先**、代入（`=`・`+=` など）は**右辺が先**と決まった。**関数の引数は決まっていない**。

```cpp diffcc
#include <iostream>

int f(const char *s) { std::cout << s << ' '; return 0; }
int add(int, int) { return 0; }

int main() {
    add(f("a"), f("b"));
    std::cout << '\n';
    std::cout << f("c") << f("d") << '\n';
}
```

```text
[g++ 15.3.0]
b a 
c 0d 0
[clang++ 21.1.8]
a b 
c 0d 0
```

- 1 行目：g++ は `b a`、clang++ は `a b`（**どちらも規格に適合**する。結果を前提にしない）。
- 2 行目：`<<` の連鎖は C++17 から左から右に決まっている。出力の `c 0d 0` は、`f("c")` の出力、その戻り値の出力、`f("d")` の出力…の順（どちらのコンパイラも同じ）。
- **副作用のある式を、1 つの引数列に並べない**。

---

## 5. 複数の値を返す

C のように出力引数（ポインタ）を使わず、**構造体・`std::pair`・`std::tuple` を返し、構造化束縛（C++17）で受ける**。

```cpp
#include <iostream>
#include <utility>

struct DivMod { int q; int r; };
DivMod divmod(int a, int b) { return {a / b, a % b}; }

int main() {
    auto [q, r] = divmod(7, 2);
    auto [k, v] = std::pair{1, 'x'};
    std::cout << q << ' ' << r << ' ' << k << v << '\n';
}
```

```text
3 1 1x
```

---

## 6. 演算子オーバーロード

`operator+`・`operator==`・`operator<<` などは**普通の関数に演算子の名前を付けたもの**。自分のクラスに意味のある演算子を定義できる。**新しい演算子は作れず**、組み込みの型だけの演算子の再定義もできない。

```cpp
#include <iostream>

struct Point {
    int x, y;
    bool operator==(const Point &) const = default;     // C++20：メンバごとの比較
};
Point operator+(const Point &a, const Point &b) { return {a.x + b.x, a.y + b.y}; }
std::ostream &operator<<(std::ostream &os, const Point &p) { return os << '(' << p.x << ',' << p.y << ')'; }

int main() {
    Point a{1, 2}, b{3, 4};
    std::cout << a + b << ' ' << (a == b) << ' ' << (a == Point{1, 2}) << '\n';
}
```

```text
(4,6) 0 1
```

- `operator<<` は**左の引数がストリーム**で、`std::ostream` に自分でメンバを足せないので、非メンバで書く。`os` を返すから `<<` が連鎖できる。
- 演算子は**組み込みの意味に近づける**（`+` で減算しない）。`&&`・`||`・`,` の再定義は、組み込みの短絡評価・順序を失うので避ける。
- C++20 では `==` と `<=>` を `= default` にでき、`!=`・`<` などが自動で使える（1 章の例）。

---

## 7. `nodiscard` と戻り値

戻り値を**無視してはいけない**関数に、属性 `nodiscard`（C++17）を付けると、無視した呼び出しが**警告**になる。エラーの戻り値を無視する事故を防ぐ。属性は角括弧を 2 つ重ねて書く（本文ではコードの中だけに書く）。

```cpp diagsev
#include <vector>
[[nodiscard]] int parse(const char *) { return 1; }
int main() {
    std::vector<int> v;
    parse("1");
    v.empty();
    return 0;
}
```

```text
main.cpp:5:10: warning: ignoring return value of 'int parse(const char*)', declared with attribute 'nodiscard' [-Wunused-result]
main.cpp:6:12: warning: ignoring return value of 'constexpr bool std::vector<_Tp, _Alloc>::empty() const [with _Tp = int; _Alloc = std::allocator<int>]', declared with attribute 'nodiscard' [-Wunused-result]
```

- g++ も clang++ も警告する（`-Wunused-result`）。
- 標準ライブラリでは、`std::vector::empty()` などに付いている（`empty()` を `clear()` と間違える事故を拾う。この環境の g++・clang++ とも、上の例の `v.empty();` に警告した）。

---

## 8. 判断の型

| 状況 | 判断 |
| --- | --- |
| 小さな型を読むだけ | 値渡し |
| 大きな型を読むだけ | `const T &`（`std::string_view`・`std::span` も候補。8 章） |
| 呼び出し元の変数を書き換える | `T &`（または戻り値で返す） |
| 「無い」を表したい | ポインタ（所有しないなら生ポインタでよい） |
| 複数の値を返す | 構造体か `std::pair`、構造化束縛で受ける |
| 引数の型が違う同じ操作 | オーバーロード（または 7 章のテンプレート） |
| 省略できる引数 | 既定引数（ヘッダの宣言に 1 回） |
| 戻り値を無視してほしくない | `nodiscard` |
| 引数に副作用のある式 | 別の文に分ける（評価順は未規定） |

## 9. 落としやすい点

1. **ローカル変数・一時オブジェクトへの参照を返す**。警告を放置しない。
2. **関数を経由した const 参照は延命されない**（`const std::string &r = id(std::string("…"));`）。
3. **`T &` は右辺値に束縛できない**。`const T &` は可能。
4. **参照は付け替えられない**。`r = z;` は代入。
5. **オーバーロードのあいまい**（`unsigned` → `int`／`long`／`double`）。
6. **既定引数は宣言に 1 回**。ヘッダと定義の両方に書くとエラー。
7. **既定引数と仮想関数**（静的な型で決まる。6 章）。
8. **引数の評価順序は未規定**（g++ と clang++ で逆だった）。
9. **配列引数の `sizeof`** はポインタの大きさ。
10. **`nodiscard` の戻り値を無視**する。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 参照は初期化が必須で付け替えられない | `[dcl.ref]`（N4861 9.3.3.2／N4950 9.3.4.3）。実行：1 節の例（`x` が 99、`&r == &x`） |
| const 参照は一時オブジェクトを延命する | `[class.temporary]`（N4861／N4950 とも 6.7.7）。実行：1 節の例（`temp`） |
| 値渡しはコピーを作る。プリ値からの初期化は省略が義務（C++17） | `[class.copy.elision]`（N4861 11.10.5／N4950 11.9.6）・`[dcl.init.general]`（N4861 —／N4950 9.4.1）。実行：1-1 の例（`ctor copy ctor`） |
| ローカル変数への参照の返却は未定義動作の元（診断は警告で通る） | `[basic.life]`（N4861／N4950 とも 6.7.3）・`[stmt.return]`（N4861 8.7.3／N4950 8.7.4）。実行：1-2 の `diffcc`（`-Wreturn-local-addr`／`-Wreturn-stack-address`） |
| 関数を経由した参照は延命されない | `[class.temporary]`（N4861／N4950 とも 6.7.7）。実行：1-2 の ASan（`heap-use-after-free`）と g++ の `-Wdangling-reference` |
| オーバーロード解決：完全一致・昇格・変換、あいまいはエラー | `[over.match]`（N4861 12.4／N4950 12.2）・`[over.ics.rank]`（N4861 12.4.3.2／N4950 12.2.4.3）。実行：2 節の 2 つの例 |
| 既定引数は後ろから・宣言に 1 回・呼び出しごとに評価 | `[dcl.fct.default]`（N4861 9.3.3.6／N4950 9.3.4.7）。実行：2-1 の例（`6 12 60`／`127`） |
| 配列引数はポインタに調整される。配列への参照は大きさを保つ | `[dcl.fct]`（N4861 9.3.3.5／N4950 9.3.4.6）・`[dcl.ref]`（N4861 9.3.3.2／N4950 9.3.4.3）。実行：3 節の例（`20 5 8`、`-Wsizeof-array-argument`） |
| 関数の引数の評価順序は未規定（g++ と clang++ で逆）。`<<` は C++17 から左から右 | `[intro.execution]`（N4861／N4950 とも 6.9.1）・`[expr.call]`（N4861 7.6.1.2／N4950 7.6.1.3）・`[expr.shift]`（N4861／N4950 とも 7.6.7）。実行：4 節の `diffcc`（**処理系で違う**） |
| 構造化束縛（C++17） | `[dcl.struct.bind]`（N4861／N4950 とも 9.6）。実行：5 節の例 |
| 演算子オーバーロード、`operator==` の `= default`（C++20） | `[over.oper]`（N4861 12.6／N4950 12.4）・`[class.compare.default]`（N4861 11.11.1／N4950 11.10.1）。実行：6 節の例 |
| `nodiscard` は無視した呼び出しの診断を促す | `[dcl.attr.nodiscard]`（N4861 9.12.8／N4950 9.12.9）。実行：7 節の `diagsev`（警告） |
