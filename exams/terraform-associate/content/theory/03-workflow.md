---
title: Terraform の基本ワークフロー（init・validate・plan・apply・destroy・fmt）
order: 3
field: Terraform の基本ワークフロー
desc: init・validate・plan・apply・destroy・fmt の役割と主なオプション・計画の読み方・保存した計画・終了コード
---

# Terraform の基本ワークフロー（init・validate・plan・apply・destroy・fmt）

Exam Content List 004 の目標 3（項目 3a〜3g）に対応する章。対象版は Terraform 1.12。実行は 1.12.2（差があれば 1.17.3 を併記）。

## この章を終えると

- Write → init → plan → apply → destroy の順と、各コマンドが **何を変え、何を変えないか**を言える。
- `init`・`validate`・`plan`・`apply`・`destroy`・`fmt` の役割と代表的なオプションを使い分けられる。
- 計画（plan）の記号（`+` `-` `~` `-/+` `<=`）と、`must be replaced` / `forces replacement` を読める。
- 保存した計画（`-out`）の使い方と、古くなった計画（stale）の扱いを説明できる。

| 試験の項目（言い換え） | 節 |
| --- | --- |
| 3a ワークフローを説明する | 1 |
| 3b 作業ディレクトリを初期化する | 2 |
| 3c 構成を検証する | 3 |
| 3d 実行計画を作って確認する | 4 |
| 3e 変更を適用する | 5 |
| 3f 管理下のインフラを破棄する | 6 |
| 3g 書式とスタイルを整える | 7 |

---

## 1. ワークフロー全体（3a）

```text
Write ──→ init ──→ (validate) ──→ plan ──→ apply ──→ ... ──→ destroy
 構成を書く  初期化    検証          計画を見る   適用         不要になったら破棄
```

| 段階 | コマンド | 何をするか | 状態・現実を変えるか |
| --- | --- | --- | --- |
| 書く | （エディタ） | `.tf` に望む状態を書く | いいえ |
| 初期化 | `terraform init` | プロバイダー・モジュールを入れ、バックエンドを準備する | 状態は変えない（`.terraform/` とロックファイルを作る） |
| 整形 | `terraform fmt` | 書式をそろえる | ファイルを書き換える（インフラは変えない） |
| 検証 | `terraform validate` | 構成の文法・内部の整合を調べる | いいえ |
| 計画 | `terraform plan` | 現実・状態・構成を比べ、変更案を出す | **いいえ**（読み取りだけ） |
| 適用 | `terraform apply` | 計画を実行する | **はい**（現実と状態を変える） |
| 破棄 | `terraform destroy` | 管理下のものをすべて消す | **はい** |

`plan` → `apply` を続けて実行すると、`apply` は内部で計画を作り直して承認を求める。**計画を保存して `apply` に渡す**こともできる（4 節）。

どのコマンドも、**いま選んでいるワークスペース**の状態に対して働く（6 章）。

---

## 2. `terraform init`（3b）

作業ディレクトリを使える状態にする。**他のコマンドの前に 1 回**、構成やバックエンドを変えたらもう一度実行する。

| 仕事 | 内容 |
| --- | --- |
| バックエンドの初期化 | `backend` ブロックの設定を読み、状態の置き場所を準備する。無ければローカル（6 章） |
| モジュールの取得 | `module` ブロックの `source` からコードを `.terraform/modules/` に取得する（5 章） |
| プロバイダーの取得 | 制約に合う版をダウンロードし、`.terraform/providers/` に置く。ロックファイルを作る・更新する（2 章） |

`init` は **何度実行してもよい**（冪等）。出力例（実行・モジュールを使う構成）：

```text
$ terraform init
Initializing the backend...
Initializing modules...
- web in modules/pet
- worker in modules/pet
Initializing provider plugins...
- Reusing previous version of hashicorp/random from the dependency lock file
- Using hashicorp/random v3.9.1 from the shared cache directory
...
Terraform has been successfully initialized!
```

| オプション | 効果 |
| --- | --- |
| `-upgrade` | プロバイダーとモジュールを、制約に合う最新へ選び直す（ロックファイルも更新） |
| `-backend=false` | バックエンドの初期化を飛ばす（`validate` だけしたい CI など） |
| `-input=false` | 入力を求めない（自動化向け） |
| `-migrate-state` | バックエンドを変えたとき、状態を新しい置き場所へ移す（6 章） |
| `-reconfigure` | バックエンドの設定を、移行せずに設定し直す（6 章） |
| `-backend-config=...` | バックエンドの一部の設定を実行時に渡す（部分構成・6 章） |

**`init` を忘れる**と、他のコマンドは「プロバイダーが入っていない」と止まる（実行）：

```text
$ terraform validate
╷
│ Error: Missing required provider
│
│ This configuration requires provider
│ registry.terraform.io/hashicorp/random, but that provider isn't available.
│ You may be able to install it automatically by running:
│   terraform init
╵
```

新しい `module` ブロックを足した後も `init` が要る（`Module not installed`。実行で確認）。

---

## 3. `terraform validate`（3c）

構成を **ネットワークにも状態にもつながず**に検査する。

| 見つけられる | 見つけられない |
| --- | --- |
| 文法の誤り・存在しない引数・未宣言のリソースや変数への参照・型の不一致・モジュールの必須入力の不足 | 実際の API の都合（名前の重複・権限・値の範囲など）。それは `plan` / `apply` で初めて分かる |

実行例：`random_pet.q` を参照しているが、宣言したのは `random_pet.p`（`init` 後）。

```text
$ terraform validate
╷
│ Error: Reference to undeclared resource
│
│   on main.tf line 13, in output "x":
│   13:   value = random_pet.q.id
│
│ A managed resource "random_pet" "q" has not been declared in the root
│ module.
╵
```

成功時：

```text
$ terraform validate
Success! The configuration is valid.
```

- **`init` の後**に実行する（プロバイダーのスキーマが要るため）。`init -backend=false` でもよい。
- `-json` で機械可読な出力が出る（`"valid": true`・`error_count`・`diagnostics`）。終了コードは、問題なしで 0、誤りで 1。
- **`validate` が通っても `plan` で失敗することはある**。たとえば、プロバイダーが `sensitive` と印を付けた属性（`random_password.result` など）を使った出力を `sensitive = true` なしで定義すると、`validate` は通り、`plan` が失敗する（実行・4 章。`sensitive = true` の入力変数を使った出力なら `validate` でも失敗する）。`for_each` の集合に「適用後に分かる値」を使った場合も、`plan` で初めて失敗する（実行・4 章）。

---

## 4. `terraform plan`（3d）

`plan` は、変更案を作って見せる。**何も変えない**。次の 3 つをする：

1. 状態に載っている現実のオブジェクトの **現在の姿を読み取る**（リフレッシュ）。
2. **構成と状態を比べ**、差を見つける。
3. 現実を構成に合わせるための **操作の一覧**を出す。

実行例（`random_pet` と `local_file` の作成）の抜粋：

```text
$ terraform plan -out=tfplan

Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  + create

Terraform will perform the following actions:

  # random_pet.name will be created
  + resource "random_pet" "name" {
      + id        = (known after apply)
      + keepers   = {
          + "greeting" = "hello"
        }
      + length    = 2
      + separator = "-"
    }

Plan: 2 to add, 0 to change, 0 to destroy.

Changes to Outputs:
  + pet = (known after apply)

Saved the plan to: tfplan

To perform exactly these actions, run the following command to apply:
    terraform apply "tfplan"
```

### 記号と用語

| 記号・語 | 意味 |
| --- | --- |
| `+` | 作成 |
| `-` | 削除 |
| `~` | その場で更新（in-place） |
| `-/+` | **作り直し**（削除してから作成。`create_before_destroy` なら作成が先で `+/-`） |
| `<=` | データソースの読み取り（`read during apply` なら適用時に読む） |
| `(known after apply)` | 適用するまで値が決まらない |
| `# forces replacement` | この属性の変更が作り直しを強いる |
| `must be replaced` / `will be replaced, as requested` | 作り直し／`-replace` で要求された作り直し |
| `will be destroyed ... (because ... is not in configuration)` | 構成から消えたので破棄される |
| `Plan: N to add, N to change, N to destroy.` | 件数の要約（`import` があれば `N to import` も） |

「変更なし」のとき：

```text
No changes. Your infrastructure matches the configuration.
```

### 3 つのモード（排他）

| モード | 指定 | 目的 |
| --- | --- | --- |
| 通常 | （なし） | 構成に合わせる |
| 破棄 | `-destroy` | すべて消す計画を出す（`terraform destroy` と同じ内容） |
| リフレッシュのみ | `-refresh-only` | **インフラは変えず**、外部で起きた変更を状態に取り込む（ドリフト対応・6 章） |

### 主なオプション

| オプション | 効果 | 注意 |
| --- | --- | --- |
| `-out=FILE` | 計画をファイルに保存する | **ファイルには機密値が平文で入る**。秘密として扱う |
| `-var 'NAME=VALUE'` / `-var-file=FILE` | 変数の値を渡す | `-var` は **その実行だけ**有効。次の実行に引き継がれない（実行で確認：`-var greeting=hi` で適用した後、`-var` なしで `plan` すると `hello` に戻す計画が出た） |
| `-refresh=false` | リフレッシュを飛ばす | 速いが、外部の変更を見逃す。`-refresh-only` とは併用不可 |
| `-replace=ADDR` | 指定したリソースを作り直す | 壊れたものを作り直すとき。`-destroy` とは併用不可 |
| `-target=ADDR` | 指定したリソースと依存先だけを対象にする | **例外用**（下記） |
| `-detailed-exitcode` | 0＝差分なし、1＝エラー、2＝差分あり | CI で差分検知に使う（実行で確認） |
| `-lock=false` / `-lock-timeout=DUR` | ロックを使わない／取れるまで待つ | 6 章 |
| `-input=false` | 入力を求めない | 値の足りない変数があるとエラーになる |
| `-parallelism=N` | 同時に処理する数（既定 10） | |

`-target` を使うと、必ず警告が出る（実行）：

```text
│ Warning: Resource targeting is in effect
│
│ You are creating a plan with the -target option, which means that the
│ result of this plan may not represent all of the changes requested by the
│ current configuration.
│
│ The -target option is not for routine use, and is provided only for
│ exceptional situations such as recovering from errors or mistakes, or when
│ Terraform specifically suggests to use it as part of an error message.
╵
```

日常の運用で `-target` に頼ると、構成と現実のずれ（ドリフト）が隠れる。**エラーからの復旧や、Terraform 自身が勧めたときだけ**使う。

### 保存した計画

```text
$ terraform plan -out=tfplan
$ terraform show tfplan         # 計画を読み直す（-json も可）
$ terraform apply tfplan        # 承認の確認なしで、保存した内容どおりに実行する
```

保存した計画を `apply` に渡すと、**計画後に状態が変わっていれば失敗する**（実行）：

```text
$ terraform apply p1
╷
│ Error: Saved plan is stale
│
│ The given plan file can no longer be applied because the state was changed
│ by another operation after the plan was created.
╵
```

「計画の確認を人が行い、その内容だけを自動で適用する」運用（承認ゲート）に向く。`-out` なしで実行した `plan` の最後には、「`-out` を使っていないので、この後の `apply` で同じ操作になる保証はない」という注意が出る。

---

## 5. `terraform apply`（3e）

計画を **実行**する。引数なしなら、その場で計画を作って表示し、承認を求める（実行）：

```text
$ terraform apply
...
Plan: 1 to add, 2 to change, 1 to destroy.

Do you want to perform these actions?
  Terraform will perform the actions described above.
  Only 'yes' will be accepted to approve.

  Enter a value:
```

**`yes` だけ**が承認になる（それ以外は «Apply cancelled.»）。

| 形 | 動き |
| --- | --- |
| `terraform apply` | 計画を作り、承認を求め、実行 |
| `terraform apply -auto-approve` | 承認の確認なしで実行（自動化向け。直前に計画を見る手順がなければ危険） |
| `terraform apply tfplan` | 保存した計画を実行（承認を求めない。計画の承認は別の工程で済んでいる前提） |
| `terraform apply -replace=ADDR` | そのリソースを作り直す |
| `terraform apply -refresh-only` | 状態だけを現実に合わせる（インフラは変えない） |
| `terraform apply -target=ADDR` | 指定したものだけ（例外用） |

適用の出力（実行）：

```text
random_pet.name: Creating...
random_pet.name: Creation complete after 0s [id=inspired-raptor]
local_file.note: Creating...
local_file.note: Creation complete after 0s [id=1c25e6c334ac350935edeb4fad2f89f3b4d0c003]

Apply complete! Resources: 2 added, 0 changed, 0 destroyed.

Outputs:

pet = "inspired-raptor"
```

- **依存のあるものは順番に、ないものは並列に**処理する。上の例は `local_file` が `random_pet` の出力を使うので、`random_pet` が先。
- 失敗したら、**そこまでに成功した分は状態に記録される**。直して `apply` し直すと、残りだけが処理される（実行：書き込めないパスの `local_file` を `random_pet` に依存させると、`random_pet` は作られて状態に残り、`local_file` は `Create local file error` で失敗した）。

```text
random_pet.ok: Creation complete after 0s [id=fresh-haddock]
local_file.bad: Creating...
╷
│ Error: Create local file error
...
│ +Original Error: mkdir /proc/nope: no such file or directory
╵
$ terraform state list
random_pet.ok
```

- 適用で使った状態は書き込まれる。`terraform.tfstate`（またはバックエンド）が更新される。
- `-replace` と、昔の `terraform taint` の違い：`-replace` は **計画に出る**ので確認でき、状態に印を残さない。`taint` は非推奨（7 章）。

---

## 6. `terraform destroy`（3f）

**現在のワークスペースの状態が管理するものを、すべて**破棄する。`terraform apply -destroy` と同じ（`plan -destroy` で内容を先に見られる）。

```text
$ terraform plan -destroy
...
Changes to Outputs:
  - pet = "adapting-muskox" -> null

$ terraform destroy -auto-approve
...
  # random_pet.name will be destroyed
  - resource "random_pet" "name" {
      - id        = "adapting-muskox" -> null
...
local_file.note: Destroying... [id=815b3ec46a49314989c6b4d3fb5bb247712c85e1]
local_file.note: Destruction complete after 0s
random_pet.name: Destroying... [id=adapting-muskox]
random_pet.name: Destruction complete after 0s

Destroy complete! Resources: 2 destroyed.
```

- 依存のあるものは **逆順**（使っている側が先）に消える。
- **`prevent_destroy = true`** のリソースがあると、破棄の計画が **エラーで止まる**（実行・4 章）。
- 一部だけ消したいなら、構成からそのブロックを消して `apply`（通常の変更）。`-target` は例外用。
- 状態から外すだけで現実のオブジェクトは残したいときは、`destroy` ではなく `removed` ブロックまたは `terraform state rm`（7 章）。

---

## 7. `terraform fmt`（3g）

構成ファイルを **標準の書式**に整える。**ファイルを書き換える**（インフラは変えない）。

| オプション | 効果 |
| --- | --- |
| （なし） | カレントディレクトリの `.tf` / `.tfvars` を書き換え、変えたファイル名を表示 |
| `-recursive` | サブディレクトリも対象にする |
| `-check` | 書き換えず、整っていなければ **終了コード 3**（整っていれば 0）。CI 向け |
| `-diff` | 差分を表示する |
| `-` | 標準入力を整形して標準出力へ |

実行例（崩れた書式に `-check -diff`）：

```text
$ terraform fmt -check -diff
main.tf
--- old/main.tf
+++ new/main.tf
@@ -1,12 +1,12 @@
 terraform {
-required_providers {
+  required_providers {
     random = { source = "hashicorp/random" }
   }
 }
 
-resource "random_pet"   "p" {
-length=2
-    separator    ="_"
+resource "random_pet" "p" {
+  length    = 2
+  separator = "_"
 }
```

実行して確かめた終了コード：崩れた書式に `fmt -check` で **3**、整った後は **0**。

`fmt` が整えるのは、**インデントを 2 スペースにする・連続する引数の `=` をそろえる**などの書式。**命名規則やファイルの分け方までは強制しない**（スタイルガイドの一部だけを適用する）。

### スタイル規約（公式のスタイルガイドの要点）

| 項目 | 規約 |
| --- | --- |
| インデント | 入れ子 1 段につき 2 スペース |
| 引数の並び | ブロックの先頭に引数、その下に入れ子ブロック。`count` / `for_each` などのメタ引数は先頭、`lifecycle` のようなメタ引数のブロックは最後 |
| 名前 | 小文字と下線の短い名詞。**リソース名に種別を入れない**（アドレスに種別が入っているため） |
| ファイルの分け方 | `main.tf`（リソース）・`providers.tf`・`terraform.tf`（`terraform` ブロック）・`variables.tf`・`outputs.tf`・`locals.tf`・`backend.tf` など |
| 変数・出力 | すべてに `type` と `description` を付ける。任意の変数には既定値、機密には `sensitive` |

コミットの前に `terraform fmt`（必要なら Git のプリコミットフック）を実行するのが推奨。

---

## 8. 判断の型

| 状況 | 考え方 |
| --- | --- |
| 新しく clone したら | `terraform init`。ロックファイルがあれば同じ版が入る |
| 構成を書き換えた | `fmt` → `validate` → `plan` → 差分を読む → `apply` |
| 承認を人が行い、実行は自動で | `plan -out` を保存し、確認後に `apply tfplan` |
| 計画は古くなっていないか | 保存した計画は、状態が変わると stale で失敗する。作り直す |
| 特定のリソースだけ壊れた | `apply -replace=ADDR`（`-target` ではなく） |
| 現実が手で変えられた | `plan` で差を見る。取り込むだけなら `-refresh-only`（6 章） |
| CI で差分検知 | `plan -detailed-exitcode`（2 なら差分）。書式は `fmt -check`（3 なら未整形） |
| 全部片付けたい | `destroy`（先に `plan -destroy` で確認） |

## 9. 落としやすい点

- **`plan` は読み取りだけだが、プロバイダーは現実の API を呼ぶ**（リフレッシュのため）。ネットワークとアクセス権が要る。
- **`-var` は 1 回だけ**。次の実行に残らない。値を固定するなら `terraform.tfvars` や `*.auto.tfvars`（4 章）。
- **`-out` の計画ファイルには機密値が平文で入る**。
- **`apply tfplan` は承認を求めない**。`-auto-approve` の指定も要らない。
- **`apply -auto-approve` で、見ていない計画を実行しない**。
- **`validate` が通っても `plan` で失敗する**ことがある（`validate` は API の都合やアプリケーション時にしか分からない値を見ない）。
- **`fmt -check` の終了コードは 3**（整っていなければ）。**`plan -detailed-exitcode` の差分ありは 2**。
- **`-target` は日常の道具ではない**。ドリフトを隠し、構成全体の整合を崩す。
- **`terraform destroy` は「現在のワークスペース」の分だけ**消す。ワークスペースを間違えない。

---

## 10. 事実 → 根拠（URL・実行）

| 事実 | 根拠 |
| --- | --- |
| plan・apply・destroy の役割。plan は変更せず、保存できる。apply は確認を求め、保存した計画も実行できる。destroy は現在のワークスペースの分を消す | https://developer.hashicorp.com/terraform/cli/run |
| plan の 3 つのモードと主なオプション（`-refresh=false`・`-replace`・`-target`・`-var`・`-var-file`・`-out`・`-detailed-exitcode`・`-lock`・`-parallelism`）。計画ファイルに機密値が平文で入る。記号 `+` `-` `~` `-/+` | https://developer.hashicorp.com/terraform/cli/commands/plan |
| スタイル規約（2 スペース・`=` のそろえ・命名・ファイルの分け方）と、`fmt` は一部だけを適用すること・`-recursive` | https://developer.hashicorp.com/terraform/language/style |
| `init` がロックファイルを作る・更新する、`-upgrade` | https://developer.hashicorp.com/terraform/language/files/dependency-lock |
| `validate` は構成だけを見て、リモートの状態やプロバイダーの API には触れない（`terraform validate -help` の説明） | 実行（Terraform 1.12.2） |
| `validate` のエラー（未宣言の参照・プロバイダー未導入・モジュール未導入）と成功メッセージ、`-json` | 実行（同上） |
| `fmt -check -diff` の出力、終了コード（未整形 3・整形済み 0）、`validate -json` の形 | 実行（同上） |
| `plan` の出力（`+`・`-/+`・`forces replacement`・`must be replaced`・`known after apply`・`Plan: N to add`）、`-out` の保存メッセージ、`-detailed-exitcode`（0・1・2）、`-target` の警告、stale な計画のエラー、承認プロンプト | 実行（同上） |
| `-var` が次の実行に残らず、既定値に戻る計画が出る | 実行（同上。`-var greeting=hi` で適用 → `-var` なしの `plan` で `keepers` の変更による作り直しが出た） |
| 途中で失敗した `apply` は、成功した分を状態に残す。`create_before_destroy` の作り直しは `+/-` と表示される。`fmt -` は標準入力を整形する | 実行（同上） |
| `terraform taint` は非推奨で、`apply -replace` を使う（計画で確認できるため） | https://developer.hashicorp.com/terraform/cli/commands/taint |
| `prevent_destroy` で `destroy` がエラーになる | 実行（同上）・ https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle |
