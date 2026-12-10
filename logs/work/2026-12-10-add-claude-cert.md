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
  `content/cards/mcq_cards.yaml`（45）、`cloze_cards.yaml`（26）。README の一覧に1行追加。
- 理論書に載せた例の題材は、ガイドの例題と重ならないものに差し替えた。

## 検証

- `examkit fetch / theory / cards / validate`（`build` は使わない）。cards: 択一 45・穴埋め 26・合計 71。
- validate: ERROR 0 / WARN 0。
- 生成物（site / dist / reports）は、依頼によりこのブランチには入れていない（統合側で `build` して作り直す）。

## 残したこと

- 再解答（resolve）の記録は未作成（`verify/` は空）。
- 〔補足〕の項目は、公式ドキュメントで裏が取れたら本文とカードに昇格できる。
- 現行ドキュメントの変化が速い項目（モデルごとの `tool_choice` 制約、beta 機能）は、受験前に再確認が要る。
