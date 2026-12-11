---
title: モジュール（source・変数のスコープ・呼び出し・バージョン）
order: 5
field: モジュール
desc: モジュールとは・root と child・source の種類（ローカル・レジストリ・Git など）・入力と出力とスコープ・count/for_each・providers の受け渡し・バージョン制約・標準構成
---

# モジュール（source・変数のスコープ・呼び出し・バージョン）

Exam Content List 004 の目標 5（項目 5a〜5d）に対応する章。対象版は Terraform 1.12。実行は 1.12.2（差があれば 1.17.3 を併記）。

## この章を終えると

- モジュールが何で、なぜ使うかを説明できる。root モジュールと child モジュールを区別できる。
- `source` の種類（ローカル・レジストリ・Git など）の書き方と、`version` が使えるものを言える。
- 入力変数・出力値で値をやりとりし、**モジュールの内側は外から直接見えない**（スコープ）ことを説明できる。
- `module` ブロックに `count`・`for_each`・`providers`・`depends_on` を使い、`module.NAME.OUTPUT` で出力を参照できる。
- モジュールの版を制約で管理し、`init` / `init -upgrade` / `get` の役割を言える。

| 試験の項目（言い換え） | 節 |
| --- | --- |
| 5a モジュールの取得元（source）を説明する | 2 |
| 5b モジュール内の変数のスコープを説明する | 3 |
| 5c 構成の中でモジュールを使う | 1・4 |
| 5d モジュールの版を管理する | 5 |

---

## 1. モジュールとは

**モジュール**は、まとめて管理するリソースの **ひとまとまり**。`.tf` ファイルを置いたディレクトリ 1 つが 1 つのモジュール。

| 用語 | 意味 |
| --- | --- |
| **root モジュール** | `terraform plan` / `apply` を実行するディレクトリの構成。入口 |
| **child モジュール** | root（または他のモジュール）が `module` ブロックで呼び出すモジュール。入れ子にもできる |
| **レジストリ／VCS／ローカルのモジュール** | 取得元の違い（2 節） |

使う理由：**繰り返しの削減**（同じ構成を環境ごとに複製しない）、**標準化**（組織の決まった作り方を共有）、**抽象化**（細部を隠し、入力と出力だけを見せる）。

推奨される構成（標準モジュール構成）：

```text
my-module/
├── main.tf          # 主なリソース
├── variables.tf     # 入力変数
├── outputs.tf       # 出力値
├── README.md        # 説明（レジストリが使う）
├── modules/         # 入れ子のモジュール
└── examples/        # 使用例
```

- 入力変数と出力には **description** を付ける（ドキュメント生成に使われる）。
- 入れ子のモジュールは `modules/` に置く。呼び出しは `./modules/...` の **相対パス**（同じパッケージの一部と分かる）。
- 入れ子のモジュール同士を呼び合わせず、呼び出す側が組み合わせる設計を勧める。
- `examples/` の中の `module` ブロックは、外部の人が書く形（レジストリや Git のアドレス）で書く。

---

## 2. モジュールの取得元 `source`（5a）

`module` ブロックの **`source`** が取得元を決める。`terraform init`（または `terraform get`）が、そのコードを `.terraform/modules/` に取得する。

| 取得元 | `source` の書き方 | `version` |
| --- | --- | --- |
| **ローカルのパス** | `./modules/pet`・`../shared`（**`./` か `../` で始める**） | 使えない |
| **Terraform Registry（公開）** | `<名前空間>/<名前>/<プロバイダー>`　例 `hashicorp/consul/aws` | **使える** |
| **プライベートレジストリ** | `<ホスト名>/<名前空間>/<名前>/<プロバイダー>`　例 `app.terraform.io/example_corp/vpc/aws` | **使える** |
| **Git**（GitHub・Bitbucket・汎用） | `git::https://example.com/vpc.git`・`?ref=v1.2.0` でブランチ・タグ・コミット | 使えない（**`?ref=` で固定**） |
| その他（HTTP の URL、S3、GCS、Mercurial） | 〔補足〕書式の詳細は未確認。カードにしない | 〔補足〕未確認 |

- **`version` が使えるのはレジストリのモジュールだけ**。ローカルのパスは呼び出し元と同じ版なので不要で、**付けるとエラー**になる（実行）：

```text
$ terraform validate
╷
│ Error: Invalid registry module source address
│
│   on bad.tf line 2, in module "v":
│    2:   source  = "./modules/pet"
│
│ Failed to parse module registry address: can't use local directory
│ "./modules/pet" as a module registry address.
│
│ Terraform assumed that you intended a module registry source address
│ because you also set the argument "version", which applies only to registry
│ modules.
╵
```

- **ローカルのパスは `./` か `../` で始める**。`source = "modules/pet"` と書くと、リモートのパッケージと解釈されて失敗する（実行）：

```text
│ Error: Invalid module source address
│
│   on bad.tf line 2, in module "np":
│    2:   source = "modules/pet"
│
│ Terraform failed to determine your intended installation method for remote
│ module package "modules/pet".
│
│ If you intended this as a path relative to the current module, use
│ "./modules/pet" instead.
```

- **Git の取得元で版を固定するには `?ref=`**（タグ名など）。付けないと既定ブランチの先頭になる。
- `//` でリポジトリ内の **サブディレクトリ**を指せる（`git::https://example.com/repo.git//modules/vpc?ref=v1.0.0`）。〔補足〕この書式の詳細は公式の `source` リファレンスにあるが、今回は実行していない。カードにしない。
- 公開レジストリへ公開する条件：公開の GitHub リポジトリ、名前が `terraform-<プロバイダー>-<名前>`、標準構成、セマンティックバージョンの Git タグ（`v` の接頭辞は任意）。

### `source` は固定の値

- 1.12 では `source` と `version` に **変数や式を使えない**（リテラルのみ）。
- 1.17.3 では、**`const = true` を付けた入力変数**とローカル値を使える（変更履歴では 1.15 の機能として挙がる）。実行（1.17.3 / 1.12.2）：

```hcl
variable "dir" {
  const   = true
  type    = string
  default = "m"
}

module "m" {
  source = "./modules/${var.dir}"
}
```

`const` を付けないと 1.17.3 でも `Unknown module source … Only literal values and const variables can be evaluated during init` になり、1.12.2 は `const` 自体を認識しない（`Unsupported argument`）。

---

## 3. モジュールの入力・出力とスコープ（5b）

モジュールは **箱**。外から中へは **入力変数**、中から外へは **出力値**だけが通る。

```text
 呼び出し側                         モジュール（modules/pet）
 ┌───────────────────┐            ┌──────────────────────────┐
 │ module "web" {    │   prefix   │ variable "prefix" {...}  │
 │   prefix = "web"  │ ─────────→ │ resource "random_pet" ...│
 │ }                 │            │                          │
 │ module.web.name   │ ←───────── │ output "name" {...}      │
 └───────────────────┘   name     └──────────────────────────┘
```

モジュール `modules/pet`：

```hcl
variable "prefix" {
  type        = string
  description = "名前の前に付ける文字列"
}

variable "words" {
  type    = number
  default = 2
}

resource "random_pet" "this" {
  length = var.words
  prefix = var.prefix
}

output "name" {
  value       = random_pet.this.id
  description = "生成した名前"
}
```

呼び出し側：

```hcl
module "web" {
  source = "./modules/pet"
  prefix = "web"
}

output "web_name" {
  value = module.web.name
}
```

スコープの規則（実行で確認）：

| 規則 | 結果 |
| --- | --- |
| モジュールの **変数は呼び出し側が渡す**。親の変数やローカル値は、渡さなければ見えない | モジュール内の `var.x` は、その引数で渡された値だけ |
| 既定値のない変数を渡し忘れる | `Missing required argument … The argument "prefix" is required` |
| 宣言していない変数を渡す | `Unsupported argument … An argument named "colour" is not expected here` |
| モジュール内のリソースを外から直接参照する（`module.web.random_pet.this.id`） | `Unsupported attribute … module.web is a object … does not have an attribute named "random_pet"` |
| 外から見えるのは **`output`** だけ。`module.<名前>.<出力名>` で参照 | |

```text
│ Error: Unsupported attribute
│
│   on bad.tf line 2, in output "inside":
│    2:   value = module.web.random_pet.this.id
│     ├────────────────
│     │ module.web is a object
│
│ This object does not have an attribute named "random_pet".
```

- 出力が **`sensitive`** のとき、それを受けた側も機密として扱われる（4 章）。
- モジュールの中の **リソースのアドレス**は `module.<名前>.<種別>.<名前>`。状態にもそう記録される（4 節）。

---

## 4. 構成の中でモジュールを使う（5c）

### 4.1 呼び出しの引数

| 引数 | 内容 |
| --- | --- |
| `source`（必須） | 取得元（2 節） |
| `version` | レジストリのモジュールの版の制約（5 節） |
| `count` / `for_each` | モジュールを複数回呼ぶ。**併用不可**。リソースの `count`/`for_each` と同じ規則 |
| `providers` | 子に渡すプロバイダー設定の対応づけ |
| `depends_on` | モジュール全体の依存（使いすぎない。計画が保守的になる） |
| その他の引数 | モジュールの **入力変数**の値 |

### 4.2 実行例

```hcl
module "web" {
  source = "./modules/pet"
  prefix = "web"
}

module "worker" {
  source   = "./modules/pet"
  for_each = toset(["a", "b"])
  prefix   = "worker-${each.key}"
  words    = 3
}

output "worker_names" {
  value = { for k, m in module.worker : k => m.name }
}
```

`terraform init`（実行）。モジュールの取得が `init` の出力に出る。

```text
$ terraform init
Initializing the backend...
Initializing modules...
- web in modules/pet
- worker in modules/pet
Initializing provider plugins...
- Reusing previous version of hashicorp/random from the dependency lock file
...
```

`terraform apply` の後（実行）：

```text
$ terraform state list
module.web.random_pet.this
module.worker["a"].random_pet.this
module.worker["b"].random_pet.this

Outputs:

web_name = "web-exciting-herring"
worker_names = {
  "a" = "worker-a-strongly-advanced-boa"
  "b" = "worker-b-adversely-obliging-parrot"
}
```

`for_each` で呼んだ `module.worker` は、`module.worker["a"]` のようにキーで参照し、`{ for k, m in module.worker : ... }` でまとめて扱える。

`.terraform/modules/modules.json` に、取得したモジュールの一覧が記録される（実行）。

```json
{"Modules":[{"Key":"","Source":"","Dir":"."},{"Key":"web","Source":"./modules/pet","Dir":"modules/pet"},{"Key":"worker","Source":"./modules/pet","Dir":"modules/pet"}]}
```

### 4.3 プロバイダーとモジュール

- プロバイダーの **設定（`provider` ブロック）は root に書き**、子モジュールには書かない（強く非推奨）。root の既定の設定は **自動で**子に渡る。
- **別名（`alias`）の設定**を渡すときは、親が `providers = { random.second = random.second }` の形で対応づけ、子が `required_providers` の **`configuration_aliases`** で受け口を宣言する。
- 子モジュールにも `required_providers` で版の制約を書く（最小の版だけ。上限は root が持つ。2 章）。`terraform providers` に、各モジュールの要求が木で出る（2 章）。

### 4.4 変更後の `init`

| したこと | 必要な操作 |
| --- | --- |
| `module` ブロックを足した／`source` や `version` を変えた | `terraform init`（または `terraform get`）。しないと `Module not installed` で止まる |
| 取得済みの最新版へ上げたい | `terraform init -upgrade`（モジュールも制約の範囲で最新になる）。`terraform get -update` でもよい |

（実行）`module "missing"` を足して `init` なしで `validate` すると `Module not installed … Run "terraform init" to install all modules required by this configuration.` と止まる。

### 4.5 モジュール名の変更とリファクタリング

モジュール呼び出しの名前を変えると、リソースのアドレスも変わり、**何もしなければ破棄と作成**になる。**`moved` ブロック**で、旧アドレスから新アドレスへの移動を宣言する（7 章）。`moved` は残しておく（消すと、旧アドレスを使う利用者に破壊的な変更になる）。

---

## 5. モジュールの版の管理（5d）

| 取得元 | 版の固定のしかた |
| --- | --- |
| レジストリ | **`version` に制約**を書く（`"~> 3.0"`・`">= 3.1, < 4.0"`・`"3.2.1"`） |
| Git | **`?ref=タグ`** で固定（`version` は使えない） |
| ローカル | 呼び出し元と同じ版（別管理にならない） |

```hcl
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"
}
```

（上の `source` は書式の例で、この教材では実行していない。）

- 制約の書き方はプロバイダーと同じ（演算子は 2 章。`~>` は最後の桁だけが動く）。レジストリのモジュールは **セマンティックバージョニング**に従う。
- **ロックファイルが固定するのはプロバイダーだけ。モジュールはロックされない**。制約を満たす最新が選ばれる。**再現性が要るなら、完全一致の版（`"3.2.1"`）か、Git のタグ／コミットで固定**する。
- 版を変えたら `terraform init`（上げるときは `-upgrade`）。
- 公式は、バージョンの制約を付けることを強く勧める（意図しない破壊的変更を避けるため）。

---

## 6. 判断の型

| 状況 | 考え方 |
| --- | --- |
| 同じ構成を複数の環境で | モジュールにして、環境ごとの違いは入力変数で渡す |
| 社内で共有したい | プライベートレジストリ（8 章）または Git（タグ固定） |
| 版を勝手に変えたくない | レジストリなら完全一致の版。Git なら `?ref=` にタグかコミット |
| 子の中のリソースの値を使いたい | 子に `output` を足して `module.名前.出力` で参照 |
| 子に別名のプロバイダー設定を使わせたい | `providers`（親）と `configuration_aliases`（子） |
| モジュール名を変えたい | `moved` ブロック |
| モジュールを入れたり `source` を変えたりした | `terraform init` |

## 7. 落としやすい点

- **`version` が効くのはレジストリのモジュールだけ**。ローカルパスや Git に付けるとエラー（または無効）。Git は `?ref=`。
- **モジュールは `.terraform.lock.hcl` でロックされない**。プロバイダーだけがロックされる。
- **ローカルパスは `./` か `../` で始める**（それ以外はレジストリのアドレスとして解釈される）。
- **モジュールの中は外から直接見えない**。見せたいものは `output` にする。
- **`source` は 1.12 ではリテラルのみ**。変数を使うには 1.17 の `const` 変数（試験の対象版では使えない）。
- **子モジュールに `provider` ブロックを書かない**。設定は root に置く。
- **`count` と `for_each` は併用できない**。モジュールでも同じ。
- **モジュール全体への `depends_on`** は、計画を保守的にして不要な作り直しを招きやすい。
- **新しい `module` ブロックを足したら `init`**。

---

## 8. 事実 → 根拠（URL・実行）

| 事実 | 根拠 |
| --- | --- |
| モジュールとは・root と child・取得元の種類・レジストリ・プライベートレジストリ | https://developer.hashicorp.com/terraform/language/modules |
| `module` ブロックの引数（`source`・`version`（レジストリのみ）・`count`・`for_each`・`providers`・`depends_on`）、`module.NAME.OUTPUT`、`source` はリテラル（現行版は const 変数も可）、`source`/`version` を変えたら `init` | https://developer.hashicorp.com/terraform/language/block/module |
| `source` の種類と書式（ローカル・レジストリ・Git の `git::` と `?ref=`・`version` が使えるのはレジストリ・`init` が `.terraform` に取得・`-upgrade`） | https://developer.hashicorp.com/terraform/language/modules/sources |
| レジストリのアドレス（`<名前空間>/<名前>/<プロバイダー>`、プライベートは先頭にホスト名）と `version` の指定、セマンティックバージョニング | https://developer.hashicorp.com/terraform/registry/modules/use |
| 公開レジストリへの公開条件（公開 GitHub・`terraform-<PROVIDER>-<NAME>`・標準構成・semver のタグ） | https://developer.hashicorp.com/terraform/registry/modules/publish |
| 標準モジュール構成（`main.tf`・`variables.tf`・`outputs.tf`・README・`modules/`・`examples/`・相対パスで呼ぶ） | https://developer.hashicorp.com/terraform/language/modules/develop/structure |
| モジュールはロックされない（制約を満たす最新が選ばれる。固定するなら完全一致） | https://developer.hashicorp.com/terraform/language/files/dependency-lock |
| `moved` ブロックによるモジュール名の変更・残す推奨 | https://developer.hashicorp.com/terraform/language/modules/develop/refactoring |
| プロバイダーの渡し方（`providers`・`configuration_aliases`・子に `provider` を書かない） | https://developer.hashicorp.com/terraform/language/providers/configuration |
| `version` をローカルパスに付けるエラー、`./` を付けない `source` のエラー、必須引数の不足、宣言していない引数、外からの直接参照のエラー、`Module not installed`、`init` の出力、`state list` のアドレス、`modules.json` | 実行（Terraform 1.12.2） |
| `source` に const 変数を使えるのは 1.17.3、1.12.2 では不可 | 実行（Terraform 1.17.3／1.12.2） |
