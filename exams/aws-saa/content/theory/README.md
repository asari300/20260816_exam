# AWS Certified Solutions Architect - Associate SAA-C03 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/aws-saa/index.html`、Ankiデッキは `../../../../dist/aws-saa/` にある。

## 目次

- [公式集](00-formulas.md)
- [安全なアーキテクチャの設計（アクセス管理・ワークロード保護・データ保護）](01-secure.md) — IAM のポリシー評価・STS とクロスアカウント・Organizations と SCP・フェデレーション・VPC のセキュリティ部品（セキュリティグループと NACL）・WAF と Shield・脅威検出サービスの使い分け・KMS と鍵ポリシー・暗号化の保存時と転送時・S3 のデータ保護・バックアップ
- [回復力の高いアーキテクチャの設計（疎結合・スケーリング・高可用性・災害対策）](02-resilient.md) — SQS・SNS・EventBridge・Kinesis・Step Functions による疎結合とイベント駆動・ステートレス設計と水平スケール・API Gateway・コンテナとサーバーレスの選択・ロードバランサーの種類・キャッシュ・マルチ AZ とマルチリージョン・Route 53 のルーティング・バックアップと復旧の4方式・RTO と RPO・RDS Proxy・可用性の直列と並列
- [高性能なアーキテクチャの設計（ストレージ・コンピュート・データベース・ネットワーク・データ取り込み）](03-performant.md) — S3・EBS・EFS・FSx の選択と性能設定・EC2 のインスタンスファミリーと Auto Scaling のスケーリングポリシー・Lambda とコンテナの性能・DB エンジンの選択（RDS・Aurora・DynamoDB・ElastiCache・Redshift）・VPC 接続（ピアリング・Transit Gateway・VPN・Direct Connect・PrivateLink）・CloudFront と Global Accelerator・Kinesis・Glue・Athena・データレイク
- [コスト最適化アーキテクチャの設計（ストレージ・コンピュート・データベース・ネットワーク）](04-cost.md) — S3 のストレージクラスとライフサイクル・EBS と EFS のコスト・購入オプション（オンデマンド・Savings Plans・リザーブド・スポット）・サイズの最適化と停止・DynamoDB のキャパシティモードと Aurora Serverless・NAT ゲートウェイと VPC エンドポイント・データ転送料金・Direct Connect と VPN の選択・コスト管理ツール（Cost Explorer・Budgets・CUR・コスト配分タグ）

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
