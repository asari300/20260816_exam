---
title: Terraform によるインフラの維持（import・状態の確認と変更・詳細ログ）
order: 7
field: Terraform によるインフラの維持
desc: 既存インフラの取り込み（import ブロックと terraform import・設定の生成）・terraform state の各コマンド・moved/removed ブロック・-replace と -target・TF_LOG による詳細ログ
---

# Terraform によるインフラの維持（import・状態の確認と変更・詳細ログ）

Exam Content List 004 の目標 7（項目 7a〜7c）に対応する章。対象版は Terraform 1.12。実行は 1.12.2（差があれば 1.17.3 を併記）。

## この章を終えると

- 既存のインフラを Terraform の管理下に取り込む 2 つの方法（`import` ブロックと `terraform import` コマンド）の違いと手順を言える。
- `terraform state list/show/pull/mv/rm`・`terraform show`・`terraform output` で状態を調べ、`moved`・`removed` ブロックでアドレスの変更や管理から外す操作を宣言できる。
- `-replace`・`-target` の使いどころと注意を言える。
- `TF_LOG` の水準・`TF_LOG_PATH`・`TF_LOG_CORE`/`TF_LOG_PROVIDER` を使ってログを取り、扱いの注意（秘密が混じる）を言える。

| 試験の項目（言い換え） | 節 |
| --- | --- |
| 7a 既存のインフラを Terraform のワークスペースに取り込む | 1 |
| 7b CLI で状態を調べる | 2 |
| 7c 詳細ログをいつ・どう使うか | 3 |
| （関連）状態の変更・作り直し | 2.3〜2.5 |

---

## 1. 既存インフラの取り込み（7a）

すでに存在する（手作業や別のツールで作った）オブジェクトを、**Terraform の状態に結びつけて**管理下に置く操作が **import**。

**import がするのは「状態に記録する」こと**。構成ファイルは **自分で書く**（`import` ブロックの設定生成を使えば雛形を作れる）。取り込んだあと `plan` が **No changes** になる（構成が現実と合っている）まで直す。

| | `import` ブロック | `terraform import` コマンド |
| --- | --- | --- |
| 書く場所 | 構成ファイルの `import { to = ..., id = ... }` | コマンドライン |
| 実行の流れ | `plan`／`apply` の中で行う（**計画で内容を確認できる**） | コマンドを実行すると、**すぐに状態を書き換える** |
| 構成の生成 | **`plan -generate-config-out=FILE`** で `resource` ブロックを生成できる | できない（先に `resource` ブロックを書く） |
| 複数 | 複数の `import` ブロックを置ける | **1 回に 1 つ** |
| 位置づけ | 通常のワークフロー（レビュー可能・複数向き） | 1 つだけの取り込み向き |

### 1.1 `import` ブロック

```hcl
resource "random_integer" "n" {
  min = 1
  max = 10
}

import {
  to = random_integer.n       # 取り込み先のアドレス
  id = "7,1,10"               # 現実のオブジェクトを指す ID（プロバイダーが決める書式）
}
```

`to` に対応する `resource` ブロックが **無ければエラー**になる（実行）：

```text
│ Error: Configuration for import target does not exist
│
│   on main.tf line 35, in import:
│   35:   to = random_integer.g2
│
│ The configuration for the given import target random_integer.g2 does not
│ exist. If you wish to automatically generate config for this resource, use
│ the -generate-config-out option within terraform plan. Otherwise, make sure
│ the target resource exists within your configuration. For example:
│
│   terraform plan -generate-config-out=generated.tf
```

`id` の書式は **リソースごとに違う**（プロバイダーのドキュメントで確かめる）。`random_integer` は `"結果,最小,最大"` の形（実行：`"7,1,10"` で `result = 7`）。

### 1.2 設定の生成

`resource` ブロックを書かずに、`import` ブロックだけを置いて計画を作ると、**構成の雛形を生成**できる。

```text
$ terraform plan -generate-config-out=generated.tf
random_integer.n: Preparing import... [id=7,1,10]
random_integer.g: Preparing import... [id=4,1,10]
random_integer.n: Refreshing state... [id=7]
random_integer.g: Refreshing state... [id=4]

Terraform will perform the following actions:

  # random_integer.g will be imported
  # (config will be generated)
    resource "random_integer" "g" {
        id     = "4"
        max    = 10
        min    = 1
        result = 4
    }

  # random_integer.n will be imported
    resource "random_integer" "n" {
        id     = "7"
        ...
    }

Plan: 2 to import, 0 to add, 0 to change, 0 to destroy.
╷
│ Warning: Config generation is experimental
│
│ Generating configuration during import is currently experimental, and the
│ generated configuration format may change in future versions.
╵
Terraform has generated configuration and written it to generated.tf. Please
review the configuration and edit it as necessary before adding it to version
control.
```

生成された `generated.tf`：

```hcl
# __generated__ by Terraform from "4,1,10"
resource "random_integer" "g" {
  keepers = null
  max     = 10
  min     = 1
  seed    = null
}
```

- **生成された設定は下書き**。内容を確認して直し、本体の構成ファイルに移す。
- 出力先は **まだ存在しない新しいファイル名**にする（実行：すでにあるファイル名を指定すると、上書きされずに `Target generated file already exists` で止まる。そのファイルが不正な内容だと、構文エラーが先に出る）。
- 実行時に **「設定の生成は実験的」という警告**が出る（1.12.2。1.17.3 での扱いは確認していない）。〔補足〕

そのまま `apply` すると取り込まれる（実行）：

```text
$ terraform apply -auto-approve
...
random_integer.g: Importing... [id=4,1,10]
random_integer.g: Import complete [id=4,1,10]
random_integer.n: Importing... [id=7,1,10]
random_integer.n: Import complete [id=7,1,10]

Apply complete! Resources: 2 imported, 0 added, 0 changed, 0 destroyed.
```

- 取り込み後、`import` ブロックを **残しても、消してもよい**。残しておくと、状態から外れたときにまた取り込まれる（実行：`state rm` した後の `plan` に `will be imported` が出た）。
- 〔補足〕`import` ブロックの `for_each` や、モジュール内での利用の対応版は、変更履歴の要約でしか見ておらず、実行していない。カードにしない。

### 1.3 `terraform import` コマンド

先に **`resource` ブロックを自分で書く**。無いと失敗する（実行）：

```text
$ terraform import random_integer.c "3,1,10"
Error: resource address "random_integer.c" does not exist in the configuration.

Before importing this resource, please create its configuration in the root module. For example:

resource "random_integer" "c" {
  # (resource arguments)
}
```

書いてから実行すると、状態に取り込まれる。

```text
$ terraform import random_integer.c "3,1,10"
  Prepared random_integer for import
random_integer.c: Refreshing state... [id=3]

Import successful!

The resources that were imported are shown above. These resources are now in
your Terraform state and will henceforth be managed by Terraform.
```

- **構成は生成されない**。計画のプレビューもない（実行した瞬間に状態へ書く）。
- ローカルで実行されるため、HCP Terraform のワークスペースの変数にはアクセスできない。
- すべてのリソース種別が取り込めるわけではない（プロバイダーが import に対応している必要がある）。
- 公式は、コマンドを 1 つだけの取り込み向け、`import` ブロックを複数・計画で確認したいとき向け、と位置づける。

### 1.4 取り込みの手順（要約）

1. 取り込む対象の **ID の書式**をプロバイダーのドキュメントで調べる。
2. `resource` ブロックを書く（または `-generate-config-out` で生成）。
3. `import` ブロックを書き、`terraform plan` で確認 → `apply`（コマンドなら `terraform import ADDR ID`）。
4. `terraform plan` が **No changes** になるまで、構成を現実に合わせる。
5. 状態と構成をコミットする（状態はリモートに）。

---

## 2. CLI で状態を調べ、変える（7b）

### 2.1 見る

| コマンド | 内容 |
| --- | --- |
| `terraform state list` | 管理しているリソースのアドレスの一覧 |
| `terraform state show ADDR` | 1 つのリソースの属性（機密は `(sensitive value)` と伏せる） |
| `terraform show` | 状態全体を人が読める形で。`terraform show tfplan` は保存した計画を読む。`-json` で機械可読 |
| `terraform state pull` | 状態の JSON を標準出力へ出す |
| `terraform output` / `output NAME` / `output -json` / `output -raw NAME` | 出力値（名前を指定したときと `-json`・`-raw` は機密も平文で出す。4 章） |
| `terraform graph` | 依存グラフ（DOT 形式） |

実行：

```text
$ terraform state list
random_integer.renamed

$ terraform state show random_integer.renamed
# random_integer.renamed:
resource "random_integer" "renamed" {
    id     = "3"
    max    = 10
    min    = 1
    result = 3
}
```

- `terraform state show -json` と `workspace list -json` は、1.17.3 で使え、1.12.2 では使えない（実行：1.12.2 は `flag provided but not defined: -json`、1.17.3 は JSON を返した）。どの版から使えるかは確認していない。
- `terraform show -json`（1.12.2 でも可）は `{"format_version":"1.0","terraform_version":"1.12.2","values":{...}}` の形で出す。

### 2.2 状態を変える前に

- **状態を手で編集しない**。必ず専用の手段で。
- 状態を書き換えるコマンドは、**実行のたびに自動でバックアップ**を作る（実行：`state mv`・`state rm` の後に `terraform.tfstate.<数字>.backup` が増えた）。
- それでも、変更の前に **状態のバックアップを取る**。

### 2.3 アドレスを変える：`moved` ブロックと `terraform state mv`

リソースの名前を変えると、何もしなければ **破棄と作成**になる。**状態のアドレスを動かす**必要がある。

`terraform state mv` を実行しただけで構成を直さないと、構成にあるアドレスと状態のアドレスが食い違い、**旧アドレスの作成と新アドレスの破棄**になる（実行）：

```text
$ terraform state mv random_integer.c random_integer.c2
Move "random_integer.c" to "random_integer.c2"
Successfully moved 1 object(s).

$ terraform plan
  # random_integer.c will be created
  # random_integer.c2 will be destroyed
  # (because random_integer.c2 is not in configuration)
Plan: 1 to add, 0 to change, 1 to destroy.
```

**`moved` ブロック**は、構成の中で「旧アドレス → 新アドレス」を宣言する（実行）。

```hcl
resource "random_integer" "renamed" {
  min = 1
  max = 10
}

moved {
  from = random_integer.c2
  to   = random_integer.renamed
}
```

```text
  # random_integer.c2 has moved to random_integer.renamed
    resource "random_integer" "renamed" {
        id     = "3"
        # (3 unchanged attributes hidden)
    }
Plan: 0 to add, 0 to change, 0 to destroy.
```

| | `moved` ブロック | `terraform state mv` |
| --- | --- | --- |
| 記録 | 構成に残る（レビューできる） | その 1 つの状態だけを書き換える |
| 計画での確認 | できる | 実行の瞬間に書き換わる |
| 向く場面 | リファクタリングの標準（名前の変更・`count` から `for_each` へ・モジュールへの移動） | 1 つの状態だけの緊急の修正 |

- `moved` は **残しておく**（消すと、旧アドレスを使う利用者の計画が破棄になる）。
- `moved` で、データソースとリソースの入れ替えはできない。リソース種別の変更は、プロバイダーが対応している場合だけ。

### 2.4 管理から外す：`removed` ブロックと `terraform state rm`

**現実のオブジェクトを残したまま**、Terraform の管理から外す。

```hcl
removed {
  from = random_integer.g

  lifecycle {
    destroy = false          # 現実のオブジェクトを破棄しない
  }
}
```

```text
  # random_integer.g will no longer be managed by Terraform, but will not be destroyed
  # (destroy = false is set in the configuration)
 . resource "random_integer" "g" {
        id     = "4"
        # (3 unchanged attributes hidden)
    }

│ Warning: Some objects will no longer be managed by Terraform
│
│ If you apply this plan, Terraform will discard its tracking information for
│ the following objects, but it will not delete them:
│  - random_integer.g
```

- `removed` ブロックの `from` は旧アドレス。**リソースのブロックを消し、代わりに `removed` を書く**。`destroy = false` を付けないと、現実のオブジェクトも破棄される（既定）。
- `terraform state rm ADDR` は同じことをコマンドで行う（実行：`Removed random_integer.n` → `Successfully removed 1 resource instance(s).`）。**現実のオブジェクトは消えない**。構成にブロックが残っていると、次の計画で作成になる（`import` ブロックが残っていれば取り込みになる）。
- 〔補足〕`removed` ブロックが使えるようになった版と、リソースの `lifecycle` の `destroy = false`（変更履歴の要約では 1.16）は、確認していない。カードにしない。

### 2.5 作り直す：`-replace` と `taint`

- **`terraform apply -replace=ADDR`** で、そのリソースを作り直す。計画に出るので、実行前に影響を確認できる（実行：`will be replaced, as requested`）。
- `terraform taint ADDR` は、状態に「作り直し」の印を付けるコマンド。**公式が非推奨**とし、`-replace` を勧める（他の人が、あなたが確認する前に計画を実行しうるため）。`terraform untaint` で印を外す。
- `create_before_destroy` を付けたリソースの作り直しは、計画の記号が `+/-`（3 章）。

### 2.6 `-target`（例外）

特定のリソースと依存先だけを対象にする（3 章）。**エラーからの復旧や、Terraform が勧めたとき**に限る。日常的に使うと構成全体の整合が崩れ、ドリフトが隠れる（実行：計画に `Resource targeting is in effect` の警告が出る）。

---

## 3. 詳細ログ（7c）

挙動の原因が分からない、プロバイダーのエラーが不可解、バグの報告資料が要る、というときに使う。

| 環境変数 | 内容 |
| --- | --- |
| `TF_LOG` | ログの水準。`TRACE`（最も詳細）・`DEBUG`・`INFO`・`WARN`・`ERROR`。値を設定するとログが有効になる。`JSON` で JSON 形式（TRACE 以上。安定したインターフェースではない） |
| `TF_LOG_PATH` | ログを **ファイルに追記**する。これだけではログは書かれず（空のファイルができるだけ。実行で確認）、`TF_LOG` も要る |
| `TF_LOG_CORE` | Terraform 本体のログだけ（水準は `TF_LOG` と同じ） |
| `TF_LOG_PROVIDER` | プロバイダーのログだけ |

標準では **stderr** に出る。

実行：水準による量の違い（`plan` 1 回分）。

```text
$ TF_LOG=INFO terraform plan
2026-12-10T22:50:35.604Z [INFO]  Terraform version: 1.12.2
2026-12-10T22:50:35.604Z [INFO]  Go runtime version: go1.24.2
2026-12-10T22:50:35.604Z [INFO]  CLI args: []string{"/bin/terraform", "plan"}
...
```

| 設定 | 行数 |
| --- | --- |
| `TF_LOG=DEBUG`（ファイルへ） | 85 行 |
| `TF_LOG=TRACE`（ファイルへ） | 1205 行 |
| `TF_LOG_PROVIDER=DEBUG`（ファイルへ） | 38 行 |

- `INFO` はバージョンや引数など、`DEBUG` はプラグインの起動など、`TRACE` は内部のやりとりまでを含む。
- **正しくない水準を指定すると、`TRACE` として動く**（実行：`TF_LOG=VERBOSE` で `[WARN] Invalid log level: "VERBOSE". Defaulting to level: TRACE. Valid levels are: [TRACE DEBUG INFO WARN ERROR OFF]`）。
- **ログに秘密が混じることがある**。実行：`-var token=LEAKCHECK123` で `plan` を実行して `TRACE` のログを取ると、**コマンドライン引数の行に値がそのまま**入っていた。ログを共有する前に内容を確認し、秘密は引数ではなく環境変数やファイルで渡す。
- 使い終わったら環境変数を外す（`unset TF_LOG`）。ログファイルは大きくなる。

---

## 4. 判断の型

| 状況 | 考え方 |
| --- | --- |
| 既存のリソースを Terraform で管理したい | `import` ブロック＋ `plan -generate-config-out`。1 つだけなら `terraform import` でもよい |
| 取り込んだら | `plan` が **No changes** になるまで構成を直す |
| リソース名を変えたい | `moved` ブロック（`state mv` だけで済ませない） |
| 管理から外したい（現実は残す） | `removed` ブロック（`destroy = false`）または `state rm` |
| 1 つだけ壊れた | `apply -replace=ADDR` |
| 状態の中身を見たい | `state list`／`state show`／`show`。直接ファイルを編集しない |
| 原因不明のエラー | `TF_LOG=DEBUG`（または `TRACE`）を `TF_LOG_PATH` つきで。本体・プロバイダーを分けるなら `TF_LOG_CORE`／`TF_LOG_PROVIDER` |

## 5. 落としやすい点

- **import は状態に記録するだけ**。構成は自分で書く（ブロックなら生成の下書きが作れる）。
- **`terraform import` は先に `resource` ブロックが必要で、計画のプレビューがない**。
- **`import` の ID の書式はリソースごとに違う**。
- **生成された設定は下書き**で、実験的な機能。
- **`state mv` だけでは足りない**。構成のアドレスも合わせないと、破棄と作成になる。`moved` ブロックを使う。
- **`moved` ブロックを消さない**。
- **`removed` ブロックは `destroy = false` を付けないと、現実も破棄する**。
- **`state rm` は現実を消さない**。構成が残っていれば、次の計画で作成になる。
- **`taint` は非推奨**。`-replace` を使う。
- **`-target` は例外用**。
- **`TF_LOG_PATH` だけではログは出ない**。`TF_LOG` が必要。
- **ログには秘密が混じりうる**（`-var` の値が引数として出る）。

---

## 6. 事実 → 根拠（URL・実行）

| 事実 | 根拠 |
| --- | --- |
| import の概要。`import` ブロックは `resource` ブロックと対応が必要で、`-generate-config-out` で設定を生成できる | https://developer.hashicorp.com/terraform/language/import |
| `terraform import` は 1 つずつ・先に `resource` ブロックが必要・設定は生成されない・ローカル実行・すべてのリソースが対応するとは限らない・`import` ブロックは複数・計画で確認できる | https://developer.hashicorp.com/terraform/cli/import |
| `moved` ブロックによる名前の変更・`count`/`for_each` の変更・モジュールの移動、`moved` は残す推奨（消すと破壊的） | https://developer.hashicorp.com/terraform/language/modules/develop/refactoring |
| 状態を手で変えることの危険とバックアップ | https://developer.hashicorp.com/terraform/cli/state |
| `terraform taint` は非推奨。`apply -replace` を使う理由 | https://developer.hashicorp.com/terraform/cli/commands/taint |
| `TF_LOG` の水準・`TF_LOG_PATH`・`TF_LOG_CORE`・`TF_LOG_PROVIDER`・`JSON` | https://developer.hashicorp.com/terraform/internals/debugging |
| `-replace`・`-target` の説明 | https://developer.hashicorp.com/terraform/cli/commands/plan |
| `import` ブロックの実行・設定の生成（出力と警告）・コマンドのエラーと成功・`state mv` で破棄と作成になる・`moved`・`removed`・`state rm`・自動バックアップ・`-target` の警告 | 実行（Terraform 1.12.2、`random` 3.9.1） |
| `TF_LOG` の各水準の行数・不正な水準は `TRACE`・`TF_LOG_PROVIDER`・`JSON`・ログにコマンドライン引数の秘密が入る | 実行（同上） |
| `state show -json`・`workspace list -json` は 1.17.3 で使え、1.12.2 では使えない | 実行（Terraform 1.17.3／1.12.2） |
