---
title: 配列と文字列（添字・配列の減衰・多次元・VLA・'\0'・string.h）
order: 6
field: 配列と文字列
desc: 配列の宣言と初期化、範囲外アクセス、配列がポインタに変わる場面（減衰）、多次元配列と可変長配列、文字列と終端の '\0'、string.h の関数と strncpy の落とし穴、strtol による数値化、C23 の空の初期化子と strdup
---

# 配列と文字列（添字・配列の減衰・多次元・VLA・'\0'・string.h）

この章が終わると、次のことができる。

- 配列の宣言・初期化を書き、**範囲外アクセスが未定義**であることを踏まえて添字を扱える。
- **配列がポインタに変わる場面（減衰）と、変わらない場面**（`sizeof`・`&`）を言い分けられる。
- 文字列が「**`'\0'` で終わる `char` の並び**」であることから、必要な大きさと、コピーの落とし穴（`strcpy`・`strncpy`）を説明できる。
- `char s[] = "…"` と `char *p = "…"` の違いを言える。
- `strtol` で、エラーを検出しながら文字列を数値にできる。
- 多次元配列・可変長配列（VLA）・C23 の `{}` 初期化子・`strdup` を区別できる。

教材全体での比重は **9%**（教材独自の配分）。例は gcc 15.3.0 と clang 21.1.8、`-std=c17 -Wall -Wextra -pedantic`（C23 の例は `-std=c23`）、メモリに触れる例は `-fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。箇条番号は「C17（N2310）／C23（N3220）」の順。

---

## 1. 配列の宣言と初期化

```c
#include <stdio.h>

int main(void)
{
    int a[5] = {1, 2};
    int b[] = {10, 20, 30};
    int c[5] = {0};
    int d[6] = {[2] = 7, [4] = 9};
    printf("%d %d %d %d %d\n", a[0], a[1], a[2], a[3], a[4]);
    printf("%zu %zu\n", sizeof b, sizeof b / sizeof b[0]);
    printf("%d %d\n", c[4], d[3]);
    printf("%d %d %d\n", d[2], d[4], d[5]);
}
```

```text
1 2 0 0 0
12 3
0 0
7 9 0
```

- **一部だけ初期化すると、残りは 0**（`a`）。**すべて 0 にする**には `{0}` と書けばよい。初期化子が無いローカルの配列は**不定の値**（静的記憶域期間のものは 0）。
- 要素数を省くと初期化子の数で決まる（`b` は 3 要素）。**`sizeof b / sizeof b[0]` が要素数**（配列そのもので使う場合に限る。2-1・5 章）。
- **指示付き初期化子 `[2] = 7`**（C99）で、特定の要素を初期化できる。
- **C23 では空の波括弧 `{}` も初期化子として使える**（全要素が 0）。C17 では `-pedantic` の警告になる。

```c std=c23
#include <stdio.h>

int main(void)
{
    int a[4] = {};
    printf("%d %d\n", a[0], a[3]);
}
```

```text
0 0
```

- **配列どうしの代入は書けない**（`a = b;` は誤り）。コピーは `memcpy` か要素ごと。
- **配列を `==` で比べても中身は比べない**（アドレスの比較になる）。中身は `memcmp`、文字列なら `strcmp`。

### 1-1. 範囲外アクセス

添字は **0 から n − 1**。範囲外の読み書きは**未定義動作**で、エラーにならずに他の変数を壊したり、たまたま動いたりする。コンパイラは配列の範囲を検査しない。

```c san diffcc
#include <stdio.h>

int main(int argc, char *argv[])
{
    (void)argv;
    int a[3] = {1, 2, 3};
    int i = argc + 2;
    printf("%d\n", a[i]);
    return 0;
}
```

```text
[gcc 15.3.0]
main.c:8:21: runtime error: index 3 out of bounds for type 'int [3]'
main.c:8:5: runtime error: load of address 0x… with insufficient space for an object of type 'int'
ERROR: AddressSanitizer: stack-buffer-overflow
[clang 21.1.8]
main.c:8:20: runtime error: index 3 out of bounds for type 'int[3]'
ERROR: AddressSanitizer: stack-buffer-overflow
```

- AddressSanitizer（`-fsanitize=address`）が、**実行時に**範囲外を検出して報告する。**この検出は、実行がその文に到達したときだけ**で、実行しなかった経路の誤りは見つからない。AddressSanitizer が無ければ、`a[3]` の読み出しは何事も無く別の値を返しうる。**出た値を事実として扱えない**。
- 範囲外の**アドレスを作るだけ**（読み書きしない）なら、配列の**1つ後ろ（`a + n`）まで**許される（C17 6.5.6 p8）。それより先は、作るだけでも未定義。

---

## 2. 配列とポインタ

### 2-1. 配列の減衰

**配列型の式は、次の3つの場合を除いて、先頭要素へのポインタに変換される**（C17 6.3.2.1 p3／C23 6.3.2.1 p3）。

1. `sizeof` のオペランド（C23 では `typeof` のオペランドも）。
2. 単項 `&` のオペランド。
3. 配列を初期化する文字列リテラル。

```c
#include <stdio.h>

int main(void)
{
    int a[10] = {0};
    int *p = a;
    printf("%zu %zu\n", sizeof a, sizeof p);
    printf("%zu\n", sizeof &a);
    printf("%td %td\n", (char *)(a + 1) - (char *)a, (char *)(&a + 1) - (char *)a);
    int *q = &a[3];
    printf("%d\n", q == a + 3);
    a[3] = 5;
    printf("%d %d\n", a[3], 3[a]);
}
```

```text
40 8
8
4 40
1
5 5
```

- `a` は `int[10]`（`sizeof a` は 40）、`p` は `int *`（8）。`&a` は**配列全体へのポインタ**（型は `int (*)[10]`）で、`&a + 1` は 40 バイト進み、`a + 1` は 4 バイト進む。
- **`a[i]` は `*(a + i)` と定義されている**（C17 6.5.2.1 p2）ので、`i[a]` も同じ。意味のある書き方ではない。
- 関数の引数に書いた配列型は、**はじめからポインタ**（5 章）。`sizeof` は使えない。

### 2-2. 添字とポインタ算術（7 章へ続く）

`p + i` は「`i` 個先の要素」（バイトではなく**要素単位**）。`p[i]` は `*(p + i)`。`p - q`（同じ配列の要素へのポインタどうし）は要素の個数の差で、型は `ptrdiff_t`。

---

## 3. 多次元配列と可変長配列

```c
#include <stdio.h>

static int total(int m[][3], int rows)
{
    int s = 0;
    for (int i = 0; i < rows; i++)
        for (int j = 0; j < 3; j++)
            s += m[i][j];
    return s;
}

int main(void)
{
    int m[2][3] = {{1, 2, 3}, {4, 5, 6}};
    printf("%zu %zu %zu\n", sizeof m, sizeof m[0], sizeof m[0][0]);
    printf("%d\n", total(m, 2));
    int *flat = &m[0][0];
    printf("%d %d\n", flat[3], *(*(m + 1) + 1));
}
```

```text
24 12 4
21
4 5
```

- 多次元配列は**配列の配列**で、メモリ上は**行を並べた1本**（行優先）。`m[1][0]` は `m[0][2]` の次の要素。
- 関数の引数にするときは、**最初の次元以外の大きさが要る**（`int m[][3]`。実体は `int (*m)[3]`）。
- **可変長配列（VLA、C99）**: 大きさに実行時の値を使える。`sizeof` も実行時に評価される。**C11 では処理系が対応しないことを許した**（`__STDC_NO_VLA__`）。

```c
#include <stdio.h>

int main(int argc, char *argv[])
{
    (void)argv;
    int n = argc + 3;
    int v[n];
    for (int i = 0; i < n; i++)
        v[i] = i * i;
    printf("%zu %d\n", sizeof v, v[n - 1]);
}
```

```text
16 9
```

- VLA は**自動記憶域**（スタック）に取られる。**大きすぎる値や、不正な（0 以下の）大きさを渡すと未定義**で、スタックを使い切ることがある。**サイズが外部の入力で決まる配列には使わない**。
- VLA は初期化子を持てない（C17）。**C23 では空の初期化子 `{}` だけが許される**（N3220 6.7.11。`int v[n] = {};`。gcc・clang とも `-std=c23` で通った）。`malloc`（8 章）が使えることが多い。

---

## 4. 文字列

C に文字列型は無い。**文字列は、`'\0'`（値 0 の文字）で終わる `char` の並び**（C17 7.1.1）。長さ n の文字列には **n + 1 バイト**が要る。

```c
#include <stdio.h>
#include <string.h>

int main(void)
{
    char s[] = "abc";
    char *p = "abc";
    char t[8] = "abc";
    printf("%zu %zu\n", sizeof s, strlen(s));
    printf("%zu %zu\n", sizeof p, strlen(p));
    printf("%zu %zu %d %d\n", sizeof t, strlen(t), t[3], t[7]);
    printf("%zu\n", sizeof "abc");
    s[0] = 'X';
    printf("%s\n", s);
}
```

```text
4 3
8 3
8 3 0 0
4
Xbc
```

- `"abc"` は**型 `char[4]`**（`'a' 'b' 'c' '\0'`）。`sizeof "abc"` は 4、`strlen` は 3。**`strlen` は `'\0'` を数えない**。
- **`char s[] = "abc"`** は、**配列を作って文字列をコピー**する。`s[0] = 'X'` で書き換えられる。
- **`char *p = "abc"`** は、**文字列リテラルへのポインタ**。**リテラルを書き換えようとすると未定義**（C17 6.4.5 p7）。多くの処理系は読み取り専用領域に置くので落ちる。**`const char *p = "abc";` と書く**（C++ ではそう書かなければならない）。
- `char t[8] = "abc"` の残りは 0 で埋まる（`t[3]`・`t[7]` が 0）。
- **同じ内容のリテラルが同じ場所に置かれるかは未規定**（C17 6.4.5 p7）。文字列を `==` で比較しない。

```c diag only=gcc
int main(void)
{
    char s[3] = "abc";
    return s[0];
}
```

```text
main.c:3:17: warning: initializer-string for array of 'char' truncates NUL terminator but destination lacks 'nonstring' attribute (4 chars into 3 available) [-Wunterminated-string-initialization]
```

- 添字つきの大きさにぴったりの `char s[3] = "abc"` は、**C では許される**（終端の `'\0'` が入らない）が、文字列として使うと未定義。gcc 15 は `-Wextra` の `-Wunterminated-string-initialization` で警告する。

### 4-1. string.h の主な関数

| 関数 | 働き | 注意 |
| --- | --- | --- |
| `strlen(s)` | 長さ（`'\0'` を除く） | `'\0'` を探して走査する。ループ条件で毎回呼ぶと O(n²) |
| `strcpy(d, s)` | `s` を `d` へコピー（`'\0'` まで） | **`d` の大きさを確認しない**。バッファオーバーフローの元 |
| `strncpy(d, s, n)` | 最大 n バイトコピー、**足りなければ 0 で n まで埋める** | **`s` が n 以上だと `'\0'` を付けない** |
| `strcat(d, s)` | `d` の末尾に連結 | `d` に余裕が要る |
| `strcmp(a, b)` | 辞書順に比較 | **負・0・正**を返す（値の大きさは規定なし）。`== 0` で等しい |
| `strchr`・`strstr` | 文字・部分文字列を探す | 見つからないと `NULL` |
| `memcpy(d, s, n)` | n バイトコピー | **領域が重なると未定義**。重なるなら `memmove` |
| `memset(p, c, n)` | n バイトを `c` で埋める | `c` は `unsigned char` に変換される |
| `memcmp(a, b, n)` | n バイト比較 | 構造体の比較に使うとパディングが問題（9 章） |
| `snprintf(d, n, …)` | 書式つきで最大 n − 1 文字＋`'\0'` | **戻り値は «収まれば書いたはずの長さ»**（切り捨てを検出できる） |

**`strncpy` は «安全な strcpy» ではない**。名前に反して、終端を保証しない。

```c warn
#include <stdio.h>
#include <string.h>

int main(void)
{
    char d[4];
    memset(d, 'x', sizeof d);
    strncpy(d, "abcdef", sizeof d);
    printf("%d %d %d %d\n", d[0], d[1], d[2], d[3]);
    char e[8];
    memset(e, 'x', sizeof e);
    strncpy(e, "ab", sizeof e);
    printf("%d %d %d %d\n", e[1], e[2], e[3], e[7]);
    char f[4];
    int n = snprintf(f, sizeof f, "%s", "abcdef");
    printf("%s %d\n", f, n);
}
```

```text
97 98 99 100
98 0 0 0
abc 6
```

- gcc 15.3.0 は、この例に `-Wstringop-truncation`（`strncpy` が終端を付けずに切り詰める）と `-Wformat-truncation`（`snprintf` が切り捨てる）の警告を出す（下の `warn` は、それを承知で動かしたもの）。
- `d` は 4 バイトに `abcd` が詰まり、**終端の 0 が無い**（4 つめが 100）。`%s` で表示すると、後ろを読んで**未定義**になる。`e` は `'\0'` で埋められた（`e[7]` も 0）。
- 安全に切り詰めるなら **`snprintf`**。戻り値（上の例は 6）が `sizeof f` 以上なら切り捨てられた。
- **`strcpy` のオーバーフローは未定義**。AddressSanitizer が検出できる（コンパイル時に長さが分かると、gcc が警告することもある）。

```c san warn
#include <stdio.h>
#include <string.h>

int main(int argc, char *argv[])
{
    (void)argv;
    char buf[4];
    const char *src = argc > 0 ? "overflow" : "";
    strcpy(buf, src);
    printf("%s\n", buf);
    return 0;
}
```

```text
ERROR: AddressSanitizer: stack-buffer-overflow
```

- `strlcpy`・`strlcat` は規格にも C23 にも**入っていない**（BSD 系や新しい glibc にはある〔補足〕）。標準で書くなら `snprintf` か、長さを自分で検査して `memcpy`。

### 4-2. 比較と等しさ

```c
#include <stdio.h>
#include <string.h>

static int same_pointer(const char *a, const char *b)
{
    return a == b;
}

int main(void)
{
    char a[] = "hello";
    char b[] = "hello";
    printf("%d %d\n", same_pointer(a, b), strcmp(a, b) == 0);
    printf("%d %d\n", strcmp("a", "b") < 0, strcmp("b", "a") > 0);
}
```

```text
0 1
1 1
```

- 文字列の等しさは **`strcmp(a, b) == 0`**。`a == b` は「同じ場所か」の比較。

### 4-3. 文字列を数値にする

`atoi`・`atof` は**エラーを知らせない**（`"abc"` も 0 を返す）。**`strtol`・`strtod`** は変換が止まった位置とエラーを教える。

```c
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static void try(const char *s)
{
    char *end;
    errno = 0;
    long v = strtol(s, &end, 10);
    if (end == s)
        printf("[%s] 数字が無い\n", s);
    else if (errno == ERANGE)
        printf("[%s] 範囲外\n", s);
    else if (*end != '\0')
        printf("[%s] %ld 余り [%s]\n", s, v, end);
    else
        printf("[%s] %ld\n", s, v);
}

int main(void)
{
    try("123");
    try("12abc");
    try("abc");
    try("99999999999999999999");
    printf("%d\n", atoi("abc"));
}
```

```text
[123] 123
[12abc] 12 余り [abc]
[abc] 数字が無い
[99999999999999999999] 範囲外
0
```

- 判断は3つ。**数字が1つも無い（`end == s`）、範囲外（`errno == ERANGE`）、文字列の途中で止まった（`*end != '\0'`）**。`errno` は呼ぶ前に 0 にしておく。

---

## 5. C23 の `strdup`

文字列を `malloc` で複製する `strdup`・`strndup` は、**C23 で標準になった**（N3220 7.26.2.6・7.26.2.7）。C17 では標準ではない（POSIX にはある）。**戻り値は `free` する**（8 章）。

```c std=c23
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void)
{
    char *p = strdup("copy");
    if (p == NULL)
        return 1;
    printf("%s\n", p);
    free(p);
}
```

```text
copy
```

---

## 6. 判断の型

| 状況 | 判断 |
| --- | --- |
| 文字列に要るバイト数 | **長さ + 1**（`'\0'` の分） |
| 配列の要素数 | `sizeof a / sizeof a[0]`（配列そのものにだけ使える） |
| 関数に配列を渡す | ポインタと要素数。引数では `sizeof` を使えない |
| 文字列を書き換える | `char s[] = "…"` にする。リテラルは `const char *` |
| 文字列をコピー・連結する | 大きさを確かめる。切り詰めは `snprintf`。`strcpy` は元が必ず収まると分かるときだけ |
| 文字列を比べる | `strcmp(a, b) == 0` |
| 文字列を数にする | `strtol`／`strtod`（`end` と `errno` を見る）。`atoi` は使わない |
| 配列の大きさが外部の入力で決まる | VLA にしない。検査して `malloc` |

## 7. 落としやすい点

1. **文字列は `n + 1` バイト**。`char s[3] = "abc"` は終端が入らない。
2. **`strncpy` は終端を保証しない**。足りなければ `'\0'` が付かない。
3. **`strcpy`・`strcat`・`gets`（廃止）** は大きさを検査しない。`gets` は C11 で削除された。
4. **配列の添字は 0 から n − 1**。`i <= n` は1つ多い。範囲外は未定義。
5. **関数の引数の `sizeof` は配列の大きさにならない**（5 章）。
6. **`char *p = "…"` のリテラルは書き換えられない**。
7. **文字列の `==` はアドレスの比較**。
8. **`sizeof a / sizeof a[0]`** は、ポインタに対して使うと誤った値になる（`sizeof p` は 8）。
9. **`'0'` は 48（ASCII）、`'\0'` は 0、`NULL` はポインタ**。別物。
10. **`atoi` は失敗を知らせない**。`strtol` を使う。
11. `memcpy` で**領域が重なる**と未定義。`memmove`。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 一部だけ初期化すると残りは 0。指示付き初期化子は C99 | C17 6.7.9 p10・p19・p21。実行：1節の例 |
| `{}` による初期化は C23 | N3220 6.7.11。実行：`-std=c23` の例 |
| 配列の範囲外アクセスは未定義。1つ後ろまでのポインタは作れる | C17 6.5.6 p8・p9・J.2。実行：1-1 の AddressSanitizer の報告 |
| 配列は `sizeof`・`&`・文字列リテラルの初期化以外でポインタに減衰する | C17 6.3.2.1 p3／N3220 6.3.2.1 p3。実行：2-1 の例（40・8・40・4） |
| `a[i]` は `*(a + i)` | C17 6.5.2.1 p2。実行：2-1 の例（`3[a]`） |
| 多次元配列は配列の配列で行優先。VLA は C99、C11 で任意 | C17 6.7.6.2・6.10.8.3（`__STDC_NO_VLA__`）。実行：3節の例 |
| 文字列は `'\0'` で終わる `char` の並び | C17 7.1.1。実行：4節の例（`sizeof` 4、`strlen` 3） |
| 文字列リテラルの書き換えは未定義、同じ内容のリテラルが別かは未規定 | C17 6.4.5 p7。J.2 |
| `strncpy` は終端を保証せず、足りなければ 0 で埋める | C17 7.24.2.4／C23 7.26.2.5。実行：4-1 の例 |
| `snprintf` の戻り値は書きたかった長さ | C17 7.21.6.5／C23 7.23.6.5。実行：4-1 の例（6） |
| `strcpy` の範囲外書き込み | C17 7.24.2.3。実行：4-1 の AddressSanitizer（stack-buffer-overflow） |
| `strtol` の `end`・`errno` による検出 | C17 7.22.1.4／C23 7.24.1.7。実行：4-3 の例 |
| `strdup`・`strndup` は C23 | N3220 7.26.2.6・7.26.2.7。実行：`-std=c23` の例 |
| `strlcpy` は規格に無い | N3220 の `<string.h>` の一覧（7.26）に無い（全文検索） |
| `gets` は C11 で削除 | N2310 の `<stdio.h>` に `gets` の項が無い（`gets_s` のみ、Annex K）。全文検索で確認 |
