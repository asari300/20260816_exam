# add-terraform

| | |
| --- | --- |
| 日付 | 2026-12-11 |
| ブランチ | `feature/add-terraform` |
| worktree | `.git-worktree/add-terraform` |
| 対象の試験 | `terraform-associate`（HashiCorp Certified: Terraform Associate (004)、`kind: syllabus`、公式の Exam Content List 準拠） |
| セッション記録 | 締めの手順で `logs/sessions/` にコピーする（未実施。この作業は呼び出し元が締める） |

## 依頼

Terraform Associate (004) の理論書（日本語・8 章）と exam.yaml・出典メモ・出題範囲の対応表を作る。カード（約 230 枚）は別の担当が後で書く。
エンジン（`src/`）は変えない。`examkit build` は走らせない。理論の事実は、Terraform を実際に動かして確かめる。

## 決めたこと

- **分野は公式の目標 1〜8（8 つ）、1 目標 1 章**。項目（1a〜8d、計 37）は章の節にした。章のファイル名は `01-iac`〜`08-hcp`。
- **対象版**: 公式の試験ページが «Version tested: Terraform 1.12»、review ページが «Tests on Terraform version 1.12»。実行は **1.12.2（1.12 系の最終パッチ）** を基準にし、**現行の 1.17.3**（2026-12-11 時点の公式イメージの最新タグ）でも同じ構成を動かして差を調べた。
- **weight は付けない**。エンジンの `field_weight` は `weight` があれば «出題分野と比率» としてトップページに載せる（`steps/theory.py` の `weights_html`。`scope: own` の場合だけ見出しが «分野の配分（カード枚数の目安）» になる）。公式は比率を公表していないので、付けると公式の比率に見える。**カード枚数の目安はこのログの表に置く**。
- **`scope: own` にしない**（公式の出題範囲に準拠するため）。
- **取得物は保存しない・`examkit fetch` は実行しない**。エンジンの `fetch.py` は `Mozilla/5.0 … Chrome/126.0` というブラウザの User-Agent を名乗る。「ブラウザの UA を使わない」という条件に反するので、公式ページは WebFetch（自動アクセスだと名乗る）で読み、SOURCES.md は exam.yaml の記載から手で作った（`sources/pdf/` は空。`.gitignore` 済み）。**将来 `examkit fetch --exam terraform-associate` を実行すると SOURCES.md が上書きされ、ブラウザの UA で取得する**ので、実行しないこと。
- **ライセンス**: Terraform 本体（1.6.0 以降）とドキュメントのソース（hashicorp/web-unified-docs）は Business Source License 1.1（Licensor: IBM、Change License: MPL 2.0）。自由なライセンスではないので、ドキュメントは事実の出典としてだけ使い、文は写さず、保存物もコミットしない。商標ポリシーは、製品名を製品を指すときだけ使うこと・承認や推薦を主張しないこと・ロゴは許諾なく使わないことを求める。ロゴは使わず、非公式の学習教材と明記した（exam.yaml の provenance）。
- **公式サンプル問題・受験者向けの試験規約は探していない・読んでいない**。試験規約（Zendesk の KB）は URL がページに載っていたので WebFetch したが、**403 で拒否**され、回避していない（内容は不明）。
- **実行環境**: 公式 `hashicorp/terraform` イメージを digest で固定し、rootless podman で 1 本ずつ実行。条件と使ったものは下の表。
- **HCP Terraform（8 章）は実行しない**。公式ドキュメントの本文で確かめた概念だけにし、価格・契約の種類・画面の表示名は書かない。run task は変数のページが名前に触れるだけで、詳細のページ（404）が取れなかったので〔補足〕。
- **確認できないことは〔補足〕**。本文に付け、coverage.md の末尾に一覧した。**カードにしてはいけない**。
- **変更履歴の要約**は、それ自体を要約モデルが通している。そこから得た機能（1.13〜1.17 の項目）は、**実行で確かめたものだけ**を事実として書き、確かめていないものは〔補足〕にした。

## 実行環境（再現できる粒度）

| 項目 | 内容 |
| --- | --- |
| イメージ（試験の対象版） | `docker.io/hashicorp/terraform@sha256:c4b30ae05e403a45b212608872339aa7bb335ff864208ddb73f4bf1875adcd1c`（タグ 1.12.2、`Terraform v1.12.2 on linux_amd64`） |
| イメージ（現行版） | `docker.io/hashicorp/terraform@sha256:3126d09a7adae832964b36a88738fa21e862b4dfd3a6ee3616782c02747f17b9`（タグ 1.17.3、`Terraform v1.17.3 on linux_amd64`） |
| 実行 | `podman run -i --rm --memory=512m`。`--privileged`・`--cap-add`・ポート公開なし。同時に動かしたのは 1 本だけ（ロックの実験だけ、1 つのコンテナーの中で `sh -c` から terraform を 2 つ動かした）。マウントは `/tmp/claude-1000/s/351283552535/scratchpad/terraform/w/<作業名>`（作業ディレクトリ）と、プロバイダーのキャッシュ用の `…/terraform/cache`。**ホストには何も入れていない**。ほかのコンテナーには触れていない（実行中に別の gcc のコンテナーが見えたが、触れていない） |
| ネットワーク | コンテナーの中のネットワークは、プロバイダーの取得（registry.terraform.io）にだけ使った |
| プロバイダー | `hashicorp/local` 2.9.1・`hashicorp/random` 3.9.1（比較のため 3.6.3 も）・`hashicorp/null` 3.3.2・`hashicorp/time` 0.14.2・`hashicorp/archive` 2.8.1。ビルトインの `terraform_data`・`terraform_remote_state`。**クラウドのアカウントも認証情報も使っていない**。`http` プロバイダーは使っていない（外部へ出ないため） |
| バックエンド | ローカルのみ（`backend "local"`、ワークスペース、`-backend-config`、移行） |
| 実行したこと | `init`（`-upgrade`・`-reconfigure`・`-migrate-state`・`-backend=false`）・`validate`（`-json`）・`fmt`（`-check -diff`・`-`）・`plan`（`-out`・`-var`・`-detailed-exitcode`・`-refresh-only`・`-replace`・`-destroy`・`-target`・`-generate-config-out`・`-lock-timeout`・`-lock=false`）・`apply`（保存した計画・stale・`-replace`・`-refresh-only`・失敗時）・`destroy`（`prevent_destroy`）・`state list/show/pull/mv/rm`・`show`・`output`（`-json`・`-raw`）・`import` ブロックと `terraform import`・`moved`・`removed`・`workspace new/list/select/delete`・`force-unlock`・`providers`・`providers lock`・`graph`・`taint`/`untaint`・`get`・`console`（約 45 式）・`TF_LOG`（INFO/DEBUG/TRACE/JSON/不正値）・`TF_LOG_PATH`・`TF_LOG_PROVIDER`・ロックファイル |
| 作業ディレクトリ | 19 個（ex1〜ex19。スクラッチパッド `/tmp/claude-1000/s/351283552535/scratchpad/terraform/w/`。コミットしていない） |

## 版の差（1.12.2 と 1.17.3、実行で確認）

`state show -json`・`workspace list -json`・`console -scope`・`plan -minimal-refresh`・`convert()`・`variable` の `deprecated` 引数・`module` の `source` に `const = true` の変数、が 1.17.3 で使え 1.12.2 で使えない。`init` の出力の言い回しが少し違う。それ以外（plan の読み方・ロック・import・moved/removed・ephemeral のエラー・lifecycle・validation・check・変数の優先順位）は同じだった。表は `manual/coverage.md`。

## やったこと

- `exams/terraform-associate/exam.yaml`、`sources/SOURCES.md`（手で作成）、`sources/.gitignore`、`content/theory/formulas.yaml`（空）
- 理論書 `content/theory/01-iac.md`〜`08-hcp.md`（下の表）、`README.md`・`00-formulas.md`（生成物）
- `manual/coverage.md`（37 項目 → 節。カード列は空。〔補足〕の一覧。版の差の表）
- この作業記録

| 章 | ファイル | 分野 | サイズ | 内容 |
| --- | --- | --- | ---: | --- |
| 1 | 01-iac.md | IaC と Terraform | 17.0 KB | 宣言的・利点・マルチクラウド・実行環境 |
| 2 | 02-fundamentals.md | 基礎（プロバイダーと状態） | 23.5 KB | required_providers・制約・ロックファイル・alias・状態 |
| 3 | 03-workflow.md | 基本ワークフロー | 22.9 KB | init・validate・plan・apply・destroy・fmt |
| 4 | 04-configuration.md | 構成 | 34.2 KB | resource/data・変数・型・式・依存・条件・機密情報 |
| 5 | 05-modules.md | モジュール | 19.1 KB | source・スコープ・呼び出し・版 |
| 6 | 06-state.md | 状態の管理 | 22.8 KB | ローカル・ロック・backend・移行・ドリフト |
| 7 | 07-maintain.md | インフラの維持 | 20.6 KB | import・state・moved/removed・TF_LOG |
| 8 | 08-hcp.md | HCP Terraform | 25.5 KB | 概念のみ（実行なし） |

4 章は目標 4 が 8 項目あり、約 22 KB に収まらず 34 KB になった（絞りきれなかった）。8 章は概念が多く 25 KB。

## 検証

- `uv run examkit theory --exam terraform-associate`：9 ページ（8 章 + 公式集）
- `uv run examkit validate --exam terraform-associate`：ERROR 0 / WARN 0（カードが無いので、カード由来の検査は対象が無い）
- `examkit build` は実行していない。生成物（`site/` `dist/` `reports/`）は消した。
- 事実の確認は、実行（章末の表に「実行」と書いた）と、公式ドキュメントの本文（URL を章末に）。

## カード担当への規則

### 元にするもの

1. **元にするのは理論書の本文と、章末の「事実 → 根拠」の事実だけ**。〔補足〕の付いた事項（`manual/coverage.md` の一覧）は使わない。
2. **公式サンプル問題・受験で見た問題を探さない・思い出さない・言い換えない**。問題は理論書の事実から作る。
3. **対象版は 1.12**。1.13 以降の機能は、設問に「Terraform 1.17 では」と書くか作らない。版の差の表は `manual/coverage.md`。003 から新規の項目は 4f・4g・4h・8c。
4. **8 章（HCP Terraform）は実行していない**。概念（何のための機能か）だけを問う。画面の表示名・価格・契約の種類・数値の上限（run trigger の 20 など）は問わない。
5. 分野名は exam.yaml の `fields` の文字列そのまま。`coverage.md` の「カード」列に ID を入れ、**37 項目すべてを 1 枚以上で覆う**。
6. 検証（`validate`・`resolve`）を通すこと。再解答は独立した解き手（問題文だけを見る）に回す。

### 書式（CLAUDE.md の 6・7 節に加えて。**実際に試して確かめた**）

- **`$` は 1 つのセル（表面・裏面・解説）に 1 つまで**。2 つ以上あると、その間が数式（`\( … \)`）として処理され、補間 `${var.a}-${var.b}` は壊れる。`var.a` のような記号は V120（意味が決まらない記号）のエラーにもなる。
- **穴埋めの空欄 `[[ ]]` は表面で `$…$`（数式）になる**。そのため、**空欄より前に `$` を 1 つ置くと、それが空欄の `$` と対になって表示が壊れる。しかも validate は何も言わない**。`${var.a}` のような補間は、**空欄より後ろに 1 つだけ**書く。コードブロック（行頭の ```）の中も同じ処理を受ける（コードブロックは数式を免除しない）。
- したがって**原則、カードに `$` を書かない**。補間の話題は「ドル記号と波括弧で囲む補間」と文で書くか、`var.a` の形の参照で問う。どうしても書くなら、そのセルに `$` を 1 つだけ（`$${x}`＝エスケープも、`$` を 2 つ続けて書くだけで 1 組と数える）。確認済み：`$${x}` は 1 つだけなら文字のまま出る。
- **`[[` は空欄の記号と衝突する**。`flatten([[1, 2], [3]])` のようなリストのリストは、択一では V122（空欄が 2 つ）、穴埋めでは `1, 2], [3` を答えとする空欄になり、**黙って壊れる**。**`[ [1, 2], [3] ]` のように括弧の間に空白を入れる**（確認済み）。コードブロックの中でも同じ。
- **選択肢の重複は、記号を除いた形で判定される**（V004）。`x-y`・`x y`・`xy` は重複になる。選択肢は記号の違いだけにしない。
- **理論書（`content/theory/*.md`）の V108**：同じ行に `$` が 2 つあり、その間に `<` か `>` があると ERROR（数式内の < >）。**コードブロックの中でも検査される**。`"${a} > ${b}"` のような行は避ける（HTML の表示自体は壊れない。誤検出）。また、ファイル全体で `$` を 2 つ続けて書く箇所が 2 つ以上あり、その間に `<` `>` があっても ERROR になる。理論書では、`$` を 2 つ続けた表記を使わず「ドル記号を 2 つ重ねる」と文で書いてある。
- 答えは一意に決まる語句にする：コマンド名（`terraform init`）・フラグ（`-lock=false`）・属性名（`create_before_destroy`）・ブロック名・ファイル名（`.terraform.lock.hcl`）・数値（終了コード 2・3）・演算子（`~>`）。空欄の直後に語を続けない。
- 別名がある語は `[[主|別名]]` で宣言する（例：`ephemeral` とその説明、`plan` の `-destroy`／`terraform destroy` のような**同じものの別の呼び名**だけ。違う概念を並べない）。
- 択一は `choice_label: letter`。解説は選択肢を **A〜D** か内容で指す（番号で指すと V119）。正答の位置を A〜D に均す。
- 設問に「Terraform 1.12 で」と必要に応じて書く（版で変わる事実：`source` に変数・`state show -json` など）。
- 誤答は **実在する Terraform の語**にする（`terraform_remote_state` に対する `tfe_outputs`、`-migrate-state` に対する `-reconfigure`、`depends_on` に対する `replace_triggered_by` など）。

### 枚数の目安（約 230 枚。穴埋めと択一を半々）

公式は比率を公表しないので、**項目数と内容の量**から決めた目安（weight ではない）。

| 目標 | 項目数 | 合計 | 択一 | 穴埋め |
| --- | ---: | ---: | ---: | ---: |
| 1 IaC と Terraform | 3 | 15 | 8 | 7 |
| 2 基礎（プロバイダーと状態） | 4 | 25 | 12 | 13 |
| 3 基本ワークフロー | 7 | 40 | 20 | 20 |
| 4 構成 | 8 | 60 | 30 | 30 |
| 5 モジュール | 4 | 20 | 10 | 10 |
| 6 状態の管理 | 4 | 28 | 14 | 14 |
| 7 インフラの維持 | 3 | 20 | 10 | 10 |
| 8 HCP Terraform | 4 | 22 | 11 | 11 |
| 合計 | 37 | 230 | 115 | 115 |

特に問いたい落とし穴（依頼にあったもの）：状態に秘密が入る・`terraform.tfstate` とリモートバックエンドとロック・`count` と `for_each` のキー・`depends_on` の乱用・暗黙と明示の依存・`lifecycle` の各引数・出力の `sensitive`（`-json`/`-raw` は平文）・`~>` と `.terraform.lock.hcl` と `-upgrade`・ドリフトと `-refresh-only`・`-target` は例外・`import` ブロックとコマンドの違い・モジュールの `source` と `version`（ローカルは不可、ロックされない）・変数の優先順位・`terraform_remote_state`。

## 残したこと・未解決

- `verify/` は空（再解答は別の担当）。
- README.md（リポジトリ直下）に試験の行を足していない（`main` への取り込み時にまとめて）。
- 4 章が 34 KB と大きい。必要なら 4a〜4c／4d〜4h に分けられるが、field（章）は目標単位としたので分けなかった。
- WebFetch は要約モデルを通る。URL とともに載せた事実は、要約が原文を言い換えている可能性がある。各章の事実のうち、実行で確かめられるものは確かめた。公式ドキュメントのみに頼る事実（HCP Terraform の章・Sentinel の強制レベル・S3 の `use_lockfile` と DynamoDB の非推奨・`ephemeral`/`_wo` の対応版）は、再確認する価値がある。
- 03 章のコマンド `terraform plan -parallelism` の既定 10 などは公式の plan のページの記載で、実行していない。
- 受験者向けの試験規約（Zendesk）は 403 で読めていない。試験の問題数と合格点は公式ページに記載が無く未確認。
- 使った公式ページのうち、アクセスを拒否されたもの：`https://hashicorp-certifications.zendesk.com/hc/en-us/articles/26234761626125`（HTTP 403）。404 だったもの：`…/cloud-docs/workspaces/run/run-tasks`・`…/cloud-docs/run-tasks`。

## カードの作成と理論書の読み直し（2026-12-11 続き）

- 理論書 8 章を、規則と例外の記述ごとに 1.12.2 で実行して読み直し、誤りを直した（コミット fece969）。第 8 章は公式ドキュメントの現行ページと突き合わせ、確認できなかった記述は削るか〔補足〕にした。
- カード 232 枚（択一 115・穴埋め 117）を `content/cards/mcq_cards.yaml` `cloze_cards.yaml` に作った。
  - 択一の 69 枚（60%）は構成か手順を示す状況の問題。正答と全誤答を 1.12.2 で実行して確かめた（Terraform を動かせない第 8 章のカードと、コマンド名・設定名を選ぶカードを除く）。第 8 章は公式ドキュメントの記載による（解説に明記）。
  - 正答の位置は A 29・B 28・C 29・D 29。正答だけが最長の択一は 21 枚（18%）、最短は 23 枚。
  - 37 項目すべてに 1 枚以上（`manual/coverage.md` のカード列）。最も少ないのは 3a・5d（各 1〜2 枚）。
- 決めたこと：誤答は、実際に起きうる思い違い（`-lock=false` と `-lock-timeout`、`-reconfigure` と `-migrate-state`、`terraform_remote_state` と `tfe_outputs` など）にした。選択肢の長さは、正答だけが長くならないよう誤答の側を補った。
- 〔補足〕の事項（1.13 の init の挙動・`action_trigger`・書き込み専用の引数の実行結果・`import` の `for_each`・lifecycle の `destroy = false` の対応版・run task・画面の表示名）はカードにしていない。
- 実行で見つけた追加の注意：`removed` の `lifecycle { destroy = false }` は 1.12.2 で使え、計画は「追跡を外すだけで削除しない」と出る（カードは挙動だけを問い、版は書かない）。
- 検証：`examkit theory`・`cards`・`validate` を `--exam terraform-associate` で実行し、ERROR 0 / WARN 0。TSV はコードのインデントを保ち、`< > & " { }` は正しく出る。生成物（site/dist/reports）は戻して、コミットしていない。
- 積み残し：`init -reconfigure` で 2 つ目のワークスペースがあると状態の移行を問われた現象は原因不明のままで、理論書にもカードにも入れていない。再解答（`verify/`）は未実施。

## 再解答（1 回目）と、カードの見直し（2026-12-11 続き）

- 独立した解き手（パックのみ・実行なし）の答えを `verify/cloze_answers.yaml` `verify/mcq_answers.yaml` にそのまま置いた（コミット 02aea7f）。突合の結果：択一は 114/115、穴埋めは 123/134 か所。不一致は S-WFL-017 と、Z-FND-005・Z-CFG-022・Z-STA-005/006/011・Z-HCP-001/005/006/009 の 11 か所。
- 不一致はすべて **書き直し（a）か別名の宣言（b）** で閉じた。裁定（c）は 0 件。書き直した/変えたカードの記録済みの答えは `verify/` から消した（再解答を回し直す）。
  - 別名（本当に同じものの別の呼び名）：`リモート|remote`・`ローカル|local`（実行モードの名前）、`hard mandatory|hard-mandatory`（Sentinel の強制レベルの表記）、`継続的な検証|継続的検証`、`投機的な計画|speculative plan|投機的プラン`、`.terraform/|.terraform`。
  - 書き直し：S-WFL-017（変数の既定値と plan の更新を選択肢で具体にした）、Z-CFG-022（実行すると replace_triggered_by はデータソースの参照も通ったので、`var.` と `local.` で始まる参照がエラーになる、と問う形にした）、Z-STA-005/006（言い回しが揺れる語を、コマンドとオプションの名前に替えた）。
- チェックリストに沿って 62 枚を直した。**1.12.2 で実行して確かめた**（作業ディレクトリは `scratchpad/terraform/w/p*〜x*`）。実行で決まったこと：
  - `force-unlock`（ローカルバックエンド）：`-force` なしは `Local state cannot be unlocked by another process`、`-force` ありは `Failed to unlock state: LocalState not locked`。どちらも失敗し、apply は最後まで成功した。S-STA-006 はこの出力に合わせた。
  - `TF_LOG_PATH` だけ：0 バイトのファイルができる（`TF_LOG=INFO` を足すと書かれる）。
  - `removed` ブロック（lifecycle なし）：`will be destroyed (because terraform_data.b is not in configuration)`。
  - data の `depends_on`：依存先が未適用なら `will be read during apply`、適用済みで変更なしなら plan の間に読まれる。S-CFG-002 は「まだ apply していない」と前提を書いた。
  - sensitive の出力：`terraform output` は `<sensitive>`、`terraform output token` は平文。モジュール経由でも、ルートの出力に `sensitive = true` が要る。
  - ephemeral：変数も通常の引数に渡すと `Invalid use of ephemeral value`。ルートの出力に `ephemeral = true` は `Ephemeral outputs are not allowed in context of a root module`。
  - データソースの結果は状態に平文で入る（`local_file` の data で確認。`sensitive()` で包んでも同じ）。
  - `replace_triggered_by` は `var.`・`local.` を `Only resources, count.index, and each.key may be used` で拒否。データソースの参照は通った。
  - `workspace delete default` は `cannot delete default state`（`-force` でも）。destroy は他のワークスペースにも、自分のワークスペース自体にも触れない。
  - `import` の取り込み先に `terraform_data` が使え、任意の文字列を id にできる（random の id の書式に頼らずに済む）。
- 出題範囲外・些末として置き換えたもの：Vault の環境変数（Z-CFG-028・S-CFG-030 の旧版）・動的な認証情報（Z-CFG-029 旧版）・書き込み専用の対応版（Z-CFG-030 旧版）・S3 の `.tflock` と `encrypt`（Z-STA-008・010 旧版）・ロックファイルのハッシュ接頭辞（Z-FND-005 旧版・S-FND-012 旧版）・`-parallelism`（Z-WFL-018 旧版）・`~` の記号（Z-WFL-011 旧版）・archive プロバイダーの `source`（S-CFG-018 旧版）・`tfe_outputs`（S-HCP-010 旧版）。S3 のカードは S-STA-007（`use_lockfile` と `dynamodb_table`）の 1 枚だけにし、解説に「公式ドキュメントの記載による」と書いた。S-CFG-028（ephemeral のリソースを通常の引数に渡すとエラー）は 8.2 節の実行済みの記述で、〔補足〕ではないので残した。S-HCP-010 は coverage.md の 8d から 8b に移した。
- 答えが探しやすかった択一（S-FND-008・S-WFL-019・S-STA-003・S-IAC-007・S-HCP-004/005/009・S-IAC-001・S-WFL-005）は、選択肢を同じ形・同じ具体さにそろえた。易しすぎたもの（S-CFG-007・S-WFL-010・S-FND-009/011、穴埋め 11 枚）は、もう一段進んだ問いに替えた。正答の位置は A 29・B 29・C 28・D 29。
- 検証：`theory`・`cards`・`validate`（ERROR 0 / WARN 0）・`resolve`（択一 86/86 一致・未解答 29、穴埋め 98/98 か所一致・未解答 32 問）。`build` は走らせていない。生成物は戻した。

## 再解答（2 回目）（2026-12-11 続き）

- 書き換え後に別の解き手（パックのみ・実行なし）が解き直した答え（穴埋め 32 問・択一 29 問）を `verify/` にそのまま置いた。裁定も原稿の変更もしていない。
- 突合：択一 115/115 一致、穴埋め 134/136 か所一致、未解決 2（Z-HCP-006 の空欄 1・2 を `drift detection`・`continuous validation` と英語で答えた。設問は言語を指定していない。原稿の答えは `ドリフト検出`・`継続的な検証|継続的検証`）。未解答 0。
- 状態は「再解答の突合中」。Z-HCP-006 は、設問に言語の指定を足すか、別名として `drift detection`・`continuous validation` を宣言するかを決めてから閉じる（この回では決めていない）。
- `main` との差は無く（`git merge main` は Already up to date）、README.md に試験の行を足した（35 試験目）。Anki のモデル ID・guid_namespace は 35 試験で重複なし。

## Z-HCP-006 の別名を宣言して突合を閉じる（2026-12-11 続き）

- 決めたこと：設問に言語の指定を足すのではなく、別名の宣言で閉じた（裁定ではない）。`drift detection` と `continuous validation` は、HCP Terraform の公式ドキュメント（https://developer.hashicorp.com/terraform/cloud-docs/workspaces/health）が同じ機能の名前として使っている英語表記で、「Drift detection determines whether your real-world infrastructure matches your Terraform configuration.」「Continuous validation determines whether custom conditions in the workspace's configuration continue to pass...」と書かれている。別の概念ではないので、CLAUDE.md 6 節の「実際に呼び名が複数ある」条件を満たす。
- やったこと：`content/cards/cloze_cards.yaml` の Z-HCP-006 を `[[ドリフト検出|drift detection]]`・`[[継続的な検証|継続的検証|continuous validation]]` にした（日本語が正式名のまま）。`verify/` の記録は変えていない。README.md の試験の行を「完成」にした。
- 検証：`resolve` は択一 115/115 一致・未解答 0、穴埋め 136/136 か所一致・未解決 0・裁定済み 0・未解答 0。`theory`・`cards`（232 枚）・`validate` は ERROR 0 / WARN 0。`build` は走らせていない。生成物は戻した。
- 残したこと（未検証）：HCP Terraform の章（第 8 章）は公式ドキュメントだけによる（Terraform を動かして確かめていない）。S3 バックエンドのカード（S-STA-007）も公式ドキュメントの記載だけによる。積み残し：`init -reconfigure` で 2 つ目のワークスペースがあると状態の移行を問われた現象は原因不明のまま。
