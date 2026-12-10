# 話題の範囲と原稿の対応

この教材が扱う話題は、次の3つの和集合から決めた。いずれも **どの話題があるか** を決めるためだけに使い、説明文・項目の文章は写していない
（出題範囲の2ページは all rights reserved。取得日 2026-12-11。詳細は `sources/SOURCES.md`）。
項目の呼び名は、出題範囲の番号（Blueprint 1.5）と、**自分の言葉で付けた内容**を並べたもの。節の番号は `content/theory/NN-*.md` の見出し番号（`## 1.` など）。
**カード列は、カード作成者がカードIDを埋める**（空欄が穴）。〔補足〕の付いた記述はカードにしない。

- **PCEP-30-03**（35 項目。セクション 17/23/26/20/14 %）: https://pythoninstitute.org/pcep-exam-syllabus
- **PCAP-31-04**（42 項目。セクション 12/12/9.5/28.5/24/14 %）: https://pythoninstitute.org/pcap-exam-syllabus
- **Python チュートリアル**の章立て（3.15.3）: https://docs.python.org/3/tutorial/

項目の合計は 77 件。exam.yaml の `weight` は、この77件を章に割り当てて数えた値が出発点（01=6, 02=10, 03=7, 04=8, 05=8, 06=0, 07=6, 08=7, 09=12, 10=5, 11=2, 12=6）。
チュートリアルにしか章が無い 06 と項目の少ない 11 に手で下限を与えた。**この配分は教材の都合で、公開された比率ではない**。

## 1. PCEP-30-03 の項目 → 章

| 項目 | 内容（自分の言葉） | 章（page） | 節 | カード |
| --- | --- | --- | --- | --- |
| 1.1.1 | プログラミング言語の基本（言語と処理系・実行のしかた） | 01-model | 1 |  |
| 1.2.1 | プログラムの構造規則（式と文・キーワード・インデント・インデントの誤り） | 01-model | 2 |  |
| 1.3.1 | リテラルでデータを表す（int・float・str・bool・引用符） | 01-model | 3・5 |  |
| 1.3.2 | 変数と命名（作成・名前の束縛・識別子の妥当性） | 01-model | 2・4 |  |
| 1.4.1 | 演算子と式（算術・文字列の + と *・代入と複合代入・単項と二項・優先順位と結合・ブール・関係） | 01-model | 6 |  |
| 1.4.2 | コンソール入出力と型変換（print・input・int/float/str） | 01-model | 5 |  |
| 2.1.1 | if と if-else | 02-control | 1 |  |
| 2.1.2 | if-elif-else | 02-control | 1 |  |
| 2.1.3 | 複合条件と入れ子の条件 | 02-control | 1 |  |
| 2.2.1 | while（番兵・無限ループ・代入式 :=） | 02-control | 2 |  |
| 2.2.2 | for と in（反復可能オブジェクトの走査） | 02-control | 3 |  |
| 2.2.3 | range（開始・終了・刻み・負の刻み） | 02-control | 3 |  |
| 2.2.4 | 入れ子のループと条件の組み合わせ | 02-control | 3 |  |
| 2.2.5 | break・continue・pass | 02-control | 2 |  |
| 3.1.1 | リストの作成とアクセス（添字・スライス・コピー） | 04-collections | 2 |  |
| 3.1.2 | リストの変更・検索・整列・走査・in と len | 04-collections | 2 |  |
| 3.1.3 | 多次元リスト | 04-collections | 2 |  |
| 3.2.1 | タプル（空・1要素・入れ子・アクセス） | 04-collections | 3 |  |
| 3.3.1 | 集合（性質・追加・削除・in） | 04-collections | 4 |  |
| 3.4.1 | 辞書（作成・アクセス・追加・更新・削除・keys/values/items） | 04-collections | 5 |  |
| 3.5.1 | 文字列の構築とアクセス（エスケープ・引用符・複数行・添字・スライス・不変性・len・in） | 03-strings | 1（引用符とエスケープは 01-model の 3） |  |
| 3.5.2 | 文字列の加工（大小文字・find・split・join・strip・replace） | 03-strings | 3 |  |
| 3.5.3 | 文字列の書式化（f 文字列・format()・% 演算子） | 03-strings | 5 |  |
| 4.1.1 | 関数の定義と呼び出し | 05-functions | 1 |  |
| 4.1.2 | 戻り値（return・複数の値・暗黙の None） | 05-functions | 1 |  |
| 4.1.3 | 引数（既定値・キーワード引数・print の sep と end） | 05-functions | 2（print は 01-model の 5） |  |
| 4.1.4 | 可変個引数（*args・**kwargs） | 05-functions | 2 |  |
| 4.1.5 | スコープ（ローカルとグローバル・global・シャドーイング） | 05-functions | 3 |  |
| 4.2.1 | 基本的な組み込み例外とその原因 | 08-exceptions | 1 |  |
| 4.2.2 | try と except（複数の except） | 08-exceptions | 2 |  |
| 5.1.1 | テキストファイル（モード・読み書き・追記・with・ファイルのエラー） | 10-io | 2〜4 |  |
| 5.1.2 | CSV ファイル（csv.reader・csv.writer） | 10-io | 7 |  |
| 5.2.1 | モジュールの import と使い方 | 07-modules | 1 |  |
| 5.2.2 | math モジュール（ceil・floor・trunc・sqrt） | 11-stdlib | 1 |  |
| 5.2.3 | random モジュール（random・seed・choice・sample） | 11-stdlib | 1 |  |

## 2. PCAP-31-04 の項目 → 章

| 項目 | 内容（自分の言葉） | 章（page） | 節 | カード |
| --- | --- | --- | --- | --- |
| 1.1.1 | import 文と名前空間（from-import・as・ワイルドカードの危険） | 07-modules | 1 |  |
| 1.1.2 | dir() と検索パス（sys.path） | 07-modules | 1・2 |  |
| 1.2.1 | 自作モジュール（__name__・__main__・__pycache__・名前の衝突・循環インポート） | 07-modules | 2・3 |  |
| 1.2.2 | パッケージ（なぜまとめるか・__init__.py・修飾名での import） | 07-modules | 4 |  |
| 1.3.1 | 外部パッケージと依存関係（pip・python -m pip・requirements.txt・仮想環境） | 07-modules | 5 |  |
| 2.1.1 | 例外の型と例外オブジェクト（except の順序・タプル・as） | 08-exceptions | 2・4 |  |
| 2.1.2 | else と finally の流れ | 08-exceptions | 3 |  |
| 2.1.3 | 例外の階層と args | 08-exceptions | 4 |  |
| 2.1.4 | raise・再送出・伝播 | 08-exceptions | 5 |  |
| 2.2.1 | 独自の例外クラス | 08-exceptions | 6 |  |
| 3.1.1 | 文字コードとコードポイント（str と bytes・ord・chr） | 03-strings | 2 |  |
| 3.2.1 | 文字列の不変性と比較 | 03-strings | 1・4 |  |
| 3.2.2 | is 系メソッドによる分類 | 03-strings | 3 |  |
| 3.2.3 | 検索と順序（index・find・rindex・rfind・count・startswith・endswith・sorted） | 03-strings | 3・4 |  |
| 4.1.1 | オブジェクト指向の原則（抽象化・継承） | 09-classes | 5 |  |
| 4.1.2 | クラスの構成要素とオブジェクトの関係（クラスとインスタンス・属性・メソッド） | 09-classes | 1 |  |
| 4.2.1 | クラス変数とインスタンス変数 | 09-classes | 2 |  |
| 4.2.2 | 名前空間（__dict__）と名前マングリング | 09-classes | 2・3 |  |
| 4.3.1 | インスタンスメソッド（self・__str__） | 09-classes | 1・3・6 |  |
| 4.4.1 | イントロスペクション（hasattr・getattr・属性の探索順序） | 09-classes | 4 |  |
| 4.4.2 | クラスのメタデータ（__name__・__module__・__bases__） | 09-classes | 4 |  |
| 4.5.1 | 単一継承（上書き・super） | 09-classes | 5 |  |
| 4.5.2 | 多重継承とダイヤモンド（MRO・協調的な super） | 09-classes | 5 |  |
| 4.5.3 | isinstance と同一性（is・is not） | 09-classes | 4（is は 01-model の 4） |  |
| 4.6.1 | オブジェクトの初期化（__init__・super().__init__） | 09-classes | 1・5・7 |  |
| 4.6.2 | 安全な初期化（既定値・検証・例外） | 09-classes | 7 |  |
| 5.1.1 | 内包表記（リスト・集合・辞書・条件・条件式） | 04-collections | 6 |  |
| 5.1.2 | 入れ子の内包表記とフラット化 | 04-collections | 6 |  |
| 5.2.1 | match-case（構造的パターンマッチ） | 02-control | 5 |  |
| 5.2.2 | ループの else | 02-control | 4 |  |
| 5.3.1 | lambda | 05-functions | 5 |  |
| 5.3.2 | map と filter | 05-functions | 5 |  |
| 5.3.3 | クロージャ | 05-functions | 4 |  |
| 5.4.1 | 入出力の用語とモード（ストリーム・標準入出力・r w a x b t +） | 10-io | 1・2 |  |
| 5.4.2 | テキストとバイナリの操作（with・read 系・write・bytearray・例外） | 10-io | 2〜5 |  |
| 5.4.3 | pathlib によるパス操作 | 10-io | 6 |  |
| 6.1.1 | 単体テスト（用語・assert・unittest） | 12-practice | 2（assert は 08-exceptions の 8） |  |
| 6.1.2 | デバッグと誤りの種類（構文・実行時・論理） | 12-practice | 1（誤りの種類は 08-exceptions の 1） |  |
| 6.2.1 | 共有リポジトリとバージョン管理・ブランチ | 12-practice | 5 |  |
| 6.2.2 | 連絡・レビュー・検証 | 12-practice | 5 |  |
| 6.3.1 | AI の支援によるコード生成と改善 | 12-practice | 6 |  |
| 6.3.2 | 生成コードの責任ある検証と利用 | 12-practice | 6 |  |

## 3. チュートリアルの章 → 章

| チュートリアルの章 | 内容 | 章（page） | 節 | カード |
| --- | --- | --- | --- | --- |
| 1 興味を引くために | （言語紹介。章は設けない） | — |  |  |
| 2 インタープリタの使い方 | 起動・引数・対話モード | 01-model | 1 |  |
| 3 気楽な入門 | 数・文字列・リスト・最初のプログラム | 01-model・03-strings・04-collections | 1〜6・1・2 |  |
| 4 制御フロー | if・for・range・break/continue・else・pass・match | 02-control | 1〜5 |  |
| 4.8〜4.9 関数 | 定義・引数・lambda・docstring・注釈 | 05-functions | 1〜7 |  |
| 4.10 コーディングスタイル | PEP 8 | 12-practice | 4 |  |
| 5 データ構造 | リスト・del・タプル・集合・辞書・ループの技法・条件・シーケンスの比較 | 04-collections | 2〜7 |  |
| 6 モジュール | import・検索パス・コンパイル済みファイル・標準モジュール・dir・パッケージ | 07-modules | 1〜4 |  |
| 7 入力と出力 | 書式化・ファイル・json | 03-strings・10-io | 5・2〜7 |  |
| 8 エラーと例外 | 構文エラー・例外・処理・送出・連鎖・独自・後始末・グループ・ノート | 08-exceptions | 1〜7 |  |
| 9.1〜9.7 クラス | 名前とオブジェクト・スコープ・クラス・継承・非公開変数・その他 | 09-classes・05-functions | 1〜7・3 |  |
| 9.8〜9.10 反復子・ジェネレータ・ジェネレータ式 | イテレータ・ジェネレータ | 06-iter-deco | 1・2（式は 04-collections の 6） |  |
| 10 標準ライブラリめぐり | OS・ワイルドカード・引数・正規表現・数学・日時・圧縮・性能測定・品質管理 | 11-stdlib・12-practice | 1〜7・2 |  |
| 11 標準ライブラリめぐり 第2部 | 整形・テンプレート・バイナリレコード・スレッド・ログ・弱参照・10進数 | 11-stdlib・12-practice | 6・7・1（ログは 12-practice の 1） |  |
| 12 仮想環境とパッケージ | venv・pip | 07-modules | 5 |  |
| 13 次に何を | （案内。章は設けない） | — |  |  |
| 14 対話入力の編集と履歴 | （扱わない） | — |  |  |
| 15 浮動小数点演算 | 誤差と丸め | 01-model・11-stdlib | 6・6 |  |
| 16 付録 | （扱わない） | — |  |  |

## 4. 出題範囲にもチュートリアルにも節が無い／薄い話題

- **範囲外にした**: `async` / `await`・`asyncio`・メタクラス・C 拡張・GUI・Web フレームワーク・データ分析ライブラリ・サードパーティの道具（`pytest` `mypy` `ruff` など）。
- **薄い（〔補足〕または表のみ）**: `weakref`・`sqlite3`・`urllib`（ネットワークが使えず動かしていない）・`send()`・`secrets`・free-threaded ビルド。
- 06（イテレータ・ジェネレータ・デコレータ）の項目は、PEP/PCAP の項目ではなくチュートリアルの 9.8〜9.10 と言語の理解のために置いた章で、`functools.wraps` などの標準のデコレータを含む。
