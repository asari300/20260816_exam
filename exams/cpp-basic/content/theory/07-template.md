---
title: テンプレート（関数・クラス・推論・特殊化・concepts の入口）
order: 7
field: テンプレート
desc: 関数テンプレートとクラステンプレート、テンプレート引数の推論と転送参照、特殊化（完全・部分）、可変引数と畳み込み式、if constexpr、std::forward、concepts と requires、依存名と typename、型の昇格
---

# テンプレート（関数・クラス・推論・特殊化・concepts の入口）

この章が終わると、次のことができる。

- **関数テンプレート・クラステンプレート**を書き、**テンプレート引数の推論**（値・参照・転送参照）の結果を言える。
- **特殊化**（完全・部分）と、`if constexpr` による分岐を使い分けられる。
- **転送参照と `std::forward`** で、引数の左辺値・右辺値の区別を保って渡せる。
- **concepts（C++20）**で、テンプレート引数の条件を書き、エラーを読みやすくできる。
- テンプレート特有の落とし穴（**整数昇格・`typename`・推論の衝突**）を避けられる。

教材全体での比重は **9%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`。x86-64 Linux（LP64）。C のマクロや `void *` の代わりに、**型を保ったまま総称的に書く**道具がテンプレート。

---

## 1. 関数テンプレート

`template <typename T>` を前に置くと、`T` を**型の引数**にした関数の**型板**になる。呼び出しの引数から `T` が**推論**され、**使われた型ごとに関数が生成**される（インスタンス化）。

```cpp
#include <iostream>
#include <string>

template <typename T>
T maxv(T a, T b) { return a < b ? b : a; }

template <typename T, typename U>
auto sum(T a, U b) { return a + b; }

int main() {
    std::cout << maxv(1, 2) << ' ' << maxv(1.5, 0.5) << ' ' << maxv<double>(1, 2.5) << ' '
              << maxv(std::string("a"), std::string("b")) << '\n';
    std::cout << sum(1, 2.5) << ' ' << sum(std::string("x"), "y") << '\n';
}
```

```text
2 1.5 2.5 b
3.5 xy
```

- `maxv<double>(1, 2.5)` のように `T` を**明示**できる（引数は `double` に変換される）。
- **推論が衝突する**（`maxv(1, 2.5)` は `T` が `int` と `double`）とエラーになる。型を揃えるか、明示するか、引数ごとに別の型パラメータ（`sum`）にする。

```cpp diagsev
template <typename T> T maxv(T a, T b) { return a < b ? b : a; }
int main() { return maxv(1, 2.5); }
```

```text
main.cpp:2:25: error: no matching function for call to 'maxv(int, double)'
```

- テンプレートは**使われて初めてインスタンス化**され、`T` が `<` を持たなければ**使った所でエラー**になる（定義だけでは検査されない部分がある）。エラー文は長くなる（概念を使うと短くなる。4 節）。
- **テンプレートの定義は、ふつう使う側から見えるヘッダに書く**（インスタンス化にはその場で定義が要る）。複数の翻訳単位に同じ定義があっても ODR 違反ではない（1 章）。

### 1-1. 推論の規則

関数の引数の型からのテンプレート引数の推論は、**`auto` の推論（2 章）と同じ規則**。引数を `T`・`T &`・`T &&` のどれで受けるかで結果が変わる。

```cpp
#include <iostream>
#include <type_traits>

template <typename T> constexpr const char *kind() {
    if constexpr (std::is_same_v<T, int>) return "int";
    else if constexpr (std::is_same_v<T, const int>) return "const int";
    else if constexpr (std::is_same_v<T, int &>) return "int&";
    else if constexpr (std::is_same_v<T, int *>) return "int*";
    else return "other";
}
template <typename T> const char *deduce_val(T) { return kind<T>(); }
template <typename T> const char *deduce_ref(T &) { return kind<T>(); }
template <typename T> const char *deduce_fwd(T &&) { return kind<T>(); }

int main() {
    int x = 1;
    const int cx = 2;
    int a[3] = {};
    std::cout << deduce_val(x) << ' ' << deduce_val(cx) << ' ' << deduce_val(a) << '\n';
    std::cout << deduce_ref(x) << ' ' << deduce_ref(cx) << '\n';
    std::cout << deduce_fwd(x) << ' ' << deduce_fwd(1) << '\n';
}
```

```text
int int int*
int const int
int& int
```

- `T`（値渡し）は**参照と `const` を落とし**、配列はポインタになる（`int`・`int`・`int*`）。
- `T &` は `const` を**残す**（`cx` から `T` は `const int`）。
- **`T &&` はテンプレート引数のときだけ「転送参照」**。左辺値を渡すと `T` が `int &` に、右辺値を渡すと `int` になる（**参照の折りたたみ**。`[temp.deduct.call]`（N4861 13.10.2.1／N4950 13.10.3.2））。**`std::vector<T> &&` のような形は転送参照ではない**。クラステンプレートのメンバ関数の `void f(T &&)` も、`T` がクラスの引数として決まっているので**ただの右辺値参照**（`S<int>` の `f(x)` に左辺値は渡せない）。`const T &&` も転送参照ではない。
- 推論に**使われないもの**: `{1, 2}` のような波括弧の並び（`f(T)` に `f({1, 2})` はエラー。`auto a = {1, 2};` だけが特別に `initializer_list` になる）と、**既定引数**（`template <typename T> void k(T a = 5);` に `k()` とだけ書くと `T` が決まらずエラー。`k<int>()` なら通る）。

### 1-2. 転送参照と `std::forward`

転送参照で受けた引数を**別の関数に渡す**とき、**名前を付けた引数は左辺値**になってしまう（5 章）。**`std::forward<T>(x)`** は、**元が右辺値だったときだけ右辺値にキャスト**し、左辺値・右辺値の区別を保つ（完全転送）。

```cpp
#include <iostream>
#include <utility>

struct Noisy {
    Noisy() = default;
    Noisy(const Noisy &) { std::cout << "copy\n"; }
    Noisy(Noisy &&) noexcept { std::cout << "move\n"; }
};
void sink(Noisy) {}

template <typename T> void wrap_bad(T &&x) { sink(x); }                     // 常にコピー
template <typename T> void wrap_good(T &&x) { sink(std::forward<T>(x)); }   // 区別を保つ

int main() {
    Noisy n;
    wrap_bad(Noisy());       // コピー
    wrap_good(Noisy());      // ムーブ
    wrap_good(n);            // 左辺値：コピー
}
```

```text
copy
move
copy
```

- `std::make_unique`・`std::vector::emplace_back` などは、この形で引数を**コンストラクタまで転送**している（8・10 章）。

---

## 2. クラステンプレートと特殊化

クラスもテンプレートにできる。**C++17 から、コンストラクタの引数からテンプレート引数を推論**できる（CTAD。**コンストラクタの無い集成体の `Box b{3};` が推論できるのは C++20 から**で、`-std=c++17` では g++・clang++ ともエラー。`[over.match.class.deduct]`（N4861 12.4.1.8／N4950 12.2.2.9））。

```cpp
#include <iostream>
#include <utility>
#include <vector>

template <typename T> struct Box {
    T v;
    T get() const { return v; }
};

template <typename T> struct Printer {                    // 一次テンプレート
    static void print(const T &v) { std::cout << "value " << v << '\n'; }
};
template <typename T> struct Printer<T *> {               // 部分特殊化：ポインタ
    static void print(T *p) { std::cout << "pointer to " << *p << '\n'; }
};
template <> struct Printer<bool> {                        // 完全特殊化
    static void print(bool b) { std::cout << (b ? "yes" : "no") << '\n'; }
};

int main() {
    Box b{3};                       // Box<int>
    std::pair p{1, 2.5};            // std::pair<int, double>
    std::vector v{1, 2, 3};         // std::vector<int>
    std::cout << b.get() << ' ' << p.second << ' ' << v.size() << '\n';
    int n = 7;
    Printer<int>::print(n);
    Printer<int *>::print(&n);
    Printer<bool>::print(true);
}
```

```text
3 2.5 3
value 7
pointer to 7
yes
```

- **完全特殊化**（`template <>`）は特定の引数だけを別実装にする。**部分特殊化**（`Printer<T *>`）は引数の「形」で選ぶ。**部分特殊化はクラステンプレートと変数テンプレートだけ**で、関数テンプレートにはできない（`[temp.class.spec]`（N4861 13.7.5。N4950 では名前が `[temp.spec.partial]`・13.7.6）・`[temp.expl.spec]`（N4861 13.9.3／N4950 13.9.4））。
- 関数で「型ごとの別実装」が欲しいときは、**特殊化よりオーバーロード**（2 章）か `if constexpr`（3 節）を使う（関数の特殊化はオーバーロード解決の対象にならず、意図しない関数が選ばれることがある）。
```cpp
#include <iostream>

template <typename T> void f(T) { std::cout << "1: primary\n"; }
template <> void f(int *) { std::cout << "specialization of 1\n"; }   // 1 の T = int * の特殊化
template <typename T> void f(T *) { std::cout << "2: overload for T *\n"; }

int main() {
    int n = 0;
    f(&n);
}
```

```text
2: overload for T *
```

- 上の例では、`f(&n)` は**特殊化ではなく、後から宣言したオーバーロード 2 を選ぶ**（オーバーロード解決は一次テンプレートだけで行い、その後で選ばれたものの特殊化を探すため）。宣言の順序で結果が変わる罠なので、**関数の特殊化を避けてオーバーロードにする**。
- **非型テンプレート引数**（`template <int N>`）で値を渡せる（`std::array<int, 3>` の `3`）。

### 2-1. 可変引数テンプレートと畳み込み式

`typename... Ts` で**任意個の型**を受ける（可変引数テンプレート）。`(xs + ...)` の**畳み込み式**（C++17）で、引数列に演算子を適用する。

```cpp
#include <iostream>

template <typename... Ts> auto sum(Ts... xs) { return (xs + ...); }
template <typename... Ts> void print_all(const Ts &...xs) { ((std::cout << xs << ' '), ...); std::cout << '\n'; }

template <int N> struct Fact { static constexpr int value = N * Fact<N - 1>::value; };
template <> struct Fact<0> { static constexpr int value = 1; };

int main() {
    std::cout << sum(1, 2, 3) << ' ' << sum(1.5, 2) << '\n';
    print_all(1, "two", 3.0);
    std::cout << Fact<5>::value << '\n';
}
```

```text
6 3.5
1 two 3 
120
```

- 畳み込み式で、**引数が 0 個**のとき使える演算子は `&&`（`true`）・`||`（`false`）・`,`（`void()`）だけ。`(xs + ...)` に引数 0 個で呼ぶとエラー（g++・clang++ とも）。
- `Fact<5>` は**コンパイル時の再帰**。今は `constexpr` 関数（11 章）で書くほうが読みやすい。

---

## 3. `if constexpr` と SFINAE

型によって処理を分けたいとき、C++17 の **`if constexpr`** は、**条件が偽の枝をインスタンス化しない**（その型では**コンパイルできなくてよい**）。前節の `kind()` がその例。

- **テンプレートの外**の `if constexpr` は、偽の枝も**ふつうに検査される**（未宣言の名前があればエラー）。テンプレートの中でも、**`T` に依存しない名前**（未宣言の関数など）は定義の時点で検査される。捨てられるのは、`T` に依存する部分（`T::nope()` など）のインスタンス化だけ（g++・clang++ で確かめた）。
- 通常の `if` では、**両方の枝が型検査される**（`T` が `int` のとき `T::size()` を書いた枝でエラーになる）。
- 古い書き方は **SFINAE**（置換の失敗はエラーでなく候補から外す）で、`std::enable_if` を使った。**今は `if constexpr` と concepts（次節）で書く**。

---

## 4. concepts（C++20）

**concept** は、テンプレート引数が満たすべき条件に名前を付けたもの。`requires` 節・制約つきの型パラメータ・`auto` に付けて使う。条件を満たさないと、**「何が足りないか」を直接指す**診断になる。

```cpp
#include <concepts>
#include <iostream>

template <std::integral T> T twice(T v) { return v * 2; }                         // 標準の concept

template <typename T> concept Printable = requires(T t) { std::cout << t; };      // 自作の concept
void show(Printable auto x) { std::cout << x << '\n'; }                           // 略記の関数テンプレート

template <typename T> requires std::floating_point<T> T half(T v) { return v / 2; }

int main() {
    std::cout << twice(21) << ' ' << half(3.0) << '\n';
    show(5);
    show("s");
}
```

```text
42 1.5
5
s
```

```cpp diagsev
#include <concepts>
template <std::integral T> T twice(T v) { return v * 2; }
int main() { return twice(1.5); }
```

```text
main.cpp:3:26: error: no matching function for call to 'twice(double)'
```

- 制約を満たさない呼び出し（`twice(1.5)`）は、**テンプレートの中ではなく呼び出しの所で**エラーになる（`[temp.constr]`（N4861／N4950 とも 13.5）・`[temp.concept]`（N4861 13.7.8／N4950 13.7.9））。制約を使うと、`std::sort` に `<` の無い型を渡したときのような**長いエラーが短く**なる。
- `<concepts>` の `std::integral`・`std::floating_point`・`std::same_as`・`std::convertible_to`、`<iterator>` の `std::forward_iterator`、`<ranges>` の `std::ranges::range` などが標準。**自作するより標準を探す**。

---

## 5. 落とし穴

### 5-1. 整数昇格はテンプレートでも起きる

`T` が `char` や `short` でも、`a + b` は**整数昇格**（`c-basic` 3 章）で `int` になる。`auto` の戻り値は `int` に推論される。

```cpp
#include <iostream>
#include <type_traits>

template <typename T> auto add(T a, T b) { return a + b; }

int main() {
    static_assert(std::is_same_v<decltype(add<char>('a', 'b')), int>);
    static_assert(std::is_same_v<decltype(add<short>(1, 2)), int>);
    static_assert(std::is_same_v<decltype(add<unsigned char>(1, 2)), int>);
    static_assert(std::is_same_v<decltype(add<long>(1, 2)), long>);
    std::cout << add<char>(100, 100) << '\n';           // char に収まらないが、int なので 200
}
```

```text
200
```

- 戻り値を `T` に**固定**したいなら `-> T` と書く（このときは `char` に収まらない値が**変換**される）。

### 5-2. 依存名には `typename` が要る

`T::value_type` のように、**`T` に依存する名前が型を指す**ときは `typename` を前に付ける（付けないと、値として読まれる。`[temp.res]`（N4861／N4950 とも 13.8））。

```cpp diffcc diag
template <typename T> void f() { T::value_type x; (void)x; }
int main() {}
```

```text
[g++ 15.3.0]
main.cpp:1:34: error: need 'typename' before 'T::value_type' because 'T' is a dependent scope [-Wtemplate-body]
main.cpp:1:57: error: 'x' was not declared in this scope [-Wtemplate-body]
[clang++ 21.1.8]
main.cpp:1:34: error: missing 'typename' prior to dependent type name 'T::value_type'
```

- C++20 で `typename` が不要な文脈が増えた（戻り値型・メンバ宣言など）が、**上のような変数宣言では要る**。

---

## 6. 判断の型

| 状況 | 判断 |
| --- | --- |
| 型だけ違う同じ処理 | 関数テンプレート（`void *`・マクロにしない） |
| 引数の型が衝突する | 型パラメータを分ける。または明示する |
| 引数を別の関数へそのまま渡す | **転送参照 `T &&` と `std::forward<T>`** |
| 型ごとに別の実装（関数） | オーバーロードか `if constexpr`。**関数の特殊化は避ける** |
| 型ごとに別の実装（クラス） | 部分特殊化・完全特殊化 |
| 型に条件を付ける | **concepts**（`requires`・標準の concept） |
| 任意個の引数 | 可変引数テンプレートと畳み込み式 |
| `T::型名` を書く | `typename` を付ける |
| 戻り値が `char`・`short` の演算 | 昇格に注意。`-> T` で固定 |

## 7. 落としやすい点

1. **推論の衝突**（`maxv(1, 2.5)`）。
2. **値渡しの `T` は `const`・参照を落とす**。配列はポインタになる。
3. **`T &&` が転送参照なのは、テンプレート引数のときだけ**（`std::vector<T> &&` は右辺値参照）。
4. **転送参照の引数を `std::forward` せずに渡す**とコピーになる。
5. **関数テンプレートの特殊化**がオーバーロード解決で選ばれず、意図しない関数が呼ばれる。
6. **整数昇格**（`add<char>` は `int`）。
7. **`typename` の付け忘れ**。
8. **定義を `.cpp` に書き、使う側で見えない**（リンクエラー）。ヘッダに書く。
9. **エラーが長い**ので、制約（concepts）で早めに止める。
10. **`std::enable_if` を新しく書かない**。`if constexpr` と concepts。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 関数テンプレートの引数推論、衝突はエラー | `[temp.deduct]`（N4861 13.10.2／N4950 13.10.3）・`[temp.deduct.call]`（N4861 13.10.2.1／N4950 13.10.3.2）。実行：1 節の例と `diagsev` |
| 値渡しは参照・`const` を落とし、`T &` は `const` を残す。`T &&` は転送参照 | `[temp.deduct.call]`（N4861 13.10.2.1／N4950 13.10.3.2）・`[temp.deduct.partial]`（N4861 13.10.2.4／N4950 13.10.3.5）。実行：1-1 の例（`int int int*`／`int const int`／`int& int`） |
| 参照の折りたたみ・`std::forward` による完全転送 | `[dcl.ref]`（N4861 9.3.3.2／N4950 9.3.4.3）・`[forward]`（N4861 20.2.4／N4950 22.2.4）。実行：1-2 の例（`copy`／`move`／`copy`） |
| クラステンプレートの実引数推論（CTAD、C++17） | `[over.match.class.deduct]`（N4861 12.4.1.8／N4950 12.2.2.9）。実行：2 節の例 |
| 部分特殊化・完全特殊化（関数に部分特殊化は無い） | `[temp.class.spec]`（N4861 13.7.5。N4950 では名前が `[temp.spec.partial]`・13.7.6）・`[temp.expl.spec]`（N4861 13.9.3／N4950 13.9.4）。実行：2 節の 2 つの例（後者は、特殊化でなく後から宣言したオーバーロードが選ばれた） |
| 畳み込み式（C++17） | `[expr.prim.fold]`（N4861／N4950 とも 7.5.6）。実行：2-1 の例 |
| `if constexpr` は偽の枝をインスタンス化しない | `[stmt.if]`（N4861 8.5.1／N4950 8.5.2）。実行：1-1 の `kind()` |
| concepts と `requires`、制約を満たさない呼び出しはその場でエラー | `[temp.constr]`（N4861／N4950 とも 13.5）・`[temp.concept]`（N4861 13.7.8／N4950 13.7.9）・`[expr.prim.req]`（N4861／N4950 とも 7.5.7）。実行：4 節の例と `diagsev` |
| 昇格はテンプレートの中でも起きる | `[expr.arith.conv]`（N4861／N4950 とも 7.4）・`[conv.prom]`（N4861 7.3.6／N4950 7.3.7）。実行：5-1 の `static_assert` 群（`200`） |
| 依存名が型を指すときは `typename` が要る | `[temp.res]`（N4861／N4950 とも 13.8）。実行：5-2 の `diffcc`（g++・clang++ ともエラー。**エラーの数と文面は違う**） |
