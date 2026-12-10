# Claude Certified Architect – Foundations CCAR-F 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/claude-cca-foundations/index.html`、Ankiデッキは `../../../../dist/claude-cca-foundations/` にある。

## 目次

- [公式集](00-formulas.md)
- [エージェント設計とオーケストレーション（ループ・サブエージェント・フック・セッション）](01-agentic.md) — エージェントループと stop_reason・coordinator と subagent の分担・Agent ツールと AgentDefinition・並列起動・前提条件ゲートと引き継ぎ・フック（PreToolUse／PostToolUse）・タスク分解（prompt chaining と動的分解）・resume と fork
- [ツール設計と MCP 連携（説明・エラー応答・ツールの配分・MCP サーバー・組み込みツール）](02-tools.md) — ツール説明の書き方と名前の重なり・isError と構造化エラー・ツール数と tool_choice・MCP の3つの機能（tools／resources／prompts）・.mcp.json とスコープ・環境変数の展開・Read／Write／Edit／Bash／Grep／Glob の使い分け
- [Claude Code の設定とワークフロー（CLAUDE.md・rules・skills・plan mode・CI）](03-claude-code.md) — CLAUDE.md の階層と @import・.claude/rules と paths・skills とカスタムコマンド（context: fork／allowed-tools／argument-hint）・plan mode と直接実行・Explore subagent・反復的な改善（入出力例・テスト駆動・interview）・-p と --output-format／--json-schema による CI 利用
- [プロンプト設計と構造化出力（明示的な基準・few-shot・スキーマ・検証と再試行・バッチ・複数パスのレビュー）](04-prompting.md) — 明確な基準で誤検出を減らす・few-shot の使い方・tool use と JSON スキーマによる構造化出力・tool_choice の3値・nullable と enum の設計・検証と再試行（限界を含む）・Message Batches API と custom_id・独立レビューと複数パスのレビュー
- [コンテキスト管理と信頼性（情報の保持・エスカレーション・エラー伝播・探索・人のレビュー・出典の保持）](05-context.md) — ケースファクトと段階的要約の危険・ツール出力の絞り込み・位置による効果・エスカレーションの基準・構造化されたエラー伝播・スクラッチパッドと /compact・層別サンプリングと確信度の較正・クレームと出典の対応・矛盾と日付の扱い

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
