# add-modelica

- 日付: 2026-12-11
- ブランチ: feature/add-modelica
- 対象の試験: `modelica-basic`（Modelica によるモデリング（基礎〜中級）。`scope: own`・`kind: syllabus`）。
  認定試験ではなく、プログラムが書けて常微分方程式と基本的な物理を知っている人向けの教材。過去問は無い。

## 依頼

Modelica Language Specification 3.7（CC BY-SA 4.0）と、OpenModelica 1.27.2 が読み込む Modelica Standard Library を基準に、
理論書 11 章・分野の定義・出典を作る（カード本体は別の担当が書く）。サブエージェントは使わない。`examkit build`・`fetch`・push はしない。
理論書の例とメッセージは、`omc` で実際に走らせた結果だけを載せる。

## 決めたこと

- **基準は仕様 3.7、処理系は OpenModelica 1.27.2。** 本文では「仕様が決めること」と「OpenModelica の挙動」を分けて書き、
  後者は表の事実に「（OM の挙動／事実）」と付けた。1 章の 3 節に境目の表がある。OM 1.27.2 の `--std` は 3.6 までで 3.7 を選べない。
- **例とその出力は機械的に貼る。** 章を `tpl/` のテンプレート（`@@mo:…@@`・`@@mos:…@@`・`@@out:…@@`）で書き、
  `.mo`・`.mos`・実行結果を展開して `content/theory/` に出した。手で書き換えた数値は無い。
  展開の仕組みと作業用ファイルは作業ディレクトリ（`/tmp` 側）にあり、リポジトリには入れていない。
- **解析解のあるものは必ず照合した**（RC 回路・落下・質量ばね減衰器・跳ね返るボール・熱容量・一次遅れ・回転慣性・小角度の振り子など）。数値は本文に載せた。
- **確かめられなかったことは 〔補足〕 にして、カードにしない。** 〔補足〕 の項目は各章の事実表の最後の行にまとめた。
- **ライセンス**: 言語仕様 3.7 は CC BY-SA 4.0（`LICENSE.md` と GitHub API で確認）。MSL 4.1.0 は 3-Clause BSD
  （`readme.txt`・`Resources/Licenses/LICENSE_ModelicaStandardLibrary.txt`）。仕様の図は複製していない。図版が別ライセンスという記載は見つからなかったが、
  それは「全図が CC BY-SA だと確認した」ことではない、と SOURCES.md に書いた。MSL は OpenModelica の deb に同梱ではなく、
  パッケージ管理が `~/.openmodelica/libraries/` に入れたもの、と書いた。
- **章立て**: 利用者の案の 11 章をそのまま採用した。weight は教材独自で 8・10・11・10・9・8・8・10・9・6・11（合計 100）。
  最も基本で最もつまずく 3 章（方程式と初期化）と、締めの 11 章（誤りとデバッグ）を重く、10 章（注釈）を軽くした。
- 章の大きさは約 18〜25 KB（2・3・4・8 章が 22 KB を少し超える）。
- 公式の出題範囲が無いので、分野の割り当てに `manual/` の判断ファイルは不要。`manual/coverage.md` に、章の節ごとの目標枚数（合計 239）を置いた。

## やったこと

- `exams/modelica-basic/exam.yaml`（11 分野・anki: mcq と cloze、モデル ID 1739284910 と 1739284911、guid_namespace `modelica-basic`）。
- `exams/modelica-basic/sources/SOURCES.md`（出典・ライセンス・帰属・実行環境・分野の重みの理由・扱わないもの）。
- `exams/modelica-basic/content/theory/01-concept.md` 〜 `11-debug.md`（11 章）と `formulas.yaml`（空）。
- `exams/modelica-basic/manual/coverage.md`。
- `00-formulas.md`・`README.md`（理論書の目次）は `examkit theory` の生成物。
- ルートの `README.md` に試験の行を 1 つ足した。

## 検証

- 実行したもの: `.mo` 57 ファイル・`.mos` 73 本（`simulate` 約 90 回・`checkModel` 約 60 回）。
- `uv run examkit theory --exam modelica-basic` と `uv run examkit validate --exam modelica-basic` の結果は、末尾の「検証の結果」に書いた。
- 生成物（`site/` `dist/` `reports/`）はこの作業ではコミットしない（依頼）。

### 仕様と処理系で違った点（本文に書いたもの）

- 制約の違反（`restricted class` の中身、`final experiment` など）を OpenModelica 1.27.2 の `checkModel` は通す。
- 状態でない変数への `reinit` は仕様ではエラー。OM は警告だけで翻訳した。
- `Real x[:]` を方程式から決める例は仕様に反するが OM は通した（本文からは除いた）。
- `HideResult = true` の変数は OM では結果ファイルに入らない。
- `checkModel` は方程式と変数の数しか見ない。矛盾した式（`a + b = 1` と `a + b = 2`）は翻訳を通り、初期化で失敗する。
  同じ内容の式の組は OM では成功して解を 1 つ返す。
- `loadModel(Modelica, {"4.0.0"})` で 4.1.0 が読まれる（理由は未確認）。
- `getSimulationOptions` が返す 4 つ目は「区間数」で、間隔ではない。

## 残したこと

- `verify/` の再解答（`resolve`）は未着手。カードは下の「カード」に書いた。
- 扱っていない: 仕様 14〜17 章（演算子オーバーロード・同期言語要素・状態機械）、図形の注釈の細部、付録 B、`pure`/`impure`・関数の導関数・インライン化、`stream`／`expandable` の実行、MultiBody・Fluid・Media。
- 実行した OpenModelica は 1.27.2 だけ。他の処理系（Dymola など）の挙動は確かめていない。

## カード作成者への規則

1. **事実の出どころは各章の末尾の表（事実 → 根拠）だけ。** 本文の例の数値を使うときも、表に根拠があるものに限る。
   **〔補足〕 のあるものはカードにしない。**
2. **OpenModelica の挙動には条件を付ける。** 設問に「OpenModelica 1.27.2 では」と入れる。仕様が決めることと混ぜない
   （例: 「`final experiment` を OM は通す」は OM の寛容さで、「仕様は禁止」と対にして問う）。
   メッセージの**文言**を答えにしない（意味を問う。処理系で違う）。
3. **環境の数値**（実行時間・ファイル名・ログの行数・既定の区間数 500 など）は、条件を付けてよい少数のカードに限る。
4. **穴埋めの記法の衝突**: `[[` は穴埋めの記法。Modelica の配列の添字 `a[b[1]]` や、行列リテラル `{{1, 2}, {3, 4}}`
   は `[[` を作りにくいが、`x[i]` を空欄の近くに書くときは **`[[` と隣り合わないよう**注意する。コードは本文に直接書かず ``` で囲むか、バッククォートの中に書く。
5. **`$` と `<`・`>`**: 数式 `$…$` の中に `<`・`>` を書くと、1 行に 2 つの `$` があるとき V108 に当たる。Modelica のコードにはほぼ `$` が出ないので、
   数式は最小限にする。`symbols:`・`calc:`・`source:`（V125）は使わない。
6. **穴埋めの答えは短く一意に。** `der`・`pre`・`edge`・`reinit`・`partial`・`encapsulated`・`within`・`annotation` などの語、数値（`3`・`0`）、
   記号（`:=`・`=`）。**空欄の直後に語を続けない。** 別名は `[[主|別名]]` で宣言してよいが、**同じものの呼び名が複数あるときだけ**
   （例: `der`／`derivative` のようなものは別の語なので不可）。
7. **択一の選択肢（誤答）は、同じ領域の語から選ぶ。** `when`／`if`、`pre`／`edge`、`parameter`／`constant`、`extends`／`import`、
   `flow`／`stream` など。
8. **各章のカード数は `manual/coverage.md` の目標に従い、カード ID を埋める。** ID は cpp-basic に倣い、択一 `S-<章の略号>-NNN`・穴埋め `Z-<章の略号>-NNN`
   （略号は 01-concept=CON、02-class=CLS、03-equation=EQN、04-connect=CNT、05-inherit=INH、06-array=ARR、07-func=FNC、08-hybrid=HYB、09-package=PKG、10-annot=ANN、11-debug=DBG）。
9. **`field` は `exam.yaml` の `fields` の文字列そのまま。**
10. **再解答（`verify/`）**: 穴埋めは空欄ごとの文字列一致。言い換えの効く答えを避ける。裁定は理由を書いて `adjudicated:` に閉じる。
11. **版の条件**: 仕様 3.7・MSL 4.1.0・OpenModelica 1.27.2 を、必要な設問で明示する（`Modelica.SIunits` と `Modelica.Units.SI` のような版で変わる事柄は
    〔補足〕なのでカードにしない）。

## 検証の結果

- `uv run examkit theory --exam modelica-basic`: 理論 12 ページ（11 章 + 公式索引）。公式 0 件・定数 0 件。
- `uv run examkit validate --exam modelica-basic`: ERROR 0 / WARN 0。
- カード作成後: `theory` 12 ページ、`cards` 235 枚（.apkg 336 KB）、`validate` ERROR 0 / WARN 0。生成した TSV でコードの字下げと `<` `>` `"` `{}` の表示を確かめた。
- `resolve` は走らせていない。`build` は依頼により走らせていない。
- `git checkout -- site dist reports; git clean -fdq site dist reports` で生成物を除いた。

## 理論書の節番号・記述の見直し（コミット c9911ce・6ea4cd2）

仕様 3.7 の本文と OpenModelica 1.27.2 の実行で照合した。
- 節番号: 3 章の `initial equation` の追加 8.6.1→8.6、7 章の関数中の `der` 3.7.4→12.2、9 章の `encapsulated` 5.3→5.3.1、8 章に `reinit` の 8.3.6 を追加。
- 記述の誤りを直した点: 3 章の if 方程式（条件は評価可能な式・未知数の数え方）、4 章（未接続の `flow` が 0 になるのはコネクタの内側だけ・接地の無い回路は
  OM で Pantelides 法の失敗／循環等式・単純コネクタの例 BadPin と BadPin2）、5 章（`redeclare` は修飾を合成する。OM は存在しない要素への修飾を、
  `constrainedby` があるときだけ黙って捨てた）、8 章（`reinit` は変数ごとに 1 回。OM は when 2 つなら通し algorithm ならエラー）、9 章（囲むクラスの参照は定数だけ。
  OM は `parameter` も通した。`encapsulated` では `Modelica.*` に `import` が要り `sin`・`max` は見える。OM は非 package からの `import A.k` も通した）、
  10 章（`Evaluate` の true／false の意味。OM は `Evaluate = false` のパラメータの寸法にも通した）、11 章に「基準電位の無い回路」を追加。

## カード

- 数: 択一 129 枚（CON 10・CLS 12・EQN 14・CNT 13・INH 10・ARR 14・FNC 10・HYB 13・PKG 11・ANN 9・DBG 13）、
  穴埋め 106 枚（CON 8・CLS 12・EQN 12・CNT 10・INH 9・ARR 9・FNC 10・HYB 12・PKG 11・ANN 9・DBG 4）。合計 235（目標 239）。
- 択一の 113 枚（87.6%）が 15 行以内のモデルを載せる。モデルのある問いは、カードの YAML から作ったスクリプトで `omc` に通し、正答と、
  誤答それぞれの理由（代わりのモデルの結果）を確かめた。テスト 137 件で不一致 0。数値の選択肢の並びだけの検査で、ANN-001・002 は式から並べた値
  （照合の対象外）なので手で確認した。
- 正答の位置は A 32・B 33・C 32・D 32。正答が厳密に最長の問いは 29/129（22.5%）。
- 設計: 択一は穴埋め選択（`[[]]` 1 つ）。数値の選択肢は昇順・同じ桁数。OM に依る問いは設問に「OpenModelica 1.27.2 で」と書いた。
  仕様の事実と OM の挙動は別のカードにした。
- 択一と穴埋めで同じ規則を問って片方が片方の答えを漏らす組を避けた。落としたもの: 穴埋めの `when`／`edge`／`elsewhen`／`final`／`each`／`replaceable`／`partial`／
  `encapsulated`／`uses` の名前当て（択一の問いの語と同じ）、`fixed` や `start` の既定値（S-DBG-004 が問う）、`instantiateModel` の読み方（S-CNT-001・002 が問う）、
  `inStream`／`actualStream`（取り違えの恐れ）、`.mos` の細部。穴埋めは名前・接頭辞・演算子の再生、択一は挙動・値の予測、と役割を分けた。
- 弱いと見たもの: S-ANN-002（選択肢 0・1・10・100 が弱い）、名前当ての穴埋め（`simulate`・`val`・`getErrorString`・MSL の部品名）は語彙の問い、
  S-CNT-010（MSL の流れの向き）は仕様でなくライブラリの約束、PKG の `package.mo`／`within` の穴埋めは `omc` で 1 枚ずつは確かめていない（章の実行 `c9_dir` で確認済み）。
- `manual/coverage.md` のカード列を埋めた（全 235 枚がどこかの行に入る。10 章の `unit` の検査の行は S-CLS-009 で代える）。
