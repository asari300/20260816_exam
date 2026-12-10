# 出典 (SOURCES)

HashiCorp Certified: Terraform Associate (004) の **公式の出題範囲（Exam Content List）** に沿った学習セット。

- 出題範囲: https://developer.hashicorp.com/terraform/tutorials/certification-004/associate-review-004
  （試験の概要ページ https://developer.hashicorp.com/certifications/terraform-associate からリンクされる。2026-12-11 に読んだ）。
  目標 1〜8 とその項目（1a〜8d、計 37 項目）が載っている。ページは «Tests on Terraform version 1.12» と書く。
  概要ページは «Version tested: Terraform 1.12» と書く。
- **重みは公表されていない**（どちらのページにも比率の記載が無い）。そのため分野に weight を付けていない。
- 取得物は保存していない。`sources/pdf/` は空で、`.gitignore` してある。
  **`examkit fetch` はこの試験では実行しない**（エンジンの取得処理はブラウザの User-Agent を名乗るため。
  自動アクセスは正直な名乗りでだけ行うと決めたので、ページは WebFetch で読んだ）。SOURCES.md は手で書いてある。

**利用条件・商標**

- **Terraform のドキュメントは Business Source License 1.1（BSL）**。ソースリポジトリ
  https://github.com/hashicorp/web-unified-docs の LICENSE（取得日 2026-12-11）は、Licensor が IBM、
  Change Date は公開から 4 年後、Change License は MPL 2.0。Additional Use Grant は本番利用を認める一方、
  有償版と競合する hosted／embedded の提供を除く。CC のような自由なライセンスではない。
  Terraform 本体（https://github.com/hashicorp/terraform 、1.6.0 以降）も BSL 1.1。
- したがってこの教材は、ドキュメントを **事実の出典としてだけ** 使う。文は写さず、すべて自分の言葉で書き、
  ドキュメントの保存物はリポジトリに置かない。出典は各章末の表に URL で示す。
- **商標**: HashiCorp の商標ポリシー（https://www.hashicorp.com/trademark-policy ）は、第三者が商標を使えるのは
  HashiCorp とその製品を指すときだけで、正確で誤解を招かないこと、必要以上に目立たせないこと、
  承認や推薦を主張しないこと、ロゴは許諾なく使わないことを求める。この教材は名称（Terraform・HCP Terraform・HashiCorp Vault など）を
  製品を指すためだけに使い、ロゴは使わない。**HashiCorp とは無関係の非公式の学習教材で、公式の承認を受けていない。**
  Terraform と HashiCorp は HashiCorp, Inc. の商標。
- **守秘**: 受験者向けの試験規約（https://hashicorp-certifications.zendesk.com/hc/en-us/articles/26234761626125 ）は
  自動アクセスが 403 で拒否されたので読めていない（回避していない）。内容は分からないが、一般に受験で見た問題を開示してはならない。
  本教材は **公式サンプル問題も受験で見た問題も、探していないし使っていない**。問題はすべて原稿のオリジナル。
- 理論の事実は、公式ドキュメント（https://developer.hashicorp.com/terraform/docs 、https://developer.hashicorp.com/terraform/language ）と、
  **実際に実行した結果**（rootless podman、公式イメージ hashicorp/terraform の digest 固定）に基づく。
  HCP Terraform の章は実行できないので、公式ドキュメントの記載に基づく概念の説明だけで、価格・プラン名・画面の表示名は書かない。
- 用途: 個人の学習用。

| ファイル | サイズ | 取得日 | 内容 | URL |
| --- | ---: | --- | --- | --- |
| `terraform_associate_page.html` | （保存せず） | 2026-12-11 | 試験の概要ページ（版 004・対象 Terraform 1.12・形式・時間・言語・有効期間）。事実の確認だけに使った。保存物なし。 | https://developer.hashicorp.com/certifications/terraform-associate |
| `associate_review_004.html` | （保存せず） | 2026-12-11 | Exam Content List 004（目標 1〜8 と項目）。項目の文言は写さず言い換えた。保存物なし。 | https://developer.hashicorp.com/terraform/tutorials/certification-004/associate-review-004 |

## 注記

- 対象の版: Exam Content List 004 が «Tests on Terraform version 1.12»。この教材は Terraform 1.12.2（1.12 系の最終パッチ）と
  現行の 1.17.3（2026-12-11 時点で公式イメージの最新）の両方で実行し、差があれば章中に書く。
- 003 からの変更（review ページ）: 項目 4f（depends_on と create_before_destroy のライフサイクル規則）・4g（カスタム条件による検証）・
  4h（一時的な値と書き込み専用引数）・8c（HCP Terraform のワークスペースとプロジェクト）が新規。
- 問題数・合格点は公式ページに記載が無く、確認できなかった。
