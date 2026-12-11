---
title: 例外と未定義動作・安全な書き方（例外・noexcept・サニタイザ・警告）
order: 12
field: 例外と未定義動作・安全な書き方
desc: 例外の投げ方と捕まえ方、値で捕まえる誤り、throw と throw e の違い、noexcept と std::terminate、デストラクタの例外、optional と expected、未定義・処理系定義・未規定・不適格、サニタイザと警告、最適化と未定義動作
---

# 例外と未定義動作・安全な書き方（例外・noexcept・サニタイザ・警告）

この章が終わると、次のことができる。

- **例外**（`throw`・`try`・`catch`）を、**参照で捕まえ**、再送出を `throw;` で書ける。
- **`noexcept` と `std::terminate`**、**デストラクタから例外を出してはいけない**理由を説明できる。
- 例外を使わない失敗の表し方（`std::optional`・`std::expected`）を選べる。
- **未定義・処理系定義・未規定・不適格（診断不要）**を区別し、未定義動作を**サニタイザと警告**で見つけられる。
- C++ の**安全な書き方**（RAII・コンテナ・スマートポインタ・`const`・`enum class`・初期化）をまとめて言える。

教材全体での比重は **7%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`（C++23 の例だけ `-std=c++23`）、メモリや未定義動作に触れる例は `-g -fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。**未定義動作を含む例の「出力」は事実として載せない**。載せるのは、サニタイザや警告の**報告**と、「規格が値を保証しない」という事実だけ。C の同じ話題は `c-basic` 12 章。

---

## 1. 例外

エラーを**戻り値で返す**代わりに、**`throw` で投げ、呼び出し側のどこかの `catch` が受ける**。投げられると、**スタックを巻き戻しながら**（4 章）、各スコープのデストラクタが走り、**型が合う最初の `catch`** に制御が移る（`[except.handle]`（N4861／N4950 とも 14.4））。

```cpp
#include <iostream>
#include <stdexcept>

struct MyError : std::runtime_error {
    using std::runtime_error::runtime_error;
};

void f(int x) {
    if (x == 1) throw MyError("my");
    if (x == 2) throw std::out_of_range("range");
    if (x == 3) throw 42;
}

int main() {
    for (int i = 1; i <= 3; i++) {
        try {
            f(i);
        } catch (const MyError &e) {                  // 派生を先に
            std::cout << "MyError " << e.what() << '\n';
        } catch (const std::exception &e) {           // 標準の例外の基底
            std::cout << "exception " << e.what() << '\n';
        } catch (...) {                               // 何でも（型が分からない）
            std::cout << "unknown\n";
        }
    }
}
```

```text
MyError my
exception range
unknown
```




- **どんな型でも投げられる**が、`std::exception` を継承した型（`std::runtime_error`・`std::out_of_range` など）を投げ、`what()` でメッセージを読むのが標準的。
- **`catch` は上から順に試す**ので、**派生クラスを先に**書く（基底を先にすると派生には届かない）。
- **参照で捕まえる**（`const T &`）。**値で捕まえると、派生がスライスされる**（6 章）。

```cpp warn
#include <iostream>
#include <stdexcept>

struct Base : std::exception { const char *what() const noexcept override { return "base"; } };
struct Derived : Base { const char *what() const noexcept override { return "derived"; } };

int main() {
    try {
        try { throw Derived(); }
        catch (Base &) { throw; }                  // 再送出：元の Derived のまま
    } catch (const Derived &d) { std::cout << "rethrow keeps " << d.what() << '\n'; }
    try {
        try { throw Derived(); }
        catch (Base &b) { throw b; }               // コピーして投げ直す：Base にスライスされる
    } catch (const Derived &) { std::cout << "derived\n"; }
    catch (const Base &b) { std::cout << "sliced " << b.what() << '\n'; }
    try { throw Derived(); }
    catch (Base b) { std::cout << "by value " << b.what() << '\n'; }   // 値で捕まえる
}
```

```text
rethrow keeps derived
sliced base
by value base
```




- **再送出は `throw;`**（元のオブジェクトのまま）。`throw b;` は**今の型（`Base`）でコピーして投げる**。g++ は値で捕まえる `catch (Base b)` を警告した（`-Wcatch-value`）。

### 1-1. `noexcept` と `std::terminate`

**捕まえられなかった例外**、**`noexcept` の関数から出た例外**、**デストラクタから出た例外**（既定でデストラクタは `noexcept`）は、**`std::terminate`**（既定で `abort`）になる。

```cpp rc
#include <iostream>

int main() {
    std::cout << "before\n" << std::flush;
    throw 1;                                          // 捕まえる人がいない
}
```

```text
before
[終了コード 134]
```




```cpp rc warn
#include <iostream>

void f() noexcept { throw 2; }                        // noexcept から出る
int main() {
    std::cout << "start\n" << std::flush;
    try { f(); } catch (...) { std::cout << "caught\n"; }   // 捕まえられない：terminate
}
```

```text
start
[終了コード 134]
```




```cpp rc warn
struct D { ~D() { throw 1; } };                       // デストラクタは暗黙に noexcept

int main() {
    try { D d; } catch (...) {}                       // 巻き戻しで ~D が例外を出す：terminate
}
```

```text
[終了コード 134]
```




- **捕まえられない例外では、スタックが巻き戻されるかどうか自体が処理系定義**（`[except.handle]`（N4861／N4950 とも 14.4））。局所オブジェクトのデストラクタが走らないことがあり、`G` のデストラクタが `~G` と出力するクラスを `main` に置いて `throw 1;` すると、g++・clang++ とも `~G` は出ずに `terminate` になった。**デストラクタでの後始末は、例外が捕まえられる場合にだけ当てにできる**。
- どれも**終了コード 134**（`abort` による）。2 つ目も `caught` は出ない。**g++・clang++ とも警告した**（`-Wterminate`・`-Wexceptions`）。規格上は `std::terminate` が呼ばれる（`[except.terminate]`（N4861 14.6.1／N4950 14.6.2）・`[except.spec]`（N4861／N4950 とも 14.5））。
- **デストラクタから例外を出さない**。解放で失敗しうるなら、**ログに書く・飲み込む**か、別に `close()` のような関数を用意する。**巻き戻し中に、デストラクタの外へ例外が出る**と、必ず `terminate`（デストラクタの中で投げて**その中で捕まえる**なら問題ない）。
- **ムーブ操作・`swap`・デストラクタには `noexcept`**（5 章）。
- **コンストラクタの function-try-block**（`W() try : t() { } catch (int) { … }`）は、メンバ初期化子で出た例外を捕まえられるが、**ハンドラの終わりで例外が自動的に再送出される**（`W` は作られなかった）。g++・clang++ で確かめた。

### 1-2. 例外の安全性

例外が出ても壊れないことを、**保証の強さ**で言う。

| 保証 | 意味 |
| --- | --- |
| 例外を出さない（`noexcept`） | 失敗しない操作（ポインタの付け替え・`swap`） |
| 強い保証 | **失敗したら、操作の前の状態に戻る**（コピーしてから入れ替える：5 章の代入） |
| 基本保証 | 失敗しても、**資源は漏れず、オブジェクトは有効な状態**（値は未規定でもよい） |

- **RAII**（4 章）を守れば、リークは自動で防がれる（基本保証の土台）。生の `new` と `delete` の間に例外が出ると、`delete` は走らない。

### 1-3. 例外を使わない失敗の表し方

「失敗が普通に起こる」（見つからない・入力が不正）なら、例外より**戻り値で表す**ほうが素直なことがある。

```cpp std=c++23
#include <expected>
#include <iostream>
#include <optional>
#include <string>

std::optional<int> find_even(int a, int b) {
    if (a % 2 == 0) return a;
    if (b % 2 == 0) return b;
    return std::nullopt;
}
std::expected<int, std::string> parse(const std::string &s) {
    if (s.empty()) return std::unexpected("empty");
    return std::stoi(s);
}

int main() {
    std::cout << find_even(3, 4).value_or(-1) << ' ' << find_even(3, 5).value_or(-1) << '\n';
    auto r = parse("12");
    auto e = parse("");
    std::cout << r.value() << ' ' << e.error() << ' ' << e.has_value() << '\n';
}
```

```text
4 -1
12 empty 0
```




- **`std::optional<T>`**（C++17）は「値があるかもしれない」、**`std::expected<T, E>`**（C++23）は「値か、失敗の理由 `E`」。**既存の API が例外か戻り値か**で選ぶ。
- 本教材の環境で `std::expected` が使える版は 1 章の表（GCC 12・libc++ 16 から）。

---

## 2. 未定義動作とその見つけ方

C++ の用語は C と同じ（`c-basic` 12 章）。**規格は「プログラムが何をしてよいか」を 4 段階で区別する**。

| 区分 | 意味 | 例 |
| --- | --- | --- |
| 未定義動作（`[defns.undefined]`（N4861 3.30／N4950 3.65）） | 規格が**何も要求しない**。診断も、動作も保証されない | 範囲外の添字・符号付きオーバーフロー・ぶら下がり参照・二重解放・非仮想デストラクタでの `delete` |
| 処理系定義動作（`[defns.impl.defined]`（N4861 3.13／N4950 3.26）） | 処理系が**決めて、文書化する** | `sizeof(int)`・素の `char` の符号・`INT_MAX` の値 |
| 未規定動作（`[defns.unspecified]`（N4861 3.31／N4950 3.66）） | 処理系が決めるが、**文書化は不要**（選択肢は規格が示す） | **関数の引数の評価順序**（3 章：g++ と clang++ で逆）・`std::unordered_map` の走査順 |
| 不適格（`[defns.ill.formed]`（N4861 3.12／N4950 3.25））・診断不要 | 規格違反。**診断が要るもの**と**診断不要**（ODR 違反など）がある | `{}` の縮小変換（診断が要る・2 章）、ODR 違反（診断不要・1 章） |

- **未定義動作は「プログラムのどこか 1 か所」ではなく、実行全体**に効く（最適化は未定義動作が起きないという前提で行われる）。
- **コンパイル時評価（`constexpr`）は未定義動作を拒否する**（11 章）。

### 2-1. サニタイザ

**コンパイラが実行時の検査を埋め込む**オプション。`-g -fsanitize=address,undefined` で、メモリの誤りと多くの未定義動作を**実行時に報告**する（開発・テスト用。実行が遅くなる）。

| オプション | 見つけるもの |
| --- | --- |
| `-fsanitize=address`（ASan） | ヒープ・スタックの範囲外・解放後の使用・二重解放・`new[]` と `delete` の不一致・（LSan）リーク |
| `-fsanitize=undefined`（UBSan） | 符号付きオーバーフロー・シフトの誤り・`nullptr` の逆参照・配列の範囲外・**`vptr`（C++）：型の違うオブジェクトへのメンバ呼び出し** |

〔補足〕`-fsanitize=thread`（データ競合）・`-fsanitize=memory`（未初期化の読み取り。clang のみ）はこの環境で動かしていない。

```cpp san
#include <climits>
#include <iostream>

int main() {
    int x = INT_MAX;
    int y = x + 1;                 // 符号付きオーバーフロー：未定義
    std::cout << (y < 0) << '\n';
}
```

```text
1
main.cpp:6: runtime error: signed integer overflow: 2147483647 + 1 cannot be represented in type 'int'
```




- UBSan が `signed integer overflow: 2147483647 + 1 cannot be represented in type 'int'` を報告した。**プログラムはその後も続き、出力 `1` はこの環境のこの実行の結果にすぎない**（規格は何も保証しない）。

```cpp san diffcc warn
struct Base { virtual ~Base() = default; };
struct Derived : Base { int extra = 0; };

int main() {
    Base b;
    Derived &d = static_cast<Derived &>(b);      // 実体は Base：下向きの変換の誤り
    return d.extra;
}
```

```text
[g++ 15.3.0]
main.cpp:7: runtime error: member access within address 0x… which does not point to an object of type 'Derived'
ERROR: AddressSanitizer: stack-buffer-overflow
[clang++ 21.1.8]
ERROR: AddressSanitizer: stack-buffer-overflow
```




- 下向きの変換の誤りを、**g++ の UBSan は `vptr` 検査で報告**した（`does not point to an object of type 'Derived'`）。**clang++ は報告せず、AddressSanitizer の `stack-buffer-overflow` だけ**だった（ASan が先に止めた。どちらも未定義動作を見つけてはいる）。**ツールの検出の有無は処理系・オプション・実行で違う**。

### 2-2. 最適化と未定義動作

未定義動作があると、**最適化の水準で結果が変わる**。**符号付きオーバーフローが起きない前提**で `x + 1 > x` を常に真と畳む例を、**同じコードで** `-O0`・`-O2`・`-fwrapv`（符号付きオーバーフローを 2 の補数の巻き戻りと定める拡張）で動かす。

```cpp diffcc
#include <iostream>

bool f(int x) { return x + 1 > x; }
int main() { std::cout << f(2147483647) << '\n'; }
```

```text
[g++ 15.3.0]
1
[clang++ 21.1.8]
0
```




```cpp O2
#include <iostream>

bool f(int x) { return x + 1 > x; }
int main() { std::cout << f(2147483647) << '\n'; }
```

```text
1
```




```cpp flags=-fwrapv
#include <iostream>

bool f(int x) { return x + 1 > x; }
int main() { std::cout << f(2147483647) << '\n'; }
```

```text
0
```




- **`-O0` で g++ と clang++ の答えが違い、`-O2` で揃い、`-fwrapv` で 0 になった**。**どれも規格が保証する値ではない**（未定義動作）。「テストで通った」は安全の証拠にならない。
- **評価の順序と未定義動作**：**C++17 から**、代入の右辺（値の計算と副作用）が左辺より先に終わると決まった。規格の例（`[intro.execution]` の例）では、`i = i++ + 1;` は**定義されている**（`i` が 1 増える）。**`i = i++ + i;` は未定義**（同じ変数への書き込みと読み出しの順序が決まっていない）。C++14 までは、前者も未定義だった。**同じ変数を 1 つの式の中で変更しながら使わない**。

```cpp warn
#include <iostream>

int main() {
    int i = 1;
    i = i++ + 1;                 // C++17 以降は定義されている：i は 2
    std::cout << i << '\n';
}
```

```text
2
```


- g++ は上の例に `-Wsequence-point` を出した（**警告が出ても、規格が未定義と言うわけではない**）。clang++ は警告しなかった。

```cpp diffcc diag
int main() {
    int i = 1;
    i = i++ + i;                 // 未定義：書き込みと読み出しが順序づけられていない
    return i;
}
```

```text
[g++ 15.3.0]
main.cpp:3:7: warning: operation on 'i' may be undefined [-Wsequence-point]
main.cpp:3:7: warning: operation on 'i' may be undefined [-Wsequence-point]
[clang++ 21.1.8]
main.cpp:3:10: warning: unsequenced modification and access to 'i' [-Wunsequenced]
```


---

## 3. 警告とコンパイラの使い方

- **`-Wall -Wextra -pedantic`** は最低限。**`-Werror`** で警告を止まる条件にする（CI）。本教材の例は警告 0 を条件にしてある。
- **`-Wshadow`**（外側の変数を隠す）と **`-Wconversion`**（値が変わる暗黙の変換）は**別に有効にする**（`-Wall` に入らない）。

```cpp diagsev flags=-Wshadow,-Wconversion
int f(long big) {
    int x = 1;
    {
        int x = 2;
        (void)x;
    }
    int narrow = big;
    return x + narrow;
}
int main() { return f(1L); }
```

```text
main.cpp:4:13: warning: declaration of 'x' shadows a previous local [-Wshadow]
main.cpp:7:18: warning: conversion from 'long int' to 'int' may change value [-Wconversion]
```




- 警告は**最適化の水準・コードの複雑さで出たり出なかったり**する（2 章）。**警告が出ないことは、問題が無いことの証拠ではない**。
- ライブラリの検査も使う：libstdc++ の `_GLIBCXX_ASSERTIONS`（`-O0` で自動、8 章）。

---

## 4. 安全な書き方のまとめ

| 危険な書き方 | 安全な書き方 |
| --- | --- |
| `new`・`delete`・`malloc`・`free` | `std::vector`・`std::make_unique`・`std::make_shared`（10 章）。**所有権を型で表す** |
| C の配列・`char *` | `std::array`・`std::vector`・`std::string`・`std::span`（C++20）。添字は `at()`（8 章） |
| 生の資源（`FILE *`・ロック） | **RAII クラス**（4 章） |
| `(T)x` のキャスト | `static_cast` など（2 章）。`dynamic_cast` を使う前に設計を見直す |
| 未初期化の変数・縮小変換 | **`{}` で初期化**（2 章）。`-Wall -Wextra` |
| `enum`・`NULL`・マクロ | `enum class`・`nullptr`・`constexpr`・`inline` 変数 |
| コピーで大きな値を渡す | `const T &`（3 章）。所有権は `std::move` で移す（5 章） |
| 仮想関数の書き間違い | `override`・`final`・基底に仮想デストラクタ（6 章） |
| 戻り値の無視 | `nodiscard`（3 章） |
| 例外を値で捕まえる・`throw e;` | `catch (const T &)`・`throw;` |
| 例外が出ると壊れる | RAII・`noexcept` のムーブ・コピーしてから入れ替える |
| 検査なしのビルドだけで確認 | **`-fsanitize=address,undefined` を CI に**。`-D_GLIBCXX_ASSERTIONS` |

---

## 5. 判断の型

| 状況 | 判断 |
| --- | --- |
| 失敗が稀（プログラミングの誤り・資源不足） | 例外。呼び出し側が復旧できないなら、捕まえずに終了でもよい |
| 失敗が普通に起こる | `std::optional`・`std::expected`（C++23）・エラーコード |
| `catch` | **`const T &`** で。派生を先に |
| 再送出 | **`throw;`** |
| デストラクタ・ムーブ・`swap` | `noexcept`。例外を出さない |
| 不明な動作を疑う | `-g -fsanitize=address,undefined` で実行 |
| 警告の設定 | `-Wall -Wextra -pedantic`、必要なら `-Wshadow -Wconversion`、`-Werror` |
| 「動いた」ことの意味 | 未定義動作では何も保証しない。**検査つきビルドで通す** |

## 6. 落としやすい点

1. **例外を値で捕まえる**（スライス）。**`throw b;`** で型が変わる。
2. **`catch (Base &)` を `catch (Derived &)` の前に書く**（派生に届かない）。
3. **デストラクタ・`noexcept` 関数から例外**（`std::terminate`）。
4. **捕まえられない例外**（`main` から出ると `terminate`）。
5. **生の `new`/`delete` の間で例外**（リーク）。
6. **未定義動作の出力を「仕様」と思う**（`-O0` と `-O2`、g++ と clang++ で違った）。
7. **サニタイザの沈黙を安全と思う**（検出は処理系・実行で違った）。
8. **`-Wshadow`・`-Wconversion` は `-Wall` に入らない**。
9. **`std::vector::operator[]` の範囲外**は、検査があるビルドでだけ止まる（8 章）。
10. **未初期化・縮小変換の警告を放置する**。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 例外の投げ方・捕まえ方、`catch` は上から順、`throw;` は元のオブジェクト | `[except.throw]`（N4861／N4950 とも 14.2）・`[except.handle]`（N4861／N4950 とも 14.4）。実行：1 節の 2 つの例（`MyError my`／`exception range`／`unknown`、`rethrow keeps derived`／`sliced base`／`by value base`） |
| 捕まえられない例外・`noexcept` から出た例外・デストラクタの例外は `std::terminate`（終了コード 134） | `[except.terminate]`（N4861 14.6.1／N4950 14.6.2）・`[except.spec]`（N4861／N4950 とも 14.5）。実行：1-1 の 3 つの例（g++・clang++ とも警告） |
| `std::optional`（C++17）・`std::expected`（C++23） | `[optional.optional]`（N4861 20.6.3／N4950 22.5.3）・`[expected.expected]`（N4861 —／N4950 22.8.6）。実行：1-3 の例（`-std=c++23`） |
| 未定義・処理系定義・未規定・不適格の定義 | `[defns.undefined]`（N4861 3.30／N4950 3.65）・`[defns.impl.defined]`（N4861 3.13／N4950 3.26）・`[defns.unspecified]`（N4861 3.31／N4950 3.66）・`[defns.ill.formed]`（N4861 3.12／N4950 3.25） |
| 符号付きオーバーフローは未定義 | `[expr.pre]`（N4861／N4950 とも 7.1）（式の値が範囲外）。実行：2-1 の UBSan（`signed integer overflow`） |
| 下向きの変換の誤りは未定義（検出は g++ の `vptr` と ASan／clang++ は ASan だけ） | `[expr.static.cast]`（N4861 7.6.1.8／N4950 7.6.1.9）。実行：2-1 の `diffcc`（**処理系で違う**） |
| 未定義動作を含む式の結果は最適化で変わる。`-fwrapv` | GCC・Clang のマニュアル（`-fwrapv`）。実行：2-2 の 3 つの例（`-O0` で g++ と clang++ が違い、`-O2` で揃い、`-fwrapv` で `0`） |
| `i = i++ + 1;` は C++17 で定義（右辺が先）。`i = i++ + i;` は未定義 | `[intro.execution]`（N4861／N4950 とも 6.9.1）・`[expr.ass]`（N4861／N4950 とも 7.6.19）。実行：2-2 の例（`2`、g++ だけ警告）と `diffcc`（g++・clang++ とも警告） |
| `-Wshadow`・`-Wconversion` は `-Wall` に入らない | GCC のマニュアル（Warning Options）。実行：3 節の `diagsev`（g++・clang++ とも警告） |
