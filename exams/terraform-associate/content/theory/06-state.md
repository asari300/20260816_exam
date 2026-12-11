---
title: 状態（state）の管理（ローカルバックエンド・ロック・リモートバックエンド・ドリフト）
order: 6
field: 状態（state）の管理
desc: ローカルバックエンド・状態のロック・backend ブロックとリモート状態・バックエンドの変更と移行・ワークスペース・terraform_remote_state・ドリフトと refresh-only
---

# 状態（state）の管理（ローカルバックエンド・ロック・リモートバックエンド・ドリフト）

Exam Content List 004 の目標 6（項目 6a〜6d）に対応する章。対象版は Terraform 1.12。実行は 1.12.2（差があれば 1.17.3 を併記）。HCP Terraform 側の状態は 8 章。

## この章を終えると

- ローカルバックエンドの既定の置き場所・ファイル・ロックを説明できる。
- 状態のロックが何を防ぎ、どう振る舞い、どう解除するか（`-lock-timeout`・`-lock=false`・`force-unlock`）を言える。
- `backend` ブロックで状態をリモートに置き、設定を変えたときの `init`（`-migrate-state` と `-reconfigure`）を使い分けられる。
- ワークスペース（CLI）と `terraform_remote_state` の使い方と注意点を言える。
- ドリフトとは何かを説明し、`plan` と `plan -refresh-only` / `apply -refresh-only` で扱える。

| 試験の項目（言い換え） | 節 |
| --- | --- |
| 6a ローカルバックエンドを説明する | 1 |
| 6b 状態のロックを説明する | 2 |
| 6c `backend` ブロックでリモート状態を設定する | 3 |
| 6d リソースのドリフトと状態を管理する | 4・5 |

---

## 1. ローカルバックエンド（6a）

**バックエンド**は、状態をどこに保存し、操作をどこで実行するかを決める仕組み。何も書かなければ **`local`** が使われる。

| 項目 | 内容 |
| --- | --- |
| 保存先 | 作業ディレクトリ（root モジュール）の **`terraform.tfstate`**（JSON） |
| `path`（任意） | 状態ファイルの場所を変える |
| `workspace_dir`（任意） | 既定でないワークスペースの状態の置き場所 |
| バックアップ | 書き込みのたびに直前の版が **`<状態ファイル名>.backup`** に残る |
| ロック | **OS の仕組み**でファイルをロックする（対応している） |
| ワークスペース | 対応。既定のワークスペースは `path`、そのほかは別ディレクトリ |

```hcl
terraform {
  backend "local" {
    path = "state/dev.tfstate"
  }
}
```

実行：`path = "state/dev.tfstate"` で適用した後の作業ディレクトリ。

```text
w/ex9/
├── main.tf
├── out/cfg.txt
└── state/
    ├── dev.tfstate
    └── dev.tfstate.backup
```

- **ローカルの状態は 1 台のマシンのファイル**。チームで共有できず、紛失すると管理できなくなる。**秘密が平文で入る**（2 章）ので、Git に入れない。
- 個人の学習や小さな構成にはそのまま使える。チームや本番ではリモートバックエンドにする（3 節）。
- 古い `-state`・`-state-out`・`-backup` のコマンドラインオプションでも場所を上書きできるが、新しい構成では使わない。

### ワークスペース（CLI）

1 つの構成で、**状態を分けて**複数の環境を持つ仕組み。インフラの設定を変えず、状態だけが別になる。

```text
$ terraform workspace show
default
$ terraform workspace new stg
Created and switched to workspace "stg"!

You're now on a new, empty workspace. Workspaces isolate their state,
so if you run "terraform plan" Terraform will not see any existing state
for this configuration.
$ terraform workspace list
  default
* stg
```

- ローカルバックエンドでは、既定でないワークスペースの状態が **`terraform.tfstate.d/<名前>/terraform.tfstate`** に置かれる（実行）。選択中の名前は `.terraform/environment` に記録される。
- 構成の中では `terraform.workspace` で名前を参照できる（ファイル名や数を環境ごとに変えるのに使える）。
- **空でないワークスペースは削除できない**（実行：`Workspace "stg" is currently tracking the following resource instances … Deleting this workspace would cause Terraform to lose track of any associated remote objects`）。先に `destroy` するか、`-force` で状態を捨てる。**選択中のワークスペースも削除できない**。
- **ワークスペースは強い分離ではない**。同じ構成・同じ認証情報・同じバックエンドで動くので、環境を厳密に分けたい（権限やアカウントを分ける）なら、**別のディレクトリ／別の構成**にするほうがよい。〔補足〕この使い分けの公式の見解は、今回は確認していない。カードにしない。
- HCP Terraform の「ワークスペース」は CLI のワークスペースとは別物（8 章）。

---

## 2. 状態のロック（6b）

**ロック**は、複数の実行が同時に **状態を書き換えて壊す**ことを防ぐ。状態を書き込む操作（`apply`・`destroy`・`plan`（既定ではロックを取る）・`state` 系の書き込みなど）の間、バックエンドが状態をロックする。

実行（ローカルバックエンド）：`apply` が動いている間に、同じ状態へ別の `plan` を流した。

```text
$ terraform plan
╷
│ Error: Error acquiring the state lock
│
│ Error message: resource temporarily unavailable
│ Lock Info:
│   ID:        941c14dc-82b3-7aeb-d97e-522191e2bca0
│   Path:      state/dev.tfstate
│   Operation: OperationTypeApply
│   Who:       root@6dc2c9a542c9
│   Version:   1.12.2
│   Created:   2026-12-10 22:47:50.197431186 +0000 UTC
│   Info:
│
│ Terraform acquires a state lock to protect the state from being written
│ by multiple users at the same time. Please resolve the issue above and try
│ again. For most commands, you can disable locking with the "-lock=false"
│ flag, but this is not recommended.
╵
```

| オプション／コマンド | 内容 |
| --- | --- |
| `-lock-timeout=3s` | ロックが取れるまで **待つ**（実行：`Acquiring state lock. This may take a few moments...` と出て、時間内に取れなければ同じエラー） |
| `-lock=false` | ロックを **使わない**。読み取りだけの `plan` なら動く（実行）が、**書き込みを伴う操作では非推奨**（壊れる可能性） |
| `terraform force-unlock <ID>` | ロックが残ったとき（実行が異常終了した等）に、**ロック ID を指定して解除**する。他の人が使っていないことを確認してから |

- ロックは **バックエンドが対応しているときだけ**働く。バックエンドの種類によって、ロックの仕組みと有無が違う。
- **ローカルバックエンドは OS のファイルロック**。実行中のプロセスのロックを `force-unlock` で外すことはできない（実行：`Failed to unlock state: LocalState not locked`）。
- **S3 バックエンド**：`use_lockfile = true` で、バケット内に `<状態のキー>.tflock` のロックオブジェクトを作ってロックする（S3 のネイティブなロック）。**DynamoDB によるロック（`dynamodb_table`）は非推奨**で、将来のマイナー版で削除予定と公式が明記する。移行のため両方を同時に設定できる。〔補足〕`use_lockfile` が導入された Terraform の版は、読んだ公式ページに記載がなく、確認していない。カードにしない。
- **HCP Terraform**：ワークスペースが実行中はロックされ、後続の実行は待つ（8 章）。
- ロックの目的は **同時書き込みの防止**。状態の内容の暗号化や、アクセス制御ではない。

---

## 3. `backend` ブロックとリモート状態（6c）

リモートバックエンドは、状態を **共有できる場所**（クラウドのストレージ、Terraform の SaaS、データベースなど）に置く。利点：共有・ロック・暗号化・バージョン管理・アクセス制御。

```hcl
terraform {
  backend "s3" {
    bucket = "..."
    key    = "path/to/terraform.tfstate"
    ...
  }
}
```

（上は書式の例で、実際のクラウドは使っていない。バックエンドの引数はバックエンドの種類ごとに違う。）

### 書き方の規則

- **`terraform` ブロックの中に、バックエンドの種類をラベルにした `backend` ブロック**を 1 つだけ書く。
- **`backend` ブロックには変数・ローカル値・データソースの値を使えない**（`init` の時点では評価できないため）。実行：

```text
$ terraform init
Initializing the backend...
╷
│ Error: Variables not allowed
│
│   on main.tf line 7, in terraform:
│    7:     path = var.p
│
│ Variables may not be used here.
╵
```

- **`cloud` ブロック**（HCP Terraform）を使うときは `backend` ブロックを書かない（8 章）。
- 組み込みのバックエンドの種類（公式の一覧）：`local`・`remote`・`azurerm`・`consul`・`cos`・`gcs`・`http`・`kubernetes`・`oci`・`oss`・`pg`・`s3`。**プラグインで追加することはできない**。

### 部分構成（partial configuration）

接続先などの **一部を書かず**、`init` のときに渡せる。秘密を構成に書かない・環境ごとに差し替える、という用途。

| 渡し方 | 例 |
| --- | --- |
| キーと値 | `terraform init -backend-config="path=part.tfstate"` |
| ファイル | `terraform init -backend-config=PATH`（慣習の名前は `*.バックエンド名.tfbackend`） |
| 対話 | 足りない必須の値を尋ねられる（`-input=false` なら出ない） |

```hcl
terraform {
  backend "local" {}      # 種類だけは必ず書く
}
```

```text
$ terraform init -backend-config=path=part.tfstate
```

- 複数の指定は **後のものが前を上書き**してマージされる。
- **マージ結果は `.terraform/` に平文で保存される**（実行：`.terraform/terraform.tfstate` に `"path": "part.tfstate"` など）。`.terraform/` はコミットしない。
- 認証情報は、コマンドラインに書くとシェルの履歴に残るので、**環境変数**で渡すのが公式の推奨。

### バックエンドの変更と移行

`backend` ブロックを変えると、`terraform init` をやり直す必要がある。しないと `plan` などが止まる（実行）：

```text
$ terraform plan
╷
│ Error: Backend initialization required: please run "terraform init"
│
│ Reason: Backend configuration block has changed
```

| 操作 | 意味 | 実行で確認 |
| --- | --- | --- |
| `terraform init -migrate-state` | **既存の状態を新しいバックエンドへ移す**（対話で確認。`-force-copy` で確認を省く） | 古い置き場所の状態が新しい `path` にコピーされた。古いファイルは残る |
| `terraform init -reconfigure` | **移行せず**、新しい設定に切り替えるだけ | 新しい置き場所に状態が無く、`state list` が `No state file was found!` になる |

どちらも指定せずに `init` すると、移行するか尋ねられる。**移行の前に状態のバックアップを取る**。バックエンドの `backend` ブロックを消した場合は、ローカル（既定）への移行を尋ねられる。

### リモートに置くときの注意

- **保存時の暗号化**はバックエンドごとに違う。S3 は `encrypt` を有効にしたときだけ暗号化される。GCS は顧客が用意する鍵・管理する鍵に対応。HCP Terraform は保存時と通信の暗号化をする。
- **バージョニング**：S3 では、バケットのバージョニングを有効にすることが強く推奨される（誤った削除や破損から復旧できる）。
- **アクセス制限と監査**：状態を読める人は、秘密も読める。
- **状態を Git に入れない**。

### `terraform_remote_state`

別の構成の **状態のうち、root モジュールの出力値だけ**を読むデータソース。

```hcl
data "terraform_remote_state" "base" {
  backend = "local"
  config = {
    path = "${path.module}/../state/main.tfstate"
  }
}

output "base_pet" {
  value = data.terraform_remote_state.base.outputs.pet
}
```

実行：

```text
$ terraform apply -auto-approve
...
base_pet = "meet-grackle"
$ terraform state show data.terraform_remote_state.base
# data.terraform_remote_state.base:
data "terraform_remote_state" "base" {
    backend = "local"
    config  = {
        path = "./../state/main.tfstate"
    }
    outputs = {
        pet = "meet-grackle"
    }
}
```

- 読めるのは **出力値**（`outputs.<名前>`）だけ。リソースの属性は、出力に出したものだけ。
- **相手の状態全体を読めるアクセス権が要る**。つまり、必要な 1 つの出力のために、状態に含まれるすべての秘密へのアクセスを渡すことになる。公式のチュートリアルも「状態全体へのアクセスが要る」と注意する。可能なら、**プロバイダー固有のデータソースで必要な値だけを読む**、または出力を別の経路（パラメータストアなど）で共有する。
- HCP Terraform では、`terraform_remote_state` の代わりに `tfe_outputs` データソース（広いアクセスが要らない）が公式に推奨される（8 章）。
- `terraform_remote_state` はビルトインの `terraform` プロバイダーのデータソース（ダウンロード不要）。

---

## 4. ドリフトと `refresh-only`（6d）

**ドリフト**は、**Terraform の外で現実が変えられ**、状態や構成とずれること（コンソールでの手作業、他のツール、障害対応など）。

`plan` は、まず状態の各リソースを **現実と照らして更新（リフレッシュ）**し、ずれがあれば表示する。実行：`local_file` が書いたファイルの内容を手で書き換えた。

```text
$ terraform plan -refresh-only
random_pet.p: Refreshing state... [id=meet-grackle]
random_password.db: Refreshing state... [id=none]
local_file.cfg: Refreshing state... [id=e1d35a6f7182bfbac1c45f6bfdc12419e06e8d59]

Note: Objects have changed outside of Terraform

Terraform detected the following changes made outside of Terraform since the
last "terraform apply" which may have affected this plan:

  # local_file.cfg has been deleted
  - resource "local_file" "cfg" {
      - content              = <<-EOT
            v1
        EOT -> null
      ...
    }

This is a refresh-only plan, so Terraform will not take any actions to undo
these. If you were expecting these changes then you can apply this plan to
record the updated values in the Terraform state without changing any remote
objects.
```

（`local` プロバイダーは、内容の変わったファイルを「消えた」と見なした。）

| モード | コマンド | 状態 | 現実 |
| --- | --- | --- | --- |
| 通常 | `plan` / `apply` | 更新 | **構成に合わせて変える** |
| リフレッシュのみ | `plan -refresh-only` / `apply -refresh-only` | **現実に合わせて更新**（outputs も） | **変えない** |
| リフレッシュなし | `plan -refresh=false` | 現実を読まない | 構成との差だけ |

`apply -refresh-only` を実行すると、状態がずれを受け入れる（実行）。

```text
$ terraform apply -refresh-only -auto-approve
...
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
$ terraform state list
random_password.db
random_pet.p
```

`local_file.cfg` が状態から消えた。続けて通常の `apply` をすると、構成に従って作り直される。

### ドリフトにどう対処するか

| 状況 | 対応 |
| --- | --- |
| 手作業の変更が **間違い** | 通常の `plan` / `apply` で構成に戻す |
| 手作業の変更が **正しい**（現実を残したい） | 構成を現実に合わせて直す。状態だけ更新するなら `apply -refresh-only` |
| どちらか分からない | `plan` と `plan -refresh-only` で差を見て判断。変更履歴をもとに |
| 防ぎたい | 手作業の変更を禁じる運用、権限の制限、HCP Terraform のドリフト検出（8 章） |

- `-refresh-only` は、**ずれを取り込むだけ**で、構成と現実の差（構成の変更）を直さない。
- `-refresh=false` は速いが、外部の変更を見逃す。大規模な構成で例外的に使う。
- `apply -replace=ADDR` は、壊れた個別のリソースを作り直すための手段（3 章）。

---

## 5. 状態の操作と保護（6d）

状態を **直接編集しない**。変更は次の手段で行う（詳細は 7 章）。

| やりたいこと | 手段 |
| --- | --- |
| 一覧・詳細を見る | `terraform state list` / `terraform state show ADDR` / `terraform show` |
| 状態そのものを取り出す | `terraform state pull`（JSON を標準出力へ） |
| アドレスを変える | `moved` ブロック（推奨）／`terraform state mv` |
| 状態から外す（現実は残す） | `removed` ブロック（`destroy = false`）／`terraform state rm` |
| 既存のものを取り込む | `import` ブロック／`terraform import` |

保護の要点：

- **状態は秘密として扱う**：リモートに置き、暗号化・アクセス制御・監査・バージョニング。
- **ロック**を有効に。
- **バックアップ**：`.backup`（ローカル）、バージョニング（S3 など）。
- **状態を Git に入れない**（`*.tfstate`・`*.tfstate.*`・`.terraform/`）。

---

## 6. 判断の型

| 状況 | 考え方 |
| --- | --- |
| 個人の学習・小さな検証 | ローカルバックエンド |
| チーム・本番 | リモートバックエンド（ロック・暗号化・バージョニング） |
| 実行が異常終了してロックが残った | 他に実行中の人がいないか確認してから `force-unlock <ID>` |
| 実行が待たされる | `-lock-timeout`。`-lock=false` は書き込みで避ける |
| バックエンドの設定を変えた | `terraform init -migrate-state`（移す）／`-reconfigure`（移さず切り替える） |
| 環境を複数持ちたい | 同じ構成なら CLI ワークスペース。権限やアカウントを分けるなら別の構成 |
| 別の構成の値を使いたい | `terraform_remote_state`（出力値のみ。状態全体のアクセスが要る点に注意）か、必要な値だけを別の経路で |
| 現実が手で変えられた | `plan` で差を見る。受け入れるなら `apply -refresh-only`、戻すなら通常の `apply` |
| 状態に秘密が入る | リモート＋暗号化＋アクセス制限。入れない設計は ephemeral／書き込み専用の引数（4 章） |

## 7. 落としやすい点

- **`terraform.tfstate` に秘密が平文で入る**。`sensitive` でも同じ。ローカルの状態は Git に入れない。
- **`backend` ブロックに変数は使えない**。環境ごとの違いは `-backend-config`（部分構成）で。
- **`-migrate-state` は移す、`-reconfigure` は移さない**。取り違えると、新しい置き場所が空になる。
- **`-lock=false` は書き込みに使わない**。
- **ローカルバックエンドの `force-unlock` は効かない**（OS のファイルロック）。
- **DynamoDB ロックは非推奨**。S3 では `use_lockfile`。
- **`terraform_remote_state` は状態全体のアクセスを要し、読めるのは出力だけ**。
- **ワークスペースは環境の強い分離ではない**。HCP Terraform のワークスペースは別物。
- **空でない／選択中のワークスペースは削除できない**。
- **`-refresh-only` は現実を変えない**。
- **ドリフトは `plan` で見つかるが、勝手に直らない**。

---

## 8. 事実 → 根拠（URL・実行）

| 事実 | 根拠 |
| --- | --- |
| ローカルバックエンド（`path`・`workspace_dir`・OS のロック・ワークスペース・既定は `terraform.tfstate`・古い `-state` などは非推奨） | https://developer.hashicorp.com/terraform/language/backend/local |
| `backend` ブロック（1 つだけ・変数を参照できない・部分構成・`-backend-config`・`.terraform` に平文で保存・移行・既定は local・`cloud` ブロックのときは書かない・組み込みの種類） | https://developer.hashicorp.com/terraform/language/backend |
| S3：`use_lockfile`（`.tflock`）・DynamoDB は非推奨・`encrypt`・バージョニングの強い推奨 | https://developer.hashicorp.com/terraform/language/backend/s3 |
| 状態のセキュリティ（平文・ローカルは Git に入れない・保存時の暗号化・アクセス制限と監査・バックエンドごとに違う） | https://developer.hashicorp.com/terraform/language/state/sensitive-data |
| 状態が必要な理由（同期にリモートとロック） | https://developer.hashicorp.com/terraform/language/state/purpose |
| plan の 3 モード（通常・destroy・refresh-only）、`-refresh=false`、`-replace` | https://developer.hashicorp.com/terraform/cli/commands/plan |
| `terraform_remote_state` は状態全体へのアクセスが要る・`tfe_outputs` の推奨 | https://developer.hashicorp.com/terraform/tutorials/secrets/secrets-vault ・ https://developer.hashicorp.com/terraform/cloud-docs/workspaces/settings/run-triggers |
| ローカルの状態ファイル・バックアップ・ワークスペースの置き場所（`terraform.tfstate.d`）・`.terraform/environment`・ワークスペースの削除の制約 | 実行（Terraform 1.12.2・ローカルバックエンド） |
| ロックの衝突（`Error acquiring the state lock` と Lock Info）・`-lock-timeout`・`-lock=false`・`force-unlock` が `LocalState not locked` | 実行（同上。1 つのコンテナーの中で `apply` を動かしながら別の `plan` を実行） |
| `backend` に変数を書くエラー・部分構成（`.terraform/terraform.tfstate` に平文）・バックエンドの変更後のエラー・`-migrate-state`・`-reconfigure` の違い | 実行（同上） |
| `terraform_remote_state` が出力だけを返す・ドリフト（`plan -refresh-only`・`apply -refresh-only`） | 実行（同上） |
