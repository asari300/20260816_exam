---
title: 関数（プロトタイプ・値渡し・再帰・static・inline・可変個引数）
order: 5
field: 関数
desc: 関数の定義と宣言、プロトタイプと f() の意味（C23 で変更）、値渡しとポインタ引数、配列引数、戻り値と return 忘れ、再帰、関数内の static、inline の意味、stdarg による可変個引数、C23 の noreturn 属性
---

# 関数（プロトタイプ・値渡し・再帰・static・inline・可変個引数）

この章が終わると、次のことができる。

- 関数の**定義**と**宣言（プロトタイプ）**を書き分け、`f()` と `f(void)` の違い（C23 で変わる）を言える。
- **C の引数は常に値渡し**であることを前提に、呼び出し元の変数を変える関数を書ける。
- **配列を引数にしても実体はポインタ**になることを理解し、大きさを別に渡せる。
- 戻り値の落とし穴（`return` 忘れ、ローカル変数のアドレス）を避けられる。
- 再帰関数に終了条件を書き、**関数内の `static`** と **`inline`** の意味を説明できる。
- `<stdarg.h>` で可変個引数の関数を書け、その危険も言える。

教材全体での比重は **8%**（教材独自の配分）。例は gcc 15.3.0 と clang 21.1.8、`-std=c17 -Wall -Wextra -pedantic`（C23 の例は `-std=c23`）。箇条番号は「C17（N2310）／C23（N3220）」の順。

---

## 1. 定義・宣言・プロトタイプ

- **宣言**は名前と型だけ（`int add(int a, int b);`）。**定義**は本体を持つ。使う前に宣言が見えていなければならない（暗黙の関数宣言は C99 で廃止。1 章）。
- 引数の型を並べた宣言を**プロトタイプ**という。呼び出しのときに**引数の個数・型が検査され、型が合わなければ変換される**。
- **`int f(void)`** は「引数なし」の宣言。**`int f()`** は、C17 までは「**引数について何も言わない**（古い形式）」で、呼び出しの引数の検査が行われない。**C23 では `int f()` が `int f(void)` と同じ意味になった**（N3220 6.7.7.4）。

```c diag only=gcc
int f() { return 0; }

int main(void)
{
    return f(1);
}
```

```c diag only=gcc std=c23
int f() { return 0; }

int main(void)
{
    return f(1);
}
```

```text
main.c:5:12: error: too many arguments to function 'f'; expected 0, have 1
```

- 1つ目（C17）は gcc では診断が出ずに通る（clang は `-Wstrict-prototypes` などの警告を出す。結果は `f` が引数を取らないのに 1 を渡す、規格上の未定義動作）。2つ目（C23）は引数の個数の不一致でエラー。**C17 でも `-Wstrict-prototypes` を付けるか、常に `(void)` と書く**。
- 引数名はプロトタイプでは省略してよい（`int add(int, int);`）が、ヘッダでは**意味のある名前を付ける**とドキュメントになる。
- プロトタイプがあると、引数は**仮引数の型に変換**される。

```c
#include <stdio.h>

static void show(double x)
{
    printf("%g\n", x);
}

int main(void)
{
    show(3);
    show('A');
}
```

```text
3
65
```

---

## 2. 値渡しとポインタ引数

C の引数は**値のコピー**が関数に渡される。仮引数を変えても呼び出し元の変数は変わらない。**呼び出し元の変数を変えたいときは、そのアドレス（ポインタ）を渡す**。

```c
#include <stdio.h>

static void swap_bad(int a, int b)
{
    int t = a;
    a = b;
    b = t;
}

static void swap(int *a, int *b)
{
    int t = *a;
    *a = *b;
    *b = t;
}

int main(void)
{
    int x = 1, y = 2;
    swap_bad(x, y);
    printf("%d %d\n", x, y);
    swap(&x, &y);
    printf("%d %d\n", x, y);
}
```

```text
1 2
2 1
```

- 「参照渡し」は C には無い。**ポインタという値を渡している**（そのコピーが関数に渡るので、ポインタ自体を書き換えても呼び出し元のポインタは変わらない。7 章）。
- 戻り値を1つ以上返したいときも、出力用のポインタを渡す（`scanf("%d", &n)` のように）。
- 構造体は**値渡しだとまるごとコピー**される（9 章）。大きいものはポインタで渡し、変更しないなら `const` を付ける。

### 2-1. 配列を引数にする

**配列は値渡しできない。引数に書いた配列型は、先頭要素へのポインタに調整される**（C17 6.7.6.3 p7）。`int a[10]` と書いても `int *a` と同じで、**`sizeof a` は配列の大きさではなくポインタの大きさ**になる。

```c warn
#include <stdio.h>

static size_t size_in_func(int a[10])
{
    return sizeof a;
}

int main(void)
{
    int a[10] = {0};
    printf("%zu %zu\n", sizeof a, size_in_func(a));
}
```

```text
40 8
```

- gcc は `-Wsizeof-array-argument`（`-Wall`）、clang は `-Wsizeof-array-argument` で警告する。
- そのため、**要素数は別の引数で渡す**。`void f(const int *a, size_t n)`。**配列の大きさを関数の中で調べる方法は無い**。
- 要素数を型に含めて渡すなら、**配列へのポインタ**（`int (*p)[10]`）、または C99 の**可変長配列引数** `void f(size_t n, int a[n])`。後者は書き方であって、**実体は `int *a` と同じで、`n` が合っているかの検査はされない**。

---

## 3. 戻り値

- `return 式;` で値を返す。式は戻り値の型に**変換**される。`void` の関数は値を返さない。
- **戻り値を返す関数で、値を返さずに `}` に達し、呼び出し元がその値を使うと未定義動作**（C17 6.9.1 p12）。`main` だけが例外（1 章）。gcc・clang は `-Wreturn-type`（`-Wall`）で警告する。
- **ローカル変数（自動変数）のアドレスを返してはいけない**。関数から戻ると、その変数の寿命は終わっている（10 章・12 章）。コンパイラは警告する。

```c diag only=gcc
int f(int x)
{
    if (x > 0)
        return 1;
}

int *g(void)
{
    int local = 3;
    return &local;
}
```

```text
main.c:10:12: warning: function returns address of local variable [-Wreturn-local-addr]
main.c:5:1: warning: control reaches end of non-void function [-Wreturn-type]
```

- 戻り値を**無視してよい**関数もあるが、`fopen`・`malloc`・`scanf`・`fclose` など、**失敗を戻り値で知らせる関数の戻り値は必ず調べる**（8 章・11 章）。

---

## 4. 再帰

関数が自分自身を呼ぶ。**終了条件**（基底）と、**終了条件に近づく呼び出し**が要る。

```c
#include <stdio.h>

static unsigned long fact(unsigned n)
{
    return n <= 1 ? 1 : n * fact(n - 1);
}

static int gcd(int a, int b)
{
    return b == 0 ? a : gcd(b, a % b);
}

static int fib(int n)
{
    return n < 2 ? n : fib(n - 1) + fib(n - 2);
}

int main(void)
{
    printf("%lu\n", fact(10));
    printf("%lu\n", fact(20));
    printf("%d %d\n", gcd(48, 18), fib(10));
}
```

```text
3628800
2432902008176640000
6 55
```

- 呼び出しごとに**スタックにフレームが積まれる**。深さが大きすぎるとスタックを使い切って異常終了する（スタックの大きさ・挙動は処理系しだい）。終了条件の書き忘れ、または近づかない呼び出しが典型的な原因。
- `fib` のように同じ計算を何度もするものは、ループやメモ化に直す。
- **末尾再帰の最適化は規格が保証しない**。コンパイラの最適化に頼らない。
- `fact(21)` 以降は `unsigned long`（64 ビット）に収まらず巻き戻る（符号なしなので定義済み。2 章）。

---

## 5. 関数内の static

関数内の変数に `static` を付けると、**プログラムの開始から終了まで生きる**（静的記憶域期間）。初期化は**一度だけ**で、値は呼び出しをまたいで残る。**名前が見える範囲は関数の中のまま**（10 章）。

```c
#include <stdio.h>

static int next_id(void)
{
    static int counter = 0;
    counter++;
    return counter;
}

int main(void)
{
    int a = next_id();
    int b = next_id();
    int c = next_id();
    printf("%d %d %d\n", a, b, c);
}
```

```text
1 2 3
```

- 3つの呼び出しは**別の文**に分けた。`printf("…", next_id(), next_id(), next_id())` のように1つの式の引数に並べると、評価順が未規定なので `3 2 1` と `1 2 3` のどちらもありうる（3 章。gcc と clang で実際に違った）。
- 呼び出しごとの値が残るので、**再入可能でなく、スレッドで共有すると競合する**。
- 初期化子は定数式（実行時の式は書けない）。初期化しない `static` は 0 になる。

---

## 6. inline

`inline`（C99）は、**呼び出しを関数本体で置き換えてよい、という最適化の助言**。**置き換えるかどうかはコンパイラの判断**で、保証しない。

C の `inline` には、C++ と違う罠がある。**`static` を付けない `inline` 関数は、「インライン定義」で、外部定義が別の翻訳単位に1つ必要**（C17 6.7.4 p7。呼び出しが inline 定義か外部定義のどちらを使うかは未規定）。

```c diag only=gcc
inline int sq(int x)
{
    return x * x;
}

int main(void)
{
    return sq(2);
}
```

```text
ld: undefined reference to `sq'
```

- 最適化なし（`-O0`）だと呼び出しが残り、`sq` の外部定義が無いのでリンクエラー。**最適化を `-O2` にすると、呼び出しが展開されて通ることがある**。**最適化の有無でエラーになったりならなかったりする**のが罠。
- ヘッダに書く小さい関数は、**`static inline`** にすれば、各翻訳単位に独立のコピーができ、どの最適化でも問題が出ない。

```c std=c17 O2
#include <stdio.h>

inline int sq(int x)
{
    return x * x;
}

int main(void)
{
    printf("%d\n", sq(4));
}
```

```text
16
```

- 上の例は gcc の `-O2` では通り、clang の `-O2` でも通った（両方で実行した）。**これは処理系の最適化の結果で、規格が保証する挙動ではない**。
- C++ のように `inline` だけで「複数の翻訳単位に同じ定義があってよい」にはならない。`static inline` を使う。

---

## 7. 可変個引数

`<stdarg.h>` で、引数の個数・型が決まらない関数を書ける（`printf` がその例）。

```c
#include <stdarg.h>
#include <stdio.h>

static int sum(int n, ...)
{
    va_list ap;
    va_start(ap, n);
    int s = 0;
    for (int i = 0; i < n; i++)
        s += va_arg(ap, int);
    va_end(ap);
    return s;
}

static double avg(int n, ...)
{
    va_list ap;
    va_start(ap, n);
    double s = 0;
    for (int i = 0; i < n; i++)
        s += va_arg(ap, double);
    va_end(ap);
    return n ? s / n : 0;
}

int main(void)
{
    printf("%d\n", sum(3, 10, 20, 30));
    printf("%g\n", avg(2, 1.0, 2.0));
}
```

```text
60
1.5
```

- **引数の個数や型は呼ばれ側が自分で知る必要がある**（個数を渡す、書式文字列にする、番兵を使う、など）。**実際に渡した型と `va_arg` の型が合わないと未定義動作**。
- 可変部の引数は**既定の引数昇格**を受ける: `char`・`short` は `int` に、`float` は `double` に。`va_arg(ap, float)` は誤り（`double` で受ける）。`avg(2, 1, 2)` のように整数を渡すと未定義。
- `va_start` した後は必ず `va_end` する。
- **C23 では、名前付きの引数が無い `int f(...)` が書け**、`va_start(ap)` の第2引数が不要になった（N3220 7.16.1.4）。

---

## 8. C23 の noreturn 属性

呼び出し元に戻らない関数には、**C11 の `_Noreturn`**（`<stdnoreturn.h>` の `noreturn` マクロ）または **C23 の `[[noreturn]]` 属性**を付ける。C23 では前者は廃止予定（obsolescent）。戻ってしまう関数に付けると未定義動作（C17 6.7.4 p8）。

```c std=c23 rc
#include <stdio.h>
#include <stdlib.h>

[[noreturn]] static void die(const char *msg)
{
    puts(msg);
    exit(1);
}

int main(void)
{
    die("fatal");
}
```

```text
fatal
[終了コード 1]
```

- **`[[` は穴埋めカードの記法と衝突する。カードで属性を書くときは必ずコードフェンスの中に書く**（1 章と同じ注意）。

---

## 9. 判断の型

| 状況 | 判断 |
| --- | --- |
| 引数なしの関数 | `int f(void)`。`f()` は C17 では「検査なし」 |
| 呼び出し元の変数を変えたい | ポインタを渡す（`&x`） |
| 配列を渡す | 先頭ポインタと**要素数**を渡す。中身を変えないなら `const` |
| 値を返す関数 | すべての経路で `return`。ローカル変数のアドレスは返さない |
| ヘッダに小さい関数を書く | `static inline` |
| 呼び出しをまたいで値を保つ | 関数内 `static`（再入・スレッドに注意）。引数や構造体で状態を持たせるほうが安全 |
| 個数が決まらない引数 | 可変個引数より、配列とその要素数を渡す |

## 10. 落としやすい点

1. **C の引数は値渡し**。`swap(a, b)` で呼び出し元は変わらない。
2. **配列引数は実はポインタ**。`sizeof a` は 8（LP64）で、配列の大きさではない。
3. **`int f()` は C17 では「引数の検査なし」**、C23 では `int f(void)` と同じ。
4. **`return` を書かない経路**の戻り値を使うと未定義。
5. **ローカル変数のアドレスを返す**と、使えない値を指す。
6. 再帰は**終了条件**が命。深さにも限界がある。
7. **関数内の `static`** は呼び出しをまたいで残る。再入できない。
8. **`inline` だけの関数は `-O0` でリンクエラー**になることがある。`static inline`。
9. **可変個引数は型を検査されない**。`float` は `double` で受ける。
10. 関数の**戻り値（エラーの合図）を無視しない**。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| プロトタイプで呼び出しの引数が検査・変換される。`f()` は C23 で `f(void)` と同じ | C17 6.7.6.3 p14・6.5.2.2 p6／N3220 6.7.7.4。実行：`diag` の C17 と C23 の比較、1節の `show(3)` |
| 配列型の仮引数は先頭要素へのポインタに調整される | C17 6.7.6.3 p7／C23 6.7.7.4。実行：2-1 の例（`sizeof a` は 40 と 8） |
| C は値渡し。ポインタで呼び出し元の変数を変える | C17 6.5.2.2 p4。実行：2節の例 |
| 戻り値を返さずに `}` に達して値を使うと未定義 | C17 6.9.1 p12。gcc の `-Wreturn-type`・`-Wreturn-local-addr`。実行：`diag` の例 |
| 関数内の `static` は一度だけ初期化され値が残る | C17 6.2.4 p3・6.7.9 p10。実行：5節の例 |
| `inline`（C99）の外部定義の要求、`static inline` の使い分け | C17 6.7.4 p6・p7（`inline` は助言で、効果は処理系定義）。実行：6節の `-O0` のリンクエラーと `-O2` の成功 |
| 可変個引数の `va_arg` は型が合わないと未定義、`float` は `double` に昇格 | C17 7.16.1.1・6.5.2.2 p6。実行：7節の例 |
| C23 の `va_start` は第2引数が不要。`[[noreturn]]` | N3220 7.16.1.4・6.7.13.7。実行：`-std=c23` の例（終了コード 1） |
| 末尾再帰の最適化は規格が保証しない | C17 に該当する要求が無い（規格を通読して確認したものではなく、〔補足〕として扱う） |
