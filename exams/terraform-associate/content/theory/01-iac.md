---
title: Infrastructure as Code（IaC）と Terraform
order: 1
field: Infrastructure as Code（IaC）と Terraform
desc: IaC とは何か・利点・Terraform の仕組み（宣言的な構成・プロバイダー・状態・計画と適用）・マルチクラウド／ハイブリッド／特定のサービスに依存しない運用
---

# Infrastructure as Code（IaC）と Terraform

Exam Content List 004 の目標 1（項目 1a〜1c）に対応する章。試験の対象版は **Terraform 1.12**（HashiCorp の試験ページが «Version tested: Terraform 1.12» と書く）。

## この章を終えると

- IaC を「手作業の手順書」ではなく「望む状態を書いたファイル」として説明できる。
- IaC の利点を、再現性・レビュー・差分・共有・自動化の観点で挙げられる。
- Terraform が **宣言的** であること、**プロバイダー** を介して多くのサービスを同じ書き方で扱えること、**状態（state）** と **計画（plan）** で変更を管理することを説明できる。
- 「マルチクラウド」「ハイブリッドクラウド」「特定のサービスに依存しない（service-agnostic）」が、Terraform でどう実現されるかを区別して言える。

| 試験の項目（言い換え） | 節 |
| --- | --- |
| 1a IaC とは何かを説明する | 1・2 |
| 1b IaC の方式の利点を述べる | 3 |
| 1c Terraform がマルチクラウド・ハイブリッドクラウド・サービス非依存の運用をどう扱うか | 4・5 |

---

## 0. この教材の実行環境（全章共通）

理論書のコードと出力は、**公式の `hashicorp/terraform` イメージを digest で固定し、rootless の podman で動かして得た本物の出力**。クラウドのアカウントは使わず、アカウント不要のプロバイダー（`local`・`random`・`null`・`time`・`archive`）と、Terraform 本体が持つ `terraform_data`・`terraform_remote_state` だけを使った。

| 項目 | 内容 |
| --- | --- |
| 試験の対象版 | Terraform **1.12**。実行したのは 1.12 系の最終パッチ **1.12.2** |
| 現行版（2026-12-11） | **1.17.3**（公式イメージの最新タグ）。差が出た箇所は章中に「1.13 以降」「1.15 以降」のように書く |
| 実行したプロバイダー | `hashicorp/local` 2.9.1・`hashicorp/random` 3.9.1・`hashicorp/null` 3.3.2・`hashicorp/time` 0.14.2・`hashicorp/archive` 2.8.1 |
| 実行の形 | `podman run --rm --memory=512m`、特権なし、ポート公開なし、作業ディレクトリだけをマウント。ネットワークはプロバイダーの取得だけに使った |
| 出力の整形 | 色の制御文字を除き、`local_file` のハッシュ値の行（`content_sha1` など）は長いので省いた |

以降の章で「実行」と書いたものは、すべてこの環境での結果。HCP Terraform（8 章）だけは実行できないので、公式ドキュメントの記載に基づく概念の説明になる。

---

## 1. IaC とは

**Infrastructure as Code（IaC）** は、サーバー・ネットワーク・DNS・権限といったインフラを、コンソールのクリックや手順書の実行ではなく、**ファイル（コード）に書いて作り・変える**やり方。ファイルを読み込んだツールが、実際のインフラをその記述に合わせる。

押さえる点は 3 つ。

1. **記述がインフラの設計書になる**。「いま何があるはずか」がコードに残る。
2. **ツールが実行する**。人が手でコマンドを順に打つのではなく、ツールが依存関係を解いて順序を決める。
3. **コードとして扱う**。バージョン管理（Git など）・レビュー・自動テスト・CI の対象にできる。

### 宣言的と手続き的

| 方式 | 書くもの | 例えると |
| --- | --- | --- |
| **宣言的（declarative）** | 最終的に **どうなっていてほしいか** | 「この部屋に机が 1 つ、椅子が 2 つ」という完成図 |
| 手続き的（imperative） | **どういう順で何をするか** | 「机を買う → 運ぶ → 置く」という作業手順 |

Terraform は宣言的。「サーバーを 3 台」と書けば、いま 0 台なら 3 台作り、2 台なら 1 台足し、4 台なら 1 台減らす。**同じ構成を何度適用しても同じ結果になる**（冪等）。手続き的なスクリプトは「3 台作れ」と書くため、2 度流すと 6 台になりうる。

次の実行で確かめる。小さな構成（`random_pet` と `local_file`）を作る。

```hcl
variable "greeting" {
  type    = string
  default = "hello"
}

resource "random_pet" "name" {
  length = 2
  keepers = {
    greeting = var.greeting
  }
}

resource "local_file" "note" {
  filename = "${path.module}/out/note.txt"
  content  = "${var.greeting}, ${random_pet.name.id}\n"
}
```

適用後にもう一度 `plan` を実行する（Terraform 1.12.2・実行）。

```text
$ terraform apply tfplan
random_pet.name: Creating...
random_pet.name: Creation complete after 0s [id=inspired-raptor]
local_file.note: Creating...
local_file.note: Creation complete after 0s [id=1c25e6c334ac350935edeb4fad2f89f3b4d0c003]

Apply complete! Resources: 2 added, 0 changed, 0 destroyed.

$ terraform plan
random_pet.name: Refreshing state... [id=inspired-raptor]
local_file.note: Refreshing state... [id=1c25e6c334ac350935edeb4fad2f89f3b4d0c003]

No changes. Your infrastructure matches the configuration.
```

「No changes」。望む状態と現実が一致しているので、何もしない。これが宣言的の結果。

---

## 2. Terraform の基本の仕組み

Terraform は、HashiCorp が作る IaC ツール。設定は **HCL**（HashiCorp Configuration Language）で書く。登場人物は 4 つ。

| 部品 | 役割 |
| --- | --- |
| **構成（configuration）** | `.tf` ファイル。リソースなど望む状態を書く |
| **Terraform 本体（core）** | 構成を読み、依存関係のグラフを作り、計画を立て、実行する |
| **プロバイダー（provider）** | 各サービスの API を呼ぶプラグイン。クラウド・Kubernetes・GitHub・DNS など |
| **状態（state）** | 構成のリソースと、現実のオブジェクトの対応を記録したもの |

### 作業は 3 段階（Write → Plan → Apply）

1. **Write**：望む状態を `.tf` に書く（複数のプロバイダーをまたいでもよい）。
2. **Plan**：構成・状態・現実を比べ、「何を作る・変える・消すか」を提示する。**この段階では何も変えない**。
3. **Apply**：承認を受けて実行する。依存関係の順（たとえばネットワークが先、その中のサーバーが後）で行い、依存しないものは並列に処理する。

この前に **init**（作業ディレクトリの初期化）が要り、不要になれば **destroy**（管理下のものを全部消す）で片付ける。詳細は 3 章。

### 依存関係のグラフ

リソースが別のリソースの属性を参照すると、Terraform はその前後関係を読み取る。上の例では `local_file.note` が `random_pet.name.id` を参照しているので、`random_pet` が先に作られる。`terraform graph` で見られる（実行例は 4 章）。

### 状態があるから差分が取れる

状態は、「構成のこのリソース = 現実のあのオブジェクト」という対応表。ないと、構成から「名前が同じだから同じものだろう」と推測するしかなくなる。詳しくは 2・6 章。

---

## 3. IaC の利点（1b）

| 利点 | 内容 | Terraform での現れ方 |
| --- | --- | --- |
| **再現性** | 同じ記述から同じ環境を何度でも作れる。開発・検証・本番の差を小さくできる | 変数と `module` で環境ごとの違いだけを切り替える |
| **変更の可視化** | 変更前に差分を見られる | `terraform plan` |
| **バージョン管理とレビュー** | 変更履歴・承認・巻き戻しの根拠が Git に残る | 構成ファイル、`.terraform.lock.hcl` をコミットする |
| **自動化** | 人手の手順を減らし、ミスと待ち時間を減らす | CI から `plan` / `apply`、HCP Terraform の実行 |
| **標準化と共有** | 良い構成を部品にして使い回せる | モジュール、レジストリ |
| **ドキュメントとしての役割** | 「いまの設計」が実行できる形で残る | 構成そのもの |
| **コスト・無駄の管理** | 使わない環境を確実に片付けられる | `terraform destroy` |
| **ドリフトの検出** | 手作業で変えられた差を見つけられる | `plan` / `plan -refresh-only`（6 章） |

利点は「コードを書くこと」自体にあるのではなく、**コードを正とし、現実をコードに合わせる運用を守ること**から出る。コンソールで直接変更を続けると、利点は崩れる（ドリフト）。

### 変更が差分になる例

変数 `greeting` を変えて計画を見る（実行）。

```text
$ terraform plan -var greeting=hi -detailed-exitcode
...
  # local_file.note must be replaced
-/+ resource "local_file" "note" {
      ~ content              = <<-EOT
            hello, inspired-raptor
        EOT -> (known after apply) # forces replacement
        # (3 unchanged attributes hidden)
    }

  # random_pet.name must be replaced
-/+ resource "random_pet" "name" {
      ~ id        = "inspired-raptor" -> (known after apply)
      ~ keepers   = { # forces replacement
          ~ "greeting" = "hello" -> "hi"
        }
        # (2 unchanged attributes hidden)
    }

Plan: 2 to add, 0 to change, 2 to destroy.
```

読み方：`-/+` は「壊して作り直す（replace）」、`~` は属性の変更、`# forces replacement` はその変更が作り直しを強いるという印。**適用する前に、何が壊れるかを人が確認できる**ことが IaC の利点の一つ。`-detailed-exitcode` を付けると、差分なしで 0、エラーで 1、差分ありで 2 を返す（実行で確認。CI の判定に使える）。

---

## 4. マルチクラウド・ハイブリッドクラウド・サービス非依存（1c）

| 用語 | 意味 | Terraform での扱い |
| --- | --- | --- |
| **マルチクラウド** | 複数のクラウド事業者を併用する | 複数のプロバイダーを 1 つの構成で使える |
| **ハイブリッドクラウド** | オンプレミス（自社の設備）とクラウドを組み合わせる | オンプレ向けのプロバイダー（仮想化基盤など）と、クラウドのプロバイダーを同じワークフローで使える |
| **サービス非依存（service-agnostic）** | インフラだけでなく DNS・監視・SaaS・認証基盤など、API を持つものを同じ書き方で扱う | API を持つサービスなら、プロバイダーがあれば対象にできる |

大事な区別がある。

- Terraform が **共通にするのは書き方とワークフロー**（`resource` ブロック・`init`/`plan`/`apply`・状態）。
- **リソースの種類や引数は、プロバイダーごとに違う**。「AWS 用の記述をそのまま別のクラウドに流用できる」わけではない。クラウドごとの差異は書き直しになる。
- Terraform 本体は特定のクラウドを知らない。**プロバイダー（プラグイン）が API とのやりとりを担当する**。

下の例は、1 つの構成で 2 つのプロバイダー（`random` と `local`）を使う（実行）。クラウドでなくても、書き方は同じ。

```hcl
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}
```

```text
$ terraform init
...
- Finding hashicorp/local versions matching "~> 2.5"...
- Finding hashicorp/random versions matching "~> 3.6"...
- Installing hashicorp/local v2.9.1...
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
```

### 依存を整理するグラフ

リソースを 6 つ作った構成に対して `terraform graph` を実行した出力の抜粋（実行）。矢印は「左は右に依存する」。

```text
$ terraform graph
digraph G {
  rankdir = "RL";
  ...
  "terraform_data.explicit" -> "terraform_data.base";
  "terraform_data.follower" -> "terraform_data.base";
  "terraform_data.implicit" -> "terraform_data.base";
}
```

`terraform graph` は DOT 形式で出る（Graphviz で図にできる）。

---

## 5. Terraform の位置づけ：版とライセンス

- 試験は **Terraform 1.12** を対象にする。構文や挙動の説明も 1.12 を基準にしてよい。ただし現行版（1.17）で追加された機能が実際の運用では出てくる。各章に差を書く。
- Terraform 本体（1.6.0 以降）とそのドキュメントのソースは **Business Source License 1.1**（自由なライセンスではない）。この教材は、ドキュメントを事実の出典としてだけ使い、文は写していない。詳細は `sources/SOURCES.md`。

〔補足〕本体のライセンスが BSL になった経緯や、フォークの OpenTofu との差は、この教材では扱わない（試験の範囲外で、確認も取っていない）。

---

## 6. 判断の型

| 状況 | 考え方 |
| --- | --- |
| 「どう作るか」と「どうなっていてほしいか」のどちらを書くか | Terraform は後者。作る順序はツールが決める |
| 手作業で変えてしまった | 構成が正。`plan` で差分を見て、構成に合わせるか、構成のほうを直す |
| 複数のクラウドを使う | プロバイダーを複数宣言。書き方は共通でも、リソースの定義はクラウドごとに書く |
| 環境（開発・本番）を増やす | 同じ構成を変数・ワークスペース・モジュールで使い回す（4〜6 章） |
| 変更が怖い | `plan` を読む。`-/+`（作り直し）と `# forces replacement` を見つける |

## 7. 落としやすい点

- **「Terraform はクラウドを問わずコードが共通」と言い切らない**：共通なのはワークフローと書き方。リソースの種類・引数はプロバイダー依存。
- **宣言的 = 何もしなくても自動で直る、ではない**：Terraform は `plan`/`apply` を実行したときに差を直す。常時監視するツールではない（HCP Terraform のヘルスチェックなどは別の機能。8 章）。
- **Terraform は「状態」を持つ**：現実だけを見るのではなく、状態との対応で動く。状態を失うと管理できなくなる（6 章）。
- **plan は変更しない**：承認前に何も変わらない（ただし、`plan` は現実を読むので、プロバイダーが API を呼ぶ）。
- **IaC の利点は運用で決まる**：コンソールで直接変更を続けると、再現性も差分の意味も失われる。

---

## 8. 事実 → 根拠（URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 試験は Terraform Associate (004)、対象版は Terraform 1.12、形式は Online Proctored の択一系、1 時間、英語、有効期間 2 年 | https://developer.hashicorp.com/certifications/terraform-associate |
| Exam Content List 004：目標 1〜8 と項目（1a〜8d）。«Tests on Terraform version 1.12» | https://developer.hashicorp.com/terraform/tutorials/certification-004/associate-review-004 |
| Terraform は IaC ツール。Write・Plan・Apply の 3 段階。プロバイダーで複数のサービスを扱う。構成は宣言的。依存関係のグラフを作り、独立したものは並列に処理する。状態が実環境との対応表になる | https://developer.hashicorp.com/terraform/intro |
| plan は変更せず差分を示し、保存して apply できる。destroy は現在のディレクトリとワークスペースが管理するものを全部消す | https://developer.hashicorp.com/terraform/cli/run |
| 状態が必要な理由（現実との対応・メタデータ・性能・共有） | https://developer.hashicorp.com/terraform/language/state/purpose |
| 適用後の `plan` が «No changes»、変数の変更で `-/+`・`forces replacement`、`-detailed-exitcode` | 実行（Terraform 1.12.2、`local` 2.9.1・`random` 3.9.1） |
| `terraform graph` は DOT 形式で依存を出す | 実行（同上） |
| 本体（1.6.0 以降）とドキュメントのソースは BSL 1.1 | https://github.com/hashicorp/terraform/blob/main/LICENSE ・ https://github.com/hashicorp/web-unified-docs/blob/main/LICENSE |
| 実行環境（イメージの digest と版） | `logs/work/2026-12-11-add-terraform.md` |
