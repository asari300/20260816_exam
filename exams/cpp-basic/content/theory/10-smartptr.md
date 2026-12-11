---
title: スマートポインタと所有権（unique_ptr・shared_ptr・weak_ptr・make_*）
order: 10
field: スマートポインタと所有権
desc: 所有者と観察者、unique_ptr とムーブ、shared_ptr と参照カウント、weak_ptr による循環の解消、make_unique と make_shared、同じ生ポインタから 2 つの shared_ptr を作る誤り、カスタムデリータ、多態とデストラクタ
---

# スマートポインタと所有権（unique_ptr・shared_ptr・weak_ptr・make_*）

この章が終わると、次のことができる。

- **所有権**（誰がオブジェクトを `delete` する責任を持つか）を設計で決め、**所有者と観察者**を型で書き分けられる。
- `std::unique_ptr`（唯一の所有）と `std::shared_ptr`（共有）を使い分け、`std::make_unique`・`std::make_shared` で作れる。
- **`shared_ptr` の循環参照**によるリークを `weak_ptr` で断ち切れる。
- **同じ生ポインタから 2 つの `shared_ptr` を作る**誤りを避けられる。
- カスタムデリータで、`new` 以外の資源（`FILE *` など）も包める。

教材全体での比重は **9%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`、メモリに触れる例は `-g -fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。4 章の RAII と 5 章のムーブが前提。C の `malloc`／`free` の所有権の考え方は `c-basic` 8 章。

---

## 1. 所有権

**所有者**は、オブジェクトの寿命に責任を持ち、**必ず 1 回だけ解放**する側。**観察者**は、使うだけで解放しない側。C では「`free` する側」を**約束事とコメント**で決めるしかなかったが、C++ は**型で表す**。

| 立場 | 型 | 意味 |
| --- | --- | --- |
| 唯一の所有者 | `std::unique_ptr<T>` | 破棄されるとき `delete`。**コピー不可、ムーブだけ** |
| 共有の所有者 | `std::shared_ptr<T>` | **最後の所有者が破棄されるとき**に `delete`（参照カウント） |
| 観察者（所有しない） | `T *`・`T &`・`std::weak_ptr<T>` | 解放しない。**所有者より長生きしてはいけない** |

- **生の `new`・`delete` を書かない**。スマートポインタ（と `std::vector` など）に任せる。
- **観察するだけの関数は、生ポインタ・参照で受ける**（`unique_ptr` や `shared_ptr` をそのまま渡さない）。所有権を渡したい関数だけが `unique_ptr` を値で受ける。

---

## 2. `std::unique_ptr`

**唯一の所有者**。スコープを出る・`reset`・代入のときに、持っているオブジェクトを `delete` する。**コピーは `= delete`、ムーブだけ許す**（5 章）。`std::make_unique<T>(args…)`（C++14）で作る。

```cpp
#include <cstdio>
#include <iostream>
#include <memory>
#include <utility>
#include <vector>

struct Widget {
    int id;
    explicit Widget(int i) : id(i) { std::cout << "ctor " << id << '\n'; }
    ~Widget() { std::cout << "dtor " << id << '\n'; }
};

std::unique_ptr<Widget> make(int i) { return std::make_unique<Widget>(i); }   // 所有権を呼び出し元へ
void observe(const Widget &w) { std::cout << "observe " << w.id << '\n'; }    // 観察だけ
void take(std::unique_ptr<Widget> p) { std::cout << "take " << p->id << '\n'; }   // 所有権を受け取る

int main() {
    auto a = make(1);
    observe(*a);
    take(std::move(a));                            // 所有権を渡す：関数の終わりで dtor
    std::cout << (a == nullptr) << '\n';           // 渡した後は空
    std::vector<std::unique_ptr<Widget>> v;
    v.push_back(make(2));
    v.emplace_back(std::make_unique<Widget>(3));
    std::cout << v.size() << ' ' << sizeof(std::unique_ptr<Widget>) << '\n';
    std::unique_ptr<std::FILE, int (*)(std::FILE *)> f(std::fopen("/dev/null", "w"), &std::fclose);   // デリータ
    std::cout << (f != nullptr) << '\n';
}
```

```text
ctor 1
observe 1
take 1
dtor 1
1
ctor 2
ctor 3
2 8
1
dtor 2
dtor 3
```


- `take(std::move(a))` で所有権が関数へ移り、**値で受けた引数が壊れるときに `dtor 1`**。戻ってきた `a` は**空**（`nullptr`）。値渡しの引数が壊れるのが、関数が戻るときか、呼び出しを含む式の終わりかは**処理系定義**（`[expr.call]`（N4861 7.6.1.2／N4950 7.6.1.3））。この環境の g++・clang++ は式の終わりで、`take(std::move(a)), std::cout << "after ";` と書くと `take after dtor1` の順になった。
- `std::vector<std::unique_ptr<T>>` は**所有する要素の集まり**として使える（コピーはできず、ムーブで渡す）。
- ふつうの `unique_ptr<T>` は**生ポインタと同じ大きさ**（`sizeof` は 8。この環境）。
- **`unique_ptr<T, デリータ>`**で、`delete` 以外の解放（`fclose` など）を指定できる。`release()` は所有権を放棄して生ポインタを返す（解放しない）、`reset(p)` は持ち替える。配列は `std::unique_ptr<T[]>`（`delete[]`）だが、ふつうは `std::vector`。

```cpp diagsev
#include <memory>

int main() {
    auto a = std::make_unique<int>(1);
    auto b = a;                  // コピーは削除されている
    return *b;
}
```

```text
main.cpp:5:14: error: use of deleted function 'std::unique_ptr<_Tp, _Dp>::unique_ptr(const std::unique_ptr<_Tp, _Dp>&) [with _Tp = int; _Dp = std::default_delete<int>]'
```


- コピーしようとすると**コンパイルエラー**（C の「二重 `free`」が型で防がれる。`[unique.ptr]`（N4861 20.11.1／N4950 20.3.1））。

---

## 3. `std::shared_ptr` と `std::weak_ptr`

**`shared_ptr`**は**参照カウント**で共有する。コピーするとカウントが増え、破棄されるとカウントが減り、**0 になったとき**にオブジェクトを `delete` する。`std::make_shared<T>(args…)`で作る（**オブジェクトと管理用の領域を 1 回の確保で作る**ので速い）。

**`weak_ptr`**は**カウントに加わらず**、`shared_ptr` が管理するオブジェクトを**観察**する。使うときは `lock()` で `shared_ptr` を取り、**空かどうか**を確かめる。

```cpp
#include <iostream>
#include <memory>

struct Node { int v = 0; ~Node() { std::cout << "~Node\n"; } };

int main() {
    auto p = std::make_shared<Node>();
    std::cout << p.use_count() << ' ';
    {
        auto q = p;                                   // コピー：カウントが増える
        std::cout << p.use_count() << ' ';
    }
    std::cout << p.use_count() << '\n';
    std::weak_ptr<Node> w = p;                        // カウントに加わらない
    std::cout << w.expired() << ' ' << w.use_count() << '\n';
    p.reset();                                        // 最後の所有者が手放す：~Node
    std::cout << w.expired() << ' ' << (w.lock() == nullptr) << '\n';
}
```

```text
1 2 1
0 1
~Node
1 1
```


- **カウントの増減（制御ブロック）は排他制御されている**が、**指す先のオブジェクト自体のデータ競合は防がない**。
- **`shared_ptr` はコピーのたびにカウントを更新する**ので、**必要がなければ共有しない**（まず `unique_ptr`）。

### 3-1. 循環参照とリーク

`shared_ptr` どうしが**循環**（`A` が `B` を、`B` が `A` を持つ）すると、**カウントが 0 にならず**、どちらも解放されない（**リーク**）。**一方を `weak_ptr` にして断ち切る**（子から親は `weak_ptr` など）。

```cpp
#include <iostream>
#include <memory>

int alive = 0;                                       // 生きているオブジェクトの数
struct B;
struct A { std::shared_ptr<B> b; A() { ++alive; } ~A() { --alive; } };
struct B { std::shared_ptr<A> a; B() { ++alive; } ~B() { --alive; } };    // 循環

void make_cycle() {
    auto a = std::make_shared<A>();
    auto b = std::make_shared<B>();
    a->b = b;
    b->a = a;
}

int main() {
    make_cycle();
    std::cout << "alive " << alive << '\n';          // 関数を出ても 2 つ生き残っている
}
```

```text
alive 2
```

- 関数を出てもデストラクタが走らず、**2 つのオブジェクトが残った**（`alive 2`）。**リークは未定義動作ではない**（メモリが戻らないだけ）が、長く動くプログラムでは致命的。
- AddressSanitizer に含まれる LeakSanitizer は、この種のリークを終了時に報告する（`-fsanitize=address` の g++ の実行で `detected memory leaks` を確認した）。ただし clang++ でコンパイルしたバイナリをコンテナの中で動かしたとき、同じ例が**報告されないことがあった**（ホストで動かすと報告された。〔補足〕原因は調べていない）。**検出されないことは、リークが無い証拠ではない**。

```cpp
#include <iostream>
#include <memory>

struct A;
struct B { std::weak_ptr<A> a; ~B() { std::cout << "~B\n"; } };     // 弱い参照
struct A { std::shared_ptr<B> b; ~A() { std::cout << "~A\n"; } };

int main() {
    auto a = std::make_shared<A>();
    a->b = std::make_shared<B>();
    a->b->a = a;                                    // B から A へは weak_ptr：カウントに加わらない
    std::cout << a.use_count() << ' ' << a->b.use_count() << '\n';
}
```

```text
1 1
~A
~B
```


- 循環が断たれたので、`main` の終わりで `~A`、`~B` の順に解放された（同じ形で `alive` を数えれば 0 になる）。

### 3-2. 同じ生ポインタから 2 つの `shared_ptr` を作らない

`std::shared_ptr<T>(raw)` を**同じ `raw` に 2 回**書くと、**別々の参照カウント**ができ、**それぞれがオブジェクトを `delete` する**（二重解放）。**所有権は 1 か所で作ったスマートポインタから、コピーで増やす**。`this` から `shared_ptr` が欲しいときは `std::enable_shared_from_this` を使う。

```cpp san
#include <memory>

int main() {
    int *raw = new int(5);
    std::shared_ptr<int> p1(raw);
    std::shared_ptr<int> p2(raw);       // 別のカウント：二重解放
}
```

```text
ERROR: AddressSanitizer: attempting double-free
```


- AddressSanitizer は `attempting double-free` を報告した。**生ポインタを経由せず、`make_shared` で作る**。

---

## 4. 多態とスマートポインタ

`std::unique_ptr<Base>` で派生を所有するなら、`Base` に**仮想デストラクタ**が要る（6 章）。**`shared_ptr` は、作る時点の型のデリータを覚える**ので、`make_shared<Derived>()` を `shared_ptr<Base>` に入れれば、**基底のデストラクタが非仮想でも、派生のデストラクタが呼ばれる**。ただしこれに頼らず、**仮想デストラクタを書く**。

```cpp
#include <iostream>
#include <memory>

struct Base { ~Base() { std::cout << "~Base\n"; } };           // virtual ではない
struct Derived : Base { ~Derived() { std::cout << "~Derived\n"; } };

int main() {
    std::shared_ptr<Base> p = std::make_shared<Derived>();
}
```

```text
~Derived
~Base
```


---

## 5. 判断の型

| 状況 | 判断 |
| --- | --- |
| オブジェクトを動的に作る | **`std::make_unique`**（まず `unique_ptr`）。`new` を書かない |
| 本当に共有する（寿命が最後の利用者で決まる） | `std::make_shared` |
| 関数が読むだけ・使うだけ | **`T &` か `T *`**（`unique_ptr`・`shared_ptr` を渡さない） |
| 関数が所有権を受け取る | `std::unique_ptr<T>` を値で受け、呼び出し側は `std::move` |
| 所有権を返す | `std::unique_ptr<T>` を戻り値に（ムーブか省略） |
| 循環する関係（親子・観察者） | 子から親、観察者から対象は **`weak_ptr`** |
| 生ポインタから `shared_ptr` | 作らない。作るのは 1 回だけ。`this` なら `enable_shared_from_this` |
| `new` 以外の資源 | デリータ付きの `unique_ptr`。または 4 章の RAII クラス |
| 多態のオブジェクト | 基底に仮想デストラクタ。`unique_ptr<Base>` で持つ |
| 配列 | `std::vector`（`unique_ptr<T[]>` は避ける） |

## 6. 落としやすい点

1. **`unique_ptr` のコピー**（エラー）。所有権を渡すなら `std::move`。
2. **`std::move` した後の `unique_ptr` を使う**（空）。
3. **`shared_ptr` の循環**（カウントが 0 にならずリーク）。
4. **同じ生ポインタから 2 つの `shared_ptr`**（二重解放）。
5. **`get()` で取った生ポインタを `delete` する・別のスマートポインタに入れる**。
6. **関数に `shared_ptr` を値で渡し続ける**（カウントの更新の費用）。観察なら参照。
7. **`weak_ptr` の `lock()` の結果を確かめずに使う**。
8. **非仮想デストラクタの基底に `unique_ptr<Base>`**（未定義）。
9. **`shared_ptr` は指す先のスレッド安全を保証しない**（カウントだけ）。
10. **リーク検出ツールの沈黙は安全の証拠ではない**。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `unique_ptr` は唯一の所有で、コピー不可・ムーブ可 | `[unique.ptr]`（N4861 20.11.1／N4950 20.3.1）・`[unique.ptr.single]`（N4861 20.11.1.2／N4950 20.3.1.3）。実行：2 節の例と `diagsev`（コピーは `deleted` でエラー） |
| 所有権を渡した `unique_ptr` は空になる。デリータ付き | `[unique.ptr.single.asgn]`（N4861 20.11.1.2.3／N4950 20.3.1.3.4）・`[unique.ptr.single.modifiers]`（N4861 20.11.1.2.5／N4950 20.3.1.3.6）。実行：2 節の例（`dtor 1` が `take` の終わり、`1`） |
| `make_unique`・`make_shared` | `[unique.ptr.create]`（N4861 20.11.1.4／N4950 20.3.1.5）・`[util.smartptr.shared.create]`（N4861 20.11.3.6／N4950 20.3.2.2.7）。実行：2・3 節の例 |
| `shared_ptr` の参照カウント、`weak_ptr`、`lock()` | `[util.smartptr.shared]`（N4861 20.11.3／N4950 20.3.2.2）・`[util.smartptr.weak]`（N4861 20.11.4／N4950 20.3.2.3）。実行：3 節の例（`1 2 1`／`0 1`／`~Node`／`1 1`） |
| 循環参照はリークする（未定義ではない）。`weak_ptr` で断てる | `[util.smartptr.shared]`（N4861 20.11.3／N4950 20.3.2.2）。実行：3-1 の `alive 2` の例と `weak_ptr` の例（`~A`／`~B`）。LeakSanitizer の報告は g++ で確認（clang++ のバイナリをコンテナで動かすと出ないことがあった） |
| 同じ生ポインタから 2 つの `shared_ptr` は二重解放 | `[util.smartptr.shared.const]`（N4861 20.11.3.1／N4950 20.3.2.2.2）。実行：3-2 の ASan（`attempting double-free`） |
| `shared_ptr` は作る時点のデリータを保持する | `[util.smartptr.shared.const]`（N4861 20.11.3.1／N4950 20.3.2.2.2）。実行：4 節の例（`~Derived`／`~Base`） |
