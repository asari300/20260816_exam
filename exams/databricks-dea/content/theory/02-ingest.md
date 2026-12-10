---
title: データの取り込みとロード（COPY INTO・Auto Loader・Lakeflow Connect・JDBC/REST）
order: 2
field: データの取り込みとロード
desc: バッチ・ストリーミング・増分の取り込みパターン・COPY INTO・Auto Loader（ディレクトリリスト／ファイル通知・スキーマ推論と進化・_rescued_data）・Lakeflow Connect のマネージドコネクタと標準コネクタ・JDBC/REST・取り込み方式の選択・半構造化データ
---

# データの取り込みとロード（COPY INTO・Auto Loader・Lakeflow Connect・JDBC/REST）

この分野は試験ガイドで **21%**（45問中およそ9〜10問）。**「どの取り込み方式を選ぶか」**と、**COPY INTO と Auto Loader の細かい挙動**（冪等性・スキーマ進化・ファイルの検出方法）が中心。プロダクト名は Databricks の現行表記のまま英語で書く。

| 試験ガイドの項目（言い換え） | 節 |
| --- | --- |
| 2.1 バッチ・ストリーミング・増分の取り込みパターンと、ローカルファイル・Lakeflow Connect の標準／マネージドコネクタからの取り込み | 1・2・6・7 |
| 2.2 COPY INTO でクラウドストレージから Unity Catalog のテーブルへ増分ロード | 3 |
| 2.3 Auto Loader（スキーマの強制と進化・ディレクトリリスト／ファイル通知）で Unity Catalog のテーブルへロード | 4・5 |
| 2.4 Lakeflow Connect で企業のデータソースから Unity Catalog のテーブルへ取り込む | 6 |
| 2.5 ノートブックから JDBC/ODBC や REST クライアントで取り込む（Lakeflow Jobs で定期実行） | 8 |
| 2.6 Auto Loader・Lakeflow Connect・パートナー・その他の方式の優先順位づけ | 9 |
| 2.7 半構造化・非構造化データ（JSON・ネスト）を Delta テーブルへ | 10 |

---

## 1. 取り込みパターン：バッチ・ストリーミング・増分

| パターン | 意味 | 代表的な手段 |
| --- | --- | --- |
| **バッチ** | 決まったタイミングで、ある時点のデータをまとめて読む | `spark.read`、`COPY INTO`、`Trigger.AvailableNow` の Auto Loader |
| **増分** | 前回以降の**新しいデータだけ**を読む（状態は覚えておく） | `COPY INTO`・Auto Loader・Lakeflow Connect |
| **ストリーミング** | 継続的に届くデータを低遅延で読む | Structured Streaming、Kafka などのストリーミングコネクタ |

- **増分とストリーミングは別の概念**。Auto Loader は Structured Streaming のソースだが、`Trigger.AvailableNow` で動かせば**増分のバッチ**として使える（起動して未処理分を処理し、終了する）。
- Lakeflow Connect は増分の読み書きで効率よく取り込む。初回は全量、以降は**変更分だけ**を取り込む（可能な場合）。

出典：<https://docs.databricks.com/aws/en/ingestion/overview>

---

## 2. 取り込み方式の全体像

Databricks は「**最もマネージドな層から始める**」ことを勧める。その層が対象ソースに対応していなければ、一段下の層へ進む。

| 層 | 例 | 特徴 |
| --- | --- | --- |
| **Lakeflow Connect のマネージドコネクタ** | Salesforce・Workday・HubSpot・Jira・SQL Server・MySQL・PostgreSQL・Oracle・Google Drive・SharePoint・Apache Kafka・RabbitMQ ほか | 認証・CDC・再試行・スキーマ進化まで任せられる。設定中心 |
| **Lakeflow Connect の標準コネクタ**〔補足：下記〕 | クラウドオブジェクトストレージ（Auto Loader）・Apache Kafka | 取り込みパイプラインを**より細かくカスタマイズ**できる。Structured Streaming／パイプライン／Databricks SQL の3段階 |
| **コミュニティコネクタ・カスタムコネクタ** | オープンソース／自作 | マネージドコネクタの無いソース向け。**コミュニティ製は Databricks の SLA の対象外** |
| **取り込みパートナー** | 検証済みの外部ツール | Partner Connect からも利用できるものがある |
| **自作（DIY）** | Python・Java・dlt・Airbyte・Debezium など | 何でも書けるが自分で運用する |
| **「コピーしない」選択肢** | Lakehouse Federation（外部ソースをその場で参照）・OpenSharing（共有） | 取り込みではなく**参照** |

〔補足：「標準コネクタ」（standard connectors）という呼び方は試験ガイドが使うもの。取得したドキュメントでは、クラウドオブジェクトストレージ（Auto Loader）と Kafka を、マネージドコネクタよりカスタマイズ性の高い選択肢として並べている。ここではその整理で扱う〕

**ローカルファイルの取り込み**は、**データの追加 UI**（ファイルのアップロードからテーブルを作成・変更）を使う。ローカルのネットワーク上のファイル・ボリュームにアップロードしたファイル・インターネットからダウンロードしたファイルを入れられる。

> **引っかけ**：Lakehouse Federation や OpenSharing は**データをコピーしない**。「取り込み」の問いに対して、性能や低遅延が重要な大量データなら、**両方に対応するソースでも Lakeflow Connect が推奨される**（Federation は読み取り専用で、外部ソースへクエリを押し下げる）。

出典：<https://docs.databricks.com/aws/en/ingestion/overview> ・ <https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/> ・ <https://docs.databricks.com/aws/en/query-federation/>

---

## 3. COPY INTO

**既存の Delta テーブルへ**、ファイルの場所から**増分で**ロードする SQL コマンド。**再試行可能で冪等**：すでに読み込んだファイルは**スキップ**されるので、同じコマンドを再実行しても新しいファイルだけが入る（既定で exactly-once のファイル処理）。

```sql
-- ターゲットは先に作っておく（空のテーブルでスキーマ推論させる方法もある）
CREATE TABLE IF NOT EXISTS main.bronze.orders;

COPY INTO main.bronze.orders
FROM 's3://my-bucket/landing/orders/'
FILEFORMAT = JSON
FORMAT_OPTIONS ('multiLine' = 'true')
COPY_OPTIONS ('mergeSchema' = 'true');
```

| 項目 | 内容 |
| --- | --- |
| 対象 | **既存の Delta テーブル**（一時指定やオプション指定のあるテーブルは不可） |
| `FILEFORMAT` | `CSV` `JSON` `AVRO` `ORC` `PARQUET` `TEXT` `BINARYFILE` |
| ソース | S3・ADLS・GCS・Unity Catalog ボリューム。管理者によるデータアクセスの設定が前提 |
| `FILES = (...)` | ファイル名を**最大 1,000 個**まで列挙。`PATTERN` とは併用不可 |
| `PATTERN = '...'` | glob パターン（`*` `?` `[a-z]` `{ab,cd}`）。`FILES` とは併用不可 |
| `COPY_OPTIONS ('force' = 'true')` | **冪等性を無効化**し、読み込み済みのファイルも再ロードする（既定 `false`） |
| `COPY_OPTIONS ('mergeSchema' = 'true')` | 入力に合わせてテーブルのスキーマを進化させる（既定 `false`） |
| `VALIDATE` | データを書かずに、パース・スキーマの整合・NULL 制約などを検査する |
| `BY POSITION` | 列を**位置で**対応づける。ヘッダー無しの CSV のみ |
| `SELECT` 付き | ロード前に変換できる（`GROUP BY` は不可。全体集計のみ） |

- 並行して同じテーブルに実行するなら**別々のファイル集合**にする。重なると**トランザクション競合**。**1回に多数のファイル**を渡す方が、1ファイルずつ多数のコマンドを並行するより速い。
- 〔補足：**非常に大きなディレクトリ**では Auto Loader が推奨される、という記述は COPY INTO のページでは確認できなかった〕SQL ユーザー向けには**ストリーミングテーブル**が、より拡張性と堅牢性のある選択肢として勧められている。
- 削除ベクトルが有効なワークスペース設定だと、COPY INTO が対象テーブルで削除ベクトルを有効にしうる。**有効になると Databricks Runtime 11.3 LTS 以下ではそのテーブルを読めない**。

> **引っかけ**：COPY INTO が「ファイル名で重複を判定」するのは**読み込み済みファイルのスキップ**であって、**行の重複排除ではない**。同じ内容でも別のファイルなら二重に入る。〔補足：中身を更新して同名で置き直したファイルがスキップされるかどうかは、COPY INTO のページでは確認できなかった。ページにあるのは「読み込み済みのファイルはスキップされる」まで〕

> **引っかけ**：`FILES` と `PATTERN` は**同時に指定できない**。`force` は「新しいファイルを強制的に読む」のではなく「読み込み済みでも**もう一度読む**」。

出典：<https://docs.databricks.com/aws/en/sql/language-manual/delta-copy-into> ・ <https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/copy-into/>

---

## 4. Auto Loader の基本

**Auto Loader** は、Structured Streaming のソース `cloudFiles`。入力ディレクトリに**新しく届いたファイルを自動で検出**して処理する（既存のファイルも処理できる）。S3・ADLS・GCS・Unity Catalog ボリュームなどに対応。

```python
df = (spark.readStream
      .format("cloudFiles")
      .option("cloudFiles.format", "json")
      .option("cloudFiles.schemaLocation", "/Volumes/main/bronze/chk/orders_schema")
      .load("/Volumes/main/landing/orders/"))

(df.writeStream
   .option("checkpointLocation", "/Volumes/main/bronze/chk/orders")
   .trigger(availableNow=True)          # 増分バッチ：溜まっている分を処理して終了
   .toTable("main.bronze.orders"))
```

| 項目 | 内容 |
| --- | --- |
| 状態の保存 | 検出したファイルの情報を**チェックポイント**の RocksDB に保存。障害後はそこから再開 |
| 保証 | Delta Lake へ書くとき **exactly-once**（各ファイルは1回だけ取り込まれる）。**ファイルの検出順・処理順は保証されない** |
| 規模 | 数十億のファイルを効率よく検出でき、1時間に数百万ファイルのほぼリアルタイム取り込みに対応。コストは**取り込んだファイル数**に比例し、ディレクトリ数には比例しない |
| 1回のマイクロバッチ | 既定で**最大 1,000 ファイル**（`cloudFiles.maxFilesPerTrigger`）。ファイル数の上限は**厳格**、バイト数（`maxBytesPerTrigger`）は**緩い上限** |
| Lakeflow の宣言型パイプライン内 | スキーマとチェックポイントの場所は**自動管理** |

- **`Trigger.AvailableNow`**：クエリ開始**時点までに届いたファイル**をすべて処理して終了する。開始後に届いたファイルは**次の実行**まで待つ。Lakeflow Jobs のバッチ実行向け。
- **`Trigger.ProcessingTime`**（継続的に動かす）：ポーリングし続ける。ディレクトリリストモードだと毎回ディレクトリ全体を再リストするので**コストが高い**。低遅延が要るなら**ファイルイベント**を使う。
- **チェックポイントの場所には、クラウドのオブジェクトのライフサイクルポリシー（自動削除）を付けない**。消えるとステートが壊れ、ストリームを**最初からやり直す**必要が出る。

> **引っかけ**：Auto Loader の exactly-once は**チェックポイントが保たれている**ことが前提。チェックポイントを消す・別の場所にする・ライフサイクルで消えると、**同じファイルを再度取り込む**。

> **引っかけ**：Auto Loader の `cloudFiles.maxFilesPerTrigger` の既定は **1,000**。COPY INTO の `FILES` の上限 1,000 と数字が同じなので取り違えない（前者は1バッチの処理量、後者は列挙できるファイル名の数）。

出典：<https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/> ・ <https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/production>

---

## 5. Auto Loader：ファイルの検出方式とスキーマ

### 5.1 ディレクトリリスト vs ファイル通知

| | ディレクトリリスト | ファイル通知（ファイルイベント） |
| --- | --- | --- |
| 既定か | **はい**（既定） | いいえ |
| 検出方法 | 入力ディレクトリを**一覧して**新しいファイルを探す | 利用者のクラウドアカウントの通知・キューサービスが**ファイルイベントを購読**する |
| 権限 | クラウドストレージのデータへのアクセスだけ | 外部ロケーションでファイルイベントを有効にしていれば、ストリーム設定時に追加の権限は不要 |
| 効率 | 辞書順を利用して API 呼び出しを減らす（Runtime 9.1 以降） | **より高性能で拡張性が高い**。ほとんどのワークロードで推奨（ディレクトリリストからの移行も） |
| 注意 | 継続実行だと毎回リストして割高 | S3・ADLS・GCS が対象（ファイルイベント利用は Runtime 14.3 LTS 以上）。Azure Blob は非対応 |

- 2つの方式は、ストリームの再起動をまたいで**切り替えても exactly-once のまま**。
- どちらの方式でも、**ファイルの処理順は保証されない**。

### 5.2 スキーマ推論と進化

`cloudFiles.schemaLocation` を指定すると、推論したスキーマがその下の `_schemas` ディレクトリに保存され、**スキーマの推論と進化**が有効になる。

| 設定 | 内容 |
| --- | --- |
| 推論のサンプル | 最初の読み取りで**最大 50 GB または 1,000 ファイル**のどちらか先に達した方 |
| `cloudFiles.inferColumnTypes` | **既定はオフ**。オフだと JSON・CSV・XML は（ネスト内も）**すべて文字列**として推論。`true` で型を推論。Parquet・Avro は常にファイル内の型 |
| `cloudFiles.schemaHints` | スキーマ**未指定のとき**のみ。`"date DATE, user_info.dob DATE"` のように SQL 風に列の型を指定 |
| `rescuedDataColumn` | 救出列の名前を変える（既定は `_rescued_data`） |

**`cloudFiles.schemaEvolutionMode`**（既定は、スキーマ**未指定なら `addNewColumns`**、**指定済みなら `none`**）

| モード | 新しい列が来たとき |
| --- | --- |
| `addNewColumns` | 新しい列を**スキーマに追加したうえで、ストリームを `UnknownFieldException` で失敗**させる。**再起動すれば処理が進む**。既存列の型は変えない |
| `rescue` | スキーマを**進化させず**、失敗もしない。新しい列は `_rescued_data` に入る |
| `failOnNewColumns` | ストリームが失敗し、**スキーマを更新するか問題のファイルを取り除く**まで止まる。自動で更新しない |
| `none` | スキーマ変更なし。新しい列は**無視**され、`rescuedDataColumn` を設定しない限り救出もされない。失敗もしない |
| `addNewColumnsWithTypeWidening` | `addNewColumns` に加え、対応する型の拡張（int→long など）を行う。Runtime 16.4 以上・パブリックプレビュー |

- `addNewColumns` は**スキーマを指定した場合は使えない**（スキーマヒントとして渡すなら可）。
- `addNewColumns` は、失敗の前に**最新のマイクロバッチからスキーマを推論**し、新しい列を**末尾**に追加して保存する。**自動で再起動させるには Lakeflow Jobs で動かす**のが推奨。
- **`_rescued_data`** は、スキーマに合わないデータ（スキーマに無い列・型の不一致・大文字小文字の不一致）を **JSON** として入れる列で、**ソースのファイルパス**も記録する。

```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "csv")
   .option("cloudFiles.schemaLocation", chk)
   .option("cloudFiles.inferColumnTypes", "true")
   .option("cloudFiles.schemaEvolutionMode", "rescue")   # 失敗させず救出列に逃がす
   .load(src))
```

> **引っかけ**：`addNewColumns`（既定）では、**最初に新しい列が来た回はストリームが失敗する**のが正常動作。「失敗したから壊れた」ではない。**再起動で進む**。止めたくないなら `rescue`、**検知して人が判断**したいなら `failOnNewColumns`。

> **引っかけ**：「CSV を `inferColumnTypes` 無しで読んだら数値列が `int` になる」は誤り。**既定ではすべて文字列**。

> **引っかけ**：Delta テーブルへの**書き込み側**のスキーマ進化は別物（`mergeSchema`、分野1）。Auto Loader の `schemaEvolutionMode` は**読み取り側**の設定。

出典：<https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema> ・ <https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-detection-modes>

---

## 6. Lakeflow Connect

**Lakeflow Connect** は取り込みの総称で、**マネージドコネクタ**（SaaS・データベース・ファイル・ストリーミング）と**標準コネクタ**（本章 2 節の〔補足〕）がある。マネージドコネクタは、取り込みパイプラインを**Unity Catalog が管理し、サーバーレスコンピュートで動かす**。

| コネクタの種類 | 例 | 構成 |
| --- | --- | --- |
| SaaS | Salesforce・HubSpot・Jira・Workday | 接続（connection）＋取り込みパイプライン＋宛先テーブル |
| データベース（CDC） | MySQL・PostgreSQL・SQL Server・Oracle | 上に加え、**取り込みゲートウェイ**とステージング用ストレージで継続的な変更キャプチャ |
| クエリベース | データベースを直接クエリ（CDC なし） | ゲートウェイもステージングも**不要**。スケジュールでクエリする |
| ファイル | Google Drive・SharePoint・クラウドオブジェクトストレージ | 接続＋パイプライン |
| ストリーミング | Apache Kafka・RabbitMQ | 継続的に取り込む |

- **接続（connection）は Unity Catalog の securable オブジェクト**で、ソースの認証情報を保持する。資格情報は Unity Catalog の**シークレットを参照**できる。
- 取り込みパイプラインの宛先は**ストリーミングテーブル**。**初回の全量取り込みの後は、前回からの変更分だけ**を取り込む（可能な場合）。
- **スケジュールを追加するたびに Job が作られ**、取り込みパイプラインがその1タスクになる。タスクを足すこともできる。
- 作成は **Catalog Explorer の UI**・**ノートブック・Databricks CLI・Declarative Automation Bundles**（プログラム）。ブラウザでの OAuth のみ対応のコネクタはプログラムでは作れない。
- ゲートウェイは**継続タスクとして独自の Job で動く**。クラウドのデータベースへは **Private Link** で接続できる。

> **引っかけ**：ゲートウェイが要るのは**データベース（CDC）コネクタ**。SaaS・ファイル・**クエリベース**には要らない。

> **引っかけ**：マネージドコネクタの宛先は**ストリーミングテーブル**。パイプラインの既定のコンピュートは**サーバーレス**（「必須」とは書かれていない）。

出典：<https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/>

---

## 7. ストリーミングテーブルで取り込む（宣言型パイプライン）

SQL で取り込みたいときの**マネージドな選択肢**。

```sql
CREATE OR REFRESH STREAMING TABLE main.bronze.orders
AS SELECT * FROM STREAM read_files(
     '/Volumes/main/landing/orders/',
     format => 'json');
```

- `STREAM` が付くと、**更新ごとに新しいデータだけ**を読む。`read_files` はファイル取り込み用の関数。
- ストリーミングテーブルは**追記のみ**のソースを前提にする。ソースに更新・削除があると、`skipChangeCommits` を指定しない限りエラー。
- 詳しくは分野3（ストリーミングテーブル vs マテリアライズドビュー vs ビュー）。

出典：<https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-create-streaming-table>

---

## 8. JDBC/ODBC と REST クライアント

マネージドコネクタが無いソースは、**ノートブックにコードを書いて**クラウドストレージ（または直接 Unity Catalog のテーブル）へ着地させ、**Lakeflow Jobs で定期実行**するのが典型。

```python
user = dbutils.secrets.get(scope="jdbc", key="username")   # 資格情報はシークレットに
pwd  = dbutils.secrets.get(scope="jdbc", key="password")

df = (spark.read.format("jdbc")
      .option("url", "<jdbc-url>")
      .option("dbtable", "orders")
      .option("user", user).option("password", pwd)
      .option("partitionColumn", "order_id")   # 数値で偏りの少ない列
      .option("lowerBound", "1").option("upperBound", "1000000")
      .option("numPartitions", 8)              # 並列読み取り（executor のコア数程度）
      .option("fetchSize", "100")
      .load())
df.write.mode("append").saveAsTable("main.bronze.orders")
```

- **パーティション指定が無い JDBC 読み取りは、JDBC ドライバーが1スレッド**でクエリする（Spark のドライバーではなく、JDBC ドライバー）。`partitionColumn`・`lowerBound`・`upperBound`・`numPartitions` で並列化する。`numPartitions` を **50 以上**にしないよう注意（ソースを圧迫）。
- `fetchSize` が**小さすぎる**と往復が増えて遅く、**大きすぎる**とメモリ不足になりうる。
- **資格情報はコードや URL に書かず、シークレット**（`dbutils.secrets.get`）を使う。
- クエリの押し下げは `dbtable` にサブクエリを渡す：`"(select * from t where ...) as alias"`。
- ソースが **Lakehouse Federation に対応していれば、そちらを推奨**（ドキュメントはこの JDBC の記述を「公式には推奨・検証していない」実験的なページとして扱っている）。
- **REST API** からは、`requests` などの HTTP クライアントで取得し、JSON を DataFrame にして書く。**ドライバー上で動く**ので、大量データの並列取得には向かない〔補足：REST の具体的な書き方・ページング処理はドキュメントのページで確認していない〕。

> **引っかけ**：JDBC で `numPartitions` だけを指定して `partitionColumn` を指定しない設定は、期待する並列読み取りにならない。**4つ（列・下限・上限・分割数）はセット**で考える。

出典：<https://docs.databricks.com/aws/en/connect/external-systems/jdbc>

---

## 9. 取り込み方式の選び方（優先順位づけ）

| 状況 | まず疑う答え |
| --- | --- |
| Salesforce・Workday などの SaaS、SQL Server などのデータベースを継続的に取り込む | **Lakeflow Connect のマネージドコネクタ** |
| クラウドストレージに**絶え間なく届くファイル**（数が多い） | **Auto Loader**（ファイル通知）。SQL だけなら**ストリーミングテーブル** |
| クラウドストレージの**少量・単発・SQL だけで足りる**増分ロード | **COPY INTO**（冪等で簡単） |
| ファイルが**非常に多い**／スキーマ進化を細かく制御したい | **Auto Loader** |
| Kafka などのメッセージバス | Structured Streaming／パイプライン／SQL の Kafka ソース、または Kafka のマネージドコネクタ |
| ネイティブコネクタの無い REST API・独自ソース | ノートブックで取得して着地 → **Auto Loader** で取り込み（Lakeflow Jobs で定期実行） |
| 検証済みの外部ツールを使いたい | **取り込みパートナー** |
| コピーせず参照だけしたい（低頻度・小規模） | **Lakehouse Federation** |
| 高ボリューム・低遅延が要る | Federation より **Lakeflow Connect** |
| 取り込み先のガバナンス | いずれも **Unity Catalog のテーブル／ボリューム**へ |

**判断の軸**：データ量・頻度（バッチ／継続）・データの種類（ファイル・DB・SaaS）・ガバナンス（Unity Catalog で管理）。**ネイティブのコネクタがあれば、それが最も簡単**。無いソースは「取り出して、Auto Loader で取り込む」。

> **引っかけ**：COPY INTO と Auto Loader は**どちらも増分でファイルを取り込む**が、**スケール（ファイル数）と進化の制御**で分ける。COPY INTO は SQL 一発で冪等。SQL ユーザーにはストリーミングテーブルも勧められている（大きなディレクトリで Auto Loader を推奨する記述は、COPY INTO のページでは確認できなかった）。

出典：<https://docs.databricks.com/aws/en/ingestion/overview> ・ <https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/>

---

## 10. 半構造化・非構造化データ

- **JSON・ネストしたデータ**は、Auto Loader／COPY INTO／Lakeflow Connect で **Unity Catalog の Delta テーブル**に入れる。
- JSON をそのままのスキーマで取り込むと、**ネストは struct・array・map の列**になる（`inferColumnTypes` が `true` のとき）。**オフなら文字列**のまま。
- ブロンズ層では、**ほとんどの列を文字列・VARIANT・バイナリのまま保存**し、スキーマ変更に備えるのが定石（分野3の medallion）。
- **構造化されていないファイル**（画像・音声・動画・PDF）は、**Unity Catalog ボリューム**に置く（テーブルにはしない）。取り込み前のステージングにも使う。

```sql
-- ボリューム上の JSON を読む（SQL）
SELECT * FROM read_files('/Volumes/main/landing/events/', format => 'json');
```

> **引っかけ**：ボリュームは**パスベース**で、ボリューム内のファイルを**テーブルとして登録することはできない**。テーブルにするなら、読み込んで Delta テーブルに書く。

出典：<https://docs.databricks.com/aws/en/volumes/> ・ <https://docs.databricks.com/aws/en/lakehouse/medallion>

---

## 11. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 読み込み済みのファイルを**もう一度**読みたい | COPY INTO の `force` |
| 再実行しても二重取り込みにしたくない | COPY INTO（既定の冪等）／Auto Loader（チェックポイント） |
| 取り込みが新しい列で止まった（既定の Auto Loader） | **再起動**で進む（`addNewColumns`）。止めたくないなら `rescue` |
| スキーマに合わないデータを捨てずに残したい | `_rescued_data`（`rescue` または既定の救出列） |
| CSV の数値が文字列になる | `cloudFiles.inferColumnTypes` を `true` に |
| Auto Loader を低コストに定期バッチ実行 | `Trigger.AvailableNow` を Lakeflow Jobs で |
| 低遅延・大量ファイルの検出 | **ファイル通知**（ファイルイベント） |
| チェックポイントの置き場所 | **ライフサイクルポリシーの無い**場所 |
| DB の CDC を継続取り込み | マネージドコネクタ（**ゲートウェイ**あり） |
| JDBC を並列に読む | `partitionColumn`・`lowerBound`・`upperBound`・`numPartitions` |
