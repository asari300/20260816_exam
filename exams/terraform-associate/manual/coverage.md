# Exam Content List 004 と理論書の対応

出典：HashiCorp「Terraform Associate (004) Exam Content List」（https://developer.hashicorp.com/terraform/tutorials/certification-004/associate-review-004 、取得日 2026-12-11）。
**項目の文言は写さず、自分の言葉に言い換えた**（番号 1a〜8d は公式のまま）。**公式は出題の比率を公表していない**ので、配点の列は無い。
「カード」列は、その項目を問うカードの ID（Z＝穴埋め、S＝択一）。カード担当が埋める。**37 項目すべてが 1 枚以上で覆われること**を確かめる。

「003 からの新規」は、review ページが «Four new topics» として挙げる 4 項目（4f・4g・4h・8c）。

| 目標 | 項目 | 言い換え | 理論書の節 | 003 からの新規 | カード |
| --- | --- | --- | --- | --- | --- |
| 1 IaC と Terraform | 1a | IaC とは何かを説明する | 01 章 1・2 | | S-IAC-001 S-IAC-002 S-IAC-008 Z-IAC-001 Z-IAC-002 Z-IAC-003 Z-IAC-004 Z-IAC-005 |
| 1 IaC と Terraform | 1b | IaC の方式の利点を述べる | 01 章 3 | | S-IAC-003 S-IAC-004 Z-IAC-006 |
| 1 IaC と Terraform | 1c | マルチクラウド・ハイブリッド・サービス非依存の運用を Terraform がどう扱うか | 01 章 4 | | S-IAC-005 S-IAC-006 S-IAC-007 Z-IAC-007 |
| 2 基礎 | 2a | プロバイダーを入れ、版を管理する | 02 章 1・2 | | S-FND-001 S-FND-002 S-FND-003 S-FND-004 S-FND-009 S-FND-010 S-FND-011 S-FND-012 Z-FND-001 Z-FND-002 Z-FND-003 Z-FND-004 Z-FND-005 Z-FND-013 |
| 2 基礎 | 2b | Terraform がプロバイダーをどう使うか | 02 章 3 | | S-FND-006 Z-FND-011 Z-FND-012 |
| 2 基礎 | 2c | 複数のプロバイダーで構成を書く | 02 章 4 | | S-FND-005 Z-FND-006 Z-FND-007 |
| 2 基礎 | 2d | Terraform が状態をどう使い管理するか | 02 章 5 | | S-FND-007 S-FND-008 Z-FND-008 Z-FND-009 Z-FND-010 |
| 3 基本ワークフロー | 3a | ワークフローを説明する | 03 章 1 | | Z-WFL-021 |
| 3 基本ワークフロー | 3b | 作業ディレクトリを初期化する | 03 章 2 | | S-WFL-001 S-WFL-018 Z-WFL-001 Z-WFL-002 Z-WFL-014 |
| 3 基本ワークフロー | 3c | 構成を検証する | 03 章 3 | | S-WFL-002 S-WFL-003 S-WFL-004 Z-WFL-008 Z-WFL-015 |
| 3 基本ワークフロー | 3d | 実行計画を作って確認する | 03 章 4 | | S-WFL-005 S-WFL-006 S-WFL-007 S-WFL-014 S-WFL-015 S-WFL-017 S-WFL-019 Z-WFL-003 Z-WFL-004 Z-WFL-005 Z-WFL-010 Z-WFL-011 Z-WFL-012 Z-WFL-018 Z-WFL-019 Z-WFL-020 |
| 3 基本ワークフロー | 3e | 変更を適用する | 03 章 5 | | S-WFL-008 S-WFL-009 S-WFL-016 Z-WFL-013 |
| 3 基本ワークフロー | 3f | 管理下のインフラを破棄する | 03 章 6 | | S-WFL-010 S-WFL-011 S-WFL-020 Z-WFL-009 |
| 3 基本ワークフロー | 3g | 書式とスタイルを整える | 03 章 7 | | S-WFL-012 S-WFL-013 Z-WFL-006 Z-WFL-007 Z-WFL-016 Z-WFL-017 |
| 4 構成 | 4a | `resource` と `data` を使い分ける | 04 章 1 | | S-CFG-001 S-CFG-002 Z-CFG-001 Z-CFG-002 |
| 4 構成 | 4b | 属性を参照し、リソース間を参照でつなぐ | 04 章 2 | | S-CFG-003 S-CFG-004 Z-CFG-003 Z-CFG-004 Z-CFG-005 Z-CFG-006 |
| 4 構成 | 4c | 変数と出力を使う | 04 章 3 | | S-CFG-005 S-CFG-006 S-CFG-007 S-CFG-008 S-CFG-009 Z-CFG-007 Z-CFG-008 Z-CFG-009 Z-CFG-010 Z-CFG-011 |
| 4 構成 | 4d | 複合型を理解して使う | 04 章 4 | | S-CFG-010 S-CFG-011 S-CFG-012 S-CFG-013 Z-CFG-012 Z-CFG-013 Z-CFG-014 |
| 4 構成 | 4e | 式と関数で動的な構成を書く | 04 章 5 | | S-CFG-014 S-CFG-015 S-CFG-016 S-CFG-017 S-CFG-018 S-CFG-019 Z-CFG-015 Z-CFG-016 Z-CFG-017 Z-CFG-018 |
| 4 構成 | 4f | リソースの依存関係を定義する（`depends_on`・`create_before_destroy` を含む） | 04 章 6 | ○ | S-CFG-020 S-CFG-021 S-CFG-022 S-CFG-023 S-CFG-024 Z-CFG-019 Z-CFG-020 Z-CFG-021 Z-CFG-022 Z-CFG-023 |
| 4 構成 | 4g | カスタム条件で構成を検証する | 04 章 7 | ○ | S-CFG-025 S-CFG-026 S-CFG-027 Z-CFG-024 Z-CFG-025 Z-CFG-026 |
| 4 構成 | 4h | 機密情報の扱いの作法（Vault による秘密管理、ephemeral な値・書き込み専用の引数を含む） | 04 章 8 | ○ | S-CFG-028 S-CFG-029 S-CFG-030 Z-CFG-027 Z-CFG-028 Z-CFG-029 Z-CFG-030 |
| 5 モジュール | 5a | モジュールの取得元（source）を説明する | 05 章 2 | | S-MOD-001 S-MOD-002 S-MOD-003 Z-MOD-001 Z-MOD-002 Z-MOD-003 Z-MOD-004 |
| 5 モジュール | 5b | モジュール内の変数のスコープを説明する | 05 章 3 | | S-MOD-004 S-MOD-005 S-MOD-006 Z-MOD-005 Z-MOD-006 |
| 5 モジュール | 5c | 構成の中でモジュールを使う | 05 章 1・4 | | S-MOD-007 S-MOD-008 S-MOD-009 Z-MOD-007 Z-MOD-008 Z-MOD-009 Z-MOD-010 |
| 5 モジュール | 5d | モジュールの版を管理する | 05 章 5 | | S-MOD-010 Z-MOD-011 |
| 6 状態の管理 | 6a | ローカルバックエンドを説明する | 06 章 1 | | S-STA-001 S-STA-002 S-STA-003 Z-STA-001 Z-STA-002 Z-STA-003 Z-STA-004 Z-STA-005 |
| 6 状態の管理 | 6b | 状態のロックを説明する | 06 章 2 | | S-STA-004 S-STA-005 S-STA-006 S-STA-007 Z-STA-006 Z-STA-007 Z-STA-008 |
| 6 状態の管理 | 6c | `backend` ブロックでリモート状態を設定する | 06 章 3 | | S-STA-008 S-STA-009 S-STA-010 S-STA-011 S-STA-012 Z-STA-009 Z-STA-010 Z-STA-011 |
| 6 状態の管理 | 6d | リソースのドリフトと状態を管理する | 06 章 4・5 | | S-STA-013 S-STA-014 Z-STA-012 Z-STA-013 Z-STA-014 |
| 7 インフラの維持 | 7a | 既存のインフラを取り込む（import） | 07 章 1 | | S-MNT-001 S-MNT-002 S-MNT-003 S-MNT-004 Z-MNT-001 |
| 7 インフラの維持 | 7b | CLI で状態を調べる | 07 章 2 | | S-MNT-005 S-MNT-006 S-MNT-007 S-MNT-008 Z-MNT-002 Z-MNT-003 Z-MNT-004 Z-MNT-005 Z-MNT-006 Z-MNT-007 |
| 7 インフラの維持 | 7c | 詳細ログをいつ・どう使うか | 07 章 3 | | S-MNT-009 S-MNT-010 Z-MNT-008 Z-MNT-009 Z-MNT-010 |
| 8 HCP Terraform | 8a | HCP Terraform でインフラを作る | 08 章 1・2 | | S-HCP-001 S-HCP-002 S-HCP-003 Z-HCP-001 Z-HCP-002 Z-HCP-003 |
| 8 HCP Terraform | 8b | 協調とガバナンスの機能を説明する | 08 章 4 | | S-HCP-006 S-HCP-007 S-HCP-008 S-HCP-010 Z-HCP-004 Z-HCP-005 Z-HCP-006 Z-HCP-007 |
| 8 HCP Terraform | 8c | ワークスペースとプロジェクトの整理と使い方 | 08 章 3 | ○ | S-HCP-004 S-HCP-005 Z-HCP-008 |
| 8 HCP Terraform | 8d | HCP Terraform の連携を設定・利用する | 08 章 1・5 | | S-HCP-009 S-HCP-011 Z-HCP-009 Z-HCP-010 Z-HCP-011 |

## カードにしてはいけないもの

理論書で〔補足〕を付けた事項。確認できなかった（出典が取れない・実行できない）ため。

- 02 章：1.13 で「制約に合う版が 1 つでもあれば init が止まらない」（変更履歴の要約のみ）／状態の互換性の方針
- 04 章：`lifecycle` の `action_trigger`（1.14）／書き込み専用の引数の実行結果（実行環境に対応するプロバイダーが無い）／Vault プロバイダーの ephemeral リソースの有無と対応版
- 05 章：`//` によるサブディレクトリ指定など `source` の詳細な書式／HTTP・S3・GCS・Mercurial の書式
- 06 章：CLI ワークスペースと別構成の使い分けに関する公式の見解／`use_lockfile` が導入された版
- 07 章：`import` ブロックの `for_each`・モジュール内での利用の対応版／`removed` ブロックと `lifecycle` の `destroy = false` の対応版／設定の生成の警告が 1.17.3 でどうなるか
- 08 章：run task の詳細／契約による機能の差／画面の表示名（章全体が実行していない公式ドキュメントの要約）

## 実行で確かめた版の差（1.12.2 と 1.17.3）

| 事項 | 1.12.2 | 1.17.3 |
| --- | --- | --- |
| `terraform state show -json` | 使えない（`flag provided but not defined: -json`） | 使える |
| `terraform workspace list -json` | 使えない | 使える |
| `terraform console -scope=...` | 使えない | 使える（モジュールの指定が正しいとき） |
| `terraform plan -minimal-refresh` | 使えない | 使える |
| `convert("5", number)` | エラー | `5` |
| `variable` の `deprecated` 引数 | 使えない | 使える |
| `module` の `source` に変数 | 使えない（`const` 引数も不可） | `const = true` の変数なら使える |
| `terraform init` の出力 | `Reusing previous version of ...` | `Reusing version 3.9.1 of ...` |

試験の対象は 1.12。**カードは 1.12 の挙動を基準にし、1.13 以降の機能は設問に「1.17 では」と書くか、作らない**。
