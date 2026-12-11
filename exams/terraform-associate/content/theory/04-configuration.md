---
title: Terraform の構成（resource・data・変数・型・式と関数・依存関係・条件・機密情報）
order: 4
field: Terraform の構成（HCL・変数・式・依存関係）
desc: resource と data・参照と暗黙の依存・変数と出力と優先順位・複合型・式と関数と count/for_each/dynamic・depends_on と lifecycle・custom condition・機密情報（sensitive・ephemeral・write-only・Vault）
---

# Terraform の構成（resource・data・変数・型・式と関数・依存関係・条件・機密情報）

Exam Content List 004 の目標 4（項目 4a〜4h）に対応する章。対象版は Terraform 1.12。実行は 1.12.2（差があれば 1.17.3 を併記）。

## この章を終えると

- `resource` と `data` の違いを説明し、属性を参照して暗黙の依存を作れる。
- 変数・ローカル値・出力を書き、値の与え方の **優先順位**を言える。
- 型（`string`・`list`・`set`・`map`・`object`・`tuple`・`optional`）を選べる。
- `count`・`for_each`・`for` 式・`dynamic`・条件式・関数で構成を動的に書き、`terraform console` で確かめられる。
- 依存を **暗黙**と **`depends_on`（明示）**で作り分け、`lifecycle` の各引数の効果を説明できる。
- 変数の `validation`・`precondition`・`postcondition`・`check` の違い（失敗時にエラーか警告か）を言える。
- 秘密を状態・出力・ログから守る手段（`sensitive`・ephemeral・書き込み専用の引数・Vault）の **できることとできないこと**を説明できる。

| 試験の項目（言い換え） | 節 |
| --- | --- |
| 4a `resource` と `data` を使い分ける | 1 |
| 4b 属性を参照し、リソース間を参照でつなぐ | 2 |
| 4c 変数と出力を使う | 3 |
| 4d 複合型を理解して使う | 4 |
| 4e 式と関数で動的な構成を書く | 5 |
| 4f リソースの依存関係を定義する | 6 |
| 4g カスタム条件で構成を検証する | 7 |
| 4h 機密情報の扱いの作法（Vault による秘密管理を含む） | 8 |

---

## 1. `resource` と `data`（4a）

```hcl
resource "random_pet" "name" {          # 管理する（作る・変える・消す）
  length = 2
}

data "local_file" "read" {              # 読むだけ（管理しない）
  filename = local_file.src.filename
}
```

| | `resource` | `data` |
| --- | --- | --- |
| 役割 | Terraform が **作成・更新・削除**する管理対象 | 既存の情報を **読み取る**（管理しない） |
| アドレス | `random_pet.name` | `data.local_file.read` |
| 状態 | 記録される。`destroy` で消える | 記録される（結果のキャッシュ）。`destroy` で現実は消えない |
| 用途 | インフラそのもの | 他で作られたものの ID・属性を使いたい |

- ブロックの先頭の語が種類（`resource`・`data`）、次が **リソース種別**（接頭辞がプロバイダー）、最後が **ローカル名**。`種別.名前` が構成内でのアドレス。
- **引数**（書く値）と **属性**（読み取れる値）がある。引数は属性でもあるが、`id` や計算される値（`known after apply`）は属性のみ。
- データソースは **通常 `plan` の間に読まれる**。ただし引数に「適用後に分かる値」があるか、`depends_on` がある場合は **適用中に読む**（実行：`data.local_file.read will be read during apply`、計画の記号は `<=`）。

```text
  # data.local_file.read will be read during apply
 <= data "local_file" "read" {
      + content              = (known after apply)
      ...
```

- 全ブロックで使えるメタ引数：`depends_on`・`count`・`for_each`・`provider`・`lifecycle`（`data` では一部のみ）。

---

## 2. 属性の参照と暗黙の依存（4b）

| 参照の形 | 意味 |
| --- | --- |
| `random_pet.name.id` | リソースの属性 |
| `data.local_file.read.content` | データソースの属性 |
| `var.env` | 入力変数 |
| `local.prefix` | ローカル値 |
| `module.web.name` | 子モジュールの出力（5 章） |
| `count.index` / `each.key` / `each.value` | `count` / `for_each` のその回の値 |
| `self` | `provisioner`・`postcondition` などで、そのリソース自身 |
| `path.module` / `path.root` / `path.cwd` | 現在のモジュール／ルート／実行ディレクトリのパス |
| `terraform.workspace` | 現在のワークスペース名（6 章） |

**属性を参照すると、依存が自動で張られる**（暗黙の依存）。`terraform_data.implicit` が `terraform_data.base.output` を参照すると、`base` が先に作られる。

`count` や `for_each` で増やしたリソースは、`リソース[0]`・`リソース["キー"]` で個別に、**`[*]`（splat）** で全部まとめて参照できる（実行）。

```text
> terraform_data.by_count[*].input
[
  "dev-app-alpha",
  "dev-app-beta",
  "dev-app-gamma",
]
```

---

## 3. 変数・ローカル値・出力（4c）

### 3.1 入力変数

```hcl
variable "env" {
  type        = string
  description = "デプロイ環境"
  default     = "dev"

  validation {
    condition     = contains(["dev", "stg", "prod"], var.env)
    error_message = "env は dev / stg / prod のどれかにする。"
  }
}
```

| 引数 | 内容 |
| --- | --- |
| `type` | 型の制約。値が合わなければエラー（省略は `any` 相当だが、書くのが推奨） |
| `description` | 説明 |
| `default` | 既定値。**無い変数は必須**（値が無いと `No value for required variable`） |
| `sensitive` | `true` で CLI の出力から値を伏せる（3.3・8 節） |
| `nullable` | `null` を許すか |
| `validation` | 値の検証（7 節） |
| `ephemeral` | `true` で、状態・計画に残さない一時的な値にする（8 節） |

必須の変数に値がない（実行）：

```text
$ terraform plan -input=false
│ Error: No value for required variable
│
│   on main.tf line 16:
│   16: variable "n" {
│
│ The root module input variable "n" is not set, and has no default value.
```

`-var` に複雑な値は **HCL の式として**渡す（`-var 'n=["a"]'`）。文字列の `n=a` を `list(string)` に渡すと `Variables may not be used here.` というエラーになる（`a` が識別子（参照）に見えるため。実行で確認）。

**値の与え方と優先順位**（後のものが前を上書きする）。実行で確かめた（`var.x` を `terraform console` で評価）：

| 順 | 与え方 | 実行で確認した値 |
| --- | --- | --- |
| 1 | `variable` の `default` | `default` |
| 2 | 環境変数 `TF_VAR_x` | `env` |
| 3 | `terraform.tfvars`（`terraform.tfvars.json`） | `terraform.tfvars` |
| 4 | `*.auto.tfvars`（`*.auto.tfvars.json`）。ファイル名の **辞書順**で、後が勝つ | `b.auto`（`a.auto` と `b.auto` なら `b.auto`） |
| 5 | コマンドラインの `-var` と `-var-file`。**書いた順**に評価され、後が勝つ | `-var-file` の後に `-var x=cli` で `cli`。`-var x=cli1 -var-file=...` なら `-var-file` の値が勝つ |

実行の結果、`TF_VAR_x=env` を設定しても `b.auto.tfvars` があれば `b.auto` が勝った（順 2 < 順 4）。環境変数だけなら `env`。

### 3.2 ローカル値

```hcl
locals {
  prefix = "${var.env}-app"
  upper  = { for k, v in var.sizes : upper(k) => v * 10 }
}
```

構成内の計算結果に名前を付ける。`local.prefix` で参照する。外からは与えられない（入力ではない）。同じ式を何度も書くなら `locals`。

### 3.3 出力

```hcl
output "token" {
  value     = var.token
  sensitive = true
}
```

- 出力は、`apply` の最後の表示、`terraform output`、`terraform_remote_state`（6 章）、子モジュールから親への値渡し（5 章）に使う。
- **`sensitive = true`** は、表示で `<sensitive>`（`apply` の出力）や `(sensitive value)`（`plan` と `console`）と伏せる。
- **秘密を含む値を `sensitive` なしの出力にするとエラー**になる。しかも `length()` など別の値に変えても、元が `sensitive` なら結果も `sensitive` と扱われる。**プロバイダーが `sensitive` と印を付けた属性（`random_password.result` など）から作った値なら、`validate` は通り、`plan` で失敗する**。`sensitive = true` の入力変数から作った値だと、`validate` の段階でもエラーになる（どちらも 1.12.2 で実行）。

```text
│ Error: Output refers to sensitive values
│
│   on main.tf line 77:
│   77: output "pw_len" {
│
│ To reduce the risk of accidentally exporting sensitive data that was
│ intended to be only internal, Terraform requires that any root module
│ output containing sensitive data be explicitly marked as sensitive, to
│ confirm your intent.
```

- **`terraform output`**（名前なし）は `sensitive` を `<sensitive>` と伏せるが、**`terraform output NAME`（名前を 1 つ指定）・`-json`・`-raw` は平文で出す**（実行）：

```text
$ terraform output
token = <sensitive>
$ terraform output -raw token
s3cr3t-value
```

つまり `sensitive` は **画面とログ（HCP Terraform の表示を含む）に出さないための印**であり、状態ファイルからは守らない（2 章・8 節）。

---

## 4. 型（4d）

| 種類 | 型 | 例 |
| --- | --- | --- |
| プリミティブ | `string`・`number`・`bool` | `"a"`・`3`・`true` |
| コレクション（要素が同じ型） | `list(T)`・`set(T)`・`map(T)` | `["a","b"]`・`toset(["a"])`・`{ a = 1 }` |
| 構造（要素ごとに型が違う） | `object({...})`・`tuple([...])` | `{ name = "web", port = 80 }` |
| 型を決めない | `any` | 呼ばれた値の型になる |

| | 順序 | 重複 | 参照 |
| --- | --- | --- | --- |
| `list` | あり | 可 | `l[0]` |
| `set` | なし | 不可 | 添字なし（`for_each` や `toset` と相性が良い） |
| `map` | なし（キーの辞書順） | キーは一意 | `m["k"]` |

`object` で **`optional()`** を使うと、省略できる属性と既定値を書ける。

```hcl
variable "server" {
  type = object({
    name = string
    port = optional(number, 8080)
    tags = optional(set(string), [])
  })
  default = { name = "web" }
}
```

```text
> var.server
{
  "name" = "web"
  "port" = 8080
  "tags" = toset([])
}
```

- **型の変換は自動**で行われることがある（数値 `8080` を文字列として使うなど）。`tostring()`・`tonumber()`・`toset()`・`tolist()`・`tomap()` で明示もできる。
- `list` を `for_each` に直接渡すとエラー（実行：`the "for_each" argument must be a map, or set of strings, and you have provided a value of type tuple`）。`toset()` で集合にする。`for_each` は **`set(string)` か `map`（または object）** を取る。
- 変更履歴によれば 1.15 で `convert` 関数が加わった。`convert("5", number)` は 1.17.3 で `5` を返し、1.12.2 ではエラーになった（実行で確認）。

---

## 5. 式と関数（4e）

### 5.1 `terraform console`

式を対話的に評価する。**状態があれば、実際の値**を使って評価できる。構成と状態が読める作業ディレクトリで実行する。以降の `>` の行は、`terraform console` に入れた式（実行）。

```text
> local.prefix
"dev-app"
> format("%s-%03d", "web", 7)
"web-007"
> [for k, v in var.sizes : "${k}=${v}"]
[
  "large=4",
  "small=1",
]
> var.token
(sensitive value)
> nonsensitive(var.token)
"s3cr3t-value"
```

（`nonsensitive()` は `sensitive` の印を外す関数。秘密を出すことになるので、本当に秘密でないと分かっている値にだけ使う。）

標準入力から式を流し込むと、**最後の式の結果だけ**が出力される（実行で確認：複数行を渡しても最後の行の値だけが出た）。1 式ずつ実行する。

### 5.2 条件式と `for` 式と splat

| 構文 | 例 | 結果 |
| --- | --- | --- |
| 条件式 | `length(var.names) > 2 ? "many" : "few"` | `"many"` |
| `for`（リスト） | `[for n in var.names : upper(n) if length(n) == 5]` | `["ALPHA", "GAMMA"]` |
| `for`（オブジェクト） | `{ for k, v in var.sizes : upper(k) => v * 10 }` | `{ "LARGE" = 40, "SMALL" = 10 }` |
| splat | `terraform_data.by_count[*].input` | 全インスタンスの `input` のリスト |

`[ ]` で囲むとタプル／リスト、`{ }` で囲むとオブジェクト／マップが出る。

### 5.3 主な関数（実行）

| 分類 | 関数と結果 |
| --- | --- |
| 文字列 | `upper("dev")` → `"DEV"`・`replace("hello world", "world", "tf")` → `"hello tf"`・`trimspace("  x  ")` → `"x"`・`split("-", "a-b-c")` → `["a","b","c"]`・`join(",", var.names)` → `"alpha,beta,gamma"`・`format("%s-%03d", "web", 7)` → `"web-007"` |
| コレクション | `length`・`keys(var.sizes)` → `["large","small"]`・`values(...)` → `[4, 1]`・`merge(var.sizes, {medium = 2})`・`flatten([[1,2],[3,[4]]])` → `[1,2,3,4]`・`zipmap(["a","b"],[1,2])` → `{a=1, b=2}`・`distinct`・`contains(var.names, "beta")` → `true`・`slice(var.names, 1, 3)` → `["beta","gamma"]` |
| `lookup` / `element` | `lookup(var.sizes, "medium", 2)` → `2`（無いキーは既定値）。`element(var.names, 4)` → `"beta"`（**添字は一周して戻る**） |
| 型変換 | `tostring(8080)` → `"8080"`・`tonumber("12")` → `12`・`toset(["a","b","a"])` → `toset(["a","b"])` |
| 失敗に備える | `try(var.sizes["xl"], 0)` → `0`・`can(regex("^[a-z]+$", "abc1"))` → `false`・`coalesce("", "fallback")` → `"fallback"` |

`jsonencode` で値を JSON 文字列に、`cidrsubnet` でネットワークの分割ができる（例：`cidrsubnet("10.0.0.0/16", 8, 3)` → `"10.0.3.0/24"`）。`try(expr, fallback)` は式がエラーなら次を返す。`can(expr)` はエラーにならないかを `true`/`false` で返す。他に `file()`・`templatefile()`・`timestamp()`・`lookup`・`regex` などがある。

### 5.4 文字列と補間

```hcl
locals {
  prefix = "${var.env}-app"                 # 補間 ${ ... }
  text   = <<-EOT
    環境: ${var.env}
    EOT
}
```

- `"..."` の中の `${ ... }` が式の補間。`%{ if ... }` はテンプレートの制御（実行：`"%{ if true }yes%{ else }no%{ endif }"` は `"yes"`）。**`${` を文字のまま出したいときは、ドル記号を 2 つ重ねる**（`$` を 2 つ続けて `{` を書く。実行：`console` で `"` に続けて 2 つのドル記号と `{x}` を書くと、結果は `"${x}"`）。
- **式が 1 つだけなら補間は不要**（`"${var.env}"` ではなく `var.env`。両者は等しい。実行で確認）。

### 5.5 `count` と `for_each`

同じ定義から複数のインスタンスを作る。**1 つのリソースにどちらか一方だけ**（併用不可）。

| | `count` | `for_each` |
| --- | --- | --- |
| 渡すもの | 整数 | `map`／`set(string)` |
| 識別子 | 添字（`[0]` `[1]`） | **キー**（`["alpha"]`） |
| 参照 | `count.index` | `each.key`・`each.value` |
| 途中を消すと | **添字がずれて**以降が変更・破棄される | そのキーだけが消える |

`count` の添字ずれ（実行）：`names = ["alpha","beta","gamma"]` から `alpha` を外した場合。

```text
$ terraform plan -var 'names=["beta","gamma"]'
  # terraform_data.by_count[0] will be updated in-place
  # terraform_data.by_count[1] will be updated in-place
  # terraform_data.by_count[2] will be destroyed
  # (because index [2] is out of range for count)
  # terraform_data.by_each["alpha"] will be destroyed
  # (because key ["alpha"] is not in for_each map)
Plan: 0 to add, 2 to change, 2 to destroy.
```

`count` は `0` か `1` で **条件付きの作成**に使い、**個別に追加・削除される集合**は `for_each`（キーが安定する）。

`for_each` のキーは **plan の時点で決まっていなければならない**。適用後にしか分からない値を使うとエラー（実行）：

```text
│ Error: Invalid for_each argument
│
│   on main.tf line 12, in resource "terraform_data" "bad":
│   12:   for_each = toset([random_pet.p.id, "fixed"])
│     ├────────────────
│     │ random_pet.p.id is a string, known only after apply
│
│ The "for_each" set includes values derived from resource attributes that
│ cannot be determined until apply, and so Terraform cannot determine the
│ full set of keys that will identify the instances of this resource.
```

対策：キーを静的に決め、値にだけ適用後の値を使う（map にする）。エラーメッセージが `-target` で先に作ってから再度適用する方法も挙げる（例外用）。

### 5.6 `dynamic` ブロック

**入れ子ブロック**（引数ではなく `{ }` のブロック）を、コレクションから繰り返し作る。`archive_file` の `source` ブロック（実行）：

```hcl
variable "files" {
  type = map(string)
  default = {
    "a.txt" = "first"
    "b.txt" = "second"
  }
}

data "archive_file" "bundle" {
  type        = "zip"
  output_path = "${path.module}/bundle.zip"

  dynamic "source" {
    for_each = var.files
    content {
      filename = source.key
      content  = source.value
    }
  }
}
```

- `dynamic "ブロック名"` の中で、`for_each`（繰り返すコレクション）と `content`（中身）を書く。反復変数は `ブロック名.key` / `ブロック名.value`。
- **引数には使えない**（`dynamic` はブロック用）。多用すると読みにくくなるので、固定のブロックで足りるなら `dynamic` を使わない。

---

## 6. 依存関係（4f）

### 6.1 暗黙と明示

| 種類 | どう作るか | いつ使うか |
| --- | --- | --- |
| **暗黙** | 別のリソースの属性を参照する | 通常はこれだけで足りる。**推奨** |
| **明示** | `depends_on = [リソース...]` | 参照しないが **順序が必要**な隠れた依存があるとき |

```hcl
resource "terraform_data" "implicit" {
  input = terraform_data.base.output          # 参照 → 暗黙の依存
}

resource "terraform_data" "explicit" {
  input      = "独立した値"
  depends_on = [terraform_data.base]          # 参照なし → 明示
}
```

`terraform graph` の矢印は、どちらも同じように出る（実行）。

- **`depends_on` は最後の手段**。式で参照すると、「参照した値が変わらなければ変更しない」と判断できるが、`depends_on` では上流に何か変更があるだけで下流も保守的に扱われ、不要な更新が増える。
- **理由をコメントに書く**。`depends_on` に書けるのは、同じモジュール内の **リソースやモジュールへの静的な参照**だけ（任意の式は書けない）。`data` や `module`、`output`、`check` にも付けられる。
- **`data` に `depends_on` を付けると、読み取りが適用時まで延びる**（plan で「known after apply」になる）。
- **モジュール全体に `depends_on` を付ける**と、中のすべてが対象になり、計画が保守的になって不要な作り直しが出やすい。

### 6.2 `lifecycle`

リソースの作成・更新・削除の **ふるまい**を調整する。**値はリテラル**でなければならない（変数や参照は使えない。Terraform が早い段階で処理するため）。

| 引数 | 効果 | 実行で確認したこと |
| --- | --- | --- |
| `create_before_destroy` | 作り直しの順序を逆にする（新しいものを作ってから古いものを消す）。名前の一意制約などで二つ並べられないリソースには向かない。依存先にも伝わる | 計画の記号が `+/-` になる |
| `prevent_destroy` | このリソースを **破棄する計画をエラーにする**。ただし **ブロックを構成から消した場合は止まらない**（lifecycle の設定は状態に残らないため）。`terraform destroy` も止まる | `destroy` で `Instance cannot be destroyed` |
| `ignore_changes` | 列挙した属性の差分を **更新の計画から外す**（作成時には使われる）。外部の仕組みが管理する値向け。`all` もある | 構成の値を変えても `No changes` |
| `replace_triggered_by` | 参照したリソースや属性が変わると、**このリソースを作り直す**。参照できるのは管理対象のリソースだけ（変数やローカル値は不可。必要なら `terraform_data` を介する） | `will be replaced due to changes in replace_triggered_by` |
| `precondition` / `postcondition` | 作成前／作成後の条件（7 節） | |

`prevent_destroy` の実行：

```text
│ Error: Instance cannot be destroyed
│
│   on main.tf line 30:
│   30: resource "terraform_data" "guard" {
│
│ Resource terraform_data.guard has lifecycle.prevent_destroy set, but the
│ plan calls for this resource to be destroyed. To avoid this error and
│ continue with the plan, either disable lifecycle.prevent_destroy or reduce
│ the scope of the plan using the -target option.
```

`ignore_changes` と `replace_triggered_by` の実行（`image` を `app:2` に変えても `app` は `No changes`、`base` を変えると `follower` が `replaced due to changes in replace_triggered_by`）。

- 項目 4f には、003 から追加された「`depends_on` と `create_before_destroy`」が含まれる（公式の 003 → 004 の差分）。
- 1.14 以降は `lifecycle` に `action_trigger` が加わる。〔補足〕変更履歴の要約を読んだだけで、実行していない。カードにしない。

---

## 7. カスタム条件（4g）

| 仕組み | 置き場所 | いつ評価されるか | 失敗したとき |
| --- | --- | --- | --- |
| `validation`（入力変数） | `variable` の中 | 計画の前（変数の値が決まったとき） | **エラー**で止まる |
| `precondition` | `resource` / `data` / `output` の `lifecycle`（output は直接） | そのオブジェクトの **作成前**（計画中） | **エラー** |
| `postcondition` | `resource` / `data` の `lifecycle` | **作成・読み取り後**。`self` が使える | **エラー**。依存先の処理は止まるが、済んだ操作は戻らない |
| `check` ブロック | トップレベル。中に `assert`（と、必要なら入れ子の `data`） | 計画・適用の **最後** | **警告のみ**。処理は止まらない |

いずれも **`error_message` が必須**。

```hcl
resource "terraform_data" "follower" {
  input = "follower"
  lifecycle {
    precondition {
      condition     = var.image != ""
      error_message = "image は空にできない。"
    }
    postcondition {
      condition     = self.output == "follower"
      error_message = "output が input と一致しない。"
    }
  }
}

check "image_tag" {
  assert {
    condition     = can(regex(":[0-9]+$", var.image))
    error_message = "image のタグが数字ではない。"
  }
}
```

実行：`image=""` では `precondition` がエラー、`image=app:latest` では `check` が **警告**になり、計画は最後まで進む。

```text
│ Warning: Check block assertion failed
│
│   on main.tf line 55, in check "image_tag":
│   55:     condition     = can(regex(":[0-9]+$", var.image))
│     ├────────────────
│     │ var.image is "app:latest"
│
│ image のタグが数字ではない。
```

変数の `validation` の失敗（実行・`env = "qa"`）：

```text
│ Error: Invalid value for variable
│
│   on main.tf line 1:
│    1: variable "env" {
│     ├────────────────
│     │ var.env is "qa"
│
│ env は dev / stg / prod のどれかにする。
```

- 公式の版の記載：`validation` は 0.13 以降、`precondition`/`postcondition` は 1.2 以降、`check` は 1.5 以降。
- `check` は **インフラの健全性を継続的に確認する**用途に向く（HCP Terraform のヘルスチェックを有効にした場合は、評価が継続的に行われる）。
- 同じオブジェクトを表す `resource` と `data` の両方に `precondition` を付けない（片方の変更が無視されることがある）。

---

## 8. 機密情報の扱い（4h）

### 8.1 何がどこに残るか

| 手段 | 画面（CLI・UI） | 計画ファイル | 状態ファイル |
| --- | --- | --- | --- |
| 何もしない | 出る | **残る**（平文） | **残る**（平文） |
| `sensitive = true`（変数・出力） | **伏せる**（`<sensitive>`） | **残る** | **残る** |
| `ephemeral`（変数・ephemeral リソース） | 出ない | **残らない** | **残らない** |
| 書き込み専用の引数（`*_wo`） | | **残らない** | **残らない** |

- `sensitive` は **表示を伏せるだけ**。状態・計画には平文で残る（2 章で実行して確認）。`terraform output NAME`・`-json`・`-raw` も平文で出す。
- 状態や計画ファイルは **秘密として扱う**：リモートに置き、保存時の暗号化・アクセス制限・監査を行う（バックエンドごとに違う。6 章）。

### 8.2 状態に入れない：ephemeral と書き込み専用の引数

| 仕組み | 内容 | 使える Terraform の版（公式の記載） |
| --- | --- | --- |
| `ephemeral` な入力変数・子モジュールの出力 | `variable`・`output` に `ephemeral = true`。ルートモジュールの出力には使えない | 1.10 以降 |
| `ephemeral` ブロック | 一時的なリソース（短命のパスワードや接続）を、その操作の間だけ開く。`ephemeral.<種別>.<名前>` で参照 | 1.10 以降 |
| 書き込み専用の引数 | リソースの引数のうち、値を使ったら捨てるもの。名前は `_wo` で終わり、組の `_wo_version` で変更を知らせる | 1.11 以降 |

```hcl
variable "api_key" {
  type      = string
  ephemeral = true
}

ephemeral "random_password" "p" {
  length = 16
}
```

**一時的な値を参照できる場所は限られる**：書き込み専用の引数、別の `ephemeral` ブロック、`locals`、`ephemeral = true` の変数と子モジュールの出力、プロバイダーの設定、プロビジョナーと接続。**それ以外（普通の引数）に渡すとエラー**（実行）：

```text
│ Error: Invalid use of ephemeral value
│
│   with terraform_data.x,
│   on main.tf line 18, in resource "terraform_data" "x":
│   18:   input = ephemeral.random_password.p.result
│
│ Ephemeral values are not valid for "input", because it is not a write-only
│ attribute and must be persisted to state.
```

一時的な値から作った `locals` を、`ephemeral` と宣言していない出力に渡すと、これもエラー（実行）：`Ephemeral value not allowed … This output value is not declared as returning an ephemeral value`。

書き込み専用の引数は、Terraform が差を取れない（値を持たない）ので、**毎回プロバイダーに渡す**。更新したいときは `_wo_version` の値を増やす。この教材の実行環境（アカウント不要のプロバイダー）には書き込み専用の引数が無く、実行していない（公式ドキュメントの記載による）。〔補足〕

### 8.3 Vault などの秘密管理

HashiCorp Vault は、秘密を安全に保管・発行する別製品。Terraform から使う作法は次のとおり。

- Vault プロバイダーは、Vault のアドレス・トークンを **環境変数**（`VAULT_ADDR`・`VAULT_TOKEN`）などで受ける。構成に直書きしない。
- Vault から秘密を **`data` ブロックで読むと、結果は状態・計画に残る**（データソースの戻り値を Terraform は伏せられない、と Vault プロバイダーのドキュメントが明記する）。
- **短命の動的な認証情報**（Vault が実行ごとに発行し、TTL で失効させるもの）は、静的なキーを置かずに済む利点がある。TTL より実行が長引くと失敗する。
- ephemeral ブロックは、Vault のようなリース付きの秘密を **開いて・更新して・閉じる**ライフサイクルで扱える（公式の説明の例）。〔補足〕Vault プロバイダーの ephemeral リソースの有無と対応版は、確認できていない。カードにしない。

## 9. 判断の型

| 状況 | 考え方 |
| --- | --- |
| 既存のものの ID を使いたい | `data` ブロックで読む（管理はしない） |
| 順序が必要だが参照はしない | `depends_on`（理由をコメントに書く） |
| 複数作る | 個別に増減する集合は `for_each`（キーが安定）。有無の切り替えは `count = 0/1` |
| `for_each` の集合が適用後に決まる | キーを静的に決め、値だけ適用後の値にする |
| 環境ごとに値を変える | 変数＋`*.tfvars`（`-var-file`）。優先順位に注意 |
| 値が条件を満たすか検証したい | 入力は `validation`、リソースの前提は `precondition`、作成後は `postcondition`、全体の健全性は `check`（警告） |
| 消されると困る | `prevent_destroy`（ただしブロックを消すと効かない）。さらに状態・アクセス権で守る |
| 外部が変える属性を無視したい | `ignore_changes` |
| 作り直しで一時的に二重化したい | `create_before_destroy` |
| 秘密を扱う | `sensitive` ＋ 状態の保護 ＋ 可能なら ephemeral／`_wo` ＋ Vault など |

## 10. 落としやすい点

- **`count` の途中を消すと添字がずれて**、以降が更新・作り直しになる。個別に出し入れするものは `for_each`。
- **`for_each` に `list` は渡せない**（`toset()` か map）。キーに適用後の値は使えない。
- **`depends_on` の乱用**：参照で足りるなら参照にする。モジュール全体の `depends_on` は計画を悪化させやすい。
- **暗黙の依存は参照から自動、明示の依存は `depends_on`**。
- **`prevent_destroy` はブロックを消すと効かない**。
- **`sensitive` は状態を守らない**。`terraform output NAME` / `-json` / `-raw` も平文。
- **`sensitive` な値を使った出力は、`sensitive = true` が必須**（プロバイダーが `sensitive` と印を付けた属性が元なら `validate` では見つからず `plan` で失敗。`sensitive = true` の入力変数が元なら `validate` でも失敗）。
- **`check` は警告、`validation`/`precondition`/`postcondition` はエラー**。
- **`lifecycle` の値にはリテラルしか書けない**。
- **`-var` は 1 回だけ。優先順位は「default < 環境変数 < tfvars < auto.tfvars < -var/-var-file」**。
- **`ephemeral` な値を普通の引数に渡せない**。
- **秘密は構成ファイルに書かない**（環境変数や秘密管理サービスから渡す）。状態と計画ファイルも秘密として保護する。可能なら ephemeral／書き込み専用の引数で状態に入れない。
- **`$` と `{` を続けた補間**を文字として出すなら、ドル記号を 2 つ重ねる。

---

## 11. 事実 → 根拠（URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `depends_on` は最後の手段・暗黙の依存を推奨・理由をコメント・静的な参照だけ・データソースの読み取りが延びる・モジュール全体の `depends_on` の副作用 | https://developer.hashicorp.com/terraform/language/meta-arguments/depends_on |
| `lifecycle` の各引数（`create_before_destroy` の伝播・`prevent_destroy` はブロック削除では止まらない・`ignore_changes`・`replace_triggered_by`・precondition/postcondition・値はリテラル） | https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle |
| `validation`（0.13+）・`precondition`/`postcondition`（1.2+）・`check`（1.5+）、失敗時のふるまい（エラー／警告）、`error_message` 必須 | https://developer.hashicorp.com/terraform/language/expressions/custom-conditions |
| 機密情報：`sensitive` は表示だけ。ephemeral は 1.10 以降、書き込み専用の引数は 1.11 以降。`terraform output -json`/`-raw` は平文。ephemeral を参照できる場所 | https://developer.hashicorp.com/terraform/language/manage-sensitive-data |
| `ephemeral` ブロックの構文・参照できる場所・状態と計画に残らない・open/renew/close | https://developer.hashicorp.com/terraform/language/block/ephemeral |
| 書き込み専用の引数（`_wo`・`_wo_version`・毎回プロバイダーへ送る・状態に残らない） | https://developer.hashicorp.com/terraform/language/manage-sensitive-data/write-only |
| Vault プロバイダー：データソースの秘密は状態に残る・トークンは `VAULT_TOKEN` | https://github.com/hashicorp/terraform-provider-vault/blob/main/website/docs/index.html.markdown |
| Vault の動的な認証情報（TTL・実行が長引くと失敗する） | https://developer.hashicorp.com/terraform/tutorials/secrets/secrets-vault |
| 状態・計画に秘密が平文で残る | https://developer.hashicorp.com/terraform/language/state/sensitive-data |
| 変数の優先順位（default < 環境変数 < tfvars < auto.tfvars < -var/-var-file）、`-var` の後勝ち、`TF_VAR_` の環境変数 | 実行（Terraform 1.12.2、`terraform console` で `var.x` を評価） |
| 式と関数の結果（5.3 の表）、`terraform console` が最後の式だけを出す | 実行（同上） |
| `count` の添字ずれ、`for_each` の未確定キーのエラー、`sensitive` 出力のエラー、`prevent_destroy`・`replace_triggered_by`・`ignore_changes`・`precondition`・`check` の挙動、ephemeral のエラー、`data` が適用中に読まれる、`archive_file` の `dynamic` | 実行（同上） |
| `convert` 関数と `variable` の `deprecated` 引数は、1.12.2 ではエラー、1.17.3 では通る | 実行（Terraform 1.12.2／1.17.3） |
| `%{ if }` のテンプレート制御、`$` 2 つ＋`{` のエスケープ、`for_each` に `list` を渡すエラー | 実行（Terraform 1.12.2） |
