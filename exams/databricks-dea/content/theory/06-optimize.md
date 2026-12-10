---
title: トラブルシューティング・監視・最適化（Jobs の実行履歴・Spark UI・Liquid Clustering・予測最適化）
order: 6
field: トラブルシューティング・監視・最適化
desc: Lakeflow Jobs の実行履歴とステータス・Spark UI のステージ指標（スキュー・シャッフル・スピル）・AQE・ソルティング・Liquid Clustering とパーティション・Z-order・OPTIMIZE と VACUUM・予測最適化・クラスター起動失敗・ライブラリの競合・メモリ不足の切り分け
---

# トラブルシューティング・監視・最適化（Jobs の実行履歴・Spark UI・Liquid Clustering・予測最適化）

この分野は試験ガイドで **10%**（45問中およそ4〜5問）。**症状から原因を切り分ける**問題が中心：「1つのタスクだけ極端に遅い」→スキュー、「ディスクへの書き出し」→スピル、「Timed Out」→しきい値、など。

| 試験ガイドの項目（言い換え） | 節 |
| --- | --- |
| 6.1 Jobs の実行履歴で、現在の実行時間を過去の基準と比べ性能の傾向を見る | 1・2 |
| 6.2 Jobs の UI でステータス・DAG のタスクグラフ・実行時間と失敗率からパイプラインの健全性を監視 | 1・2 |
| 6.3 Spark UI のステージ指標から、スキュー・シャッフル・ディスクスピルなどのボトルネックを特定 | 3・4 |
| 6.4 Liquid Clustering と予測最適化の特徴 | 5・6・7 |
| 6.5 クラスターの起動失敗・ライブラリの競合・メモリ不足の診断 | 8・9・10 |

---

## 1. Jobs の UI で監視する

| 場所 | 内容 |
| --- | --- |
| **Jobs & Pipelines の一覧** | 各ジョブの作成者・トリガー・**直近5回の結果**。名前・ID・タグ・種類・所有者・Run as で絞り込める |
| **Runs タブ（全体）** | 実行中と最近の実行（**Airflow や Azure Data Factory など外部ツールが起動した実行も**含む）、**終了した実行数のグラフ**、**エラーの種類の上位5件**、**過去 60 日**の一覧 |
| **Runs タブ（1つのジョブ）** | **マトリクスビュー**と**リストビュー** |
| **ジョブ実行の詳細** | **Graph**（タスクの DAG）・**Timeline**（長いタスクと重なり）・**List** |
| **タスク実行の履歴** | For each は反復の表を**「失敗した反復のみ」**で絞れる |

**マトリクスビュー**：先頭に「実行の合計時間」の行、その下にタスクごとのセル。**緑＝成功、赤＝不成功、ピンク＝スキップ、黄＝再試行待ち、灰＝保留・キャンセル・タイムアウト**。**バーの高さが実行時間**なので、過去の実行と並べて**実行時間の傾向**（基準との比較）を見られる。

**ジョブ実行のステータス**：**末端のタスク（下流の無いタスク）**で決まる。

| ステータス | 意味 |
| --- | --- |
| **Succeeded** | すべてのタスクが成功 |
| **Succeeded with failures** | 一部のタスクは失敗したが、**末端のタスクはすべて成功** |
| **Failed** | 末端のタスクが1つ以上失敗 |
| **Skipped** | 例：**最大同時実行数**を超えた |
| **Timed Out** | 実行がタイムアウトを超えた |
| **Canceled** | ユーザー操作などでキャンセル |

- 他に Queued・Pending・Running・Canceling。個々のタスクは **Disabled** もある。
- 実行時間が設定した期待時間を超えると、マトリクス・リスト・実行の画面に**警告**が出る。
- **上流のブロッカー**は、Graph ビューで**どのタスクで止まったか・Upstream failed か**を見て探す。
- Databricks は**実行履歴を 60 日**保持する。長く残すなら**エクスポート**する。
- **システムテーブル `system.lakeflow`** のスキーマで、アカウント全体のジョブとタスクの実行記録を照会できる。課金テーブルと結合して**コストを監視**できる。
- **サーバーレスのジョブ**は、クエリのメトリクスとパフォーマンスの洞察が加わる。

> **引っかけ**：ジョブが **Succeeded with failures** なのは「**末端が成功**」しているから。途中のタスクが失敗しても、**下流の末端が成功**していればこの状態。

> **引っかけ**：実行履歴の保持は **60 日**。

出典：<https://docs.databricks.com/aws/en/jobs/monitor>

---

## 2. 通知・時間のしきい値

- **Run duration** の **Warning**（期待時間）と **Timeout**（打ち切り）を使い分ける。**Warning はイベントを出すだけ**で実行は止めない。**Timeout で状態が Timed Out** になる。
- 通知は**タスク単位・ジョブ単位**。遅いジョブの検知には Warning のイベントを通知に使う。
- **Timed Out** を直すのは、**タスクのタイムアウトのしきい値**（分野4）。

---

## 3. Spark UI で調べる

**Spark UI** は、どのジョブが動き、各**ステージ**にどれだけ時間がかかり、どれだけデータが動き、どこでタスクが失敗したかを示す。コンピュートのページの **Spark UI** から開く。**サーバーレスでは Spark UI と Spark ログは使えない**（分野1）。

**遅いワークロードの調べ方**

1. ジョブのタイムラインで大きな問題を探す。
2. **最も長いステージ**を調べる。
3. **スキュー**や**スピル**を探す。
4. 最長ステージが **I/O バウンド**か確かめる。
5. その他の原因を調べる。

**ステージのページの Summary Metrics**

| 症状 | 見るところ | 判断 |
| --- | --- | --- |
| **データスキュー** | タスクの所要時間の **Max** と **75 パーセンタイル**、シャッフル読み取りの **Min/Median/Max** | **Max が 75 パーセンタイルより 50% 以上長い**ならスキューの可能性。健全なステージでは両者がほぼ同じ。**1つのタスクだけ極端に遅く、読み取りサイズが突出**していれば典型的なスキュー |
| **ディスクへのスピル** | ステージの詳細の上部の**スピルの統計** | **実行メモリ**（シャッフル・結合・ソート・集約に使う領域）が足りず、データを**メモリからディスクへ書き出した**。統計が無ければスピル無し |
| **シャッフル** | シャッフル読み書きのサイズ | ステージ間のデータ移動。`spark.sql.shuffle.partitions` の設定と、結合・集約の設計が影響 |

### 対処の型

| 問題 | 対処 |
| --- | --- |
| **スピル** | `spark.sql.shuffle.partitions = auto` にする／処理する**行・列・大きな値**を減らす／**メモリの多いインスタンス**にする（複雑な結合の ETL は**少数の大きなワーカー**）／ストリーミングは入力レートを制限 |
| **スキュー** | まず **AQE が処理しているか**確認（下記）／AQE のしきい値（`skewedPartitionFactor`・`skewedPartitionThresholdInBytes`）を調整／**ソルティング**（偏ったキーにランダムな接尾辞を付け、**2段階で集約**）／格納テーブルの配置が原因なら **Liquid Clustering**／偏った書き込みには `REBALANCE` ヒント（**AQE が必要**） |
| スキューでもスピルでもない | **I/O バウンド**を疑う（読み取りが遅い。小さいファイルの多さ・データレイアウト） |

> **引っかけ**：「**スキューにはクラスターを大きくする**」は効かない。偏った**1つの重いタスク**は台数を増やしても残る。**キーの分散**（ソルティング等）で対処する。

> **引っかけ**：「**`spark.sql.shuffle.partitions` を減らす**」とパーティションが**大きく**なり、スキューもスピルも悪化する。スピルには **`auto`**。

出典：<https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/> ・ <https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/long-spark-stage-page>

---

## 4. AQE（適応型クエリ実行）

**AQE** は実行時の統計で計画を最適化する。Databricks では**既定で有効**。

| 機能 | 設定（既定） |
| --- | --- |
| ソートマージ結合を**ブロードキャスト結合へ切り替え** | `spark.databricks.adaptive.autoBroadcastJoinThreshold`（**30 MB**） |
| 小さな**シャッフルパーティションを結合（coalesce）** | `spark.sql.adaptive.coalescePartitions.enabled`（**true**） |
| **スキュー結合**の処理 | `spark.sql.adaptive.skewJoin.enabled`（**true**） |
| 空のリレーションの伝播 | `spark.databricks.adaptive.emptyRelationPropagation.enabled`（true） |

- **スキュー処理の対象は、ソートマージ結合とシャッフルハッシュ結合のみ**。**ブロードキャスト結合や、`groupBy` の集約は対象外**。
- パーティションがスキューとみなされる条件：**中央値の `skewedPartitionFactor`（既定 5.0）倍**を超え、かつ **`skewedPartitionThresholdInBytes`（既定 256 MB）** を超えるとき。
- スキュー結合の**ヒント**（`SKEW('orders','o_custId')`）は**不要**（既定で AQE が処理）で、ページ自体も更新されない旨が書かれている。
- `spark.sql.shuffle.partitions` の既定は **200**。**`auto`** で計画と入力サイズから決まる。

```python
# ソルティングの例：偏ったキーに乱数の接尾辞を付けて2段階で集約する
from pyspark.sql import functions as F
N = 16
salted = df.withColumn("salt", (F.rand() * N).cast("int"))
partial = salted.groupBy("customer_id", "salt").agg(F.sum("amount").alias("s"))
result  = partial.groupBy("customer_id").agg(F.sum("s").alias("total"))
```

> **引っかけ**：AQE のスキュー処理が**効くのは結合**。**集約（`groupBy`）の偏りには自動では効かない**ので、ソルティングの出番。

出典：<https://docs.databricks.com/aws/en/optimizations/aqe> ・ <https://spark.apache.org/docs/latest/sql-performance-tuning.html>

---

## 5. Liquid Clustering

**Liquid Clustering** は、**パーティションと `ZORDER` に代わる**データレイアウト手法。**クラスタリングキーを、既存データを書き直さずに変更できる**。

```sql
CREATE TABLE main.sales.events (event_id BIGINT, ts TIMESTAMP, customer_id STRING)
CLUSTER BY (ts, customer_id);

ALTER TABLE main.sales.events CLUSTER BY (customer_id);     -- キーの変更（データは書き直さない）
ALTER TABLE main.sales.events CLUSTER BY NONE;              -- 無効化（今後のクラスタリングを止める）
OPTIMIZE main.sales.events;                                 -- 増分でクラスタリング
OPTIMIZE main.sales.events FULL;                            -- 全データの再クラスタリング（Runtime 16.0 以上）

CREATE TABLE main.sales.t2 (...) CLUSTER BY AUTO;           -- キーを Databricks が選ぶ（自動 Liquid Clustering）
```

| 項目 | 内容 |
| --- | --- |
| 対象 | **Delta テーブル**と管理 Iceberg テーブル。ストリーミングテーブル・マテリアライズドビューにも適用 |
| **互換性** | **パーティション（`PARTITIONED BY`）や `ZORDER` とは併用できない** |
| キー | **最大 4 つ**。統計が収集されている列（既定で**先頭 32 列**）。型は日付・タイムスタンプ・文字列・整数・浮動小数点・decimal など。**struct・map・array は不可**（struct の中のフィールドは可） |
| **増分** | `OPTIMIZE` は**クラスタリングが必要なファイルだけ**書き換える。**初回有効化・キー変更の直後は `OPTIMIZE ... FULL`** |
| 書き込み時のクラスタリング | `INSERT INTO`・CTAS/RTAS・Parquet からの `COPY INTO`・append で、**一定のサイズを超える**とき |
| 自動 | **`CLUSTER BY AUTO`**（自動 Liquid Clustering）はクエリのワークロードからキーを選ぶ。**予測最適化が前提** |
| ランタイム | Delta の GA：**Runtime 15.4 LTS 以上**。`OPTIMIZE` でのトリガー：13.3 LTS 以上 |

> **引っかけ**：`CREATE TABLE ... CLUSTER BY (...) PARTITIONED BY (...)` のように**併用はできない**。

> **引っかけ**：キー変更（`ALTER TABLE ... CLUSTER BY`）は**既存データを書き直さない**。新しいキーで揃えたいなら `OPTIMIZE ... FULL`。パーティションの変更は**テーブルの書き直し**が要る。

出典：<https://docs.databricks.com/aws/en/delta/clustering> ・ <https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-table-using>

---

## 6. パーティション・Z-order・Liquid Clustering の比較

| | パーティション | `OPTIMIZE ... ZORDER BY` | Liquid Clustering |
| --- | --- | --- | --- |
| 方式 | 列の値ごとにディレクトリを分ける | 複数列でファイル内のデータを**並べ替え**て近くに置く（`OPTIMIZE` の一部） | クラスタリングキーでデータをまとめる。**増分** |
| キー変更 | **テーブルの書き直し**が必要 | 実行のたびに指定できる | **`ALTER TABLE ... CLUSTER BY`**（書き直し不要） |
| 併用 | ZORDER とは併用可 | パーティションと併用可 | **どちらとも併用不可** |
| 対象 | — | **Liquid Clustering の無い** Delta テーブルのみ | Delta・管理 Iceberg |
| 公式の位置づけ | — | **Liquid Clustering を推奨**（他のレイアウト手法より） | **推奨** |

- **`OPTIMIZE`** は小さなファイルを**コンパクション**（ビンパッキング）する。**冪等**：同じデータセットに2回実行しても2回目は**何も変えない**。読み取り側は**スナップショット分離**で、`OPTIMIZE` はデータを変えないので結果は同じ。
- **自動コンパクション**は小さなファイルを自動で結合する。
- `OPTIMIZE` の実行頻度は、まず**毎日（夜間）**から。**管理テーブルは予測最適化に任せられる**。

> **引っかけ**：「ZORDER と Liquid Clustering を**組み合わせて**さらに速く」は誤り。**ZORDER は Liquid Clustering の無いテーブル用**。

出典：<https://docs.databricks.com/aws/en/delta/optimize> ・ <https://docs.databricks.com/aws/en/delta/clustering>

---

## 7. 予測最適化（Predictive Optimization）

**Unity Catalog の管理テーブル**（Delta と Iceberg）の保守を**自動で実行**する機能。

| 項目 | 内容 |
| --- | --- |
| 実行する操作 | **`OPTIMIZE`・`VACUUM`・`ANALYZE`**（全文検索インデックスの `REFRESH INDEX` も）。**`OPTIMIZE` で Z-order は行わない** |
| 既定 | **既定で有効** |
| 対象 | **Unity Catalog の管理テーブル**。**外部テーブルと、OpenSharing の受信側テーブルは対象外** |
| 有効化・無効化 | アカウント（アカウントコンソールの Settings > Feature enablement）、**`ALTER CATALOG / SCHEMA / TABLE ... {ENABLE｜DISABLE｜INHERIT} PREDICTIVE OPTIMIZATION`**。所有者か **MANAGE** 権限が必要 |
| コンピュート | **サーバーレスのコンピュート（ジョブ向け）**で実行。サーバーレスのジョブの SKU で課金 |
| 追跡 | `system.storage.predictive_optimization_operations_history` |
| `VACUUM` の保持 | `delta.deletedFileRetentionDuration`（既定 **7 日**）に従う |
| 前提 | Premium プラン以上・対応リージョン・SQL ウェアハウスまたは Runtime 12.2 LTS 以上。**Databricks のコンピュートからのコミットが一度必要** |
| Liquid Clustering との関係 | **自動 Liquid Clustering でキー選択**を行い、`OPTIMIZE` も自動で回す。**予測最適化を使うなら、スケジュールした `OPTIMIZE` ジョブは無効にする** |

```sql
ALTER TABLE main.sales.events DISABLE PREDICTIVE OPTIMIZATION;
DESCRIBE TABLE EXTENDED main.sales.events;      -- 'Predictive Optimization' の欄で確認
```

> **引っかけ**：予測最適化は**外部テーブルには効かない**。外部テーブルの保守は自分で `OPTIMIZE`・`VACUUM` を回す。

> **引っかけ**：予測最適化は `VACUUM` も行うが、**保持期間（7 日）を過ぎたファイル**だけを消す。タイムトラベルで戻したい版を残したいなら保持期間の設定を見直す（分野1）。

出典：<https://docs.databricks.com/aws/en/optimizations/predictive-optimization>

---

## 8. クラスターの起動失敗

**まず見る場所**：**コンピュートのイベントログ**（起動失敗の最初の手がかり）、**コンピュートのログ**（Spark コンテナのエラー）。

| 症状・ログ | 原因の方向 | 確かめること |
| --- | --- | --- |
| コンピュートが応答しない。ログに **`Node daemon ping timeout in 600000 ms`** | **ルーティングやファイアウォールが、ノードからコントロールプレーンへの通信を遮断** | ワークスペースのサブネット内のインスタンスから**ポート 443**（Web アプリ・セキュアトンネルのリレー・S3・STS・Kinesis のエンドポイント）への接続。通信できるのに API が失敗するなら**ファイアウォールの SSL インスペクション**を疑う |
| **`failed to launch spark container on instance`** | ノードが**AWS STS に到達できず**、ルートの S3 バケットにアクセスできない（データ流出対策・VPC エンドポイント・ファイアウォールで起こりやすい） | **グローバルな STS エンドポイントを許可**するか**リージョンの STS VPC エンドポイント**を使う。セキュリティグループの不一致も |
| **`METASTORE_DOWN`** イベント | Web アプリケーションファイアウォール（Squid などのプロキシ）が、コンピュートに必要なサービスを**遮断** | WAF の経由をやめる／許可する |

- 起動の失敗は、**ネットワークと権限**（クラウド側）の問題が多い。**クラウドのクォータ・インスタンスの在庫・init スクリプトの失敗**などもよくある原因だが、確認したドキュメントのページには含まれていない〔補足：init スクリプトの失敗やクォータ不足による起動失敗は一般的な原因として記述。具体的な終了コードは確認していない〕。

出典：<https://docs.databricks.com/aws/en/compute/troubleshooting/>

---

## 9. ライブラリの競合

- **コンピュート単位（compute-scoped）**のライブラリ：コンピュート上の**すべてのノートブックとジョブ**で使える（Python・JAR・R）。
- **ノートブック単位（notebook-scoped）**：`%pip install` で、**そのノートブックのセッションだけ**（Python・R）。**セッションごとに再インストールが必要**。JAR は不可。
- **サーバーレス**や環境で依存関係を管理するコンピュートは、クラスターライブラリではなく**環境（base environment）**を使う。

**同じ名前の `import` が複数の場所にあるときの優先順位（高い順）**

| 順 | 場所 |
| --- | --- |
| 1 | カレントディレクトリ（Git フォルダのみ） |
| 2 | Git フォルダのルート（Git フォルダのみ） |
| 3 | **ノートブック単位**のライブラリ（`%pip`） |
| 4 | **コンピュート単位**のライブラリ |
| 5 | **Databricks Runtime 組み込み**のライブラリ |
| 6 | カレントディレクトリ（Git フォルダの外） |
| 7 | `sys.path` に追加したワークスペースファイル |

- 組み込みのバージョンを**上書き**したいなら、必要な版を**ノートブック単位またはコンピュート単位**で入れる。ランタイムが何を同梱するかは、リリースノートの **System Environment** で確認する。
- **init スクリプトでのライブラリ導入は推奨されない**（組み込みより先か後かが不定）。
- ライブラリは**ワークスペースファイルか Unity Catalog ボリューム**に置くのが推奨（DBFS ルートは**Runtime 15.1 以降で既定で無効**）。ボリュームからのインストールには **READ VOLUME**（＋ USE CATALOG・USE SCHEMA）。
- **Standard アクセスモード**では、Maven 座標や JAR のパスを**許可リスト**に載せる必要がある（`MANAGE ALLOWLIST` 権限）。
- ライブラリのインストール失敗は、ライブラリのページの**「Diagnose error」**で原因を調べる。

> **引っかけ**：`%pip` で入れたライブラリは**他のノートブックには効かず**、セッションが終われば消える。全員で使うなら**コンピュート単位**（または環境）。

出典：<https://docs.databricks.com/aws/en/libraries/>

---

## 10. メモリ不足（OOM）の切り分け

〔補足：この節のうち、JDBC の `fetchSize` とサーバーレスの制限以外は、取得したドキュメントのページに OOM を専門に扱う記述が無く、Spark の一般的な理解による整理〕

| 症状 | 原因の方向 | 対処 |
| --- | --- | --- |
| **ドライバー**の OOM | `collect()`・`toPandas()`・巨大な結果の取得、**ブロードキャストが大きすぎる**、ドライバー上の Python 処理（REST で大量取得など） | 結果を**ドライバーに集めない**（書き出す・集計してから取る）。ブロードキャスト対象を絞る。ドライバーのノードを大きく |
| **executor** の OOM | **スキュー**で1パーティションが巨大、パーティション過少、行や列が大きすぎる、シャッフル時の**スピル**多発 | `spark.sql.shuffle.partitions` を `auto`（または増やす）／**スキュー対処**（4 節）／列・行を削減／**メモリの多いノード** |
| JDBC 読み取りでの OOM | **`fetchSize` が大きすぎる** | `fetchSize` を下げる（分野2） |
| サーバーレス | PySpark の UDF のサンドボックスは **1 GiB のメモリ上限**（変更不可）。`createDataFrame` でローカルのデータから作る行の合計は **128 MB 以内** | データを分割する／UDF を避ける |

- **メモリの調整**（`spark.executor.memory`・`spark.driver.memory`）は**コンピュートの設定／ノードタイプの変更**で行う（分野3）。サーバーレスでは設定自体できない。
- 症状から**どのステージ・どのタスクで落ちたか**を **Spark UI** と**コンピュートのログ**で確かめてから対処する。

---

## 11. 判断の型（まとめ）

| 症状 | まず疑う答え |
| --- | --- |
| 1つのタスクだけ極端に遅い／Max が 75 パーセンタイルの 1.5 倍以上 | **データスキュー**（キーの偏り） |
| ステージで**スピル**の統計が出る | **実行メモリ不足**。`shuffle.partitions = auto`・列/行の削減・大きなインスタンス |
| `groupBy` の偏り | **ソルティング**（AQE は結合のみ） |
| 結合のスキュー | **AQE**（既定で有効）。しきい値の調整 |
| **Timed Out** | タスクの**タイムアウトのしきい値** |
| 過去の実行と比べて遅くなった | **実行履歴のマトリクスビュー**で傾向を見る |
| キーを変えて配置を最適化したい（書き直しなし） | **Liquid Clustering**（`ALTER TABLE ... CLUSTER BY`） |
| パーティションや Z-order をやめたい | **Liquid Clustering**（併用不可） |
| 管理テーブルの OPTIMIZE・VACUUM を自動化 | **予測最適化**（既定で有効・外部テーブルは対象外） |
| クラスターが起動しない（STS・ping timeout） | **ネットワーク・ファイアウォール・VPC エンドポイント**（イベントログから） |
| `%pip` した版が使われない／組み込みと衝突 | **ライブラリの優先順位**（ノートブック > コンピュート > 組み込み） |
