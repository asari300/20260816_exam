---
title: 構造体・共用体・列挙・typedef・ビットフィールド
order: 9
field: 構造体・共用体・列挙・typedef
desc: 構造体の初期化と代入、パディングと整列、自己参照と連結リスト、柔軟な配列メンバー、共用体と型の読み替え、タグ付き共用体、列挙定数が int であること、typedef、ビットフィールドの実装依存、C23 の列挙の基底型
---

# 構造体・共用体・列挙・typedef・ビットフィールド

この章が終わると、次のことができる。

- 構造体を定義・初期化し、`.` と `->`、代入（コピー）、値渡しの意味を説明できる。
- **パディング**が入る理由を言い、`sizeof` と `offsetof` で大きさを確かめ、メンバーの並べ方を考えられる。
- 自己参照の構造体で連結リストを組み、**柔軟な配列メンバー**を使える。
- **共用体**の大きさと、別のメンバーで読む場合の意味、**タグ付き共用体**の書き方を説明できる。
- **列挙**の定数が `int` であること、型安全でないことを前提に使える。
- `typedef` で型に名前を付け、**ビットフィールド**のレイアウトが処理系依存であることを言える。

教材全体での比重は **8%**（教材独自の配分）。例は gcc 15.3.0 と clang 21.1.8、`-std=c17 -Wall -Wextra -pedantic`（C23 の例は `-std=c23`）、x86-64 Linux（LP64）。**構造体の大きさ・ビットフィールドの並びは処理系・ABI で決まる値で、ここに書く数値はこの環境でのもの**。箇条番号は「C17（N2310）／C23（N3220）」の順。

---

## 1. 構造体

```c
#include <stdio.h>

struct point {
    int x, y;
};

static void move(struct point p)
{
    p.x += 10;
}

static void move_ptr(struct point *p)
{
    p->x += 10;
}

int main(void)
{
    struct point a = {1, 2};
    struct point b = {.y = 5, .x = 3};
    struct point c = {0};
    struct point d = a;
    d.x = 99;
    printf("%d %d %d %d %d\n", a.x, b.x, b.y, c.x, d.x);
    move(a);
    printf("%d\n", a.x);
    move_ptr(&a);
    printf("%d\n", a.x);
    struct point *p = &a;
    printf("%d %d\n", (*p).y, p->y);
    p->y++;
    printf("%d\n", a.y);
    struct point e = (struct point){7, 8};
    printf("%d %d\n", e.x, e.y);
}
```

```text
1 3 5 0 99
1
11
2 2
3
7 8
```

- **構造体の代入は、メンバーをすべてコピーする**（配列メンバーも中身ごとコピーされる。配列そのものの代入とは違う）。**値渡しもコピー**なので、`move(a)` は呼び出し元を変えない。大きい構造体はポインタで渡す（変更しないなら `const`）。
- 初期化は、`{1, 2}`（宣言順）か、**指示付き**（`.y = 5`。C99。順序は自由）。書かなかったメンバーは 0 になる。**`{0}`** で全体を 0 にできる（C23 は `{}` も）。
- **`(struct point){7, 8}` は複合リテラル**（C99）。名前の無い構造体の値を作り、関数への引数にも使える。**ブロックの中に書くと、そのブロックを出るまで生きる**。
- **`p->x` は `(*p).x`**。`->` と `.` は優先順位が最も高く、**`p->x++` は `(p->x)++`**（`*p++` とは違う。3 章）。
- 構造体どうしを **`==` で比べることはできない**（コンパイルエラー）。メンバーごとに比べる。`memcmp` は**パディングの不定の値**まで比べるので使えない（次節）。

---

## 2. パディングと整列

各メンバーは**その型の整列（alignment）**に合うアドレスに置かれる。ずれを埋める**パディング**が入り、構造体全体の大きさは最大の整列の倍数になる。**パディングの中身は不定**で、値としては意味が無い。

```c
#include <stddef.h>
#include <stdio.h>

struct bad {
    char c;
    int i;
    char d;
};

struct good {
    int i;
    char c, d;
};

int main(void)
{
    printf("%zu %zu\n", sizeof(struct bad), sizeof(struct good));
    printf("%zu %zu %zu\n", offsetof(struct bad, c), offsetof(struct bad, i), offsetof(struct bad, d));
    printf("%zu %zu\n", _Alignof(int), _Alignof(double));
}
```

```text
12 8
0 4 8
4 8
```

- `struct bad` は、`c`（1）の後に3バイト詰めて `i`（4バイト整列）、`d`（1）の後ろに3バイトで、**合計 12**。メンバーを大きい順に並べた `struct good` は **8**。
- **`offsetof(型, メンバー)`**（`<stddef.h>`）が先頭からのバイト位置。`_Alignof`（C11。**C23 では `alignof` がキーワード**）が整列。
- **パディングを数えるので、`sizeof(struct)` はメンバーの `sizeof` の和ではない**。メンバーの並べ方は、**宣言順どおりに置かれる**（規格が保証。C17 6.7.2.1 p15）が、**パディングの量は処理系定義**。
- ファイルやネットワークに構造体をそのまま書き出す（`fwrite(&s, sizeof s, 1, f)`）と、**パディングと整列と並び方（エンディアン）が環境依存**になる。**メンバーごとに決まった形式で書く**。

---

## 3. 自己参照と連結リスト

構造体は**自分自身を含めない**が、**自分へのポインタ**は持てる。

```c
#include <stdio.h>
#include <stdlib.h>

struct node {
    int value;
    struct node *next;
};

static struct node *push_front(struct node *head, int v)
{
    struct node *n = malloc(sizeof *n);
    if (n == NULL)
        return head;
    n->value = v;
    n->next = head;
    return n;
}

int main(void)
{
    struct node *head = NULL;
    for (int i = 1; i <= 3; i++)
        head = push_front(head, i * 10);
    for (struct node *p = head; p != NULL; p = p->next)
        printf("%d ", p->value);
    printf("\n");
    while (head != NULL) {
        struct node *next = head->next;
        free(head);
        head = next;
    }
}
```

```text
30 20 10 
```

- 解放のループで、**`free` する前に次のポインタを退避**する（`free(head)` の後で `head->next` を読むと解放後の使用。8 章）。
- 構造体の**タグ**（`struct node`）と `typedef`（5 節）は別。ヘッダで中身を隠したいときは、**不完全型**（`struct stack;`）を宣言し、ポインタだけを公開する。呼び出し側は中身を知らず、確保・解放はライブラリの関数に任せる。

### 3-1. 柔軟な配列メンバー

**最後のメンバーに限り、要素数を省いた配列**（flexible array member、C99）を置ける。構造体の大きさに**含まれず**、確保時にその分を足す。

```c
#include <stdio.h>
#include <stdlib.h>

struct buf {
    size_t len;
    int data[];
};

int main(void)
{
    size_t n = 4;
    struct buf *b = malloc(sizeof *b + n * sizeof b->data[0]);
    if (b == NULL)
        return 1;
    b->len = n;
    for (size_t i = 0; i < n; i++)
        b->data[i] = (int)(i + 1);
    printf("%zu %zu %d\n", sizeof *b, b->len, b->data[3]);
    free(b);
}
```

```text
8 4 4
```

- 長さと配列を **1回の `malloc`** で確保でき、`free` も1回で済む。**この構造体を値で代入すると、配列部分はコピーされない**。ほかの構造体のメンバーにもできない（末尾の位置限定のため）。

---

## 4. 共用体

**共用体**（union）は、**すべてのメンバーが同じ場所を共有する**。大きさは**最大のメンバー**（と整列）。**最後に書いたメンバーだけが意味を持つ**。

```c
#include <stdint.h>
#include <stdio.h>

union pun {
    float f;
    uint32_t u;
};

enum kind { K_INT, K_DOUBLE };

struct value {
    enum kind kind;
    union {
        int i;
        double d;
    } as;
};

static void show(const struct value *v)
{
    if (v->kind == K_INT)
        printf("int %d\n", v->as.i);
    else
        printf("double %g\n", v->as.d);
}

int main(void)
{
    union pun p;
    p.f = 1.0f;
    printf("%08x %zu\n", (unsigned)p.u, sizeof p);
    struct value a = {K_INT, {.i = 42}};
    struct value b = {K_DOUBLE, {.d = 2.5}};
    show(&a);
    show(&b);
    printf("%zu\n", sizeof(struct value));
}
```

```text
3f800000 4
int 42
double 2.5
16
```

- **別のメンバーで読み出すと、書いたバイト列を新しい型として解釈し直す**（C99 以降の規格に明記。C17 6.5.2.3 の脚注）。結果の値は、その型での**表現に依存**し、トラップ表現なら未定義。上の `3f800000` は IEEE 754 単精度の 1.0 のビット列（この環境）。**C++ では未定義**なので、C++ にも通す必要があるなら `memcpy`（7 章）。
- **タグ付き共用体**: どのメンバーが有効かを、**別のメンバー（タグ）に持つ**。上の `struct value` が典型。読み出す側が**タグで分岐**する。
- 無名の構造体・共用体のメンバー（C11）で、`v.as.i` の `.as` を省く書き方もある。

---

## 5. 列挙と typedef

```c
#include <stdio.h>

enum color { RED, GREEN = 5, BLUE };

enum { MAX_ITEMS = 8 };

typedef unsigned char byte;
typedef struct point {
    int x, y;
} point;
typedef int (*cmp_fn)(const void *, const void *);

int main(void)
{
    enum color c = BLUE;
    int arr[MAX_ITEMS];
    printf("%d %d %d\n", RED, GREEN, c);
    printf("%zu %zu\n", sizeof arr / sizeof arr[0], sizeof(enum color));
    c = 42;
    printf("%d\n", c);
    byte b = 255;
    point p = {1, 2};
    cmp_fn f = NULL;
    printf("%d %d %d\n", b, p.y, f == NULL);
}
```

```text
0 5 6
8 4
42
255 2 1
```

- **列挙定数は `int` 型の整数定数**（C17 6.7.2.2 p3）。値を省くと**前の値 + 1**（`BLUE` は 6）。**配列の大きさにも `case` ラベルにも使える**（`const int` と違い、定数式）。
- **`enum color` の型自体は、列挙定数の値を表せる整数型で、どれかは処理系定義**（この環境では 4 バイト）。**C では、列挙型の変数に範囲外の整数（`42`）も代入できる**。型の検査は期待できない（C++ とは違う）。
- 列挙定数の名前は**外側のスコープ**に入る（`color::RED` のような名前空間は無い）。ほかの名前と衝突しないよう、`COLOR_RED` のように接頭辞を付ける。
- **C23 では列挙の基底型を指定できる**（`enum e : unsigned char { … }`、N3220 6.7.3.3）。`int` に収まらない値の列挙定数も、C23 では許される。

```c std=c23
#include <stdio.h>

enum small : unsigned char { S_A = 1, S_B = 255 };
enum big : long { B_HUGE = 10000000000L };

int main(void)
{
    printf("%zu %zu %ld\n", sizeof(enum small), sizeof(enum big), (long)B_HUGE);
}
```

```text
1 8 10000000000
```

- **`typedef`** は型に別名を付けるだけで、新しい型を作らない。構造体は `typedef struct point point;` のように**タグと別名を同じ綴りにする**書き方が多い。**関数ポインタ**（7 章）には `typedef` を付けると宣言が読める。
- `typedef` は**スコープ・名前の衝突**の規則に従う。**C23 の `bool`（キーワード）を `typedef` で上書きしてはいけない**（1 章）。

---

## 6. ビットフィールド

構造体のメンバーに**ビット幅**を指定できる。

```c
#include <stdio.h>

struct flags {
    unsigned a : 3;
    unsigned b : 1;
    unsigned c : 4;
};

int main(int argc, char *argv[])
{
    (void)argv;
    struct flags f = {0};
    unsigned v = (unsigned)argc + 8;
    f.a = v;
    f.b = 1;
    f.c = 15;
    printf("%u %u %u\n", f.a, f.b, f.c);
    printf("%zu\n", sizeof f);
}
```

```text
1 1 15
4
```

- `unsigned a : 3` は 0〜7 を表せ、**符号なしのビットフィールドは 2^N を法として巻き戻る**（`9 = 8 + 1` が 1 になった）。
- **素の `int` のビットフィールドの符号は処理系定義**。`signed` か `unsigned` を明記する。
- **ビットフィールドのアドレスは取れない**（`&f.a` は誤り）。メモリ上の並び・どの単位（`unsigned`）にまとめるか・境界をまたぐか・上位から割り当てるか下位からかは**処理系定義**（C17 6.7.2.1 p11・J.3.9）。
- **ハードウェアレジスタやファイル・通信のフォーマットを、ビットフィールドで表さない**。シフトとマスク（3 章）で、決まったビット位置を扱う。
- 幅 0 の名前の無いフィールド（`unsigned : 0;`）は、次のフィールドを次の単位に置く指示。

---

## 7. 判断の型

| 状況 | 判断 |
| --- | --- |
| 構造体を関数に渡す | 小さければ値渡し、大きければポインタ（変更しないなら `const`） |
| 構造体を比べる | メンバーごとに比べる。`memcmp` と `==` は使わない |
| メモリを節約したい | メンバーを大きい整列の順に並べる。`pack` は非標準で、遅い・危ない |
| 長さが決まらない末尾の配列 | 柔軟な配列メンバー（`malloc(sizeof *s + n * …)`） |
| いくつかの型のうち1つを持つ | タグ付き共用体（タグで分岐） |
| 意味のある整数の定数の組 | `enum`（接頭辞を付ける）。値の範囲は自分で検査する |
| 複雑な型に名前を付ける | `typedef`。関数ポインタは特に |
| ハードウェア・ファイルのビット配置 | ビットフィールドでなく、シフトとマスク |

## 8. 落としやすい点

1. **構造体の代入・値渡しは全コピー**。呼び出し元は変わらない。
2. **`sizeof(struct)` はメンバーの和ではない**。パディング。並べ方を変えると変わる。
3. **構造体を `==` で比べられない**。`memcmp` はパディングで外れる。
4. **共用体は最後に書いたメンバーだけ**を有効なものとして扱う。タグで管理する。
5. **列挙定数は `int`**。列挙型の変数に範囲外の値も入る。**名前が外側のスコープに入る**。
6. **`typedef` は別名**で、新しい型ではない。`typedef int meters; typedef int feet;` は互換で、取り違えても警告されない。
7. **ビットフィールドは処理系依存**（並び・符号・単位）。
8. **`p->x++`** は `(p->x)++`。**`free` の前に `next` を退避**。
9. **構造体の中に自分自身は置けない**（ポインタなら可）。
10. 柔軟な配列メンバーは、**構造体の最後の1つだけ**。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 構造体の代入・値渡しは全メンバーのコピー。`->` は `(*p).x` | C17 6.5.16.1・6.5.2.3 p4。実行：1節の例 |
| 指示付き初期化子（C99）と複合リテラル | C17 6.7.9・6.5.2.5／N3220 6.7.11・6.5.3.6。実行：1節の例 |
| 構造体のメンバーは宣言順に並ぶ。パディングの量は処理系定義 | C17 6.7.2.1 p15・J.3.9。実行：2節の例（12 と 8、オフセット 0・4・8） |
| `offsetof`（`<stddef.h>`）、`_Alignof`（C11）。C23 は `alignof` がキーワード | C17 7.19・6.5.3.4／N3220 6.4.1。実行：2節の例（4 と 8） |
| 柔軟な配列メンバー（C99）は構造体の大きさに含まれない | C17 6.7.2.1 p18。実行：3-1 の例（`sizeof *b` は 8） |
| 共用体は最大のメンバーの大きさ。別メンバーで読むと表現を読み替える | C17 6.7.2.1 p16・6.5.2.3 p3（脚注）。実行：4節の例（`3f800000`、大きさ 4） |
| 列挙定数は `int`。値を省くと前の値 + 1。列挙型は処理系定義の整数型 | C17 6.7.2.2 p3・p4。実行：5節の例（0・5・6、`sizeof(enum color)` は 4） |
| C23 の列挙の基底型の指定。`int` に収まらない定数も可 | N3220 6.7.3.3。実行：`-std=c23` の例（1・8・10000000000） |
| ビットフィールドの並び・符号・単位は処理系定義。アドレスは取れない | C17 6.7.2.1 p5・p11・J.3.9。実行：6節の例（`9` が 1 に巻き戻り、`sizeof` は 4） |
| 符号なしのビットフィールドは 2^N を法とする | C17 6.2.6.1・6.3.1.3 p2。実行：6節の例 |
