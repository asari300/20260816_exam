# 取り上げる項目と原稿の対応

この教材には公式の出題範囲が無い。**項目名と配分は教材独自**（`exam.yaml` の `weight` も同じ。公式の比率ではない）。
項目を選ぶ参考に、GitHub Foundations の公開スキル一覧（Microsoft Learn の study guide）を読んだが、文は写していない。
理論書の節は `content/theory/NN-*.md` の見出し番号。**カード列は、カード作成者がカードIDを埋める**（空欄が穴）。
目標枚数は weight に比例（合計約 220）。

| 章（field） | weight | 目標 | 項目 | 節 | カード |
| --- | ---: | ---: | --- | --- | --- |
| 01-objects オブジェクトと参照 | 9 | 20 | 4種類のオブジェクト（blob・tree・commit・tag）と内容アドレス | 1・1-1〜1-3 | |
| | | | 参照（ブランチ・タグ・HEAD）と `refs/` の実体 | 2 | |
| | | | ハッシュ方式（sha1／sha256）と ref の保存形式（files／reftable）、`init.defaultBranch` | 2-1 | |
| | | | 作業ツリー・index・リポジトリ、`status --short` と `diff` の対応 | 3 | |
| | | | detached HEAD | 3-1 | |
| 02-setup 設定とリポジトリの開始 | 7 | 15 | 設定のスコープと優先順位、`--show-origin` | 1 | |
| | | | `user.name`／`user.email`、`user.useConfigOnly` | 1-1 | |
| | | | `git config set／get`（2.46）、エイリアス | 1-2 | |
| | | | `includeIf "gitdir:"` | 1-3 | |
| | | | `init`／`init --bare`／`clone`／`clone --bare` | 2 | |
| | | | `.gitignore`（書式・置き場所・否定・追跡済みには効かない・`check-ignore`） | 3 | |
| | | | `.gitattributes`（`text`・`eol`・`binary`・`export-ignore`）、`core.autocrlf` | 4・4-1 | |
| 03-record 変更の記録 | 9 | 20 | `status` の読み方と `--short` の2文字 | 1 | |
| | | | `add -u／.／-A`、`add -p` | 2・2-1 | |
| | | | `commit`（`-m`・`-a`・`--allow-empty`・空メッセージ）、`--amend` | 3・3-1 | |
| | | | `diff`（作業ツリー／`--staged`／`HEAD`）、`-w`・`--word-diff` | 4 | |
| | | | `rm`・`rm --cached`・`mv`、リネームは推測 | 5 | |
| | | | `restore`（`--staged`・`--source`・`-S -W`）、古い `checkout --`／`reset HEAD` | 6 | |
| 04-history 履歴を読む | 8 | 18 | `log` の形式と絞り込み（`--first-parent`・`-S`・`-G`・`--follow`・`-L`） | 1・1-1 | |
| | | | `show`、リビジョンの書き方（`~`・`^`・`:/`・`^{tree}`） | 2・2-1 | |
| | | | `A..B`／`A...B`（log と diff で意味が違う）、`merge-base` | 3・3-1・3-2 | |
| | | | `blame` | 4 | |
| | | | `bisect`（手動・`run`・終了コード） | 5 | |
| 05-branch-merge ブランチとマージ | 10 | 22 | `branch`／`switch`／`checkout` の対応、未コミットの変更と切替 | 1・1-1 | |
| | | | fast-forward とマージコミット、`--no-ff`／`--ff-only`、`ort` | 2 | |
| | | | 3 方向マージ、`--squash` | 2-1・2-2 | |
| | | | 衝突の読み方、`ls-files -u`、解決の手順、`merge --abort` | 3 | |
| | | | `merge.conflictStyle`（`merge`／`diff3`／`zdiff3`） | 3-1 | |
| | | | `--ours`／`--theirs`、`-X theirs` と `-s ours` の違い | 3-2 | |
| | | | ブランチの削除・改名、detached HEAD の救出 | 4・4-1 | |
| 06-rebase リベースと履歴の整理 | 8 | 18 | `rebase` の動作（ハッシュが変わる）、merge との使い分け、黄金律 | 1・1-1 | |
| | | | rebase 中の `ours`／`theirs`（merge と逆）、`--continue`／`--skip`／`--abort` | 2 | |
| | | | `rebase -i`（pick・reword・squash・fixup・drop・edit・exec） | 3 | |
| | | | `commit --fixup`、`--autosquash` | 3-1 | |
| | | | `rebase --onto` | 4 | |
| | | | `ORIG_HEAD` と reflog での復旧 | 5 | |
| | | | `cherry-pick`（`-x`・`-n`・範囲・マージには `-m`） | 6 | |
| 07-undo 取り消しと復旧 | 9 | 20 | 取り消しの選び方（共有済みなら revert） | 1 | |
| | | | `reset --soft／--mixed／--hard`、未追跡と未コミットの扱い | 2・2-1 | |
| | | | `revert`、マージの `revert -m 1` と再マージの罠、`Reapply` | 3・3-1 | |
| | | | `reflog`、`HEAD@{n}`、期限（90 日・30 日）、`fsck --lost-found`、`gc` | 4・4-1 | |
| | | | `stash`（`-u`・`pop --index`・`apply`・`branch`・衝突時は残る） | 5・5-1 | |
| | | | `clean`（`-n`・`-f`・`-d`・`-x`） | 6 | |
| 08-remote リモートとタグ | 10 | 22 | `remote`・追跡ブランチ・`push -u`・`.git/config` の refspec | 1・1-1 | |
| | | | `fetch`（追跡ブランチだけ更新）、ahead／behind | 2 | |
| | | | `pull`（fetch＋取り込み）、divergent、`pull.rebase`／`pull.ff` | 3・3-1 | |
| | | | push の拒否（non-fast-forward／fetch first／stale info） | 4-1 | |
| | | | `--force` と `--force-with-lease`、force を受けた側の `pull --rebase` | 4-2 | |
| | | | `push.default simple`、upstream | 4-3 | |
| | | | リモートブランチの削除、`fetch --prune` | 5 | |
| | | | 軽量タグと注釈付きタグ、`push` はタグを送らない、`--follow-tags`、タグの付け替え | 6 | |
| 09-advanced 大きめの運用 | 10 | 22 | `worktree`（同じブランチは二重に開けない・`prune`） | 1 | |
| | | | サブモジュール（gitlink・`.gitmodules`・`protocol.file.allow`・`update --init`） | 2・2-1 | |
| | | | フック（`pre-commit`・`commit-msg`・`--no-verify`・`core.hooksPath`、clone されない） | 3 | |
| | | | 署名（SSH・`-S`・`tag -s`・`verify-commit`・`%G?`） | 4 | |
| | | | pack 化・`gc`・`gc.auto` | 5 | |
| | | | `--depth`（`file://`）・`--filter=blob:none`・`sparse-checkout` | 6 | |
| 10-github-collab GitHub での共同作業 | 12 | 26 | Git と GitHub の違い、公開範囲、HTTPS／SSH 認証 | 1・1-1・1-2 | |
| | | | GitHub flow | 2 | |
| | | | Issue を閉じるキーワードと条件 | 3 | |
| | | | PR（base／head・draft・共有リポジトリ型と fork 型）、`refs/pull/ID/head` | 4・4-1 | |
| | | | レビュー3種、CODEOWNERS | 5 | |
| | | | マージ3方法が履歴に残すもの、squash のあとのブランチ再利用 | 6 | |
| | | | ブランチ保護と rulesets | 7 | |
| | | | fork と upstream の同期 | 8・8-1 | |
| | | | 署名の Verified | 9 | |
| 11-github-safety GitHub Actions と安全な運用 | 8 | 17 | ワークフローの構造・用語・最小の例 | 1・1-1 | |
| | | | イベント（`pull_request` と `pull_request_target` の違いなど） | 1-2 | |
| | | | `GITHUB_TOKEN` と `permissions` | 2 | |
| | | | secrets（fork に渡らない・マスキング・コマンドライン引数） | 3-1 | |
| | | | スクリプトインジェクション・SHA 固定・self-hosted runner | 3-2 | |
| | | | コミットした秘密は履歴に残る、対応の順序 | 4 | |
| | | | Dependabot の3機能、push protection | 5・5-1 | |

- 合計の目標は約 220 枚（20+15+20+18+22+18+20+22+22+26+17）。
- **扱わないもの**（機能・プラン・画面が変わりやすい／この教材の根拠で確かめられない）：Copilot・Codespaces・Projects・Pages・Marketplace・組織や課金の管理、GitHub Desktop・Mobile、GPG の鍵の準備、`git maintenance`、LFS。
- 〔補足〕と付いた記述は **カードにしない**。
