# Google Cloud Associate Cloud Engineer ACE 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/gcp-ace/index.html`、Ankiデッキは `../../../../dist/gcp-ace/` にある。

## 目次

- [公式集](00-formulas.md)
- [クラウド環境の設定（リソース階層・組織ポリシー・ID 管理・課金）](01-setup.md) — リソース階層（組織・フォルダ・プロジェクト）・組織ポリシー・IAM の付与と Cloud Identity・API の有効化・クォータ・Cloud Asset Inventory・Workforce Identity Federation・課金アカウントと予算・課金のエクスポート・gcloud CLI の基本
- [クラウドソリューションの計画と実装（コンピュート・ストレージとデータ・ネットワーク・IaC）](02-implement.md) — コンピュートの選択（Compute Engine・GKE・Cloud Run・Cloud Run functions）・VM の起動とディスク・マネージドインスタンスグループ・Spot VM・GKE の種類と配備・イベント駆動・データ製品とストレージ製品の選択・Cloud Storage のクラス・VPC とファイアウォール・VPN と Interconnect・ロードバランサー・Network Service Tiers・IaC
- [クラウドソリューションの安定運用（コンピュート・ストレージ・ネットワークの管理とモニタリング）](03-operate.md) — VM への接続・スナップショットとイメージ・GKE のノードプールと Pod の自動スケール・Cloud Run のリビジョンとトラフィック分割・Cloud Storage の保護とライフサイクル・DB のバックアップ・CMEK・サブネットの拡張・静的 IP とルート・Cloud DNS と Cloud NAT・Cloud Monitoring のアラート・Cloud Logging のログバケットとシンク・監査ログ・診断ツール・Ops Agent
- [アクセスとセキュリティの構成（IAM・サービスアカウント・ID 連携）](04-access.md) — IAM の許可ポリシーと継承・基本ロール／事前定義ロール／カスタムロール・ポリシーの表示と変更・サービスアカウントの種類と作成・リソースへのアタッチと actAs・なりすまし（impersonation）と短期認証情報・サービスアカウントキーを避ける理由・GKE のワークロードの認証・Workload Identity Federation

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
