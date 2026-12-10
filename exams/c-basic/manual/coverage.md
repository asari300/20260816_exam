# 取り上げる項目と原稿の対応

この教材には公式の出題範囲が無い。**項目名と配分は教材独自**（`exam.yaml` の `weight` も同じ。公式の比率ではない）。
項目を選ぶ参考に、CLE-10-01 の公開されている出題範囲（トピックの選び方だけ）を読んだが、文は写していない。
理論書の節は `content/theory/NN-*.md` の見出し番号。**カード列は、カード作成者がカードIDを埋める**（空欄が穴）。
目標枚数は weight に比例（合計約 250）。

**カード作成者への注意（先に `logs/work/2026-12-11-add-c.md` を読むこと）**: `[[` は穴埋めの記法なので、C23 の属性 `[[…]]` や二重の添字 `a[b[0]]` のような `[[` をカードの本文に直接書かない（コードは必ず ``` で囲む）。

| 章（field） | weight | 目標 | 項目 | 節 | カード |
| --- | ---: | ---: | --- | --- | --- |
| 01-build プログラムの構造とビルド | 8 | 20 | `main` の形・終了コード（`return`・`exit`・`argc`） | 1 | S-BLD-003 S-BLD-004 Z-BLD-001 Z-BLD-009 |
| | | | 翻訳段階・翻訳単位・宣言と定義、コンパイルエラーとリンクエラー（`undefined reference`・`multiple definition`） | 2 | S-BLD-005 S-BLD-006 Z-BLD-002 Z-BLD-003 Z-BLD-010 |
| | | | `#include`・`#define`・マクロの落とし穴（括弧・副作用） | 3-1・3-2 | S-BLD-001 S-BLD-002 |
| | | | `#`・`##`・可変引数マクロ・`__VA_OPT__`（C23） | 3-3 | S-BLD-009 S-BLD-010 Z-BLD-004 Z-BLD-005 |
| | | | 条件付きコンパイル・`__STDC_VERSION__`・`#elifdef`・`__has_include`・`#embed`（C23） | 3-4 | S-BLD-007 S-BLD-008 Z-BLD-006 Z-BLD-007 Z-BLD-011 Z-BLD-012 |
| | | | 予約された識別子・C23 のキーワード | 4 | S-BLD-011 S-BLD-012 Z-BLD-008 |
| 02-types 型と値 | 10 | 25 | 整数型の大きさ・`<limits.h>`・`<stdint.h>`・`PRId32` | 1 | S-TYP-001 S-TYP-013 Z-TYP-001 Z-TYP-002 Z-TYP-003 |
| | | | 符号なしの巻き戻りと符号付きのオーバーフロー、範囲外の変換 | 2 | S-TYP-002 S-TYP-003 S-TYP-004 Z-TYP-004 Z-TYP-005 |
| | | | `char` の符号・`'a'` の型・`isalpha` の引数 | 3 | S-TYP-005 S-TYP-006 S-TYP-015 Z-TYP-006 Z-TYP-007 |
| | | | リテラルの型（サフィックス・10進と16進）・2進リテラル（C23） | 4 | S-TYP-007 S-TYP-014 Z-TYP-012 |
| | | | 浮動小数点の誤差・`NaN`・無限大・整数への変換 | 5 | S-TYP-008 S-TYP-009 S-TYP-010 Z-TYP-008 Z-TYP-009 |
| | | | `_Bool`・`bool`（C23 でキーワード） | 6 | S-TYP-011 Z-TYP-010 |
| | | | `const`・`constexpr`・`typeof`・`auto`（C23） | 7 | S-TYP-012 Z-TYP-011 Z-TYP-013 |
| 03-expr 演算子と式 | 10 | 25 | 優先順位・結合性（`&` と `==`、シフトと加減算） | 1 | S-EXP-001 S-EXP-011 S-EXP-014 |
| | | | `*p++`・`(*p)++`・`*++p`・`++*p` | 1-1 | S-EXP-002 |
| | | | 整数の `/` と `%`（負の数） | 2 | S-EXP-003 S-EXP-015 Z-EXP-001 Z-EXP-002 |
| | | | 整数昇格・通常の算術変換・符号付きと符号なしの比較 | 3-1〜3-3 | S-EXP-004 S-EXP-005 Z-EXP-003 Z-EXP-004 |
| | | | 評価順序（未規定）・同じ変数の2回の変更（未定義）・短絡評価 | 4・4-1 | S-EXP-006 S-EXP-007 Z-EXP-005 Z-EXP-006 |
| | | | `=` と `==` | 4-2 | S-EXP-012 |
| | | | ビット演算・シフトの未定義と処理系定義 | 5 | S-EXP-008 S-EXP-009 Z-EXP-008 Z-EXP-010 Z-EXP-011 |
| | | | `sizeof` の評価・コンマ演算子・複合代入 | 6 | S-EXP-010 Z-EXP-007 |
| | | | `ckd_add` など（C23） | 7 | S-EXP-013 Z-EXP-009 |
| 04-control 制御構造 | 7 | 18 | 真偽・ぶら下がり else | 1・1-1 | S-CTL-001 Z-CTL-001 Z-CTL-002 |
| | | | `switch`・fallthrough・`[[fallthrough]]`（C23）・`case` の直後の宣言 | 2 | S-CTL-002 S-CTL-003 S-CTL-010 Z-CTL-003 Z-CTL-007 |
| | | | `for`・`while`・`do`・`break`・`continue` | 3 | S-CTL-007 S-CTL-008 S-CTL-009 Z-CTL-004 Z-CTL-005 |
| | | | 浮動小数点のループ・符号なしの逆順ループ・空の本体 | 3-1 | S-CTL-004 S-CTL-005 S-CTL-006 Z-CTL-006 Z-CTL-009 |
| | | | `goto` による後始末 | 4 | Z-CTL-008 |
| 05-func 関数 | 8 | 20 | プロトタイプ・`f()` と `f(void)`（C23 で変更） | 1 | S-FUN-003 S-FUN-011 Z-FUN-001 |
| | | | 値渡し・ポインタ引数・配列引数の `sizeof` | 2・2-1 | S-FUN-001 S-FUN-002 Z-FUN-002 Z-FUN-003 |
| | | | `return` 忘れ・ローカル変数のアドレス | 3 | S-FUN-004 S-FUN-005 Z-FUN-004 |
| | | | 再帰 | 4 | S-FUN-007 Z-FUN-010 |
| | | | 関数内の `static` | 5 | S-FUN-006 Z-FUN-005 |
| | | | `inline`・`static inline` | 6 | S-FUN-008 Z-FUN-006 |
| | | | `<stdarg.h>`・可変個引数の昇格 | 7 | S-FUN-009 Z-FUN-007 Z-FUN-008 |
| | | | `[[noreturn]]`（C23） | 8 | S-FUN-010 Z-FUN-009 |
| 06-array 配列と文字列 | 9 | 23 | 初期化（部分・指示付き・`{0}`・`{}` C23）・配列の代入と比較 | 1 | S-ARR-001 S-ARR-011 Z-ARR-006 |
| | | | 範囲外アクセス（未定義） | 1-1 | S-ARR-004 Z-ARR-001 |
| | | | 配列の減衰・`&a`・`sizeof` | 2-1 | S-ARR-002 S-ARR-003 Z-ARR-002 |
| | | | 多次元配列・VLA | 3 | S-ARR-005 S-ARR-006 Z-ARR-010 |
| | | | `'\0'` と必要な大きさ・`char s[]` と `char *p`・リテラルの書き換え | 4 | S-ARR-007 S-ARR-008 Z-ARR-003 |
| | | | `strncpy`・`strcpy`・`snprintf`・`memcpy` と `memmove`・`strcmp` | 4-1・4-2 | S-ARR-009 S-ARR-010 S-ARR-013 S-ARR-014 Z-ARR-004 Z-ARR-005 |
| | | | `strtol` と `atoi` | 4-3 | S-ARR-012 Z-ARR-007 Z-ARR-008 |
| | | | `strdup`（C23） | 5 | Z-ARR-009 |
| 07-pointer ポインタ | 11 | 28 | `&`・`*`・`int *a, b`・`NULL`・宣言の読み方 | 1・1-1 | S-PTR-001 S-PTR-002 Z-PTR-001 Z-PTR-002 |
| | | | ポインタ算術・範囲 | 2 | S-PTR-003 S-PTR-015 Z-PTR-003 Z-PTR-004 |
| | | | ポインタのポインタ・出力引数 | 3 | S-PTR-004 |
| | | | `const` の位置 | 4 | S-PTR-005 S-PTR-006 Z-PTR-005 |
| | | | `void *` | 5 | S-PTR-007 S-PTR-014 Z-PTR-006 Z-PTR-013 |
| | | | 関数ポインタ・`qsort`・比較関数 | 6・6-1 | S-PTR-008 S-PTR-009 S-PTR-010 Z-PTR-007 Z-PTR-008 |
| | | | `NULL`・`nullptr`（C23）・空ポインタの参照 | 7 | S-PTR-011 S-PTR-012 Z-PTR-009 Z-PTR-010 |
| | | | ぶら下がりポインタ | 8 | Z-PTR-014 |
| | | | strict aliasing・`memcpy`・`restrict` | 9 | S-PTR-013 Z-PTR-011 Z-PTR-012 |
| 08-malloc 動的メモリ | 8 | 20 | `malloc`・`calloc`・`realloc`・`free` と戻り値の検査・`sizeof *p` | 1 | S-MEM-001 Z-MEM-002 Z-MEM-004 Z-MEM-010 |
| | | | `malloc(0)`・乗算のオーバーフロー | 1 | S-MEM-003 S-MEM-004 Z-MEM-001 Z-MEM-003 |
| | | | `realloc` の安全な書き方・伸びる配列 | 2・2-1 | S-MEM-002 S-MEM-009 Z-MEM-005 Z-MEM-008 Z-MEM-011 |
| | | | 解放後の使用・二重解放・ヒープの範囲外・リーク | 3-1〜3-4 | S-MEM-005 S-MEM-006 S-MEM-007 S-MEM-008 S-MEM-011 Z-MEM-006 Z-MEM-007 Z-MEM-009 |
| | | | 所有権 | 4 | S-MEM-010 |
| 09-struct 構造体・共用体・列挙・typedef | 8 | 20 | 構造体の初期化・代入・値渡し・`->` | 1 | S-STC-001 S-STC-002 S-STC-004 Z-STC-001 Z-STC-011 |
| | | | パディング・`offsetof`・`_Alignof`/`alignof` | 2 | S-STC-003 Z-STC-002 Z-STC-003 Z-STC-004 |
| | | | 自己参照・連結リスト・柔軟な配列メンバー | 3・3-1 | S-STC-005 Z-STC-005 Z-STC-012 |
| | | | 共用体・タグ付き共用体 | 4 | S-STC-006 S-STC-007 Z-STC-006 |
| | | | 列挙（`int`・範囲外・基底型 C23）・`typedef` | 5 | S-STC-008 S-STC-009 S-STC-010 Z-STC-007 Z-STC-008 Z-STC-009 |
| | | | ビットフィールド | 6 | S-STC-011 S-STC-012 Z-STC-010 |
| 10-linkage 記憶域期間・結合・スコープ・ヘッダ | 7 | 18 | スコープ・名前の隠蔽 | 2 | S-LNK-002 S-LNK-008 Z-LNK-007 |
| | | | 記憶域期間と初期化・静的変数の初期化子 | 3 | S-LNK-001 S-LNK-007 S-LNK-009 Z-LNK-001 Z-LNK-002 Z-LNK-006 |
| | | | 外部結合・内部結合・`static` の二つの意味 | 1・4 | S-LNK-003 Z-LNK-003 |
| | | | `extern`・複数ファイルでの共有・`multiple definition` | 4-1・4-2 | S-LNK-005 S-LNK-006 Z-LNK-004 |
| | | | ヘッダに置くもの・インクルードガード | 5 | S-LNK-004 S-LNK-010 Z-LNK-005 Z-LNK-008 |
| 11-io 標準入出力とファイル | 8 | 20 | `printf` の書式・型の一致・バッファリング | 1 | S-IO-001 S-IO-002 S-IO-003 S-IO-009 S-IO-011 S-IO-012 Z-IO-004 Z-IO-009 |
| | | | `scanf` の戻り値・`&`・幅指定 | 2 | S-IO-004 Z-IO-005 |
| | | | `getchar` と `EOF`・`fgets` | 3-1・3-2 | S-IO-005 S-IO-006 S-IO-010 Z-IO-001 Z-IO-002 Z-IO-003 |
| | | | `fopen` のモード・エラーの報告・`fclose` | 4 | S-IO-007 S-IO-008 Z-IO-006 Z-IO-008 Z-IO-010 |
| | | | `feof` ループの誤り | 4-2 | Z-IO-011 |
| | | | `fread`・`fwrite`・`fseek` | 4-3 | Z-IO-012 Z-IO-007 |
| | | | `%b`（C23） | 5 | Z-IO-013 |
| 12-ub 未定義動作と安全な書き方 | 6 | 15 | 処理系定義・未規定・未定義の区別 | 1 | S-UB-007 S-UB-008 Z-UB-001 Z-UB-002 |
| | | | 未定義動作と最適化 | 2 | S-UB-009 S-UB-010 Z-UB-006 Z-UB-007 |
| | | | 代表的な未定義動作 | 3 | S-UB-001 S-UB-002 S-UB-003 S-UB-004 S-UB-005 S-UB-006 Z-UB-003 Z-UB-005 |
| | | | 警告オプション・サニタイザ | 4-1・4-2 | S-UB-011 Z-UB-004 |
| | | | `assert`・`static_assert`・オーバーフローの事前検査 | 5-1・5-2 | Z-UB-008 Z-UB-009 |
