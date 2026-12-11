# 出典 (SOURCES)

Modelica によるモデリング（基礎〜中級）。**特定の認定試験の対策教材ではない**（認定名・出題範囲・サンプル問題は使っていない）。
プログラムが書けて、常微分方程式と基本的な物理を知っている人が Modelica でモデルを書けるようになる学習セットで、
過去問も公式の出題範囲も使っていないので、分野と重みは教材側で決めた。

## 何を使ったか

| 区分 | 資料 | 使い方 |
| --- | --- | --- |
| 言語仕様 | **Modelica® Language Specification version 3.7**（Modelica Association。HTML 版 <https://specification.modelica.org/maint/3.7/>、ソース <https://github.com/modelica/ModelicaSpecification>）。ライセンスは **CC BY-SA 4.0** | 言語が何を要求するかの根拠。章・節の番号は各章末の表に書く。**事実だけを取り、文章は自分の言葉で書いた**（転載していない） |
| 標準ライブラリ | **Modelica Standard Library（MSL）4.1.0**（`versionDate` 2025-05-23、`+maint.om`）。OpenModelica 1.27.2 の `loadModel(Modelica)` が読み込む版で、手元の `~/.openmodelica/libraries/Modelica 4.1.0+maint.om/` にある。ライセンスは **3-Clause BSD**（Modelica Association） | 9 章のパッケージの構成・コネクタの定義・部品の変数名の確認。ソースを読み、実際にロードして動かした |
| 処理系 | **OpenModelica 1.27.2**（`omc`）。ライセンスは OSMC-PL（GPL v3 または OSMC の公開ライセンス） | 本文の例の検査・シミュレーション。メッセージ・フラグ・ソルバの既定値は «OpenModelica の事実» として言語の規則と分けて書いた |
| 実行結果 | `omc` で `.mos` スクリプトを走らせた出力（`loadFile`・`checkModel`・`instantiateModel`・`simulate`・`val`） | 本文の例と出力はすべてここから貼った（下の「実行の環境」） |

- 過去問・サンプル問題・認定試験の教材は探しておらず、使っていない。カードはすべてオリジナル。
- 用途: 個人の学習用。

### 帰属表示と図版（Modelica Language Specification 3.7）

言語仕様 3.7 は CC BY-SA 4.0 で公開されている（確認したもの: GitHub リポジトリ `modelica/ModelicaSpecification` の `LICENSE.md` が
CC BY-SA 4.0 の全文で、GitHub の API も `CC-BY-SA-4.0` と返す。リポジトリにライセンスの記述はこの 1 本だけで、
図版を別のライセンスにするという記載は見つからなかった。HTML 版の各ページには著作権表示が無い）。
本教材は仕様の記述を読んで確かめた**事実**を、自分の言葉で書き直した。文は転載しておらず、**仕様の図は 1 枚も複製していない**。
内容は理解のために再構成してあり、Modelica Association の承認を受けたものではない。
教材のこの部分を再配布するときは、CC BY-SA 4.0（<https://creativecommons.org/licenses/by-sa/4.0/>）の帰属表示と同一条件の継承に従う。

- 帰属: Modelica® Language Specification version 3.7, Modelica Association, <https://specification.modelica.org/maint/3.7/>, CC BY-SA 4.0。
- 図版が本文と別のライセンスかどうかは、図を使っていないので問題にならない。ただし «別のライセンスの記載が無かった» ことは、
  «全ての図が CC BY-SA 4.0 だと確認した» ことではない。

### 帰属表示と取得の確認（Modelica Standard Library 4.1.0）

- 手元の `readme.txt` と `package.mo` に、「Licensed by the Modelica Association under the 3-Clause BSD License」と
  「Copyright © 1998-2025, Modelica Association and contributors」とある。全文は `Resources/Licenses/LICENSE_ModelicaStandardLibrary.txt`
  （3-Clause BSD。Copyright (c) 1998-2025, Modelica Association and contributors）。
- 本教材は MSL のソースを**複製していない**。部品の名前・変数・使い方を読んで確かめた事実だけを書いた（短いモデルの例は自作）。
- **「OpenModelica に同梱」ではない**: この環境の MSL は OpenModelica のパッケージ管理（`installPackage` 相当）が
  `~/.openmodelica/libraries/` に入れたもので、`omc` のパッケージ（deb）に含まれるものではない。同じフォルダに 3.2.2・3.2.3・4.0.0・4.1.0 がある。
  `loadModel(Modelica)` は **4.1.0** を読む（`getVersion(Modelica)` が `"4.1.0"`）。

## 分野の重み（weight）は教材独自

exam.yaml の `weight` は **この教材で決めた配分で、公式の比率ではない**。11章で合計 100。

| 章 | weight | 理由 |
| --- | ---: | --- |
| 01 方程式ベースのモデリングと Modelica の考え方 | 8 | 因果のない記述・DAE・`omc` の使い方。他章の前提 |
| 02 クラスと宣言 | 10 | `model`・`block`・`connector`・`record`・`type`・`package`、変数の種類、SI の型 |
| 03 方程式と初期化 | 11 | `equation`・`der`・初期化・方程式と未知数の釣り合い。最も基本で最もつまずく |
| 04 コネクタと接続 | 10 | `potential`／`flow`・`connect` の意味。物理モデリングの中心 |
| 05 継承・修正・再宣言 | 9 | `extends`・修飾・`replaceable`。ライブラリの部品を使うのに必須 |
| 06 配列 | 8 | 宣言・内包・`for` 方程式・配列関数 |
| 07 アルゴリズム節と関数 | 8 | `algorithm` と `equation` の違い、`function`、`external` の概要 |
| 08 離散・ハイブリッド | 10 | `when`・`pre`・`edge`・`reinit`・`noEvent`・`sample`。他言語に無い考え方 |
| 09 パッケージと標準ライブラリ | 9 | `within`・`import`・MSL の主なパッケージ |
| 10 注釈と実験設定 | 6 | `annotation(experiment(...))`・`Documentation`・単位。薄く |
| 11 よくある誤りとデバッグ | 11 | 構造的特異・過不足・初期化の失敗・インデックス削減・チャタリング |

扱わないもの（言語仕様 3.7 の章のうち）: 14 演算子オーバーロード、15 ストリームコネクタ（4 章に概要のみ）、16 同期言語要素（クロック）、17 状態機械、
18 注釈のうち図形の細部、付録 B（DAE 表現の詳細）。

## 実行の環境

- **OpenModelica 1.27.2**（`omc --version` が `OpenModelica 1.27.2`、Debian パッケージ `omc 1.27.2-1`）。x86-64 Linux（WSL2）。
- スクリプトは `.mos`。`loadFile("X.mo")`・`checkModel`・`instantiateModel`・`simulate`・`val`・`getErrorString` を使った。
  シミュレーションは既定のソルバ（`dassl`）、出力は小さい `.mat`（区間数を少なく）。作業用の生成物は毎回削除した。
- 標準ライブラリを使う例は `loadModel(Modelica)`（= 4.1.0）。
- 実行したもの: 試作を含めて `.mo` 57 ファイル・クラス定義約 180・`.mos` 73 本（`simulate` の呼び出し約 90 回、`checkModel` 約 60 回）。うち教材に載せたのは各章で名前を挙げた例（本文末尾の表の `cN_…`）。
- 仕様の版: OpenModelica 1.27.2 の `--std` の選択肢は 3.6 まで（`omc --help=omc`）。基準を 3.7 にしているので、3.7 で加わった点は処理系が未対応のことがある（1 章に記載）。
- 本文の ```modelica のコードと ```text の出力は、`.mo`／`.mos` を実際に走らせた結果を機械的に貼った（手で書き換えていない）。
  メッセージの意味は本文で自分の言葉で言い換えた。
- 結果が **OpenModelica 固有**（メッセージの文言・警告の出し方・ソルバの既定値・`-d=...` フラグ・初期化の選び方）のものは、そう書いて言語の規則と分けた。

## 注記

- 確かめられなかったことは本文で **〔補足〕** と付け、カードにしない。
- `[[` は穴埋めカードの記法と衝突する。Modelica の文法に `[[` は無いが、配列の添字を穴埋めの空欄の近くに書くと衝突しうる（カード作成者向けの規則は `logs/work/2026-12-11-add-modelica.md`）。
- **取得を断られたサイト**: なし（言語仕様の HTML・GitHub の `LICENSE.md` と API は、ブラウザを装わない固定の User-Agent で取得できた）。
