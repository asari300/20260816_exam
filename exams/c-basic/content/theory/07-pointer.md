---
title: ポインタ（アドレス・算術・const・void *・関数ポインタ・エイリアス）
order: 7
field: ポインタ
desc: ポインタの宣言と間接参照、ポインタ算術、ポインタのポインタ、const の位置、void *、関数ポインタと qsort、NULL と C23 の nullptr、ぶら下がりポインタ、strict aliasing と memcpy
---

# ポインタ（アドレス・算術・const・void *・関数ポインタ・エイリアス）

この章が終わると、次のことができる。

- ポインタの宣言を読み書きし、`&`・`*`・`->` で値とアドレスを行き来できる。
- ポインタ算術が**要素単位**で進むこと、配列の外へ出られないことを説明できる。
- **`const` の位置**で何が変更不可になるかを言い分けられる。
- `void *` と**関数ポインタ**でコールバック（`qsort`）を書ける。
- **空ポインタ・ぶら下がりポインタ・strict aliasing**による未定義動作を避けられる。
- C23 の `nullptr` を説明できる。

教材全体での比重は **11%**（教材独自の配分。最も重く置いた章）。例は gcc 15.3.0 と clang 21.1.8、`-std=c17 -Wall -Wextra -pedantic`（C23 の例は `-std=c23`）、メモリに触れる例は `-fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。箇条番号は「C17（N2310）／C23（N3220）」の順。**アドレスの値そのものは実行のたびに変わるので、本文では値を印刷せず、比較や差だけを扱う**。

---

## 1. ポインタの基本

**ポインタは、別のオブジェクトのアドレスを持つ値**。宣言の `*` は「ポインタ型」、式の `*` は「指す先の参照（間接参照）」、`&` は「アドレスの取得」。

```c
#include <stdio.h>

int main(void)
{
    int x = 10;
    int *p = &x;
    *p = 20;
    printf("%d %d\n", x, *p);
    int *a, b;
    printf("%zu %zu\n", sizeof a, sizeof b);
    int *np = NULL;
    printf("%d %d\n", np == NULL, p != NULL);
}
```

```text
20 20
8 4
1 1
```

- **`int *a, b;` は `a` だけがポインタで、`b` は `int`**。`*` は変数ごとに付く。1行に1つずつ宣言する。
- ポインタは**型を持つ**（`int *` と `char *` は別の型）。間接参照の結果の型は指す先の型。
- 構造体へのポインタには `->`（`p->x` は `(*p).x`。9 章）。
- **初期化していないポインタは不定の値**（野良ポインタ）。使えない。指す先がまだ無いときは `NULL` を入れる。
- 条件式で、空ポインタは偽（`if (p)` は `p != NULL`）。ポインタのサイズはこの環境で 8（LP64）。
- ポインタを整数に変換する場合は `uintptr_t`（`<stdint.h>`、任意の型）。結果は処理系定義。

### 1-1. 宣言の読み方

内側から外へ、右（`[]`・`()`）を先に、左（`*`）を後に読む。

| 宣言 | 読み | `sizeof`（LP64） |
| --- | --- | --- |
| `int *a[3]` | `int *` が3つの配列（ポインタの配列） | 24 |
| `int (*a)[3]` | 3要素の `int` 配列への**ポインタ** | 8 |
| `int (*f)(int)` | `int` を取って `int` を返す関数への**ポインタ** | 8 |
| `int *f(int)` | `int *` を返す**関数** | （関数に `sizeof` は使えない） |

```c
#include <stdio.h>

int main(void)
{
    int *a[3];
    int (*b)[3];
    int (*f)(int);
    printf("%zu %zu %zu\n", sizeof a, sizeof b, sizeof f);
}
```

```text
24 8 8
```

- 未使用の変数の警告を避けるため `sizeof` で使っている。**複雑な宣言は `typedef` で分ける**と読みやすい（9 章）。

---

## 2. ポインタ算術

`p + n` は、**n 個先の要素**（`n × sizeof(*p)` バイト先）。`p - q`（同じ配列を指す2つのポインタ）は、要素数の差で、型は `ptrdiff_t`。

```c
#include <stddef.h>
#include <stdio.h>

int main(void)
{
    int a[5] = {10, 20, 30, 40, 50};
    int *p = a;
    char *c = (char *)a;
    printf("%d %d\n", *(p + 2), p[2]);
    printf("%d\n", (int)(((char *)(p + 2)) - c));
    int *q = &a[4];
    ptrdiff_t d = q - p;
    printf("%td\n", d);
    printf("%d\n", p < q);
    int *end = a + 5;
    for (int *it = a; it != end; it++)
        printf("%d ", *it);
    printf("\n");
}
```

```text
30 30
8
4
1
10 20 30 40 50 
```

- **算術は、同じ配列の要素と、その1つ後ろ（`a + n`）の範囲でだけ定義される**（C17 6.5.6 p8・p9）。**1つ後ろのポインタは作れるが、間接参照はできない**。範囲を超えたポインタを作る、または別の配列のポインタどうしを引く・比較する（`<`）のは未定義。
- ポインタの**等価比較（`==`）は、どのポインタでも可能**（ただし異なるオブジェクトのポインタが等しくなるかは配列の末尾などで微妙）。
- `void *` の算術は**規格に無い**（gcc は拡張として許し、`-pedantic` で警告する）。バイト単位で進めたいときは `(char *)` か `(unsigned char *)` にキャストする。
- 配列との関係（`a[i]` は `*(a + i)`、配列はポインタに減衰する）は 6 章。

---

## 3. ポインタのポインタと出力引数

関数が**呼び出し元のポインタ**を変えたいなら、そのポインタの**アドレス**（`T **`）を渡す（値渡しなので。5 章）。`main` の `char **argv` も、文字列へのポインタの配列の先頭。

```c
#include <stdio.h>

static void find_even(int *a, int n, int **out)
{
    *out = NULL;
    for (int i = 0; i < n; i++) {
        if (a[i] % 2 == 0) {
            *out = &a[i];
            return;
        }
    }
}

int main(void)
{
    int a[] = {3, 5, 8, 9};
    int *hit;
    find_even(a, 4, &hit);
    printf("%d %d\n", hit != NULL, hit ? *hit : -1);
    find_even(a, 2, &hit);
    printf("%d\n", hit == NULL);
}
```

```text
1 8
1
```

---

## 4. const とポインタ

**`const` は、直前の（なければ直後の）ものを変更不可にする**。右から左に読むと分かりやすい。

| 宣言 | 変えられないもの | 変えられるもの |
| --- | --- | --- |
| `const int *p`（`int const *p`） | **指す先の値**（`*p = …` は不可） | ポインタ（`p = &y` は可） |
| `int *const p` | **ポインタそのもの**（`p = …` は不可） | 指す先の値 |
| `const int *const p` | どちらも | なし |

```c diag only=gcc
int main(void)
{
    int x = 1, y = 2;
    const int *p = &x;
    int *const q = &x;
    *p = 3;
    p = &y;
    q = &y;
    *q = 4;
    return 0;
}
```

```text
main.c:6:8: error: assignment of read-only location '*p'
main.c:8:7: error: assignment of read-only variable 'q'
```

- **`char *` から `const char *` への代入は暗黙にできる**（値を読むだけに制限するだけ）。**逆（`const char *` から `char *`）は、`const` を外す**ので警告・エラーになる。`const` を無理にキャストで外して書き込むのは、元のオブジェクトが `const` なら**未定義**。
- **関数の引数で、指す先を書き換えないポインタには `const` を付ける**（`size_t strlen(const char *s)`）。呼び出し側に「変更されない」ことを約束する。
- `const char *` は文字列リテラルに使う型でもある（6 章）。

---

## 5. void *

**`void *` は、どの型のオブジェクトへのポインタでも保持できる汎用のポインタ**。C では、`void *` と他の**オブジェクトポインタ**のあいだは**暗黙に変換できる**（キャスト不要。C++ と違う）。

- **間接参照できない**（指す型が無い）。**算術もできない**（上記）。使うときは具体的な型にする。
- `malloc` は `void *` を返す（8 章）。`memcpy`・`qsort` も `void *` で受ける。
- **関数ポインタと `void *` の相互変換は規格が保証しない**（POSIX は保証する〔補足〕）。

```c
#include <stdio.h>
#include <string.h>

static void swap_any(void *a, void *b, size_t size)
{
    unsigned char tmp[64];
    if (size > sizeof tmp)
        return;
    memcpy(tmp, a, size);
    memcpy(a, b, size);
    memcpy(b, tmp, size);
}

int main(void)
{
    int x = 1, y = 2;
    double d = 1.5, e = 2.5;
    swap_any(&x, &y, sizeof x);
    swap_any(&d, &e, sizeof d);
    printf("%d %d %g %g\n", x, y, d, e);
}
```

```text
2 1 2.5 1.5
```

---

## 6. 関数ポインタ

関数の名前は、式の中でその関数への**ポインタに変換**される。宣言は `戻り値の型 (*名前)(引数の型, …)`。

```c
#include <stdio.h>

static int add(int a, int b) { return a + b; }
static int mul(int a, int b) { return a * b; }

typedef int (*binop)(int, int);

static int apply(binop f, int a, int b)
{
    return f(a, b);
}

int main(void)
{
    binop table[] = {add, mul};
    printf("%d %d\n", apply(add, 3, 4), apply(table[1], 3, 4));
    int (*fp)(int, int) = &add;
    printf("%d %d\n", fp(1, 2), (*fp)(1, 2));
}
```

```text
7 12
3 3
```

- 呼び出しは `fp(…)` でも `(*fp)(…)` でもよい（同じ）。`&add` と `add` も同じ。関数ポインタの配列で**表引きの分岐**ができる。
- 関数ポインタは**コールバック**に使う。標準の例が `qsort`・`bsearch`。

### 6-1. qsort と比較関数

`void qsort(void *base, size_t n, size_t size, int (*cmp)(const void *, const void *));` の比較関数は、**負・0・正**を返す。

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int cmp_int(const void *pa, const void *pb)
{
    int a = *(const int *)pa;
    int b = *(const int *)pb;
    return (a > b) - (a < b);
}

static int cmp_str(const void *pa, const void *pb)
{
    return strcmp(*(const char *const *)pa, *(const char *const *)pb);
}

int main(void)
{
    int v[] = {5, -2, 9, 0, 3};
    qsort(v, 5, sizeof v[0], cmp_int);
    for (int i = 0; i < 5; i++)
        printf("%d ", v[i]);
    printf("\n");
    const char *s[] = {"pear", "apple", "fig"};
    qsort(s, 3, sizeof s[0], cmp_str);
    printf("%s %s %s\n", s[0], s[1], s[2]);
    int key = 9;
    int *hit = bsearch(&key, v, 5, sizeof v[0], cmp_int);
    printf("%d\n", hit ? (int)(hit - v) : -1);
}
```

```text
-2 0 3 5 9 
apple fig pear
4
```

- 比較関数に渡るのは**要素へのポインタ**。要素が `int` なら `const int *`、要素が `char *`（文字列）なら **`char *` へのポインタ**（`const char **` 相当）。2つ目の例の二重ポインタは、その注意。
- **`return a - b;` と書かない**。差が `int` の範囲を超えると**符号付きオーバーフロー（未定義）**。`(a > b) - (a < b)` が安全。

```c san
#include <limits.h>
#include <stdio.h>

static int cmp_bad(const void *pa, const void *pb)
{
    return *(const int *)pa - *(const int *)pb;
}

int main(void)
{
    int a = INT_MIN, b = 1;
    int r = cmp_bad(&a, &b);
    printf("done\n");
    return r == 0;
}
```

```text
done
main.c:6:29: runtime error: signed integer overflow: -2147483648 - 1 cannot be represented in type 'int'
```

- UBSan が実行時にオーバーフローを報告する。**報告が出るのは検出できた場合だけ**で、出ないからといって安全とは限らない。

---

## 7. NULL と nullptr

- **空ポインタ**は、どのオブジェクト・関数も指さないことが保証されたポインタ値。定数式 `0`（**空ポインタ定数**）をポインタに代入すると空ポインタになる。**マクロ `NULL`**（`<stddef.h>` など）はその定数（`0` か `(void *)0`。処理系による）。
- **空ポインタの間接参照は未定義**。実際は多くの環境で SEGV（異常終了）になるが、規格がそう決めているわけではない。
- **C23 の `nullptr`** は**キーワードで、型 `nullptr_t` の空ポインタ定数**（N3220 6.4.4.6）。`NULL` が `0`（整数）になりうる曖昧さを避ける。`nullptr_t` は `<stddef.h>`。

```c std=c23
#include <stddef.h>
#include <stdio.h>

int main(void)
{
    int *p = nullptr;
    nullptr_t n = nullptr;
    printf("%d %d %d\n", p == nullptr, p == n, !p);
    printf("%d\n", sizeof(nullptr_t) == sizeof(void *));
}
```

```text
1 1 1
1
```

```c san diffcc
#include <stdio.h>

int main(int argc, char *argv[])
{
    (void)argv;
    int *p = argc > 5 ? &argc : NULL;
    printf("%d\n", *p);
    return 0;
}
```

```text
[gcc 15.3.0]
main.c:7:5: runtime error: load of null pointer of type 'int'
ERROR: AddressSanitizer: SEGV
[clang 21.1.8]
main.c:7:20: runtime error: load of null pointer of type 'int'
ERROR: AddressSanitizer: SEGV
```

---

## 8. ぶら下がりポインタ

**指す先の寿命が終わったあとのポインタ**（ぶら下がりポインタ、dangling pointer）を使うと未定義。原因は3つ。

1. **ブロックを出た自動変数**のアドレス（返したり保存したりする）。
2. **`free` したあとの**メモリ（8 章）。
3. **`realloc` で移動した**元のメモリ（8 章）。

```c san
#include <stdio.h>

int main(void)
{
    int *p;
    {
        int x = 5;
        p = &x;
    }
    printf("%d\n", *p);
    return 0;
}
```

```text
ERROR: AddressSanitizer: stack-use-after-scope
```

- AddressSanitizer が `stack-use-after-scope` を報告する。**ASan が無いと、たまたま 5 が読めて「動いた」ように見える**。見えるだけで、規格は何も保証しない。
- **寿命が終わったあとは、ポインタの値を使うこと自体が不定**（比較も含む。C17 6.2.4 p2）。

---

## 9. strict aliasing

**オブジェクトを、その有効な型と互換でない型の lvalue を通して読み書きするのは未定義**（C17 6.5 p7）。例外は、**文字型（`char`・`unsigned char`・`signed char`）**を通す場合と、符号の違うだけの同じ整数型、構造体・共用体のメンバーの経由などの数種類だけ。**`float` の中身を `uint32_t` のポインタで読む**のは、この規則に反する。

```c diag only=gcc O2
#include <stdint.h>

uint32_t bits(float f)
{
    return *(uint32_t *)&f;
}
```

```text
main.c:5:13: warning: dereferencing type-punned pointer will break strict-aliasing rules [-Wstrict-aliasing]
```

- 最適化（`-O2`）では、コンパイラは「別の型のポインタは同じ場所を指さない」と仮定してコードを作る。**`-O0` で動いたコードが `-O2` で壊れる**ことがある。gcc は `-Wstrict-aliasing`（`-Wall` で `-O2` のとき有効）で警告する。
- **型の見方を変えるには `memcpy`**（コンパイラは最適化で消す）か、共用体（C99 以降、メンバー経由の読み取りは許される。9 章）。

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
    float f = 1.0f;
    uint32_t u;
    memcpy(&u, &f, sizeof u);
    printf("%08x\n", (unsigned)u);
}
```

```text
3f800000
```

- 値 `3f800000` は **IEEE 754 の単精度**での 1.0 のビット列（この環境の前提。2 章）。
- **`restrict`**（C99）は、「このポインタが指すオブジェクトに、他のポインタ経由ではアクセスしない」という**約束**。`memcpy(void *restrict, const void *restrict, size_t)` がその例で、重なる領域を渡すと未定義（6 章の `memmove`）。約束を破ったコードは最適化で壊れる。

---

## 10. 判断の型

| 状況 | 判断 |
| --- | --- |
| 呼び出し元の変数を関数で変える | ポインタを渡す。ポインタ自体を変えたいなら `T **` |
| 引数のポインタで読むだけ | `const T *` にする |
| 配列を引数に渡す | `T *` と要素数 |
| 汎用の処理（コピー・並べ替え） | `void *` と要素の大きさ。ポインタ算術は `unsigned char *` で |
| 後で空かどうか調べたい | `NULL`（C23 は `nullptr`）で初期化 |
| 関数を選びたい | 関数ポインタ（`typedef` で名前を付ける） |
| 型を読み替えたい | キャストで別型のポインタを通さず、`memcpy` |
| `free` した、または有効範囲を出たポインタ | 使わない。`free` 直後に `NULL` を代入しておく |

## 11. 落としやすい点

1. **`int *a, b;` は `b` が `int`**。
2. **野良ポインタ**（未初期化）と **`NULL` の間接参照**は未定義。
3. **ポインタ算術は要素単位**。バイトで進めるのは `char *`。
4. **配列の外へのポインタ**（1つ後ろを除く）を作るのも未定義。別の配列のポインタどうしの引き算・大小比較も。
5. **`const int *p` と `int *const p` の取り違え**。
6. **比較関数で `a - b`**。オーバーフローする。
7. **`qsort` の要素が `char *` なら、比較関数が受けるのは `char **`**。
8. **ローカル変数のアドレスを返す・保存する**と、ぶら下がる。
9. **`*(uint32_t *)&f` のような型の読み替え**は strict aliasing に反する。`memcpy`。
10. **`void *` の算術・関数ポインタとの相互変換**は規格に無い。
11. `sizeof(p)` はポインタの大きさ（8）。指す先の大きさではない（5・6 章）。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `int *a, b;` の `b` は `int`、ポインタの `sizeof` は 8（LP64） | C17 6.7.6.1／N3220 6.7.7.2。実行：1節の例 |
| ポインタ算術は要素単位。配列と1つ後ろの範囲だけ定義済み | C17 6.5.6 p8・p9。実行：2節の例（8 バイト差、`q - p` は 4） |
| `void *` の算術は規格に無い（gcc は拡張） | C17 6.5.6 p2（算術には完全なオブジェクト型が要る）。GCC マニュアル（Pointer Arith） |
| `const` の位置（指す先／ポインタ）、暗黙の変換 | C17 6.7.3・6.5.16.1 p1。実行：`diag` の例（`*p = 3` と `q = &y` がエラー） |
| `void *` とオブジェクトポインタは暗黙に変換できる | C17 6.3.2.3 p1・6.5.16.1 |
| 関数ポインタの宣言・呼び出し、関数名はポインタに変換される | C17 6.3.2.1 p4・6.5.2.2。実行：6節の例 |
| `qsort`・`bsearch` の比較関数は負・0・正を返す | C17 7.22.5.2・7.22.5.1／C23 7.24.5.2・7.24.5.1。実行：6-1 の例 |
| 比較関数の `a - b` は符号付きオーバーフロー | C17 6.5 p5。実行：6-1 の UBSan の報告 |
| 空ポインタの間接参照は未定義。`NULL`・`nullptr` | C17 6.5.3.2 p4・6.3.2.3 p3／N3220 6.4.4.6。実行：`-std=c23` の例、UBSan／ASan の報告 |
| ブロックを出た自動変数を指すポインタの使用は未定義 | C17 6.2.4 p2。実行：8節の AddressSanitizer（stack-use-after-scope） |
| strict aliasing（実効型と互換でない lvalue での読み書きは未定義、文字型は例外） | C17 6.5 p6・p7。実行：`diag` の `-Wstrict-aliasing`（gcc、`-O2`）、`memcpy` の例 |
| `restrict`（C99）の約束、`memcpy` の重なりは未定義 | C17 6.7.3.1・7.24.2.1（`memcpy`） |
| 関数ポインタと `void *` の相互変換は規格が保証しない | C17 6.3.2.3、J.5.7／N3220 J.5.8（共通の拡張）。POSIX の保証は〔補足〕 |
