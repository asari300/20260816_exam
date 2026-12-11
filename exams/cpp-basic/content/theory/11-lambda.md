---
title: ラムダ・関数オブジェクト・constexpr（キャプチャ・std::function・コンパイル時計算）
order: 11
field: ラムダ・関数オブジェクト・constexpr
desc: 関数オブジェクトとラムダ式、キャプチャ（値・参照・初期化つき・this）、ぶら下がるキャプチャ、ジェネリックラムダ、std::function、constexpr と consteval、コンパイル時の未定義動作の検出
---

# ラムダ・関数オブジェクト・constexpr（キャプチャ・std::function・コンパイル時計算）

この章が終わると、次のことができる。

- **関数オブジェクト**（`operator()` を持つクラス）と**ラムダ式**の関係を説明できる。
- **キャプチャ**（`[x]`・`[&x]`・`[=]`・`[&]`・`[x = std::move(y)]`）の違いを使い分け、**ぶら下がるキャプチャ**を避けられる。
- `std::function` が何を支払って何を得るか（型消去）を説明できる。
- **`constexpr` 関数**と **`consteval`** を使い、コンパイル時に計算できる条件を言える。

教材全体での比重は **8%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`、メモリに触れる例は `-g -fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。C の関数ポインタとコールバック（`qsort`）は `c-basic` 7 章。

---

## 1. 関数オブジェクトとラムダ

**関数オブジェクト**は、**`operator()` を定義したクラスのオブジェクト**。関数のように呼べて、**状態（メンバ）を持てる**。ふつうの関数ポインタと違い、コンパイラが**呼び出しを展開しやすい**（型がテンプレート引数として見える）。**ラムダ式**は、その場で書ける関数オブジェクトの略記で、コンパイラが**名前のない専用のクラス**（クロージャ型）を作る。

```cpp
#include <algorithm>
#include <functional>
#include <iostream>
#include <vector>

struct AddN {                                  // 手書きの関数オブジェクト
    int n;
    int operator()(int x) const { return x + n; }
};
int twice(int x) { return 2 * x; }

int main() {
    AddN add5{5};
    auto lam = [k = 5](int x) { return x + k; };           // 同じことをラムダで
    std::function<int(int)> f = add5;                       // 呼べるものなら何でも入る
    std::cout << add5(1) << ' ' << lam(1) << ' ' << f(1) << '\n';
    f = twice;
    std::cout << f(4) << ' ';
    f = [](int x) { return x * x; };
    std::cout << f(4) << '\n';
    std::vector<int> v{3, 1, 2};
    std::sort(v.begin(), v.end(), std::greater<>());        // 標準の関数オブジェクト
    for (int x : v) std::cout << x << ' ';
    std::cout << '\n';
    int (*fp)(int) = +[](int x) { return x + 1; };          // キャプチャが無ければ関数ポインタに変換できる
    std::cout << fp(1) << ' ' << sizeof([] {}) << ' ' << sizeof([k = 5] { return k; }) << ' ' << sizeof(f) << '\n';
}
```

```text
6 6 6
8 16
3 2 1 
2 1 4 32
```

- ラムダの形は `[キャプチャ](引数) -> 戻り値の型 { 本体 }`。**戻り値の型は省略できる**（`return` から推論）。引数なしなら `()` も省ける（`[] {}`）。
- **ラムダの `operator()` は既定で `const`**。キャプチャした値を書き換えたいなら `mutable`。
- **キャプチャの無いラムダだけ、関数ポインタに変換できる**（`+[](…){…}`）。C の `qsort` など、関数ポインタを要求する API に渡せる。
- 最後の行の大きさは、この環境の結果：キャプチャ無しは 1、`int` を 1 つ持つと 4、`std::function` は 32。**ラムダは `std::function` より軽い**（`sizeof` は規格が決めない）。

---

## 2. キャプチャ

ラムダの本体から、**外側の変数を使うには、`[ ]` で取り込む（キャプチャ）**。

| 書き方 | 意味 |
| --- | --- |
| `[x]` | `x` を**コピー**して持つ（**作った時点の値**） |
| `[&x]` | `x` への**参照**を持つ（元の変数を使う） |
| `[=]`・`[&]` | 使っている変数を**全部コピー**・**全部参照** |
| `[x = 式]` | **初期化つきキャプチャ**（C++14）。`std::move` した値を持たせられる |
| `[this]`・`[*this]` | オブジェクトへのポインタ・**オブジェクトのコピー**（C++17） |

```cpp
#include <iostream>
#include <memory>
#include <utility>

int main() {
    int x = 1;
    auto by_val = [x]() { return x; };
    auto by_ref = [&x]() { return x; };
    auto counter = [n = 0]() mutable { return ++n; };
    x = 99;
    std::cout << by_val() << ' ' << by_ref() << ' ' << counter() << counter() << '\n';
    auto p = std::make_unique<int>(7);
    auto owner = [q = std::move(p)]() { return *q; };         // コピーできない値は move で持たせる
    std::cout << owner() << ' ' << (p == nullptr) << '\n';
    auto gen = [](auto a, auto b) { return a + b; };          // ジェネリックラムダ（C++14）
    auto tmpl = []<typename T>(T a) { return a * 2; };        // テンプレート引数つき（C++20）
    std::cout << gen(1, 2.5) << ' ' << tmpl(21) << ' ' << [](int a) { return a + 1; }(1) << '\n';
}
```

```text
1 99 12
7 1
3.5 42 2
```

- `by_val()` は 1（作った時点の値）、`by_ref()` は 99。`counter()` を 2 回呼ぶと `1`・`2`（`mutable` でコピーを更新）。
- **キャプチャできるのは自動変数だけ**。大域変数と `static` な局所変数は、`[=]` でも**コピーされず**、本体から直接使われる（`int g`・`static int s`・自動変数 `loc` を `[=]` で使って、あとで 3 つとも書き換えると、呼んだときに `g`・`s` は新しい値、`loc` は作った時点の値になった。g++・clang++ で確かめた）。
- `auto` の引数（ジェネリックラムダ）は、**呼び出しごとに型が決まる**（7 章のテンプレートと同じ規則）。

### 2-1. ぶら下がるキャプチャ

**参照キャプチャ**（`[&]`・`[&x]`）や `[this]` を持つクロージャが、**元の変数・オブジェクトより長生き**すると、**ぶら下がり参照**になる（未定義動作）。**関数から返す・`std::function` に保存する・スレッドや非同期に渡す**ときが典型。

```cpp san
#include <functional>

std::function<int()> make() {
    int local = 42;
    return [&local]() { return local; };      // 関数を出ると local は消える
}

int main() {
    auto f = make();
    return f();
}
```

```text
ERROR: AddressSanitizer: stack-use-after-return
```

- AddressSanitizer は `stack-use-after-return` を報告した（この環境）。**クロージャを関数の外に出すなら、値キャプチャ（コピー・ムーブ）にする**。
- **`[=]` は `this` を暗黙にキャプチャする**（メンバを「コピー」するのでなく、**`this` ポインタのコピー**）。C++20 から**非推奨**で、コンパイラが警告する。**`[*this]`**（オブジェクトのコピー）か `[this]` と書く。

```cpp diagsev
struct S {
    int v = 1;
    auto get() { return [=]() { return v; }; }     // this を暗黙にキャプチャ
};
int main() { S s; return s.get()(); }
```

```text
main.cpp:3:25: warning: implicit capture of 'this' via '[=]' is deprecated in C++20 [-Wdeprecated]
```

---

## 3. `std::function`

`std::function<R(Args…)>` は、**呼び出し方が合えば何でも保持できる**（関数ポインタ・関数オブジェクト・ラムダ・メンバ関数）**型消去**の入れ物。**コールバックを保存する・コンテナに入れる**ときに使う。

```cpp
#include <functional>
#include <iostream>

int main() {
    std::function<void()> f;                 // 空
    std::cout << static_cast<bool>(f) << ' ';
    try {
        f();
    } catch (const std::bad_function_call &) {
        std::cout << "bad_function_call\n";
    }
}
```

```text
0 bad_function_call
```

- **代償**：大きさ（この環境で 32 バイト）、**呼び出しが間接的**（インライン展開されにくい）、保持するものが大きいと**ヒープを使う**ことがある。
- **`std::function` に入れられるのは、コピーできるものだけ**。`unique_ptr` を `[q = std::move(p)]` で持つラムダは**ムーブしかできない**ので、`std::function` に入れるとエラー（g++・clang++ とも `static assertion failed`）。C++23 の **`std::move_only_function`**（libstdc++ 12 以降）ならムーブ専用の関数オブジェクトを保持できる（g++ 15・clang++ 21 で確かめた）。
- **空の `std::function` を呼ぶと `std::bad_function_call` を投げる**。`if (f)` で確かめる。
- **関数の引数で呼べるものを受けるだけなら、テンプレート引数にする**（`template <typename F> void run(F f)`。`std::function` は不要）。保存するときだけ `std::function`。

---

## 4. `constexpr`

**`constexpr` 関数**は、**引数が定数式なら、コンパイル時に評価できる**関数。**実行時の引数でも呼べる**（そのときはふつうの関数）。結果を `constexpr` 変数・`static_assert`・配列の大きさ・テンプレート引数に使うと、**コンパイル時に評価される**。

```cpp
#include <iostream>

constexpr int fact(int n) {
    int r = 1;
    for (int i = 2; i <= n; i++) r *= i;           // C++14 から、ループと局所変数が使える
    return r;
}
consteval int sq(int n) { return n * n; }          // C++20：必ずコンパイル時

int main() {
    constexpr int a = fact(5);                     // コンパイル時
    static_assert(fact(5) == 120);
    int n = 4;
    int b = fact(n);                               // 実行時にも呼べる
    constexpr int c = sq(6);
    std::cout << a << ' ' << b << ' ' << c << '\n';
}
```

```text
120 24 36
```

- `constexpr` の**変数は暗黙に `const`**、**関数は暗黙に `inline`**（1 章）。名前空間範囲の `constexpr` 変数は `const` と同じく内部結合で、ヘッダで 1 つにしたいなら `inline constexpr`。**`consteval` の関数は、定数でない引数で呼ぶとエラー**（`sq(n)` は不可）。
- 使える機能は版で広がっている（C++14 でループ・局所変数、C++17 でラムダ、C++20 で `std::vector`・`std::string` を**コンパイル時に作って捨てる**ことと仮想関数、C++23 で更に拡張）。**どこまでを `constexpr` にできるかは、コンパイラが検査する**。

### 4-1. コンパイル時評価は未定義動作を拒否する

定数式の評価で**未定義動作**（符号付き整数のオーバーフロー・範囲外アクセス・`nullptr` の逆参照など）が起きると、**コンパイルエラー**になる。**未定義動作を、実行前に見つける手段**になる。

```cpp diffcc diag
#include <climits>

constexpr int big() { return INT_MAX + 1; }
constexpr int k = big();                            // オーバーフロー：定数式ではない
consteval int sq(int n) { return n * n; }
int main() {
    int n = 3;
    return sq(n) + k;                               // n は定数式ではない
}
```

```text
[g++ 15.3.0]
main.cpp:3:38: warning: integer overflow in expression of type 'int' results in '-2147483648' [-Woverflow]
main.cpp:3:38: error: overflow in constant expression [-fpermissive]
main.cpp:8:14: error: call to consteval function 'sq(n)' is not a constant expression
main.cpp:8:15: error: the value of 'n' is not usable in a constant expression
[clang++ 21.1.8]
main.cpp:3:38: warning: overflow in expression; result is -2'147'483'648 with type 'int' [-Winteger-overflow]
main.cpp:3:15: error: constexpr function never produces a constant expression [-Winvalid-constexpr]
main.cpp:4:15: error: constexpr variable 'k' must be initialized by a constant expression
main.cpp:8:12: error: call to consteval function 'sq' is not a constant expression
```

- `constexpr` は「**コンパイル時に計算できる**」ことの保証で、「**必ずコンパイル時に計算する**」ことではない。`constexpr int x = f();` や `static_assert` のように**定数が要る文脈**で初めて保証される。**必ず**にしたいなら `consteval`（または `constexpr` 変数に代入）。
- C++23 の **`if consteval`** で、コンパイル時と実行時で処理を分けられる（1 章の例）。

---

## 5. 判断の型

| 状況 | 判断 |
| --- | --- |
| 小さな無名の関数（アルゴリズムの引数） | ラムダ |
| 状態や複数の関数を持つ | 関数オブジェクト（クラス）にする |
| 作った時点の値を使う | **値キャプチャ**（`[x]`） |
| クロージャを関数の外へ出す・保存する | **値キャプチャ**。参照キャプチャを避ける |
| コピーできない値を持たせる | 初期化つきキャプチャ `[p = std::move(p)]` |
| メンバ関数の中のラムダ | `[this]` か `[*this]`。`[=]` に頼らない |
| コールバックを保存する | `std::function` |
| コールバックを呼ぶだけの関数 | テンプレート引数 `F`（`std::function` は不要） |
| 定数にしたい値・小さな計算 | `constexpr` 変数・関数 |
| 実行時に呼んではいけない | `consteval` |

## 6. 落としやすい点

1. **参照キャプチャのクロージャが、変数より長生きする**（`stack-use-after-return`）。
2. **`[=]` は `this` ポインタをコピー**する（メンバのコピーではない。C++20 で非推奨）。
3. **`[x]` は作った時点の値**。後で元を変えても反映されない。
4. **ラムダの `operator()` は `const`**。値キャプチャの変更は `mutable`。
5. **`std::function` は空かもしれない**（呼ぶと `bad_function_call`）。
6. **`std::function` を引数に使うと、間接呼び出しと割り当ての費用**がかかる。
7. **`constexpr` は「必ずコンパイル時」ではない**。必ずなら `consteval`。
8. **`constexpr` 関数の中の未定義動作は、コンパイル時評価で初めて見つかる**。
9. **キャプチャのあるラムダは、関数ポインタに変換できない**。
10. **ジェネリックラムダの `auto` の昇格**（7 章と同じ）。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| ラムダ式はクロージャ型の関数オブジェクトを作る。`operator()` は既定で `const`、`mutable` で外せる | `[expr.prim.lambda]`（N4861／N4950 とも 7.5.5）・`[expr.prim.lambda.closure]`（N4861 7.5.5.1／N4950 7.5.5.2）。実行：1 節・2 節の例（`counter()` が `1`・`2`） |
| キャプチャの種類（値・参照・初期化つき・`this`・`*this`） | `[expr.prim.lambda.capture]`（N4861 7.5.5.2／N4950 7.5.5.3）。実行：2 節の例（`1 99 12`／`7 1`） |
| キャプチャの無いラムダは関数ポインタに変換できる | `[expr.prim.lambda.closure]`（N4861 7.5.5.1／N4950 7.5.5.2）。実行：1 節の例（`2`）。`sizeof` は **この環境の結果**（規格が決めない） |
| ジェネリックラムダ（C++14）とテンプレート引数つきラムダ（C++20） | `[expr.prim.lambda]`（N4861／N4950 とも 7.5.5）。実行：2 節の例（`3.5 42 2`） |
| 参照キャプチャが元より長生きするとぶら下がる（未定義） | `[expr.prim.lambda.capture]`（N4861 7.5.5.2／N4950 7.5.5.3）・`[basic.life]`（N4861／N4950 とも 6.7.3）。実行：2-1 の ASan（`stack-use-after-return`） |
| `[=]` による `this` の暗黙キャプチャは C++20 で非推奨 | `[depr.capture.this]`（N4861 D.2／N4950 D.3）。実行：2-1 の `diagsev`（g++・clang++ とも警告） |
| `std::function` は型消去の入れ物、空を呼ぶと `bad_function_call` | `[func.wrap.func]`（N4861 20.14.16.2／N4950 22.10.17.3）。実行：1 節の例（保持と置き換え）、3 節の例（`0 bad_function_call`） |
| `constexpr` 関数・変数、`consteval`、定数式での未定義動作の拒否 | `[dcl.constexpr]`（N4861 9.2.5／N4950 9.2.6）・`[expr.const]`（N4861／N4950 とも 7.7）。実行：4 節の例（`120 24 36`）、4-1 の `diffcc`（オーバーフローと `consteval` への実行時の引数がエラー） |
