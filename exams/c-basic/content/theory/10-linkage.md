---
title: 記憶域期間・結合・スコープ・ヘッダの書き方
order: 10
field: 記憶域期間・結合・スコープ・ヘッダ
desc: スコープと名前の隠蔽、自動・静的・割り当て・スレッドの記憶域期間と初期化、外部結合・内部結合・結合なし、extern と static の使い分け、ヘッダに置くもの・置かないもの、インクルードガード、複数ファイルの例
---

# 記憶域期間・結合・スコープ・ヘッダの書き方

この章が終わると、次のことができる。

- **スコープ（見える範囲）・記憶域期間（生きている間）・結合（翻訳単位をまたぐ名前の同一性）**を区別して説明できる。
- ファイル内の `static` と、ブロック内の `static` の**意味の違い**を言える。
- `extern` による宣言と定義を書き分け、**複数の `.c` ファイルで変数・関数を共有**できる。
- **ヘッダに置くもの・置かないもの**を決め、**インクルードガード**を書ける。
- 「`multiple definition`」「`redefinition`」が出る典型的な原因を見分けられる。

教材全体での比重は **7%**（教材独自の配分）。例は gcc 15.3.0 と clang 21.1.8、`-std=c17 -Wall -Wextra -pedantic`（C23 の例は `-std=c23`）。複数ファイルの例は `util.c` のように書き、各例の先頭に置いたファイルと一緒にコンパイル・リンクして確かめた。箇条番号は「C17（N2310）／C23（N3220）」の順。

---

## 1. 三つの概念

| 概念 | 問い | 値 |
| --- | --- | --- |
| **スコープ** | その名前は**どこから見えるか** | ブロック・ファイル・関数（ラベル）・関数プロトタイプ（C17 6.2.1） |
| **記憶域期間** | そのオブジェクトは**いつまで生きているか** | 自動・静的・スレッド・割り当て（C17 6.2.4） |
| **結合** | 別の翻訳単位の同じ名前は**同じものか** | 外部・内部・なし（C17 6.2.2） |

どれも**名前の性質**（スコープ・結合）か、**オブジェクトの性質**（記憶域期間）で、混同しやすい。

---

## 2. スコープ

- **ブロックスコープ**: `{ }` の中で宣言した名前は、宣言から `}` まで。`for` の初期化の宣言も同様（4 章）。
- **ファイルスコープ**: 関数の外で宣言した名前は、宣言から翻訳単位の終わりまで。
- **内側の同じ名前は外側を隠す**（シャドーイング）。外側の変数が使えなくなるだけで、消えるわけではない。gcc の `-Wshadow`（`-Wall` には入らない）が警告する。

```c
#include <stdio.h>

int x = 1;

int main(void)
{
    printf("%d\n", x);
    int x = 2;
    {
        int x = 3;
        printf("%d\n", x);
    }
    printf("%d\n", x);
    for (int i = 0; i < 1; i++) {
        int x = 4;
        printf("%d\n", x);
    }
}
```

```text
1
3
2
4
```

- **宣言より前の位置からは見えない**。関数もプロトタイプが先に必要（5 章）。
- 識別子には、通常の名前・**構造体や列挙のタグ**・**メンバー**・**ラベル**の別々の名前空間がある（C17 6.2.3）。`struct stat stat;` は書ける（紛らわしい）。**列挙定数はタグではなく通常の名前**で、変数名と衝突する（9 章）。

---

## 3. 記憶域期間と初期化

| 記憶域期間 | 該当するもの | 生きている間 | 初期化しないと |
| --- | --- | --- | --- |
| **自動** | ブロック内の変数（`static` なし）・引数 | ブロックに入ってから出るまで | **不定の値**（読んではいけない。下の説明） |
| **静的** | ファイルスコープの変数・`static` 付きの変数 | プログラムの開始から終了まで | **0（ポインタは空ポインタ）** |
| **割り当て** | `malloc` などの領域 | `free` まで | 不定（`calloc` は 0） |
| **スレッド** | `_Thread_local`（C11、C23 は `thread_local`） | スレッドの開始から終了まで | 静的と同じ |

```c
#include <stdio.h>

static int zeroed;
static double d;
static int arr[3];
static char *np;

static int counter(void)
{
    static int calls = 10;
    int fresh = 0;
    calls++;
    fresh++;
    return calls * 100 + fresh;
}

int main(void)
{
    printf("%d %g %d %d %d\n", zeroed, d, arr[0], arr[2], np == NULL);
    int a = counter();
    int b = counter();
    printf("%d %d\n", a, b);
}
```

```text
0 0 0 0 1
1101 1201
```

- 静的記憶域期間の変数の初期化は**プログラム開始前に1度だけ**で、初期化子は**定数式でなければならない**（実行時の値は使えない）。自動変数は実行のたびに初期化される。
- 自動変数を**初期化せずに読む**のは、アドレスを取っていない変数なら未定義（C17 6.3.2.1 p2）。アドレスを取った変数でも値は**不定**（規格は未規定の値かトラップ表現と言うが、トラップ表現だと未定義で、最適化でも予想外の結果になる）なので、**読んでよいものとして扱わない**（C17 6.7.9 p10）。コンパイラは `-Wuninitialized`（`-Wall`）で見つけることがあるが、すべては検出できない。
- `counter()` は2回呼び、別の文で受けた（1つの `printf` の引数に並べると評価順が未規定になる。3 章）。`calls` は 10 → 11 → 12 と残り、`fresh` は毎回 0 から始まって 1。

```c diag only=gcc
int f(void);

static int x = f();

int main(void)
{
    return x;
}
```

```text
main.c:3:16: error: initializer element is not constant
```

- 静的な変数を関数の戻り値で初期化することは、**C ではできない**（C++ ではできる）。`main` の中で代入する。C23 の `constexpr`（2 章）も定数式が必要。
- **スレッド記憶域期間**を使うなら、C23 では **`thread_local`** がキーワード、C11・C17 では `_Thread_local`（`<threads.h>` を取り込むと、`thread_local` という名前のマクロが使える。取り込まないと gcc・clang とも `thread_local` はエラーになる）。

---

## 4. 結合

関数や、ファイルスコープの変数が**別の `.c` からも同じものとして見えるか**を決める。

| 結合 | 該当 | 意味 |
| --- | --- | --- |
| **外部結合** | ファイルスコープの変数・関数（`static` なし）、`extern` 宣言 | プログラム全体で同じもの。複数の翻訳単位で**宣言**できるが**定義は1つ** |
| **内部結合** | ファイルスコープで `static` を付けたもの | その翻訳単位の中だけ。同じ名前を別ファイルに置いても衝突しない |
| **結合なし** | ブロック内の変数、仮引数、タグ、メンバー | 他から参照できない |

- **関数は既定で外部結合**。ほかの翻訳単位から見せたくない関数には **`static`** を付ける（名前の衝突を避け、最適化も効く）。
- **ファイルスコープの変数は既定で外部結合**。**`const` を付けても外部結合**（C++ と違う。C17 6.2.2 p5）。
- ブロック内の `static`（3 節）は、**記憶域期間を静的にするが、結合はなし**。ファイルスコープの `static` は**結合を内部にする**。同じ `static` でも意味が違う。

### 4-1. 共有する変数: extern

**宣言**は `extern 型 名前;`（実体を作らない）、**定義**は `型 名前 = 値;`（実体を作る）。宣言はヘッダに、定義は**ちょうど1つの `.c`** に置く。

```c file=config.h
/* config.h */
extern int verbosity;
int config_level(void);
```

```c file=config.c
/* config.c */
#include "config.h"

int verbosity = 2;

static int bump(int v)
{
    return v + 1;
}

int config_level(void)
{
    return bump(verbosity);
}
```

```c file=other.c
/* other.c: bump はここにも static で定義してよい（内部結合） */
static int bump(int v)
{
    return v * 100;
}

int other_bump(int v)
{
    return bump(v);
}
```

```c link=config.c,other.c
/* main.c */
#include <stdio.h>
#include "config.h"

int other_bump(int v);

int main(void)
{
    printf("%d %d\n", verbosity, config_level());
    verbosity = 5;
    printf("%d %d\n", config_level(), other_bump(2));
}
```

```text
2 3
6 200
```

- `config.c` と `other.c` に同じ名前の `static int bump` を置いても、**内部結合なので衝突しない**。`static` を付けなければ `multiple definition` になる。
- **グローバル変数はなるべく避ける**。必要なら、アクセスする関数を用意して変数は `static` にする。

### 4-2. 定義が2つ

同じ外部名を2つの翻訳単位で**定義**すると、リンクでエラー。

```c file=a.c
int shared;
const int LIMIT = 10;
```

```c file=b.c
int shared;
const int LIMIT = 10;
```

```c diag only=gcc link=a.c,b.c
int main(void)
{
    return 0;
}
```

```text
ld: multiple definition of `shared'
ld: multiple definition of `LIMIT'
```

- 初期化子の無い `int shared;` は **仮定義**（tentative definition）。C の規格では、**同じ変数の仮定義が複数の翻訳単位にあっても**定義が1つにまとまる旧来の動作が実在する（`-fcommon`）が、**規格が認めているのは 1 つだけ**（C17 6.9.2・J.5.11 の「共通の拡張」）。**この環境の gcc 15・clang 21 は既定でエラー**（`-fno-common` が既定。`-fcommon` を付けるとリンクが通ることも手元で確認した）。既定が変わった版は gcc 10・clang 11 と言われる〔補足〕。
- ヘッダに `const int LIMIT = 10;` と書いて複数の `.c` が取り込むと、**各 `.c` に同名の定義**ができて衝突する。**ヘッダには `static const int LIMIT = 10;`（各ファイルに別のコピー）か `enum { LIMIT = 10 };`**。

---

## 5. ヘッダの書き方

**ヘッダに置くもの**: 型（`struct`・`typedef`・`enum`）、関数プロトタイプ、`extern` 変数の宣言、マクロ、`static inline` の関数、定数（`enum` か `static const`）。

**置かないもの**: 変数や（`static` でない）関数の**定義**。ヘッダは複数の翻訳単位に取り込まれるので、定義があると**各ファイルに定義ができる**。

**インクルードガード**は、同じヘッダが1つの翻訳単位に2回入ってもエラーにならないようにする。

```c file=point.h
/* point.h（ガードなし） */
struct point {
    int x, y;
};
```

```c file=shape.h
/* shape.h は point.h を使う */
#include "point.h"

struct line {
    struct point a, b;
};
```

```c diag only=gcc
#include "point.h"
#include "shape.h"

int main(void)
{
    struct line l = {{0, 0}, {1, 1}};
    return l.b.x - 1;
}
```

```text
point.h:2:8: error: redefinition of 'struct point'
```

- `shape.h` が `point.h` を取り込み、`main.c` も取り込むと、`struct point` が**2回定義される**。ガードを付ける。

```c file=point.h
/* point.h（ガードあり） */
#ifndef POINT_H
#define POINT_H

struct point {
    int x, y;
};

#endif /* POINT_H */
```

```c
#include <stdio.h>
#include "point.h"
#include "shape.h"

int main(void)
{
    struct line l = {{0, 0}, {3, 4}};
    printf("%d\n", l.b.x + l.b.y);
}
```

```text
7
```

- ガード名は**ファイルごとに一意**に（`プロジェクト名_ファイル名_H`）。**`_` で始まる名前は予約**（1 章）。
- **`#pragma once`** も広く使えるが、**規格にない**。
- ヘッダは**自己完結**（そのヘッダだけを最初に取り込んでも通る）にする。ヘッダの中で使う型のヘッダは、そのヘッダで取り込む。**取り込みの循環**は、型の宣言だけで済むなら**前方宣言**（`struct foo;`）で断つ。
- **標準ヘッダを取り込まずに関数を使う**のは、宣言が無いので C99 以降エラー（1 章）。

---

## 6. 判断の型

| 状況 | 判断 |
| --- | --- |
| 関数をほかの `.c` に見せたくない | ファイルスコープで `static` |
| 複数ファイルで変数を共有する | ヘッダに `extern` 宣言、1つの `.c` に定義。可能なら関数を通す |
| ヘッダに定数を置く | `enum` か `static const`。`const` だけは重複定義になる |
| 呼び出しをまたいで状態を持つ | ブロック内 `static`（再入・スレッドに注意）か、状態を構造体で渡す |
| `multiple definition` が出る | 同じ名前の定義が2か所ある。ヘッダに定義を書いていないか |
| `redefinition of struct` が出る | インクルードガードを付ける |
| `undefined reference` が出る | 定義の無い宣言。`.c` を渡し忘れていないか（1 章） |

## 7. 落としやすい点

1. **ファイルスコープの `static`（内部結合）と、ブロック内の `static`（静的記憶域期間）は別の意味**。
2. **自動変数は初期化されない**。静的は 0。
3. **静的変数の初期化子は定数式**。関数の戻り値は使えない。
4. **`const int N = 5;` をヘッダに書くと、各 `.c` に定義ができる**（C では外部結合）。
5. **ヘッダに変数の定義を書くと `multiple definition`**。`extern` で宣言する。
6. **ガードの無いヘッダ**は、2回取り込まれると `redefinition`。
7. **内側の変数が外側を隠す**。意図せず隠さない。
8. **`_` で始まる名前**（ガード名など）は予約。
9. **`extern` 宣言と定義で型が食い違っても、リンクは通ることがある**。必ずヘッダを双方で取り込む。
10. 関数が**既定で外部結合**。公開しない関数は `static`。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| スコープ（ブロック・ファイル・関数・関数プロトタイプ）と内側が外側を隠す | C17 6.2.1。実行：2節の例（出力は 1・3・2・4） |
| 4つの記憶域期間（自動・静的・スレッド・割り当て） | C17 6.2.4／N3220 6.2.4 |
| 静的な変数は 0 で初期化、自動は不定。静的の初期化子は定数式 | C17 6.7.9 p10・p4。実行：3節の例、`diag` の例（gcc のエラー） |
| 外部結合・内部結合・結合なし。`const` でも外部結合 | C17 6.2.2 p3・p5。実行：4-1・4-2 の例 |
| ブロック内の `static` は結合なしで記憶域期間だけ静的 | C17 6.2.2 p6・6.2.4 p3。実行：3節の `counter` |
| 同じ `static` の関数名は別ファイルで衝突しない | 実行：4-1 の例 |
| 仮定義（tentative definition）と `-fcommon` | C17 6.9.2 p2・J.5.11。実行：4-2 の `diag` の例（gcc 15.3.0）と、手元の gcc 15.2・clang 21 での `-fcommon` の有無の比較 |
| ヘッダに定義を書いた `const` はリンクで衝突する | 実行：4-2 の `diag` の例（`LIMIT`） |
| インクルードガードで二重定義を防ぐ。`#pragma once` は規格外 | 実行：5節の2つの例。C17 6.10.6（`#pragma` の既定の扱い） |
| `thread_local` は C23 のキーワード、C11 は `_Thread_local` | N3220 6.4.1・6.7.2。C17 6.7.1 |
