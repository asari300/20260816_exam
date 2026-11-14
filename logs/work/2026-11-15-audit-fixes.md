# audit-fixes

- 日付: 2026-11-15 / ブランチ: feature/audit-fixes / 対象: 全5試験（kankoji-1kyu-1ji, kihon-joho, energy-kanrishi-netsu, shase-setsubishi-eisei, shase-setsubishi-kucho）
- 依頼: 監査で挙がった Issue #1〜#13 をすべて直し、生成物を作り直して main に取り込む。

## 決めたこと
- add-setsubishi ブランチはそのまま取り込んだ。
- add-kankoji-cloze は未コミットで穴埋めカードが0枚だった。formulas の vars と理論書の記号行だけを取り込み、cloze デッキの宣言は落とした（空のデッキを作らないため）。
- Issue ごとに Sonnet のサブエージェントを1つずつ割り当て、同時に最大3つ。サブエージェントは build を実行しない。build は調整役が1本ずつ流した（RAM が少ないため、かつ生成物の競合を避けるため）。
- #4 の原因: フックはログをメインチェックアウトに untracked で書くが、誰もコミットしていなかった。失敗も隠していたので、失敗を記録し、コミット手順を書いた。
- 今回のセッションの raw ログにはユーザーのメールアドレスが入っていたため、#12 のマスク処理が入るまでコミットしなかった。リポジトリは PUBLIC で、過去コミットにはアドレスが残っている。履歴の書き換えはオーナーに委ねる。

## やったこと
`git log --oneline main..HEAD` の各コミットで #1〜#13 を修正（選択肢末尾のひらがな、試験一覧、太字数式、フック、画像欠落の ERROR 化、tests/test_text.py、choices の区分名、再解答パック見出し、裁定の記録、fetch のタイムアウト、V108、整理、メールのマスク）。最後に README の「現状と残課題」と、生成物（site/ dist/ reports/ canon）の再生成をコミット。セッション記録も追加（マスク済み）。

## 検証
- `uv run examkit build`: exit 0、validate ERROR 0（5試験すべて）
- resolve: kankoji 160/160、kihon-joho 119/119、cloze 183/187（裁定4、未解決0）
- `uv run python tests/test_text.py`: 合格

## 残したこと
- kankoji の穴埋めカード（0枚）
- energy / kihon の formulas の vars の抜け
- MathJax の重複
- 古い解説ページ
- kankoji の選択肢末尾がひらがなの残り2件は未確認
- 過去コミットのメールアドレス（履歴の書き換えが必要）
