---
title: Terraform の基礎（プロバイダー・バージョン・複数プロバイダー・状態）
order: 2
field: Terraform の基礎（プロバイダーと状態）
desc: プロバイダーの宣言・バージョン制約・ロックファイル・provider ブロックと alias・複数プロバイダーの構成・状態（state）の役割と中身
---

# Terraform の基礎（プロバイダー・バージョン・複数プロバイダー・状態）

Exam Content List 004 の目標 2（項目 2a〜2d）に対応する章。対象版は Terraform 1.12。実行は 1.12.2 と 1.17.3（0 章の環境）。

## この章を終えると

- `required_providers` でプロバイダーの取得元と版の範囲を宣言し、`terraform init` で入れ、`.terraform.lock.hcl` で固定される仕組みを説明できる。
- バージョン制約の演算子（`=`・`!=`・`>`・`>=`・`<`・`<=`・`~>`）の意味を即答できる。
- `provider` ブロック・`alias`・`provider` 引数で、同じプロバイダーを複数の設定で使い分けられる。
- 状態（state）が何を記録し、なぜ必要で、何に注意すべきか（秘密が平文で入る）を説明できる。

| 試験の項目（言い換え） | 節 |
| --- | --- |
| 2a プロバイダーを入れ、版を管理する | 1・2 |
| 2b Terraform がプロバイダーをどう使うか | 3 |
| 2c 複数のプロバイダーで構成を書く | 4 |
| 2d Terraform が状態をどう使い管理するか | 5 |

---

## 1. プロバイダーの宣言と取得（2a）

**プロバイダー**は、Terraform 本体とサービス（クラウド・SaaS・ローカルのファイル操作など）をつなぐプラグイン。Terraform 本体にはクラウドの知識がなく、`resource` ブロックの種類（`random_pet`・`local_file` など）はプロバイダーが定義する。

```hcl
terraform {
  required_version = ">= 1.12.0"

  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}
```

| 項目 | 内容 |
| --- | --- |
| `required_providers` | `terraform` ブロックの中に書く。左辺は **ローカル名**（この構成の中の呼び名） |
| `source` | `[ホスト名/]名前空間/型`。`hashicorp/random` の省略形は `registry.terraform.io/hashicorp/random`（ホスト名を省くと公開レジストリ） |
| `version` | 版の制約（次の節）。省略もできるが、公式は指定を強く勧める |
| `required_version` | **Terraform 本体**の版の制約（プロバイダーとは別） |

`source` を書かずローカル名だけを使うと、Terraform は `hashicorp` 名前空間のプロバイダーだと見なす（旧版との互換のための挙動）。他の事業者のプロバイダーは必ず `source` を書く。新しい構成では全部に `source` を書くのが無難。

### バージョン制約の演算子

| 書き方 | 意味 | 例 |
| --- | --- | --- |
| `= 1.2.3`（または `1.2.3`） | その版だけ | 1.2.3 |
| `!= 1.2.3` | その版を除く | |
| `> 1.2.3` / `>= 1.2.3` | より新しい／以上 | |
| `< 1.2.3` / `<= 1.2.3` | より古い／以下 | |
| `~> 1.2` | **最も右の桁だけ**が上がってよい | 1.2 以上 2.0 未満（1.3・1.10 は可、2.0 は不可） |
| `~> 1.2.3` | 同上 | 1.2.3 以上 1.3.0 未満（1.2.4・1.2.10 は可、1.3.0 は不可） |
| `>= 1.2.0, < 2.0.0` | カンマで連結すると **すべて満たす** | |

`~>` は「悲観的制約演算子」。指定の **最後の桁だけ**が動く、と覚える。`~> 3.6`（2 桁）は **マイナー版**が動き、`~> 3.6.0`（3 桁）は **パッチ版**だけが動く。プレリリース版（`1.2.0-beta` など）は `>` `>=` `<` `<=` `~>` では選ばれず、`=` で完全に指定したときだけ選べる。

制約は 3 か所に書ける：`required_version`（Terraform 本体）、`required_providers`（プロバイダー）、`module` ブロックの `version`（レジストリのモジュール）。ルートと子の各モジュールが書いた制約は **すべて満たす版**が選ばれ、満たせなければ `plan` などの前に止まる。

公式の指針：**どのモジュールも「動作を確かめた最小の版」は書く**。上限は、`apply` を実行する **ルートモジュール**だけが書き、再利用されるモジュールには書かない（上限があると、使う側が新しい版を選べなくなる）。

### 本体の版が合わないとき（実行）

```hcl
terraform {
  required_version = "~> 1.99"
}
```

```text
$ terraform validate
╷
│ Error: Unsupported Terraform Core version
│
│   on v.tf line 2, in terraform:
│    2:   required_version = "~> 1.99"
│
│ This configuration does not support Terraform version 1.12.2. To proceed,
│ either choose another supported Terraform version or update this version
│ constraint. Version constraints are normally set for good reason, so
│ updating the constraint may lead to other errors or unexpected behavior.
╵
```

## 2. `terraform init` とロックファイル（2a）

`terraform init` は作業ディレクトリを初期化し、**プロバイダーをダウンロード**する（バックエンドの準備とモジュールの取得も、同じ `init` で行う）。初回の実行（実行・1.12.2）：

```text
$ terraform init
Initializing the backend...
Initializing provider plugins...
- Finding hashicorp/local versions matching "~> 2.5"...
- Finding hashicorp/random versions matching "~> 3.6"...
- Installing hashicorp/local v2.9.1...
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has created a lock file .terraform.lock.hcl to record the provider
selections it made above. Include this file in your version control repository
so that Terraform can guarantee to make the same selections by default when
you run "terraform init" in the future.

Terraform has been successfully initialized!
```

`~> 3.6` に当てはまる最新の 3.9.1 が選ばれた。プロバイダーは作業ディレクトリの `.terraform/providers/` に置かれる（`.terraform/` はコミットしない）。

### `.terraform.lock.hcl`

`init` が作る **依存ロックファイル**。**プロバイダーだけ**の依存を固定する（モジュールは対象外。後述）。

```hcl
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.9.1"
  constraints = "~> 3.6"
  hashes = [
    "h1:g40qr7yDmIpaur4SsK5BcOda3HSo1RJ6zHVMqN4EJ+0=",
    "zh:05f4734c1f0be840b711b3eff259ebc5fca436784c728955b1678078466f48d7",
    "zh:0b91bf19371d012434eba1deeb6aab77158def9b39601dcbd94450b3974a2a26",
    ...
  ]
}
```

| 項目 | 意味 |
| --- | --- |
| `version` | 選ばれた**ちょうどの版** |
| `constraints` | そのとき使われた制約（参考情報。`init -upgrade` などでロックを書き直すときに更新される。制約だけを変えて `init` しても、ロックされた版が新しい制約に合う限り書き換わらない。1.12.2 で実行して確認） |
| `hashes` | その版のパッケージのチェックサム。`zh:` は公式レジストリの zip の SHA256（旧形式）、`h1:` はパッケージの中身のハッシュ（現在の形式）。改ざんや取り違えの検出に使う |

動き方：

- ロックファイルに記録がある限り、`init` は **同じ版を再利用**する（制約の範囲内に新しい版が出ても動かない）。出力は `Reusing previous version of hashicorp/random from the dependency lock file`（1.17 では `Reusing version 3.9.1 of hashicorp/random ...` と表記が変わった。内容は同じ）。
- 新しい版へ上げたいときは **`terraform init -upgrade`**。制約を満たす最新へ選び直し、ロックファイルを更新する（実行）。

```text
$ terraform init -upgrade
- Finding hashicorp/random versions matching "~> 3.6"...
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has made some changes to the provider dependency selections recorded
in the .terraform.lock.hcl file. Review those changes and commit them to your
version control system if they represent changes you intended to make.
```

- **ロックファイルは Git にコミットする**。チームや CI で同じ版が使われ、版の変更もレビューできる。
- ロックされた版が新しい制約に合わないと `init` は失敗する（実行。`= 3.6.3` に制約を変えた）。

```text
$ terraform init
- Reusing previous version of hashicorp/random from the dependency lock file
╷
│ Error: Failed to query available provider packages
│
│ Could not retrieve the list of available versions for provider
│ hashicorp/random: locked provider registry.terraform.io/hashicorp/random
│ 3.9.1 does not match configured version constraint 3.6.3; must use
│ terraform init -upgrade to allow selection of new versions
```

`init -upgrade` を実行すると、3.6.3 が選び直される（版を **下げる**ときも `-upgrade` が要る）。

### 複数の OS で使うとき

`terraform init` が書くのは **実行したマシンの OS 向け**のチェックサム。別の OS（開発は macOS、CI は Linux など）で使うと、`h1:` が足りず、init のたびにロックファイルが変わることがある。**`terraform providers lock -platform=...`** で、あらかじめ複数の OS 分のチェックサムを書き込める（実行：`-platform=linux_arm64 -platform=darwin_arm64` を付けると、`h1:` が 3 つ（実行環境＋指定 2 つ）になった）。

```text
$ terraform providers lock -platform=linux_arm64 -platform=darwin_arm64
...
Success! Terraform has updated the lock file.

Review the changes in .terraform.lock.hcl and then commit to your
version control system to retain the new checksums.
```

### 本体の版とプロバイダーの版は別

`terraform version` は本体と、使っているプロバイダーの版を出す（実行）。

```text
$ terraform version
Terraform v1.12.2
on linux_amd64
+ provider registry.terraform.io/hashicorp/archive v2.8.1
+ provider registry.terraform.io/hashicorp/local v2.9.1
+ provider registry.terraform.io/hashicorp/null v3.3.2
+ provider registry.terraform.io/hashicorp/random v3.9.1
+ provider registry.terraform.io/hashicorp/time v0.14.2
```

試験の対象は 1.12 だが、プロバイダーは別の版管理（独立にリリースされる）。プロバイダーの版は **各プロバイダーのレジストリのページ**で確かめる。

〔補足〕1.13 の変更履歴に「制約に合う版が 1 つでもあれば `init` が止まらない」旨の項目がある。変更履歴の要約を読んだだけで、この教材では実行して確かめていない。カードにしない。

---

## 3. Terraform はプロバイダーをどう使うか（2b）

流れ：

1. `init` がプロバイダーを入れる。
2. `plan`/`apply` で、Terraform 本体は **プロバイダーを別プロセスとして起動**し、リソースの読み取り・作成・更新・削除を依頼する。
3. 構成の `resource "random_pet" "x"` は、**リソース種別の接頭辞（`random_`）でプロバイダーに対応づけられる**（`provider` 引数で上書きしない限り）。

| 構成の要素 | どのプロバイダーが答えるか |
| --- | --- |
| `resource "random_pet" ...`・`data "random_..."` | ローカル名 `random` のプロバイダー |
| `provider "random" { ... }` | その設定（認証・リージョンなど。`random` は設定なし） |
| `terraform_data`・`data "terraform_remote_state"` | **ビルトインのプロバイダー** `terraform.io/builtin/terraform`（ダウンロード不要） |

ビルトインは `init` の出力で分かる（実行）：

```text
- terraform.io/builtin/terraform is built in to Terraform
```

`terraform_data` は、何もリソースを作らず、値の保管・作り直しの引き金・`depends_on` の足場に使える Terraform 組み込みのリソース（4 章）。

### `provider` ブロック

```hcl
provider "random" {}          # 設定がなければ書かなくてもよい
```

- 接続先・リージョン・認証などを設定する（設定が要るプロバイダーの場合）。
- **認証情報を構成ファイルに書かない**（バージョン管理に入る）。多くのプロバイダーは環境変数などから読む。方法はプロバイダーごとのドキュメントで確かめる。
- 設定が空でよいプロバイダーは、`provider` ブロックがなくても動く（空の既定設定を使う）。

---

## 4. 複数のプロバイダー・複数の設定（2c）

### 4.1 種類の違うプロバイダーを使う

`required_providers` に並べるだけ。リソースは接頭辞でそれぞれのプロバイダーが担当する。例：`random_pet` の結果を `local_file` に書く。

```hcl
resource "random_pet" "default_cfg" {}

resource "local_file" "f" {
  filename = "f.txt"
  content  = random_pet.alias_cfg.id
}
```

### 4.2 同じプロバイダーを複数の設定で使う（`alias`）

リージョンやアカウントが違う、などの理由で同じプロバイダーを 2 つの設定で使うときは **`alias`** を付ける。

```hcl
provider "random" {}                 # 既定の設定（alias なし）

provider "random" {
  alias = "second"                   # 別名の設定
}

resource "random_pet" "default_cfg" {}          # 既定の設定を使う

resource "random_pet" "alias_cfg" {
  provider = random.second                      # <ローカル名>.<alias>
}
```

- **`alias` なしのブロックが既定**。`provider` 引数を書かないリソースは既定を使う。
- 別名の設定を使うには、リソース・データソース・モジュールで **`provider = <ローカル名>.<alias>`**（モジュールは `providers = { ... }`）。
- すべてのブロックに `alias` を付けると、Terraform は空の既定設定を暗黙に補う。設定が必須のプロバイダーだと、そこでエラーになる。
- 状態には、リソースごとに **どの設定を使ったか**が記録される（実行・`terraform.tfstate` の抜粋）。

```text
"provider": "provider[\"registry.terraform.io/hashicorp/random\"].second",
"provider": "provider[\"registry.terraform.io/hashicorp/random\"]",
```

`terraform providers` は、構成が要求するプロバイダーと、状態が使うプロバイダーを一覧する（実行）。

```text
$ terraform providers

Providers required by configuration:
.
├── provider[registry.terraform.io/hashicorp/random] ~> 3.6
└── provider[registry.terraform.io/hashicorp/local] ~> 2.5

Providers required by state:

    provider[registry.terraform.io/hashicorp/local]

    provider[registry.terraform.io/hashicorp/random]
```

### 4.3 モジュールとプロバイダー

- **プロバイダーの設定はルートモジュールに書く**。子モジュールの中に `provider` ブロックを書くのは強く非推奨。
- ルートの既定設定は子に自動で渡る。**別名の設定**を渡すには、親が `providers = { random.second = random.second }` のように対応づけ、子が `required_providers` の `configuration_aliases` で受け口を宣言する（5 章）。
- 子モジュールも `required_providers` で版の制約を書く。`terraform providers` の木に出る（実行）。

```text
Providers required by configuration:
.
├── provider[registry.terraform.io/hashicorp/random]
├── module.web
│   └── provider[registry.terraform.io/hashicorp/random] >= 3.5.0
└── module.worker
    └── provider[registry.terraform.io/hashicorp/random] >= 3.5.0
```

---

## 5. 状態（state）とは（2d）

**状態**は、Terraform が管理するリソースの記録。構成のリソースと現実のオブジェクトの **対応表**であり、属性値のキャッシュでもある。

### 状態が必要な理由

| 役割 | 内容 |
| --- | --- |
| 現実との対応 | 構成の `random_pet.name` が、現実のどのオブジェクト（ID）かを覚える。構成の名前だけからは決められない |
| メタデータ | 依存関係など。構成から消したリソースを正しい順序で消すために要る。別名のプロバイダー設定を使ったことも記録する |
| 性能 | 属性値をキャッシュする。大規模では `-refresh=false` などで読み取りを減らせる |
| 共有 | 複数人で使うには共有できる場所（リモートバックエンド）に置く。ロックで同時実行を防ぐ（6 章） |

### 既定の置き場所と中身

バックエンドを指定しないと、**ローカルバックエンド**で、作業ディレクトリに **`terraform.tfstate`**（JSON）ができる。`apply` のたびに更新され、直前の版が `terraform.tfstate.backup` に残る。先頭付近（実行）：

```json
{
  "version": 4,
  "terraform_version": "1.12.2",
  "serial": 9,
  "lineage": "eb61251e-4f4b-c1f0-6950-e43ddbb13f0d",
  "outputs": { "pet": { "value": "meet-grackle", "type": "string" } },
  "resources": [ ... ]
}
```

| フィールド | 意味 |
| --- | --- |
| `version` | 状態ファイルの形式の版（4） |
| `terraform_version` | 最後に書いた Terraform の版 |
| `serial` | 更新のたびに増える通し番号 |
| `lineage` | その状態の「出自」を表す UUID（状態ごとに固定。移行しても変わらない。実行で確認：`init -migrate-state` の前後で同じ値） |
| `outputs` / `resources` | 出力値と、リソースごとの属性・プロバイダー・依存 |

### 状態と秘密（重要）

**状態には、リソースの属性が平文で入る**。`sensitive` を付けた値も例外ではない。`random_password` を作ると、`terraform state show` は `(sensitive value)` と伏せるが、状態ファイルには生の値がある（実行）。

```text
$ terraform state show random_password.pw
# random_password.pw:
resource "random_password" "pw" {
    bcrypt_hash = (sensitive value)
    ...
    result      = (sensitive value)
}
```

```json
"attributes": {
  "length": 10,
  "result": "AJh4AGj7NW",
  ...
},
"sensitive_attributes": [ [ { "type": "get_attr", "value": "result" } ] ]
```

- `sensitive_attributes` は「画面で伏せる」ための印で、**暗号化ではない**。
- ローカルの状態は **Git に入れない**（`.gitignore` に `*.tfstate`・`*.tfstate.*`・`.terraform/` を書く）。
- 秘密を含むなら、リモートに置き、**保存時の暗号化・アクセス制限・監査**を行う。バックエンドごとに暗号化の有無が違う（6 章）。
- 秘密をそもそも状態に入れない手段：一時的な値（ephemeral）と書き込み専用の引数（4 章）。

### 状態の扱いの原則

- **手で編集しない**。変更は `terraform state mv`・`rm`・`import`・`moved`/`removed`/`import` ブロックなど、専用の手段で（6・7 章）。
- **消さない**。状態を失うと、Terraform は既存のオブジェクトを知らず、作り直そうとする。
- 状態に書かれた版より古い Terraform は、状態を扱えないことがある。この教材の実験では、1.17.3 が書いた状態を 1.12.2 が読めた（単純な構成のローカル状態。一般に保証されるわけではない）。〔補足〕公式が示す互換性の方針は未確認。カードにしない。

---

## 6. 判断の型

| 状況 | 考え方 |
| --- | --- |
| プロバイダーを新しい版にしたい | 制約を見直し、`terraform init -upgrade`。ロックファイルの差分をレビューしてコミット |
| チーム・CI で版がずれる | ロックファイルをコミットする。複数 OS なら `terraform providers lock -platform=...` |
| 版の上限を付けるか | ルートだけ。再利用するモジュールは最小の版だけ |
| 同じプロバイダーを 2 つの設定で | `provider` に `alias`、使う側が `provider = <名>.<alias>` |
| 子モジュールに別名の設定を渡す | 親の `providers = { ... }` と、子の `configuration_aliases` |
| 状態に何が入っているか気になる | 平文の属性が入る。状態ファイルを秘密として扱う |

## 7. 落としやすい点

- **`required_version` と `required_providers` の `version` は別物**（本体か、プロバイダーか）。
- **ロックファイルは `init` が勝手に更新するが、`-upgrade` なしでは版を上げない**。上げるのも下げるのも `-upgrade`。
- **ロックファイルはプロバイダーだけ**。モジュールはロックされず、制約に合う最新が選ばれる（5 章）。
- **`~> 3.6` と `~> 3.6.0` は違う**（マイナーが動くか、パッチだけか）。
- **`terraform.tfstate` に秘密が平文で入る**。`sensitive = true` は表示を伏せるだけ。
- **`provider` ブロックの認証情報の直書き**：バージョン管理に載る。
- **`.terraform/` と状態ファイルはコミットしない。`.terraform.lock.hcl` はコミットする**。

---

## 8. 事実 → 根拠（URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `required_providers` の書式・`source` の形式と既定のレジストリ・`source` を省略した場合の `hashicorp` 名前空間・`version` の推奨と上限をルートだけに置く指針 | https://developer.hashicorp.com/terraform/language/providers/requirements |
| `provider` ブロック・`alias`・`provider` 引数・既定設定・子モジュールに `provider` を書かない推奨・`providers` 引数・`configuration_aliases`・認証情報を構成に書かない | https://developer.hashicorp.com/terraform/language/providers/configuration |
| ロックファイルの内容・`init` の更新・`-upgrade`・コミットする・`h1`/`zh`・`providers lock -platform`・モジュールはロックしない | https://developer.hashicorp.com/terraform/language/files/dependency-lock |
| バージョン制約の演算子・`~>` の意味・複数条件・プレリリース・適用箇所（`required_version`・プロバイダー・モジュール） | https://developer.hashicorp.com/terraform/language/expressions/version-constraints |
| 状態が必要な理由（対応・メタデータ・性能・共有） | https://developer.hashicorp.com/terraform/language/state/purpose |
| 状態・計画ファイルに秘密が平文で入る／`sensitive` でも入る／ephemeral は入らない | https://developer.hashicorp.com/terraform/language/state/sensitive-data ・ https://developer.hashicorp.com/terraform/language/manage-sensitive-data |
| `required_version` の失敗メッセージ、`init` の出力、ロックの不一致エラー、`init -upgrade`、`providers lock` の `h1` 3 つ、`terraform version`、`providers` の木、alias の状態、`terraform.tfstate` の構造 | 実行（Terraform 1.12.2。`random` 3.9.1 / 3.6.3、`local` 2.9.1 など） |
| 1.17 の `init` 出力の言い回しの違い | 実行（Terraform 1.17.3） |
| 1.12.2 が 1.17.3 の書いた状態を読めた | 実行（ローカルバックエンド・単純な構成） |
