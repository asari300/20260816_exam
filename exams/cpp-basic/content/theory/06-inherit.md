---
title: 継承と仮想関数（virtual デストラクタ・override／final・スライシング）
order: 6
field: 継承と仮想関数
desc: 公開継承と構築・破棄の順序、仮想関数と動的束縛、override と final、純粋仮想関数と抽象クラス、virtual デストラクタ、スライシング、コンストラクタ中の仮想呼び出し、名前の隠蔽、dynamic_cast、多重継承
---

# 継承と仮想関数（virtual デストラクタ・override／final・スライシング）

この章が終わると、次のことができる。

- **仮想関数**が基底クラスへの参照・ポインタ越しに**派生側を呼ぶ**仕組みと、**非仮想関数は静的に決まる**ことを説明できる。
- **`override`・`final`**で、仮想関数の書き間違いをコンパイル時に検出できる。
- **基底クラスのデストラクタに `virtual` が要る**理由を説明できる。
- **スライシング**（派生オブジェクトを基底クラスの値にコピーして派生部分を失う）を見抜ける。
- コンストラクタ・デストラクタの中の仮想呼び出し、**既定引数**、**名前の隠蔽**の落とし穴を知っている。
- `dynamic_cast` の使いどころを説明できる。

教材全体での比重は **8%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`、メモリに触れる例は `-g -fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。スマートポインタでの多態は 10 章。

---

## 1. 継承と仮想関数

`class D : public B { … };` で `D` は `B` を**公開継承**する（`D` を `B` として扱える）。**構築は基底が先**（基底 → メンバ → 派生のボディ）、**破棄は逆**（4 章）。

- **仮想関数**（`virtual`）：基底クラスの**参照・ポインタ**から呼んだとき、**実際のオブジェクトの型（動的な型）**の関数が呼ばれる（`[class.virtual]`（N4861 11.7.2／N4950 11.7.3））。
- **非仮想関数**：**式の型（静的な型）**で決まる。派生が同名の関数を定義しても、基底の参照から呼べば基底の版（隠蔽。後述）。

```cpp
#include <iostream>

struct Base {
    Base() { std::cout << "Base ctor\n"; }
    virtual ~Base() { std::cout << "Base dtor\n"; }
    void hello() const { std::cout << "Base::hello\n"; }
    virtual void speak() const { std::cout << "Base::speak\n"; }
};
struct Derived : Base {
    Derived() { std::cout << "Derived ctor\n"; }
    ~Derived() override { std::cout << "Derived dtor\n"; }
    void hello() const { std::cout << "Derived::hello\n"; }
    void speak() const override { std::cout << "Derived::speak\n"; }
};

int main() {
    Derived d;
    Base &b = d;
    b.hello();       // 非仮想：静的な型（Base）で決まる
    b.speak();       // 仮想：動的な型（Derived）で決まる
    d.hello();
}
```

```text
Base ctor
Derived ctor
Base::hello
Derived::speak
Derived::hello
Derived dtor
Base dtor
```

- `override` は「基底の仮想関数を上書きするつもり」の宣言で、**シグネチャが合わなければコンパイルエラー**にする。**`final`** は、それ以上の上書き（関数）・継承（クラス）を禁じる。
- **複数の基底があるときの構築順は、`class D : B2, B1` と書いた基底の並び順**（コンストラクタの初期化子リストの並びではない。メンバと同じ規則）。**仮想基底は、仮想でない基底より先**に、いちばん外側の派生クラスが構築する（`D : B, C`・`B`・`C` が `virtual A` を継承していれば、`A`・`B`・`C`・`D` の順。g++・clang++ で確かめた）。
- **アクセス指定は名前の参照にだけ効く**。基底で `public` の仮想関数を、派生で `private` に上書きしても、基底の参照から呼べば派生の版が呼ばれる。
- 実装は**仮想関数表（vtable）**と、オブジェクトに入る**隠れたポインタ**（vptr）で行うのが一般的だが、**規格が決めるのは振る舞いで、実装方法ではない**。

```cpp diffcc diag
struct B {
    virtual void f() const {}
    virtual ~B() = default;
};
struct D : B {
    void f() override {}      // const が無い：別の関数になってしまう
};
int main() {}
```

```text
[g++ 15.3.0]
main.cpp:6:10: error: 'void D::f()' marked 'override', but does not override
main.cpp:2:18: warning: 'virtual void B::f() const' was hidden [-Woverloaded-virtual=]
[clang++ 21.1.8]
main.cpp:6:14: error: non-virtual member function marked 'override' hides virtual member function
```

- `override` を付けなければ、これは**別の新しい仮想関数**として通り、上書きされず**基底版が呼ばれ続ける**事故になる（g++ は、上書きされずに隠れた `B::f` を `-Woverloaded-virtual` で警告した。clang++ は `override` のエラーだけ）。**上書きするときは必ず `override`**。

### 1-1. 純粋仮想関数と抽象クラス

`virtual void f() = 0;` を持つクラスは**抽象クラス**で、オブジェクトを作れない。派生クラスが全部上書きして初めて作れる。**インタフェース**を表すのに使う。

- 純粋仮想関数にも**本体を書ける**（派生から `B::f()` で呼ぶ用途）。
- **仮想デストラクタが純粋でも、本体は必要**（派生のデストラクタが呼ぶ）。

---

## 2. 仮想デストラクタ

**基底クラスのポインタで `delete` するなら、基底のデストラクタは `virtual`** でなければならない。そうでないと**未定義動作**（`[expr.delete]`（N4861 7.6.2.8／N4950 7.6.2.9））。派生側のデストラクタが呼ばれず、**派生のメンバが解放されない**ことが典型的な症状。

```cpp warn san
#include <iostream>

struct Base { ~Base() { std::cout << "Base dtor\n"; } };    // virtual がない
struct Derived : Base {
    int *p = new int[100];
    ~Derived() { delete[] p; std::cout << "Derived dtor\n"; }
};

int main() {
    Base *b = new Derived;
    delete b;                  // 静的な型 Base と動的な型 Derived が違う：未定義動作
}
```

```text
ERROR: AddressSanitizer: new-delete-type-mismatch
```

- AddressSanitizer は `new-delete-type-mismatch`（確保した型と解放の型の大きさが違う）を報告した。**この例では g++ も clang++ も警告しなかった**（〔補足〕GCC のマニュアルは、この警告を「仮想関数を持つクラス」の `delete` に対するものと説明している。この例以外では確かめていない）。
- **ポリモーフィックに使うクラス（仮想関数を 1 つでも持つ基底）には、`virtual ~Base() = default;` を書く**。逆に、継承されない値型には書かない（vptr が増える）。

---

## 3. スライシング

派生クラスのオブジェクトを**基底クラスの値**に代入・コピー・値渡しすると、**基底部分だけがコピーされ、派生部分は切り落とされる**。コピー先は純粋な基底オブジェクトなので、**仮想関数も基底版**になる。

```cpp
#include <iostream>

struct Animal {
    virtual ~Animal() = default;
    virtual const char *name() const { return "animal"; }
};
struct Dog : Animal {
    int tricks = 3;
    const char *name() const override { return "dog"; }
};

void show_value(Animal a) { std::cout << a.name() << '\n'; }          // 値渡し：スライスされる
void show_ref(const Animal &a) { std::cout << a.name() << '\n'; }

int main() {
    Dog d;
    Animal a = d;                                                      // スライス
    std::cout << a.name() << ' ' << sizeof(a) << ' ' << sizeof(d) << '\n';
    show_value(d);
    show_ref(d);
}
```

```text
animal 8 16
animal
dog
```

- `sizeof` の 8 と 16 は**この環境（vptr 8 バイト＋ `int`）の実装**の結果。
- **多態に使うオブジェクトは、参照かポインタ（スマートポインタ）で持つ**。`std::vector<Animal>` に `Dog` を入れると**全部スライスされる**。**基底クラスのコピーを禁止**（`= delete`）するか、`protected` にして防ぐ。

---

## 4. 落とし穴：コンストラクタ中の仮想呼び出し・既定引数・隠蔽

### 4-1. コンストラクタ・デストラクタの中の仮想関数

基底クラスのコンストラクタの中では、**派生部分はまだ作られていない**ので、**動的な型は基底クラス自身**になり、仮想関数を呼んでも**基底の版**が呼ばれる（デストラクタも同じ。`[class.cdtor]`（N4861 11.10.4／N4950 11.9.5））。

```cpp
#include <iostream>

struct B {
    B() { init(); }
    virtual ~B() = default;
    virtual void init() { std::cout << "B::init\n"; }
};
struct D : B {
    void init() override { std::cout << "D::init\n"; }
};

int main() { D d; d.init(); }
```

```text
B::init
D::init
```

- 純粋仮想関数をコンストラクタから呼ぶと、**未定義動作**（実行時エラーになる処理系が多い）。初期化が段階に分かれるなら、**ファクトリ関数や 2 段階の `init()`** を使う。

### 4-2. 仮想関数の既定引数

**既定引数は静的な型で決まる**（仮想呼び出しの結果とは別に）。基底の参照で呼ぶと、**派生の関数に、基底の既定値が渡される**。

```cpp
#include <iostream>

struct B {
    virtual void f(int x = 1) const { std::cout << "B " << x << '\n'; }
    virtual ~B() = default;
};
struct D : B {
    void f(int x = 2) const override { std::cout << "D " << x << '\n'; }
};

int main() {
    D d;
    B &b = d;
    b.f();       // 関数は D::f、既定値は B のもの
    d.f();
}
```

```text
D 1
D 2
```

- **仮想関数に既定引数を付けない**（オーバーロードで代用する）。

### 4-3. 名前の隠蔽

派生クラスで基底と**同じ名前**の関数を定義すると、**シグネチャが違っても基底の同名の関数は隠れる**（オーバーロードされない）。`using Base::f;` で持ち込む。

```cpp
#include <iostream>

struct B {
    void g(int) { std::cout << "B::g(int)\n"; }
};
struct D1 : B {
    void g(double) { std::cout << "D1::g(double)\n"; }
};
struct D2 : B {
    using B::g;
    void g(double) { std::cout << "D2::g(double)\n"; }
};

int main() {
    D1 a; a.g(1);
    D2 b; b.g(1);
}
```

```text
D1::g(double)
B::g(int)
```

---

## 5. 実行時の型：`dynamic_cast`

基底へのポインタ・参照から**派生クラスへ安全に戻す**のが `dynamic_cast`（基底が多態的（仮想関数を持つ）であること）。**ポインタは失敗すると `nullptr`、参照は `std::bad_cast` を投げる**。`static_cast` による下向きの変換は**検査されず**、型が違えば未定義動作。

```cpp
#include <iostream>
#include <typeinfo>

struct Shape { virtual ~Shape() = default; };
struct Circle : Shape { double r = 1.5; };
struct Square : Shape {};

int main() {
    Circle c;
    Shape *s = &c;
    Square sq;
    Shape &r = sq;
    Circle *p1 = dynamic_cast<Circle *>(s);
    Square *p2 = dynamic_cast<Square *>(s);
    std::cout << (p1 != nullptr) << ' ' << (p2 != nullptr) << ' ' << (typeid(*s) == typeid(Circle)) << '\n';
    try {
        (void)dynamic_cast<Circle &>(r);
    } catch (const std::bad_cast &) {
        std::cout << "bad_cast\n";
    }
}
```

```text
1 0 1
bad_cast
```

- **`dynamic_cast` や `typeid` の多用は設計の見直しの合図**（仮想関数で振る舞いを分けるほうがよい）。RTTI を切る `-fno-rtti` では使えない。

### 5-1. 多重継承

C++ は**複数の基底クラス**を持てる。同じ基底が 2 経路で入る**ひし形**では、**基底が 2 つ**になり、名前が**あいまい**になる。`virtual` 継承で 1 つにまとめる。

```cpp diagsev
struct A { int v = 0; };
struct B : A {};
struct C : A {};
struct D : B, C {};
int main() {
    D d;
    return d.v;
}
```

```text
main.cpp:7:14: error: request for member 'v' is ambiguous
```

- インタフェース（純粋仮想関数だけの基底）を複数継承する使い方が一般的。**データを持つ基底の多重継承は避ける**。

---

## 6. 判断の型

| 状況 | 判断 |
| --- | --- |
| 基底の仮想関数を上書きする | **`override` を付ける** |
| それ以上上書き・継承させない | `final` |
| 基底ポインタで `delete` する | 基底に **`virtual ~Base() = default;`** |
| 多態のオブジェクトを持つ | **参照かポインタ（スマートポインタ）**。値で持たない（スライス） |
| 基底のコピーを防ぎたい | コピー操作を `= delete`（または `protected`） |
| コンストラクタで初期化の分岐が要る | 仮想関数を呼ばず、ファクトリ関数にする |
| 仮想関数に既定値 | 付けない（静的な型で決まる） |
| 派生で同名の関数を足す | `using Base::f;` を忘れない |
| 型で分岐したい | まず仮想関数。どうしても要るなら `dynamic_cast`（ポインタは `nullptr` 検査） |
| 共有したいだけ | 継承より**メンバとして持つ**（合成） |

## 7. 落としやすい点

1. **基底のデストラクタが非 `virtual`** で、基底ポインタから `delete`（未定義動作）。
2. **`override` を付けず、`const` や引数の型が違って上書きされていない**。
3. **スライシング**：値渡し・値のコンテナ・代入。
4. **コンストラクタ・デストラクタ中の仮想呼び出しは基底の版**。
5. **仮想関数の既定引数は静的な型で決まる**。
6. **派生の同名の関数が基底のオーバーロードを隠す**。
7. **`static_cast` での下向きの変換は検査されない**。
8. **ひし形継承のあいまい**。
9. **`private` 継承・`protected` 継承は「is-a」ではない**（実装の利用。基底への変換が外から見えない）。
10. **基底に仮想デストラクタを書くと、そのクラスの暗黙のムーブが作られない**（5 章。コピーは作られるが非推奨。ムーブを使うなら `= default` を書く）。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 仮想関数は動的な型で呼ばれる。非仮想は静的な型で決まる | `[class.virtual]`（N4861 11.7.2／N4950 11.7.3）。実行：1 節の例（`Base::hello`／`Derived::speak`／`Derived::hello`） |
| 構築は基底が先、破棄は逆 | `[class.base.init]`（N4861 11.10.2／N4950 11.9.3）・`[class.dtor]`（N4861 11.4.6／N4950 11.4.7）。実行：1 節の例 |
| `override`・`final` | `[class.virtual]`（N4861 11.7.2／N4950 11.7.3）（`override`・`final` の規則も同じ節）。実行：1 節の `diffcc`（`override` のエラー、g++ の `-Woverloaded-virtual`） |
| 基底に仮想デストラクタが無いと、基底ポインタでの `delete` は未定義 | `[expr.delete]`（N4861 7.6.2.8／N4950 7.6.2.9）。実行：2 節の ASan（`new-delete-type-mismatch`） |
| スライシング（基底の値へのコピーで派生部分を失う） | `[class.copy.ctor]`（N4861 11.4.4.2／N4950 11.4.5.3）・`[class.virtual]`（N4861 11.7.2／N4950 11.7.3）。実行：3 節の例（`animal 8 16`／`animal`／`dog`） |
| コンストラクタ中の仮想呼び出しは構築中のクラスの版 | `[class.cdtor]`（N4861 11.10.4／N4950 11.9.5）。実行：4-1 の例（`B::init`／`D::init`） |
| 既定引数は静的な型で決まる | `[dcl.fct.default]`（N4861 9.3.3.6／N4950 9.3.4.7）。実行：4-2 の例（`D 1`／`D 2`） |
| 派生の同名の関数は基底のそれを隠す（`using` で持ち込む） | `[class.member.lookup]`（N4861 11.8／N4950 6.5.2）・`[namespace.udecl]`（N4861／N4950 とも 9.9）。実行：4-3 の例 |
| `dynamic_cast`：ポインタは `nullptr`、参照は `bad_cast` | `[expr.dynamic.cast]`（N4861 7.6.1.6／N4950 7.6.1.7）。実行：5 節の例 |
| ひし形継承はあいまい | `[class.mi]`（N4861 11.7.1／N4950 11.7.2）・`[class.member.lookup]`（N4861 11.8／N4950 6.5.2）。実行：5-1 の `diagsev` |
