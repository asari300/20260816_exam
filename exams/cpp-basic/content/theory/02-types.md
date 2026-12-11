---
title: 型と初期化（一様初期化・auto・縮小変換・const と constexpr）
order: 2
field: 型と初期化
desc: 初期化の種類（コピー・直接・リスト・値・既定）、未初期化、縮小変換、最も困った構文解析、auto と decltype、enum class と nullptr、キャスト、const と constexpr
---

# 型と初期化（一様初期化・auto・縮小変換・const と constexpr）

この章が終わると、次のことができる。

- C++ の**初期化の種類**（`=`・`()`・`{}`・`{}` の空）を使い分け、`{}` が `initializer_list` を優先する罠を避けられる。
- **縮小変換**（narrowing）が `{}` で禁じられること、g++ と clang++ で診断の重さが違うことを説明できる。
- **最も困った構文解析**（most vexing parse）を見抜ける。
- `auto` が**参照と `const` を落とす**こと、`auto&`・`auto&&`・`decltype(auto)` の違いを言える。
- `enum class`・`nullptr` を使い、**`const` と `constexpr` と `constinit`** の違いを説明できる。

教材全体での比重は **8%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`、x86-64 Linux（LP64）。整数昇格・符号付きオーバーフローなど **C と同じ規則は `c-basic` を参照**。

---

## 1. 初期化の種類

C++ には初期化の書き方が 4 つある。

| 書き方 | 名前 | 注意 |
| --- | --- | --- |
| `int a = 1;` | コピー初期化 | `explicit` なコンストラクタは使えない（4 章） |
| `int b(2);` | 直接初期化 | 関数宣言と読まれることがある（下） |
| `int c{3};` | リスト初期化（一様初期化） | **縮小変換が禁止**。`initializer_list` が優先 |
| `int d{};` | 値初期化 | 0（または既定構築）で初期化される |

**初期化しない**（`int x;`）と、組み込み型は**不定値**になる。**不定値を読むのは未定義動作**（`[basic.indet]`（N4861／N4950 とも 6.7.4）。`unsigned char`・`std::byte` に限り例外）。静的記憶域期間の変数（グローバル・`static`）は**先にゼロで初期化**される。

```cpp diagsev
int main() {
    int x;
    return x;
}
```

```text
main.cpp:3:12: warning: 'x' is used uninitialized [-Wuninitialized]
```


```cpp diffcc diag
constexpr int f() {
    int x;
    return x;
}
constexpr int k = f();
int main() {}
```

```text
[g++ 15.3.0]
main.cpp:3:12: error: the value of 'x' is not usable in a constant expression
[clang++ 21.1.8]
main.cpp:3:12: warning: variable 'x' is uninitialized when used here [-Wuninitialized]
main.cpp:5:15: error: constexpr variable 'k' must be initialized by a constant expression
```


- 1 つ目：このように単純なら、g++ も clang++ も警告を出す（`-Wall` の `-Wuninitialized`）。**制御の流れが複雑になると警告は出なくなる**。診断が出ないことは安全の証拠ではない。
- 2 つ目：`constexpr` の中で未初期化の値を読むと、**コンパイル時に必ずエラー**になる（未定義動作の検出に使える）。

### 1-1. `{}` と `initializer_list`

`{}` による初期化では、**`std::initializer_list` を受けるコンストラクタが、他より優先**される。`std::vector<int> v(3, 1)` は「要素 1 を 3 個」、`v{3, 1}` は「要素 3 と 1 の 2 個」になる。

```cpp
#include <iostream>
#include <string>
#include <vector>

int main() {
    int d{};
    std::vector<int> v1(3, 1), v2{3, 1};
    std::string s1(3, 'x'), s2{3, 'x'};
    std::cout << d << ' ' << v1.size() << ' ' << v2.size() << ' ' << s1.size() << ' ' << s2.size() << '\n';
    auto a = {1, 2};          // std::initializer_list<int>
    auto b{1};                // int（C++17 以降）
    std::cout << sizeof(a) << ' ' << sizeof(b) << '\n';
}
```

```text
0 3 2 3 2
16 4
```


- `std::string s2{3, 'x'}` は `{char(3), 'x'}` の 2 文字になる（個数と文字の意味ではない）。**個数と値は `()` で渡す**。
- `auto a = {1, 2}` は `initializer_list<int>`（ポインタと長さで 16 バイト）。`auto b{1}` は **`int`**。規格が `int` と定めたのは C++17 で、それ以前の規則は `initializer_list` だった。**この環境のコンパイラは新しい規則を `-std=c++14` にも適用した**（下の例）。

```cpp std=c++14
#include <iostream>
int main() {
    auto b{1};
    std::cout << sizeof(b) << '\n';
}
```

```text
4
```

### 1-2. 最も困った構文解析（most vexing parse）

「関数宣言に読めるものは、関数宣言になる」（`[dcl.ambig.res]`（N4861 9.3.2／N4950 9.3.3））。引数の括弧に見える所が、実は**変数の宣言**だと読まれる。

```cpp warn
#include <iostream>
#include <type_traits>

struct T { T(int) {} };
struct W { W(T) {} int v = 1; };

int main() {
    int n = 3;
    W w(T(n));                // 関数 w の宣言：T 型の引数 n を取り W を返す
    W w2{T{n}};               // {} なら変数
    static_assert(std::is_function_v<decltype(w)>);
    static_assert(std::is_same_v<decltype(w2), W>);
    std::cout << w2.v << '\n';
}
```

```text
1
```


- g++ も clang++ も `-Wvexing-parse`（`-Wall` に入る）で警告した。**警告を読み、`{}` で初期化する**。
- 引数なしの `W w();` も関数宣言。**値初期化**したいなら `W w{};`。`W w;` は**既定初期化**で、組み込み型のメンバは不定値のまま（`struct S { int v; };` なら `S s{};` は `v` が 0、`S s;` は不定）。

---

## 2. 縮小変換（narrowing）

`{}` による初期化では、**値が変わるかもしれない暗黙の変換**（double → int、int → char、**定数でない int → float・double**、定数が収まらない場合）が**不適格**になる（`[dcl.init.list]`（N4861 9.4.4／N4950 9.4.5））。`=` ではただの暗黙変換なので通る。

```cpp diffcc diag
int main() {
    int n = 300;
    double d = 3.9;
    int a{d};
    char c{n};
    char e{300};
    unsigned u{-1};
    int ok{3};
    char f{65};
    (void)a; (void)c; (void)e; (void)u; (void)ok; (void)f;
}
```

```text
[g++ 15.3.0]
main.cpp:4:11: warning: narrowing conversion of 'd' from 'double' to 'int' [-Wnarrowing]
main.cpp:5:12: warning: narrowing conversion of 'n' from 'int' to 'char' [-Wnarrowing]
main.cpp:6:12: error: narrowing conversion of '300' from 'int' to 'char' [-Wnarrowing]
main.cpp:7:16: error: narrowing conversion of '-1' from 'int' to 'unsigned int' [-Wnarrowing]
[clang++ 21.1.8]
main.cpp:4:11: error: type 'double' cannot be narrowed to 'int' in initializer list [-Wc++11-narrowing]
main.cpp:5:12: error: non-constant-expression cannot be narrowed from type 'int' to 'char' in initializer list [-Wc++11-narrowing]
main.cpp:6:12: error: constant expression evaluates to 300 which cannot be narrowed to type 'char' [-Wc++11-narrowing]
main.cpp:7:16: error: constant expression evaluates to -1 which cannot be narrowed to type 'unsigned int' [-Wc++11-narrowing]
main.cpp:6:12: warning: implicit conversion from 'int' to 'char' changes value from 300 to 44 [-Wconstant-conversion]
```


- **g++ は、定数でない値の縮小（`d`・`n`）を警告に留めて通し、定数が収まらない場合（300・-1）はエラー**にした。**clang++ はすべてエラー**。規格はどちらも**診断を要求する不適格**で、g++ の警告も規格には適合する。**警告で通る処理系のコードは、別の処理系で通らない**。
- 収まる定数（`char f{65}`）は縮小ではない。`-Werror` を付けるか、**警告を残さない**。

---

## 3. `auto` と `decltype`

`auto` は初期化子から型を決める。**規則はテンプレート引数の推論（7 章）と同じ**で、**参照と最上位の `const` を落とす**（コピーになる）。

```cpp
#include <iostream>
#include <type_traits>
#include <vector>

int main() {
    int x = 1;
    const int cx = 2;
    int &rx = x;
    auto a = cx;              // int（const が落ちる）
    auto b = rx;              // int（参照が落ちる）
    auto &c = cx;             // const int &
    const auto &d = x;        // const int &
    auto &&e = x;             // int &（左辺値を渡すと左辺値参照）
    auto &&f = 3;             // int &&
    decltype(auto) g = (x);   // int &（括弧つきの名前は左辺値式）
    decltype(auto) h = x;     // int
    static_assert(std::is_same_v<decltype(a), int>);
    static_assert(std::is_same_v<decltype(b), int>);
    static_assert(std::is_same_v<decltype(c), const int &>);
    static_assert(std::is_same_v<decltype(d), const int &>);
    static_assert(std::is_same_v<decltype(e), int &>);
    static_assert(std::is_same_v<decltype(f), int &&>);
    static_assert(std::is_same_v<decltype(g), int &>);
    static_assert(std::is_same_v<decltype(h), int>);
    std::vector<bool> vb{true};
    auto bit = vb[0];         // bool ではなく、ビットを指す代理オブジェクト
    static_assert(!std::is_same_v<decltype(bit), bool>);
    a = 5; b = 6; e = 7; g = 8;
    std::cout << x << ' ' << cx << '\n';
}
```

```text
8 2
```


- `a`・`b` への代入は `x`・`cx` に**影響しない**（コピー）。`e`・`g` は参照なので `x` が 8 になった（出力は `8 2`）。
- `auto &&` は**転送参照**（7・5 章）。左辺値からは左辺値参照、右辺値からは右辺値参照になる。
- `decltype(式)` は、**名前だけの式**ならその宣言の型（参照・`const` も残る）。**それ以外の式**は値の種類で決まり、左辺値式なら `T &`、xvalue なら `T &&`、prvalue なら `T`（`decltype(*p)` は `int &`、`decltype(x + 0)` は `int`、`decltype((x))` は `int &`。`[dcl.type.decltype]`（N4861 9.2.8.4／N4950 9.2.9.5））。`decltype(auto)` は初期化子に `decltype` の規則を使う。**迷ったら `const auto &` か `auto`**。
- **`auto` で受けると、代理オブジェクトがコピーされる**ことがある（`vector<bool>` の `operator[]` は参照ではなく代理を返す。8 章）。

---

## 4. 基本の型と列挙・`nullptr`

| 型 | 備考 |
| --- | --- |
| `bool` | 組み込み。`true`／`false` |
| `char`・`signed char`・`unsigned char` | 3 つとも別の型。素の `char` の符号は処理系定義（この環境は符号付き） |
| `char8_t`（C++20）・`char16_t`・`char32_t`・`wchar_t` | 文字の型（`u8"…"` は C++20 から `char8_t` の配列） |
| `std::int32_t` など（`<cstdint>`） | 幅が決まった整数。`std::size_t` は大きさ・添字の型 |
| `std::byte`（C++17） | バイト列を表す列挙型。算術はできない |

```cpp
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <type_traits>

int main() {
    std::cout << sizeof(bool) << ' ' << sizeof(char) << ' ' << sizeof(wchar_t) << ' ' << sizeof(char8_t) << ' '
              << sizeof(char16_t) << ' ' << sizeof(char32_t) << ' ' << sizeof(short) << ' ' << sizeof(int)
              << ' ' << sizeof(long) << ' ' << sizeof(long long) << ' ' << sizeof(std::size_t) << '\n';
    std::cout << std::is_signed_v<char> << ' ' << std::is_same_v<std::int32_t, int> << '\n';
}
```

```text
1 1 4 1 2 4 2 4 8 8 8
1 1
```


- 大きさは **LP64 の結果**（`int` 4・`long` 8）。**規格が決めるのは最小の範囲と大小関係だけ**（処理系定義。`c-basic` 2 章）。`wchar_t` の 4 は Linux の話で、Windows では 2。

### 4-1. `enum class` と `nullptr`

C の `enum` は整数に暗黙変換され、名前が外側に漏れる。C++11 の **`enum class`（スコープ付き列挙）**は、名前が列挙の中に閉じ、**整数との暗黙変換が無い**。基底型を指定できる。**`nullptr`** は C++11 の空ポインタ定数で、整数 `0` と区別される。

```cpp
#include <iostream>

void f(int) { std::cout << "int\n"; }
void f(char *) { std::cout << "ptr\n"; }

enum class Color : unsigned char { Red = 1, Green };
enum Old { A, B };

int main() {
    f(0);
    f(nullptr);
    Color c = Color::Green;
    int n = static_cast<int>(c);
    int o = B;                  // 旧来の enum は暗黙に int になる
    std::cout << n << ' ' << o << ' ' << sizeof(Color) << '\n';
}
```

```text
int
ptr
2 1 1
```


```cpp diagsev
enum class Color { Red };
int main() {
    int n = Color::Red;
    Color c = 0;
    return n + (c == Color::Red);
}
```

```text
main.cpp:3:20: error: cannot convert 'Color' to 'int' in initialization
main.cpp:4:15: error: cannot convert 'int' to 'Color' in initialization
```


- `enum class` から `int`、`int` から `enum class` は**エラー**（`static_cast` を使う。C++23 には `std::to_underlying`）。
- `NULL` は整数の空ポインタ定数で、`nullptr` の代わりにならない。`f(NULL)` は、整数版にもポインタ版にも変換できて**あいまい**になった（下の例。g++・clang++ とも**エラー**）。`nullptr` を使う。

```cpp diffcc diag
#include <cstddef>
void f(int) {}
void f(char *) {}
int main() { f(NULL); }
```

```text
[g++ 15.3.0]
main.cpp:4:15: error: call of overloaded 'f(NULL)' is ambiguous
[clang++ 21.1.8]
main.cpp:4:14: error: call to 'f' is ambiguous
```


---

## 5. キャスト

C のキャスト `(T)x` は、**複数の意味を黙って選ぶ**。C++ は意図を名前にした 4 つのキャストを持ち、**`(T)x` は使わない**（`[expr.cast]`（N4861／N4950 とも 7.6.3）・`[expr.static.cast]`（N4861 7.6.1.8／N4950 7.6.1.9））。

| キャスト | 用途 |
| --- | --- |
| `static_cast<T>(x)` | 値の型の変換（`double` → `int`・基底クラスへ・`void *` から戻す） |
| `const_cast<T>(x)` | `const` を外す。**元が `const` のオブジェクトへの書き込みは未定義** |
| `reinterpret_cast<T>(x)` | ビットの読み替え（ポインタ ⇔ 整数など）。**エイリアス規則に注意**（12 章） |
| `dynamic_cast<T>(x)` | 実行時の型検査つきの基底⇔派生の変換（6 章） |

```cpp
#include <iostream>

int main() {
    double d = 3.99;
    int big = 300;
    std::cout << static_cast<int>(d) << ' ' << static_cast<int>(static_cast<unsigned char>(big)) << ' '
              << static_cast<int>(static_cast<signed char>(200)) << '\n';
}
```

```text
3 44 -56
```


- 小数部は切り捨て（`3`）。`unsigned char` への変換は 256 で割った余り（300 → 44）。`signed char` への 200 は **C++20 から**「256 を足し引きした範囲内の値」（-56）と**規格が決める**（C++17 までは処理系定義）。

---

## 6. `const`・`constexpr`・`constinit`

| 修飾 | 意味 |
| --- | --- |
| `const` | 初期化後に**変更できない**。初期値は実行時に決まってもよい |
| `constexpr`（変数） | **コンパイル時に値が決まる**（定数式）。暗黙に `const` |
| `constinit`（C++20） | **初期化だけがコンパイル時**（静的記憶域期間の変数）。変更はできる。静的初期化順序の問題（10 章）を避ける |
| `consteval`（C++20、関数） | その関数の呼び出しは**必ずコンパイル時**（11 章） |

```cpp
#include <iostream>

int main() {
    const int n = 3;              // 定数式で初期化した整数の const は定数式として使える
    int arr[n] = {};
    int m = 4;
    const int k = m;              // 実行時の値：定数式として使えない
    constexpr int sz = n * 2;
    int arr2[sz] = {};
    std::cout << sizeof arr << ' ' << sizeof arr2 << ' ' << k << '\n';
    static_assert(sz == 6);       // コンパイル時に検査（失敗したらコンパイルエラー）
}
```

```text
12 24 4
```


- 配列の大きさ・`static_assert`・テンプレート引数に使えるのは**定数式**だけ。`const int k = m;` は定数式にならない（C++ に可変長配列は無い）。
- ポインタの `const`（`const int *` と `int *const`）は C と同じ（`c-basic` 7 章）。**`const` を付けられるものは付ける**。

---

## 7. 判断の型

| 状況 | 判断 |
| --- | --- |
| 変数を初期化する | **必ず初期化**。`{}` を基本にし、縮小変換でエラーにして気づく |
| 個数と値を渡したい（`vector`・`string`） | `()` を使う。`{}` は要素の列になる |
| 型を書くのが長い・型が明らか | `auto`。参照が欲しいなら `auto &`、読むだけなら `const auto &` |
| 初期化子の型を**そのまま**残したい | `decltype(auto)` |
| 整数と区別したい空ポインタ | `nullptr`。`NULL`・`0` は使わない |
| 選択肢の列挙 | `enum class` |
| 型の変換 | `static_cast` など。`(T)x` は使わない |
| 変更しない値 | `const`。コンパイル時に要るなら `constexpr` |

## 8. 落としやすい点

1. **`int x;` の未初期化の読み取りは未定義**。警告は最適化の水準で出たり出なかったりする。
2. **`vector<int> v{3, 1}` は 2 要素**（`(3, 1)` なら 1 が 3 個）。
3. **`W w(T(n));` は関数宣言**（most vexing parse）。`{}` にする。
4. **縮小変換**：g++ は非定数を警告で通す。clang++ はエラー。警告を放置しない。
5. **`auto` は参照と `const` を落とす**。参照のまま受けたいなら `auto &`。
6. **`auto` で `vector<bool>` の要素**を受けると代理オブジェクト。
7. **`auto b{1}` は `int`**（古い規則では `initializer_list`。古い版のモードでも新しい規則のコンパイラが多い）。
8. **`NULL` はオーバーロードで整数扱い**になる。`nullptr`。
9. **`const_cast` で外した `const` の元が `const` のオブジェクトなら、書き込みは未定義**。
10. **`const int` と `constexpr int` は違う**。実行時の値で初期化した `const` は定数式でない。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 初期化の種類（コピー・直接・リスト・値・既定） | `[dcl.init]`（N4861／N4950 とも 9.4）・`[dcl.init.list]`（N4861 9.4.4／N4950 9.4.5）・`[dcl.init.general]`（N4861 —／N4950 9.4.1） |
| 不定値の読み取りは未定義（`unsigned char`・`std::byte` を除く） | `[basic.indet]`（N4861／N4950 とも 6.7.4）。実行：1 節の `diagsev`（g++・clang++ とも警告）と `constexpr` のエラー |
| `{}` は `initializer_list` を優先。`auto b{1}` は `int`（C++17 の規則。コンパイラは古い `-std=` にも適用） | `[dcl.init.list]`（N4861 9.4.4／N4950 9.4.5）・`[dcl.type.auto.deduct]`（N4861 9.2.8.5.1／N4950 9.2.9.6.2）。実行：1-1 の例（`0 3 2 3 2`／`16 4`） |
| 関数宣言に読めるものは関数宣言（most vexing parse） | `[dcl.ambig.res]`（N4861 9.3.2／N4950 9.3.3）。実行：1-2 の例（`-Wvexing-parse`、`is_function`） |
| `{}` での縮小変換は不適格（診断が必要）。g++ は非定数を警告、clang++ はエラー | `[dcl.init.list]`（N4861 9.4.4／N4950 9.4.5）（縮小変換の定義）。実行：2 節の `diffcc`（**処理系で違う**） |
| `auto` は参照・最上位の `const` を落とす。`auto &&`・`decltype(auto)` | `[dcl.type.auto.deduct]`（N4861 9.2.8.5.1／N4950 9.2.9.6.2）・`[dcl.type.decltype]`（N4861 9.2.8.4／N4950 9.2.9.5）。実行：3 節の `static_assert` 群 |
| `enum class` は暗黙変換が無い。`nullptr` は整数と区別される | `[dcl.enum]`（N4861／N4950 とも 9.7.1）・`[conv.ptr]`（N4861 7.3.11／N4950 7.3.12）・`[lex.nullptr]`（N4861／N4950 とも 5.13.7）。実行：4-1 の例と `diagsev` |
| `NULL` は整数の空ポインタ定数で、`f(NULL)` はあいまい | `[support.types.nullptr]`（N4861／N4950 とも 17.2.3）。実行：4-1 の `diffcc`（g++・clang++ ともエラー） |
| `(T)x` は複数のキャストの組み合わせ。4 つの名前つきキャスト | `[expr.cast]`（N4861／N4950 とも 7.6.3）・`[expr.static.cast]`（N4861 7.6.1.8／N4950 7.6.1.9）・`[expr.const.cast]`（N4861 7.6.1.10／N4950 7.6.1.11）・`[expr.reinterpret.cast]`（N4861 7.6.1.9／N4950 7.6.1.10） |
| 整数 → 符号付きの値が収まらない変換は C++20 から規格が決める（modular） | `[conv.integral]`（N4861 7.3.8／N4950 7.3.9）（C++20 の変更）。実行：5 節の例（`-56`） |
| `const`・`constexpr`・`constinit`・`consteval` の違い | `[dcl.type.cv]`（N4861 9.2.8.1／N4950 9.2.9.2）・`[dcl.constexpr]`（N4861 9.2.5／N4950 9.2.6）・`[dcl.constinit]`（N4861 9.2.6／N4950 9.2.7）。実行：6 節の例、1 章の例 |
| 型の大きさは処理系定義（LP64 の値） | `[basic.fundamental]`（N4861 6.8.1／N4950 6.8.2）。実行：4 節の例（`1 1 4 1 2 4 2 4 8 8 8`） |
