# Modelica によるモデリング（基礎〜中級） 学習教材（Markdown版）

範囲を自分で決めて作成した理論とオリジナル問題。

HTML版は `../../../../site/modelica-basic/index.html`、Ankiデッキは `../../../../dist/modelica-basic/` にある。

## 目次

- [公式集](00-formulas.md)
- [方程式ベースのモデリングと Modelica の考え方](01-concept.md) — 因果のない方程式、代入との違い、DAE、フラット化、OpenModelica（omc と .mos スクリプト）の使い方、言語の規則と処理系の挙動の区別
- [クラスと宣言（model・block・connector・record・type・package、変数の種類と型）](02-class.md) — 専用クラス（model・block・connector・record・type・package・function）の制約、変数の種類（parameter・constant・discrete・連続）、組み込みの型と属性、列挙、単位 SI の型、public と protected、宣言の順序
- [方程式と初期化（equation 節、der、initial equation、start と fixed、方程式と未知数の釣り合い）](03-equation.md) — equation 節に書けるもの、der と状態変数、方程式と未知数の数の釣り合い、初期化問題（start・fixed・initial equation・fixed=false のパラメータ）、if 方程式、assert
- [コネクタと接続（potential・flow・connect の意味、因果つきコネクタ）](04-connect.md) — connector の potential 変数と flow 変数、connect が作る方程式（等値と和ゼロ）、inside と outside、未接続の flow、コネクタの釣り合い、input／output のコネクタ、stream と expandable の概要
- [継承・修正・再宣言（extends、修飾、replaceable・redeclare、partial と final）](05-inherit.md) — extends による継承と partial、修飾（パラメータ・属性・階層）、final、replaceable と redeclare と constrainedby、同名要素の継承、仕様と OpenModelica の違い
- [配列（宣言・内包表記・for 方程式・配列関数・配列の部品）](06-array.md) — 配列の宣言と添字（下限 1）、リテラルと内包表記、配列演算と配列関数、for 方程式と暗黙の範囲、配列の部品と each、配列を使ったモデル（ベクトル ODE・熱伝導・直列回路）
- [アルゴリズム節と関数（algorithm・文・function・external）](07-func.md) — algorithm 節の意味（文は順に実行、左辺は初期化される）、equation との違い、for・while・if・break・return、function の制約と呼び出し（既定値・名前つき引数・複数の出力）、external の概要
- [離散・ハイブリッド（when・pre・edge・reinit・noEvent・sample、イベントとゼロ交差）](08-hybrid.md) — 連続と離散が混ざるモデル。イベントの起き方、when 方程式と if 式の違い、pre・edge・change、reinit、sample、noEvent、terminate、単一代入の規則、よくある誤り
- [パッケージと標準ライブラリ（package・import・within・Modelica Standard Library）](09-package.md) — package による名前の整理、import の形、encapsulated、within とファイルの対応、MODELICAPATH とライブラリの版、MSL 4.1.0 の主なパッケージ（Electrical.Analog、Mechanics、Blocks、Thermal.HeatTransfer）を使ったモデル
- [注釈と実験設定（annotation・experiment・Documentation・単位・版）](10-annot.md) — annotation の書式と制約、experiment による実験設定とその継承、Documentation、HideResult・Evaluate・Icon の位置づけ、版と依存（version・uses・conversion）、単位の検査
- [よくある誤りとデバッグ（方程式の数・特異・初期化・高指数・Zeno）](11-debug.md) — 翻訳時エラーと実行時エラーの切り分け、方程式と未知数の数、構造的・数値的な特異、初期化の失敗、高指数 DAE と状態選択、Zeno（チャタリング）、調べ方の手順

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
