# add-claude-cert

- 日付: 2026-12-10 / ブランチ: feature/add-claude-cert / 対象: claude-cca-foundations（Claude Certified Architect – Foundations、CCAR-F）
- 依頼: `kind: syllabus` の新試験として、試験ガイドの5分野ごとに理論1章と、択一・穴埋めカードを足す。

## 決めたこと

- **取得元**: 試験ガイドは認証ページ（skilljar）から辿れる公開 S3 の PDF。ログイン不要で、保存済みのものと同一だった。
  © Anthropic なので `sources/.gitignore` で `pdf/` を除外し、理論は言い換えで書いた。
- **例題は使わない**: ガイド付録の例題は写しも言い換えもしない。カードは公式ドキュメントで確認した事実からオリジナルで作った。
- **ガイドと現行ドキュメントが食い違う箇所は両論併記**: Task／Agent ツール名、`tool_choice` の any／tool が一部の新モデルで 400、
  `allowed-tools` は制限ではなく事前承認、commands の skills への統合、構造化出力の方式、`stop_reason` の値、バッチの SLA、
  few-shot の数（ガイド 2〜4／公式 3〜5）、「lost in the middle」と context rot、`--bare` は CLAUDE.md を読まない。
- **〔補足〕**: 公式ドキュメントで確認できなかった一般的な設計原則（エスカレーション基準、層別サンプリング、確信度の較正など）は
  理論書に〔補足〕と明記し、カードの根拠には使わない。
- **受験資格**: 公式ページが示す現状（Claude Partner Network の所属者のみ）を exam.yaml と README に明記した。料金・モデル名は載せない。
- **公式デッキ・理論デッキ**: 計算式が無いので `formulas.yaml` は空（gcp-ace と同じ）。

## やったこと

- `exams/claude-cca-foundations/exam.yaml`、`sources/`、`content/theory/01〜05`（約 23〜35 KB）、`formulas.yaml`、`anki-import.md`、
  `content/cards/mcq_cards.yaml`、`cloze_cards.yaml`。README の一覧に1行追加。
- 理論書に載せた例の題材は、ガイドの例題と重ならないものに差し替えた。

## 検証

- `examkit fetch / theory / cards / validate`（`build` は使わない）。cards（初版）: 択一 45・穴埋め 26。
- validate: ERROR 0 / WARN 0。
- 生成物（site / dist / reports）は、依頼によりこのブランチには入れていない（統合側で `build` して作り直す）。

## 残したこと

- 再解答（resolve）の記録は未作成（`verify/` は空）。
- 〔補足〕の項目は、公式ドキュメントで裏が取れたら本文とカードに昇格できる。
- 現行ドキュメントの変化が速い項目（モデルごとの `tool_choice` 制約、beta 機能）は、受験前に再確認が要る。

## カードの拡充（穴埋め125・穴埋め選択125）

- **配分**: 分野の比率 27/18/20/20/15 に比例させ、穴埋め・穴埋め選択とも 34/22/25/25/19 枚（計125）。
  ID は `Z-<AGENT|TOOL|CODE|PROMPT|CTX>-NNN`、`S-…-NNN`。既存の ID はすでにこの形式で、番号を詰め直した（公開前）。
- **既存カードの見直し**: 試験ガイドと現行ドキュメントで食い違う点を避けた。
  few-shot の例の数（Z-PROMPT-003 / S-PROMPT-002）、skill の `allowed-tools`（S-CODE-006）、`clear_tool_uses_20250919`（Z/S-CTX）は削除して別の内容に置き換えた。
  Agent ツールは「Agent（旧称 Task）」と書き、`[[Agent|Task]]` で両方を受ける。`tool_choice` の any/tool は「対応するモデルの場合」と明記。
  答えが説明的な句だった Z-TOOL-005（成功の空の結果）は、単語の答えに直した。解説は各選択肢の誤りの理由を書く形に広げた。
- **作り方**: 択一ごとの正答位置を A〜D に均等に振るため、生成スクリプトで位置を割り当てた（原稿は完成した YAML を直接コミット）。
  数値の選択肢（50%、400/401/429/529）は昇順に固定。
- **シナリオ形式**: 穴埋め選択のうち約半数は「失敗が起きている。最初に直すのは[[]]」型の設計上の状況。
  ガイドの例題12問と同じ状況（get_customer の飛ばし、/review の置き場所、microservices の plan mode など）は避け、同じ原則を別の状況で問う。
- **使わなかった記述**: 理論書で〔補足〕とされたもの（lost in the middle、エスカレーションの3基準、層別サンプリング、確信度の較正、
  `calculated_total` などの名前、入出力例の 2〜3 個、`errorCategory`・`isRetryable` の名前）。
  `${VAR}` の記法は `$` を含むので、環境変数の参照とだけ書いた。
- **事実の確認**: CLAUDE.md の @import は最大4段・1ファイル200行未満（code.claude.com/docs/en/memory）、
  バッチは50%・10万件か256MB・24時間・29日・custom_id の形式（platform.claude.com/docs/en/build-with-claude/batch-processing）。理論書と一致していた。理論書の誤りは見つからなかった。

## 検証（カード拡充後）

- `examkit cards`: 択一125・穴埋め125・合計250。`examkit validate`: ERROR 0 / WARN 0。
- 再解答（resolve）は未実施。`verify/` は空で、250枚とも再解答待ち。

## 残したこと（追記）

- 再解答の記録と、その不一致の裁定。
- 生成物（site / dist / reports）は統合側で作る。
