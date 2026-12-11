# 取り上げる項目と原稿の対応

この教材には公式の出題範囲が無い。**項目名と配分は教材独自**（`exam.yaml` の `weight` も同じ。公式の比率ではない）。
理論書の節は `content/theory/NN-*.md` の見出し番号。**カード列は、カード作成者がカードIDを埋める**（空欄が穴）。
目標枚数は weight に比例（合計 239）。種類の配分は穴埋め（`Z-`）と択一（`S-`）をおよそ半々にする。

**カード作成者への注意（先に `logs/work/2026-12-11-add-modelica.md` の「カード作成者への規則」を読むこと）**。要点: 事実は各章の末尾の表（事実 → 根拠）にあるものだけを使う。〔補足〕の付いた項目は使わない。OpenModelica の挙動は「OpenModelica 1.27.2 では」と条件を付ける。`[[` の衝突（配列の添字 `a[b[1]]`・`[[…]]`）に注意し、コードは書かないか ``` で囲む。

| 章（field） | weight | 目標 | 項目 | 節 | カード |
| --- | ---: | ---: | --- | --- | --- |
| 01-concept 方程式ベースのモデリングと Modelica の考え方 | 8 | 19 | 因果のない記述・方程式の順序に意味が無い・向きを後で決める（約 5 枚） | 1・1-1 | S-CON-001 Z-CON-006 Z-CON-001 Z-CON-002 |
|  | |  | RC 回路・DAE（代数方程式を含む）・落下の解析解との照合（約 5 枚） | 1-2〜1-4 | S-CON-003 S-CON-008 S-CON-009 S-CON-010 Z-CON-008 |
|  | |  | フラット化（変数と方程式の集まり・`instantiateModel`）（約 4 枚） | 2 | S-CON-005 Z-CON-007 |
|  | |  | 仕様と処理系の境目（仕様の要求と OpenModelica の挙動の区別）（約 3 枚） | 3 | S-CON-002 S-CON-004 S-CON-006 |
|  | |  | `omc`・`.mos` の使い方（`loadFile`・`checkModel`・`simulate`・`val`）（約 2 枚） | 4 | S-CON-007 Z-CON-003 Z-CON-004 Z-CON-005 |
| 02-class クラスと宣言 | 10 | 24 | 専用クラス（`model`・`block`・`connector`・`record`・`function`・`package`・`type`）と制約（約 8 枚） | 1 | S-CLS-010 S-CLS-011 S-CLS-012 Z-CLS-009 Z-CLS-010 |
|  | |  | 制約を処理系が守らせるとは限らない（OM の寛容さ）（約 2 枚） | 1-1 | S-CLS-001 |
|  | |  | 変数の種類（`parameter`・`constant`・離散・連続）と取り違え（約 6 枚） | 2・2-1 | S-CLS-002 S-CLS-003 S-CLS-004 S-CLS-005 Z-CLS-001 Z-CLS-002 Z-CLS-003 |
|  | |  | 組み込み型と属性（`start`・`fixed`・`unit`・`min`・`max`・`nominal`・`stateSelect`）（約 5 枚） | 3・3-1 | S-CLS-006 S-CLS-008 S-CLS-009 Z-CLS-004 Z-CLS-005 Z-CLS-006 Z-CLS-007 Z-CLS-008 |
|  | |  | `public`・`protected`・`final`（約 3 枚） | 4 | S-CLS-007 Z-CLS-011 Z-CLS-012 |
| 03-equation 方程式と初期化 | 11 | 26 | `equation` 節・方程式の形（等式であって代入ではない）（約 4 枚） | 1 | S-EQN-014 Z-EQN-007 Z-EQN-010 |
|  | |  | `der` と状態変数・2 階の導関数（約 6 枚） | 2・2-1 | S-EQN-012 Z-EQN-011 |
|  | |  | 方程式と未知数の釣り合い（バランスしたモデル）（約 6 枚） | 3 | S-EQN-001 S-EQN-002 S-EQN-003 S-EQN-004 Z-EQN-008 Z-EQN-009 |
|  | |  | 初期化（`start`・`fixed`・`initial equation`）・過剰と矛盾・初期化で決まるパラメータ（約 7 枚） | 4・4-1・4-2 | S-EQN-005 S-EQN-006 S-EQN-007 S-EQN-008 S-EQN-013 Z-EQN-001 Z-EQN-002 Z-EQN-004 Z-EQN-005 |
|  | |  | `if` 方程式と `assert`（約 3 枚） | 5 | S-EQN-009 S-EQN-010 S-EQN-011 Z-EQN-003 Z-EQN-006 Z-EQN-012 |
| 04-connect コネクタと接続 | 10 | 24 | コネクタの変数（`flow`・ポテンシャル・`stream`）と符号の約束（約 5 枚） | 1 | S-CNT-010 S-CNT-011 Z-CNT-001 Z-CNT-007 Z-CNT-010 |
|  | |  | `connect` の意味（等式と流れの和が 0・接続集合）（約 6 枚） | 2 | S-CNT-001 S-CNT-002 S-CNT-004 S-CNT-006 S-CNT-009 S-CNT-012 Z-CNT-003 Z-CNT-004 |
|  | |  | 部品をつないだ回路・符号の取り違え（約 5 枚） | 3・3-1 | S-CNT-003 S-CNT-005 |
|  | |  | コネクタの釣り合い（ポテンシャルと流れの数）（約 4 枚） | 4 | S-CNT-007 Z-CNT-008 Z-CNT-009 |
|  | |  | 因果つきのコネクタ（`input`・`output`）（約 2 枚） | 5 | S-CNT-008 S-CNT-013 Z-CNT-006 |
|  | |  | `stream`・`expandable`（概要）（約 2 枚） | 6 | Z-CNT-002 Z-CNT-005 |
| 05-inherit 継承・修正・再宣言 | 9 | 22 | `extends`・`partial`・同名の要素の継承（約 8 枚） | 1・1-1・1-2 | S-INH-001 S-INH-002 S-INH-010 Z-INH-001 Z-INH-006 |
|  | |  | 修正（`=`・`each`・`final`・入れ子の修正）（約 7 枚） | 2 | S-INH-003 S-INH-004 S-INH-008 Z-INH-005 Z-INH-009 |
|  | |  | `replaceable`・`redeclare`・`constrainedby`（約 7 枚） | 3 | S-INH-005 S-INH-006 S-INH-007 S-INH-009 Z-INH-002 Z-INH-003 Z-INH-004 Z-INH-007 Z-INH-008 |
| 06-array 配列 | 8 | 19 | 宣言・添字・範囲・配列リテラル・主な配列関数（約 8 枚） | 1・1-1 | S-ARR-002 S-ARR-003 S-ARR-007 S-ARR-012 S-ARR-013 S-ARR-014 Z-ARR-001 Z-ARR-002 Z-ARR-003 Z-ARR-004 Z-ARR-005 Z-ARR-007 Z-ARR-008 |
|  | |  | 配列のエラー（次元の不一致・添字の範囲）（約 3 枚） | 1-2 | S-ARR-001 S-ARR-006 |
|  | |  | `for` 方程式・ベクトルの ODE・熱伝導（約 5 枚） | 2・2-1 | S-ARR-004 S-ARR-005 S-ARR-008 S-ARR-009 Z-ARR-006 Z-ARR-009 |
|  | |  | 部品の配列と `each`・`connect` の `for`（約 3 枚） | 3 | S-ARR-010 S-ARR-011 |
| 07-func アルゴリズム節と関数 | 8 | 19 | `algorithm` 節（順次実行・左辺の初期化・`equation` との違い）（約 6 枚） | 1 | S-FNC-001 S-FNC-002 S-FNC-003 S-FNC-009 Z-FNC-001 Z-FNC-002 Z-FNC-008 Z-FNC-009 |
|  | |  | 文（`if`・`for`・`while`・`break`・`return`）（約 3 枚） | 2 | S-FNC-010 Z-FNC-005 Z-FNC-006 |
|  | |  | `function`（入出力・既定値・名前つき引数・複数出力）（約 6 枚） | 3 | S-FNC-007 S-FNC-008 Z-FNC-003 Z-FNC-007 |
|  | |  | 関数の制約（約 2 枚） | 3-1 | S-FNC-004 S-FNC-005 S-FNC-006 Z-FNC-010 |
|  | |  | `external`（概要）（約 2 枚） | 3-2 | Z-FNC-004 |
| 08-hybrid 離散・ハイブリッド | 10 | 24 | イベント・ハイブリッドモデル・ゼロ交差・離散時間変数（約 4 枚） | 1 | S-HYB-001 Z-HYB-009 Z-HYB-010 Z-HYB-011 |
|  | |  | `when` 方程式・`elsewhen`・`if` 式との違い・単一代入（約 6 枚） | 2・2-1 | S-HYB-004 S-HYB-005 S-HYB-011 Z-HYB-007 Z-HYB-008 |
|  | |  | `pre`・`edge`・`change`（約 5 枚） | 3 | S-HYB-002 S-HYB-003 Z-HYB-001 |
|  | |  | `reinit`・跳ね返るボール（約 4 枚） | 4 | S-HYB-006 S-HYB-007 S-HYB-008 S-HYB-009 Z-HYB-002 |
|  | |  | `sample`・`terminate`・`algorithm` の `when`（約 3 枚） | 5 | S-HYB-010 S-HYB-013 Z-HYB-003 Z-HYB-005 Z-HYB-012 |
|  | |  | `noEvent`・`smooth`（約 2 枚） | 6 | S-HYB-012 Z-HYB-004 Z-HYB-006 |
| 09-package パッケージと標準ライブラリ | 9 | 22 | `package`・`import` の 5 形・囲むクラスの名前（約 7 枚） | 1 | S-PKG-001 S-PKG-002 S-PKG-003 S-PKG-006 S-PKG-007 Z-PKG-001 Z-PKG-002 Z-PKG-007 Z-PKG-008 Z-PKG-009 |
|  | |  | `encapsulated`（約 3 枚） | 1-1 | S-PKG-004 S-PKG-005 |
|  | |  | `within`・ディレクトリ構成・`package.mo`・`package.order`（約 4 枚） | 2 | Z-PKG-003 Z-PKG-004 Z-PKG-010 |
|  | |  | MODELICAPATH とライブラリの版（OM の動作は条件つき）（約 3 枚） | 3 | Z-PKG-005 |
|  | |  | MSL の主なパッケージ・部品のパラメータ名・解析解との照合（約 5 枚） | 4・4-1 | S-PKG-008 S-PKG-009 S-PKG-010 S-PKG-011 Z-PKG-006 Z-PKG-011 |
| 10-annot 注釈と実験設定 | 6 | 14 | `annotation` の書式と禁止事項・ベンダー固有の注釈（約 3 枚） | 1 | S-ANN-007 S-ANN-008 Z-ANN-001 |
|  | |  | `experiment`（項目・既定・継承・呼び出し引数との関係）（約 5 枚） | 2 | S-ANN-001 S-ANN-002 S-ANN-003 Z-ANN-002 Z-ANN-003 Z-ANN-008 |
|  | |  | `Documentation`・`HideResult`・`Evaluate`・`Icon`（約 3 枚） | 3 | S-ANN-004 S-ANN-005 S-ANN-006 Z-ANN-004 Z-ANN-005 Z-ANN-006 Z-ANN-007 |
|  | |  | `version`・`uses`・`conversion`（約 2 枚） | 4 | S-ANN-009 Z-ANN-009 |
|  | |  | `unit` の検査（約 1 枚） | 5 | S-CLS-009 |
| 11-debug よくある誤りとデバッグ | 11 | 26 | 誤りの種類とメッセージ（翻訳時と実行時・OM のメッセージ）（約 5 枚） | 1 | S-DBG-009 S-DBG-010 S-DBG-011 Z-DBG-003 |
|  | |  | 方程式の数が合っていても失敗する（矛盾・解なし・解が一意でない）（約 6 枚） | 2 | S-DBG-001 S-DBG-005 S-DBG-013 |
|  | |  | 初期化の失敗（約 4 枚） | 3 | S-DBG-002 S-DBG-003 S-DBG-004 |
|  | |  | 高指数 DAE・指数低減・拘束と整合する初期値（約 5 枚） | 4 | S-DBG-006 S-DBG-007 Z-DBG-001 Z-DBG-002 |
|  | |  | Zeno と止め方（約 3 枚） | 5 | S-DBG-008 Z-DBG-004 |
|  | |  | 原因を絞る手順（約 3 枚） | 6 | S-DBG-012 |
