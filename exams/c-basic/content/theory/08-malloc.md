---
title: 動的メモリ（malloc 系・寿命・realloc・よくある誤り）
order: 8
field: 動的メモリ
desc: malloc・calloc・realloc・free の使い方と戻り値の検査、sizeof *p の書き方、乗算のオーバーフロー、realloc の安全な書き方、メモリリーク・二重解放・解放後の使用・ヒープの範囲外の検出（サニタイザ）、所有権の考え方
---

# 動的メモリ（malloc 系・寿命・realloc・よくある誤り）

この章が終わると、次のことができる。

- `malloc`・`calloc`・`realloc`・`free` を使い、**失敗（`NULL`）を検査**して確保と解放を対にできる。
- **`p = malloc(n * sizeof *p)`** の書き方と、**要素数 × 大きさのオーバーフロー**の対策を言える。
- **`realloc` の戻り値を元のポインタに直接代入してはいけない**理由を説明し、安全な伸長の書き方ができる。
- **メモリリーク・二重解放・解放後の使用・範囲外**の4つの誤りを見分け、AddressSanitizer／LeakSanitizer の報告を読める。
- 「確保したものは誰が解放するか」（所有権）を関数の設計で決められる。

教材全体での比重は **8%**（教材独自の配分）。例は gcc 15.3.0 と clang 21.1.8、`-std=c17 -Wall -Wextra -pedantic`、すべてのメモリの例は `-fsanitize=address,undefined`（LeakSanitizer を含む）でも動かした。x86-64 Linux（glibc）。**`malloc` の振る舞いの一部は処理系定義で、ここに書く値は glibc でのもの**。箇条番号は「C17（N2310）／C23（N3220）」の順。

---

## 1. 確保と解放

`<stdlib.h>` の4つの関数が、**プログラムの終了か `free` まで生きるメモリ**（割り当て済み記憶域期間）を扱う。

| 関数 | 働き | 戻り値 |
| --- | --- | --- |
| `void *malloc(size_t size)` | `size` バイトを確保。**中身は不定** | 先頭のアドレス。**失敗は `NULL`** |
| `void *calloc(size_t n, size_t size)` | `n × size` バイトを確保し、**全ビットを 0** にする | 同上。**`n * size` のオーバーフローを検出して `NULL`** |
| `void *realloc(void *p, size_t size)` | 確保済みの大きさを変える。**場所が変わりうる** | 新しいアドレス。**失敗は `NULL`（元の領域は残る）** |
| `void free(void *p)` | 解放する。**`NULL` なら何もしない** | なし |

```c
#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    size_t n = 5;
    int *a = calloc(n, sizeof *a);
    if (a == NULL) {
        fputs("メモリ不足\n", stderr);
        return 1;
    }
    for (size_t i = 0; i < n; i++)
        a[i] = (int)(i * i);
    printf("%d %d %d\n", a[0], a[2], a[4]);
    free(a);
    a = NULL;
    free(a);
    return 0;
}
```

```text
0 4 16
```

- **`p = malloc(n * sizeof *p)`** と書く。`sizeof *p` は「`p` の指す型の大きさ」で、**ポインタの型を変えても `malloc` の式を直さずに済む**（`sizeof(int)` と書くと食い違いが起きる）。戻り値を**キャストしない**（C では `void *` が暗黙に変換される。キャストは `#include <stdlib.h>` の書き忘れを隠す）。
- **戻り値は必ず `NULL` と比べる**。確保に失敗したときに使うと空ポインタの間接参照になる（7 章）。
- **解放したら、そのポインタに `NULL` を入れる**（`a = NULL;`）と、二重の `free` が無害になり（`free(NULL)` は何もしない）、解放後の使用は確実に落ちて気づける。
- **確保した領域の中身は不定**（`malloc`）。`calloc` は 0 で初期化するが、**浮動小数点やポインタの「0」がビット 0 とは限らない**規格上の余地がある〔補足〕（x86-64 では一致する）。
- 確保した領域は**どんな型の変数にも使える**境界に整列している（C17 7.22.3 p1）。**特別な整列が要る場合は `aligned_alloc`**（C11）。

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    volatile size_t zero = 0;
    void *p = malloc(zero);
    printf("%d\n", p != NULL);
    free(p);
    volatile size_t n = SIZE_MAX / 2 + 1;
    printf("%zu\n", n * sizeof(int));
    int *q = calloc(n, sizeof(int));
    printf("%d\n", q == NULL);
    volatile size_t huge = SIZE_MAX;
    char *r = malloc(huge);
    printf("%d\n", r == NULL);
}
```

```text
1
0
1
1
```

- **`malloc(0)` の結果は処理系定義**（`NULL` でもよいし、`free` できる別のポインタでもよい。C17 7.22.3 p1）。glibc は非 `NULL` を返した。**どちらでも動くコードにする**。
- **乗算のオーバーフロー**: `n * sizeof(int)` は符号なしの巻き戻りで、上は 0 になった。`malloc(n * sizeof(int))` は 0 バイトを要求して**成功し、小さい領域に大量に書き込む**ことになる。**`calloc(n, size)` は積のオーバーフローを検出して `NULL` を返す**。`malloc` で書くなら `n > SIZE_MAX / sizeof *p` を先に調べる（C23 は `ckd_mul`。3 章）。
- 巨大な要求は `NULL` を返す。**メモリ不足は実際に起きうる**ので、検査と後始末を書く。Linux はオーバーコミットで、確保は成功して使ったときに強制終了する場合もある〔補足〕。

---

## 2. realloc の安全な書き方

`realloc(p, newsize)` は、**同じ場所を伸ばせなければ別の場所に確保して内容をコピーし、元を解放する**。成功時の戻り値は元と**同じとは限らない**。**失敗すると `NULL` を返し、元の領域は解放されずそのまま残る**。

```c warn
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void)
{
    char *p = malloc(8);
    if (p == NULL)
        return 1;
    strcpy(p, "abc");
    volatile size_t huge = (size_t)-1;
    char *bad = realloc(p, huge);
    printf("%d %s\n", bad == NULL, p);
    char *tmp = realloc(p, 100);
    if (tmp == NULL) {
        free(p);
        return 1;
    }
    p = tmp;
    printf("%s\n", p);
    free(p);
}
```

```text
1 abc
abc
```

- **`p = realloc(p, n);` と直接書いてはいけない**。失敗すると `p` が `NULL` で上書きされ、**元の領域を指すものが無くなってリークする**。**一時変数で受けて、検査してから代入する**。
- **成功したら、元のポインタ（と、そこから作った他のポインタ）は使えない**（ぶら下がる）。要素へのポインタを別に持っているなら、`realloc` のあとで取り直す。
- `realloc(NULL, n)` は `malloc(n)` と同じ。`realloc(p, 0)` の結果は、C17 では処理系定義、**C23 では未定義動作**（N3220 7.24.3.7）。**0 で縮めて解放する用途には `free` を使う**。

### 2-1. 伸びる配列

要素を1つ足すたびに `realloc` すると遅い。**容量を倍々に増やす**。

```c
#include <stdio.h>
#include <stdlib.h>

struct vec {
    int *data;
    size_t len, cap;
};

static int push(struct vec *v, int x)
{
    if (v->len == v->cap) {
        size_t ncap = v->cap ? v->cap * 2 : 2;
        int *tmp = realloc(v->data, ncap * sizeof *tmp);
        if (tmp == NULL)
            return -1;
        v->data = tmp;
        v->cap = ncap;
    }
    v->data[v->len++] = x;
    return 0;
}

int main(void)
{
    struct vec v = {0};
    for (int i = 0; i < 10; i++)
        if (push(&v, i * 10) != 0)
            return 1;
    printf("%zu %zu %d\n", v.len, v.cap, v.data[9]);
    free(v.data);
}
```

```text
10 16 90
```

- 失敗しても `v` は壊れず、**呼び出し側が判断できる**（戻り値 -1）。構造体は 9 章。

---

## 3. よくある誤りと、サニタイザの報告

動的メモリの誤りは、**起きてもその場では分からず、あとで別の場所が壊れて気づく**。`-fsanitize=address`（AddressSanitizer）が実行時に確保・解放を追跡して報告する。**ここに載せる報告は、この処理系・この実行での検出結果で、未定義動作の「結果」ではない**。規格は、これらの誤りのあとの動作を何も定めない。

### 3-1. 解放後の使用（use after free）

解放したポインタを読むだけの単純な例は、gcc が**コンパイル時にも** `-Wuse-after-free`（`-Wall`）で警告する。下の例は、それを承知で動かした（`warn`）。

```c san warn
#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    int *p = malloc(sizeof *p);
    if (p == NULL)
        return 1;
    *p = 7;
    free(p);
    printf("%d\n", *p);
    return 0;
}
```

```text
ERROR: AddressSanitizer: heap-use-after-free
```

### 3-2. 二重解放（double free）と不正な解放

```c san warn
#include <stdlib.h>

int main(void)
{
    int *p = malloc(sizeof *p);
    if (p == NULL)
        return 1;
    free(p);
    free(p);
    return 0;
}
```

```text
ERROR: AddressSanitizer: attempting double-free
```

- **`malloc` が返したものと別のポインタを `free` する**のも未定義（配列の途中・ローカル変数・文字列リテラルなど）。`free(&x)`・`free(p + 1)` はその例。gcc は `-Wfree-nonheap-object` でも警告し、下の例はそれを承知で動かした。

```c san warn
#include <stdlib.h>

int main(void)
{
    int x = 0;
    free(&x);
    return 0;
}
```

```text
ERROR: AddressSanitizer: attempting free
```

### 3-3. ヒープの範囲外（heap buffer overflow）

```c san
#include <stdlib.h>

int main(void)
{
    int *a = malloc(3 * sizeof *a);
    if (a == NULL)
        return 1;
    for (int i = 0; i <= 3; i++)
        a[i] = i;
    free(a);
    return 0;
}
```

```text
ERROR: AddressSanitizer: heap-buffer-overflow
```

- `i <= 3` は off-by-one（6 章）。**確保した 3 要素の外の 4 つ目に書き込む**。

### 3-4. メモリリーク

`free` しないで指すものを失うと、**プログラムの終了まで解放できない**。短いプログラムでは見えないが、**長く動くものでは増え続けて枯渇する**。

```c san
#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    char *p = malloc(100);
    if (p == NULL)
        return 1;
    p = NULL;
    return 0;
}
```

```text
ERROR: LeakSanitizer: detected memory leaks
```

- LeakSanitizer（ASan に含まれる）は、**終了時に、どこからも指されていない確保済みメモリ**を報告する。リーク自体は出力に現れない誤りで、検出ツールで見つける。LeakSanitizer を付けて動かすとリークがあれば終了コードが 0 でなくなり、パイプやファイルへの出力は書き出されずに終わることがある（この環境で確認。出力の欠落は未定義動作の結果ではなく、サニタイザの終了の仕方による）。
- 関数内で確保して失敗パスで `return` すると、よくリークする。**後始末を1か所にまとめる**（4 章の `goto` の書き方）。

---

## 4. 所有権の決め方

C には、メモリの持ち主を示す仕組みが無い。**規約で決める**。

- **確保した側が解放する**のを原則にする。関数が確保したものを返すなら、**ドキュメントに「呼び出し側が `free` する」と書く**（`strdup` もそう）。
- **確保と解放の関数を対にする**（`foo_create`／`foo_destroy`）。解放側で内部のメンバーも `free` する。
- **同じメモリを2か所が持たない**。別のポインタに渡したら、元の変数は使わない（`NULL` にする）。
- **失敗したときの後始末**も同じ規則で書く。確保したものを、上と逆の順に解放する。
- 引数のポインタを関数が `free` する（所有権を渡す）設計は、紛らわしいので避ける。

---

## 5. 判断の型

| 状況 | 判断 |
| --- | --- |
| 配列を `n` 個確保する | `p = malloc(n * sizeof *p)` か `calloc(n, sizeof *p)`。`NULL` を検査する |
| 要素数が外部の入力で決まる | 乗算のオーバーフローを調べる。`calloc` か `ckd_mul` |
| 確保済みの領域を伸ばす | 一時変数で `realloc` を受け、検査してから代入 |
| 解放した | ポインタを `NULL` にする。二度と使わない |
| 関数が確保して返す | 誰が `free` するかを関数の説明に書く |
| 疑わしい挙動（壊れる・落ちる） | `-fsanitize=address,undefined` を付けて動かす |
| 長く動くプログラム | リークを検査する（LeakSanitizer）。確保と解放を対にする |

## 6. 落としやすい点

1. **`NULL` を検査しない**。確保失敗の使用は空ポインタの参照。
2. **`p = realloc(p, n)`** は、失敗時に元の領域をリークする。
3. **`realloc` のあと、元のポインタは使えない**。
4. **`n * sizeof(int)` のオーバーフロー**で、小さい領域を確保して大量に書く。
5. **`malloc(0)` の結果は処理系定義**。`NULL` を失敗と取り違えない。
6. **二重 `free`・`malloc` していないポインタの `free`** は未定義。
7. **解放後の使用**は、すぐには壊れないことがある。`NULL` を入れて気づく。
8. **`malloc` したメモリの中身は不定**。`calloc` か、自分で初期化する。
9. **確保した大きさを超えた書き込み**（`i <= n`、`strcpy` の長さ不足）。
10. **リークは出力に現れない**。ツールで検出する。
11. **`sizeof(p)` はポインタの大きさ**で、確保した大きさではない。大きさは自分で持つ。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `malloc`・`calloc`・`realloc`・`free` の働きと失敗時の戻り値 | C17 7.22.3.4・7.22.3.2・7.22.3.5・7.22.3.3／N3220 7.24.3.6・7.24.3.2・7.24.3.7・7.24.3.3。実行：1節の例 |
| `free(NULL)` は何もしない | C17 7.22.3.3 p2。実行：1節の例（二度目の `free(a)` が無害） |
| `malloc(0)` は処理系定義。glibc は非 `NULL` | C17 7.22.3 p1。実行：1節の2つ目の例（非 `NULL`） |
| 符号なしの積のオーバーフローは巻き戻り（`n * sizeof(int)` が 0）。`calloc` は検出して `NULL` | C17 6.2.5 p9・7.22.3.2。実行：1節の2つ目の例 |
| `realloc` が失敗すると元の領域は残る | C17 7.22.3.5 p4。実行：2節の例（`p` がまだ使える） |
| C23 では `realloc(p, 0)` は未定義 | N3220 7.24.3.7。（C17 では処理系定義） |
| 解放後の使用・二重解放・ヒープの範囲外は未定義。ASan の報告 | C17 7.22.3.3 p2・J.2。実行：3節の AddressSanitizer の報告（heap-use-after-free・double-free・free of non-heap・heap-buffer-overflow） |
| リークは LeakSanitizer が終了時に報告する | GCC／Clang のマニュアル（`-fsanitize=leak`）。実行：3-4 の例 |
| 動的確保した領域は基本アラインメントを満たす。特別な整列は `aligned_alloc`（C11） | C17 7.22.3 p1・7.22.3.1 |
| `strdup` は C23 で標準 | N3220 7.26.2.6（6 章） |
| `free_sized`・`free_aligned_sized` は C23 で追加 | N3220 7.24.3.4・7.24.3.5（本教材では実行していない〔補足〕） |
