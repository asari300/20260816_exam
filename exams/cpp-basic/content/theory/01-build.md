---
title: ビルドと C との違い（名前空間・iostream・-std=・ODR）
order: 1
field: ビルドと C との違い
desc: C++ の版と -std=、コンパイラごとの対応状況、名前空間、iostream と printf と std::format、C では通るが C++ では通らないもの、宣言と定義と一つの定義規則（ODR）、extern "C"
---

# ビルドと C との違い（名前空間・iostream・-std=・ODR）

この章が終わると、次のことができる。

- **どの C++ の版で書くか**を `-std=` で指定し、コンパイラが何をどこまで受け付けるかを機能テストマクロで確かめられる。
- 名前空間（`std::`・`using`・無名名前空間）を使い分けられる。
- `iostream` と `printf`、`std::format` の違いと、入力の失敗の見方を説明できる。
- **C では通るのに C++ では通らないコード**（`void *` の暗黙変換・キーワード・`f()` の意味・`goto` で初期化を飛ばす）を見分けられる。
- 宣言と定義、**一つの定義規則（ODR）**、リンクエラー（`multiple definition`・`undefined reference`）と `inline`・`extern "C"` の役割を説明できる。

教材全体での比重は **6%**（教材独自の配分）。基準は **C++20**、C++23 で変わる点は注記する。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15。コンパイラ本体の差だけが見える）、`-std=c++20 -Wall -Wextra -pedantic`（版を変える例は例ごとに書く）、x86-64 Linux（LP64）。箇条番号は「N4861（C++20 相当の草案）／N4950（C++23 相当の草案）」の順で、**安定名**（`[basic.def.odr]` など）を主に示す。本教材は `c-basic`（C 言語）を終えた人を想定し、**C との違い**に重みを置く。

---

## 1. 版と `-std=`

C++ の規格は 3 年ごとに改訂される（C++11、14、17、20、23）。**どの版として解釈するか**はコンパイラの `-std=` で決まる。版はマクロ `__cplusplus` に入る（`[cpp.predefined]`）。値は 199711L（C++98／03）・201103L（11）・201402L（14）・201703L（17）・202002L（20）・202302L（23）。

```cpp std=none
#include <iostream>
int main() { std::cout << __cplusplus << '\n'; }
```

```text
201703
```

```cpp std=c++23
#include <iostream>
int main() { std::cout << __cplusplus << '\n'; }
```

```text
202302
```

- 1 つ目は **`-std=` を付けない**場合。この環境では g++ も clang++ も **`gnu++17`**（C++17 と GNU 拡張）になった。**既定の版はコンパイラの版で変わる**（〔補足〕GCC の対応表は「GCC 16 から C++20 が既定」と書いている。GCC 16 は動かしていない）。**必ず `-std=c++20` のように明示する**。
- `-std=c++20` は GNU 拡張を切って規格に近づける。`-std=gnu++20` は拡張を許す。

### 1-1. 機能がいつから使えるか（コンパイラの対応）

新しい機能は、**言語の機能**（コンパイラ本体）と**ライブラリの機能**（標準ライブラリの実装）で別々に対応する。表の版の数字は各公式ページの記載を写した（取得日 2026-12-11）。**「この環境」の列は、下の 2 つの例で実行して確かめた**。

| 言語の機能 | 版 | GCC | Clang | この環境 |
| --- | --- | --- | --- | --- |
| concepts・`<=>`・`constinit`・指示付き初期化 | C++20 | 10 | 10 | 動く |
| `consteval` | C++20 | 10（一部）・11（全体） | 17 | 動く |
| `if consteval`・多次元の `operator[]` | C++23 | 12 | 14・15 | 動く |
| `static operator()` | C++23 | 13 | 16 | 動く |
| deducing this | C++23 | 14 | 18 | 動く |

| ライブラリの機能 | 版 | libstdc++ | libc++ | この環境（libstdc++ 15） |
| --- | --- | --- | --- | --- |
| `std::span`・`<ranges>` | C++20 | 10 | 7・15 | 動く |
| `std::format` | C++20 | 13 | 14 | 動く |
| `std::string::contains` | C++23 | 11 | 12 | 動く |
| `std::expected` | C++23 | 12 | 16 | 動く |
| `std::print`／`println` | C++23 | 14 | 18 | `-std=c++23` で動く。C++20 では**使えない** |
| `std::flat_map` | C++23 | 15 | 20 | 動く |
| `std::mdspan` | C++23 | 16 | 18 | **未定義**（下の例） |

- **表の版の数字は公式ページの記載を写したもの**で、**この環境より古い版（g++ 14 以前・clang++ 20 以前など）で実際に動くかは、動かして確かめていない**（〔補足〕）。カードにするときは「公式ページの記載」と条件を明記する。
- libc++ は Clang 付属の標準ライブラリ。この環境の clang++ は **libc++ でなく libstdc++ を使う**ので、clang++ の結果は libstdc++ 15 の結果で、**libc++ で動かしたことはない**。modules・`import std`・`std::jthread` などは本教材で扱わない（〔補足〕動かしていない）。
- 「いつから使えるか」は、**コンパイラの版とライブラリの版の両方**で決まる。新しい `-std=` を指定しても、ライブラリが追いついていなければ使えない。

```cpp std=c++23
#include <compare>
#include <concepts>
#include <iostream>

struct P {
    int x;
    int y;
    auto operator<=>(const P &) const = default;       // 三方比較（C++20）
};
constinit int g = 5;                                    // C++20
consteval int sq(int n) { return n * n; }               // C++20：コンパイル時にだけ呼べる
template <std::integral T> T twice(T v) { return v * 2; }   // concepts（C++20）
struct Add { static int operator()(int a, int b) { return a + b; } };  // C++23
struct Grid {
    int d[2][2] = {{1, 2}, {3, 4}};
    int operator[](int r, int c) const { return d[r][c]; }  // C++23
};
struct Box {
    int v;
    int get(this const Box &self) { return self.v; }        // deducing this（C++23）
};
constexpr int where() {
    if consteval { return 1; } else { return 2; }           // C++23
}

int main() {
    P a{.x = 1, .y = 2}, b{.x = 1, .y = 3};                 // 指示付き初期化（C++20）
    constexpr int k = where();
    std::cout << (a < b) << ' ' << g << ' ' << sq(4) << ' ' << twice(21) << ' ' << Add{}(1, 2) << ' '
              << Grid{}[1, 0] << ' ' << Box{9}.get() << ' ' << k << ' ' << where() << '\n';
}
```

```text
1 5 16 42 3 3 9 1 2
```

```cpp std=c++23
#include <expected>
#include <flat_map>
#include <iostream>
#include <ranges>
#include <span>
#include <string>
#include <vector>
#include <version>

std::expected<int, std::string> parse(int x) {
    if (x < 0) return std::unexpected("negative");
    return x * 2;
}

int main() {
    std::vector<int> v{1, 2, 3, 4};
    std::span<int> s(v);
    auto ev = v | std::views::filter([](int n) { return n % 2 == 0; });
    std::flat_map<int, char> m{{2, 'b'}, {1, 'a'}};
    std::string t = "hello";
    std::cout << s.size() << ' ' << std::ranges::distance(ev) << ' ' << m.begin()->first << ' '
              << t.contains("ell") << ' ' << parse(5).value() << ' ' << parse(-1).error() << '\n';
#ifdef __cpp_lib_mdspan
    std::cout << "mdspan " << __cpp_lib_mdspan << '\n';
#else
    std::cout << "mdspan 未定義\n";
#endif
}
```

```text
4 2 1 1 10 negative
mdspan 未定義
```

- **機能テストマクロ**（`__cpp_…`・`__cpp_lib_…`。`<version>` に集まる）で、その機能が**この環境で使えるか**を `#ifdef` で調べられる。`std::print` を `-std=c++20` で使うと、名前が使えず**エラー**になる。

```cpp diagsev std=c++20
#include <print>
int main() { std::println("hi"); }
```

```text
main.cpp:2:19: error: 'println' is not a member of 'std'
```

---

## 2. 名前空間

C は名前が衝突しやすい（`lib_` のような接頭辞で逃げる）。C++ は**名前空間**で名前をまとめる。標準ライブラリの名前は `std` の中にある。

```cpp
#include <iostream>

namespace geo {
int area(int w, int h) { return w * h; }
namespace detail {
int twice(int x) { return 2 * x; }
}
}
namespace gd = geo::detail;               // 別名

int area(int w, int h) { return w + h; }  // 大域（::）の名前空間

namespace {
int hidden = 7;                           // 無名名前空間：このファイルの中だけ
}

int main() {
    std::cout << geo::area(3, 4) << ' ' << ::area(3, 4) << '\n';
    std::cout << gd::twice(5) << ' ' << hidden << '\n';
    using geo::area;                      // using 宣言：この名前だけ持ち込む
    std::cout << area(3, 4) << '\n';
}
```

```text
12 7
10 7
12
```


- `::名前` は大域の名前空間。`geo::area` と `::area` は別の関数。
- **無名名前空間**（`[namespace.unnamed]`（N4861 9.8.1.1／N4950 9.8.2.2））の名前は、その翻訳単位の中だけで使える（内部結合）。C の `static` 関数・`static` 変数に当たる。C++ でも `static` は使えるが、**慣習として無名名前空間を使う書き方が多い**（どちらも内部結合）。
- **using 宣言**（`using geo::area;`）は名前を 1 つ、**using 指示**（`using namespace geo;`）は名前空間の名前を全部、探せるようにする。違いは**外側の同名との関係**: using 宣言は書いた範囲に宣言を足すので外側の `area` を隠すが、using 指示の名前は「指示と対象の名前空間を両方含む最も内側の名前空間」にあるかのように探される。大域の `::area` と `geo::area` があると、関数の中で `using namespace geo;` と書いても `area(3, 4)` は**曖昧**になる（g++・clang++ で確かめた。`using geo::area;` なら `geo::area` に決まる）。
- **`using namespace std;` をヘッダに書かない**。そのヘッダを読み込んだ全部の翻訳単位で `std` の名前が丸見えになり、自分の名前と衝突する（次の例のように曖昧になる）。

```cpp diagsev
namespace a { void f() {} }
namespace b { void f() {} }
using namespace a;
using namespace b;
int main() { f(); }
```

```text
main.cpp:5:15: error: call of overloaded 'f()' is ambiguous
```


### 2-1. 引数依存の名前探索（ADL）

関数呼び出しで、**引数の型が属する名前空間**の関数も探される（`[basic.lookup.argdep]`（N4861 6.5.2／N4950 6.5.4））。だから演算子 `std::cout << x` の `operator<<` を `std::` なしで書ける。

```cpp
#include <iostream>

namespace shape {
struct Dot { int x; };
void show(Dot d) { std::cout << "dot " << d.x << '\n'; }
}

int main() {
    shape::Dot d{3};
    show(d);                  // shape:: を付けなくても、引数の型から shape::show が見つかる
}
```

```text
dot 3
```


---

## 3. 入出力：`iostream` と `printf`

C++ の入出力は**ストリーム**（`std::cout`・`std::cin`・`std::cerr`）。`<<` で出力、`>>` で入力。型は引数から決まるので、`printf` の `%d` と型の不一致（C の事故）が起きない。

```cpp
#include <cstdio>
#include <iomanip>
#include <iostream>

int main() {
    int n = 42;
    double pi = 3.14159265;
    std::cout << "n=" << n << ", pi=" << std::fixed << std::setprecision(3) << pi << '\n';
    std::cout << std::setw(6) << std::setfill('0') << n << '\n';
    std::printf("n=%d pi=%.3f\n", n, pi);
    std::cout << std::boolalpha << (n > 1) << ' ' << std::hex << n << std::dec << '\n';
}
```

```text
n=42, pi=3.142
000042
n=42 pi=3.142
true 2a
```


- `std::fixed`・`std::setprecision`・`std::hex`・`std::boolalpha` は**ストリームの状態を変える**（以降の出力にも効く）。`std::setw` は次の 1 回だけ。状態を戻すのを忘れると、後の出力が 16 進のままになる。
- **`'\n'` と `std::endl`**: `std::endl` は改行に加えて**バッファを書き出す**（flush）。出力が多いときは `'\n'` を使う。
- `<cstdio>` で `std::printf` が使える。規格が保証する名前は `std::` 付きだけで、`::printf` が通るのは実装がそうしているから（`[headers]`（N4861 16.5.1.2／N4950 16.4.2.3））。

### 3-1. 入力の失敗と状態

`std::cin >> a` は、**読めなかったら失敗状態**（`failbit`）になる。失敗したストリームは、**状態を直すまで以降の入力をすべて無視する**。

```stdin
12 abc
```

```cpp
#include <iostream>

int main() {
    int a = -1, b = -1, c = -1;
    std::cin >> a;
    std::cout << a << ' ' << std::cin.fail() << '\n';
    std::cin >> b;                       // "abc" は int として読めない
    std::cout << b << ' ' << std::cin.fail() << '\n';
    std::cin >> c;                       // すでに失敗状態：読もうとしない
    std::cout << c << '\n';
}
```

```text
12 0
0 1
-1
```


- 読めなかった `b` は **0 になる**（C++11 以降。それ以前は値が変わらなかった）。さらに失敗状態の `cin` に読ませた `c` は**元のまま**（-1）。
- 標準の書き方は `if (std::cin >> a) { … }`（読めたときだけ真）と、失敗後は `cin.clear()` で状態を戻し、`cin.ignore(…)` で残りを捨てる。

### 3-2. `std::format`（C++20）と `std::print`（C++23）

`printf` の使いやすさと、`iostream` の型安全を両立する書式指定が C++20 で入った。`std::format` は文字列を作り、C++23 の `std::print`／`println` は直接出力する。書式は `{}`（Python に近い）で、**型を実引数から決める**。

```cpp
#include <format>
#include <iostream>

int main() {
    std::cout << std::format("{} + {} = {:>4}\n", 1, 2, 3);
    std::cout << std::format("{:.2f} {:#x} {:<5}|\n", 3.14159, 255, "ab");
}
```

```text
1 + 2 =    3
3.14 0xff ab   |
```


```cpp std=c++23
#include <print>

int main() {
    std::println("{} {}", "n =", 42);
    std::print("{:08.3f}\n", 3.14159);
}
```

```text
n = 42
0003.142
```


- **`printf` に `std::string` を渡してはいけない**（`%s` は `const char *` を期待する）。g++ は警告を出してコンパイルを通し、clang++ は**エラー**にした（規格では、自明でないコピー可能性の型を `...` に渡すのは**条件付きサポート**＝実装が通すかどうかを決める：`[expr.call]`（N4861 7.6.1.2／N4950 7.6.1.3））。実行しても正しい出力にならない。`std::cout` か `std::format` を使う。

```cpp diffcc diag
#include <cstdio>
#include <string>
int main() {
    std::string s = "a";
    std::printf("%s\n", s);
}
```

```text
[g++ 15.3.0]
main.cpp:5:19: warning: format '%s' expects argument of type 'char*', but argument 2 has type 'std::string' {aka 'std::__cxx11::basic_string<char>'} [-Wformat=]
[clang++ 21.1.8]
main.cpp:5:25: error: cannot pass non-trivial object of type 'std::string' (aka 'basic_string<char>') to variadic function; expected type from format string was 'char *' [-Wnon-pod-varargs]
```


- C の入出力と混ぜるときの順序は、`std::ios::sync_with_stdio(false)` を呼んだ後は**保証されない**（`[ios.members.static]`（N4861 29.5.3.4／N4950 31.5.2.5））。既定では同期している。

---

## 4. C では通るが C++ では通らないもの

C++ は C の上位互換**ではない**。C のコードをそのまま C++ としてコンパイルすると、次のような所で止まる。

| C | C++ | 理由・直し方 |
| --- | --- | --- |
| `int *p = malloc(4);` | **エラー** | `void *` から他のポインタへの暗黙の変換が無い（`[conv.ptr]`（N4861 7.3.11／N4950 7.3.12））。`new`・コンテナ・スマートポインタ（8・10 章）を使う |
| `int f();` は「引数が未指定」 | **引数なし**（`f(void)` と同じ） | `f(1)` はエラー（`[dcl.fct]`（N4861 9.3.3.5／N4950 9.3.4.6）） |
| `int new = 1;` `int class;` | **エラー** | `new`・`class`・`template`・`this`・`delete`・`namespace`・`try`・`catch`・`typename` などはキーワード（`[lex.key]`（N4861／N4950 とも 5.11）） |
| `'a'` の型は `int`（`sizeof` は 4） | **`char`**（`sizeof` は 1） | `[lex.ccon]`（N4861／N4950 とも 5.13.3） |
| `_Bool`・`<stdbool.h>` の `bool` | **`bool` は組み込みの型**（`true`・`false` もキーワード） | |
| `char *p = "text";` | **不適格**（C++11 以降。リテラルの型は `const char[5]`） | `const char *` で受ける。**g++ も clang++ も警告で通した** |
| `goto` や `case` で**初期化を飛び越す** | **エラー** | 変数のスコープを区切る（`[stmt.dcl]`（N4861／N4950 とも 8.8）） |
| `enum Color c = 1;` | **エラー**（`int` から列挙型へ暗黙に変換できない） | `static_cast<Color>(1)` |
| 可変長配列 `int a[n];`（C99） | **規格に無い**（拡張。`-pedantic` で警告） | `std::vector`（8 章） |
| `and`・`or`・`not`（`<iso646.h>` のマクロ） | **キーワード**（`&&`・`||`・`!` の別名） | `[lex.digraph]`（N4861／N4950 とも 5.5） |

`main` は**他の関数から呼べない**（`[basic.start.main]`（N4861／N4950 とも 6.9.3.1）。g++ は `-pedantic` で警告）。`main` の `return 0;` は**省略できる**（C99 以降の C と同じ）。

```cpp diagsev
#include <cstdlib>
int f() { return 1; }
enum Color { Red, Green };
void a() { int *p = std::malloc(4); (void)p; }
int b() { return f(1); }
Color c() { return 1; }
int d() { goto skip; int x = 1; skip: return x; }
int e(int n) { int a[n]; return sizeof a; }
void g() { char *p = "text"; (void)p; }
int main() {}
int h() { return main(); }
```

```text
main.cpp:4:32: error: invalid conversion from 'void*' to 'int*' [-fpermissive]
main.cpp:5:19: error: too many arguments to function 'int f()'
main.cpp:6:20: error: invalid conversion from 'int' to 'Color' [-fpermissive]
main.cpp:7:33: error: jump to label 'skip'
main.cpp:8:20: warning: ISO C++ forbids variable length array 'a' [-Wvla]
main.cpp:9:22: warning: ISO C++ forbids converting a string constant to 'char*' [-Wwrite-strings]
main.cpp:11:22: warning: ISO C++ forbids taking address of function '::main' [-Wpedantic]
```

- 上の表の 1 行ずつを 1 つのファイルにまとめた（g++ の診断を載せた。**clang++ も同じ行に同じ種類（error／warning）を出した**）。キーワードの例は別に確かめる。

```cpp diffcc diag
int main() { int new = 1; return new; }
```

```text
[g++ 15.3.0]
main.cpp:1:18: error: expected unqualified-id before 'new'
main.cpp:1:37: error: expected type-specifier before ';' token
[clang++ 21.1.8]
main.cpp:1:18: error: expected unqualified-id
main.cpp:1:37: error: expected a type
```

```cpp rc
#include <iostream>

int main() {
    std::cout << sizeof('a') << ' ' << sizeof(true) << '\n';
    int a = 1, b = 0;
    if (a and not b) std::cout << "alt\n";
    static_assert(sizeof("hello") == 6);         // 文字列リテラルは const char[6]
}
```

```text
1 1
alt
[終了コード 0]
```

- 最後の例は、`'a'` が `char` であること、`and`・`not` が使えること、`return` を省略した `main` の終了コードが 0 になることを確かめている。

---

## 5. ビルドと一つの定義規則（ODR）

C++ のビルドは C と同じく **コンパイル**（`.cpp` → オブジェクト）と**リンク**（オブジェクト → 実行ファイル）の 2 段で、`g++ -std=c++20 -Wall -Wextra -pedantic a.cpp b.cpp -o app` のように 1 行で両方できる。分けるときは `-c`（コンパイルだけ）。よく使うオプションは `-o 出力`・`-c`・`-I ヘッダの探し先`・`-D マクロ`・`-O2`・`-g`・`-fsanitize=address,undefined`。

### 5-1. 宣言と定義

- **宣言**は名前と型を知らせる。**定義**は実体（関数の本体・変数の領域）を作る（`[basic.def]`（N4861／N4950 とも 6.2））。
- 同じ名前の宣言は何度でも書ける。**定義は 1 つだけ**。これが **一つの定義規則**（ODR、`[basic.def.odr]`（N4861／N4950 とも 6.3））。要点は 3 つ。
  1. **1 つの翻訳単位**の中に、同じ変数・関数・クラスの定義を 2 つ置かない（コンパイルエラー）。
  2. **プログラム全体**で、使われる非 `inline` の関数・変数の定義は**ちょうど 1 つ**（無い・複数あるときはリンクエラーになることが多いが、規格は**診断不要**としている）。
  3. クラス・`inline` 関数・テンプレートは、**複数の翻訳単位に定義があってよい**が、**トークン列も意味も同一**でなければならない。違うと**不適格（診断不要）**で、**コンパイラもリンカも気づけない**のが怖い。

### 5-2. ヘッダに関数の本体を書く

ヘッダに通常の関数の本体を書き、複数の `.cpp` から読み込むと、**定義が複数**になる。

```cpp file=twice.hpp
#pragma once
int twice(int x) { return 2 * x; }
```

```cpp file=other.cpp
#include "twice.hpp"
int other(int x) { return twice(x) + 1; }
```

```cpp diag link=other.cpp
#include <iostream>
#include "twice.hpp"
int other(int);
int main() { std::cout << twice(3) << ' ' << other(3) << '\n'; }
```

```text
ld: multiple definition of `twice(int)'
```


`inline` を付けると、**定義が複数の翻訳単位にあってよい**関数になる（上の 3 の例外）。

```cpp file=twice2.hpp
#pragma once
inline int twice(int x) { return 2 * x; }
```

```cpp file=other2.cpp
#include "twice2.hpp"
int other(int x) { return twice(x) + 1; }
```

```cpp link=other2.cpp
#include <iostream>
#include "twice2.hpp"
int other(int);
int main() { std::cout << twice(3) << ' ' << other(3) << '\n'; }
```

```text
6 7
```


- **`inline` の実質的な意味は ODR の例外**。規格は「呼び出し地点での展開を好む」という希望も述べるが、実装は従わなくてよい（`[dcl.inline]`（N4861 9.2.7／N4950 9.2.8））。現代のコンパイラは展開の判断にほぼ使わない。
- **インクルードガード**（`#ifndef … #define … #endif`）か `#pragma once` で、**同じヘッダの二重読み込み**（1 つの翻訳単位での二重定義）を避ける。`#pragma once` は**規格に無い**が、この環境の g++・clang++ はどちらも受け付ける。

### 5-3. `const` と `inline` 変数

C++ では、**名前空間の範囲で `const` を付けた変数は内部結合**（その翻訳単位だけの名前）。C では外部結合。ヘッダに `const int kMax = 10;` と書いても重複定義にならないが、**翻訳単位ごとに別のオブジェクト**ができる。C++17 の **`inline` 変数**は、全翻訳単位で**1 つのオブジェクト**を共有する。

```cpp file=cfg.hpp
#pragma once
const int kMax = 10;
inline constexpr int kMin = 1;
```

```cpp file=cfg.cpp
#include "cfg.hpp"
const int *max_addr() { return &kMax; }
const int *min_addr() { return &kMin; }
```

```cpp link=cfg.cpp
#include <iostream>
#include "cfg.hpp"
const int *max_addr();
const int *min_addr();
int main() {
    std::cout << (&kMax == max_addr()) << ' ' << (&kMin == min_addr()) << '\n';
}
```

```text
0 1
```


- 1 つ目は 0（別のオブジェクト）、2 つ目は 1（同じオブジェクト）。`[basic.link]`（N4861／N4950 とも 6.6） に、名前空間範囲の `const` 変数は内部結合とある。
- ヘッダに置く定数は、**C++17 以降は `inline constexpr`** にする。

### 5-4. 定義がないと：`undefined reference`

宣言だけで定義が無い関数を使うと、**コンパイルは通り、リンクで失敗**する。メッセージに出る名前は、C++ では**関数名と引数の型**（名前修飾。`helper(int)`）。

```cpp diag
int helper(int);
int main() { return helper(1); }
```

```text
ld: undefined reference to `helper(int)'
```


### 5-5. `extern "C"`

C++ はオーバーロードがあるので、関数名にコンパイラが型を組み込む（**名前修飾**）。**C のライブラリの関数**を呼ぶときは `extern "C"` で、**名前修飾なしの C の規則で結合する**ことを宣言する（`[dcl.link]`（N4861／N4950 とも 9.11））。リンクエラーの名前から違いが見える。

```cpp diag
extern "C" int helper(int);
int main() { return helper(1); }
```

```text
ld: undefined reference to `helper'
```


- C のヘッダは、C++ からも読めるように `#ifdef __cplusplus` で `extern "C" {` で囲んでいることが多い。
- **名前修飾の規則は規格に無く、処理系ごとに違う**（この環境の g++ と clang++ は同じ規則）。`extern "C"` の関数は**オーバーロードできない**。

---

## 6. 判断の型

| 状況 | 判断 |
| --- | --- |
| どの版で書く | **`-std=c++20`（または `c++23`）を必ず明示**。既定に頼らない |
| 使いたい機能が動くか分からない | 機能テストマクロ（`__cpp_…`・`__cpp_lib_…`）で調べる。コンパイラとライブラリの**両方の版**を見る |
| 名前をまとめたい | `namespace`。ファイル内だけなら無名名前空間 |
| ヘッダでの名前 | **`using namespace` を書かない**。`std::` を付ける |
| 出力 | ふつうは `std::cout`／`std::format`（C++23 なら `std::print`）。`printf` に `std::string` を渡さない |
| ヘッダに関数を書きたい | **`inline`** を付ける。定数は `inline constexpr` |
| 定義がどこにも無い／複数ある | リンクエラー。**宣言と定義の対応**を確かめる |
| C の関数を呼ぶ | `extern "C"` で宣言（C のヘッダなら `extern "C"` で囲まれているか確かめる） |
| C のコードを C++ にする | まず `malloc` の戻り値・キーワード・`goto`・`enum` で止まるものを直す。その先は `new` ・コンテナへ |

## 7. 落としやすい点

1. **`-std=` を書かない**と、版はコンパイラの既定（この環境は `gnu++17`）。C++20 の機能が通らない。
2. **`-std=c++20` でも、ライブラリの実装が古ければ使えない**。`std::print` は C++23 かつ GCC 14 以降。
3. **`using namespace std;` をヘッダに書く**。名前が衝突する（`count`・`list`・`distance` など）。
4. **`std::endl` を毎行に使う**（毎回 flush）。
5. **ストリームの失敗状態を見落とす**。失敗後は何も読めなくなる。
6. **`printf` に `std::string`**。`c_str()` を渡す。
7. **ヘッダにただの関数を書く**と `multiple definition`。`inline` を付ける。
8. **ヘッダの `const` は翻訳単位ごと**、`inline constexpr` は 1 つ。アドレスを比べると違う。
9. **ODR 違反（同名のクラスを違う内容で定義）は診断されない**。リンクが通っても正しいとは限らない。
10. **C のコードを C++ としてコンパイルしても、同じ意味になるとは限らない**（`'a'` の `sizeof`・`f()` の意味・`const` の結合）。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `__cplusplus` が版を表す（201703L・202002L・202302L） | `[cpp.predefined]`（N4861／N4950 とも 15.11）。実行：1 節の 2 つの例（g++・clang++ とも） |
| `-std=` を付けないと g++ 15.3・clang++ 21.1 は `gnu++17` | GCC・Clang のマニュアルの記載と、実行：1 節の 1 つ目の例（201703） |
| 機能の対応版（concepts 10、`if consteval` 12 ほか） | GCC <https://gcc.gnu.org/projects/cxx-status.html>、Clang <https://clang.llvm.org/cxx_status.html>（取得日 2026-12-11） |
| ライブラリの対応版（`std::format` 13 ほか） | libstdc++ <https://gcc.gnu.org/onlinedocs/libstdc++/manual/status.html>、libc++ <https://libcxx.llvm.org/Status/Cxx20.html>・`Cxx23.html`。実行：機能テストマクロの例 |
| `std::print` は C++20 では使えない | 実行：`diagsev` の例（g++ も clang++ もエラー） |
| 名前空間・無名名前空間・using の働き | `[namespace.def]`（N4861 9.8.1／N4950 9.8.2）・`[namespace.unnamed]`（N4861 9.8.1.1／N4950 9.8.2.2）・`[namespace.udecl]`（N4861／N4950 とも 9.9）・`[namespace.udir]`（N4861 9.8.3／N4950 9.8.4）。実行：2 節の例と曖昧な呼び出しのエラー |
| ADL（引数の名前空間の関数が探される） | `[basic.lookup.argdep]`（N4861 6.5.2／N4950 6.5.4）。実行：2-1 の例 |
| 失敗した入力は 0 を入れ、失敗状態では以降を読まない | 実行：3-1 の例（g++・clang++ とも） |
| `sync_with_stdio(false)` 後の C 入出力との混在は保証されない | `[ios.members.static]`（N4861 29.5.3.4／N4950 31.5.2.5） |
| `printf` に `std::string` を渡すのは条件付きサポート（g++ は警告、clang++ はエラー） | `[expr.call]`（N4861 7.6.1.2／N4950 7.6.1.3）。実行：3-2 の `diagsev` の例（**処理系で違う**） |
| C との違い（`void *` の暗黙変換・`f()`・キーワード・`'a'` の型・`goto`・`enum`・VLA） | `[conv.ptr]`（N4861 7.3.11／N4950 7.3.12）・`[dcl.fct]`（N4861 9.3.3.5／N4950 9.3.4.6）・`[lex.key]`（N4861／N4950 とも 5.11）・`[lex.ccon]`（N4861／N4950 とも 5.13.3）・`[stmt.dcl]`（N4861／N4950 とも 8.8）・`[dcl.enum]`（N4861／N4950 とも 9.7.1）・`[dcl.array]`（N4861 9.3.3.4／N4950 9.3.4.5）。実行：4 節の各例 |
| `main` は呼べない・`return 0` を省略できる | `[basic.start.main]`（N4861／N4950 とも 6.9.3.1）。実行：`-pedantic` の警告、`rc` の例（終了コード 0） |
| ODR：定義は翻訳単位に 1 つ、プログラム全体で 1 つ、クラスなどは同一なら複数可、違反は診断不要 | `[basic.def.odr]`（N4861／N4950 とも 6.3）（1・10・15 項）。実行：5-2 の `multiple definition` |
| `inline` 関数は複数の翻訳単位に定義できる | `[dcl.inline]`（N4861 9.2.7／N4950 9.2.8）。実行：5-2 の 2 つ目の例（6 7） |
| 名前空間範囲の `const` 変数は内部結合、`inline` 変数は 1 つ | `[basic.link]`（N4861／N4950 とも 6.6）・`[dcl.inline]`（N4861 9.2.7／N4950 9.2.8）。実行：5-3 の例（0 1） |
| `extern "C"` は名前修飾を避ける | `[dcl.link]`（N4861／N4950 とも 9.11）。実行：5-4・5-5 のリンクエラーの名前の違い |
