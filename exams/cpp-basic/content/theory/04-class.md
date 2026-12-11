---
title: クラスと RAII（コンストラクタ・デストラクタ・アクセス・メンバ初期化子）
order: 4
field: クラスと RAII
desc: struct と class、アクセス指定、メンバ初期化子と初期化の順序、explicit と delete、デストラクタと破棄の順序、RAII、new と delete、static メンバと const メンバ関数
---

# クラスと RAII（コンストラクタ・デストラクタ・アクセス・メンバ初期化子）

この章が終わると、次のことができる。

- **コンストラクタ**の**メンバ初期化子リスト**を書き、初期化が**宣言の順**に行われることを説明できる。
- **デストラクタ**の呼ばれる順序（構築の逆）と、例外が投げられても呼ばれることを説明できる。
- **RAII**（資源の取得は初期化、解放はデストラクタ）で資源を管理するクラスを書ける。
- `explicit`・`= delete`・`const` メンバ関数・`static` メンバを使い分けられる。
- `new[]` を `delete` で解放する誤りの害を説明できる。

教材全体での比重は **9%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`、x86-64 Linux（LP64）。コピーとムーブ（特殊メンバ関数）は 5 章、継承は 6 章。

---

## 1. クラスの基本

C の構造体に、**メンバ関数**（データと一緒に操作を持つ）と**アクセス指定**を足したものがクラス。`struct` と `class` は**ほぼ同じ**で、違うのは**既定のアクセスだけ**（`struct` は `public`、`class` は `private`）。

```cpp diagsev
class A {
    int x = 1;
public:
    int get() const { return x; }
};
struct B { int y = 2; };
int main() {
    A a;
    B b;
    return a.x + b.y;
}
```

```text
main.cpp:10:14: error: 'int A::x' is private within this context
```

- `private` は**そのクラスのメンバ関数と `friend` だけ**が触れる。**アクセス制御は名前の参照に対する検査**で、メモリを守るものではない（`[class.access]`（N4861 11.9／N4950 11.8））。
- メンバ関数の `this` は、呼び出したオブジェクトへのポインタ。**クラスの中に本体を書いたメンバ関数は暗黙に `inline`**（1 章）。
- **`const` メンバ関数**（`int get() const`）は、`this` が `const T *` になり、メンバを変更できない（`mutable` なメンバを除く）。**`const` なオブジェクトから呼べるのは `const` メンバ関数だけ**。
- **`static` メンバ**は、オブジェクトではなくクラスに 1 つ。C++17 の `static inline` でクラスの中で定義できる。

```cpp
#include <iostream>

class Counter {
    static inline int live_ = 0;     // クラスに 1 つ
    mutable int reads_ = 0;          // const 関数の中でも変更できる（記録用）
    int v_ = 0;
public:
    Counter() { ++live_; }
    ~Counter() { --live_; }
    int get() const { ++reads_; return v_; }
    int reads() const { return reads_; }
    static int live() { return live_; }
};

int main() {
    Counter a;
    {
        Counter b;
        std::cout << Counter::live() << ' ';
    }
    a.get(); a.get();
    std::cout << Counter::live() << ' ' << a.reads() << '\n';
}
```

```text
2 1 2
```

---

## 2. コンストラクタとメンバ初期化子

コンストラクタは**オブジェクトを作るときに呼ばれ**、戻り値を持たない。メンバは**ボディの `{` に入る前**に初期化されるので、初期化は**メンバ初期化子リスト**（`: a(…), b(…)`）に書く。ボディの中の `a = …` は**初期化済みのものへの代入**。

- **`const` メンバ・参照メンバ・既定構築できないメンバ**は、初期化子リスト（か `int x = 1;` の既定メンバ初期化子）でしか初期化できない。ボディの `=` は代入なのでエラー。
- **初期化の順序は、メンバの宣言の順**。初期化子リストの並びではない（`[class.base.init]`（N4861 11.10.2／N4950 11.9.3））。順序の食い違いはコンパイラが警告する（`-Wreorder`）。
- **メンバの既定値**（`int x = 1;`）を書いておくと、初期化子リストで触れなかったコンストラクタすべてに効く。
- コンストラクタから別のコンストラクタを呼べる（**委譲コンストラクタ**: `A() : A(0) {}`）。

```cpp diffcc diag
struct S {
    int a;
    int b;
    S() : b(1), a(b) {}      // 宣言は a, b の順：a が先に初期化され、そのとき b はまだ不定
};
int main() {
    S s;
    return s.a;
}
```

```text
[g++ 15.3.0]
main.cpp:3:9: warning: 'S::b' will be initialized after [-Wreorder]
main.cpp:2:9: warning:   'int S::a' [-Wreorder]
main.cpp:4:5: warning:   when initialized here [-Wreorder]
main.cpp:4:19: warning: member 'S::b' is used uninitialized [-Wuninitialized]
main.cpp:4:19: warning: '*this.S::b' is used uninitialized [-Wuninitialized]
[clang++ 21.1.8]
main.cpp:4:11: warning: field 'b' will be initialized after field 'a' [-Wreorder-ctor]
main.cpp:4:19: warning: field 'b' is uninitialized when used here [-Wuninitialized]
```

- g++ は順序の食い違い（`-Wreorder`）と未初期化の使用（`-Wuninitialized`）を、clang++ は順序（`-Wreorder-ctor`）と未初期化の使用を警告した（**警告の名前と数は処理系で違う**）。**警告で通る**ので、`-Werror` にしない限り止まらない。使えば**不定値の読み取りで未定義動作**。

### 2-1. `explicit` と `= delete`

引数 1 つで呼べるコンストラクタ（既定引数で 1 つになるものも）は、**暗黙の型変換**にも使われる（`F a = 1;`）。引数が 2 つ以上でも、`{}` の初期化（`G g = {1, 2};`）では暗黙に使われる。意図しない変換を防ぐには **`explicit`**（`explicit` を付けると `{}` のコピーリスト初期化もエラーになる）。**使わせたくない関数は `= delete`**（コピーの禁止など。5 章）。

```cpp diagsev
struct F {
    explicit F(int) {}
    F(const F &) = delete;
};
void use(F) {}
int main() {
    F a = 1;
    F b(2);
    use(b);
    (void)a;
    return 0;
}
```

```text
main.cpp:7:11: error: conversion from 'int' to non-scalar type 'F' requested
main.cpp:9:8: error: use of deleted function 'F::F(const F&)'
```

- `F a = 1;` は `explicit` のためエラー、`use(b)` はコピーが `delete` のためエラー（`[class.conv.ctor]`（N4861 11.4.7.1／N4950 11.4.8.2）・`[dcl.fct.def.delete]`（N4861／N4950 とも 9.5.3））。

---

## 3. デストラクタと破棄の順序

デストラクタ（`~T()`）は**オブジェクトの寿命が終わるときに自動で呼ばれる**。ローカル変数なら**ブロックを出るとき**。**構築の逆の順**で壊される。メンバは**宣言の逆**、そのあとで基底クラス（6 章）。

```cpp
#include <iostream>

struct Tracer {
    const char *n;
    Tracer(const char *n) : n(n) { std::cout << "ctor " << n << '\n'; }
    ~Tracer() { std::cout << "dtor " << n << '\n'; }
};
struct Pair {
    Tracer a{"a"};
    Tracer b{"b"};
    Pair() { std::cout << "Pair ctor\n"; }
    ~Pair() { std::cout << "Pair dtor\n"; }
};

int main() {
    Tracer t1("t1");
    {
        Pair p;
        Tracer t2("t2");
    }
    std::cout << "end\n";
}
```

```text
ctor t1
ctor a
ctor b
Pair ctor
ctor t2
dtor t2
Pair dtor
dtor b
dtor a
end
dtor t1
```

- `Pair` の構築は、**メンバ `a`、`b` → `Pair` のボディ**。破棄は逆で、**`Pair` のデストラクタのボディ → `b` → `a`**（`[class.dtor]`（N4861 11.4.6／N4950 11.4.7）・`[class.base.init]`（N4861 11.10.2／N4950 11.9.3））。

### 3-1. 例外が投げられても呼ばれる（スタックの巻き戻し）

例外（12 章）が投げられると、**ブロックを抜けるときと同じく、構築済みのローカルオブジェクトのデストラクタが呼ばれる**（`[except.ctor]`（N4861／N4950 とも 14.3））。C の `goto cleanup` に当たる後始末を、言語が保証する。**ただし、どこでも捕まえられない例外では、巻き戻すかどうかが処理系定義**（12 章）。`catch` のある呼び出しの中で働く保証。

```cpp
#include <iostream>
#include <stdexcept>

struct Guard {
    Guard() { std::cout << "acquire\n"; }
    ~Guard() { std::cout << "release\n"; }
};

void f() {
    Guard g;
    throw std::runtime_error("boom");
}

int main() {
    try { f(); } catch (const std::exception &e) { std::cout << "caught " << e.what() << '\n'; }
}
```

```text
acquire
release
caught boom
```

---

## 4. RAII

**RAII**（Resource Acquisition Is Initialization：資源の取得は初期化）は、**資源（メモリ・ファイル・ロック・接続）の取得をコンストラクタ、解放をデストラクタに書く**設計。使う側は解放を書かず、**早期 `return`・例外でも解放が漏れない**。

```cpp
#include <cstdio>
#include <iostream>

class File {
    std::FILE *f_;
public:
    explicit File(const char *path) : f_(std::fopen(path, "w")) { std::cout << "open " << (f_ != nullptr) << '\n'; }
    ~File() { if (f_) std::fclose(f_); std::cout << "close\n"; }
    File(const File &) = delete;              // コピーを禁止（5 章：コピーすると二重に閉じる）
    File &operator=(const File &) = delete;
    void put(char c) { std::fputc(c, f_); }
};

int main() {
    File f("/dev/null");
    f.put('x');
    std::cout << "work\n";
}
```

```text
open 1
work
close
```

- **資源を持つクラスは、コピーされたときの意味を決める**（禁止・共有・複製）。上の `File` はコピーを禁止した。決め方は 5 章の「0／3／5 の規則」。
- 標準ライブラリはこの形でできている：`std::vector`・`std::string`（メモリ）、`std::unique_ptr`・`std::shared_ptr`（10 章）、`std::lock_guard`（ロック）、`std::fstream`（ファイル）。**自分で `new`・`delete`・`fclose` を書く前に、これらで足りないか考える**。
- **コンストラクタが例外を投げたとき、そのオブジェクトのデストラクタは呼ばれない**（構築が済んだメンバと基底のデストラクタだけ呼ばれる）。**例外は委譲コンストラクタ**: 委譲先のコンストラクタが完了したあとに、委譲元のボディが例外を投げると、その時点でオブジェクトは構築済みなので**デストラクタが呼ばれる**（`D() {}`・`D(int) : D() { throw 1; }` で、g++・clang++ とも `D()`・`body`・`~D` の順に出力した。`[except.ctor]`）。だから、**資源は 1 つずつラッパ（メンバ）に持たせる**。

---

## 5. `new` と `delete`

`new` は**メモリを確保してコンストラクタを呼ぶ**。`delete` は**デストラクタを呼んでメモリを解放する**。C の `malloc`／`free` はコンストラクタ・デストラクタを呼ばない（**C++ のオブジェクトに混ぜない**）。

| 確保 | 解放 | 備考 |
| --- | --- | --- |
| `new T(…)` | `delete p` | |
| `new T[n]` | `delete[] p` | **配列の `new` は `delete[]`**。`delete p` は未定義動作 |
| `malloc` | `free` | `new`／`delete` と混ぜない |

```cpp warn san
int main() {
    int *p = new int[3];
    delete p;              // new[] を delete で解放：未定義動作
}
```

```text
ERROR: AddressSanitizer: alloc-dealloc-mismatch
```

- AddressSanitizer は `alloc-dealloc-mismatch` を報告した（この環境）。g++ も clang++ も警告した（`-Wmismatched-new-delete`）。
- `delete nullptr` は**何もしない**（安全）。**解放したポインタには `nullptr` を代入**しておくと二重解放を避けやすい（が、**コピーされた別のポインタには効かない**）。
- **生の `new`／`delete` を書かない**。`std::vector`・`std::make_unique`（10 章）を使う。

---

## 6. 判断の型

| 状況 | 判断 |
| --- | --- |
| メンバを初期化する | **初期化子リスト**（ボディの代入にしない）。宣言の順に並べる |
| 引数 1 つのコンストラクタ | 暗黙変換が不要なら `explicit` |
| コピーさせたくない | `= delete`（5 章で詳しく） |
| 資源（ファイル・ロック・メモリ）を持つ | **RAII クラス**にする。解放をデストラクタに書く |
| 読むだけのメンバ関数 | `const` を付ける |
| クラス全体で共有する値 | `static`（`static inline`） |
| 配列を確保した | `delete[]`。ふつうは `std::vector` |
| ライブラリが使える | **自分で `new`／`delete` を書かない** |

## 7. 落としやすい点

1. **初期化は宣言の順**（初期化子リストの順ではない）。`-Wreorder` の警告を放置しない。
2. **ボディ内の代入は初期化ではない**。`const`・参照メンバはリストでしか初期化できない。
3. **`new[]` を `delete` で解放**する（未定義動作）。
4. **`malloc` したオブジェクトに C++ のクラスを置く**（コンストラクタが呼ばれない）。
5. **デストラクタから例外を出す**と、`std::terminate` になりうる（12 章）。
6. **コンストラクタの中で例外が出ると、デストラクタは呼ばれない**（構築済みのメンバだけ壊される。委譲コンストラクタで委譲先が完了した後の例外は別）。
7. **`private` はメモリの保護ではない**（名前の参照の制限にすぎない）。
8. **`const` オブジェクトから非 `const` のメンバ関数は呼べない**。読むだけの関数に `const` を付け忘れると、`const T &` の引数で使えなくなる。
9. **単一引数のコンストラクタの暗黙変換**（`explicit` 忘れ）。
10. **資源を持つクラスのコピー**（5 章）。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `struct` と `class` は既定のアクセスだけが違う | `[class.pre]`（N4861／N4950 とも 11.1）・`[class.access]`（N4861 11.9／N4950 11.8）。実行：1 節の `diagsev`（`a.x` は `private` でエラー、`b.y` は通る） |
| `const` メンバ関数・`mutable`・`static` メンバ | `[class.this]`（N4861 11.4.2.1）／`[expr.prim.this]`（N4950 7.5.2）・`[class.static]`（N4861 11.4.8／N4950 11.4.9）・`[dcl.stc]`（N4861 9.2.1／N4950 9.2.2）。実行：1 節の例（`2 1 2`） |
| 初期化の順序はメンバの宣言の順（初期化子リストの順ではない） | `[class.base.init]`（N4861 11.10.2／N4950 11.9.3）。実行：2 節の `diffcc`（g++ は `-Wreorder`、clang++ は `-Wreorder-ctor`。**診断の名前と数が処理系で違う**） |
| `explicit` と `= delete` | `[class.conv.ctor]`（N4861 11.4.7.1／N4950 11.4.8.2）・`[dcl.fct.def.delete]`（N4861／N4950 とも 9.5.3）。実行：2-1 の `diagsev` |
| デストラクタは構築の逆順に呼ばれる | `[class.dtor]`（N4861 11.4.6／N4950 11.4.7）・`[class.base.init]`（N4861 11.10.2／N4950 11.9.3）。実行：3 節の例 |
| 例外が出ても構築済みのローカルのデストラクタが呼ばれる | `[except.ctor]`（N4861／N4950 とも 14.3）。実行：3-1 の例（`acquire`→`release`→`caught boom`） |
| RAII（取得はコンストラクタ、解放はデストラクタ）、コピー禁止 | `[class.copy.ctor]`（N4861 11.4.4.2／N4950 11.4.5.3）。実行：4 節の例（`open 1`／`work`／`close`） |
| コンストラクタが例外を出すとデストラクタは呼ばれない | `[except.ctor]`（N4861／N4950 とも 14.3）（構築済みのサブオブジェクトのデストラクタだけ呼ぶ） |
| `new[]` は `delete[]`。`delete` は未定義動作 | `[expr.delete]`（N4861 7.6.2.8／N4950 7.6.2.9）。実行：5 節の ASan（`alloc-dealloc-mismatch`）と `-Wmismatched-new-delete` |
