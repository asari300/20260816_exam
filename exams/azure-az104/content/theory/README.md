# Microsoft Azure Administrator AZ-104 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/azure-az104/index.html`、Ankiデッキは `../../../../dist/azure-az104/` にある。

## 目次

- [公式集](00-formulas.md)
- [IDとガバナンスの管理（Microsoft Entra・Azure RBAC・Azure Policy・サブスクリプション）](01-identity.md) — Microsoft Entra のユーザーとグループ・ライセンス・外部ユーザー・SSPR・Azure RBAC の組み込みロールとスコープ・Azure Policy・リソースロック・タグ・リソースグループ・サブスクリプション・コスト管理と Azure Advisor・管理グループ
- [ストレージの実装と管理（ストレージアカウント・アクセス制御・Azure Files・Blob）](02-storage.md) — ストレージアカウントの種類と冗長性・暗号化・ファイアウォールと仮想ネットワーク・SAS と保存されたアクセスポリシー・アクセスキー・Azure Files の ID ベース認証・オブジェクトレプリケーション・AzCopy と Storage Explorer・Azure Files と Blob コンテナー・アクセス層・論理的な削除・スナップショット・ライフサイクル管理・バージョン管理
- [コンピュートリソースの展開と管理（ARM・Bicep・VM・コンテナー・App Service）](03-compute.md) — ARM テンプレートと Bicep・仮想マシンの作成・ホストでの暗号化・サイズ変更・移動・ディスク・可用性セットとゾーン・仮想マシンスケールセット・Azure Container Registry・Container Instances・Container Apps・App Service プラン・スケール・証明書とカスタムドメイン・バックアップ・ネットワーク・デプロイスロット
- [仮想ネットワークの実装と管理（VNet・NSG・Bastion・エンドポイント・DNS・負荷分散）](04-network.md) — 仮想ネットワークとサブネット・VNet ピアリング・パブリック IP・ユーザー定義ルート・ネットワーク接続のトラブルシューティング・NSG とアプリケーションセキュリティグループ・有効なセキュリティ規則・Azure Bastion・サービスエンドポイントとプライベートエンドポイント・Azure DNS・Load Balancer と Application Gateway
- [リソースの監視と保守（Azure Monitor・アラート・Network Watcher・Azure Backup・Site Recovery）](05-monitor.md) — Azure Monitor のメトリックとログ・診断設定・Log Analytics ワークスペースとクエリ・アラートルールとアクショングループとアラート処理ルール・VM／ストレージ／ネットワークの Insights・Network Watcher と接続モニター・Recovery Services コンテナーと Backup コンテナー・バックアップポリシー・復元・Site Recovery とフェールオーバー・バックアップのレポートとアラート

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
