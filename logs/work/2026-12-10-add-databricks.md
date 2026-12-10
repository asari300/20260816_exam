# add-databricks

- 日付: 2026-12-10 / ブランチ: feature/add-databricks / 対象の試験: `databricks-dea`（Databricks Certified Data Engineer Associate）
- 依頼: 公式の試験ガイドをシラバスとして、`kind: syllabus` の試験を1つ追加する（exam.yaml・取得設定・理論7章）。カードと再解答は別作業。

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
