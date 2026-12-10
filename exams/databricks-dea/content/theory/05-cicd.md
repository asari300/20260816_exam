---
title: CI/CD の実装（Git フォルダ・Declarative Automation Bundles・Databricks CLI）
order: 5
field: CI/CD の実装
desc: Databricks Git フォルダ（旧 Repos）でのブランチ・コミット・プッシュ・プルリクエスト・Declarative Automation Bundles（旧 Databricks Asset Bundles）の databricks.yml・targets・変数と上書き・デプロイモード・Databricks CLI の bundle コマンド・サービスプリンシパルによる自動化
---

# CI/CD の実装（Git フォルダ・Declarative Automation Bundles・Databricks CLI）

この分野は試験ガイドで **10%**（45問中およそ4〜5問）。**開発はワークスペースの Git フォルダ、デプロイはバンドル（DAB）＋ CLI**という役割分担が軸。**バンドルの変数・target・CLI コマンドの意味**が問われる。

名称：**Declarative Automation Bundles**（旧称 **Databricks Asset Bundles**、略して DAB）。**Databricks Git folders**（旧称 **Databricks Repos**）。ジョブは **Lakeflow Jobs**、パイプラインは **Lakeflow Spark Declarative Pipelines**（旧称 Delta Live Tables）。

| 試験ガイドの項目（言い換え） | 節 |
| --- | --- |
| 5.1 ワークスペースの UI で Git フォルダを使う（ブランチの作成と切り替え・コミットとプッシュ・プルリクエスト） | 1・2 |
| 5.2 バンドルの変数と上書きで、同じコードを dev・test・prod の target へ昇格する環境別設定 | 4・5・6 |
| 5.3 バンドルをデプロイして、ジョブ・パイプライン等を dev・test・prod へ昇格する | 3・5・7・8 |
| 5.4 Databricks CLI でバンドルなどを検証・デプロイ・管理する自動 CI/CD | 7・9 |

---

## 1. Databricks Git フォルダ

**Git フォルダ**は、Git リポジトリをワークスペースに統合する**ビジュアルな Git クライアントと API**。ノートブックとファイルを Git で管理し、共同開発と CI/CD につなぐ。

| 操作 | UI での手順・挙動 |
| --- | --- |
| **クローン** | **Create > Git folder**。親フォルダへの **CAN MANAGE** と Git の資格情報が必要。**スパースチェックアウト**はクローン時に設定 |
| **ブランチの作成** | Git ダイアログで **Create Branch** → ブランチ名 → **ベースのブランチ**を選ぶ |
| **ブランチの切り替え** | Git ダイアログのブランチのドロップダウン。**コンフリクトしない未コミットの変更は引き継がれる**。切り替え先に無い資産は**削除されることがあり**、戻すと**新しい ID と URL で再作成**される（取り消せない） |
| **コミットとプッシュ** | 変更を確認し、**コミットメッセージ（必須）**を入力して **Commit & Push**。`.py` `.scala` `.sql` `.r` のノートブックは**出力が既定で除外**される |
| **プル** | **Pull**。ノートブックとファイルがリモートの版に更新される。**コンフリクトは解決が必要**。プルで**ノートブックの状態がクリアされる** |
| **プルリクエスト** | **Git フォルダの UI には無い**。**Git プロバイダーの画面**で作成してマージする。既定ブランチにコミットできないなら、**新しいブランチを作ってプロバイダー側でプルリクエスト** |
| **マージ／リベース** | ケバブメニューから。リベースは**履歴を書き換え**、`git push --force` が走るので**共同作業者に影響**する |
| **コンフリクト解決** | マーカーを手で消す／**Keep all current changes**／**Take all incoming changes**／**Abort** → **Mark As Resolved** → **Continue Merge／Rebase** |
| **リセット** | `git reset --hard` ＋ `git push --force` に相当。**ローカルとリモートの変更が失われる** |

- **スパースチェックアウト**は、一度有効にすると**無効にできない**。除外パターン（`!`）は非対応。
- `git stash`・`git rebase -i` のような UI に無い操作は、**Git CLI**（パブリックプレビュー）が必要。

> **引っかけ**：「Databricks の Git フォルダの UI から**プルリクエストを作成**できる」は誤り。**Git プロバイダー側**で作る。

> **引っかけ**：リベースとリセットは**強制プッシュ**を伴う。共有ブランチでは危険。

出典：<https://docs.databricks.com/aws/en/repos/> ・ <https://docs.databricks.com/aws/en/repos/git-operations-with-repos>

---

## 2. 開発とデプロイの役割分担

| 層 | 役割 |
| --- | --- |
| **Git フォルダ**（開発） | 開発者が**ワークスペースで**書いてテストし、リモートの Git にコミットする |
| **Git**（ソース管理） | コードと**バンドルの設定ファイル**をバージョン管理する |
| **バンドル＋CLI**（デプロイ） | CI/CD ツール（GitHub Actions・Azure DevOps・Jenkins）が**バンドルをデプロイ**して dev → test → prod に昇格する |
| **サービスプリンシパル**（自動化の ID） | CI/CD は**個人ではなくサービスプリンシパル**で認証する |

- 公式は**バンドルを「CI/CD の推奨アプローチ」**とする。Git フォルダだけで本番を運用すると、**コードだけがバージョン管理され、ジョブやパイプラインの設定は管理されない**（本番の Git フォルダを手動またはマージ時に pull する構成）。
- **ジョブを Git ソースで動かす**構成は、**複数環境・ワークスペースをまたぐデプロイには不向き**。
- 認証は **OAuth のトークンフェデレーション（ワークロード ID フェデレーション）**が、**Databricks のシークレットを持たずに済む最も安全な方法**とされる。
- テストは **pytest** などで自動化できる。

出典：<https://docs.databricks.com/aws/en/dev-tools/ci-cd/>

---

## 3. Declarative Automation Bundles とは

**バンドル**は、プロジェクトの**ソースファイルと、Databricks のリソースを記述するメタデータ**を1つの単位にして、**構築・テスト・デプロイ**できるようにしたもの。ソース管理・コードレビュー・テスト・CI/CD を、データ・分析・AI のプロジェクトに持ち込む。

- 含められるもの：**ジョブ（Lakeflow Jobs）・パイプライン（Lakeflow pipelines）・ダッシュボード・Model Serving エンドポイント・MLflow の実験とモデル**、ノートブックなどのソース、テスト。
- 設定は **YAML**。プロジェクトの設定とリソースは `databricks.yml` と、別のリソース設定ファイルに書く。
- **要件**：Databricks CLI **v0.218.0 以降**、**ワークスペースファイルが有効**、CLI から対象ワークスペースへ接続できること（**OAuth の user-to-machine（U2M）**認証を推奨）。バンドルを**ワークスペース内だけ**で使うなら CLI は不要。

出典：<https://docs.databricks.com/aws/en/dev-tools/bundles/>

---

## 4. databricks.yml の構造

`databricks.yml` は**バンドルのルートに1つだけ**置く。**`bundle.name` が必須**。

| トップレベルのキー | 役割 |
| --- | --- |
| `bundle` | バンドル名（必須）・CLI のバージョン・git・デプロイの設定 |
| `include` | 追加で読み込む設定ファイル（リソースファイルなど。glob 可） |
| `resources` | デプロイするワークスペースのオブジェクト（jobs・pipelines・dashboards など） |
| `targets` | **名前付きのデプロイ先（環境）**。トップレベルの設定を上書きする |
| `variables` | 設定全体で使う**カスタム変数** |
| `workspace` | ホスト・プロファイル・ルートパスなど |
| `artifacts` | 成果物のビルド設定 |
| `sync` | 同期するファイルの包含・除外 |
| `permissions` | リソースの権限 |
| `run_as` | バンドルを実行するユーザーまたはサービスプリンシパル |
| `scripts` | 名前付きスクリプト |

- `presets` はトップレベルではなく **target の中**に置く。
- **`default: true` にできる target は1つだけ**。
- target は `artifacts`・`bundle`・`git`・`permissions`・`presets`・`resources`・`sync`・`variables`・`workspace`・`run_as` を**上書き**できる。

```yaml
# databricks.yml
bundle:
  name: sales-pipeline

include:
  - resources/*.yml

variables:
  catalog:
    description: 出力先のカタログ
    default: dev_catalog

targets:
  dev:
    default: true
    mode: development
    workspace:
      host: https://<dev-workspace-url>
  prod:
    mode: production
    workspace:
      host: https://<prod-workspace-url>
    variables:
      catalog: prod_catalog
    run_as:
      service_principal_name: <application-id>
```

```yaml
# resources/jobs.yml
resources:
  jobs:
    nightly_etl:
      name: nightly-etl
      tasks:
        - task_key: load-data
          notebook_task:
            notebook_path: ../src/load.py
            base_parameters: {catalog: ${var.catalog}}
```

出典：<https://docs.databricks.com/aws/en/dev-tools/bundles/settings>

---

## 5. 変数と上書き（環境別の設定）

**同じコードを dev・test・prod に昇格する**ために、環境で変わる値（カタログ名・ワークスペースのホスト・クラスター ID など）を**変数と target の上書き**で切り替える。

- `variables` に `description`・`default` などを書く。型は**既定で文字列**。**複雑な値**（クラスター設定など）は **`type: complex`**。
- 参照は **`${var.<name>}`**。
- **`lookup`** で、オブジェクト名（クラスター・ウェアハウスなど）から **ID を解決**できる。**一致が0件または複数だと解決に失敗**。

**値の決まる順序（優先順位が高い順）**

| 順 | 設定元 |
| --- | --- |
| 1 | CLI の **`--var="<key>=<value>"`**（`validate`・`deploy`・`run`） |
| 2 | 環境変数 **`BUNDLE_VAR_<name>`** |
| 3 | `.databricks/bundle/<target>/variable-overrides.json` |
| 4 | **target の中の `variables`** |
| 5 | トップレベルの **`default`** |

- CLI は**最初に値を与えた設定元**を採用する。
- **バンドルの変数は「デプロイ時」の変数**。**実行ごとに値を変えたい**なら**ジョブのパラメーター**を使う。
- 解決後の値は `databricks bundle validate --output json` で確認できる。

**秘密情報の扱い**：パスワードなどを `databricks.yml` やノートブックのコードに**書かない**。バンドルの**変数**を宣言し、値は CI/CD のシークレットから**環境変数 `BUNDLE_VAR_<name>`** として渡す（デプロイ時に注入され、ソースにも YAML にも残らない）。ノートブックの実行時にはシークレットスコープ（`dbutils.secrets.get`）を使う方法もある〔補足：シークレットを `BUNDLE_VAR_` で渡す具体例はドキュメントの変数のページには無く、変数の優先順位の記述にもとづく説明〕。

> **引っかけ**：`--var` が環境変数 `BUNDLE_VAR_` より**優先**される。CI で環境変数を設定していても、コマンドラインの `--var` が勝つ。

> **引っかけ**：秘密情報を YAML に直書きして「隠す」のではなく、**変数を宣言して値を外（環境変数や `--var`）から渡す**。

出典：<https://docs.databricks.com/aws/en/dev-tools/bundles/variables>

---

## 6. デプロイモード（target の mode）

`mode` を設定すると、`bundle deploy -t <target>` で**既定の動作のまとまり**が適用される。

| | **development** | **production** |
| --- | --- | --- |
| リソース名 | **`[dev <ユーザーの短縮名>]` の接頭辞**が付く（ファイル・ノートブック以外）。デプロイ済みのジョブとパイプラインに **`dev` タグ** | 接頭辞なし |
| パイプライン | `development: true` | **`development: false`** であることを検証 |
| スケジュールとトリガー | **一時停止**される（`pause_status: UNPAUSED` で解除） | 一時停止されない |
| ジョブの同時実行 | **有効**（`max_concurrent_runs: 1` で無効化） | — |
| クラスターの上書き | `--cluster-id` で**既存クラスター定義を上書きできる** | **許可されない** |
| Git ブランチ | — | target の `git.branch` と**現在のブランチが一致**するか検証（`--force` で上書き） |
| `run_as` と権限 | — | **サービスプリンシパルを推奨**。`run_as` と `permissions` が設定されているか検証 |
| デプロイのロック | **無効**（`bundle.deployment.lock.enabled: true` で再有効化） | — |

- **プリセット**（`name_prefix`・`pipelines_development`・`trigger_pause_status`・`jobs_max_concurrent_runs`・`tags` など）は、`mode` の既定の動作を**上書き**する。**個別のリソース設定はプリセットより強い**。

> **引っかけ**：development モードでデプロイすると、ジョブの**スケジュールが一時停止**される。「デプロイしたのに動かない」の典型原因。

> **引っかけ**：本番モードでは**接頭辞は付かない**。接頭辞と一時停止は**開発モードの動作**。

出典：<https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes>

---

## 7. Databricks CLI の bundle コマンド

| コマンド | 用途 |
| --- | --- |
| `databricks bundle init [TEMPLATE]` | テンプレート（既定・独自）からプロジェクトを作る |
| `databricks bundle validate` | 設定の**検証**（`--output json` で解決後の値） |
| `databricks bundle deploy` | ターゲットのワークスペースへ**デプロイ** |
| `databricks bundle run [KEY]` | デプロイ済みのジョブ・パイプラインを**実行** |
| `databricks bundle destroy` | デプロイ済みのリソースを**削除** |
| `databricks bundle summary` | デプロイ内容の要約 |
| `databricks bundle generate {job｜pipeline｜dashboard｜app ...}` | **既存のワークスペースのリソース**から設定の YAML を生成 |
| `databricks bundle deployment bind KEY RESOURCE_ID` | 既存のリソースを、バンドルのリソースに**紐づける**（同期） |
| `databricks bundle deployment unbind KEY` | 紐づけの解除 |
| `databricks bundle plan` ／ `open` ／ `sync` | 計画の確認／ワークスペースで開く／同期 |

| フラグ | 意味 |
| --- | --- |
| **`-t, --target`** | 使う target（グローバル） |
| **`--var "k=v"`** | 変数の値（グローバル） |
| `--force` | `deploy` の検証を**上書き**（Git ブランチの検証など） |
| `--auto-approve` | `deploy`・`destroy`・`deployment bind` の**対話の承認を省く** |

```bash
databricks bundle validate -t prod
databricks bundle deploy   -t prod
databricks bundle run      -t prod nightly_etl
```

- **`-t` を省略すると、`default: true` の target**にデプロイされる。

> **引っかけ**：`bundle deploy` は**デプロイ**（リソースを作る・更新する）、`bundle run` は**実行**。デプロイしただけではジョブは走らない（トリガーやスケジュールが無ければ）。

出典：<https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands>

---

## 8. 昇格の流れ（dev → test → prod）

1. 開発者は **Git フォルダ**（または手元）でブランチを切って開発し、**コミット・プッシュ**。Git プロバイダーで**プルリクエスト**を出してレビュー・マージ。
2. CI で **`bundle validate`**、**pytest** などのテスト。
3. 開発ブランチは **dev target** へデプロイして動作確認（`mode: development`）。
4. メインブランチへのマージで、CI/CD が **test → prod の target**へ **`bundle deploy -t ...`**（サービスプリンシパルで認証）。
5. **同じコードベース・同じ定義**を、target の変数と上書きだけで環境ごとの値に切り替える。

```yaml
# GitHub Actions の例（骨子）
- run: databricks bundle validate -t prod
- run: databricks bundle deploy   -t prod
  env:
    DATABRICKS_HOST: ${{ vars.DBX_HOST }}
    DATABRICKS_CLIENT_ID: ${{ secrets.DBX_CLIENT_ID }}
    DATABRICKS_CLIENT_SECRET: ${{ secrets.DBX_CLIENT_SECRET }}
    BUNDLE_VAR_catalog: prod_catalog      # 変数 catalog の値を環境変数で渡す
```

〔補足：`DATABRICKS_HOST`・`DATABRICKS_CLIENT_ID`・`DATABRICKS_CLIENT_SECRET`（サービスプリンシパルの OAuth M2M）は CLI の標準的な認証の環境変数。今回確認した CLI のページには認証の詳細が無く、別ページ（CLI の認証）への案内のみ〕

---

## 9. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| ETL（ジョブ・パイプライン）を Git でバージョン管理し、複数環境へ昇格 | **Declarative Automation Bundles** ＋ CI/CD |
| ワークスペース内でブランチを切って編集・コミット | **Git フォルダ**（Create Branch → Commit & Push） |
| プルリクエストを作る | **Git プロバイダー**の画面 |
| 環境ごとにカタログ名を変える | **変数**＋ **target の `variables` の上書き** |
| パスワードを YAML に書きたくない | **変数＋環境変数 `BUNDLE_VAR_<name>`**（CI のシークレットから） |
| 設定の誤りを事前に検出 | `databricks bundle validate` |
| 既存のジョブを YAML に起こす | `databricks bundle generate job` |
| 既存のリソースとバンドルを同期 | `databricks bundle deployment bind` |
| CI の認証 | **サービスプリンシパル**（OAuth フェデレーション／M2M） |
| 本番へのデプロイを安全に | `mode: production`（`run_as`・`git.branch`・permissions） |
