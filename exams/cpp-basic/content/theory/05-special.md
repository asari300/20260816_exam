---
title: 特殊メンバ関数・コピーとムーブ（0／3／5 の規則・std::move・コピー省略）
order: 5
field: 特殊メンバ関数・コピーとムーブ
desc: 6 つの特殊メンバ関数と暗黙の生成規則、浅いコピーの二重解放、0／3／5 の規則、左辺値と右辺値、std::move は動かさないこと、ムーブ後の状態、コピー省略、noexcept と vector の再配置
---

# 特殊メンバ関数・コピーとムーブ（0／3／5 の規則・std::move・コピー省略）

この章が終わると、次のことができる。

- **6 つの特殊メンバ関数**と、コンパイラが**暗黙に作る・作らない**条件を説明できる。
- 資源を持つクラスで、**浅いコピーによる二重解放**を見抜き、**0／3／5 の規則**で直せる。
- **`std::move` は何も動かさず、右辺値への型変換にすぎない**ことを説明できる。
- **コピー省略**（C++17 で義務になったものと、任意のもの）を区別できる。
- `noexcept` なムーブが、`std::vector` の再配置の速さに効くことを説明できる。

教材全体での比重は **10%**（教材独自の配分。最も重く置いた章）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`、メモリに触れる例は `-g -fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。

---

## 1. 6 つの特殊メンバ関数

| 特殊メンバ関数 | 書き方（クラス `T`） | 呼ばれる場面 |
| --- | --- | --- |
| 既定コンストラクタ | `T()` | `T t;` |
| デストラクタ | `~T()` | 寿命の終わり（4 章） |
| コピーコンストラクタ | `T(const T &)` | `T b = a;`（`a` は左辺値）、値渡し |
| コピー代入 | `T &operator=(const T &)` | `b = a;` |
| ムーブコンストラクタ | `T(T &&)` | `T b = std::move(a);`、一時オブジェクトからの初期化 |
| ムーブ代入 | `T &operator=(T &&)` | `b = std::move(a);` |

書かなければ、条件が合う限りコンパイラが**暗黙に作る**（メンバごとのコピー・ムーブ）。**どれかを書くと、他の暗黙の生成が止まることがある**。

| 自分で書いたもの | 暗黙のコピー | 暗黙のムーブ |
| --- | --- | --- |
| 何も書かない | 作る | 作る |
| デストラクタ | 作る（ただし非推奨） | **作らない**（コピーで代用される） |
| コピーコンストラクタ／コピー代入 | 作る（片方だけ書いたとき。非推奨） | **作らない**（コピーで代用される） |
| ムーブコンストラクタ／ムーブ代入 | **削除される**（使えない） | もう一方は作らない（`= default` するか自分で書く） |

- 「作らない」は、**ムーブが書かれていない型に右辺値を渡すと、コピーコンストラクタが選ばれる**ということ（右辺値は `const T &` に束縛できるので）。コンパイラは黙ってコピーに落ちる。
- 暗黙のムーブは**メンバごと**。各メンバのムーブコンストラクタを呼ぶ。
- 表の「自分で書いた」は**宣言した**の意味で、**`= default` も数える**。`~X() = default;` だけでも暗黙のムーブは作られない（g++・clang++ とも、下の `X2` と同じくコピーになった）。ムーブを宣言したクラスでは、暗黙のコピー（コンストラクタと代入）は**削除**になる。`const` メンバや参照メンバを持つクラスは、暗黙のコピー代入・ムーブ代入が削除になる（コピー・ムーブのコンストラクタは使える）。

```cpp
#include <iostream>
#include <type_traits>
#include <utility>

struct M {
    M() = default;
    M(const M &) { std::cout << "copy "; }
    M(M &&) noexcept { std::cout << "move "; }
};
struct X1 { M m; };                                              // 何も書かない
struct X2 { M m; ~X2() {} };                                     // デストラクタを書いた
struct X3 { M m; X3() = default; X3(const X3 &) = default; };    // コピーを書いた
struct X4 { M m; X4() = default; X4(X4 &&) = default; };         // ムーブを書いた

int main() {
    X1 a1; X1 b1 = std::move(a1);
    X2 a2; X2 b2 = std::move(a2);
    X3 a3; X3 b3 = std::move(a3);
    std::cout << '\n';
    static_assert(!std::is_copy_constructible_v<X4>);            // コピーは削除された
    static_assert(std::is_move_constructible_v<X4>);
    (void)b1; (void)b2; (void)b3;
}
```

```text
move copy copy 
```

- `X1` だけがムーブされ、`X2`・`X3` は**ムーブのつもりがコピー**になった（`move copy copy`）。**デストラクタを 1 行書いただけで、ムーブが静かに消える**（`[class.copy.ctor]`（N4861 11.4.4.2／N4950 11.4.5.3）・`[class.copy.assign]`（N4861 11.4.5／N4950 11.4.6））。

---

## 2. 浅いコピーと二重解放

メンバごとのコピーは、**ポインタの値（アドレス）をコピーするだけ**（浅いコピー）。資源を `new` で持つクラスを、コピーの定義なしで使うと、**2 つのオブジェクトが同じ資源を指し、デストラクタが二度解放する**。

```cpp san
struct Buf {
    int *p;
    Buf() : p(new int[4]()) {}
    ~Buf() { delete[] p; }
};

int main() {
    Buf a;
    Buf b = a;               // 暗黙のコピー：p が同じアドレス
}                            // b の破棄、a の破棄：同じ p を 2 回 delete[]
```

```text
ERROR: AddressSanitizer: attempting double-free
```

- AddressSanitizer は `attempting double-free` を報告した（この環境）。**コンパイルは通り、警告もない**。

### 2-1. 0／3／5 の規則

- **0 の規則**：資源の管理を **`std::vector`・`std::string`・`std::unique_ptr` などに任せ、特殊メンバ関数を 1 つも書かない**。**最も安全で、まず選ぶ**。
- **3 の規則**：**デストラクタ・コピーコンストラクタ・コピー代入の 1 つを自分で書いたら、3 つとも書く**（資源の扱いが特別だから）。
- **5 の規則**：ムーブ（コンストラクタと代入）を加えて 5 つ。**どれか 1 つを宣言したら、5 つすべてを `= default`・`= delete`・自作のどれかではっきりさせる**。

```cpp
#include <algorithm>
#include <iostream>
#include <utility>

class Buf {
    std::size_t n_;
    int *p_;
public:
    explicit Buf(std::size_t n) : n_(n), p_(new int[n]()) {}
    ~Buf() { delete[] p_; }
    Buf(const Buf &o) : n_(o.n_), p_(new int[o.n_]) { std::copy(o.p_, o.p_ + n_, p_); std::cout << "copy\n"; }
    Buf &operator=(const Buf &o) {
        if (this != &o) { Buf t(o); std::swap(n_, t.n_); std::swap(p_, t.p_); }   // コピーして入れ替える
        return *this;
    }
    Buf(Buf &&o) noexcept : n_(o.n_), p_(o.p_) { o.n_ = 0; o.p_ = nullptr; std::cout << "move\n"; }
    Buf &operator=(Buf &&o) noexcept { std::swap(n_, o.n_); std::swap(p_, o.p_); return *this; }
    std::size_t size() const { return n_; }
};

Buf make() { return Buf(3); }

int main() {
    Buf a(2);
    Buf b = a;                // コピー
    Buf c = std::move(a);     // ムーブ：a は空になる
    Buf d = make();           // 省略：コピーもムーブも起きない
    std::cout << a.size() << ' ' << b.size() << ' ' << c.size() << ' ' << d.size() << '\n';
}
```

```text
copy
move
0 2 2 3
```

- ムーブは**資源の所有権を移し、元を「空」にする**（ここでは `p_` を `nullptr`、`n_` を 0）。元は**破棄できる状態**でなければならない（デストラクタが走る）。
- **コピー代入の自己代入**（`a = a;`）に備える。上は `this != &o` の検査と、**コピーを作ってから入れ替える**書き方（コピーが失敗しても元が壊れない）。
- ムーブ操作は**例外を投げない**ように書き、**`noexcept` を付ける**（4 節）。

---

## 3. 左辺値・右辺値と `std::move`

- **左辺値**は同一性があり（アドレスを取れる）、後でも使える式（`x`、`*p`、`v[0]`、`T &` を返す関数の呼び出し）。**右辺値**は一時オブジェクトなど、**もう使わない**式（`f()` の戻り値、`std::move(x)`）。規格はさらに細かく **prvalue**（一時オブジェクトを作る式）と **xvalue**（`std::move(x)` のように「資源を渡してよい」式）に分ける（`[basic.lval]`（N4861／N4950 とも 7.2.1））。
- **`T &&`（右辺値参照）は右辺値に束縛される**。**名前を付けた右辺値参照の変数は、式としては左辺値**。

```cpp
#include <iostream>
#include <utility>

void take(const int &) { std::cout << "lvalue\n"; }
void take(int &&) { std::cout << "rvalue\n"; }

void relay(int &&x) {
    take(x);                  // x は名前があるので左辺値
    take(std::move(x));       // 右辺値にする
}

int main() {
    relay(1);
    take(2);
}
```

```text
lvalue
rvalue
rvalue
```

**`std::move` は何も動かさない**。引数を**右辺値参照にキャストするだけ**（`static_cast<T &&>`）で、実際のムーブは、その右辺値を受け取る**ムーブコンストラクタ・ムーブ代入が行う**（`[forward]`（N4861 20.2.4／N4950 22.2.4））。したがって、次の落とし穴がある。

- **`const` なオブジェクトに `std::move` しても、ムーブされない**（`const T &&` はムーブコンストラクタ `T(T &&)` に束縛できない。コピーが選ばれる）。
- **ムーブコンストラクタのない型は、`std::move` してもコピー**される（1 節）。

```cpp
#include <iostream>
#include <string>
#include <utility>

int main() {
    std::string s = "a string that is long enough to leave the small buffer";
    std::string t = std::move(s);
    const std::string cs = "another long string that does not fit in the small buffer";
    std::string u = std::move(cs);          // const：コピーされる
    std::cout << t.size() << ' ' << cs.size() << ' ' << u.size() << ' ' << s.size() << '\n';
}
```

```text
54 57 57 0
```

- `cs` は `std::move` したのに 57 のまま（コピーされた）。
- **ムーブ後のオブジェクトは「有効だが未規定の状態」**。使えるのは**代入と破棄**など、事前条件のない操作だけ。上の `s.size()` が 0 になったのは**この環境の libstdc++ の実装**で、規格は値を保証しない（`[lib.types.movedfrom]`（N4861 16.5.5.16／N4950 16.4.6.15））。ムーブ後の `s` を読まない。

### 3-1. `return std::move(x)` は逆効果

関数の**ローカル変数をそのまま `return`** すると、コンパイラは**まずムーブとして扱い**（コピー省略が可能ならそれ）、`std::move` を付けると省略の機会を**奪う**。

```cpp diagsev
#include <string>
#include <utility>

std::string f() {
    std::string s = "x";
    return std::move(s);
}

int main() { return f().size(); }
```

```text
main.cpp:6:21: warning: moving a local object in a return statement prevents copy elision [-Wpessimizing-move]
```

- g++ も clang++ も警告した（`-Wpessimizing-move`）。**ローカル変数を返すときは `std::move` を付けない**。C++20 からは、右辺値参照型の引数を `return s;` と書いても暗黙にムーブになる（`std::string f(std::string &&s) { return s; }` は g++・clang++ とも `s` の中身が移った。C++17 では g++ がコピーした）。**メンバや別の式を返すときは**暗黙のムーブが働かないので、`std::move` が要ることがある。

---

## 4. コピー省略（copy elision）

コンパイラは、一時オブジェクトのコピー・ムーブを**省略**して、最初から最終の場所に作ってよい。

- **C++17 から義務**：**prvalue から同じ型のオブジェクトを初期化するとき**（`Noisy x = Noisy();`、戻り値が `return Noisy();`）。コピー・ムーブコンストラクタが**無くても**（`= delete` でも）使える。
- **任意**：**名前のある**ローカル変数を返すとき（NRVO）。規格は省略を**許す**が義務にしない（`[class.copy.elision]`（N4861 11.10.5／N4950 11.9.6））。

```cpp
#include <iostream>

struct Noisy {
    Noisy() { std::cout << "ctor\n"; }
    Noisy(const Noisy &) { std::cout << "copy\n"; }
    Noisy(Noisy &&) noexcept { std::cout << "move\n"; }
};
Noisy a() { return Noisy(); }          // prvalue：省略が義務
Noisy b() { Noisy n; return n; }       // 名前つき：省略は任意

int main() {
    Noisy x = a();
    std::cout << "--\n";
    Noisy y = b();
    (void)x; (void)y;
}
```

```text
ctor
--
ctor
```

省略を**禁止するオプション**（`-fno-elide-constructors`）を付けると、**任意の省略が止まる**（義務のほうは止まらない）。

```cpp flags=-fno-elide-constructors
#include <iostream>

struct Noisy {
    Noisy() { std::cout << "ctor\n"; }
    Noisy(const Noisy &) { std::cout << "copy\n"; }
    Noisy(Noisy &&) noexcept { std::cout << "move\n"; }
};
Noisy a() { return Noisy(); }
Noisy b() { Noisy n; return n; }

int main() {
    Noisy x = a();
    std::cout << "--\n";
    Noisy y = b();
    (void)x; (void)y;
}
```

```text
ctor
--
ctor
move
```

- 1 つ目の例は**どちらも `ctor` だけ**（この環境の g++・clang++ は名前つきの戻り値も省略した）。2 つ目で、名前つきの `b()` のほうだけに `move` が出る。**コピーやムーブの回数をプログラムの正しさに使わない**（省略されても、されなくても正しく動く型にする）。

---

## 5. `noexcept` とムーブ

`std::vector` が容量を増やして**要素を新しい領域へ移す**とき、**要素のムーブコンストラクタが `noexcept` ならムーブ、そうでなければコピー**する（途中で例外が出ても、元の要素を壊さないため。`std::move_if_noexcept`）。

```cpp
#include <iostream>
#include <vector>

struct T1 {
    T1() = default;
    T1(const T1 &) { std::cout << "copy "; }
    T1(T1 &&) { std::cout << "move "; }              // noexcept でない
};
struct T2 {
    T2() = default;
    T2(const T2 &) { std::cout << "copy "; }
    T2(T2 &&) noexcept { std::cout << "move "; }
};

int main() {
    std::vector<T1> v1; v1.reserve(1); v1.emplace_back(); v1.emplace_back();
    std::cout << '\n';
    std::vector<T2> v2; v2.reserve(1); v2.emplace_back(); v2.emplace_back();
    std::cout << '\n';
}
```

```text
copy 
move 
```

- 2 つ目の `emplace_back` で容量が足りず再配置が起き、`T1` は**コピー**、`T2` は**ムーブ**になった（この環境の libstdc++。規格が保証するのは「例外が出ても元を壊さない」という強い保証で、実装はそのために `move_if_noexcept` を使う）。
- 例外として、**コピーできない型**（ムーブ専用の型）ではコピーに逃げられないため、ムーブコンストラクタが `noexcept` でなくても `vector` はムーブで再配置する（`move_if_noexcept` は「ムーブが投げうる**かつ**コピーできる」ときだけコピーを選ぶ。g++・clang++ で確かめた）。
- **ムーブ操作には `noexcept` を付ける**（ポインタを付け替えるだけなので投げない）。付けないと、コンテナでムーブの利点が消える（`[vector.modifiers]`（N4861 22.3.11.5／N4950 24.3.11.5））。

---

## 6. 判断の型

| 状況 | 判断 |
| --- | --- |
| 資源を持つクラスを書く | まず **0 の規則**（`vector`・`string`・`unique_ptr` で持つ）。特殊メンバ関数を書かない |
| 生の資源を自分で持つ | **5 つすべて**を決める（自作・`= default`・`= delete`） |
| コピーを許さない | コピーを `= delete`。ムーブだけ許す型にもできる（`unique_ptr` 型） |
| 値渡しの引数を取り込んで保持 | 値で受けて `std::move` で保存する、または `const T &` と `T &&` の 2 つ |
| ローカルを返す | **`return x;` と書く**（`std::move` を付けない） |
| ムーブ操作 | `noexcept`。資源のポインタを付け替えて元を空にする |
| ムーブ後のオブジェクト | **代入か破棄だけ**。値を読まない |

## 7. 落としやすい点

1. **デストラクタを 1 行書くと、ムーブが作られなくなる**（コピーに落ちる）。
2. **浅いコピー**（生ポインタのメンバ）→ 二重解放。**警告は出ない**。
3. **`std::move` は動かさない**。受け取る側のムーブ操作が動かす。
4. **`const` なオブジェクトへの `std::move`** はコピー。
5. **ムーブ後のオブジェクトを使う**（値は未規定）。
6. **`return std::move(x);`** は省略を奪う（`-Wpessimizing-move`）。
7. **ムーブに `noexcept` を付け忘れる**と、`vector` の再配置でコピーされる。
8. **自己代入**（`a = a;`）で自分の資源を先に解放して壊す。
9. **名前を付けた右辺値参照は左辺値**。転送には `std::forward`（7 章）。
10. **コピーやムーブの回数に頼る**（省略されるかは規格が決めない場合がある）。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 暗黙のムーブは、コピー・デストラクタ・もう一方のムーブが宣言されていないときだけ作られる | `[class.copy.ctor]`（N4861 11.4.4.2／N4950 11.4.5.3）・`[class.copy.assign]`（N4861 11.4.5／N4950 11.4.6）・`[class.dtor]`（N4861 11.4.6／N4950 11.4.7）。実行：1 節の例（`move copy copy`、`X4` のコピー削除） |
| デストラクタ・コピー操作を宣言しても暗黙のコピーは作られる（非推奨） | `[depr.impldec]`（N4861／N4950 とも D.8） |
| 浅いコピーの二重解放は未定義動作 | `[expr.delete]`（N4861 7.6.2.8／N4950 7.6.2.9）。実行：2 節の ASan（`attempting double-free`、警告なし） |
| 左辺値・prvalue・xvalue の区別、右辺値参照は右辺値に束縛される | `[basic.lval]`（N4861／N4950 とも 7.2.1）・`[dcl.init.ref]`（N4861 9.4.3／N4950 9.4.4）。実行：3 節の例（`lvalue`／`rvalue`／`rvalue`） |
| `std::move` は右辺値参照へのキャストにすぎない | `[forward]`（N4861 20.2.4／N4950 22.2.4）（`std::move` の定義は [forward] 節）。実行：3 節の例（`const` は `57` のまま） |
| ムーブ後の標準ライブラリのオブジェクトは有効だが未規定 | `[lib.types.movedfrom]`（N4861 16.5.5.16／N4950 16.4.6.15）。実行：3 節の例（libstdc++ では `s.size()` が 0。**規格の保証ではない**） |
| `return std::move(x)` は省略を妨げる | `[class.copy.elision]`（N4861 11.10.5／N4950 11.9.6）。実行：3-1 の `diagsev`（`-Wpessimizing-move`） |
| prvalue からの初期化は省略が義務（C++17）、名前つきの戻り値は任意 | `[class.copy.elision]`（N4861 11.10.5／N4950 11.9.6）・`[dcl.init.general]`（N4861 —／N4950 9.4.1）。実行：4 節の 2 つの例（`-fno-elide-constructors` で `b()` にだけ `move`） |
| `vector` の再配置は `noexcept` なムーブならムーブ、そうでなければ（コピーできる型なら）コピー | `[vector.modifiers]`（N4861 22.3.11.5／N4950 24.3.11.5）・`[forward]`（N4861 20.2.4／N4950 22.2.4）（`move_if_noexcept`）。実行：5 節の例（`copy`／`move`） |
