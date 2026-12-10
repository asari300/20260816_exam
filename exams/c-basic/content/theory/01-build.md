---
title: プログラムの構造とビルド（翻訳単位・プリプロセッサ・コンパイルとリンク）
order: 1
field: プログラムの構造とビルド
desc: ソースが実行ファイルになるまでの段階、翻訳単位、main と終了コード、プリプロセッサ（include・マクロ・条件付きコンパイル・# と ##）、コンパイルエラーとリンクエラーの見分け方、C23 で増えた機能
---

# プログラムの構造とビルド（翻訳単位・プリプロセッサ・コンパイルとリンク）

この章が終わると、次のことができる。

- ソースファイルが **プリプロセス → コンパイル → リンク** を通って実行ファイルになる流れを説明し、エラーがどの段階のものか見分けられる。
- **翻訳単位**と、宣言・定義の違いを説明できる。
- `main` の正しい形と、終了コード（`return`・`exit`）の意味を言える。
- `#include`・`#define`・`#if` の働きと、マクロの落とし穴（優先順位・副作用）を説明し、`#` と `##` を使える。
- 基準を C17 としたとき、C99・C11 で入った機能と、C23 で変わる点を区別できる。

教材全体での比重は **8%**（教材独自の配分）。基準は **C17**（ISO/IEC 9899:2018）で、例は `-std=c17 -Wall -Wextra -pedantic` で gcc 15.3.0 と clang 21.1.8 の両方でコンパイルして動かした（SOURCES.md）。C23 の例は `-std=c23`。
前提は x86-64 Linux（LP64）。箇条番号は「C17（N2310）／C23（N3220）」の順に書く。

---

## 1. 最小のプログラムと終了コード

```c rc
#include <stdio.h>

int main(void)
{
    printf("hello\n");
}
```

```text
hello
[終了コード 0]
```

- `#include <stdio.h>` は標準入出力の宣言を取り込む。宣言の無い関数を呼ぶ**暗黙の関数宣言は C99 で廃止**された（規格違反で、診断が必要）。実際、gcc 15.3.0 は既定でエラーにする。

```c diag only=gcc
int main(void)
{
    puts("x");
}
```

```text
main.c:3:5: error: implicit declaration of function 'puts' [-Wimplicit-function-declaration]
```

- **`main` の最後の `}` に達すると `return 0;` と同じ**（C99 以降。C17 5.1.2.2.3／C23 5.1.2.3.4）。この規則があるのは **`main` だけ**で、他の関数は `return` を書かずに戻り値を使うと未定義動作（5 章）。
- 終了コード 0（または `EXIT_SUCCESS`）は成功、`EXIT_FAILURE` は失敗を表す。値は処理系に渡され、シェルでは `$?` で見える。
- `main` の許される形は **`int main(void)`** と **`int main(int argc, char *argv[])`**（C17 5.1.2.2.1／C23 5.1.2.3.2）。ほかに処理系が許す形がある。`void main(void)` は規格の形ではない。
- `main` から `return n;` するのは `exit(n);` を呼ぶのと同じ。どの関数からでも `exit` で終われる。`abort()` は異常終了で、終了コードは通常 0 でない（値は処理系依存）。

```c rc
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char *argv[])
{
    (void)argv;
    printf("argc=%d\n", argc);
    exit(3);
    printf("ここには来ない\n");
}
```

```text
argc=1
[終了コード 3]
```

- 引数なしで起動すると `argc` は 1（`argv[0]` はプログラム名。何が入るかは処理系依存）。`argv[argc]` は必ず空ポインタ。
- `exit` は標準入出力のバッファを書き出してから終了する。`return` と違い、**呼んだ時点で終わる**ので以降は実行されない。

---

## 2. 翻訳の段階と翻訳単位

ソースが実行ファイルになる経路を、規格は **翻訳段階**（C17／C23 とも 5.1.1.2）として 8 つに分ける。実務では次の 4 つで足りる。

| 段階 | 入力 → 出力 | gcc／clang のオプション | 起きる主なエラー |
| --- | --- | --- | --- |
| プリプロセス | ソース → 前処理済みソース（`#include`・マクロ・条件付きコンパイルを処理） | `-E` | ファイルが見つからない・`#error` |
| コンパイル | 前処理済みソース → アセンブリ | `-S` | 構文エラー・型の不一致・宣言の無い名前 |
| アセンブル | アセンブリ → **オブジェクトファイル**（`.o`） | `-c` | （ほぼ起きない） |
| リンク | 複数の `.o` ＋ライブラリ → 実行ファイル | （既定） | **`undefined reference`**・`multiple definition` |

- **翻訳単位**（translation unit）は、`#include` を展開し終えた**1つのソースファイル**。コンパイルは翻訳単位ごとに独立して行われ、ほかの `.c` の中身は見えない。
- そのため **宣言**（名前と型を教える。`int f(void);`）と **定義**（実体を作る。`int f(void) { … }`）を分ける。ヘッダに宣言、`.c` に定義を置く（10 章）。
- 同じ名前の関数が **どの翻訳単位にも無い**と、コンパイルは通ってリンクで落ちる。下の例は `f` の宣言だけがあり、gcc 15.3.0 の診断は次のとおり。

```c diag only=gcc
int f(void);

int main(void)
{
    return f();
}
```

```text
ld: undefined reference to `f'
```

- **コンパイルエラーは `ファイル:行:列: error:`、リンクエラーは `ld`（リンカ）の `undefined reference`**。行番号が出ないリンクエラーは、宣言があるのに定義が無い、または定義のある `.o`／ライブラリを渡し忘れた、のどちらか。
- 複数ファイルを渡す例。下は `util.c` に定義、`util.h` に宣言、`main.c` が使う。

```c file=util.c
/* util.c */
int twice(int x)
{
    return 2 * x;
}
```

```c file=util.h
/* util.h */
int twice(int x);
```

```c link=util.c
/* main.c */
#include <stdio.h>
#include "util.h"

int main(void)
{
    printf("%d\n", twice(21));
}
```

```text
42
```

- 逆に **同じ外部名の定義を2つの翻訳単位に置く**と `multiple definition`。関数の定義をヘッダに書いて複数の `.c` から取り込むと起きる（`static`・`inline` で避けられる。10 章）。

```c file=a.c
int shared(void) { return 1; }
```

```c file=b.c
int shared(void) { return 2; }
```

```c diag only=gcc link=a.c,b.c
int main(void) { return 0; }
```

```text
ld: multiple definition of `shared'
```

---

## 3. プリプロセッサ

プリプロセッサは **文字列（トークン）の置き換え**だけをする。型も、C の文法も知らない。

### 3-1. #include

- `#include <ファイル>` は処理系の標準の場所から、`#include "ファイル"` はまず**インクルードしたファイルのある場所**などから探し、見つからなければ `<>` と同じ探し方に戻る（探す場所は処理系定義。C17 6.10.2／C23 6.10.3）。自作のヘッダは `""`、標準ヘッダは `<>` と使い分ける。
- 同じヘッダが2回取り込まれても壊れないように、**インクルードガード**を書く（10 章）。

### 3-2. #define（マクロ）

```c
#include <stdio.h>

#define SQ_BAD(x) x * x
#define SQ(x) ((x) * (x))
#define MAX_N 3 + 4

int main(void)
{
    printf("%d\n", SQ_BAD(1 + 2));
    printf("%d\n", SQ(1 + 2));
    printf("%d\n", MAX_N * 2);
}
```

```text
5
9
11
```

- `SQ_BAD(1 + 2)` は `1 + 2 * 1 + 2` に展開され **5**。`MAX_N * 2` は `3 + 4 * 2` で **11**（`7 * 2` ではない）。**引数も全体も括弧で囲む**。
- **引数を2回以上評価するマクロに副作用のある式を渡さない**。`SQ(i++)` は `((i++) * (i++))` となり、`i` を同じ式で2回変更するので未定義動作になる。gcc の警告で気づける。

```c diag only=gcc
#define SQ(x) ((x) * (x))

int f(int i)
{
    return SQ(i++);
}

int main(void)
{
    return f(1);
}
```

```text
main.c:5:16: warning: operation on 'i' may be undefined [-Wsequence-point]
```

- 型のある定数は `const` や `enum`（9 章）、式に型が要る処理は関数（`static inline`）にするほうが安全。マクロは条件付きコンパイルやソース位置（`__LINE__`）のように、**文字列の操作が要るところ**に使う。
- 複数の文のマクロは `do { … } while (0)` で囲むと、`if (c) MACRO(); else …` のように1つの文として振る舞う。

### 3-3. # と ## と可変引数マクロ

```c
#include <stdio.h>

#define SHOW(e) printf("%s = %d\n", #e, (e))
#define JOIN(a, b) a##b
#define LOG(fmt, ...) printf("[log] " fmt "\n", __VA_ARGS__)

int main(void)
{
    int JOIN(var, 1) = 5;
    SHOW(var1 * 2);
    LOG("%d + %d", 1, 2);
}
```

```text
var1 * 2 = 10
[log] 1 + 2
```

- `#e` は引数の**ソースの文字列そのもの**を文字列リテラルにする（C17 6.10.3.2／C23 6.10.5.2）。`a##b` は2つのトークンをつなげて1つの識別子にする（6.10.3.3／6.10.5.3）。
- `...` と `__VA_ARGS__` は **C99** の可変引数マクロ。`LOG("hi")` のように可変部が空だと `, __VA_ARGS__` の余分なカンマが残って構文エラーになる（C17。そもそも C17 は `...` に対応する引数が最低1つ要る）。C23 の **`__VA_OPT__`**（可変部が空でないときだけ中身を出す）で書ける。

```c std=c23
#include <stdio.h>

#define LOG(fmt, ...) printf("[log] " fmt "\n" __VA_OPT__(,) __VA_ARGS__)

int main(void)
{
    LOG("hi");
    LOG("%d", 7);
}
```

```text
[log] hi
[log] 7
```
- 隣り合う文字列リテラルは翻訳段階 6 で連結される（上の `"[log] " fmt "\n"`）。

### 3-4. 条件付きコンパイルと定義済みマクロ

`#if`・`#ifdef`・`#ifndef`・`#elif`・`#else`・`#endif` は、**コンパイルするコードを選ぶ**。`#if` の条件は整数定数式で、`sizeof` や `enum` の名前は使えない（プリプロセス時には型を知らないため）。

```c
#include <stdio.h>

int main(void)
{
#if __STDC_VERSION__ >= 201710L
    puts("C17 以上");
#else
    puts("C17 未満");
#endif
#ifdef __STDC_HOSTED__
    printf("hosted=%d\n", __STDC_HOSTED__);
#endif
    printf("%ld\n", (long)__STDC_VERSION__);
    printf("%d\n", __LINE__);
}
```

```text
C17 以上
hosted=1
201710
14
```

規格が必ず定義するマクロは `__FILE__`・`__LINE__`・`__DATE__`・`__TIME__`・`__STDC__`・`__STDC_VERSION__`・`__STDC_HOSTED__`（C17 6.10.8.1／C23 6.10.10.2）。`__STDC_VERSION__` は版で値が違う。

| `-std=` | `__STDC_VERSION__` |
| --- | --- |
| `c99` | `199901L` |
| `c11` | `201112L` |
| `c17` | `201710L` |
| `c23` | `202311L` |

```c std=c99
#include <stdio.h>
int main(void) { printf("%ld\n", (long)__STDC_VERSION__); }
```

```text
199901
```

```c std=c11
#include <stdio.h>
int main(void) { printf("%ld\n", (long)__STDC_VERSION__); }
```

```text
201112
```

```c std=c23
#include <stdio.h>
int main(void) { printf("%ld\n", (long)__STDC_VERSION__); }
```

```text
202311
```

- **C23 では `#elifdef`・`#elifndef`・`#warning` が標準になった**（C17 では `#warning` は拡張）。`__has_include(<ヘッダ>)` も C23 で標準化された。

```c std=c23
#include <stdio.h>

#if __has_include(<stdio.h>)
#define HAVE_STDIO 1
#endif

int main(void)
{
#ifdef NO_SUCH
    puts("a");
#elifdef HAVE_STDIO
    puts("elifdef");
#endif
}
```

```text
elifdef
```

- ファイルの中身を配列の初期化子として取り込む **`#embed`** も C23 の機能（N3220 6.10.4.1）。次の `data.txt` は `ABC` と改行の4バイトで、配列の大きさが 4、先頭が 65（`'A'`）になる。

```c file=data.txt
ABC
```

```c std=c23
#include <stdio.h>

static const unsigned char d[] = {
#embed "data.txt"
};

int main(void)
{
    printf("%zu %d\n", sizeof d, d[0]);
}
```

```text
4 65
```

---

## 4. 識別子と予約名

- 識別子は大文字と小文字を区別する。英字・数字・`_`（先頭は数字以外）。
- **予約された識別子**（C17／C23 7.1.3）: **`_` の後に大文字**または**`_` が2つ**で始まる名前はすべての用途で予約。ファイルスコープでは `_` で始まる名前も予約。標準ライブラリの名前（`printf` など）を別の意味で定義すると未定義動作。自分の名前は `_` で始めない。
- C23 では `bool`・`true`・`false`・`nullptr`・`typeof`・`static_assert`・`alignas`・`alignof`・`thread_local` などが**キーワード**になった（C17 までは `_Bool`・`_Static_assert` などの綴りか、`<stdbool.h>` のマクロ）。`bool` を自分で `typedef` したコードは C23 でエラーになる。
- C23 の **`[[` 属性**（`[[nodiscard]]`・`[[maybe_unused]]` など。N3220 6.7.13）は、ここでは名前を挙げるだけにする。**カード作成者へ: `[[` は穴埋めカードの記法と衝突する。カードの本文に属性を書くときは、必ずコードフェンス（行頭の ``` で囲む）の中に入れること。**

---

## 5. 判断の型

| 状況 | 判断 |
| --- | --- |
| エラーに `file:line:col: error:` が付く | コンパイル段階。その行（直前の行のことも）を直す |
| `undefined reference to` | リンク段階。定義が無い／`.o`・ライブラリを渡していない／名前の綴り |
| `multiple definition of` | 同じ外部名を2回定義。ヘッダに定義を書いていないか |
| 値の定数を決めたい | `enum` か `const`。マクロにするなら全体を括弧で囲む |
| 引数を使う式をマクロにしたい | まず `static inline` の関数にできないか考える。マクロなら引数を `()` で囲み、副作用のある式を渡さない |
| 版で挙動を分けたい | `__STDC_VERSION__` を `#if` で調べる |

## 6. 落としやすい点

1. **`#define N 3 + 4` は `7` ではなく文字の置き換え**。使う側の式の中で優先順位が変わる（例は `N * 2` が 11）。
2. **マクロ引数の副作用**は2回以上評価される（`SQ(i++)`）。
3. **`void main` は規格の形ではない**。`int main(void)` を使う。
4. **`return` を書かない関数の戻り値を使う**のは未定義動作（`main` だけが例外）。
5. **`""` と `<>` の違い**は探す場所。標準ヘッダを `""` で書いても通るが、使い分けを守る。
6. **コンパイルが通ってもリンクで落ちる**ことがある。宣言は定義ではない。
7. **`_` で始まる名前を自分で付けない**（予約名と衝突しうる）。
8. C23 の `bool`・`true`・`false` は**キーワード**。C17 以前の `typedef int bool;` は C23 では使えない。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `-E`・`-S`・`-c` で、前処理済みソース・アセンブリ・`.o`（ELF の再配置可能ファイル）が得られ、`.o` をリンクして動く | 実行：`gcc -E／-S／-c` と clang の `-E`（手元で確認）。GCC マニュアル（Overall Options） |
| 翻訳は 8 段階で、段階 4 がプリプロセス、段階 8 がリンク | 規格 5.1.1.2（C17／C23 同じ番号）。N2310・N3220 |
| `main` の許される形は `int main(void)` と `int main(int argc, char *argv[])` | C17 5.1.2.2.1／C23 5.1.2.3.2 |
| `main` の末尾の `}` は `return 0;` と同じ | C17 5.1.2.2.3／C23 5.1.2.3.4。実行：最初の例の終了コード 0 |
| `exit(3)` で終了コード 3、以降は実行されない | 実行：2つ目の例（gcc・clang とも） |
| 引数なしの `argc` は 1 | 実行：2つ目の例 |
| 宣言だけで定義が無いと `undefined reference`、定義が2つで `multiple definition` | 実行：`diag` の例（gcc 15.3.0 のリンカの診断） |
| `SQ_BAD(1 + 2)` は 5、`MAX_N * 2` は 11 | 実行：マクロの例 |
| `SQ(i++)` は gcc が `-Wsequence-point` で警告する | 実行：`diag` の例（gcc 15.3.0。clang の文言は別なので `only=gcc`） |
| `#`・`##`・`__VA_ARGS__`（C99）の働き | C17 6.10.3.2・6.10.3.3／C23 6.10.5.2・6.10.5.3。実行：3-3 の例 |
| `__STDC_VERSION__` は c11 で 201112L、c17 で 201710L、c23 で 202311L | C17／C23 の 6.10.8.1／6.10.10.2。実行：3-4 の例 |
| `#elifdef`・`__has_include` は C23 で標準 | N3220 6.10.2。実行：`-std=c23` の例 |
| 予約された識別子の範囲 | C17／C23 7.1.3 |
| `bool`・`nullptr`・`typeof` などは C23 のキーワード | N3220 6.4.1（キーワード一覧） |
| `#embed` は C23。取り込んだバイト列が配列になる | N3220 6.10.4.1。実行：`-std=c23` の例 |
| 暗黙の関数宣言は C99 で廃止 | 規格の前書き（C99 の変更点）。実行：gcc 15.3.0 は既定でエラー |
| `__VA_OPT__` は C23 で標準 | N3220 6.10.5.1。実行：`-std=c23` の例 |
