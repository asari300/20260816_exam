# add-databricks

- 日付: 2026-12-10 / ブランチ: feature/add-databricks / 対象の試験: `databricks-dea`（Databricks Certified Data Engineer Associate）
- 依頼: 公式の試験ガイドをシラバスとして、`kind: syllabus` の試験を1つ追加する（exam.yaml・取得設定・理論7章）。カードは続けて追加（下の「カード執筆」）。再解答は別作業。

## 決めたこと

- **一次資料**: 認定資格ページ（https://www.databricks.com/learn/certification/data-engineer-associate）のリンク先
  `.../2026-10/Databricks-Certified-Data-Engineer-Associate-Exam-Guide-August-2026.pdf` を取得し、
  手元に保存済みの `dbx_dea.pdf` と **sha256 が一致**（9714ef0b…, 283,878 byte）することを確かめた。
  ガイドの版は「Exam Published 2026-05-04 / Exam Guide Updated 2026-08-06」。
- **分野**: ガイドの Section 1〜7 をそのまま7分野にし、weight は 6/21/22/16/10/10/15（合計100）。名称は言い換え。
- **試験の事実**は、ガイドとページに書いてあるものだけ `scoring.note` に入れた（45問採点＋最大10問の採点対象外・90分・英/日/pt-BR/韓・有効2年・前提なし・オンライン監督またはテストセンター）。
  ページに「Databricks は合格点を公表しない」とあるので合格点は書かない。**受験料は変わりうるので書かない**（依頼の「価格なし」に従う）。
- **ガイド付属の例題10問は写さない・言い換えない**。例題が突く論点（スキュー・UC の権限・UNSET MANAGED・Timed Out・ファイル到着など）は、
  ガイドの項目に含まれる**公式ドキュメントの事実**として理論に書いたが、設例・選択肢の組み立ては独自にした。
- **Anki**: model_ids 1739284760〜63。メイン・全 worktree の exam.yaml を grep し、未使用であることを確認（750〜53 は Azure）。
  deck_root「Databricks Data Engineer Associate」、guid_namespace `databricks-dea`、decks は gcp-ace と同じ4種（公式・理論・択一・穴埋め）。
  公式集は計算式を持たないので gcp-ace と同様に空。
- **著作権**: ガイドは © Databricks。`sources/.gitignore` で `pdf/` を除外し、コミットしない（aws-saa・gcp-ace と同じ）。
- **名称**: 現行ドキュメントに合わせ、Lakeflow Connect / Lakeflow Spark Declarative Pipelines（旧 Delta Live Tables、Python は `from pyspark import pipelines as dp`、旧 `dlt`）/
  Lakeflow Jobs / Declarative Automation Bundles（旧 Databricks Asset Bundles）/ Git folders（旧 Repos）/ AUTO CDC（旧 APPLY CHANGES）。
  Delta Sharing は 2026-06 に **OpenSharing** へ改称されたとドキュメントが書いているので「OpenSharing（旧 Delta Sharing）」とした。
- **ガイドとドキュメントの食い違い**: ガイドは「GRANT・REVOKE・DENY」と書くが、ドキュメントは SQL の `DENY` を `hive_metastore` 専用（Unity Catalog は非対応）、
  UC は ABAC の DENY ポリシー（Beta・`MANAGE ACCESS CONTROL` のみ）とする。理論には両方を書き、〔補足〕で見分け方を示した。
  同様に「管理→外部」の一般コマンドはドキュメントに無い（`UNSET MANAGED` の 14 日以内のロールバックのみ）ので、無いものを作らず、無いと書いた。
- **「標準コネクタ」**: ガイドの用語。ドキュメントは Auto Loader・Kafka を「マネージドコネクタよりカスタマイズ性が高い」選択肢として並べているので、その整理で書き〔補足〕を付けた。
- 検証できなかった事実は本文に **〔補足〕** を付けた（カードの根拠にはしない）。WebFetch は小型モデルによる要約で返るため、
  数値・既定値はページ本文に書いてあったものだけを事実扱いにした。PySpark リファレンスの本文は取得できず（ナビだけ返る）、
  `union`・`unionByName`・`explode`・`dropDuplicates`・`summary`・`approx_count_distinct` は標準 API の知識で書き、その旨を理論に記した。

## やったこと

- `exams/databricks-dea/exam.yaml`、`sources/.gitignore`、`sources/SOURCES.md`（`examkit fetch` が生成）。
- `content/theory/01〜07`（下表）、`formulas.yaml`（空）、`00-formulas.md`・`README.md`（theory が生成）、`content/anki-import.md`。
- `README.md` の試験一覧に1行追加。
- 理論書の構成（各章の冒頭に、ガイドの項目と節の対応表）:

| 章 | weight | サイズ |
| --- | ---: | ---: |
| 01-platform | 6% | 18 KB |
| 02-ingest | 21% | 28 KB |
| 03-transform | 22% | 31 KB |
| 04-jobs | 16% | 24 KB |
| 05-cicd | 10% | 18 KB |
| 06-optimize | 10% | 25 KB |
| 07-governance | 15% | 31 KB |

## 検証

- `examkit fetch --exam databricks-dea`: 1/1 ファイル（283,878 byte）。サイズ不一致のエラーなし。
- `examkit theory --exam databricks-dea`: 理論 8 ページ（7章＋公式集）。
- `examkit cards --exam databricks-dea`: 0 枚（原稿が未作成）。.apkg 52 KB。
- `examkit validate --exam databricks-dea`: **ERROR 0 / WARN 0**。
- メモリが少ないため全体の `build` は回していない（1試験ぶんの手順のみ）。生成物（site / dist / reports）は作ってから削除し、コミットしていない。
  ※ CLAUDE.md は生成物のコミットを求めるが、今回は依頼により統合側で一括して作り直す前提。

## 残したこと

- **カード**: `content/cards/mcq_cards.yaml`・`cloze_cards.yaml` が未作成（全部オリジナル。ガイドの例題は使わない）。
- **再解答**: `verify/mcq_answers.yaml`・`cloze_answers.yaml`（ブラインドの再解答と突合）が未実施。
- 〔補足〕の項目（all-purpose／job compute の課金の違い・REST 取り込みの書き方・タスク再試行の API 項目名と既定値・
  Delta の CHECK 制約・`CREATE POLICY` の構文・OOM の一般論・ABAC の細部）は、カードの根拠にしない。必要なら公式ページで確認してから昇格させる。
- 理論書の全体を公式ドキュメントと突き合わせる校閲はしていない（取得・要約した範囲のみ）。

## カード執筆（穴埋め125・穴埋め選択125）

- 日付: 2026-12-10。`content/cards/cloze_cards.yaml`（Z-<分野>-NNN）と `mcq_cards.yaml`（S-<分野>-NNN）。分野の記号は PLAT/ING/TRN/JOB/CICD/OPT/GOV。
- 配分（weight に比例）:

| 分野 | weight | 穴埋め | 穴埋め選択 |
| --- | ---: | ---: | ---: |
| PLAT | 6% | 8 | 7 |
| ING | 21% | 26 | 26 |
| TRN | 22% | 27 | 28 |
| JOB | 16% | 20 | 20 |
| CICD | 10% | 12 | 13 |
| OPT | 10% | 13 | 12 |
| GOV | 15% | 19 | 19 |

- 決めたこと
  - **事実の根拠**: 理論書の〔補足〕でない記述だけを使い、数値・既定値・オプション名・構文は docs.databricks.com の該当ページを WebFetch で一つずつ確認してから採った。確認できなかったものはカードにしない
    （例: COPY INTO の「同名で置き直したファイルのスキップ」・Auto Loader の cloudFiles.useManagedFileEvents などの設定名・Quartz の先頭が秒であること・ABAC のテーブル所有者による上書き不可・CLUSTER BY AUTO / CLUSTER BY NONE の構文）。
  - **PySpark の DataFrame API**（`unionByName`・`dropDuplicates`・`summary`・`row_number`・`F.broadcast` など）は、docs.databricks.com では挙動を確認できなかったのでカードにしない。
    代わりに確認できた SQL 側（UNION ALL・LEFT ANTI JOIN・BROADCAST ヒントの優先順位・explode_outer・approx_count_distinct・count の NULL の扱い）で出した。
  - **公式ガイドの例題10問**（スキューと ソルティング／Delta＋UC／監査ログ／サーバーレス SQL ウェアハウス／バンドルの昇格／BUNDLE_VAR_／列マスク／UNSET MANAGED／Timed Out／ファイル到着）は一度だけ読み、設例も選択肢も写さない。
    同じ論点の事実（ソルティングの2段階・AQE が結合のみ・ファイル到着の場所の条件・ALL_UPDATED など）は、別の設例か穴埋めの単独の事実として出した。UNSET MANAGED・SET EXTERNAL・DENY は扱っていない（ガイドとドキュメントの食い違い）。
  - **ブロードキャストの閾値の数値**（10 MB / 30 MB）は Apache Spark と Databricks で違うのでカードにしていない。shuffle.partitions の既定は「Apache Spark では 200、サーバーレスでは auto」と書き分けた。
  - 旧称: OpenSharing（旧 Delta Sharing）は穴埋めで `[[OpenSharing|Delta Sharing]]`、AUTO CDC は `[[AUTO CDC|APPLY CHANGES]]`、冪等性は `[[冪等性|冪等]]`。
  - 正答位置は穴埋め選択125枚で A=32 / B=31 / C=31 / D=31。数値の選択肢は昇順。解説は選択肢を内容で指す。
- 理論書の修正（誤りというより「ページで確認できない」記述の格下げ）:
  - 02-ingest: COPY INTO で「同名で置き直したファイルもスキップ」「非常に大きなディレクトリでは Auto Loader が推奨」を〔補足〕に。JDBC の「ドライバー1スレッド」を「JDBC ドライバーが1スレッド」に（Spark のドライバーではない）。
  - 03-transform: ストリーミングテーブルの更新は「所有者のみ」と書かれた節と「所有者または REFRESH 権限」の節が公式ページ内で食い違うことを注記。
  - 07-governance: ABAC のポリシーが「テーブルの所有者に上書き・削除されない」は ABAC のページで確認できなかったので〔補足〕に。
- 検証: `examkit cards --exam databricks-dea` で 250 枚（.apkg 264 KB）、`examkit validate --exam databricks-dea` は **ERROR 0 / WARN 0**。メモリが少ないため全体の `build` は回していない。生成物は削除してコミットしていない。
- 残したこと: 再解答（`verify/mcq_answers.yaml`・`cloze_answers.yaml`）。以下は理論書の記述のままで、カードの根拠としては公式ページで確認できたものだけを採った。疑わしいカード・未確認の項目は下に残す。
  - S-ING-013（addNewColumns の「失敗してから再起動で進む」挙動）・S-ING-014（救出列に入る「大文字小文字の不一致」）は、取得したページの要約で直接の引用が取れていない。他にも Z-ING の skipChangeCommits は SQL リファレンスで確認済みだが、PLAT の「RESTORE」「DESCRIBE HISTORY」の書式は履歴のページで確認済み。

## 再解答（独立した解き手）と裁定

- 解き手の答えは `verify/cloze_answers.yaml`（125枚）・`verify/mcq_answers.yaml`（125枚）に原文のまま写した。
- 初回の突合: 穴埋め選択 124/125 一致（不一致 S-JOB-018）、穴埋め 136/139 か所一致（不一致 Z-ING-010 / Z-GOV-012 / Z-GOV-015）。
- 不一致の判断（すべて a: 原稿を直した。裁定した件は 0）:
  - S-JOB-018: テーブル更新トリガーの上限は、ファイルイベントが無いと 10、あると 25 で、「最大何個か」は設問として一意でなかった。数字そのものも暗記向きでないので「10個を超えるときに全テーブルで必要なもの＝ファイルイベント」に差し替え。
  - Z-ING-010: docs は「file notification mode using file events」と書く。設問が「ファイルイベントを使う［空欄］」で、空欄の答えがファイル通知とファイルイベントのどちらも読めた。空欄を「ファイルイベント」に移して一意にした。
  - Z-GOV-012: 「関数は［空欄］を返し、FALSE を返した行は除外」で TRUE と読めた。「戻り値の型は［空欄］」に直した。
  - Z-GOV-015: 「ガバナンスタグ」と「タグ」が区別できなかった。「アカウントレベルで定義し、使える値を決めて管理するタグ」と定義を足した。
- 事前の点検で直したもの（一致していても学習者は1枚だけを見るため）:
  - Z-JOB-016（スケジュールの最小間隔 10 秒）: 数字だけを問う。docs の「The job scheduler is not intended for low-latency jobs.」を使い、「低遅延向けではない」に差し替え。
  - Z-JOB-010（タイムアウトの既定 0）: 既定値の暗記なので、「時間内に終わらなかったタスクの状態＝Timed Out」に差し替え。
  - Z-CICD-012: 設問に `--target` が見えていて答えを印字していた。`[[-t|--target]]` と別名を宣言し、括弧書きを外した。
  - Z-TRN-014: 現行の名称は temporary view（`@dp.temporary_view`）なので `[[ビュー|一時ビュー]]`。Z-PLAT-008 は `[[インスタンスプール|プール]]`（docs は pools）。
- 差し替え・書き換えた7枚（回答を消した。新しい解き手が解き直す）: Z-ING-010, Z-GOV-012, Z-GOV-015, Z-JOB-010, Z-JOB-016, Z-CICD-012, S-JOB-018。
- 確認した事実（すべて docs.databricks.com）:
  - OpenSharing の改称: docs 本体（/delta-sharing/ と /delta-sharing/share-data-databricks）は OpenSharing とだけ書き、旧称への言及は無い。発表は https://www.databricks.com/blog/delta-sharing-opensharing-what-changed-whats-next に「Delta Sharing has evolved into OpenSharing」「On June 10, 2026, Databricks and the Linux Foundation jointly announced OpenSharing」「existing Delta Sharing clients and integrations remain compatible」とある（「renamed」とは書いていない）。https://www.databricks.com/blog/introducing-opensharing-next-evolution-delta-sharing-agentic-era は 2026-06-16 付で「the next evolution of Delta Sharing」。Z-GOV-016 は旧称を設問に出さず、`[[OpenSharing|Delta Sharing]]` で両方を正答にした（ガイドや既存の連携は旧称のまま）。S-GOV-014 は「旧称 Delta Sharing」を設問に書くが、他の3つ（Federation・Lakeflow Connect・Auto Loader）が方向や用途で明らかに違うので概念でも解ける。
  - addNewColumns: /ingestion/cloud-object-storage/auto-loader/schema の表に「Stream fails with an UnknownFieldException after Auto Loader adds the new columns to the schema.」「Restarting the stream resumes processing with the updated schema.」。S-ING-013 の根拠を確認。
  - 救出列: 同ページに「The column is missing from the schema. / Type mismatches. / Case mismatches.」と「JSON blob with the rescued columns and the source file path」。S-ING-014 の根拠を確認。
  - テーブル更新トリガー: /jobs/trigger-table-update に「A trigger can monitor up to 25 tables」「When file events are disabled, the limit is 10」「To monitor more than 10 tables, file events must be enabled for each monitored table」。
  - スケジュール: /jobs/scheduled に「minimum interval of 10 seconds」「not intended for low-latency jobs」。
  - Run if: /jobs/run-if に Upstream failed（All succeeded / At least one succeeded / None failed）・Excluded（At least one failed / All failed）、Excluded は成功扱い・Upstream failed は失敗扱い。Z-JOB-004 は正しい。
  - 修復実行: /jobs/repair-job-failures に「Repair is supported only with jobs that orchestrate two or more tasks.」「To re-run a failed single-task job, trigger it again with Run now.」。Z-JOB-012 は正しい。
  - タイムアウト: Jobs API の create に「A value of 0 means no timeout」（既定 0）。/jobs/configure-task に「sets its status to Timed Out」「the timeout applies to each retry」。再試行: 「For most configurations, the default setting does not retry any tasks on task failure.」（S-JOB-006 は正しい）。
  - バンドル: /dev-tools/bundles/deployment-modes に production は「does not allow overriding any existing cluster definitions」（S-CICD-006 は正しい）。
  - 検出方式: /ingestion/.../file-detection-modes に「Auto Loader uses directory listing mode by default.」「Databricks recommends file notification mode using file events … for most workloads.」。
  - SQL ウェアハウス: /compute/sql-warehouse/warehouse-types に Pro は「does not support Intelligent Workload Management」、サーバーレスだけが IWM（S-PLAT-007 は正しい）。
  - ガバナンスタグ: /data-governance/unity-catalog/abac/core-concepts に「Governed tags are key-value pairs defined at the account level and applied to Unity Catalog securable objects」「Define the governed tag keys and their allowed values …」。
- 点検して直さなかったもの: Z-PLAT-008, Z-ING-001, Z-ING-009, Z-OPT-007, Z-JOB-015, S-JOB-006, S-OPT-003, S-PLAT-006, S-PLAT-007, S-CICD-006, Z-JOB-004, Z-JOB-012（答えが一意、または別名を宣言済み）。
- 突合の結果: 書き換えた7枚を除き 穴埋め選択 124/124 一致・穴埋め 133/133 か所一致・裁定済み 0・未解決 0。書き換えた7枚（穴埋め6・選択1）は未解答で、新しい解き手の再解答待ち。`examkit cards` 250枚・`validate` ERROR 0 / WARN 0。理論書は変更なし。

## 2回目の再解答と最終結果

- 書き換えた7枚を別の解き手が解き直した結果、不一致は2件。
  - Z-JOB-016: 再解答「低レイテンシ」。low-latency の訳語の違いで同じもの。原稿を `[[低遅延|低レイテンシ]]` にして閉じた（b）。
  - S-JOB-018: 再解答は予測最適化（原稿は3＝ファイルイベント）。https://docs.databricks.com/aws/en/jobs/trigger-table-update を再度開き、「When file events are disabled, the limit is 10.」「File events are required for a trigger to monitor more than 10 tables.」を確認。他の選択肢はトリガーの検出と無関係で正答は一意なので、`verify/mcq_answers.yaml` の `adjudicated:` に理由つきで裁定した（c）。
- 最終: 択一 124/125 一致・裁定済み 1・不一致 0・未解答 0、穴埋め 139/139 か所一致・未解決 0・未解答 0。`resolve` の終了コード 0、`cards` 250枚、`validate` ERROR 0 / WARN 0。README の databricks-dea の行を「完成」に更新。
