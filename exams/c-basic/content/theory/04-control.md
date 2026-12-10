---
title: 制御構造（if・switch・ループ・break・goto）
order: 4
field: 制御構造
desc: 条件分岐と真偽の扱い、ぶら下がり else、switch の fallthrough、for・while・do-while、符号なしの逆順ループ、浮動小数点のループ、goto による後始末、C23 でのラベルと宣言・fallthrough 属性
---

# 制御構造（if・switch・ループ・break・goto）

この章が終わると、次のことができる。

- C には真偽専用の値が無く、**0 が偽・0 以外が真**であることを前提に条件を書ける。
- ぶら下がり else と、`switch` の **fallthrough**（`break` 忘れ）を見抜き、避けられる。
- `for`・`while`・`do-while` を使い分け、**符号なし変数の逆順ループ**や**浮動小数点のループ変数**の落とし穴を避けられる。
- `break`・`continue` の効く範囲と、`goto` を後始末に限って使う書き方を説明できる。
- C23 で変わる点（ラベルの直後の宣言、`[[fallthrough]]`）を言える。

教材全体での比重は **7%**（教材独自の配分）。例は gcc 15.3.0 と clang 21.1.8、`-std=c17 -Wall -Wextra -pedantic`（C23 の例は `-std=c23`）。箇条番号は「C17（N2310）／C23（N3220）」の順。

---

## 1. if と真偽

- 条件式は**スカラー型**（整数・浮動小数点・ポインタ）で、**0 と等しくなければ真**（C17 6.8.4.1）。ポインタは空ポインタが偽。`==` や `!=` の結果は `int` の 0 か 1。
- **`if (x = 5)` は代入**で、5 を代入して真になる（3 章。警告を無視しない）。
- 本体が複数文なら `{ }` が要る。**1文でも `{ }` を付ける**と、あとで文を足したときの事故を防げる。

### 1-1. ぶら下がり else

`else` は**直前の、まだ `else` を持たない `if`** に結びつく。インデントは意味を持たない。

```c warn
#include <stdio.h>

int main(void)
{
    int a = 0, b = 0;
    if (a)
        if (b)
            puts("a と b");
    else
        puts("else");
    puts("end");
}
```

```text
end
```

- インデントでは `else` が外側の `if (a)` のもののように見えるが、**内側の `if (b)` に結びつく**。`a` が 0 なので `else` の `puts` は実行されず、`end` だけが出力される。
- gcc・clang は `-Wdangling-else`（`-Wall` で有効）で「括弧を付けて」と警告する（gcc 15.3.0 の診断は下のとおり）。**複数の `if` を重ねるときは `{ }` で結びつきを明示する**。

```c diag only=gcc
#include <stdio.h>

void f(int a, int b)
{
    if (a)
        if (b)
            puts("a と b");
    else
        puts("else");
}
```

```text
main.c:5:8: warning: suggest explicit braces to avoid ambiguous 'else' [-Wdangling-else]
```

---

## 2. switch

```c warn
#include <stdio.h>

static void show(int x)
{
    switch (x) {
    case 1:
        printf("one ");
    case 2:
        printf("two ");
        break;
    case 3:
        printf("three ");
        break;
    default:
        printf("other ");
    }
    printf("\n");
}

int main(void)
{
    show(1);
    show(2);
    show(3);
    show(9);
}
```

```text
one two 
two 
three 
other 
```

- `switch (式)` の式は**整数型**（`double` や文字列は不可）。`case` のラベルは**整数定数式**で、重複できない。
- **`break` が無いと次の `case` に続けて実行される（fallthrough）**。`show(1)` が "one two" になる。意図したなら**コメントか属性で示す**。gcc は `-Wextra` の `-Wimplicit-fallthrough` で、意図の表示のない fallthrough を警告する。
- `default` は一致する `case` が無いときに行く。**最後に置くのが慣習だが、位置は自由**。
- `case` の並びを `case 1: case 2:` と書けば、1 でも 2 でも同じ処理になる（本体が無いので警告されない）。

```c diag only=gcc
int f(int x)
{
    int r = 0;
    switch (x) {
    case 1:
        r += 1;
    case 2:
        r += 2;
        break;
    }
    return r;
}
```

```text
main.c:6:11: warning: this statement may fall through [-Wimplicit-fallthrough=]
```

- **C23 では `[[fallthrough]];`**（属性）で fallthrough を明示できる（N3220 6.7.13.6）。次のように書き、警告は消える。**この `[[` は穴埋めカードの記法と衝突する。カードでは必ずコードフェンス内に書く**。

```c std=c23
#include <stdio.h>

int main(void)
{
    int x = 1, r = 0;
    switch (x) {
    case 1:
        r += 1;
        [[fallthrough]];
    case 2:
        r += 2;
        break;
    }
    printf("%d\n", r);
}
```

```text
3
```

- **`case` ラベルの直後の宣言**: C17 では、ラベルは**文**につかなければならず、宣言はできない。C23 ではラベルの直後に宣言を書ける（N3220 6.8.2）。

```c diag only=gcc
int f(int x)
{
    switch (x) {
    case 1:
        int y = 2;
        return y;
    }
    return 0;
}
```

```text
main.c:5:9: warning: a label can only be part of a statement and a declaration is not a statement [-Wfree-labels]
```

```c std=c23
#include <stdio.h>

int f(int x)
{
    switch (x) {
    case 1:
        int y = 2;
        return y;
    }
    return 0;
}

int main(void)
{
    printf("%d\n", f(1));
}
```

```text
2
```

- 古い規格のコードでは `case 1: ;`（空文）か `{ }` で囲む。

---

## 3. ループ

| 構文 | 条件を見る時点 | 使いどころ |
| --- | --- | --- |
| `while (条件) 文` | 先 | 回数が決まっていない |
| `do 文 while (条件);` | 後（**最低1回は実行**） | 入力の再要求など |
| `for (初期化; 条件; 更新) 文` | 先 | 回数・範囲が決まっている |

- `for` の初期化に**宣言**を書ける（**C99**）。その変数のスコープは `for` の中だけ。
- 3つの節はどれも**省略できる**。`for (;;)` は無限ループ（条件を省くと真）。
- **`break`** は一番内側の `for`・`while`・`do`・`switch` から抜ける。**`continue`** は一番内側のループの次の反復へ（`for` なら更新式から）。
- `switch` の中の `break` は `switch` を抜けるだけで、外側のループは抜けない。

```c
#include <stdio.h>

int main(void)
{
    int sum = 0;
    for (int i = 0; i < 5; i++) {
        switch (i) {
        case 2:
            continue;
        case 4:
            break;
        default:
            sum += i;
        }
        sum += 100;
    }
    printf("%d\n", sum);
}
```

```text
404
```

- `i = 2` は `continue` で `sum += 100` を飛ばし、`i = 4` の `break` は `switch` を抜けるだけなので `sum += 100` は実行される（0+100、1+100、3+100、100 で 404）。

### 3-1. 回数を数えるときの落とし穴

```c
#include <stdio.h>

int main(void)
{
    int n = 0;
    for (double x = 0.0; x < 1.0; x += 0.1)
        n++;
    printf("%d\n", n);
}
```

```text
11
```

- **浮動小数点の変数でループを回さない**。0.1 を10回足しても 1.0 に届かず（2 章）、11 回回る。`x != 1.0` を条件にすると止まらない。回数を整数で持ち、`x = i * 0.1` と計算する。
- **`for (…);` の末尾の `;` は空文の本体**。ループが何もしないで終わり、次の行は1回だけ実行される。gcc は `-Wmisleading-indentation`、clang は `-Wempty-body` で警告する（どちらも手元で確認）。

```c diag only=gcc
int f(void)
{
    int n = 0;
    for (int i = 0; i < 3; i++);
        n++;
    return n;
}
```

```text
main.c:4:5: warning: this 'for' clause does not guard... [-Wmisleading-indentation]
```

**符号なしの逆順ループ**: `size_t` は 0 より小さくならない。

```c diag only=gcc
#include <stddef.h>

int count(size_t n)
{
    int c = 0;
    for (size_t i = n - 1; i >= 0; i--)
        c++;
    return c;
}
```

```text
main.c:6:30: warning: comparison of unsigned expression in '>= 0' is always true [-Wtype-limits]
```

- 条件 `i >= 0` は常に真で、`i` は 0 の次に `SIZE_MAX` に戻る（符号なしの巻き戻りは定義済み。2 章）ので、配列を逆順に回す代わりに**範囲外を読む**。gcc は `-Wtype-limits`（`-Wextra`）で気づける。
- 安全な書き方は、**条件の中で減らす**。

```c
#include <stdio.h>

int main(void)
{
    int a[] = {10, 20, 30};
    size_t n = sizeof a / sizeof a[0];
    for (size_t i = n; i-- > 0; )
        printf("%d ", a[i]);
    printf("\n");
}
```

```text
30 20 10 
```

- `i-- > 0` は「いまの `i` が 0 より大きいか調べてから減らす」ので、`i` は n-1 から 0 までを取る。

**範囲の取り方**: 配列の添字は 0 から **n - 1**。`i <= n` は1つ多い（off-by-one。6 章）。**半開区間 `[0, n)`**（`i < n`）で書く。

---

## 4. goto

- `goto ラベル;` は同じ関数内のラベルへ飛ぶ。**ふつうは使わない**。例外が、**複数の資源の後始末を一か所に集める**書き方（Linux カーネルなどで使われる）。
- ラベルは宣言を飛び越えて入ると、初期化されない変数を使うことになる（可変長配列の宣言を飛び越えるのは禁止）。

```c
#include <stdio.h>
#include <stdlib.h>

static int work(int fail_at)
{
    int rc = -1;
    char *a = NULL, *b = NULL;

    a = malloc(16);
    if (a == NULL || fail_at == 1)
        goto out;
    b = malloc(16);
    if (b == NULL || fail_at == 2)
        goto out;
    rc = 0;
out:
    free(b);
    free(a);
    return rc;
}

int main(void)
{
    printf("%d %d %d\n", work(0), work(1), work(2));
}
```

```text
0 -1 -1
```

- 途中で失敗しても、`out:` 以降の `free` が必ず実行される。`free(NULL)` は何もしないので、**未確保のポインタを `NULL` で初期化しておく**ことが前提になる（8 章）。

---

## 5. 判断の型

| 状況 | 判断 |
| --- | --- |
| 回数が決まっている | `for`。範囲は `i < n`（半開区間） |
| 回数が決まらず、先に条件を見たい | `while` |
| 少なくとも1回は実行したい | `do … while` |
| 値で多方向に分ける | `switch`。fallthrough は意図したときだけ書き、明示する |
| 複数の `if` が重なる | `{ }` で結びつきを書く |
| 逆順に回す配列の添字が `size_t` | `for (size_t i = n; i-- > 0; )` |
| 資源を複数確保して途中で失敗しうる | 後始末をまとめた `goto` か、関数を分ける |

## 6. 落としやすい点

1. **`switch` の `break` 忘れ**で次の `case` に落ちる。意図なら明示する。
2. **ぶら下がり else** は内側の `if` に付く。インデントは無関係。
3. **`if (x = 0)`**。代入であって比較ではない。
4. **`for (…);` と `while (…);`** の末尾の `;` が空の本体になる。
5. **符号なしの `i >= 0`** は常に真。`size_t` の逆順は `i-- > 0`。
6. **浮動小数点のループ変数**は回数が1つ多い・少ない。整数で回す。
7. **`i <= n`**（配列の大きさ n）は範囲外。`i < n`。
8. `switch` の中の `break` は**ループを抜けない**。
9. C17 では **`case` ラベルの直後に宣言を置けない**（C23 は可）。
10. `default` を省くと、列挙型の値を増やしたときの抜けが気づきにくい。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 条件式はスカラーで、0 と等しくなければ真 | C17 6.8.4.1／C23 6.8.5.2。実行：3節の例 |
| `else` は直前の `else` を持たない `if` に付く | C17 6.8.4.1 p3。実行：1-1 の例（出力なし）と `-Wdangling-else` の警告 |
| `switch` の `case` は整数定数式で、`break` が無いと次に続く | C17 6.8.4.2／C23 6.8.5.3。実行：2節の例（"one two"） |
| `[[fallthrough]]` は C23 | N3220 6.7.13.6。実行：`-std=c23` の例（gcc・clang とも警告なし） |
| `-Wimplicit-fallthrough` が `-Wextra` で警告 | GCC マニュアル（Warning Options）。実行：`diag` の例（gcc 15.3.0） |
| C17 では `case` の直後に宣言を置けず、C23 では置ける | C17 6.8.1（ラベル付き文は文）／N3220 6.8.2。実行：C17 のエラーと C23 の成功 |
| `for` の初期化に宣言（C99）。その変数のスコープは `for` の内側 | C17 6.8.5.3／C23 6.8.6.4 |
| `break`・`continue` の対象は最も内側のループ（`break` は `switch` も） | C17 6.8.6.2・6.8.6.3。実行：3節の例（`sum` は 404） |
| 符号なしの `i >= 0` は常に真。逆順は `i-- > 0` | 実行：`diag` の `-Wtype-limits` と3節の例 |
| 0.1 を足す `double` のループは 11 回 | 実行：3-1 の例 |
| `goto` による後始末（`free(NULL)` は安全） | C17 7.22.3.3（`free`）／C23 7.24.3.4。実行：4節の例 |
