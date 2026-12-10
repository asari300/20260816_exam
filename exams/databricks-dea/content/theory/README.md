# Databricks Certified Data Engineer Associate DEA 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/databricks-dea/index.html`、Ankiデッキは `../../../../dist/databricks-dea/` にある。

## 目次

- [公式集](00-formulas.md)
- [Databricks Intelligence Platform（アーキテクチャ・Delta Lake・Unity Catalog・コンピュートの選択）](01-platform.md) — コントロールプレーンとコンピュートプレーン・Delta Lake（ACID・タイムトラベル・スキーマの強制と進化）・Unity Catalog の位置づけ・クラシックとサーバーレス・all-purpose と job compute・SQL ウェアハウスの種類・ワークロード別のコンピュート選択
- [データの取り込みとロード（COPY INTO・Auto Loader・Lakeflow Connect・JDBC/REST）](02-ingest.md) — バッチ・ストリーミング・増分の取り込みパターン・COPY INTO・Auto Loader（ディレクトリリスト／ファイル通知・スキーマ推論と進化・_rescued_data）・Lakeflow Connect のマネージドコネクタと標準コネクタ・JDBC/REST・取り込み方式の選択・半構造化データ
- [データの変換とモデリング（メダリオン・PySpark/SQL の変換・ゴールド層のオブジェクト・データ品質）](03-transform.md) — メダリオン（ブロンズ・シルバー・ゴールド）・クレンジング・結合（inner/left/broadcast/cross）・union と unionByName・列と行の操作・explode・重複排除と集計・Spark のチューニング設定・ストリーミングテーブルとマテリアライズドビューとビュー・期待（expectations）と AUTO CDC・MERGE
- [Lakeflow Jobs の活用（タスクグラフ・制御フロー・トリガー）](04-jobs.md) — ジョブ・タスク・DAG・タスクの種類・依存関係と Run if・再試行とタイムアウト・if/else と for each・修復実行・スケジュール／ファイル到着／テーブル更新／継続トリガーの使い分け
- [CI/CD の実装（Git フォルダ・Declarative Automation Bundles・Databricks CLI）](05-cicd.md) — Databricks Git フォルダ（旧 Repos）でのブランチ・コミット・プッシュ・プルリクエスト・Declarative Automation Bundles（旧 Databricks Asset Bundles）の databricks.yml・targets・変数と上書き・デプロイモード・Databricks CLI の bundle コマンド・サービスプリンシパルによる自動化
- [トラブルシューティング・監視・最適化（Jobs の実行履歴・Spark UI・Liquid Clustering・予測最適化）](06-optimize.md) — Lakeflow Jobs の実行履歴とステータス・Spark UI のステージ指標（スキュー・シャッフル・スピル）・AQE・ソルティング・Liquid Clustering とパーティション・Z-order・OPTIMIZE と VACUUM・予測最適化・クラスター起動失敗・ライブラリの競合・メモリ不足の切り分け
- [ガバナンスとセキュリティ（Unity Catalog の階層・権限・管理テーブルと外部テーブル・行フィルターと列マスク・ABAC）](07-governance.md) — Unity Catalog のオブジェクトモデルと階層・管理テーブルと外部テーブルの違いと変換・GRANT と REVOKE と権限の継承・DENY の扱い・ボリューム・行フィルターと列マスク・ABAC ポリシー・OpenSharing と Lakehouse Federation

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
