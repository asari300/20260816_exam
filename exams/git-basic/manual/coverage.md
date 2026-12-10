# 取り上げる項目と原稿の対応

この教材には公式の出題範囲が無い。**項目名と配分は教材独自**（`exam.yaml` の `weight` も同じ。公式の比率ではない）。
項目を選ぶ参考に、GitHub Foundations の公開スキル一覧（Microsoft Learn の study guide）を読んだが、文は写していない。
理論書の節は `content/theory/NN-*.md` の見出し番号。**カード列は、カード作成者がカードIDを埋める**（空欄が穴）。
目標枚数は weight に比例（合計約 220）。

| 章（field） | weight | 目標 | 項目 | 節 | カード |
| --- | ---: | ---: | --- | --- | --- |
| 01-objects オブジェクトと参照 | 9 | 20 | 4種類のオブジェクト（blob・tree・commit・tag）と内容アドレス | 1・1-1〜1-3 |  Z-OBJ-001, Z-OBJ-002, Z-OBJ-003, Z-OBJ-010, S-OBJ-001, S-OBJ-008, S-OBJ-007 |
| | | | 参照（ブランチ・タグ・HEAD）と `refs/` の実体 | 2 |  Z-OBJ-004, S-OBJ-002 |
| | | | ハッシュ方式（sha1／sha256）と ref の保存形式（files／reftable）、`init.defaultBranch` | 2-1 |  Z-OBJ-006, S-OBJ-006, S-OBJ-011 |
| | | | 作業ツリー・index・リポジトリ、`status --short` と `diff` の対応 | 3 |  Z-OBJ-009, S-OBJ-004, S-OBJ-005 |
| | | | detached HEAD | 3-1 |  Z-OBJ-005, S-OBJ-003, S-OBJ-009, S-OBJ-012 |
| 02-setup 設定とリポジトリの開始 | 7 | 15 | 設定のスコープと優先順位、`--show-origin` | 1 |  Z-SET-001, Z-SET-002, S-SET-001 |
| | | | `user.name`／`user.email`、`user.useConfigOnly` | 1-1 |  S-SET-006 |
| | | | `git config set／get`（2.46）、エイリアス | 1-2 |  Z-SET-010 |
| | | | `includeIf "gitdir:"` | 1-3 |  Z-SET-003, S-SET-007 |
| | | | `init`／`init --bare`／`clone`／`clone --bare` | 2 |  Z-SET-004, S-SET-005 |
| | | | `.gitignore`（書式・置き場所・否定・追跡済みには効かない・`check-ignore`） | 3 |  Z-SET-005, Z-SET-006, S-SET-002, S-SET-003, S-SET-004, S-SET-008 |
| | | | `.gitattributes`（`text`・`eol`・`binary`・`export-ignore`）、`core.autocrlf` | 4・4-1 |  Z-SET-007, Z-SET-008, Z-SET-009 |
| 03-record 変更の記録 | 9 | 20 | `status` の読み方と `--short` の2文字 | 1 |  Z-OBJ-009, S-OBJ-004, S-REC-012 |
| | | | `add -u／.／-A`、`add -p` | 2・2-1 |  Z-REC-001, Z-REC-002, Z-REC-003, S-REC-001, S-REC-002, S-REC-003, S-REC-004 |
| | | | `commit`（`-m`・`-a`・`--allow-empty`・空メッセージ）、`--amend` | 3・3-1 |  Z-REC-004, Z-REC-005, Z-REC-013, S-REC-005 |
| | | | `diff`（作業ツリー／`--staged`／`HEAD`）、`-w`・`--word-diff` | 4 |  Z-REC-006, S-REC-011 |
| | | | `rm`・`rm --cached`・`mv`、リネームは推測 | 5 |  S-REC-009, S-REC-012 |
| | | | `restore`（`--staged`・`--source`・`-S -W`）、古い `checkout --`／`reset HEAD` | 6 |  Z-REC-007, Z-REC-008, Z-REC-009, S-REC-006, S-REC-007, S-REC-008 |
| 04-history 履歴を読む | 8 | 18 | `log` の形式と絞り込み（`--first-parent`・`-S`・`-G`・`--follow`・`-L`） | 1・1-1 |  Z-HIS-002, Z-HIS-003, Z-HIS-004, Z-HIS-005, S-HIS-004 |
| | | | `show`、リビジョンの書き方（`~`・`^`・`:/`・`^{tree}`） | 2・2-1 |  Z-OBJ-008, S-HIS-005, S-HIS-006, S-HIS-010 |
| | | | `A..B`／`A...B`（log と diff で意味が違う）、`merge-base` | 3・3-1・3-2 |  Z-HIS-006, Z-HIS-008, S-HIS-001, S-HIS-002, S-HIS-003 |
| | | | `blame` | 4 |  Z-HIS-013, S-HIS-008 |
| | | | `bisect`（手動・`run`・終了コード） | 5 |  Z-HIS-009, Z-HIS-010, Z-HIS-011, S-HIS-007 |
| 05-branch-merge ブランチとマージ | 10 | 22 | `branch`／`switch`／`checkout` の対応、未コミットの変更と切替 | 1・1-1 |  S-BRM-009 |
| | | | fast-forward とマージコミット、`--no-ff`／`--ff-only`、`ort` | 2 |  Z-BRM-001, Z-BRM-002, S-BRM-001, S-BRM-002 |
| | | | 3 方向マージ、`--squash` | 2-1・2-2 |  Z-BRM-003, S-BRM-003, S-BRM-004 |
| | | | 衝突の読み方、`ls-files -u`、解決の手順、`merge --abort` | 3 |  Z-BRM-004, Z-BRM-005, S-BRM-005 |
| | | | `merge.conflictStyle`（`merge`／`diff3`／`zdiff3`） | 3-1 |  Z-BRM-006 |
| | | | `--ours`／`--theirs`、`-X theirs` と `-s ours` の違い | 3-2 |  Z-BRM-007, S-BRM-006, S-BRM-007, S-BRM-008 |
| | | | ブランチの削除・改名、detached HEAD の救出 | 4・4-1 |  Z-BRM-008, S-BRM-010 |
| 06-rebase リベースと履歴の整理 | 8 | 18 | `rebase` の動作（ハッシュが変わる）、merge との使い分け、黄金律 | 1・1-1 |  S-RBS-001, S-RBS-002, S-RBS-011 |
| | | | rebase 中の `ours`／`theirs`（merge と逆）、`--continue`／`--skip`／`--abort` | 2 |  Z-RBS-002, S-RBS-003, S-RBS-010 |
| | | | `rebase -i`（pick・reword・squash・fixup・drop・edit・exec） | 3 |  Z-RBS-003, Z-RBS-004, Z-RBS-010, S-RBS-004, S-RBS-005 |
| | | | `commit --fixup`、`--autosquash` | 3-1 |  Z-RBS-005 |
| | | | `rebase --onto` | 4 |  Z-RBS-001 |
| | | | `ORIG_HEAD` と reflog での復旧 | 5 |  S-RBS-009 |
| | | | `cherry-pick`（`-x`・`-n`・範囲・マージには `-m`） | 6 |  Z-RBS-007, Z-RBS-008, S-RBS-006, S-RBS-007, S-RBS-008 |
| 07-undo 取り消しと復旧 | 9 | 20 | 取り消しの選び方（共有済みなら revert） | 1 |  S-UND-005 |
| | | | `reset --soft／--mixed／--hard`、未追跡と未コミットの扱い | 2・2-1 |  Z-UND-001, Z-UND-002, S-UND-001, S-UND-002 |
| | | | `revert`、マージの `revert -m 1` と再マージの罠、`Reapply` | 3・3-1 |  Z-UND-003, Z-UND-004, S-UND-006, S-UND-007 |
| | | | `reflog`、`HEAD@{n}`、期限（90 日・30 日）、`fsck --lost-found`、`gc` | 4・4-1 |  Z-UND-005, Z-UND-006, S-UND-003, S-UND-004 |
| | | | `stash`（`-u`・`pop --index`・`apply`・`branch`・衝突時は残る） | 5・5-1 |  Z-UND-007, Z-UND-008, Z-UND-012, S-UND-008, S-UND-009 |
| | | | `clean`（`-n`・`-f`・`-d`・`-x`） | 6 |  Z-UND-010, S-UND-010 |
| 08-remote リモートとタグ | 10 | 22 | `remote`・追跡ブランチ・`push -u`・`.git/config` の refspec | 1・1-1 |  Z-RMT-002, S-RMT-011 |
| | | | `fetch`（追跡ブランチだけ更新）、ahead／behind | 2 |  Z-RMT-003, S-RMT-001 |
| | | | `pull`（fetch＋取り込み）、divergent、`pull.rebase`／`pull.ff` | 3・3-1 |  Z-RMT-004, Z-RMT-005, S-RMT-002, S-RMT-003 |
| | | | push の拒否（non-fast-forward／fetch first／stale info） | 4-1 |  S-RMT-004 |
| | | | `--force` と `--force-with-lease`、force を受けた側の `pull --rebase` | 4-2 |  Z-RMT-006, S-RMT-005, S-RMT-006 |
| | | | `push.default simple`、upstream | 4-3 |  Z-RMT-010, S-RMT-007 |
| | | | リモートブランチの削除、`fetch --prune` | 5 |  Z-RMT-007, Z-RMT-008, S-RMT-010 |
| | | | 軽量タグと注釈付きタグ、`push` はタグを送らない、`--follow-tags`、タグの付け替え | 6 |  Z-RMT-009, S-RMT-008, S-RMT-009, S-RMT-012 |
| 09-advanced 大きめの運用 | 10 | 22 | `worktree`（同じブランチは二重に開けない・`prune`） | 1 |  Z-ADV-001, Z-ADV-002, S-ADV-001, S-ADV-002 |
| | | | サブモジュール（gitlink・`.gitmodules`・`protocol.file.allow`・`update --init`） | 2・2-1 |  Z-ADV-003, Z-ADV-004, Z-ADV-005, S-ADV-004, S-ADV-005, S-ADV-006 |
| | | | フック（`pre-commit`・`commit-msg`・`--no-verify`・`core.hooksPath`、clone されない） | 3 |  Z-ADV-006, Z-ADV-007, Z-ADV-008, S-ADV-007, S-ADV-008, S-ADV-009 |
| | | | 署名（SSH・`-S`・`tag -s`・`verify-commit`・`%G?`） | 4 |  Z-ADV-009, S-ADV-010 |
| | | | pack 化・`gc`・`gc.auto` | 5 |  S-ADV-012 |
| | | | `--depth`（`file://`）・`--filter=blob:none`・`sparse-checkout` | 6 |  Z-ADV-012, Z-ADV-013, S-ADV-011 |
| 10-github-collab GitHub での共同作業 | 12 | 26 | Git と GitHub の違い、公開範囲、HTTPS／SSH 認証 | 1・1-1・1-2 |  Z-GHC-014, Z-GHC-009 |
| | | | GitHub flow | 2 |  Z-GHC-013 |
| | | | Issue を閉じるキーワードと条件 | 3 |  S-GHC-001, S-GHC-002, S-GHC-003, S-GHC-004 |
| | | | PR（base／head・draft・共有リポジトリ型と fork 型）、`refs/pull/ID/head` | 4・4-1 |  Z-GHC-002, Z-GHC-010, S-GHC-011 |
| | | | レビュー3種、CODEOWNERS | 5 |  Z-GHC-005, Z-GHC-006, Z-GHC-007, S-GHC-008, S-GHC-009 |
| | | | マージ3方法が履歴に残すもの、squash のあとのブランチ再利用 | 6 |  S-GHC-005, S-GHC-006, S-GHC-007 |
| | | | ブランチ保護と rulesets | 7 |  S-GHC-013 |
| | | | fork と upstream の同期 | 8・8-1 |  Z-GHC-008, S-GHC-012 |
| | | | 署名の Verified | 9 |  S-GHC-014 |
| 11-github-safety GitHub Actions と安全な運用 | 8 | 17 | ワークフローの構造・用語・最小の例 | 1・1-1 |  Z-GHS-001, Z-GHS-002 |
| | | | イベント（`pull_request` と `pull_request_target` の違いなど） | 1-2 |  Z-GHS-005, Z-GHS-006, S-GHS-001, S-GHS-002 |
| | | | `GITHUB_TOKEN` と `permissions` | 2 |  S-GHS-004 |
| | | | secrets（fork に渡らない・マスキング・コマンドライン引数） | 3-1 |  S-GHS-003 |
| | | | スクリプトインジェクション・SHA 固定・self-hosted runner | 3-2 |  S-GHS-005, S-GHS-006, Z-GHS-007, Z-GHS-012 |
| | | | コミットした秘密は履歴に残る、対応の順序 | 4 |  S-GHS-007 |
| | | | Dependabot の3機能、push protection | 5・5-1 |  S-GHS-008, S-GHS-009 |

- 合計の目標は約 220 枚（20+15+20+18+22+18+20+22+22+26+17）。
- **扱わないもの**（機能・プラン・画面が変わりやすい／この教材の根拠で確かめられない）：Copilot・Codespaces・Projects・Pages・Marketplace・組織や課金の管理、GitHub Desktop・Mobile、GPG の鍵の準備、`git maintenance`、LFS。
- 〔補足〕と付いた記述は **カードにしない**。
