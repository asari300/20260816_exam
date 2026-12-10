---
title: GitHub Actions と安全な運用（ワークフローの基本・秘密情報・権限・Dependabot）
order: 11
field: GitHub Actions と安全な運用
desc: ワークフローの構造とイベント、GITHUB_TOKEN と permissions、secrets と fork の PR、スクリプトインジェクションとアクションの固定、コミットした秘密は履歴に残ること、Dependabot の3つの機能、push protection
---

# GitHub Actions と安全な運用（ワークフローの基本・秘密情報・権限・Dependabot）

この章が終わると、次のことができる。

- ワークフローの YAML を読み、**どのイベントで・どこで・何が実行されるか**を説明できる。
- `GITHUB_TOKEN` の権限を `permissions` で絞る理由と、`secrets` が **fork 由来の PR に渡らない**ことを説明できる。
- スクリプトインジェクションやアクションの固定（SHA）といった **Actions 側の典型的な危険**を避けられる。
- **コミットしてしまった秘密は履歴に残る**ことを前提に、取るべき対応を言える。
- Dependabot の **アラート・セキュリティ更新・バージョン更新**の違いを説明できる。

教材全体での比重は **8%**（教材独自の配分）。

**根拠について**：10 章と同じく、GitHub の機能は **docs.github.com**（CC BY 4.0）を読んで自分の言葉でまとめたもので、**GitHub 上で実行していない**。YAML の例は **文書のキー名に基づいて自分で書いたもの**で、動作は確かめていない（YAML としての構文は PyYAML で読めることだけ確認した）。ページに書かれていなかった点は〔補足〕。**権限・既定値・上限・画面は、プランや時期で変わる**ので、この章は概念を中心にし、数値の上限や価格は扱わない。

---

## 1. Actions の構造

docs.github.com「Understanding GitHub Actions」が挙げる用語：

| 用語 | 意味 |
| --- | --- |
| **workflow** | 1つ以上の **job** からなる自動化の手順。YAML で定義し、イベント・手動・スケジュールで動く |
| **event** | リポジトリでの出来事（PR を開く、Issue を作る、push する）。workflow を起動する |
| **job** | **同じ runner で実行される step のまとまり** |
| **step** | job の中の1つの単位。**スクリプトを実行するか、アクションを使う** |
| **action** | 再利用できる、決まった処理のまとまり |
| **runner** | workflow を実行するサーバー。**1回に1つの job** を処理する |

- 定義の場所は **リポジトリの `.github/workflows/` の YAML ファイル**。複数置ける。
- **job は既定で並列**に動き、依存は無い。順番をつけるには job の **`needs`** を使う（依存先が終わるまで待つ）。
- **runner**：**GitHub がホストする runner**（Ubuntu・Windows・macOS。**実行ごとに新しい仮想マシン**）と、**self-hosted runner**（自前のサーバー）。

### 1-1. 例：最小の CI

```
name: ci
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: テストを実行
        run: |
          echo "テストを実行する"
```

（動作は未実行。キーは docs.github.com の「Workflow syntax」に基づく。）

- `name`：画面に出る名前（省略するとファイルのパス）。
- **`on`**：起動するイベント。ここでは **`pull_request`（既定の型 opened・synchronize・reopened）** と **`main` ブランチへの `push`**。
- **`permissions`**：このワークフロー全体の **`GITHUB_TOKEN` の権限**（2 節）。ここでは contents の読み取りだけ。
- `jobs.test.runs-on`：実行する runner。`steps` は上から順に実行される。
- **`uses: アクション@版`**：アクションを使う（ここでは `actions/checkout`：リポジトリを取り出す）。**`run:`** はシェルのコマンド。**step は `uses` か `run` のどちらか**〔補足：排他であることはこの根拠のページの抜粋では確認できていない。慣習として理解する〕。
- `env`：環境変数。**step → job → workflow の順に、近い方が優先**される。

### 1-2. 主なイベント

| イベント | 起動のしかた・注意（docs.github.com「Events that trigger workflows」） |
| --- | --- |
| **`push`** | ブランチやタグへの push（テンプレートからの作成でも）。`branches`・`tags`・`paths` などで絞れる。**既定ブランチ以外のファイルでも動く** |
| **`pull_request`** | 既定の型は **opened・synchronize・reopened**。**`GITHUB_REF` は `refs/pull/番号/merge`、`GITHUB_SHA` は «マージブランチ» の最新コミット**（＝取り込んだ後を模擬した状態でテストする）。**PR の head の最新コミットは `github.event.pull_request.head.sha`**。**衝突があると動かない** |
| **`pull_request_target`** | **base リポジトリの既定ブランチの文脈**で動く（マージ後の状態ではない）。**衝突があっても動く**。ラベル付けやコメントのような **fork からの PR への処置**向け。**PR のコードを実行する用途には使わない**（下の 3 節） |
| **`schedule`** | POSIX の cron（5つのフィールド。**既定は UTC**）。**既定ブランチの最新コミットだけ**で動く。混雑で遅れることがある |
| **`workflow_dispatch`** | **手動**で起動（入力を持てる）。**ファイルが既定ブランチにあること**が要る |
| **`workflow_call`** | 別のワークフローから **呼ばれる**（再利用可能なワークフロー） |
| **`workflow_run`** | 別のワークフローの終了などで起動。**既定ブランチの文脈**で動き、**起動元が使えなかった secrets や書き込みトークンも使える** |

- **`pull_request` と `pull_request_target` の違い**が最重要。前者は **マージ後を模した状態**で、fork 由来だと権限が絞られる。後者は **既定ブランチの文脈**で、**権限が強い**ぶん、**信頼できない PR のコードを取り込むと危険**。
- GITHUB_TOKEN が起こした操作は **原則として新しいワークフローを起動しない**（無限ループの防止。`workflow_dispatch` と `repository_dispatch` は例外）。

---

## 2. GITHUB_TOKEN と permissions

**`GITHUB_TOKEN`** は、**job ごとに GitHub が自動で作る認証トークン**（docs.github.com「GITHUB_TOKEN」）。

- **ワークフローのあるリポジトリに限定**され、**job が終わると使えなくなる**（GitHub ホストの runner では最大6時間）。
- workflow 内では **`github.token`** などで参照する。
- 権限は **`permissions` キー**で絞る。docs.github.com「Workflow syntax」の仕様：
  - 各項目（`contents`・`pull-requests` など）に **`read`／`write`／`none`**。`write` は `read` を含む。
  - **一部の項目を指定すると、指定しなかった項目はすべて `none` になる**。
  - `permissions: read-all`／`write-all`、**`permissions: {}`（すべて無効）**。
  - **既定（リポジトリ・組織の設定）→ workflow → job の順に上書き**される。job 単位で必要なものだけを足すのが **最小権限**。
  - **fork 由来の PR では、書き込み権限は読み取りに下げられる**（管理者が書き込みトークンを許可した場合を除く）。
- **リポジトリの設定**で、既定の権限を **制限（`contents` と `packages` の読み取りのみ）**か **許可（全項目の読み書き）**から選べる。**個人アカウントのリポジトリは制限が既定**。**組織のリポジトリは組織の設定を引き継ぐ**。→ **«既定は広い» と思い込まず、`permissions` を明示する**のが安全。
- **Actions が PR を作成・承認できるか**も設定で決まる（個人アカウントは既定で禁止）。

---

## 3. 秘密情報（secrets）と Actions の危険

### 3-1. secrets

**secrets は暗号化された値を、ワークフローから `secrets` コンテキストで使う**仕組み（docs.github.com「Using secrets in GitHub Actions」）。

| 項目 | 内容 |
| --- | --- |
| 範囲 | **リポジトリ**・**環境（environment）**・**組織**。組織の secrets はリポジトリのアクセス方針で制限できる |
| 参照 | `${{ secrets.名前 }}` を step の `with`／`env` に書く。**`if:` では直接参照できない**（job の環境変数に入れて判定する）。未設定は空文字列 |
| **fork 由来のワークフロー（`pull_request`）** | **`GITHUB_TOKEN` 以外の secrets は runner に渡されない**（`pull_request_target` は base 側の文脈で動き、`GITHUB_TOKEN` には fork 由来でも読み書きの権限が付く。workflow-syntax の `permissions` の記述）。**Dependabot が起こしたイベントのワークフローにも渡されない**（Dependabot の PR は fork の PR と同様に扱われる） |
| 再利用ワークフロー | **自動では渡らない**。**明示的に渡す** |
| ログ | **secrets はログで伏せられる**が、**加工した値（Base64 化・URL エンコードなど）は伏せられない**ことがあるので、**加工後の値も secret として登録する**。`::add-mask::値` で、secret ではない値も伏せ字にできる |
| コマンドライン | **secret をコマンドの引数に渡さない**（`ps` で他のユーザーに見える）。**環境変数か標準入力**を使う |

- **書き込み権限のある人は、リポジトリの secrets を読める**（ワークフローに書けるため）。環境（environment）に **必須レビュアー**を付けて、アクセスを絞れる（docs.github.com「Security hardening」）。
- **ログに secret が出たら、ログを削除して secret を更新（ローテーション）する**。
- **長期の資格情報の代わりに OIDC** で、クラウドの一時的な資格情報を使う（保存しない）。

### 3-2. 安全な書き方

docs.github.com「Security hardening for GitHub Actions」の要点。

| 危険 | 対策 |
| --- | --- |
| **スクリプトインジェクション**：`github.event.pull_request.title` のように **攻撃者が書ける文字列を `run:` の中に直接展開**すると、**シェルのコードとして解釈される** | 値を **中間の環境変数に入れて、シェル変数として参照**する（**ダブルクォートで囲む**）。または JavaScript のアクションに引数として渡す |
| **第三者のアクションのタグの移動・削除** | **フルレングスのコミット SHA で固定**（そのアクション自身のリポジトリのものか確認）。タグ固定は、信頼できる作者のときだけ |
| **`GITHUB_TOKEN` が強すぎる** | **既定を読み取りにし、必要な job にだけ権限を足す** |
| **`pull_request_target`／`workflow_run` で信頼できない PR のコードをチェックアウト** | **しない**。リポジトリが乗っ取られる恐れ。必要な場合だけ使い、特権の分離には `workflow_run` を検討 |
| **self-hosted runner** | **公開リポジトリでは使わない**（誰でも PR を出して runner に触れる）。**使い回しの runner は侵害が残りうる** |

**対策した形の例**（動作は未実行）：

```
name: safe-title
on: pull_request
permissions: {}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - name: タイトルを環境変数経由で扱う
        env:
          TITLE: ${{ github.event.pull_request.title }}
        run: 'echo "タイトル: $TITLE"'
```

- `permissions: {}` で **トークンの権限を全部落とし**、タイトルは **`env` に入れてから `$TITLE` として参照**している（`run` の中に `${{ … }}` を直接書かない）。
- YAML の注意：**`run:` の値の中に «`: `»（コロンとスペース）があると、引用符で囲まない限り YAML として壊れる**（上は全体を引用符で囲んだ。囲まない書き方は構文エラーになった）。

- 組織・リポジトリの設定で、**使えるアクションを制限**し（自組織・GitHub 製・Marketplace の認証済み作者・許可リスト）、**フルレングスの SHA での固定を必須にする**こともできる（docs.github.com「Managing GitHub Actions settings for a repository」）。

---

## 4. コミットした秘密は履歴に残る

**一度コミットした秘密（API キー・パスワード・トークン）は、後のコミットで消しても履歴に残る**。**clone した人も持つ**。手元で再現した。

```
$ git init -q -b main sec && cd sec
$ printf 'API_KEY=abc123-not-a-real-key\n' > .env; echo 'print(1)' > app.py; git add .; git commit -qm 'うっかり .env を入れた'
$ git rm -q --cached .env; echo .env > .gitignore; git add .gitignore; git commit -qm '.env を追跡から外す'
$ git status --short; ls -a | grep env
.env
$ git log --oneline -S'API_KEY'
a8a84bd .env を追跡から外す
4c442ae うっかり .env を入れた
$ git show HEAD~1:.env
API_KEY=abc123-not-a-real-key
$ git grep -n API_KEY $(git rev-list --all)
4c442aebb81ce51508ad9eb5913043ae74a5a950:.env:1:API_KEY=abc123-not-a-real-key
# 最新のコミットからは消えている（作業ツリーの .env は追跡外で残る）が、履歴には残っている。clone した人もこの履歴を持つ
$ cd .. && git clone -q sec sec-clone && git -C sec-clone log --oneline -S'API_KEY'
a8a84bd .env を追跡から外す
4c442ae うっかり .env を入れた
```

- 最新のコミットでは `.env` を追跡から外し `.gitignore` に入れた（2 章）が、**`git log -S` と `git show 古いコミット:.env` で、キーがそのまま読める**。**`git clone` した先にも、履歴ごと入っている**。
- **`.gitignore`・`git rm --cached`・通常の `revert` は、過去のコミットの中身を変えない**。
- **対応の順序**：
  1. **その秘密を直ちに失効させ、新しいものに差し替える（ローテーション）**。**履歴を書き換えても、すでに取得された・公開された秘密は取り戻せない**ので、これが最優先。
  2. 必要なら履歴から消す（`git filter-repo` などでの書き換え＝6 章の履歴の整理の延長。**全員が書き換え後の履歴に切り替える必要**があり、force push が要る）〔補足：`filter-repo` は実行していない〕。
  3. 再発防止：**push protection**（5 節）、コミット前のフック（9 章）。
- 秘密は **コードに書かず、secrets・環境変数・シークレット管理に置く**。

---

## 5. Dependabot と push protection

**依存するライブラリの脆弱性や古さを、自動で通知・更新する**機能。3つは別物（docs.github.com「Dependabot」の各ページ）。

| 機能 | 何をする | 有効にする |
| --- | --- | --- |
| **Dependabot alerts** | 依存関係グラフにある **依存に既知の脆弱性**があると **通知**する | リポジトリの設定（アラートが最初） |
| **Dependabot security updates** | アラートに対して、**修正済みの最小のバージョンへ上げる PR を自動で作る**（任意の機能。**アラートとは別に有効にする**）。**マージするとアラートが閉じる**。マニフェストやロックファイルに書かれた依存だけが対象 | リポジトリの設定（アラートと依存関係グラフが前提） |
| **Dependabot version updates** | **脆弱性の有無にかかわらず**、依存を **最新に保つ PR を作る** | **既定ではオフ**。**`dependabot.yml` をリポジトリに置くと有効** |

```
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
```

（未実行。書き方は文書の例とキー名に基づく。`package-ecosystem`・`directory`・`schedule` は更新の対象・場所・頻度を表す。）

- **security updates は «脆弱性だけ»、version updates は «常に最新に»**。混同しやすい。
- **GitHub Actions のアクション自体も、Dependabot の更新対象にできる**（上の例の `github-actions`）。固定した SHA を安全に更新する助けになる〔補足：バージョン更新でアクションを SHA 固定のまま更新できることは、この教材の根拠ページで確認していない。security updates が脆弱なアクションを更新できることはページに記載〕。
- **Dependabot が起こしたワークフローには secrets が渡らない**（3-1）。**Dependabot の PR のワークフローで secrets が必要なら、設定で別に用意する**〔補足：具体的な設定名は確認していない〕。

### 5-1. シークレットスキャンの push protection

- **push protection** は **«サポートされる種類の秘密を含む push を、リポジトリに届く前に止める»**（予防）。理由を表示し、**秘密を取り除いてからもう一度 push する**。**権限のある人は理由を付けて回避でき**、その場合はアラートが作られる。
- 秘密がすでにコミットされたあとに **検出して知らせる**（シークレットスキャンのアラート）のとは別の役割。
- **止められても、その秘密がすでに有効なら（過去に漏れていれば）失効が要る**（上の 4 節）〔補足：「失効が要る」はこの根拠ページの記述ではなく、4 節の考え方の延長〕。

---

## 6. 判断の型

| 状況 | どうする |
| --- | --- |
| PR のたびにテストを回したい | `on: pull_request`、`permissions: contents: read` |
| 手動で実行したい | `on: workflow_dispatch`（既定ブランチにファイルが要る） |
| 定期実行したい | `on: schedule`（UTC・既定ブランチ） |
| job の実行順を決めたい | `needs` |
| fork からの PR で secrets が使えない | **仕様**（`GITHUB_TOKEN` 以外は渡らない）。`pull_request_target` で回避しない |
| PR のタイトルやブランチ名を `run` で使う | **env に入れてから** `"$VAR"` で参照 |
| 第三者のアクションを使う | **フルレングスの SHA で固定**し、Dependabot で更新 |
| トークンの権限を絞りたい | `permissions:` を明示（`{}` から必要なものを足す） |
| 秘密をコミットした | **まず失効・差し替え**、必要なら履歴の書き換え |
| 依存の脆弱性を知りたい | **Dependabot alerts**（修正 PR まで自動なら security updates） |
| 依存を定期的に更新したい | **version updates**（`dependabot.yml`） |
| 秘密を push させたくない | **push protection**、コミット前フック |

## 7. 落としやすい点

1. **job は既定で並列**。順序は `needs`。
2. **`pull_request` と `pull_request_target` は別物**。後者は権限が強く、信頼できない PR のコードを動かすと危険。
3. **`permissions` で一部だけ書くと、書かなかった項目は `none` になる**。
4. **既定の `GITHUB_TOKEN` の権限は、個人／組織の設定で変わる**（個人のリポジトリは制限が既定、組織は継承）。明示するのが安全。
5. **fork 由来のワークフローに secrets は渡らない**（`GITHUB_TOKEN` 以外）。
6. **`${{ }}` を `run:` の中に直接展開しない**（スクリプトインジェクション）。
7. **タグで固定したアクションは動かされうる**。SHA で固定。
8. **コミットした秘密は消えない**。**失効が先**。
9. **version updates は既定オフ**。`dependabot.yml` を置いて有効にする。
10. **ログの伏せ字は完全ではない**。加工した値は別に secret として登録する。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| workflow・event・job・step・action・runner の定義、`.github/workflows` の YAML、job は既定で並列 | <https://docs.github.com/en/actions/get-started/understand-github-actions> |
| `name`・`on`・`permissions`・`env`・`jobs`、`runs-on`・`needs`・`uses`・`run`・`with`、`env` の優先順位 | <https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax> |
| `permissions` の値（read／write／none）、指定外は none、`read-all`／`write-all`／`{}`、fork の PR での読み取り化、既定→workflow→job の上書き | <https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax> |
| 各イベント（push・pull_request・pull_request_target・schedule・workflow_dispatch・workflow_call・workflow_run）の仕様 | <https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows> |
| `GITHUB_TOKEN` は job ごとに作られ、job 終了で失効。生成した操作は原則として新しいワークフローを起動しない | <https://docs.github.com/en/actions/concepts/security/github_token> |
| 既定の `GITHUB_TOKEN` 権限の設定（制限／許可）、個人は制限が既定、組織は継承。使えるアクションの制限と SHA 固定の必須化 | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository> |
| secrets の範囲・参照・fork と Dependabot で渡らない・再利用ワークフローには明示・`::add-mask::`・コマンドライン引数に渡さない | <https://docs.github.com/en/actions/how-tos/security-for-github-actions/security-guides/using-secrets-in-github-actions> |
| スクリプトインジェクションの対策（環境変数経由）、SHA 固定、`pull_request_target`／`workflow_run` の危険、self-hosted runner、secrets の扱い | <https://docs.github.com/en/actions/reference/security/secure-use> |
| 履歴に入った秘密は後のコミットで消しても残り、clone にも入る | 実行：`secret` ブロック（ローカル）。2 章（`.gitignore` は追跡済みに効かない） |
| YAML の `run:` に «`: `» があると構文エラー／PyYAML で3つのファイルが読める | 実行：`yaml` ブロック（初回は構文エラーになり、全体を引用符で囲んで解消） |
| Dependabot alerts／security updates／version updates の違い、version updates は `dependabot.yml` で有効 | <https://docs.github.com/en/code-security/dependabot/dependabot-security-updates/about-dependabot-security-updates> ・ <https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/about-dependabot-version-updates> |
| push protection は予防（サポートされる秘密を含む push を止め、理由を付けて回避できる） | <https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection> |
