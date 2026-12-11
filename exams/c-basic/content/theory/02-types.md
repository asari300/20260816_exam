---
title: 型と値（整数型・浮動小数点・文字・リテラル・limits）
order: 2
field: 型と値
desc: 整数型の大きさと範囲、符号付きと符号なし、素の char の符号、リテラルの型、浮動小数点の誤差と特殊値、_Bool と bool、固定幅整数、C23 の constexpr と 2進リテラル
---

# 型と値（整数型・浮動小数点・文字・リテラル・limits）

この章が終わると、次のことができる。

- 整数型の **大きさと範囲が処理系で決まる**ことを理解し、`<limits.h>`・`<stdint.h>` で必要な幅を選べる。
- **符号付きオーバーフロー（未定義）と符号なしの巻き戻り（定義済み）** を区別できる。
- 整数リテラル・文字定数・浮動小数点リテラルの **型**を言い当てられる。
- `char` の符号が処理系定義であることを踏まえて、バイトを安全に扱える。
- 浮動小数点の誤差・`NaN`・無限大と、`float`／整数の変換で何が起きるかを説明できる。
- C99 の `_Bool`、C23 の `bool`・`constexpr`・2進リテラルを区別して使える。

教材全体での比重は **10%**（教材独自の配分）。前提は **x86-64 Linux（LP64）、2の補数、`CHAR_BIT` は 8**。2の補数は C23 で初めて義務になった（N3220 6.2.6.2）。C17 までは、符号付き整数の表現に符号と絶対値・1の補数も許していた。

---

## 1. 整数型と大きさ

規格が決めるのは **最小の範囲と、型どうしの大小関係**だけで、実際の大きさは処理系しだい（これが処理系定義）。`<limits.h>` が範囲を、`sizeof` が大きさ（バイト数）を教える。

```c
#include <limits.h>
#include <stddef.h>
#include <stdio.h>

int main(void)
{
    printf("CHAR_BIT=%d\n", CHAR_BIT);
    printf("char=%zu short=%zu int=%zu long=%zu long long=%zu\n",
           sizeof(char), sizeof(short), sizeof(int), sizeof(long), sizeof(long long));
    printf("pointer=%zu size_t=%zu ptrdiff_t=%zu\n",
           sizeof(void *), sizeof(size_t), sizeof(ptrdiff_t));
    printf("INT_MIN=%d INT_MAX=%d UINT_MAX=%u\n", INT_MIN, INT_MAX, UINT_MAX);
    printf("LONG_MAX=%ld ULONG_MAX=%lu\n", LONG_MAX, ULONG_MAX);
    printf("LLONG_MAX=%lld\n", LLONG_MAX);
    printf("SCHAR_MIN=%d UCHAR_MAX=%d CHAR_MIN=%d CHAR_MAX=%d\n", SCHAR_MIN, UCHAR_MAX, CHAR_MIN, CHAR_MAX);
}
```

```text
CHAR_BIT=8
char=1 short=2 int=4 long=8 long long=8
pointer=8 size_t=8 ptrdiff_t=8
INT_MIN=-2147483648 INT_MAX=2147483647 UINT_MAX=4294967295
LONG_MAX=9223372036854775807 ULONG_MAX=18446744073709551615
LLONG_MAX=9223372036854775807
SCHAR_MIN=-128 UCHAR_MAX=255 CHAR_MIN=-128 CHAR_MAX=127
```

- `sizeof(char)` は **規格で必ず 1**（バイトの定義）。1バイトのビット数が `CHAR_BIT`（8 以上）。
- 規格が保証する最小は **`int` 16 ビット以上、`long` 32 ビット以上、`long long` 64 ビット以上**（C17 5.2.4.2.1／C23 5.2.5.3.2）。大小関係は `short` ≤ `int` ≤ `long` ≤ `long long`。
- この環境（LP64）では `int` 32・`long` 64・ポインタ 64。**Windows の 64 ビット環境（LLP64）では `long` が 32 ビット**だと言われる〔補足〕（本教材では確かめていない）。`long` の大きさを仮定しない。
- **`size_t`** は `sizeof` の結果の型で、符号なし整数。配列の添字・要素数・バイト数に使う。表示は `%zu`。`ptrdiff_t` はポインタの差の型で符号付き。
- 値の範囲を決めたいなら、`<stdint.h>` の **固定幅整数**（C99）: `int8_t`・`uint8_t`・`int16_t`・`int32_t`・`int64_t`・`uint32_t` ほか。**ちょうどその幅の型を持たない処理系には存在しない**（任意）。`int_least32_t`・`int_fast32_t` は必ずある。`intptr_t`・`uintptr_t` はポインタを入れられる整数（任意）。

```c
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

int main(void)
{
    int32_t a = INT32_MAX;
    uint64_t b = UINT64_MAX;
    printf("%" PRId32 " %" PRIu64 "\n", a, b);
    printf("%zu %zu\n", sizeof(int_least16_t), sizeof(int_fast16_t));
}
```

```text
2147483647 18446744073709551615
2 8
```

- `<inttypes.h>` の **`PRId32`・`PRIu64` などの書式マクロ**で、幅付きの型を `printf` できる。`int64_t` が `long` か `long long` かは処理系で違うので、`%ld` と決め打ちしない。
- `int_fast16_t` は速さ優先で、この環境では 8 バイト。幅の目安であって保証ではない。

---

## 2. 符号付きと符号なし

| 型 | 範囲を超える計算 |
| --- | --- |
| **符号なし**整数 | **定義済み**。2^N を法とする（巻き戻る）。オーバーフローとは呼ばない（C17 6.2.5 p9） |
| **符号付き**整数 | **未定義動作**（C17 6.5 p5）。巻き戻ると思ってはいけない（12 章） |

```c
#include <limits.h>
#include <stdio.h>

int main(void)
{
    unsigned u = UINT_MAX;
    u = u + 1;
    printf("%u\n", u);
    printf("%u\n", (unsigned)-1);
    unsigned char c = 255;
    c = c + 1;
    printf("%d\n", c);
    unsigned big = 3000000000u;
    printf("%d\n", (int)big);
}
```

```text
0
4294967295
0
-1294967296
```

- 符号なしの `UINT_MAX + 1` は 0。`(unsigned)-1` は **`UINT_MAX`**（負数を符号なしに変換すると 2^N を足した値になる。C17 6.3.1.3）。
- `unsigned char` の `255 + 1` は、**計算は `int` で行われて 256**、それを代入するときに 0 になる（整数昇格。3 章）。
- 最後の `(int)3000000000u` は **結果が処理系定義**（規格は「処理系定義の値になるか、処理系定義のシグナルが上がる」と言う。6.3.1.3 p3）。gcc は「2^N を法として範囲に収める」と文書化している（clang も同じ結果になった）。**たまたま負の値になるからといって、符号付きのオーバーフローが定義されたことにはならない**。
- 符号なしの範囲外への負数の代入（`unsigned x = -1;`）は警告も出ずに通る。意図したものか、型の選び間違いか、区別がつかなくなる。

**どちらを使うか**: 個数・大きさ・添字は `size_t`（符号なし）。足し引きで負になりうる量は符号付き。**符号付きと符号なしを比較・混在させない**（3 章に落とし穴）。

---

## 3. char と文字

- `char` は文字を入れる型で、**1バイト**。**素の `char`（`signed`・`unsigned` を付けない）が符号付きか符号なしかは処理系定義**。x86-64 の gcc・clang では符号付き、ARM の Linux では符号なしが多いと言われる〔補足〕。
- `signed char`・`unsigned char`・`char` は **3つの別の型**。数値として使うなら `signed char`／`unsigned char`、**生のバイト列は `unsigned char`**。

```c
#include <limits.h>
#include <stdio.h>

int main(void)
{
    unsigned char raw = 200;
    char c = (char)raw;
    printf("%d %d\n", raw, c);
    printf("CHAR_MIN=%d\n", CHAR_MIN);
    printf("%zu %zu\n", sizeof 'a', sizeof(char));
    printf("%d %d %d\n", 'A', '\n', '\0');
    printf("%d\n", '\x41');
}
```

```text
200 -56
CHAR_MIN=-128
4 1
65 10 0
65
```

- 200 を素の `char` に入れて `int` に戻すと -56。**符号付きの `char` では範囲外の値**で、結果は処理系定義。`CHAR_MIN` が負（この環境）なら符号付き。
- **C では文字定数 `'a'` の型は `int`**（`sizeof 'a'` は 4）。C++ では `char`。**C23 では `u8'a'` が `char8_t`（`unsigned char`）型の文字定数になる**。
- 文字定数の値は**実行文字集合**での値。ASCII なら `'A'` は 65。`'\n'` は 10、`'\0'` は 0。`'\x41'` は 16 進のエスケープ。
- 文字列の終端の `'\0'` と、`NULL`（ポインタ）と、文字 `'0'`（ASCII の 48）は**別物**（6 章）。
- `isalpha` など `<ctype.h>` の関数は引数が **`unsigned char` の範囲か `EOF`** でなければならない。素の `char`（負の値がありうる）を直接渡すと未定義動作。`(unsigned char)c` にキャストして渡す。

---

## 4. リテラルの型

リテラルには型がある。**サフィックス（`u`・`l`・`ll`）の有無と値の大きさで決まる**（C17 6.4.4.1／C23 6.4.4.2）。型の名前を表示するために、C11 の `_Generic` を使う。

```c
#include <stdio.h>

#define TN(x) _Generic((x),                              \
    int: "int", unsigned: "unsigned int",                 \
    long: "long", unsigned long: "unsigned long",         \
    long long: "long long", unsigned long long: "unsigned long long", \
    float: "float", double: "double", long double: "long double", \
    char: "char", default: "other")

int main(void)
{
    puts(TN(2147483647));
    puts(TN(2147483648));
    puts(TN(0x7fffffff));
    puts(TN(0x80000000));
    puts(TN(4294967295));
    puts(TN(10u));
    puts(TN(10UL));
    puts(TN('a'));
    puts(TN(1.5));
    puts(TN(1.5f));
    puts(TN(1.5L));
    puts(TN(sizeof 1));
}
```

```text
int
long
int
unsigned int
long
unsigned int
unsigned long
int
double
float
long double
unsigned long
```

- **10 進のサフィックスなしは `int`・`long`・`long long` の順に入る最初の型**（符号なしにはならない）。**16 進・8 進のサフィックスなしは、`int`・`unsigned int`・`long`・`unsigned long`… の順**。同じ値でも `2147483648`（`long`）と `0x80000000`（`unsigned int`）で型が違うのはこのため。
- 整数リテラルに負数は無い。`-5` は **単項 `-` ＋リテラル 5**。`INT_MIN` が `(-2147483647 - 1)` と書かれるのは、`-2147483648` が「`-` ＋ `long` の 2147483648」になってしまうから。
- `1.5` は `double`、`1.5f` は `float`、`1.5L` は `long double`。**サフィックスなしの浮動小数点は `double`**。
- 先頭が **0 の整数は8進数**（`010` は 8）。先頭に 0 を付けて桁をそろえない。
- C23 は **2進リテラル `0b1010`** と、**桁区切りの `'`**（`1'000'000`）を標準にした（C17 までは拡張）。

```c std=c23
#include <stdio.h>

int main(void)
{
    int a = 0b1010;
    long b = 1'000'000;
    printf("%d %ld\n", a, b);
}
```

```text
10 1000000
```

- C17 の `-pedantic` では、gcc が 2進リテラルに警告を出す（拡張だから）。

```c diag only=gcc
int main(void)
{
    int a = 0b1010;
    return a - 10;
}
```

```text
main.c:3:13: warning: binary constants are a C23 feature or GCC extension [-Wpedantic]
```

---

## 5. 浮動小数点

- 型は `float`・`double`・`long double`。この環境では 4・8・16 バイト。表現は処理系定義だが、x86-64 の gcc・clang は IEEE 754（`float` が単精度、`double` が倍精度）。この前提のとき、実装は `__STDC_IEC_559__` を定義して Annex F への適合を示してよい（C17。C23 では新しい名前 `__STDC_IEC_60559_BFP__` に移り、旧名は廃止予定）。**gcc は glibc の定義で `__STDC_IEC_559__` を定義するが、clang は既定では定義しない**（`-dM -E` で確認）。
- 10 進の小数の多くは**2進で正確に表せない**。`0.1` は近似値。

```c
#include <float.h>
#include <math.h>
#include <stdio.h>

int main(void)
{
    double x = 0.1 + 0.2;
    printf("%.17g\n", x);
    printf("%d\n", x == 0.3);
    printf("%d\n", fabs(x - 0.3) < DBL_EPSILON);
    float f = 16777216.0f;
    printf("%d\n", f + 1.0f == f);
    printf("DBL_EPSILON=%g FLT_EPSILON=%g DBL_DIG=%d FLT_DIG=%d\n", DBL_EPSILON, FLT_EPSILON, DBL_DIG, FLT_DIG);
    volatile double zero = 0.0;
    double inf = 1.0 / zero;
    double nan = zero / zero;
    printf("%g %g\n", inf, -inf);
    printf("%d %d\n", nan == nan, isnan(nan));
    printf("%d\n", (int)-2.7);
    printf("%d\n", (int)2.7);
}
```

```text
0.30000000000000004
0
1
1
DBL_EPSILON=2.22045e-16 FLT_EPSILON=1.19209e-07 DBL_DIG=15 FLT_DIG=6
inf -inf
0 1
-2
2
```

- `0.1 + 0.2 == 0.3` は偽。**浮動小数点を `==` で比べない**。差が許容範囲（`DBL_EPSILON` は 1 付近の最小の刻み）より小さいかで調べる。値が大きいときは**相対誤差**で比べる（`DBL_EPSILON` の絶対比較は 1 付近の値向け）。
- `float` は 24 ビットの仮数なので 16777216（2^24）を超えると整数を全部は表せず、`f + 1.0f == f` が真になる。`DBL_DIG` は「10 進で何桁までは往復で保たれるか」で、`double` が 15。
- 0.0 で割ると IEEE 754 の処理系では **±無限大**、`0.0/0.0` は **NaN**（Not a Number）。`NaN` は自分自身とも等しくない（`nan == nan` は偽）。判定は `isnan`。ただし規格上は **`/` の第2オペランドが 0 のとき、型を問わず未定義**（C17 6.5.5 p5）。Annex F に従う処理系（上の `__STDC_IEC_559__`）だけが IEEE 754 の結果を保証する。また**整数の 0 除算は常に未定義**（3 章・12 章）。
- 浮動小数点から整数への変換は **0 の方向への切り捨て**（`(int)-2.7` は -2）。結果が整数型で表せない値になると**未定義動作**（C17 6.3.1.4）。
- 整数から `float` への変換は、表せない値は近い値に丸められる。大きな整数を `float` に入れて使わない。

---

## 6. _Bool と bool

- C99 で **`_Bool`** が入った。**0 以外の値を入れると 1 になる**（C17 6.3.1.2）。ふつうの整数への変換と違い、巻き戻りで 0 になることは無い。
- `<stdbool.h>` は `bool`（`_Bool` の別名）・`true`（1）・`false`（0）を定義するマクロ（C99〜C17）。**C23 では `bool`・`true`・`false` がキーワードになり、`<stdbool.h>` は不要**（N3220 6.4.1）。
- 関係演算子・論理演算子の結果は、`_Bool` ではなく **`int` の 0 か 1**（3 章）。

```c std=c23
#include <stdio.h>

int main(void)
{
    bool b = 256;
    unsigned char u = (unsigned char)256;
    printf("%d %d\n", b, u);
    printf("%d %d\n", true, false);
    printf("%zu\n", sizeof(bool));
}
```

```text
1 0
1 0
1
```

- C17 でも同じ例が `#include <stdbool.h>` を足せば動く。

```c
#include <stdbool.h>
#include <stdio.h>

int main(void)
{
    volatile double h = 0.5;
    volatile double zero = 0.0;
    bool b = h;
    bool z = zero;
    printf("%d %d\n", b, z);
}
```

```text
1 0
```

---

## 7. const と定数

- **`const` を付けた変数は代入できない**（コンパイルエラー）。ただし **C の `const` 変数は定数式ではない**（C++ と違う）。ブロックスコープの配列の大きさに使うと、可変長配列（VLA、6 章）になる（ファイルスコープでは gcc がエラー、clang は拡張として畳み込む）。
- 名前付き定数は、**`enum`**（9 章）か **`#define`**。C23 の **`constexpr`** は、定数式であることが保証された名前付き定数を定義する。

```c diag only=gcc
int main(void)
{
    const int n = 3;
    n = 4;
    return n;
}
```

```text
main.c:4:7: error: assignment of read-only variable 'n'
```

```c std=c23
#include <stdio.h>

constexpr int N = 4;

int main(void)
{
    int a[N] = {1, 2, 3, 4};
    typeof(a[0]) first = a[0];
    auto half = 2.5;
    printf("%zu %d %zu\n", sizeof a / sizeof a[0], first, sizeof half);
}
```

```text
4 1 8
```

- C23 の **`typeof`**（式から型を取り出す。以前は gcc・clang の拡張）も標準になった（N3220 6.7.3.6）。`auto` による型推論（初期化子から変数の型を決める。`auto half = 2.5;` は `double`）も C23 で入った（N3220 6.7.10）。上の例で動かした。
- `volatile` は「この変数の読み書きは最適化で省いてはいけない」という印で、ハードウェアレジスタや `setjmp`／シグナルハンドラと共有する変数向け。**スレッド間の同期には使えない**（C11 の `_Atomic` を使う）。

---

## 8. 判断の型

| 状況 | 判断 |
| --- | --- |
| 値の範囲が要る | `int` に頼らず `<stdint.h>` の固定幅（`int32_t` など）か `<limits.h>` の定数 |
| 個数・大きさ・添字 | `size_t`（表示は `%zu`） |
| バイト列 | `unsigned char`（素の `char` ではない） |
| 小数を比べる | `==` を使わず、許容誤差か相対誤差。NaN は `isnan` |
| 0 以外を真とする型が要る | `bool`（C23 はキーワード、C17 は `<stdbool.h>`） |
| 名前付きの整数定数 | `enum`、C23 なら `constexpr`。`#define` は括弧に注意 |

## 9. 落としやすい点

1. **符号付きのオーバーフローは未定義**。符号なしは巻き戻る（定義済み）。
2. **`long` の大きさは処理系しだい**。LP64 では 64 ビット。64 ビットが要るなら `int64_t`。
3. **素の `char` の符号は処理系定義**。`char` を数値の計算やバイト列に使わない。
4. **`2147483648` は `long`**、`0x80000000` は `unsigned int`。リテラルの型で式の型が変わる。
5. **`0.1 + 0.2 != 0.3`**。浮動小数点の `==`・`!=` は危ない。
6. **先頭が 0 の整数リテラルは8進数**。
7. **`'a'` は `int`**（C）。`sizeof 'a'` は 4。
8. **`float` や `double` から整数への変換は切り捨て**で、範囲外は未定義。
9. **`unsigned x = -1;` は通る**。`UINT_MAX` になる。
10. **`sizeof` の結果は `size_t`**（符号なし）。`%d` ではなく `%zu`。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 整数型の最小範囲（`int` 16 ビット以上など）と `<limits.h>` | C17 5.2.4.2.1／C23 5.2.5.3.2。実行：1節の例（LP64 での値） |
| `sizeof(char)` は 1、`CHAR_BIT` は 8 以上 | C17 6.5.3.4／5.2.4.2.1。実行：1節の例 |
| 2の補数は C23 で義務、C17 までは3方式 | N3220 6.2.6.2。C17 6.2.6.2 |
| 符号なしは 2^N を法とする。負数→符号なしは 2^N を足した値 | C17 6.2.5 p9・6.3.1.3 p2。実行：2節の例 |
| 範囲外の符号付きへの変換は処理系定義（またはシグナル） | C17 6.3.1.3 p3。実行：2節の例（gcc・clang は -1294967296） |
| 符号付きのオーバーフローは未定義 | C17 6.5 p5。J.2（未定義動作の一覧）。12 章の実行（UBSan） |
| 素の `char` の符号は処理系定義 | C17 6.2.5 p15・J.3.4。実行：3節の例（`CHAR_MIN` が負） |
| `'a'` の型は `int`（C）。`u8'a'` は C23 | C17 6.4.4.4 p10。N3220 6.4.4.5。実行：3節の例 |
| 整数リテラルの型の決め方（10進と16進の違い） | C17 6.4.4.1 の表／C23 6.4.4.2。実行：4節の `_Generic` |
| 2進リテラル・桁区切り `'` は C23 | N3220 6.4.4.2・6.4.4.3。実行：`-std=c23`（gcc の `-pedantic` は C17 で警告） |
| `0.1 + 0.2 != 0.3`、`float` の 2^24 超、NaN と無限大 | IEEE 754。C17 Annex F。実行：5節の例 |
| gcc は `__STDC_IEC_559__` を定義、clang は既定で定義しない。C23 は `__STDC_IEC_60559_BFP__`（旧名は obsolescent） | 実行：`gcc／clang -dM -E`（手元）。N3220 6.10.10.2 |
| 浮動小数点→整数は0方向への切り捨て、範囲外は未定義 | C17 6.3.1.4。実行：5節の例（範囲内） |
| `_Bool` は 0 以外で 1。C23 で `bool` がキーワード | C17 6.3.1.2。N3220 6.4.1・6.3.1.2。実行：6節の例 |
| `const` は定数式ではない。C23 `constexpr` | C17 6.6。N3220 6.7.2（`constexpr`）。実行：7節の例 |
| `typeof` と `auto`（型推論）は C23 で標準 | N3220 6.7.3.6・6.7.10。実行：7節の例 |
| `<inttypes.h>` の `PRId32` などの書式マクロ | C17／C23 7.8。実行：1節の例 |
