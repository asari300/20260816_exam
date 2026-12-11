# 取り上げる項目と原稿の対応

この教材には公式の出題範囲が無い。**項目名と配分は教材独自**（`exam.yaml` の `weight` も同じ。公式の比率ではない）。
認定試験（C++ Institute を含む）の名称・出題範囲・サンプル問題は見ておらず、使っていない。
理論書の節は `content/theory/NN-*.md` の見出し番号。**カード列は、カード作成者がカードIDを埋める**（空欄が穴）。
目標枚数は weight に比例（合計 250）。「計画」は項目ごとの目安（択一と穴埋めの合計）。

**カード作成者への注意（先に `logs/work/2026-12-11-add-cpp.md` を読むこと）**: `[[` は穴埋めの記法なので、C++ の属性（`nodiscard` など）や `[[`・二重の添字をカードの本文に直接書かない（コードは必ず ``` で囲む）。コードに `$` を書かない。

| 章（field） | weight | 目標 | 項目 | 節 | 計画 | カード |
| --- | ---: | ---: | --- | --- | ---: | --- |
| 01-build ビルドと C との違い | 6 | 15 | `__cplusplus`・`-std=`・既定の版（`gnu++17`） | 1 | 2 | S-BLD-001 |
| | | | 機能の対応版（言語・ライブラリ）と機能テストマクロ、`std::print` は C++23 | 1-1 | 3 | S-BLD-002, Z-BLD-001 |
| | | | 名前空間・`using`・無名名前空間・曖昧な呼び出し・ADL | 2・2-1 | 3 | S-BLD-003, S-BLD-004, Z-BLD-002, Z-BLD-003 |
| | | | `iostream`・`endl`・入力の失敗状態 | 3・3-1 | 2 | S-BLD-005, Z-BLD-004 |
| | | | `std::format`・`std::print`・`printf` に `std::string` | 3-2 | 2 | S-BLD-006 |
| | | | C では通るが C++ では通らないもの（`void *`・`f()`・キーワード・`'a'`・`goto`・`enum`・VLA） | 4 | 1 | S-BLD-007, Z-BLD-005 |
| | | | 宣言と定義・ODR・`inline`・`multiple definition` | 5-1・5-2 | 1 | S-BLD-008, Z-BLD-006 |
| | | | `const` と `inline` 変数・`undefined reference`・`extern "C"` | 5-3〜5-5 | 1 | Z-BLD-007 |
| 02-types 型と初期化 | 8 | 20 | 初期化の種類・未初期化の読み取り | 1 | 3 | S-TYP-003 |
| | | | `{}` と `initializer_list`（`vector`・`string`・`auto`） | 1-1 | 3 | S-TYP-001, S-TYP-002, Z-TYP-002 |
| | | | 最も困った構文解析 | 1-2 | 2 | S-TYP-004, Z-TYP-009 |
| | | | 縮小変換（g++ と clang++ の差） | 2 | 3 | S-TYP-005, Z-TYP-001 |
| | | | `auto`・`decltype`・`decltype(auto)`・`vector<bool>` | 3 | 4 | S-TYP-006, S-TYP-007, S-TYP-008, Z-TYP-003, Z-TYP-004 |
| | | | 型の大きさ（LP64）・`enum class`・`nullptr`・`NULL` | 4・4-1 | 2 | S-TYP-009, Z-TYP-005, Z-TYP-006, Z-TYP-010 |
| | | | キャスト | 5 | 1 | S-TYP-011 |
| | | | `const`・`constexpr`・`constinit`・`consteval` | 6 | 2 | S-TYP-010, Z-TYP-007, Z-TYP-008 |
| 03-ref 参照と関数 | 8 | 20 | 参照の性質（初期化・付け替え不可）・const 参照の延命 | 1 | 3 | S-REF-001, S-REF-002, Z-REF-001 |
| | | | 引数の渡し方・値渡しのコピー・コピー省略 | 1-1 | 3 | S-REF-003, Z-REF-009, Z-REF-010 |
| | | | ぶら下がり参照 | 1-2 | 3 | S-REF-004, Z-REF-007 |
| | | | オーバーロード解決（昇格・変換・あいまい） | 2 | 3 | S-REF-005, S-REF-006, Z-REF-008 |
| | | | 既定引数 | 2-1 | 2 | S-REF-007, Z-REF-006 |
| | | | 配列引数と配列への参照 | 3 | 1 | Z-REF-002 |
| | | | 引数の評価順序（未規定）・`<<` の順序 | 4 | 2 | S-REF-008, S-REF-009, Z-REF-003 |
| | | | 構造化束縛 | 5 | 1 | S-REF-010, Z-REF-004 |
| | | | 演算子オーバーロード | 6 | 1 | S-REF-011 |
| | | | `nodiscard` | 7 | 1 | Z-REF-005 |
| 04-class クラスと RAII | 9 | 23 | `struct` と `class`・アクセス・`this`・`const` メンバ関数・`mutable`・`static` メンバ | 1 | 4 | S-CLS-005, S-CLS-006, S-CLS-012, Z-CLS-001, Z-CLS-006, Z-CLS-009, Z-CLS-010 |
| | | | メンバ初期化子リスト・初期化の順序・委譲 | 2 | 4 | S-CLS-001, S-CLS-004, Z-CLS-002, Z-CLS-005 |
| | | | `explicit`・`= delete` | 2-1 | 2 | S-CLS-007, S-CLS-008, Z-CLS-003, Z-CLS-004 |
| | | | デストラクタの呼ばれる順序 | 3 | 3 | S-CLS-002, Z-CLS-011 |
| | | | 例外とスタックの巻き戻し | 3-1 | 2 | S-CLS-003, Z-CLS-008 |
| | | | RAII・コンストラクタが例外を出したとき | 4 | 5 | S-CLS-009, S-CLS-011, Z-CLS-007 |
| | | | `new`・`delete`・`new[]` と `delete[]` | 5 | 3 | S-CLS-010 |
| 05-special 特殊メンバ関数・コピーとムーブ | 10 | 25 | 6 つの特殊メンバ関数と暗黙の生成規則 | 1 | 5 | S-SPC-001, S-SPC-002, S-SPC-013, Z-SPC-011 |
| | | | 浅いコピーと二重解放 | 2 | 3 | S-SPC-003, Z-SPC-009 |
| | | | 0／3／5 の規則・自己代入 | 2-1 | 4 | S-SPC-004, Z-SPC-001, Z-SPC-010 |
| | | | 左辺値・右辺値・名前つき右辺値参照 | 3 | 3 | S-SPC-005, Z-SPC-003 |
| | | | `std::move` は動かさない・`const` へは効かない・ムーブ後の状態 | 3 | 4 | S-SPC-006, S-SPC-011, S-SPC-012, Z-SPC-002, Z-SPC-004, Z-SPC-005, Z-SPC-012 |
| | | | `return std::move` | 3-1 | 2 | S-SPC-007, Z-SPC-006 |
| | | | コピー省略（C++17 の義務と任意） | 4 | 2 | S-SPC-008, Z-SPC-007 |
| | | | `noexcept` と `vector` の再配置 | 5 | 2 | S-SPC-009, S-SPC-010, Z-SPC-008 |
| 06-inherit 継承と仮想関数 | 8 | 20 | 仮想関数と非仮想関数・構築と破棄の順序 | 1 | 4 | S-INH-001, S-INH-002 |
| | | | `override`・`final`・純粋仮想関数 | 1・1-1 | 3 | S-INH-003, Z-INH-001, Z-INH-002, Z-INH-003 |
| | | | 仮想デストラクタ | 2 | 4 | S-INH-004, Z-INH-004 |
| | | | スライシング | 3 | 3 | S-INH-005, Z-INH-005 |
| | | | コンストラクタ中の仮想呼び出し | 4-1 | 2 | S-INH-006, Z-INH-006 |
| | | | 仮想関数の既定引数 | 4-2 | 1 | S-INH-007, Z-INH-007 |
| | | | 名前の隠蔽と `using` | 4-3 | 1 | S-INH-008, Z-INH-008 |
| | | | `dynamic_cast`・多重継承 | 5・5-1 | 2 | S-INH-009, S-INH-010, Z-INH-009, Z-INH-010, Z-INH-011 |
| 07-template テンプレート | 9 | 22 | 関数テンプレートと推論・衝突 | 1 | 3 | S-TPL-003, S-TPL-010, Z-TPL-008 |
| | | | 推論の規則（値・`T &`・`T &&`） | 1-1 | 4 | S-TPL-001, S-TPL-002 |
| | | | 転送参照と `std::forward` | 1-2 | 3 | Z-TPL-001, Z-TPL-002 |
| | | | クラステンプレート・CTAD・部分特殊化・完全特殊化 | 2 | 3 | S-TPL-009, S-TPL-004, Z-TPL-006, Z-TPL-009 |
| | | | 関数の特殊化とオーバーロード | 2 | 2 | S-TPL-004, Z-TPL-003 |
| | | | 可変引数・畳み込み式 | 2-1 | 2 | S-TPL-008, Z-TPL-007 |
| | | | `if constexpr` | 3 | 1 | S-TPL-005, Z-TPL-004 |
| | | | concepts と `requires` | 4 | 2 | S-TPL-006, S-TPL-007, Z-TPL-005, Z-TPL-010 |
| | | | 整数昇格・`typename` | 5 | 2 | Z-TPL-011 |
| 08-container STL コンテナ | 10 | 25 | `vector` の容量・`reserve`・`emplace_back` | 1 | 4 | S-CTN-001, Z-CTN-009, Z-CTN-012 |
| | | | `at()` と `[]`・`-O0` の検査 | 1-1 | 3 | S-CTN-010, Z-CTN-006 |
| | | | 無効化規則（`vector`・`deque`・`list`・`map`・`unordered_map`・`string`） | 2 | 6 | S-CTN-001, Z-CTN-001 |
| | | | `erase` とループ・範囲 `for` のコピー | 2 | 2 | S-CTN-002, S-CTN-006, Z-CTN-002 |
| | | | `string`・`find`・`npos`・`+` | 3 | 3 | S-CTN-011, Z-CTN-013 |
| | | | `string_view` のぶら下がり | 3 | 2 | S-CTN-012 |
| | | | `array` | 4 | 1 | Z-CTN-011 |
| | | | `map` の `operator[]`・`contains`・`try_emplace` | 4 | 3 | S-CTN-004, S-CTN-013, Z-CTN-005 |
| | | | `unordered_map`・計算量・走査順 | 4 | 1 | S-CTN-005 |
| 09-algo イテレータとアルゴリズム | 8 | 20 | 半開区間・`end`・イテレータの種類 | 1 | 3 | S-ALG-002, S-CTN-007, Z-ALG-001, Z-CTN-007 |
| | | | 標準アルゴリズム（`find`・`sort`・`accumulate`・`lower_bound`） | 2 | 4 | S-ALG-001, S-ALG-003, Z-ALG-002, Z-ALG-003 |
| | | | 比較関数の条件 | 2-1 | 2 | S-ALG-004, S-CTN-009, Z-ALG-004, Z-CTN-010 |
| | | | `remove` と erase-remove・`std::erase` | 3 | 4 | S-ALG-005, S-ALG-011, S-CTN-003, Z-ALG-005, Z-ALG-006, Z-ALG-011, Z-CTN-003, Z-CTN-004 |
| | | | コピー先の大きさ・`back_inserter` | 3-1 | 2 | S-ALG-006, Z-ALG-007 |
| | | | ranges・views・射影・パイプ | 4 | 3 | S-ALG-009, S-ALG-010, Z-ALG-008, Z-ALG-009 |
| | | | `ranges::to`・遅延評価・`dangling` | 4・4-1 | 2 | S-ALG-007, S-ALG-008, Z-ALG-010 |
| 10-smartptr スマートポインタと所有権 | 9 | 22 | 所有者と観察者 | 1 | 3 | S-PTR-010, Z-PTR-001, Z-PTR-011 |
| | | | `unique_ptr`・`make_unique`・移動・デリータ・大きさ | 2 | 6 | S-PTR-001, S-PTR-002, S-PTR-008, S-PTR-009, Z-PTR-002, Z-PTR-003, Z-PTR-008, Z-PTR-009 |
| | | | `shared_ptr`・`weak_ptr`・参照カウント・`make_shared` | 3 | 5 | S-PTR-003, S-PTR-004, S-PTR-011, Z-PTR-004, Z-PTR-006, Z-PTR-010 |
| | | | 循環参照とリーク | 3-1 | 3 | S-PTR-005, Z-PTR-005 |
| | | | 同じ生ポインタから 2 つの `shared_ptr` | 3-2 | 2 | S-PTR-006, Z-PTR-007 |
| | | | 多態とスマートポインタ | 4 | 3 | S-PTR-007, S-INH-004 |
| 11-lambda ラムダ・関数オブジェクト・constexpr | 8 | 20 | 関数オブジェクトとラムダ・関数ポインタへの変換 | 1 | 3 | S-LMB-006, Z-LMB-001, Z-LMB-006 |
| | | | キャプチャの種類・`mutable`・初期化つき | 2 | 5 | S-LMB-001, S-LMB-002, S-LMB-004, Z-LMB-002, Z-LMB-004 |
| | | | ぶら下がるキャプチャ・`[=]` と `this` | 2-1 | 3 | S-LMB-003, Z-LMB-003, Z-LMB-010 |
| | | | ジェネリックラムダ | 2 | 1 | S-LMB-005, Z-LMB-005 |
| | | | `std::function` | 3 | 3 | S-LMB-007, Z-LMB-007 |
| | | | `constexpr` 関数・`consteval` | 4 | 3 | S-LMB-008, S-LMB-009, Z-LMB-008, Z-LMB-009 |
| | | | コンパイル時評価と未定義動作 | 4-1 | 2 | S-LMB-010 |
| 12-error 例外と未定義動作・安全な書き方 | 7 | 18 | 例外・`catch` の順序・参照で捕まえる・`throw;` | 1 | 4 | S-ERR-001, S-ERR-002, S-ERR-003, Z-ERR-001, Z-ERR-002, Z-ERR-003 |
| | | | `noexcept`・`std::terminate`・デストラクタの例外 | 1-1 | 3 | S-ERR-004, S-ERR-005, Z-ERR-004, Z-ERR-005 |
| | | | 例外安全の保証・`optional`・`expected` | 1-2・1-3 | 2 | Z-ERR-006, Z-ERR-010 |
| | | | 未定義・処理系定義・未規定・不適格の区別 | 2 | 3 | S-ERR-006, Z-ERR-007, Z-ERR-008 |
| | | | サニタイザ（ASan・UBSan・`vptr`） | 2-1 | 2 | S-ERR-007, Z-ERR-009 |
| | | | 最適化と未定義動作・評価順序 | 2-2 | 2 | S-ERR-008, S-ERR-009 |
| | | | 警告オプション | 3 | 1 | Z-ERR-011 |
| | | | 安全な書き方のまとめ | 4 | 1 | |

## 穴埋めの差し替え（出し直した話題）

表の「カード」列の穴埋め id は維持したが、択一と同じ規則を答えにしていたもの 52 枚は、同じ章の別の規則に差し替えた（下の表。表の「項目」の説明と一致しないものがある）。項目と id の対応は、この表を優先する。

| id | 話題 |
| --- | --- |
| Z-TYP-002 | signed char, 整数変換, C++20 |
| Z-TYP-003 | char8_t, u8, C++20 |
| Z-TYP-004 | std::to_underlying, enum class, C++23 |
| Z-REF-001 | 三方比較演算子, operator<=>, C++20 |
| Z-REF-003 | 出力引数, 参照渡し |
| Z-REF-008 | sizeof, 配列引数, 警告 |
| Z-REF-009 | 演算子の再定義, 短絡評価 |
| Z-REF-010 | ぶら下がり参照, 警告, -Wreturn-local-addr |
| Z-CLS-002 | const メンバ関数, const 参照 |
| Z-CLS-007 | const メンバ, 参照メンバ, 初期化子リスト |
| Z-CLS-011 | malloc, コンストラクタ |
| Z-SPC-001 | 0/3/5 の規則, 特殊メンバ関数 |
| Z-SPC-003 | 暗黙のムーブ, return, C++20 |
| Z-SPC-004 | 値カテゴリ, prvalue, xvalue |
| Z-SPC-005 | 左辺値, アドレス |
| Z-SPC-008 | return, データメンバ, 暗黙のムーブ |
| Z-SPC-011 | 特殊メンバ関数, 既定コンストラクタ |
| Z-INH-004 | 純粋仮想デストラクタ, 定義 |
| Z-INH-006 | アクセス指定, 仮想関数, private |
| Z-INH-007 | RTTI, -fno-rtti, typeid |
| Z-INH-009 | 純粋仮想関数, コンストラクタ, 未定義動作 |
| Z-TPL-003 | 整数昇格, auto, テンプレート |
| Z-TPL-004 | テンプレート引数の推論, 既定引数 |
| Z-TPL-006 | CTAD, 集成体, C++20 |
| Z-TPL-007 | クラステンプレート, 転送参照, 右辺値参照 |
| Z-TPL-008 | 非型テンプレート引数 |
| Z-TPL-010 | SFINAE, std::enable_if |
| Z-CTN-001 | イテレータの無効化, deque |
| Z-CTN-002 | イテレータの無効化, unordered_map, 再ハッシュ |
| Z-CTN-004 | イテレータの無効化, list, map |
| Z-CTN-005 | イテレータの無効化, vector, insert |
| Z-CTN-006 | コンテナアダプタ, stack, queue |
| Z-CTN-007 | string, 文字列リテラル, operator+ |
| Z-CTN-008 | 範囲 for, auto, コピー |
| Z-CTN-010 | std::string, starts_with, contains |
| Z-CTN-013 | unordered_map, 計算量 |
| Z-ALG-001 | std::sort, stable_sort, 安定 |
| Z-ALG-002 | イテレータカテゴリ, 連続イテレータ, C++20 |
| Z-ALG-006 | イテレータカテゴリ, forward_list |
| Z-ALG-011 | ranges, views::filter, const |
| Z-PTR-002 | unique_ptr, デリータ |
| Z-PTR-007 | enable_shared_from_this, shared_ptr |
| Z-PTR-009 | 値渡し, 引数の破棄, 処理系定義 |
| Z-PTR-010 | shared_ptr, データ競合, スレッド |
| Z-PTR-011 | RAII |
| Z-LMB-004 | this, [*this], C++17 |
| Z-LMB-006 | キャプチャ, 自動変数, static |
| Z-LMB-007 | std::function, bad_function_call |
| Z-LMB-008 | constexpr, inline |
| Z-LMB-009 | if consteval, C++23 |
| Z-ERR-001 | std::expected, C++23 |
| Z-ERR-002 | 安全な書き方, std::span, C++20 |
| Z-ERR-003 | 例外安全, 基本保証 |
| Z-ERR-004 | 不適格, ill-formed |
| Z-ERR-005 | std::exception, what |
| Z-ERR-008 | function-try-block, 再送出 |

## 積み残し（カードが無い、または一部だけの項目）

- 07 の「整数昇格」: Z-TPL-003 で問う（`char` の和は `int`、`auto` の戻り値）。
- 08 の「無効化規則」: Z-CTN-001（`deque`）・Z-CTN-002（`unordered_map` の再ハッシュ）・Z-CTN-004（`list`・`map`）・Z-CTN-005（`vector` の `insert`）で問う。
- 12 の「`expected`」は Z-ERR-001、「安全な書き方のまとめ」は Z-ERR-002（`std::span`）で問う。
- 01 の機能テストマクロ、06 の `final` の挙動（穴埋めで名前を問うのみ）、03 の配列への参照（`sizeof` の警告の穴埋めのみ）は薄い。
