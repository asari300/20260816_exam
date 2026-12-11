# C++（基礎〜中級） 学習教材（Markdown版）

範囲を自分で決めて作成した理論とオリジナル問題。

HTML版は `../../../../site/cpp-basic/index.html`、Ankiデッキは `../../../../dist/cpp-basic/` にある。

## 目次

- [公式集](00-formulas.md)
- [ビルドと C との違い（名前空間・iostream・-std=・ODR）](01-build.md) — C++ の版と -std=、コンパイラごとの対応状況、名前空間、iostream と printf と std::format、C では通るが C++ では通らないもの、宣言と定義と一つの定義規則（ODR）、extern "C"
- [型と初期化（一様初期化・auto・縮小変換・const と constexpr）](02-types.md) — 初期化の種類（コピー・直接・リスト・値・既定）、未初期化、縮小変換、最も困った構文解析、auto と decltype、enum class と nullptr、キャスト、const と constexpr
- [参照と関数（参照・オーバーロード・既定引数・演算子オーバーロード）](03-ref.md) — 左辺値参照と const 参照、引数の渡し方、ぶら下がり参照、オーバーロード解決、既定引数、配列への参照、引数の評価順序、構造化束縛、演算子オーバーロード、nodiscard
- [クラスと RAII（コンストラクタ・デストラクタ・アクセス・メンバ初期化子）](04-class.md) — struct と class、アクセス指定、メンバ初期化子と初期化の順序、explicit と delete、デストラクタと破棄の順序、RAII、new と delete、static メンバと const メンバ関数
- [特殊メンバ関数・コピーとムーブ（0／3／5 の規則・std::move・コピー省略）](05-special.md) — 6 つの特殊メンバ関数と暗黙の生成規則、浅いコピーの二重解放、0／3／5 の規則、左辺値と右辺値、std::move は動かさないこと、ムーブ後の状態、コピー省略、noexcept と vector の再配置
- [継承と仮想関数（virtual デストラクタ・override／final・スライシング）](06-inherit.md) — 公開継承と構築・破棄の順序、仮想関数と動的束縛、override と final、純粋仮想関数と抽象クラス、virtual デストラクタ、スライシング、コンストラクタ中の仮想呼び出し、名前の隠蔽、dynamic_cast、多重継承
- [テンプレート（関数・クラス・推論・特殊化・concepts の入口）](07-template.md) — 関数テンプレートとクラステンプレート、テンプレート引数の推論と転送参照、特殊化（完全・部分）、可変引数と畳み込み式、if constexpr、std::forward、concepts と requires、依存名と typename、型の昇格
- [STL コンテナ（vector・string・array・map・unordered_map・set と無効化規則）](08-container.md) — vector の容量と添字検査、イテレータ・参照・ポインタの無効化規則、string と string_view、array、map と unordered_map と set、operator[] が挿入する罠、範囲 for のコピー、計算量
- [イテレータとアルゴリズム（範囲・erase-remove・ranges の入口）](09-algo.md) — イテレータの種類と半開区間、標準アルゴリズム、remove が消さないこと、erase-remove と std::erase、コピー先の大きさ、比較関数の条件、ranges と views と射影、遅延評価とぶら下がりの防止
- [スマートポインタと所有権（unique_ptr・shared_ptr・weak_ptr・make_*）](10-smartptr.md) — 所有者と観察者、unique_ptr とムーブ、shared_ptr と参照カウント、weak_ptr による循環の解消、make_unique と make_shared、同じ生ポインタから 2 つの shared_ptr を作る誤り、カスタムデリータ、多態とデストラクタ
- [ラムダ・関数オブジェクト・constexpr（キャプチャ・std::function・コンパイル時計算）](11-lambda.md) — 関数オブジェクトとラムダ式、キャプチャ（値・参照・初期化つき・this）、ぶら下がるキャプチャ、ジェネリックラムダ、std::function、constexpr と consteval、コンパイル時の未定義動作の検出
- [例外と未定義動作・安全な書き方（例外・noexcept・サニタイザ・警告）](12-error.md) — 例外の投げ方と捕まえ方、値で捕まえる誤り、throw と throw e の違い、noexcept と std::terminate、デストラクタの例外、optional と expected、未定義・処理系定義・未規定・不適格、サニタイザと警告、最適化と未定義動作

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
