---
title: Lakeflow Jobs の活用（タスクグラフ・制御フロー・トリガー）
order: 4
field: Lakeflow Jobs の活用
desc: ジョブ・タスク・DAG・タスクの種類・依存関係と Run if・再試行とタイムアウト・if/else と for each・修復実行・スケジュール／ファイル到着／テーブル更新／継続トリガーの使い分け
---

# Lakeflow Jobs の活用（タスクグラフ・制御フロー・トリガー）

この分野は試験ガイドで **16%**（45問中およそ7問）。**Lakeflow Jobs**（旧称 Databricks Workflows〔補足：旧称は取得したドキュメントのページでは確認していない〕）は Databricks のワークフローの自動化・オーケストレーション機能。出題は**制御フロー**（再試行・条件分岐・ループ）、**タスクの種類と依存関係**、**トリガーの使い分け**に集まる。

| 試験ガイドの項目（言い換え） | 節 |
| --- | --- |
| 4.1 制御フロー（再試行・条件分岐・ループ）でパイプラインを組む | 3・4・5・6・7・8 |
| 4.2 ノートブック・SQL クエリ・ダッシュボード・パイプラインの各タスクと、DAG の依存関係 | 1・2・3・13 |
| 4.3 トリガーの種類（スケジュール・ファイル到着・テーブル更新）でジョブのスケジュールを実装 | 9・10・11 |
| 4.4 時間ベースとデータ駆動のトリガーの選択 | 12 |

---

## 1. ジョブ・タスク・トリガー

| 用語 | 意味 |
| --- | --- |
| **ジョブ（Job）** | 作業を調整・スケジュール・実行する主要なリソース。1つのノートブックだけのものから、条件分岐を含む数百タスクのものまで。トリガー・実行時パラメーター・通知・Git ソース管理などをジョブ単位で設定する |
| **タスク（Task）** | ジョブの中の作業の単位 |
| **トリガー（Trigger）** | ジョブの実行を始める。**時間ベースのスケジュール**または**イベント**（新しいデータの到着など） |
| **DAG** | タスクと依存関係が作る**有向非巡回グラフ**。UI の **Graph ビュー**で見える |

**上限**（ドキュメントの記載）

- 1ジョブあたり最大 **1,000 タスク**。
- ワークスペースあたり同時実行タスク **2,000**（すぐに開始できない要求は HTTP 429）。
- ワークスペースあたり 1 時間に作成できるジョブ **10,000**、保存できるジョブ **12,000**。
- **ジョブの同時実行数（`max_concurrent_runs`）の既定は 1**（最大 1,000）。`0` にすると新しい実行をすべてスキップ。上限を超えた実行は、キューを無効にしていると**スキップ**される。

出典：<https://docs.databricks.com/aws/en/jobs/> ・ <https://docs.databricks.com/aws/en/jobs/triggers>

---

## 2. タスクの種類

| 種類 | 内容 |
| --- | --- |
| **Notebook** | ノートブックを実行 |
| **Python script** ／ **Python wheel** | スクリプト／ホイール |
| **SQL** | SQL クエリ（SQL ウェアハウスで実行） |
| **Pipeline** | Lakeflow の宣言型パイプラインを更新（ストリーミングテーブル・マテリアライズドビューの更新）。**取り込みパイプライン**・Database Table Sync も同じ種類 |
| **Dashboard** | ダッシュボードの更新 |
| **SQL Alert** | アラート（パブリックプレビュー） |
| **dbt** ／ **JAR** ／ **Spark Submit** | 各種 |
| **Run Job** | **別のジョブ**を呼び出す |
| **If/else condition** | 条件分岐（制御フロー） |
| **For each** | ループ（制御フロー） |

- **タスクを無効化（Disable）**すると、実行時にスキップされるが、設定と実行履歴は残る。有効化で元に戻る。
- タスクの**複製**は、上流の依存関係も含めてコピーされる。

出典：<https://docs.databricks.com/aws/en/jobs/configure-task>

---

## 3. 依存関係と Run if

タスクは `depends_on` で**上流**を指定し、DAG を作る。上流の結果にもとづいて実行するかどうかを **Run if** で決める。

| Run if | 実行される条件 | 条件を満たさないときの状態 |
| --- | --- | --- |
| **All succeeded**（**既定**） | 上流がすべて実行され**成功** | Upstream failed |
| **At least one succeeded** | 1つ以上が成功 | Upstream failed |
| **None failed** | 失敗した上流が無く、**少なくとも1つ実行された** | Upstream failed |
| **All done** | 上流がすべて**実行済み**（成否を問わない） | — |
| **At least one failed** | 1つ以上が**失敗** | **Excluded** |
| **All failed** | すべて失敗 | **Excluded** |

- **成功系**の条件を満たさないと **Upstream failed**、**失敗処理系**の条件を満たさないと **Excluded**（スキップ扱い）。
- **Upstream failed／Upstream canceled のタスクは、下流の評価では「失敗」扱い**（スキップ扱いではない）。**Excluded の上流は、下流の評価では成功扱い**。
- 上流がすべて Excluded なら、そのタスクは Run if によらず **Excluded**。Excluded は連鎖する（A → B → C で A が Excluded なら B、C も）。
- **実行のキャンセルは下流に伝わる**が、失敗処理系の条件を持つタスク（**後片付け**など）は実行される。
- 上流を無効にすると、下流は Run if で評価され、無効になることもある。

**典型例：失敗通知・後片付け**：メインの処理タスクの後に、`Run if = At least one failed` の通知タスク、`Run if = All done` のクリーンアップタスクを置く。

```yaml
tasks:
  - task_key: ingest
    notebook_task: {notebook_path: ../src/ingest.py}
  - task_key: notify_failure
    depends_on: [{task_key: ingest}]
    run_if: AT_LEAST_ONE_FAILED
    notebook_task: {notebook_path: ../src/notify.py}
  - task_key: cleanup
    depends_on: [{task_key: ingest}]
    run_if: ALL_DONE
    notebook_task: {notebook_path: ../src/cleanup.py}
```

> **引っかけ**：既定の Run if は **All succeeded**。上流の1つが失敗すると下流は動かない（Upstream failed）。「失敗したときだけ通知」は **At least one failed**、「成否によらず必ず実行」は **All done**。

> **引っかけ**：ジョブ全体の状態は**末端（下流の無い）タスク**で決まる。**Succeeded with failures** は、一部のタスクが失敗しても**末端のタスクがすべて成功**したときの状態。

出典：<https://docs.databricks.com/aws/en/jobs/run-if> ・ <https://docs.databricks.com/aws/en/jobs/monitor> ・ <https://docs.databricks.com/api/workspace/jobs/create>

---

## 4. 再試行・タイムアウト・通知

| 設定 | 内容 |
| --- | --- |
| **再試行（Retries）** | タスクの設定で**追加**する。**ほとんどの構成で、失敗したタスクは既定では再試行されない**。サーバーレスのジョブは**再試行が自動で最適化**される。継続ジョブは**指数バックオフ** |
| **再試行間隔** | **ミリ秒**。**失敗した実行の開始時刻から再試行の開始時刻まで** |
| **タイムアウト** | 最大実行時間。超えると状態は **Timed Out**。**既定は 0（タイムアウト無し）** |
| **Warning（期待完了時間）** | 実行時間の警告のしきい値。超えるとイベントが発生し、通知を出せる |
| **再試行とタイムアウトの併用** | **タイムアウトは各再試行ごとに適用**される |
| **通知** | タスク単位・ジョブ単位で設定 |

```yaml
tasks:
  - task_key: load
    notebook_task: {notebook_path: ../src/load.py}
    max_retries: 2                       # 再試行の回数
    min_retry_interval_millis: 60000     # 再試行の間隔（ミリ秒）
    timeout_seconds: 5400                # 90 分
```

〔補足：YAML のキー `max_retries`・`min_retry_interval_millis`・`retry_on_timeout` は Jobs API のタスクの項目名で、バンドルのキーは REST API の作成リクエストの項目に対応する、というドキュメントの記述にもとづく。回数の既定値（0）と「タイムアウト時に再試行するか」の既定は、今回確認したページには無い〕

> **引っかけ**：状態が **Timed Out** になった（例：45 分で打ち切り）→ 直すのは**タスクのタイムアウトのしきい値**。「最大同時実行数」「上流の依存」「クラスターの自動終了」ではない。

> **引っかけ**：**再試行**は**タスクの自動再実行**、**修復実行**は**手動**の再実行（5 節）。別物。

出典：<https://docs.databricks.com/aws/en/jobs/configure-task>

---

## 5. 修復実行（Repair run）

**失敗した実行**を、**失敗・キャンセルされたタスクと、それに依存するタスクだけ**再実行する手動の操作。成功したタスクは再実行しない（時間と計算を節約）。

- 再実行は**ジョブの現在の設定**を使う。修復の前にノートブックのパスやクラスター設定を直しておけば、それが反映される。
- 各タスクは**最初のステップから**再開する。
- 修復の画面で入力した**パラメーター**は既存の値を上書きする。
- **2つ以上のタスク**を持つジョブだけで使える。1タスクのジョブは **Run now**。
- **タスクは冪等にならない**：Lakeflow Jobs はタスクの冪等性を保証しない。途中まで書いたタスクを再実行すると**重複**しうる。**上書き（overwrite）や MERGE** で書くのが安全。
- **共有ジョブクラスター**では、修復で `_v1` のような接尾辞の**新しいクラスター**が作られる。

| | 再試行（retry） | 修復（repair） |
| --- | --- | --- |
| 発動 | **自動**（タスクの設定） | **手動**（失敗した実行に対して） |
| 対象 | そのタスク | 失敗・キャンセル＋**依存するタスク** |

出典：<https://docs.databricks.com/aws/en/jobs/repair-job-failures>

---

## 6. 条件分岐：If/else condition

**真偽値の条件**でタスクグラフを分岐させるタスク。**1つの演算子と2つのオペランド**。オペランドは**ジョブパラメーター・タスクパラメーター・タスク値**を参照できる（例：`{{tasks.process_records.values.bad_records}} > 0`）。

| 演算子 | 比較 |
| --- | --- |
| `==` `!=` | **文字列**として比較（`12.0 == 12` は **false**） |
| `>` `>=` `<` `<=` | **数値**として比較（`12.0 >= 12` は true） |

- 参照できるタスク値は**数値・文字列・真偽値**だけ。それ以外の型は式が**失敗**する。数値以外は文字列に変換して比較される（真偽値 `true` は `"true"`）。
- **下流のタスクは既定で `(true)` の結果に依存**する。条件が**偽**のときに動かすなら、Depends on で **`(false)`** を選ぶ。
- **上流の失敗**に応じた分岐は If/else ではなく **Run if**。
- 条件の値を供給する上流タスクが**無効**だと、このタスクは失敗する。

```yaml
- task_key: check_quality
  condition_task: {op: GREATER_THAN, left: "{{tasks.validate.values.bad_rows}}", right: "0"}
  depends_on: [{task_key: validate}]
- task_key: quarantine
  depends_on: [{task_key: check_quality, outcome: "true"}]
  notebook_task: {notebook_path: ../src/quarantine.py}
- task_key: publish
  depends_on: [{task_key: check_quality, outcome: "false"}]
  notebook_task: {notebook_path: ../src/publish.py}
```

〔補足：`condition_task` の `op` の値（`GREATER_THAN` など）と `outcome` の書き方は Jobs API の項目名で、今回取得したページでは確認していない〕

> **引っかけ**：`==` は**文字列比較**なので `12.0 == 12` は偽。数値として比べたいなら `>=` と `<=` を組み合わせるなど、**数値比較の演算子**を使う。

出典：<https://docs.databricks.com/aws/en/jobs/if-else>

---

## 7. ループ：For each

配列の**各要素に対して**、**ネストしたタスク**を実行する。

| 項目 | 内容 |
| --- | --- |
| **Inputs** | **JSON の配列**。入力欄に直接なら最大 **5,000 文字**。**タスク値の参照**（`{{tasks.<name>.values.<value>}}`、最大 48 KB）や**ジョブパラメーター**（`{{job.parameters.<name>}}`、最大 10,000 文字）も使える |
| **Concurrency** | 並列に実行する反復の数。**既定は 1**（逐次） |
| ネストするタスク | 通常のタスク。**For each の中に For each は置けない** |
| 現在の要素 | `{{input}}`（要素）、`{{input.<key>}}`（オブジェクトの項目。例 `{{input.table}}`） |
| 下流 | ネストしたタスクの**タスク値**を、反復の順に並んだ**1つのリスト**として読める |

```yaml
- task_key: list_tables
  notebook_task: {notebook_path: ../src/list_tables.py}      # タスク値 tables に ["a","b","c"] をセット
- task_key: load_each
  depends_on: [{task_key: list_tables}]
  for_each_task:
    inputs: "{{tasks.list_tables.values.tables}}"
    concurrency: 3
    task:
      task_key: load_one
      notebook_task:
        notebook_path: ../src/load_table.py
        base_parameters: {table: "{{input}}"}
```

- 実行履歴では、反復の表を**「失敗した反復のみ」**で絞り込める。
- 入力を供給する上流タスクが**無効**だと、For each は失敗する。
- 巨大な配列は、**ルックアップテーブル**を使う方法がドキュメントで示されている。

> **引っかけ**：For each の**並列度の既定は 1**（逐次）。並列にしたいなら Concurrency を上げる。

出典：<https://docs.databricks.com/aws/en/jobs/for-each>

---

## 8. パラメーターとタスク値

| 仕組み | 用途 | 参照 |
| --- | --- | --- |
| **ジョブパラメーター** | ジョブ全体で共有する値（実行時に上書き可） | `{{job.parameters.<name>}}` |
| **タスクパラメーター** | タスクごとの値 | ノートブックのウィジェット等 |
| **タスク値（task values）** | **タスク間でデータを渡す**（件数・ファイル一覧・判定結果） | `{{tasks.<task_key>.values.<name>}}` |

- If/else と For each は**タスク値**と相性がよい（上流が値を作り、下流が分岐・ループする）。
- ジョブパラメーターは動的値の参照で **10,000 文字**まで。

---

## 9. ジョブのトリガーの種類

| トリガー | 動作 | 要点 |
| --- | --- | --- |
| **Scheduled（スケジュール）** | **時間ベース**で起動 | 一時停止・再開できる |
| **File arrival（ファイル到着）** | **Unity Catalog のストレージ**に新しいファイルが届くと起動 | 到着しない間は**コンピュートを使わない** |
| **Table update（テーブル更新）** | 監視するテーブルが**更新**されると起動 | 条件で「いずれか」「すべて」 |
| **Continuous（継続）** | 実行が**完了または失敗するたびに**新しい実行を開始 | **常に動いている**。**他のトリガーとは併用できない** |

- ワークスペース全体で、有効なトリガーは最大 **12,000**（一時停止中は数えない）。
- **ジョブは既定で同時に1実行**（`max_concurrent_runs = 1`）。キューが無効だと、上限を超えた実行は**スキップ**される。

出典：<https://docs.databricks.com/aws/en/jobs/triggers>

---

## 10. スケジュールトリガー

- **Simple**：時間単位と間隔を選ぶ（最初の実行時刻は**選べず**スケジューラーが決める）。**Advanced**：頻度・開始時刻・タイムゾーンを細かく指定でき、**Quartz cron 構文**を直接書ける。
- **最小間隔は 10 秒**（cron に関わらず）。
- **タイムゾーンと夏時間**：夏時間のあるゾーンでは、毎時のジョブが**夏時間の切り替え前後でスキップされたり 1〜2 時間ずれたりする**。**厳密な毎時**が必要なら **UTC**。
- スケジューラーは**低遅延向けではない**。ネットワークやクラウドの問題で**数分遅れる**ことがあり、遅れた実行はサービス復旧後すぐ始まる。
- Jobs API の `schedule` は `quartz_cron_expression` と `timezone_id` が必須。`pause_status` の既定は `UNPAUSED`。**`periodic`**（`interval` と `unit`：MINUTES／HOURS／DAYS／WEEKS）のトリガーもある。

```yaml
schedule:
  quartz_cron_expression: "0 0 2 * * ?"     # 毎日 02:00:00（Quartz は秒から始まる）
  timezone_id: UTC
  pause_status: UNPAUSED
```

> **引っかけ**：Quartz の cron は**先頭が秒**（`秒 分 時 日 月 曜日`）。Unix の cron（分から）と同じ書き方では1つずれる。

出典：<https://docs.databricks.com/aws/en/jobs/scheduled> ・ <https://docs.databricks.com/api/workspace/jobs/create>

---

## 11. ファイル到着トリガーとテーブル更新トリガー

### ファイル到着トリガー

```yaml
trigger:
  pause_status: UNPAUSED
  file_arrival:
    url: s3://my-bucket/vendor-drops/          # 外部ロケーションのルートまたはサブパス
    min_time_between_triggers_seconds: 900
    wait_after_last_change_seconds: 60
```

| 項目 | 内容 |
| --- | --- |
| 要件 | **Unity Catalog が有効**。場所は **Unity Catalog のボリュームまたは外部ロケーション**。**場所への READ** とジョブへの **CAN MANAGE**。**外部ロケーションでファイルイベントを有効**にするのを推奨（外部ロケーションの所有者か MANAGE が必要） |
| 検出 | **約1分ごとに**確認（ベストエフォート）。**サブディレクトリも再帰的**に確認。パスに**ワイルドカードは使えない**。外部テーブルや管理ストレージの場所を含めない |
| 上限（**ファイルイベント無し**） | ワークスペースあたり最大 **50 ジョブ**。場所のファイル数は最大 **10,000**（サブパス指定ならサブパスについて） |
| 上限（ファイルイベント有り） | ファイル数の上限は**無い**（ドキュメントの記載） |
| **Minimum time between triggers** | クールダウン。この秒数につき**最大1回**の実行。API では **60 秒以上** |
| **Wait after last change** | **デバウンス**。新しい到着のたびにタイマーがリセットされ、静まってから起動。API では **60 秒以上** |
| 課金 | クラウドのファイル一覧のコスト以外に**追加料金なし** |

### テーブル更新トリガー

```yaml
trigger:
  table_update:
    table_names: [main.silver.orders, main.silver.customers]
    condition: ALL_UPDATED          # または ANY_UPDATED
    min_time_between_triggers_seconds: 120
    wait_after_last_change_seconds: 60
```

| 項目 | 内容 |
| --- | --- |
| 対象 | Unity Catalog の **Delta・Iceberg の管理テーブル**、Delta の外部テーブル、**マテリアライズドビュー・ストリーミングテーブル**、（依存先が対応するテーブルの）ビュー。**更新・マージ・削除**を検知 |
| **ANY**／**ALL** | **「いずれかのテーブルが更新」**で起動（`ANY_UPDATED`）／**「すべてのテーブルが更新」**されて起動（`ALL_UPDATED`）。複数テーブルのときのみ |
| 権限 | ジョブの **Run as** の主体に、監視対象への **SELECT**（テーブルは**USE CATALOG・USE SCHEMA** も）。無いと評価に失敗してジョブは動かない |
| 上限 | 1トリガーあたり最大 **25 テーブル**。**10 テーブルを超える**監視は、**ファイルイベントの有効化**が全テーブルで必要 |
| `read_files` を使うビュー・非 Unity Catalog・フェデレーションに依存するビュー | トリガーは作れるが**実行は起動されない** |
| 時間の設定 | **最小間隔**が先に効き、その後に**最終更新後の待ち**（例：最小 120 秒＋待ち 60 秒） |

> **引っかけ**：テーブル更新トリガーで「**すべての上流テーブルが更新されてから**後続を動かす」なら **ALL_UPDATED**。1つでも更新されたら起動するのは **ANY_UPDATED**。

> **引っかけ**：ファイル到着の**待ち時間**の2つ（**最小間隔＝クールダウン**／**最終変更後の待ち＝デバウンス**）を取り違えない。前者は起動の**頻度の上限**、後者は到着が**落ち着くまで待つ**。

出典：<https://docs.databricks.com/aws/en/jobs/file-arrival-triggers> ・ <https://docs.databricks.com/aws/en/jobs/trigger-table-update>

---

## 12. 時間ベースかデータ駆動か

| 状況 | 選ぶトリガー | 理由 |
| --- | --- | --- |
| 毎日 02:00 に必ず実行（レポートの締め） | **Scheduled** | 時刻が要件 |
| 外部ベンダーが**不定期**にファイルを置く／何も来ない日がある | **File arrival** | 来たときだけ処理し、**待機中のコンピュートコストが無い**・空振りの実行が無い |
| 上流のパイプラインが更新したテーブルに追従 | **Table update**（複数なら ANY／ALL） | 依存関係に合わせて起動 |
| ストリーミング的に常時処理（ジョブを落としたくない） | **Continuous** | 完了・失敗のたびに再起動 |
| 人が判断して実行 | 手動 | 自動化の要件を満たさない |
| 「5 分ごとに**ポーリング**して新ファイルを探す」 | （避ける） | 来ない間も実行・コストが発生。ファイル到着トリガーで代替 |

**判断の軸**：**データがいつ来るか予測できるか**（できれば Scheduled）、**来たときだけ処理したいか**（File arrival／Table update）、**上流との依存**があるか。

> **引っかけ**：「新しいファイルの到着に合わせて動かし、**アイドルの間のコンピュートコストは避ける**」→ **ファイル到着**。**Scheduled を短い間隔で回す**（空振りの実行が増える）、**Continuous**（常に動く）、**手動**は不適切。

---

## 13. バンドルでのジョブの定義例

```yaml
resources:
  jobs:
    nightly_etl:
      name: nightly-etl
      schedule:
        quartz_cron_expression: "0 0 2 * * ?"
        timezone_id: UTC
      tasks:
        - task_key: bronze
          pipeline_task: {pipeline_id: ${resources.pipelines.orders_pipeline.id}}
        - task_key: gold_dashboard
          depends_on: [{task_key: bronze}]
          dashboard_task: {dashboard_id: ${resources.dashboards.sales.id}}
```

〔補足：`pipeline_task`・`dashboard_task` のキー名は Jobs API の項目名に対応するというドキュメントの記述にもとづく。個別のキーは今回確認したページには無い〕

---

## 14. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 上流の失敗時だけ通知タスクを動かす | Run if：**At least one failed** |
| 成否によらず後片付けを実行 | Run if：**All done** |
| 上流の件数で後続を分岐 | **If/else condition**（タスク値を参照） |
| テーブル一覧を1つずつ処理 | **For each**（Concurrency を上げれば並列） |
| 3回まで自動で再実行 | タスクの**再試行**（間隔はミリ秒） |
| 失敗した実行を、失敗分と依存分だけ手動で再実行 | **修復実行**（2タスク以上のジョブ） |
| タスクが 45 分で Timed Out、60 分かかる | **タスクのタイムアウトしきい値**を上げる |
| 不定期のファイル到着で起動、待機中のコスト無し | **File arrival** |
| 2つのテーブルが**両方**更新されたら起動 | **Table update（ALL_UPDATED）** |
| 毎時が夏時間でずれる | タイムゾーンを **UTC** に |
