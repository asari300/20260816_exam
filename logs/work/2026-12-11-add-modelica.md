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

## 再解答（1 回目）と見直し（2026-12-11）

答えを伏せたパックだけを見て、`omc` を使わずに解いた独立した解き手の答え（`verify/mcq_answers.yaml`・`verify/cloze_answers.yaml`）を、書き換えずにそのまま記録した（コミット d05fc56）。
その上で `resolve` を走らせ、不一致を閉じ、チェックリストを見直した。裁定（`adjudicated:`）は 1 件も使っていない。

### 1 回目の一致

- 択一: 一致 123/129（95.3%）、不一致 6。
- 穴埋め: 一致 96/108 か所（88.9%）、不一致 12。

### 不一致の表（すべて「カードを書き直して答えが 1 つに決まるようにし、記録した答えを消す」で閉じた）

| ID | カードの答え | 解き手 | 閉じ方 |
| --- | --- | --- | --- |
| S-CLS-004 | 4（翻訳でエラー） | 2（q は 0） | 設問に `fixed = true` を明示した（値も start も無い parameter が fixed なら決められない、と読める）。OM は Parameter q has neither value nor start value のエラー |
| S-EQN-012 | 3（simulate がビルド失敗） | 1（cos(2t) で成功） | 処理系の挙動。選択肢 2 を「checkModel が失敗」に替えた（omc では checkModel は成功＝偽と確かめられる）。説明に checkModel 成功・simulate の内部エラーを書いた |
| S-INH-009 | 3（仕様はエラー・OM は黙って捨てる） | 1（どちらもエラー） | **カードの誤りだった。** 仕様 7.3.2 節は、拘束型を省略したときだけ宣言の修飾が引き継がれると読め、拘束型を書いた例では仕様も OM も `k = 7` を引き継がない。仕様だけを問う設問に書き直した（OM でも省略した宣言はエラー・書いた宣言は成功と確認）。理論書 5 章の該当行も直した |
| S-HYB-008 | 3（仕様はエラー・OM は警告） | 4（どちらもエラー） | **カードの誤りだった。** 例の y = 2 * x は状態に選べるかもしれず、仕様 8.3.6 節は「状態に選べないときエラー」と読める。仕様の規則（when の中だけ・x は状態・stateSelect = always を含意）を問う設問に替えた。理論書 8 章の該当を直した |
| S-PKG-006 | 1（仕様は constant だけ・OM は通す） | 2（どちらもエラー） | 仕様 5.3.1 節（「constant として宣言された変数だけ」）を問う設問にした。OM が parameter を通すことは説明に残した |
| S-ANN-003 | 1（5・1e-8） | 2（5・1e-6） | 設問に「仕様 18.7 節に従うと」を入れ、仕様の継承の規則（項目ごとに上書き）を問う形にした。OM の `getSimulationOptions(Child)` = (0, 5, 1e-8, 500, 0.01) と一致 |
| Z-CON-006 | acausal | declarative | 「causal に接頭辞 a を付けた英語」と形を固定した |
| Z-CLS-009 | 構成関数 | コンストラクタ | 英語 `record [[constructor]] function` に固定した（日本語の揺れを避ける） |
| Z-CLS-011 | 前 | 後 | 方向の語をやめ、「名前を付けずに位置で渡す[[引数]]」に替えた |
| Z-CLS-012 | 中 | 内部 | 「model・package・function などの総称である[[クラス]]の定義の中」に替えた |
| Z-EQN-008 | flow | output | 仕様 4.8 節の数え方を使った数値（input 1・output 1・flow 2 の block は未知数 [[3]] 個）に替えた |
| Z-CNT-008 | 自由度 | 個数 | `degrees of [[freedom]]（自由度）` と形を固定した |
| Z-INH-009 | 使う側 | 修飾 | Z-INH-005 の答え（修飾）を漏らす組だったので、別の規則（同じ要素の二重修飾は [[エラー]]）に替えた |
| Z-ARR-009 | 添字 | 寸法 | 別の規則（ベクトルの `a * b` は [[内積|スカラー積|ドット積]]）に替えた。3 つは同じものの呼び名 |
| Z-HYB-003 | 時刻イベント | イベント | 別の規則（when は false から [[true]] に変わる瞬間だけ）に替えた |
| Z-PKG-009 | 無関係 | 任意 | 別の規則（MSL 4.1.0 のライセンスは 3-Clause 形式の [[BSD]]）に替えた |
| Z-ANN-003 | 許容誤差 | 相対許容誤差 | S-ANN-003 が答えを漏らす組だったので、別の規則（`StartTime` は [[開始時刻]]）に替えた |
| Z-DBG-004 | 等比数列 | 等比数列的 | 「この並びを[[等比数列]]といい」と名詞の形に固定した |

別名（`[[主|別名]]`）で閉じたのは、同じものの呼び名が実際に複数あるものだけ: Z-CLS-003（列挙型|enumeration）・Z-ARR-009（内積|スカラー積|ドット積）・Z-FNC-002（順序|順番）。

### チェックリストの見直し（omc で再実行した事実）

OpenModelica 1.27.2 に依る問い（`omc` で実行して確かめた）:

- S-CON-002: `x = x + 1` は checkModel 成功（方程式 1・変数 1・trivial 1）、simulate は初期化で非線形方程式が解けず失敗。変更なし。
- S-EQN-001・S-CNT-008・S-DBG-001: **checkModel は個数の不一致を拒否しない**（S-EQN-001: 1 本・2 個で成功、S-CNT-008: 3 本・2 個で成功、S-DBG-001: 2 本・1 個で成功）。simulate が Too few／Too many equations で失敗。S-CNT-008 の選択肢と説明に「方程式 3 本・変数 2 個と報告して成功」を足した。
- S-DBG-005: a + b = 1 と 2a + 2b = 2 は成功し a = 0・b = 1。変更なし。
- S-DBG-006: 糸の長さと 1 の差は 0.01 刻みの 401 点で最大 1.1e-16（許容誤差 1e-6 より小さい）。許容誤差に依る「ずれ」の選択肢をやめ、「差が 1e-10 より小さい」「t = 4 で 1e-3 より大きい」「1e-6 程度で増える」にして、測った値を説明に書いた。
- S-DBG-007: 初期位置が拘束と矛盾し、初期化で `$START.y - y` の矛盾として失敗。変更なし。
- S-HYB-001: 条件は t = 0 で偽（sin(-pi/2) = -1）で count(3) = 3。設問に「時刻 0 では偽」を足した。
- S-HYB-009: v(1.5) = 3.113。衝突は h が 0 になる瞬間・pre(v) は直前の速度、と設問に足した。
- S-HYB-010: n(2.9) = 4、n(1.0) = 1（開始時刻のイベントを数える）。設問に「時刻 1.0 を最初のイベントとして」を足した。
- S-PKG-010: ばねの自然長・質点の長さ・Fixed の位置を明示（s_rel0 = 0・L = 0・s0 = 0）しても mass.s(5) = -0.269073 で同じ。モデルに明示した。
- S-CLS-001（record の equation を checkModel は通す）・S-CLS-003（値の無い constant はエラー）・S-CLS-008（min 違反は LOG_ASSERT の警告で成功）・S-CLS-009（単位の不整合は警告で成功）・S-CNT-006（type compatible でないエラー）・S-CNT-007（balanced でない警告で成功）・S-CON-005（`g.k = 3.0`）・S-CON-007（loadFile 失敗の後 Class not found）・S-EQN-005（initial conditions are not fully specified の警告で start = 1 を使う）・S-ANN-006（HideResult の z は val で nan）・S-INH-006（Gain2 を拘束型に反して redeclare しても checkModel は成功）: 実行して選択肢のとおりと確認。変更なし。
- S-ANN-007: `final experiment` は checkModel も simulate も成功。仕様 18.2 節は「使ってはならない」。選択肢を「仕様は禁じ OM は拒否する」「仕様は認め子の上書きを防げる」などに替えた（文法上は class-modification なので「書けない」ではなく「使ってはならない」）。
- S-EQN-012: 上の表のとおり。仕様は `der(der(x))` を直接禁じる記述が無く、適法かは〔補足〕のまま。設問に OM と明記。
- S-CLS-005: floor の値が整数に近かったので、m = 1 にして x(2) = 19.62（境界から 0.38・0.62）に変え、選択肢を 0・9・19・20 にした。
- S-CNT-011: 仕様 9.2 節は符号（内側 +1・外側 -1）だけを定め、正の向きは定めない。選択肢 1 を仕様の文言どおり（和が 0 の式で内側 +1・外側 -1）にし、設問に 9.2 節と書いた。
- 仮定が書かれていなかったもの: S-HYB-009・S-HYB-010・S-HYB-001・S-PKG-010・S-CLS-005 は上のとおり設問に書いた。

答えが文面から分かる／易しすぎるもの:

- S-CON-006: 正答だけが一般論だったので、「処理系が決めている事柄」を選ぶ形にして、4 つとも具体的な事柄（`connect` の和ゼロの式・`parameter` の可変性・`when` の働き・既定の `dassl`）にした。
- S-CON-009: 一般論の選択肢をやめ、c を決める式を先に書いたモデル（c(1) = 3）の数値問題にした。
- S-DBG-009: 4 つのモデルのうち「checkModel は成功するが simulate が失敗する」ものを選ぶ問いにした（omc で 4 つとも確認: Typo・TypeMis は checkModel 失敗、Decay は両方成功、NoRoot は Invalid root で simulate 失敗）。
- S-DBG-012: 4 つとも同じ長さの「疑う箇所」の選択肢にした。
- S-DBG-013: 「個数 1・2 で失敗」と書いていた設問文をやめ（S-EQN-001 の答えを漏らしていた）、4 案（2 * x・2 * der(x)・der(y) = 2 * x・x ^ 2）の y(1) を omc で測った（0.7358・-0.7358・1.2642・0.1353）。
- S-INH-005: 4 つとも先頭に付ける接頭辞（replaceable・final・inner・outer）にした。final・inner は requires to be replaceable、outer は found on outer element のエラーと確認。
- S-INH-008: 4 つとも書き方の案にした（`k = 2` は Non-array modification … missing 'each' のエラー、`{2, 2}` は寸法の不一致、`c(each k = 2)[3]` は構文エラー、`each k = 2` だけ成功）。
- S-FNC-005: 4 つとも結果の記述にし、`simulate` に変えた（OM の Equations are not allowed in function）。
- S-ANN-009: 4 つとも `uses` の意味の候補にした（自分の版・4.1.0 以降・使う版・変換スクリプト）。
- S-ANN-002: 選択肢 0・1・10・100 をやめ、出力間隔（0.001・0.002・0.01・0.02）にした（getSimulationOptions の 5 番目が 0.002）。
- S-EQN-013: 設問文の「（導関数も含める）」を消した。
- S-CON-008: 時刻を t = 3（vc = 7.77）に変え、S-CON-003（exp(-1) を使う）と同じ計算にならないようにした。

形が決まっていない穴埋め: Z-CON-007（flattening に固定。S-CON-005 が「フラット化」を載せているので日本語では漏れる）・Z-CON-008（代数方程式）・Z-CLS-003（列挙型|enumeration）・Z-CLS-009・Z-CLS-012・Z-CNT-004（connection set に固定）・Z-CNT-008・Z-DBG-003（balanced に固定）・Z-DBG-004・Z-PKG-009・Z-ANN-003・Z-INH-009・Z-CLS-009 は上の表のとおり。Z-CNT-009 は接頭辞 `constant`（キーワード）で形が決まっているので変更なし。Z-HYB-011 は「不連続」の語（副詞）を答えにしていたので、別の規則（`reinit` は 1 つの when 方程式だけ）に替えた。

答えが例に出ていた穴埋め: Z-FNC-002（`:=`）は別の規則（複数出力の対応は output の宣言の順序）、Z-CLS-008（enumeration）は別の規則（Integer の範囲 32 ビット）に替えた。

### 答えを漏らす組

| 組 | 処置 |
| --- | --- |
| Z-INH-005 / Z-INH-009（どちらも「修飾」） | Z-INH-009 を替えた（二重修飾はエラー）。Z-INH-005 は残した |
| Z-INH-007 / Z-INH-009 | Z-INH-007 は答えが文中にあった（[[再宣言]]）ので、`b.a.k = 3` の数値の例にした（`instantiateModel` で確認） |
| Z-CNT-005 / Z-CNT-006 | 別の角度（expandable の名前・因果の接頭辞）なので両方残した。Z-CNT-006 は `RealOutput` の名前が答えを含んでいたので、input と output の 2 空欄にした |
| Z-FNC-008 / Z-HYB-001 / Z-EQN-005（pre が 3 回） | Z-HYB-001 だけ残し、Z-FNC-008（named argument）と Z-EQN-005（`fixed` の既定）を替えた |
| S-CON-004 / S-CON-010（同じモデル） | 問う角度が違う（個数／t = 2 の値）ので両方残した |
| S-CON-003 / S-CON-008（同じ exp(-1)） | S-CON-008 を t = 3 に変えた |
| S-INH-006・007・009 / Z-INH-003（constrainedby） | コードに constrainedby が載るので Z-INH-003 を替えた（partial はシミュレーションできない）。同じ理由で Z-INH-002（redeclare）も替えた（多重継承） |
| S-ANN-001 / Z-ANN-001・002、S-ANN-003 / Z-ANN-002・003 | 設問に experiment・StopTime・Tolerance が出るので Z-ANN-001・002・003 を替えた（noneFromVersion・StopTime は partial でないとシミュレーションできない・StartTime） |
| S-CNT-001・002 / Z-CNT-004 | 別の角度（作られる方程式／集まりの名前）なので残した。Z-CNT-004 は答えを英語（connection set）に固定した |

### 数

- 択一 129 枚・穴埋め 106 枚（合計 235 枚）。書き直したカードは択一 27 枚・穴埋め 28 枚で、記録した答えを消した（残り: 択一 102・穴埋め 78 問分）。
- DBG の穴埋めは 4 枚のまま。DBG の残りの規則（start 既定 0・Zeno の閾値・Ground の無い回路など）は、どれも択一の問いがすでに問うているので増やしていない。
- `theory` 12 ページ・`cards` 235 枚・`validate` ERROR 0 / WARN 0。`resolve`: 一致 102/102・穴埋め 80/80 か所・未解答 択一 27・穴埋め 28 問（2 回目の再解答の待ち）。

## 再解答（2 回目）と裁定（2026-12-11）

書き直したカード 55 問（択一 27・穴埋め 28）を、別の解き手が答えを伏せたパックだけで解き直し、`verify/` に記録した（コミット ac731e2）。
突合は択一 128/129・穴埋め 108/109 か所で、不一致は 2 件だった。

### 2 回目の表

| ID | カードの答え | 解き手 | 閉じ方 |
| --- | --- | --- | --- |
| S-EQN-012 | 3（checkModel は成功・simulate がビルド失敗） | 1（成功して cos(2 * t)） | **裁定**。原稿・記録は変えない（下記） |
| Z-INH-003 | シミュレーション | インスタンス化 | **カードを書き直した**。記録を消した（下記） |

### S-EQN-012 の裁定（`verify/mcq_answers.yaml` の `adjudicated:`）

- 設問は OpenModelica 1.27.2 の挙動を問うている。`omc 1.27.2` で自分で再実行して確かめた: `checkModel` は「Class SecondOrder has 2 equation(s) and 2 variable(s)」と成功し、
  `simulate` は「Internal error The model includes derivatives of order > 1 for: x. That is not supported.」（続けて `BackendDAEUtil.replaceDerCall failed for: der(x, 2)`）で
  「Failed to build model: SecondOrder」になった。
- 解き手の 1 は推測で、実行結果と合わない。理由を書いて閉じた（`answer: 3` は原稿の現在の答え。原稿の答えを変えると失効する）。
  カードも、記録した答え（1）も変えていない。

### Z-INH-003 の書き直し

- 旧: 「`partial` なクラスの部品を含むモデルは、そのままでは[[シミュレーション]]できない。」（答えはシミュレーション）。解き手は「インスタンス化」と答えた。
- 仕様 3.7 の 4.4 節は動詞に instantiate を使う（シミュレーションモデルで partial なクラスをインスタンス化するのはエラー）。インスタンス化は仕様の用語で、
  カードの答えのほうが緩かった。**2 つは同じものの呼び名ではない**ので、`[[主|別名]]` で並べて通すことはしなかった。
- 新: 「`partial` なクラスは、そのままでは部品として[[インスタンス化]]できない。」（答えはインスタンス化）。主語を partial なクラス自身にし、「部品として」を足したので、
  「シミュレーション」は当てはまりにくい。`topics` を `インスタンス化` に替え、`note:` に仕様 4.4 節の動詞を書いた。
  理論書 5 章 1 節の同じ規則（「そのままではシミュレーションの対象にできず」）も、「そのままではインスタンス化できず」に揃えた。
- `verify/cloze_answers.yaml` から Z-INH-003 の記録を消した（カードの文面を変えたため）。**この 1 問は未解答のまま**で、独立した解き手による再解答を待つ。
  自分では解いていない。

## 最終の数（ここまで）

- `uv run examkit resolve --exam modelica-basic`: 択一 一致 128/129（99.2%）・裁定済み 1・不一致 0・未解答 0。穴埋め 一致 108/108 か所（100.0%）・未解決 0・裁定済み 0・未解答 1 問（Z-INH-003）。
  未解答があるので exit 1（想定どおり）。
- `theory` 12 ページ、`cards` 択一 129・穴埋め 106・合計 235 枚（.apkg 340 KB）、`validate` ERROR 0 / WARN 0。
- ルート `README.md` の行は「再解答の突合中」のまま、数を更新した。`build` は依頼により走らせていない。
- 生成物（`site/` `dist/` `reports/`）はこの作業ではコミットしない（依頼）。

## 確かめていないこと

- OpenModelica 1.27.2 以外の処理系（Dymola など）の挙動。S-EQN-012 の `der(der(x))` の扱いは 1.27.2 での結果だけで、他の版・処理系では変わりうる。
- 2 回目の再解答に出さなかった書き直していないカード（択一 102・穴埋め 78 問分）は、2 回目では解き直していない（1 回目の記録のまま）。
- Z-INH-003 の新しい文面は、まだ独立した解き手に解かれていない。

## 3 回目の再解答（Z-INH-003）

- 答えを伏せた1問だけのパックを、別の解き手がパックだけで解いた。答えは「インスタンス化」。カードの答えと一致した。ほかの答え（「使用」「宣言」など）は部品としての使い方としては弱く、spec 3.7 の 4.4 節（partial なクラスはインスタンス化できない）の動詞は「インスタンス化」なので、これが妥当と判断した。
- `verify/cloze_answers.yaml` に 3 回目として記録した。裁定はしていない。カードも変えていない。
- 最終の数: `resolve` 択一 一致 128/129（99.2%）・裁定済み 1・不一致 0・未解答 0。穴埋め 一致 109/109 か所（100.0%）・未解決 0・裁定済み 0・未解答 0 問。
- `theory` 12 ページ、`cards` 択一 129・穴埋め 106・合計 235 枚、`validate` ERROR 0 / WARN 0。
- ルート `README.md` の modelica-basic の行を「再解答の突合中」から「完成」にした。
- 上の「最終の数（ここまで）」と「確かめていないこと」の Z-INH-003 に関する記述は、この回で解消した。
