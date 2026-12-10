# Git と GitHub の基礎 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/git-basic/index.html`、Ankiデッキは `../../../../dist/git-basic/` にある。

## 目次

- [公式集](00-formulas.md)
- [オブジェクトと参照（blob・tree・commit・tag・ref・HEAD・index）](01-objects.md) — Git の内部モデル。4種類のオブジェクトと内容アドレス、ブランチ・タグ・HEAD という参照、作業ツリー・index・リポジトリの3つの場所、ハッシュ方式と ref の保存形式
- [設定とリポジトリの開始（git config・init・clone・.gitignore・.gitattributes）](02-setup.md) — 設定の階層と優先順位、user.name／user.email、エイリアス、includeIf、init と clone、.gitignore の書き方と追跡済みファイルの落とし穴、.gitattributes と改行コード
- [変更の記録（status・add・commit・diff・rm・mv・restore）](03-record.md) — 作業ツリー・index・HEAD の3者の差を読み、add・commit・diff・rm・mv・restore で変更を記録する。add の各形、部分的なステージ、commit --amend、リネームの扱い、restore の使い分け
- [履歴を読む（log・show・blame・範囲指定・bisect）](04-history.md) — log の表示と絞り込み、show と blame、リビジョンの書き方、二点（A..B）と三点（A...B）の違い（log と diff で意味が逆になる点）、バグの混入コミットを二分探索する bisect
- [ブランチとマージ・衝突の解決（branch・switch・merge・conflict）](05-branch-merge.md) — ブランチの作成・切替・削除、fast-forward とマージコミット、--no-ff・--ff-only・--squash、衝突の読み方と解決、ours／theirs、merge.conflictStyle、detached HEAD の救出
- [リベース・cherry-pick・履歴の整理（rebase・rebase -i・--onto・cherry-pick）](06-rebase.md) — rebase は何をするか（コミットの作り直し）、merge との使い分け、衝突時の ours／theirs が逆になる点、対話的リベース（squash・fixup・reword・drop）、--autosquash、--onto、cherry-pick、ORIG_HEAD での復旧
- [取り消しと復旧（reset・revert・reflog・stash・clean）](07-undo.md) — reset の3つのモード（--soft／--mixed／--hard）と何が動くか、履歴を残して打ち消す revert とマージの revert の罠、reflog による復旧、stash（未追跡・index・衝突）、clean、到達不能オブジェクトと gc
- [リモートとタグ（remote・fetch・pull・push・追跡ブランチ・tag）](08-remote.md) — リモートと追跡ブランチ、fetch と pull の違い、divergent と pull.rebase、push の拒否と force（--force-with-lease）、upstream と push.default、ブランチ・タグの削除、軽量タグと注釈付きタグ
- [大きめの運用（worktree・submodule・フック・署名・gc・部分クローン）](09-advanced.md) — 複数の作業ツリー（worktree）、サブモジュール（gitlink と protocol.file.allow）、フックと core.hooksPath、SSH 署名、オブジェクトの pack 化と gc、shallow／partial clone／sparse-checkout

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
