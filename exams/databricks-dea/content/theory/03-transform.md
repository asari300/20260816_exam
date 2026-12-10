---
title: データの変換とモデリング（メダリオン・PySpark/SQL の変換・ゴールド層のオブジェクト・データ品質）
order: 3
field: データの変換とモデリング
desc: メダリオン（ブロンズ・シルバー・ゴールド）・クレンジング・結合（inner/left/broadcast/cross）・union と unionByName・列と行の操作・explode・重複排除と集計・Spark のチューニング設定・ストリーミングテーブルとマテリアライズドビューとビュー・期待（expectations）と AUTO CDC・MERGE
---

# データの変換とモデリング（メダリオン・PySpark/SQL の変換・ゴールド層のオブジェクト・データ品質）

この分野は試験ガイドで **22%**（45問中およそ10問）で最大。**PySpark／SQL の変換の書き方**（結合・重複排除・explode）と、**ゴールド層のオブジェクトの使い分け**（ストリーミングテーブル・マテリアライズドビュー・ビュー・テーブル）が柱。コードを読んで結果や誤りを判断する問題が出る。プロダクト名は Databricks の現行表記のまま英語で書く（宣言型パイプラインは、旧称 Delta Live Tables〔DLT〕、Python の旧モジュール `dlt` に対応）。

| 試験ガイドの項目（言い換え） | 節 |
| --- | --- |
| 3.1 ブロンズを読み、NULL の処理と型の統一をしてシルバーへ書く | 1・2 |
| 3.2 DataFrame の結合（inner・left・broadcast・複数キー・cross）と union・union all | 3・4 |
| 3.3 列・行・テーブル構造の操作（追加・削除・分割・列名変更・フィルター・配列の explode） | 5 |
| 3.4 重複排除と集計（count・approx count distinct・mean・summary） | 6 |
| 3.5 基本的なチューニング設定（shuffle.partitions・default.parallelism・executor/driver memory・autoBroadcastJoinThreshold）と再計測 | 7 |
| 3.6 ゴールド層のオブジェクト（マテリアライズドビュー・ビュー・ストリーミングテーブル・テーブル）の違いと作り方 | 8・9 |
| 3.7 シルバー／ゴールドの信頼性のためのデータ品質チェックと検証ルール | 10・11 |

---

## 1. メダリオンアーキテクチャ

データを**ブロンズ → シルバー → ゴールド**と段階的に品質を上げる設計。公式は「**推奨のベストプラクティスだが必須ではない**」と述べる。

| 層 | 中身 | 典型的な処理 |
| --- | --- | --- |
| **ブロンズ**（生） | **検証していない生データ**を元の形式で**追記**。履歴を保持 | クラウドストレージ・メッセージバス・フェデレーションから取り込み。**検証は最小限**。多くの列を**文字列・VARIANT・バイナリ**のまま持ち、スキーマ変更に備える。再処理と監査の元になる |
| **シルバー**（検証済み） | ブロンズ（またはシルバー）を読み、シルバーへ書く | **クレンジング・重複排除・正規化・NULL 処理・型変換・スキーマの強制と進化・データ品質チェック・遅延データ・結合**。**集計していない**検証済みのレコードを少なくとも1表現持つ |
| **ゴールド**（拡張） | 分析・ダッシュボード・ML・アプリ向けの**集計済み・業務に沿った**データ | ディメンショナルモデリング・指標の定義・週次の予約数や売上などの集計。業務ドメイン別（人事・財務・IT）に複数持ってよい |

- シルバーの読み取りは、ブロンズの大半が**ストリーミング読み取り**を推奨（小さなデータセットだけバッチ）。
- **集計はゴールドに置く**。シルバーで集計してしまうと、元のレコードを再利用できない。

> **引っかけ**：「ブロンズで重複排除とスキーマ強制をして品質を上げる」は逆。ブロンズは**生のまま残す**層。品質を上げるのはシルバー。

出典：<https://docs.databricks.com/aws/en/lakehouse/medallion>

---

## 2. ブロンズからシルバー：クレンジング

```python
from pyspark.sql import functions as F

bronze = spark.read.table("main.bronze.orders")          # ブロンズ（文字列が多い）

silver = (bronze
    .withColumn("order_id",   F.col("order_id").cast("bigint"))
    .withColumn("amount",     F.col("amount").cast("decimal(18,2)"))
    .withColumn("order_ts",   F.to_timestamp("order_ts", "yyyy-MM-dd HH:mm:ss"))
    .withColumn("status",     F.lower(F.trim("status")))
    .na.fill({"status": "unknown"})                      # NULL を既定値で埋める
    .dropna(subset=["order_id", "order_ts"])             # 必須列が NULL の行を除く
    .filter(F.col("amount") >= 0))

silver.write.mode("overwrite").saveAsTable("main.silver.orders")
```

```sql
CREATE OR REPLACE TABLE main.silver.orders AS
SELECT CAST(order_id AS BIGINT)                       AS order_id,
       CAST(amount AS DECIMAL(18,2))                  AS amount,
       to_timestamp(order_ts, 'yyyy-MM-dd HH:mm:ss')  AS order_ts,
       lower(trim(status))                            AS status
FROM main.bronze.orders
WHERE order_id IS NOT NULL AND amount >= 0;
```

| 操作 | PySpark | SQL |
| --- | --- | --- |
| 型変換 | `col.cast("int")` | `CAST(c AS INT)` ／ `try_cast` |
| NULL を既定値に | `df.na.fill(...)` ／ `F.coalesce(c, F.lit(0))` | `coalesce(c, 0)` |
| NULL を含む行を除く | `df.dropna(subset=[...])`、`how="any"|"all"` | `WHERE c IS NOT NULL` |
| 文字列の整形 | `F.trim` `F.lower` `F.regexp_replace` | `trim` `lower` `regexp_replace` |
| 日時の変換 | `F.to_timestamp(col, fmt)` | `to_timestamp(c, fmt)` |

> **引っかけ**：**サーバーレスでは ANSI モードが既定で有効**（`spark.sql.ansi.enabled` の既定は true）。ANSI モードでは不正な入力や桁あふれが**エラー**になる（ドキュメントの記載）。値を NULL にして通したいときは `try_cast` を使う〔補足：`try_cast` の挙動は今回確認したページには無く、標準の SQL 関数としての記述〕。

> **引っかけ**：NULL との比較 `c = NULL` は常に NULL（真にならない）。**`IS NULL`／`IS NOT NULL`** を使う。

出典：<https://docs.databricks.com/aws/en/lakehouse/medallion> ・ <https://docs.databricks.com/aws/en/spark/conf>

---

## 3. DataFrame の結合

```python
orders.join(customers, on="customer_id", how="inner")                    # 複数キーは on=["k1","k2"]
orders.join(customers, orders.cid == customers.id, "left")               # 式で結合（両側の列が残る）
orders.join(F.broadcast(small_dim), on="dim_id", how="inner")            # ブロードキャスト結合
orders.crossJoin(calendar)                                               # 直積
```

| `how` | 結果 |
| --- | --- |
| `inner`（既定） | 両方に一致する行だけ |
| `left`（`leftouter`） | 左の全行。右が無ければ NULL |
| `right` | 右の全行。左が無ければ NULL |
| `outer`／`full` | 両方の全行 |
| `left_semi` | **左の行のうち**右に一致があるもの（左の列のみ） |
| `left_anti` | **左の行のうち**右に一致が**無い**もの（左の列のみ） |
| `cross` | 直積（行数は左×右） |

- **複数キー**で結合するときは `on=["a", "b"]`（列名のリスト）にすると、**キー列が1つにまとまって**出力される。**式**（`orders.a == dim.a`）で書くと**両側の列が残り**、同名列の参照があいまいになる。
- **ブロードキャスト結合**：小さい側を**全ワーカーに配って**シャッフルを避ける。ヒントは `F.broadcast(df)` または SQL の `/*+ BROADCAST(t) */`。**ヒントを付けると `autoBroadcastJoinThreshold` を超えるサイズでも優先**される。ただし**ヒントどおりになる保証はない**（結合の種類によっては使えない）。
- 結合ヒントの優先順位：**BROADCAST > MERGE > SHUFFLE_HASH > SHUFFLE_REPLICATE_NL**。エイリアスを付けたら**ヒントにもエイリアス**を使う。
- 戦略の種類：`BROADCAST`（ブロードキャスト結合）／`MERGE`（シャッフルのソートマージ）／`SHUFFLE_HASH`／`SHUFFLE_REPLICATE_NL`。

```sql
SELECT /*+ BROADCAST(d) */ o.*, d.name
FROM orders o JOIN dim d ON o.dim_id = d.id;
```

> **引っかけ**：`left_semi`／`left_anti` は**右の列を返さない**。「一致する行だけ欲しい」「無いものを探したい」場面の結合で、重複も増えない。

出典：<https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints> ・ <https://spark.apache.org/docs/latest/sql-performance-tuning.html>

---

## 4. union と union all

| | 重複 | 列の対応 |
| --- | --- | --- |
| SQL `UNION ALL` | **残す** | **位置** |
| SQL `UNION`（= `UNION DISTINCT`） | **除く** | 位置 |
| DataFrame `df1.union(df2)` | **残す**（SQL の `UNION ALL` と同じ） | **位置** |
| DataFrame `df1.unionByName(df2)` | 残す | **列名**。`allowMissingColumns=True` で、片方に無い列を NULL で埋める |

```python
all_rows  = df1.union(df2)                              # UNION ALL 相当（位置で並べる）
distinct  = df1.union(df2).distinct()                   # UNION（重複を除く）
by_name   = df1.unionByName(df2, allowMissingColumns=True)
```

> **引っかけ**：DataFrame の `union` は**名前ではなく位置**で結合する。列の順序が違うと**型が合えば黙って列がずれる**。順序が違うデータには **`unionByName`**。

> **引っかけ**：DataFrame の `union` は SQL の `UNION` ではなく **`UNION ALL`**。重複排除は `distinct()` を足す。

出典：PySpark の標準 API（`DataFrame.union`・`unionByName`）〔補足：PySpark リファレンスのページの本文は取得できず、標準 API の挙動として記述〕

---

## 5. 列・行・構造の操作

```python
df = (df
  .withColumn("total", F.col("qty") * F.col("price"))        # 列を追加（同名なら置換）
  .withColumnRenamed("cust_id", "customer_id")              # 列名の変更
  .drop("tmp_col")                                          # 列の削除
  .withColumn("parts", F.split("full_name", " "))           # 文字列を配列に分割
  .withColumn("first", F.col("parts")[0])
  .filter((F.col("status") == "ok") & F.col("qty").isNotNull())   # 行のフィルター（where も同じ）
)
```

**配列の展開（explode）**

```python
orders.select("order_id", F.explode("items").alias("item"))        # 1要素=1行
orders.select("order_id", F.explode_outer("items").alias("item"))  # NULL／空配列の行も残す
```

| 関数 | NULL／空の配列 | 備考 |
| --- | --- | --- |
| `explode` | **その行は消える** | 要素ごとに行を増やす |
| `explode_outer` | **NULL の1行として残る** | 欠落させたくないときに使う |

- ネストした struct の列は `col("a.b")`。**struct を平坦化**するなら `select("a.*")`。
- **テーブル構造の変更**は SQL：`ALTER TABLE t ADD COLUMNS (...)`・`RENAME COLUMN`・`DROP COLUMN`（後者2つは**カラムマッピングが前提**。分野1）。

> **引っかけ**：`explode` は**空配列や NULL の行を落とす**。**親の行を残したいなら `explode_outer`**。件数が合わないときの典型原因。

> **引っかけ**：`withColumnRenamed` に**存在しない列名**を渡しても**エラーにならず**何も起きない。

出典：PySpark の標準 API〔補足：PySpark リファレンスの本文は取得できず、標準 API の挙動として記述。`split`・`explode`・`explode_outer` の細部は標準的な理解による〕

---

## 6. 重複排除と集計

### 重複排除

```python
df.dropDuplicates()                       # 全列が同じ行を1つに（distinct と同じ）
df.dropDuplicates(["order_id"])           # 指定列が同じ行を1つに（残る行は不定）
```

**どの行を残すか決めたい**ときは、ウィンドウ関数で順位を付けて絞る。

```python
from pyspark.sql import Window
w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc())
latest = (df.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn"))
```

- `dropDuplicates(subset)` は**残す行が不定**。最新を残したいなら**ウィンドウ関数**。
- **Delta テーブルへ MERGE するときのソース**も重複排除が必要：**ターゲットの1行に一致できるソース行は1行だけ**で、複数一致すると**マージが失敗**する。

```sql
MERGE INTO silver.customers AS t
USING (SELECT * FROM staged QUALIFY row_number() OVER (PARTITION BY id ORDER BY ts DESC) = 1) AS s
ON t.id = s.id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

- **ログの重複を防ぐ**挿入のみのマージ（`WHEN NOT MATCHED THEN INSERT *` だけ）では、**新しいデータセット内の重複**は排除されない。**先にその中で重複排除**する。条件に日付範囲を足すとスキャンを絞れる。

### 集計

| 目的 | 関数 | 備考 |
| --- | --- | --- |
| 件数 | `F.count("*")` ／ `count(col)` | **`count(col)` は NULL を数えない**。`count(*)` は数える |
| 異なる値の数（正確） | `F.countDistinct(col)` | 重い |
| 異なる値の数（概算） | **`F.approx_count_distinct(col, rsd=0.05)`** | **HyperLogLog++**。`rsd`（最大相対標準偏差）の既定は 0.05。小さくすると精度が上がるがメモリを使う |
| 平均 | `F.mean(col)`／`F.avg(col)` | NULL は無視される |
| 基本統計 | **`df.summary()`**／`df.describe()` | `summary()` は既定で **count・mean・stddev・min・25%・50%・75%・max**。`describe()` は **count・mean・stddev・min・max**。パーセンタイルは概算 |

```python
orders.groupBy("customer_id").agg(
    F.count("*").alias("n"),
    F.approx_count_distinct("product_id").alias("n_products_approx"),
    F.mean("amount").alias("avg_amount"))
orders.select("amount").summary("count", "mean", "50%", "max").show()
```

> **引っかけ**：「**概算でよいから速く**ユニーク数を」→ `approx_count_distinct`。「正確に」→ `countDistinct`。**概算は誤差を伴う**。

> **引っかけ**：`describe()` には**四分位数が無い**。`summary()` にはある。

出典：<https://docs.databricks.com/aws/en/delta/merge> ・ PySpark の標準 API〔補足：`dropDuplicates`・`summary`・`approx_count_distinct` の既定値は PySpark リファレンスの本文を取得できず、標準 API の既定値として記述〕

---

## 7. 基本的なチューニング設定と再計測

| 設定 | 既定 | 意味・注意 |
| --- | --- | --- |
| **`spark.sql.shuffle.partitions`** | **200**（Apache Spark）。サーバーレスでは **`auto`** | ジョイン・集約のシャッフル後のパーティション数。**`auto`** にすると計画と入力サイズから決まる（自動最適化シャッフル）。多すぎると小さなタスクが増え、少なすぎると**スピルや偏り**が出る |
| **`spark.sql.autoBroadcastJoinThreshold`** | **10 MB**（Apache Spark）。`-1` で無効 | **この大きさ以下のテーブル**を自動でブロードキャストする |
| `spark.databricks.adaptive.autoBroadcastJoinThreshold` | 30 MB | AQE が**実行時に**ソートマージ結合をブロードキャスト結合へ切り替える閾値（Databricks の AQE のページの記載） |
| **`spark.default.parallelism`** | — | **RDD 操作**の既定の並列度。DataFrame の SQL 側は `spark.sql.shuffle.partitions` が効く〔補足：Databricks のドキュメントのページには記載がなく、Spark の標準的な説明による〕 |
| **`spark.executor.memory`／`spark.driver.memory`** | — | executor／ドライバーのメモリ。**コンピュートの Spark 設定**で決める項目で、ノートブック内の実行時には変えられない〔補足：Databricks のドキュメントのページには記載がなく、一般的な Spark の理解による〕。実運用ではノードタイプを変える |

**設定の与え方**（ドキュメントの記載）

```python
spark.conf.set("spark.sql.shuffle.partitions", "auto")     # ノートブックのセッション
spark.conf.get("spark.sql.shuffle.partitions")             # 現在値
```

```sql
SET spark.sql.shuffle.partitions = 400;
```

- **コンピュートの Spark 設定**は、そのコンピュート上のすべてのノートブック・ジョブに効く。**ノートブックでの設定は、そのセッションだけ**。
- **サーバーレス**で設定できる Spark プロパティは**一部だけ**（`spark.sql.shuffle.partitions`・`spark.sql.ansi.enabled`・`spark.sql.session.timeZone` ほか）。`spark.master` などは設定するとエラー。
- **ドキュメントの基本姿勢は「ほとんどのプロパティは変えるな」**（古い設定が新しい既定を上書きするため）。

**再計測**：設定を変えたら、**1つずつ変えて、同じデータ・同じコンピュートで実行時間とステージのメトリクスを比べる**。Spark UI の最長ステージ（スキュー・スピル・シャッフルのサイズ）で確かめる（分野6）。

> **引っかけ**：「**`shuffle.partitions` を減らせばスキューが解消する**」は逆。1パーティションあたりが**大きくなり悪化**する（分野6のスキューの節）。

> **引っかけ**：`autoBroadcastJoinThreshold` を**大きくしすぎる**と、ブロードキャストの対象が大きくなり、**ドライバーやワーカーのメモリ不足**を起こす。

出典：<https://spark.apache.org/docs/latest/sql-performance-tuning.html> ・ <https://docs.databricks.com/aws/en/spark/conf> ・ <https://docs.databricks.com/aws/en/optimizations/aqe>

---

## 8. ゴールド層のオブジェクト：ストリーミングテーブル・マテリアライズドビュー・ビュー・テーブル

**Lakeflow Spark Declarative Pipelines**（旧称 Delta Live Tables）の概念。ドキュメントの現行の呼び方は「Spark Declarative Pipelines on Lakeflow」で、ガイドの項目では「Lakeflow Declarative Pipelines」とも書かれる。

| | **ストリーミングテーブル** | **マテリアライズドビュー** | **ビュー** | **通常のテーブル（Delta）** |
| --- | --- | --- | --- | --- |
| 永続化 | する（Unity Catalog の**管理テーブル**） | する（Unity Catalog の管理テーブル） | **しない**（参照時に計算） | する |
| 処理 | **各レコードを1回**処理（**追記のみのソース**が前提） | ソースの現在の状態に合わせて**必要に応じ再計算** | 参照されたとき計算 | 書き込みの結果 |
| ソース | 継続的・増分に増える | 更新・削除があるソースでもよい | 任意 | — |
| 向く用途 | 取り込み・低遅延・高スループット・**増分計算** | **集計・結合**・複数の下流が読む・外部の利用者 | 大きなクエリの分割・途中結果の検証（期待）・**保存コストを避けたい** | ジョブで作る BI 用の完成テーブル |
| 範囲 | パイプライン外からも読める | **パイプライン外からも読める** | **同じパイプライン内のみ** | — |

- **マテリアライズドビューの増分更新**は、ソースの新しいデータと変更だけを処理する（可能な場合）。**増分更新にはサーバーレスコンピュートが必要**。
- **ストリーミングテーブルの更新**（refresh）：更新のたびにソースの**新しいデータだけ**を処理する。**テーブルの所有者のみ**が更新できる（ストリーミングテーブルの SQL リファレンスは、制限の節では「所有者のみ」、必要な権限の節では「所有者または REFRESH 権限」と書いていて食い違う。カードの根拠にしない）。
- **フロー**：ストリーミングテーブルは**追記（append）や AUTO CDC のフロー**を持つ。マテリアライズドビューのフローは**暗黙的**。

```sql
-- SQL
CREATE OR REFRESH STREAMING TABLE bronze_orders
AS SELECT * FROM STREAM read_files('/Volumes/main/landing/orders/', format => 'json');

CREATE OR REFRESH MATERIALIZED VIEW gold_daily_sales
AS SELECT order_date, sum(amount) AS sales FROM silver_orders GROUP BY order_date;
```

```python
from pyspark import pipelines as dp      # 旧モジュール名は dlt

@dp.table                                # ストリーミング DataFrame を返す → ストリーミングテーブル
def bronze_orders():
    return spark.readStream.table("main.raw.orders")

@dp.materialized_view                    # バッチ DataFrame を返す → マテリアライズドビュー
def gold_daily_sales():
    return spark.read.table("main.silver.orders").groupBy("order_date").sum("amount")

@dp.temporary_view                       # パイプライン内のビュー
def recent_orders():
    return spark.read.table("main.silver.orders").where("order_date >= current_date() - 7")
```

| 旧 `dlt` | 現行 `pyspark.pipelines`（`dp`） |
| --- | --- |
| `@dlt.table`（ストリーミング DataFrame） | `@dp.table` |
| `@dlt.table`（バッチ DataFrame） | `@dp.materialized_view` |
| `@dlt.view` | `@dp.temporary_view` |
| `@dlt.append_flow` | `@dp.append_flow` |
| `dlt.apply_changes(...)` | `dp.create_auto_cdc_flow(...)` |

- `dlt` も使えるが、**`pipelines` が推奨**。
- **データセット関数は DataFrame を返すだけ**にする。**アクション・書き込み（`collect`・`count`・`toPandas`・`save`・`saveAsTable` など）を関数内で呼ばない**（パイプラインが複数回評価しうる）。
- **PRIVATE**（旧 `TEMPORARY`）なストリーミングテーブルは、カタログに登録されず**パイプライン内だけ**で見える。
- ソースに**更新・削除**があるストリーミング読み取りは、`skipChangeCommits` を指定しない限りエラー。

> **引っかけ**：ビューは**保存しない**ので、**同じクエリを多数の下流が繰り返し読む**なら**マテリアライズドビュー**。「**保存コストをかけたくない**・途中結果の検証用」ならビュー。

> **引っかけ**：「ストリーミングテーブルで**集計**を最新に保つ」は不向き。ストリーミングテーブルは**追記のみ**のソースで1回ずつ処理する。**集計・結合で現状に合わせたい**ときは**マテリアライズドビュー**。

> **引っかけ**：BI チームには「**ビュー**を渡せば最新」と思いがちだが、ビューは参照のたびに**計算**する。重い集計をダッシュボードが何度も読むなら、**マテリアライズドビュー**（または集計済みテーブル）。

出典：<https://docs.databricks.com/aws/en/ldp/concepts> ・ <https://docs.databricks.com/aws/en/ldp/developer/python-ref/> ・ <https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-create-streaming-table>

---

## 9. 変更データ（CDC）の反映：AUTO CDC と MERGE

**AUTO CDC**（旧 **APPLY CHANGES**）は、変更データフィードを**順序の乱れも含めて**ターゲットに反映する宣言型の API。

```sql
CREATE OR REFRESH STREAMING TABLE customers_silver;

CREATE FLOW customers_cdc AS AUTO CDC INTO customers_silver
FROM STREAM(customers_bronze)
KEYS (customer_id)
APPLY AS DELETE WHEN op = 'DELETE'
SEQUENCE BY updated_at
COLUMNS * EXCEPT (op)
STORED AS SCD TYPE 2;
```

```python
dp.create_streaming_table("customers_silver")
dp.create_auto_cdc_flow(
    target="customers_silver", source="customers_bronze",
    keys=["customer_id"], sequence_by=F.col("updated_at"),
    apply_as_deletes=F.expr("op = 'DELETE'"), except_column_list=["op"],
    stored_as_scd_type="2")
```

| 句 | 意味 |
| --- | --- |
| `KEYS` | レコードを特定する列 |
| `SEQUENCE BY` | 変更の**順序**を決める列。**ソート可能で NULL は不可**。同順位は複数列の `STRUCT` で決める |
| `APPLY AS DELETE WHEN` | 削除とみなす条件 |
| `STORED AS SCD TYPE 1` | **上書き**（履歴を持たない） |
| `STORED AS SCD TYPE 2` | **履歴を保持**。`__START_AT`・`__END_AT` 列に各版の有効期間 |

- 要件：**サーバーレスのパイプライン、または Pro／Advanced エディション**。**Apache Spark 宣言型パイプラインには無い**（Lakeflow 固有）。
- パイプラインの外（通常のテーブル）では **`MERGE INTO`** で同じことを手で書く。ソースの**重複排除が必須**（6 節）。`WHEN NOT MATCHED BY SOURCE` で**ソースに無くなった行**を更新・削除できる（Databricks SQL または Runtime 12.2 LTS 以上）。

> **引っかけ**：SCD **Type 1 は履歴なし（上書き）**、**Type 2 が履歴あり**。「過去の値も追跡したい」なら Type 2。

出典：<https://docs.databricks.com/aws/en/ldp/cdc> ・ <https://docs.databricks.com/aws/en/delta/merge>

---

## 10. データ品質：期待（expectations）

**期待**は、ストリーミングテーブル・マテリアライズドビュー・ビューに付ける**任意のデータ品質チェック**。名前・**SQL の真偽式**（レコードごとに評価）・**違反時のアクション**を持つ。

```sql
CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT amount_non_negative EXPECT (amount >= 0),                                   -- 警告（既定）
  CONSTRAINT valid_status EXPECT (status IN ('NEW','SHIPPED')) ON VIOLATION DROP ROW,    -- 行を捨てる
  CONSTRAINT order_id_present EXPECT (order_id IS NOT NULL) ON VIOLATION FAIL UPDATE     -- 更新を失敗させる
) AS SELECT * FROM STREAM(bronze_orders);
```

```python
@dp.table
@dp.expect("amount_non_negative", "amount >= 0")                     # warn
@dp.expect_or_drop("valid_status", "status IN ('NEW', 'SHIPPED')")   # drop
@dp.expect_or_fail("order_id_present", "order_id IS NOT NULL")       # fail
def silver_orders():
    return spark.readStream.table("bronze_orders")

rules = {"a": "amount >= 0", "b": "order_id IS NOT NULL"}
@dp.table
@dp.expect_all_or_drop(rules)          # まとめて指定（Python のみ）。expect_all／expect_all_or_fail もある
def silver_orders2(): ...
```

| アクション | SQL | Python | 動作 |
| --- | --- | --- | --- |
| **警告**（既定） | `EXPECT` | `expect` | **違反レコードも書き込まれる**。件数をメトリクスに記録 |
| **捨てる** | `ON VIOLATION DROP ROW` | `expect_or_drop` | 違反レコードは書き込み前に**除かれる**。除いた件数を記録 |
| **失敗** | `ON VIOLATION FAIL UPDATE` | `expect_or_fail` | **更新が失敗**し、テーブルの更新は**ロールバック**。直すまで再実行できない |

- **メトリクスが記録されるのは警告と捨てるだけ**（失敗は更新が成功しないので記録なし）。UI は、パイプラインの **Tables タブ → View data quality**。**イベントログ**にも出る（スタンドアロンの SQL パイプラインは**イベントログだけ**）。
- 期待の名前は**データセット内で一意**。制約式は**有効な SQL 式**で、**カスタム Python 関数・外部サービス・他のテーブルを参照するサブクエリは不可**。
- **適用できない**：`AUTO CDC ... FROM SNAPSHOT` と `REPLACE WHERE` のフローのターゲット。
- **失敗**の動作：**トリガーされたパイプライン**では失敗したフローが**他の並列フローを止めない**。**継続パイプライン**では失敗したフローとその**依存フローが止まる**。

> **引っかけ**：`EXPECT` だけ（アクション指定なし）は**違反行を落とさない**。「不正な行を除きたい」なら `ON VIOLATION DROP ROW`。「異常があれば**パイプライン全体を止めたい**」なら `FAIL UPDATE`。

> **引っかけ**：期待の式に**他テーブルを引くサブクエリ**や**Python UDF**は使えない。そのチェックは別のテーブルへの結合や前処理で行う。

出典：<https://docs.databricks.com/aws/en/ldp/expectations>

---

## 11. データ品質：パイプライン外の検証

パイプライン（宣言型）を使わない通常のノートブック・ジョブでの品質確保。

| 手段 | 内容 |
| --- | --- |
| **フィルターで分岐**（検疫） | 有効な行をシルバーへ、無効な行を**隔離テーブル**へ書く。後から調べられる |
| **Delta の制約**（`NOT NULL`・`CHECK`） | 違反する書き込みを**拒否**する〔補足：構文 `ALTER TABLE t ADD CONSTRAINT c CHECK (...)` は、今回確認したドキュメントのページには無く、Delta の標準機能としての記述〕 |
| **スキーマの強制** | 合わないスキーマの書き込みを拒否（分野1） |
| **`_rescued_data`** | Auto Loader が合わないデータを退避（分野2） |
| **ジョブで検証タスク** | 件数・NULL 率などを調べ、**条件分岐タスク**で後続を止める（分野4） |

```python
valid   = df.filter("amount >= 0 AND order_id IS NOT NULL")
invalid = df.exceptAll(valid)                       # 検証に落ちた行
valid.write.mode("append").saveAsTable("main.silver.orders")
invalid.write.mode("append").saveAsTable("main.quarantine.orders")
```

---

## 12. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 生データを欠損なく残して再処理に備える | **ブロンズ**（追記・最小限の検証） |
| 型変換・NULL 処理・重複排除 | **シルバー** |
| 業務の集計・BI 向け | **ゴールド** |
| 列の順序が違う2つの DataFrame を縦に結合 | **`unionByName`** |
| 重複を残して縦に結合（SQL） | `UNION ALL`（DataFrame の `union` も同じ） |
| 右に一致が無い行だけ欲しい | `left_anti` |
| 小さなディメンションとの結合を速く | **ブロードキャスト**（`F.broadcast` ／ `/*+ BROADCAST */`） |
| 空配列の親行も残して展開 | `explode_outer` |
| 最新の1行を残して重複排除 | **ウィンドウ関数**（`row_number`）＋ `filter` |
| 概算のユニーク数 | `approx_count_distinct` |
| 追記のみの継続データ・低遅延 | **ストリーミングテーブル** |
| 集計・結合を現状に合わせ、複数が読む | **マテリアライズドビュー** |
| 保存せず、パイプライン内の中間結果 | **ビュー（`temporary_view`）** |
| 履歴付きで CDC を反映 | **AUTO CDC（SCD Type 2）** |
| 不正な行を捨てる／止める／警告だけ | `DROP ROW`／`FAIL UPDATE`／`EXPECT` のみ |
