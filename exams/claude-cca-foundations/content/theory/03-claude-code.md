---
title: Claude Code の設定とワークフロー（CLAUDE.md・rules・skills・plan mode・CI）
order: 3
field: Claude Code の設定とワークフロー
desc: "CLAUDE.md の階層と @import・.claude/rules と paths・skills とカスタムコマンド（context: fork／allowed-tools／argument-hint）・plan mode と直接実行・Explore subagent・反復的な改善（入出力例・テスト駆動・interview）・-p と --output-format／--json-schema による CI 利用"
---

# Claude Code の設定とワークフロー（CLAUDE.md・rules・skills・plan mode・CI）

この分野は試験ガイドで **20%**。「チームの全員に同じ振る舞いをさせる設定をどこに置くか」「どの作業に plan mode を使うか」「CI でどう動かすか」が問われる。ファイル名・フラグ・フロントマターのキーは英語のまま、正確に覚える。

| 試験ガイドのタスク（言い換え） | 節 |
| --- | --- |
| 3.1 CLAUDE.md の階層・スコープ・モジュール化（user／project／ディレクトリ、`@import`、`.claude/rules/`、`/memory`） | 1・2・3 |
| 3.2 カスタムスラッシュコマンドと skills（`.claude/commands/`、`.claude/skills/`、`context: fork`、`allowed-tools`、`argument-hint`） | 4 |
| 3.3 パス指定の rules で規約を条件付きで読み込む（`paths` のグロブ） | 5 |
| 3.4 plan mode か直接実行かの判断（Explore subagent を含む） | 6 |
| 3.5 反復的な改善（入出力の例、テスト駆動、interview、問題が相互作用するかどうか） | 7 |
| 3.6 Claude Code を CI/CD に組み込む（`-p`、`--output-format json`、`--json-schema`、独立したレビュー） | 8 |

---

## 1. CLAUDE.md の階層（タスク3.1）

CLAUDE.md は、毎セッションの初めに読み込まれる**永続的な指示**のファイル。場所によってスコープと共有範囲が変わる（広い順に読み込まれ、より具体的なものが後に来る）。

| スコープ | 場所 | 共有 |
| --- | --- | --- |
| 管理ポリシー（組織） | Linux／WSL：`/etc/claude-code/CLAUDE.md`、macOS：`/Library/Application Support/ClaudeCode/CLAUDE.md` | 組織の全員 |
| **ユーザー** | `~/.claude/CLAUDE.md` | **自分だけ**（全プロジェクト） |
| **プロジェクト** | `./CLAUDE.md` または `./.claude/CLAUDE.md` | **チーム（バージョン管理）** |
| ローカル | `./CLAUDE.local.md`（`.gitignore` に入れる） | 自分だけ（このプロジェクト） |
| **ディレクトリ（サブディレクトリ）** | 下位ディレクトリの `CLAUDE.md` | チーム（そのディレクトリの作業時に読み込まれる） |

- 見つかったファイルは**連結**される（上書きではない）。上位のディレクトリから作業ディレクトリへ向かって並び、**作業場所に近い指示が最後に読まれる**。同じディレクトリでは `CLAUDE.local.md` が `CLAUDE.md` の後ろに来る。
- **サブディレクトリの CLAUDE.md は起動時には読み込まれない**。Claude がそのディレクトリのファイルを読む・書く・編集したときに読み込まれる。
- 起動ディレクトリより**上**の階層の CLAUDE.md は起動時に読み込まれる（ファイルシステムのルートは対象外）。

> **ガイドとの対応**：ガイドは「ユーザー／プロジェクト／ディレクトリ」の3層で説明する。現行ドキュメントには、管理ポリシーと `CLAUDE.local.md` も載っている。

### ユーザー階層は共有されない

`~/.claude/CLAUDE.md` はその人の**ホームにあるだけ**で、バージョン管理されず、チームに届かない。典型的な診断：

> 新しいメンバーが、チームの規約を Claude に守らせられない → 規約が**個人（ユーザー）階層**に書かれていて、**プロジェクト階層**（`.claude/CLAUDE.md` か ルートの `CLAUDE.md`）にない。

対処は、チームで守る指示を**プロジェクトの CLAUDE.md** に移し、バージョン管理に入れること。

### CLAUDE.md の性質

- CLAUDE.md は**コンテキスト**であって、強制される設定ではない。確実にブロックしたいなら **PreToolUse フック**を使う。
- **簡潔に**（公式の目安は1ファイル 200 行未満）。長いと文脈を食い、守られにくくなる。
- **具体的に**。「Format code properly」ではなく「2スペースでインデントする」。検証できる書き方にする。
- コードから読み取れることは書かない。矛盾する指示があると、どちらかが無作為に選ばれうる。
- コンパクション（`/compact`）後も、プロジェクトのルートの CLAUDE.md は**ディスクから再読み込みされる**。会話の中だけで言った指示は消える。永続させたいなら CLAUDE.md に書く。
- ブロックレベルの HTML コメント（`<!-- … -->`）は読み込み前に除かれる（人間向けのメモに使える）。

---

## 2. `@import` でモジュール化する（3.1）

CLAUDE.md の中で `@path/to/file` と書くと、そのファイルが展開されて**一緒に読み込まれる**。

```markdown
# packages/billing/CLAUDE.md
このパッケージのコーディング規約:
@../../docs/standards/typescript.md
@../../docs/standards/testing.md
```

| 要点 | 内容 |
| --- | --- |
| パス | 相対パスは**そのファイルから**の相対（作業ディレクトリからではない）。絶対パスも可 |
| 再帰 | インポートされたファイルが更にインポートできる。**最大 4 段** |
| コードブロック内 | 無視される。`` `@README.md` `` のようにバッククォートで囲むと文字どおりの文章になる |
| コスト | **インポートしても文脈の消費は減らない**（一緒に読み込まれるため）。整理のための機能 |

使い方：パッケージごとの CLAUDE.md から、**そのパッケージの担当者の知識に基づいて**、関係する規約ファイルだけを選んで `@import` する。全パッケージに全規約を読み込ませない。

---

## 3. `.claude/rules/` と `/memory`（3.1）

### `.claude/rules/`

巨大な1枚の CLAUDE.md の代わりに、**テーマ別のファイル**を `.claude/rules/` に置ける（`testing.md`、`api-conventions.md`、`deployment.md` など）。`.md` は再帰的に見つかるので、`frontend/`・`backend/` のようなサブディレクトリでも整理できる。

- **`paths` フロントマターの無いルールは、起動時に読み込まれ**、`.claude/CLAUDE.md` と同じ優先度になる。
- `paths` のあるルールは**条件付き**（5章）。
- ユーザー階層のルールも `~/.claude/rules/` に置ける。

### `/memory` と読み込みの確認

- `/memory`：CLAUDE.md などのメモリのファイルを開いて編集し、**どのファイルが読み込まれているか**を一覧で確認できる。自動メモリ（auto memory）の切替・閲覧もここ。
- `/context`（`/context all`）：現在のコンテキストの使用状況と、読み込まれている**メモリファイル**を表示する。
- セッションごとに挙動がばらつくときは、**どのファイルが読み込まれたか**を確認して原因を探る（`InstructionsLoaded` フックで、読み込まれた CLAUDE.md・rules のログも取れる）。
- **自動メモリ**：Claude 自身が書くメモ。`~/.claude/projects/<プロジェクト>/memory/` に保存され、`MEMORY.md` の先頭 200 行／25KB が読み込まれる。**CLAUDE.md は人が書く指示、自動メモリは Claude が書く学習内容**。

---

## 4. カスタムコマンドと skills（タスク3.2）

**カスタムコマンドは skills に統合された**（現行ドキュメント）。`.claude/commands/` のファイルは今も動くが、新しく作るなら skill（`SKILL.md`）が推奨。skill は補助ファイル（スクリプトなど）を持てる。

| | コマンド（旧形式） | skill |
| --- | --- | --- |
| プロジェクト（チーム共有） | `.claude/commands/<名前>.md` | **`.claude/skills/<名前>/SKILL.md`** |
| 個人（全プロジェクト） | `~/.claude/commands/<名前>.md`〔補足〕 | **`~/.claude/skills/<名前>/SKILL.md`** |
| 呼び出し | `/名前` | `/名前`（Claude が説明を見て自動で読み込むこともある） |

> **〔補足〕**：ガイドは `~/.claude/commands/`（個人）に言及するが、今回確認した現行ドキュメントでは個人用の場所として `~/.claude/skills/` が示されている。コマンドの個人版の保存場所そのものは、今回の確認範囲では見つからなかった。

- **プロジェクトの `.claude/commands/` や `.claude/skills/` はバージョン管理に入れて、チーム全員が使える**ようにする。
- 同名の skill が複数あるとき：**エンタープライズ ＞ 個人 ＞ プロジェクト**の順で勝つ。skill と `.claude/commands/` の同名は skill が勝つ。
- **個人用の派生**を作るなら、**別の名前**で `~/.claude/skills/` に作る。同名にするとチームの skill を（自分の環境だけとはいえ）置き換えてしまう。

### SKILL.md のフロントマター

```markdown
---
name: analyze-codebase
description: コードベースの構造を調べ、モジュール間の依存を報告する。大きな探索のときに使う。
argument-hint: "[ディレクトリ]"
context: fork
agent: Explore
allowed-tools: Read Grep Glob
---
$ARGUMENTS 配下を調べ、依存関係を要約してください。
```

| キー | 内容 |
| --- | --- |
| `name` | コマンド名。省略するとディレクトリ名 |
| `description` | **何をするか・いつ使うか**。Claude が自動で読み込むかを決める手がかり（`when_to_use` を足せる） |
| `argument-hint` | 引数なしで呼んだときのオートコンプリートに出す**ヒント**（例 `[issue-number]`） |
| `allowed-tools` | この skill の実行中、**確認なしで使えるツール**（許可の事前承認）。空白かカンマ区切り、または YAML リスト |
| `disallowed-tools` | この skill の実行中、**使えるツールから外す** |
| `context: fork` | skill を**隔離された subagent の文脈**で実行する |
| `agent` | `context: fork` のときに使う subagent の型 |
| `disable-model-invocation: true` | Claude が自動で読み込まない（`/名前` の手動実行のみ） |
| `user-invocable: false` | `/` のメニューに出さない（Claude だけが使う背景知識） |
| `paths`、`model`、`effort`、`arguments` など | 発動するファイルのグロブ、モデル、努力レベル、名前付き引数 |

引数は本文中で `$ARGUMENTS`（全部）、`$0`・`$1`（位置）、`$名前`（`arguments:` で宣言）として使える。

### `context: fork` の意味

- skill の指示を**プロンプトとして新しい subagent に渡し**、その中で動かす。subagent は**会話履歴を見ない**ので、skill の指示は単独で成立している必要がある。
- 冗長な出力を出す作業（コードベース全体の分析）や、**試行錯誤の探索**（代案のブレインストーミング）を、**メインの会話を汚さずに**行える。結果だけが戻る。
- 名前に反して、これは**会話の fork ではない**（親の履歴を引き継ぐ fork は別の機能）。
- 対話では既定でバックグラウンド実行。`-p` や Agent SDK では結果を待つ。

> **ガイドと現行ドキュメントの違い（allowed-tools）**：ガイドは `allowed-tools` を「skill 実行中のツールアクセスを**制限**する（例：ファイル書き込みだけにして破壊的な操作を防ぐ）」と説明する。現行ドキュメントでは、`allowed-tools` は**確認なしで使えるツールを事前承認する**フィールドで、**リストにないツールも、権限設定のもとで呼べる**。ツールを実際に取り除くのは `disallowed-tools`（または権限の deny ルール）。試験の答えはガイドに合わせて「`allowed-tools` でツールを絞る」と理解しつつ、実務ではこの違いを知っておく。

### skill と CLAUDE.md の使い分け

| | CLAUDE.md | skill |
| --- | --- | --- |
| 読み込み | **常時**（毎セッション、毎リクエストの文脈） | **必要なときだけ**（説明は常時、本文は呼ばれたとき） |
| 向く内容 | **普遍的な基準**（コーディング規約、ビルドコマンド） | **特定タスクの手順**（リリース手順、レビューのやり方） |

複数ステップの手順や、一部のコードにしか関係しない内容は、skill か 条件付き rule に移す。

---

## 5. パス指定の rules（タスク3.3）

`.claude/rules/` のファイルの先頭に YAML フロントマターで **`paths`** を書くと、**一致するファイルを扱うときだけ**そのルールが読み込まれる。

```markdown
---
paths:
  - "terraform/**/*"
  - "**/*.tf"
---
# Terraform の規約
- モジュールは modules/ に置く。
- 変数には必ず description を書く。
```

```markdown
---
paths: ["**/*.sql", "**/migrations/**"]
---
# マイグレーションの規約
- 1ファイル1変更にし、元に戻す手順も書く。
```

| パターン | 一致するもの |
| --- | --- |
| `**/*.ts` | どこにある `.ts` でも |
| `src/**/*` | `src/` 以下のすべて |
| `*.md` | ベースディレクトリ以下のどこの `.md` でも |
| `/*.md` | ベースディレクトリ直下の `.md` だけ |
| `src/*.{ts,tsx}` | ブレース展開で複数の拡張子 |

- パスは**ルールの `.claude` を含むディレクトリを基準にした相対**（プロジェクトのルール）。
- 読み込まれる契機：その場所のファイルに対して Read／Write／Edit をしたとき（単一ファイルの `cat` や `head` などの読み取りでも）。**無関係な作業では読み込まれない**ので、文脈とトークンを節約できる。
- `paths` はルールファイルのフロントマターで Claude Code が読む**唯一のフィールド**。`paths` の値は YAML のリストでも、カンマ区切りの文字列でもよい。

### パス指定ルールか、サブディレクトリの CLAUDE.md か

| 規約の広がり | 向く方法 |
| --- | --- |
| 1つのディレクトリの中に収まる | そのディレクトリの `CLAUDE.md` |
| **コードベースのあちこちに散らばる**（SQL のマイグレーションが各サービスの下にある、など） | **`paths` のグロブを持つルール**（`**/*.sql`） |

ディレクトリの CLAUDE.md は**場所**に紐づくので、散らばったファイル種別には向かない。グロブは**場所に関係なくファイルの種類**で一致する。

---

## 6. plan mode か直接実行か（タスク3.4）

**plan mode** は、Claude に**調査して計画を立てさせ、承認を得てから変更に入る**モード。ファイルの編集ツールは、計画の承認まで原則ブロックされる（ただし、調査中に走るシェルコマンドがファイルを変えうる点は注意）。

| | plan mode | 直接実行 |
| --- | --- | --- |
| 向く作業 | **大規模な変更、複数の妥当な方針、アーキテクチャ上の判断、複数ファイルの変更** | **範囲がはっきりした単純な変更** |
| 例 | 複数のサービスをまたぐ認証方式の入れ替え、45 ファイル以上に及ぶライブラリ移行、インフラ要件の違う連携方式の選択 | スタックトレースが明確な1ファイルのバグ修正、関数に日付検証を1つ足す |
| 利点 | 実装の前に探索と設計ができ、**高くつくやり直しを避ける** | 余計な計画の手間がない |

- 入り方：`Shift+Tab` で切り替え、1回だけなら `/plan`、起動時なら `claude --permission-mode plan`。
- 計画の承認プロンプトでは、承認して編集に進む（自動承認／1件ずつ確認）か、「No, keep planning」で計画を続ける。承認すると plan mode を出て編集が始まる。
- **組み合わせ**：調査と計画を plan mode で行い、承認後に**直接実行で実装**する（ライブラリ移行を計画 → 計画どおり実行）。

### Explore subagent

- **Explore** は組み込みの subagent で、**コードベースの検索・理解**用。**Edit・Write・NotebookEdit を除く**ツールを持つ（Bash と MCP は持つ）。
- Claude が、変更を伴わない探索で自動的に使う。**冗長な探索の出力を subagent の中に閉じ込め、要約だけをメインの会話へ返す**ので、多段階の作業でもメインのコンテキストが埋まらない。
- 起動時に徹底度（quick／medium／very thorough）が指定される。Explore と Plan は CLAUDE.md を読まずに始まる（速く安く動かすため）。
- 公式のベストプラクティス：広いコードベース検索は Explore へ、並列の独立作業、長い出力を隔離したいとき、**書いた経緯を知らないレビュアー**が欲しいとき、ツールを絞ったレビュアーが欲しいときに subagent が効く。コストは主にトークン。

> **引っかけ**：「複数ファイルに及ぶ大きな変更」なのに直接実行に入ると、途中で方針の誤りに気づいて大きなやり直しになる。逆に、1行の修正に plan mode を使うのは過剰。**変更の大きさと、方針の不確かさ**で選ぶ。

---

## 7. 反復的な改善（タスク3.5）

| 手法 | 内容 | 向く場面 |
| --- | --- | --- |
| **入出力の具体例** | 変換の**入力と期待出力**を **2〜3 個**示す | 文章での説明が人（や Claude）によって**ばらばらに解釈される**とき |
| **テスト駆動** | 期待する振る舞い・エッジケース・性能要件の**テストを先に書き**、失敗を Claude に見せて直させる | 検証できる完了条件があるとき |
| **interview パターン** | **Claude に質問させる**。開発者が考えていなかった設計上の論点（キャッシュの無効化方針、失敗時の動作）を引き出してから実装する | なじみのない領域、仕様が固まっていないとき |
| **具体的なテストケース** | 例：null を含む入力 → 期待出力、を足す | エッジケースの扱いを直すとき |

- interview の公式の書き方：「いくつか質問して仕様にまとめて」と頼む。**仕様（SPEC.md）ができたら、新しいセッション**で実装に入る（きれいな文脈と、書かれた完了条件で始められる）。

### 問題をまとめて渡すか、順に直すか

| 問題どうしが… | 進め方 |
| --- | --- |
| **相互作用する**（1つの修正が他に影響する） | **1つのメッセージにまとめて**詳しく渡す |
| **互いに独立** | **順番に**直す |

> **〔補足〕**：公式のベストプラクティスには、同じ修正を2回頼んでも直らないなら、`/clear` して、学んだことを踏まえた新しいプロンプトで始め直す方がよい、という助言もある（失敗した試行が履歴に残り続けるため）。

---

## 8. CI/CD への組み込み（タスク3.6）

### 非対話モード

`claude -p "<プロンプト>"`（`--print`）は、**対話せずに実行して結果を出力**する。CI で対話の入力待ちで固まるのを防ぐ。

| フラグ | 内容 |
| --- | --- |
| `-p` / `--print` | 非対話モード。標準入力から読めるので、`git diff \| claude -p "…"` のようにパイプできる |
| `--output-format` | `text`（既定）／`json`／`stream-json`。`json` は結果・セッション ID・メタデータを含む |
| `--json-schema '<スキーマ>'` | **スキーマに合う検証済みの JSON** を得る（**print モードのみ**）。結果の `structured_output` フィールドに入る |
| `--max-turns`・`--max-budget-usd` | ターン数・予算の上限（print モード） |
| `--allowedTools` | 確認なしで実行できるツール |
| `--permission-mode` | 権限モード（`plan` など。`bypassPermissions` は隔離した環境だけ） |
| `--bare` | CLAUDE.md・フック・skill・MCP などの**自動読み込みを省く**起動の高速化 |

```bash
git diff origin/main...HEAD | claude -p \
  "この差分をレビューし、バグとセキュリティ上の問題だけを指摘して" \
  --output-format json \
  --json-schema '{"type":"object","properties":{"findings":{"type":"array","items":{"type":"object","properties":{"file":{"type":"string"},"line":{"type":"integer"},"severity":{"type":"string"},"issue":{"type":"string"}},"required":["file","line","severity","issue"]}}},"required":["findings"]}'
```

- 出力の `structured_output.findings` を CI のスクリプトが読み、**PR のインラインコメントとして自動投稿**できる。
- `claude -p` は、通常（`--bare` なし）は対話セッションと同様に **CLAUDE.md・フック・skills・MCP を自動で読み込む**。**CI 向けのプロジェクト文脈（テストの規約・フィクスチャ・レビュー基準）は CLAUDE.md で与える**のが基本。`--bare` を付けると CLAUDE.md も読まれなくなるので、その場合は `--append-system-prompt-file` などで必要な文脈を渡す。
- GitHub では公式のアクション（`anthropics/claude-code-action`）がある。ワークフローの `claude_args` で CLI のフラグを渡せる。認証は `ANTHROPIC_API_KEY`（リポジトリのシークレット）など。

### レビューは別の（独立した）インスタンスで

コードを**生成したのと同じセッション**は、自分の変更をレビューしても効果が低い。生成時の推論の文脈を保持しており、自分の判断を疑いにくい。**新しい文脈の別インスタンス**にレビューさせる。公式のベストプラクティスも、「**書いた経緯を見ていない**別セッションが、独立したレビュアーとして最も簡単」と述べる。

> **〔補足〕**：公式のベストプラクティスには、「問題を探すレビュアーは、頼まれる以上は必ず何かを見つける」ので、スタイルの指摘などを**対象外にする指示**を残すように、という注意も出ている。

### 再実行のときの重複コメントを避ける

新しいコミットのあとにレビューを再実行するときは、**前回の指摘（findings）をコンテキストに入れ**、「**新しい問題、またはまだ対処されていない問題だけ**を報告せよ」と指示する。そうしないと同じコメントが PR に重複して付く。

### テスト生成

- **既存のテストファイルをコンテキストに入れる**。すでにカバーされているシナリオを重複して提案しない。
- **テストの基準・価値のあるテストの条件・使えるフィクスチャを CLAUDE.md に書く**。品質が上がり、価値の低いテストが減る。

---

## 9. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 新メンバーに規約が効かない | 規約が **`~/.claude/CLAUDE.md`（ユーザー階層）**にある → プロジェクト階層へ |
| CLAUDE.md が長くなりすぎた | **`.claude/rules/`** に分割、または `@import`（ただし import は文脈を減らさない） |
| 特定の種類のファイル用の規約がコードベース全体に散らばる | **`paths: ["**/*.sql"]` のようなグロブのルール** |
| 特定のディレクトリだけの規約 | そのディレクトリの CLAUDE.md |
| 普遍的な基準（常に必要） | CLAUDE.md |
| 特定タスクの手順（必要なときだけ） | skill |
| 出力が冗長な分析で会話が汚れる | skill の **`context: fork`** |
| チームに共有するコマンド | **`.claude/commands/` か `.claude/skills/`** をコミット |
| 自分用の派生 | **別名で** `~/.claude/skills/` |
| 45 ファイルのライブラリ移行 | **plan mode**（→ 承認後に実行） |
| 1ファイルの明確なバグ修正 | **直接実行** |
| 探索の冗長な出力でコンテキストが埋まる | **Explore subagent** |
| 説明が解釈ごとにぶれる | **入出力の例を 2〜3 個** |
| 仕様が固まっていない | **interview**（Claude に質問させる） |
| 修正が互いに影響する | **まとめて1通で** |
| CI で入力待ちで固まる | **`-p`** |
| CI の指摘を PR にコメントしたい | **`--output-format json` ＋ `--json-schema`** → `structured_output` |
| 自分が書いたコードを自分でレビュー | **独立した別インスタンス** |
| 再レビューで同じ指摘が重複する | **前回の指摘を渡し、新規／未対応だけ**報告させる |

---

## 10. 事実 → 出典（この章で確認したもの）

| 事実 | 出典 |
| --- | --- |
| CLAUDE.md の場所・読み込み順・連結、`CLAUDE.local.md`、サブディレクトリは遅延読み込み、`@import`（最大4段）、200 行の目安、CLAUDE.md は強制ではない | https://code.claude.com/docs/en/memory |
| `.claude/rules/`、`paths` フロントマター、グロブの表、`paths` は唯一のフィールド | https://code.claude.com/docs/en/memory |
| `/memory`、`/context`、`/compact`、`/clear`、`/plan`、`/rename`、`/resume` | https://code.claude.com/docs/en/commands |
| skills の場所、フロントマター（`context`・`agent`・`allowed-tools`・`argument-hint`・`disallowed-tools` ほか）、コマンドが skills に統合、同名の優先順位、`context: fork` | https://code.claude.com/docs/en/skills |
| plan mode の入り方・承認フロー | https://code.claude.com/docs/en/permission-modes |
| Explore subagent のツールと用途 | https://code.claude.com/docs/en/sub-agents |
| ベストプラクティス（interview、具体的なプロンプト、独立レビュアー、`/clear`） | https://code.claude.com/docs/en/best-practices |
| `-p`、`--output-format`、`--json-schema`、`structured_output`、`--bare`、`--max-turns` | https://code.claude.com/docs/en/headless ・ https://code.claude.com/docs/en/cli-reference |
| GitHub Actions（`claude-code-action`、`claude_args`、`ANTHROPIC_API_KEY`） | https://code.claude.com/docs/en/github-actions |

〔補足〕：ガイドの「入出力例は 2〜3 個が効果的」「問題が相互作用するときは1通にまとめる」は試験ガイドの記述で、公式ドキュメントに同じ数値の記述は見つからなかった（interview と具体的なプロンプトの助言は確認できた）。`~/.claude/commands/`（個人のコマンド）の記載も今回は見つからなかった。
