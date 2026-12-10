# HashiCorp Certified Terraform Associate Associate (004) 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/terraform-associate/index.html`、Ankiデッキは `../../../../dist/terraform-associate/` にある。

## 目次

- [公式集](00-formulas.md)
- [Infrastructure as Code（IaC）と Terraform](01-iac.md) — IaC とは何か・利点・Terraform の仕組み（宣言的な構成・プロバイダー・状態・計画と適用）・マルチクラウド／ハイブリッド／特定のサービスに依存しない運用
- [Terraform の基礎（プロバイダー・バージョン・複数プロバイダー・状態）](02-fundamentals.md) — プロバイダーの宣言・バージョン制約・ロックファイル・provider ブロックと alias・複数プロバイダーの構成・状態（state）の役割と中身
- [Terraform の基本ワークフロー（init・validate・plan・apply・destroy・fmt）](03-workflow.md) — init・validate・plan・apply・destroy・fmt の役割と主なオプション・計画の読み方・保存した計画・終了コード
- [Terraform の構成（resource・data・変数・型・式と関数・依存関係・条件・機密情報）](04-configuration.md) — resource と data・参照と暗黙の依存・変数と出力と優先順位・複合型・式と関数と count/for_each/dynamic・depends_on と lifecycle・custom condition・機密情報（sensitive・ephemeral・write-only・Vault）
- [モジュール（source・変数のスコープ・呼び出し・バージョン）](05-modules.md) — モジュールとは・root と child・source の種類（ローカル・レジストリ・Git など）・入力と出力とスコープ・count/for_each・providers の受け渡し・バージョン制約・標準構成
- [状態（state）の管理（ローカルバックエンド・ロック・リモートバックエンド・ドリフト）](06-state.md) — ローカルバックエンド・状態のロック・backend ブロックとリモート状態・バックエンドの変更と移行・ワークスペース・terraform_remote_state・ドリフトと refresh-only
- [Terraform によるインフラの維持（import・状態の確認と変更・詳細ログ）](07-maintain.md) — 既存インフラの取り込み（import ブロックと terraform import・設定の生成）・terraform state の各コマンド・moved/removed ブロック・-replace と -target・TF_LOG による詳細ログ
- [HCP Terraform（ワークスペースとプロジェクト・実行・協調とガバナンス・連携）](08-hcp.md) — HCP Terraform とは・VCS／CLI／API の 3 つの実行方式とリモート実行・ワークスペースとプロジェクト・チームと権限・変数と変数セット・ポリシー・run trigger・プライベートレジストリ・ヘルスチェック・動的な認証情報

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
