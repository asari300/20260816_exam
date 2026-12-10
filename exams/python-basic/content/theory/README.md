# Python プログラミング（基礎〜中級） 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/python-basic/index.html`、Ankiデッキは `../../../../dist/python-basic/` にある。

## 目次

- [公式集](00-formulas.md)
- [実行モデル・字句・型と演算子](01-model.md) — Python プログラムが動く仕組み（言語仕様と CPython）・インデントと文・識別子とキーワード・リテラル・名前と値の束縛・型と型変換・算術と比較と論理の演算子（優先順位・負数の割り算・浮動小数点・連鎖比較）
- [制御構造](02-control.md) — if・elif・else と条件式・while と番兵・for と反復可能オブジェクト・range・break/continue/pass・ループの else・入れ子のループ・代入式（:=）・match 文（構造的パターンマッチ）
- [文字列と書式化](03-strings.md) — str は不変の Unicode 文字列・添字とスライス・文字と文字コード（ord/chr・bytes・encode/decode）・文字列メソッド（検索・分割・結合・空白除去・is 系）・比較と並べ替え・f 文字列と format() と % 書式
- [コレクションと内包表記](04-collections.md) — リスト・タプル・集合・辞書の作り方と操作・可変と不変とハッシュ可能・コピー（浅い・深い）・多次元リスト・並べ替え・比較・内包表記（リスト・集合・辞書・入れ子）・アンパック
- [関数（引数・スコープ・クロージャ・lambda）](05-functions.md) — def と return・None・複数の戻り値・位置引数とキーワード引数・既定値（可変な既定値の罠）・*args と **kwargs・位置専用とキーワード専用・引数の渡され方・スコープ（LEGB・global・nonlocal・シャドーイング）・クロージャと遅延束縛・lambda・map と filter・再帰
- [イテレータ・ジェネレータ・デコレータ](06-iter-deco.md) — 反復可能オブジェクトとイテレータの違い・iter と next と StopIteration・for 文の仕組み・イテレータの使い切り・自作イテレータ・ジェネレータ関数（yield・遅延評価・yield from）・ジェネレータ式・デコレータ（@ 記法・functools.wraps・引数付き・重ねる順序）
- [モジュール・パッケージ・仮想環境](07-modules.md) — import の形と名前空間・dir と検索パス（sys.path）・自作モジュールと __name__・__pycache__・名前の衝突と循環インポート・パッケージと __init__.py・相対インポート・仮想環境（venv）と pip・requirements.txt
- [例外](08-exceptions.md) — 例外の考え方と主な組み込み例外・try と except（複数・タプル・as・順序）・else と finally の流れ・例外の階層と args・raise と再送出と連鎖・例外の伝播・独自の例外クラス・例外グループと add_note（3.11）・assert
- [クラスとオブジェクト（継承・MRO・特殊メソッド・dataclass）](09-classes.md) — クラスとインスタンス・__init__ と self・クラス変数とインスタンス変数・メソッド（classmethod・staticmethod・property）・名前マングリング・イントロスペクション・継承と super・多重継承と MRO・特殊メソッド・比較と __eq__ と __hash__・dataclass
- [ファイルと入出力](10-io.md) — 標準入出力とストリーム・open とモード（r・w・a・x・b・t・+）・with 文とコンテキストマネージャ・read と readline と readlines・書き込み・バイナリと bytearray・ファイルの例外・文字コード・pathlib・csv と json
- [標準ライブラリめぐり](11-stdlib.md) — math（ceil・floor・trunc・sqrt）と random（seed・choice・sample）・sys と os と shutil と subprocess と argparse・正規表現 re・datetime・collections・itertools・functools・decimal と fractions と statistics・enum・テンプレートと整形・zlib と struct と threading
- [テスト・デバッグ・型ヒント・開発の進め方](12-practice.md) — トレースバックの読み方とデバッグ（print・pdb・breakpoint・logging）・単体テストの考え方（unittest・doctest・assert）・型ヒントと型チェッカー（3.9〜3.12 の書き方の変化）・コードの書き方（PEP 8）・バージョン管理と共同開発・AI の支援を受けた開発での確認

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
