---
title: 取り消しと復旧（reset・revert・reflog・stash・clean）
order: 7
field: 取り消しと復旧
desc: reset の3つのモード（--soft／--mixed／--hard）と何が動くか、履歴を残して打ち消す revert とマージの revert の罠、reflog による復旧、stash（未追跡・index・衝突）、clean、到達不能オブジェクトと gc
---

# 取り消しと復旧（reset・revert・reflog・stash・clean）

この章が終わると、次のことができる。

- 「何を取り消したいか」から、**reset／revert／restore／amend** を選べる。
- `reset --soft`／`--mixed`／`--hard` が **HEAD・index・作業ツリーのどれを動かすか** を説明できる。
- 間違って `reset --hard` やブランチ削除をしても、**reflog から戻せる条件と戻せない条件** を言える。
- `stash` と `clean` を、**未追跡ファイル** の扱いに注意して使える。

教材全体での比重は **9%**（教材独自の配分）。実機は git 2.53.0。1 章のモデル（作業ツリー・index・HEAD・ブランチ）と 3 章の `restore` が前提。

---

## 1. まず「どの取り消しか」を決める

| 取り消したいもの | 使うもの | 履歴 |
| --- | --- | --- |
| 作業ツリーの未ステージの編集 | `git restore ファイル`（3 章） | 触らない |
| ステージ（index）への登録 | `git restore --staged ファイル` | 触らない |
| **まだ共有していない** 直前のコミット | `git reset`（または `commit --amend`） | **書き換える**（ブランチを巻き戻す） |
| **共有済みの** コミットの内容を打ち消す | **`git revert`** | **新しいコミットを足す**（過去は変えない） |
| 作業を一時的に脇へ置く | `git stash` | コミットではない |
| 追跡していないファイルを消す | `git clean` | 触らない |
| 消えたコミット・ブランチを取り戻す | `git reflog` から探す | |

**「共有済みなら revert、手元だけなら reset」** が基本。reset は履歴を巻き戻すので、push 済みのものに使うと相手の履歴とつながらなくなる（6 章の黄金律）。

---

## 2. git reset：ブランチを動かす

`git reset モード コミット` は、**今いるブランチの指す先を、指定したコミットへ動かす**。モードで **index と作業ツリーまで揃えるか** が変わる。

| モード | **HEAD（ブランチ）** | **index** | **作業ツリー** |
| --- | --- | --- | --- |
| `--soft` | 動く | **そのまま**（巻き戻した分は «ステージ済み» に見える） | そのまま |
| `--mixed`（**既定**） | 動く | **HEAD に合わせる** | そのまま |
| `--hard` | 動く | HEAD に合わせる | **HEAD に合わせる**（**未コミットの変更を捨てる**） |

同じ状態（`c1`→`c2`→`c3` の3コミット、さらに追跡中の `memo.txt` を未コミットで編集、未追跡の `untracked.txt` あり）から、3つのモードで `HEAD~1` へ戻した。

```
$ git init -q rs && cd rs
$ echo 1 > f.txt; echo m1 > memo.txt; git add .; git commit -qm 'c1'; echo 2 > f.txt; git commit -qam 'c2'; echo 3 > f.txt; git commit -qam 'c3'
$ echo local >> memo.txt; echo new > untracked.txt; git log --oneline; git status --short
29dce3b c3
1c332e9 c2
aca0f2b c1
 M memo.txt
?? untracked.txt
$ git reset --soft HEAD~1; git log --oneline; git status --short; git diff --staged --stat; cat f.txt
1c332e9 c2
aca0f2b c1
M  f.txt
 M memo.txt
?? untracked.txt
 f.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
3
$ git reset HEAD~1; git log --oneline; git status --short; git diff --stat; cat f.txt
Unstaged changes after reset:
M	f.txt
M	memo.txt
1c332e9 c2
aca0f2b c1
 M f.txt
 M memo.txt
?? untracked.txt
 f.txt    | 2 +-
 memo.txt | 1 +
 2 files changed, 2 insertions(+), 1 deletion(-)
3
$ git reset --hard HEAD~1; git log --oneline; git status --short; cat f.txt memo.txt
HEAD is now at 1c332e9 c2
1c332e9 c2
aca0f2b c1
?? untracked.txt
2
m1
$ cat .git/ORIG_HEAD | cut -c1-7; git reflog -3
29dce3b
1c332e9 HEAD@{0}: reset: moving to HEAD~1
29dce3b HEAD@{1}: commit: c3
1c332e9 HEAD@{2}: commit: c2
```

読み取れること。

- **`--soft`**：ログは `c2` まで戻ったが、`f.txt` は `M `（**ステージ済み**）で、内容は `3` のまま。「コミットだけ取り消して、直前のコミットの中身は残したい（やり直したい）」ときに使う。
- **`--mixed`**（既定）：`f.txt` は ` M`（**ステージされていない変更**）として作業ツリーに残る。出力の `Unstaged changes after reset:` は «index を戻したあと、作業ツリーに残っている変更» の一覧。
- **`--hard`**：`f.txt` が `2`、**`memo.txt` の未コミットの編集（`local`）も消えて `m1` に戻った**。未追跡の `untracked.txt` は **残る**（`reset` は追跡中のファイルだけを扱う）。
- `--hard` の実行後、`.git/ORIG_HEAD` に動く前の位置（`29dce3b`）が記録され、reflog にも `reset: moving to HEAD~1` が残った（実行で確かめた：`--soft` と `--mixed` でも、動く前のコミットが `ORIG_HEAD` に記録された）。

### 2-1. reset --hard から戻る

```
$ git reset --hard HEAD@{1}; git log --oneline; cat memo.txt
HEAD is now at 29dce3b c3
29dce3b c3
1c332e9 c2
aca0f2b c1
m1
```

- `git reset --hard HEAD@{1}` で、**動かす前のコミット（`c3`）に戻れた**（`HEAD@{1}` は «1つ前の HEAD の位置»）。コミットしていた内容は reflog から取り戻せる。
- **しかし `memo.txt` の未コミットの編集は戻らなかった**（`m1` のまま）。**一度もコミットや stash に入っていない変更は、`reset --hard` や `restore` で消えたら復元できない**。ここが最大の落とし穴。
- パスを付けた `git reset コミット -- ファイル` は «そのファイルの index を指定コミットに合わせる»（`HEAD` なら unstage）。HEAD は動かない（3 章の `restore --staged` と同じ）。

---

## 3. git revert：打ち消すコミットを足す

`git revert コミット` は、**そのコミットの変更を逆にしたコミットを新しく作る**。過去の履歴は変えないので、**共有済みのブランチでも安全**。

```
$ git init -q rv && cd rv
$ echo 1 > f.txt; git add f.txt; git commit -qm 'c1'; echo 2 > f.txt; git commit -qam 'c2: 2 にする'; echo 3 > g.txt; git add g.txt; git commit -qm 'c3: g を追加'
$ git revert HEAD~1 --no-edit
[main 86c8958] Revert "c2: 2 にする"
 Date: Fri Jan 2 04:00:00 2026 +0000
 1 file changed, 1 insertion(+), 1 deletion(-)
$ git log --oneline; cat f.txt
86c8958 Revert "c2: 2 にする"
92d5d9b c3: g を追加
9470189 c2: 2 にする
89f6da0 c1
1
$ git show --format=%B -s HEAD
Revert "c2: 2 にする"

This reverts commit 94701897631d91b50ad649fdb6fd89aef3707cee.

$ git revert -n HEAD~1; git status --short; git reset -q --hard
D  g.txt
```

- `c2` を revert すると、**`Revert "c2: 2 にする"` という新しいコミット**ができ、`f.txt` は `1` に戻った（`c3` の `g.txt` はそのまま。**途中のコミットだけを打ち消せる**）。メッセージに `This reverts commit …` が入る。
- `-n`（`--no-commit`）は **コミットせず** 変更だけを作業ツリーと index に出す（上は `g.txt` の削除が `D ` で出た）。複数を1コミットにまとめたいときに使う。
- 範囲 `A..B` も渡せる。**衝突したら rebase などと同じ `--continue`／`--abort`**。

### 3-1. マージコミットの revert と、その罠

マージコミットは親が2つあるので、**どちら側へ戻すか（`-m 親の番号`）** が要る。

```
$ git init -q rm && cd rm
$ echo base > b.txt; git add b.txt; git commit -qm 'base'
$ git switch -q -c feature; echo f > feat.txt; git add feat.txt; git commit -qm 'feature: 機能を追加'; git switch -q main
$ echo m > m.txt; git add m.txt; git commit -qm 'main: m'
$ git merge -q --no-ff feature -m 'feature を取り込む'; ls
b.txt
feat.txt
m.txt
$ git revert HEAD --no-edit
error: commit 3f1c10241f7531ea29596fdfe45981b6024b7579 is a merge but no -m option was given.
fatal: revert failed
(終了コード 128)
$ git revert -m 1 HEAD --no-edit; ls; git log --oneline
[main 8ebac99] Revert "feature を取り込む"
 Date: Fri Jan 2 21:00:00 2026 +0000
 1 file changed, 1 deletion(-)
 delete mode 100644 feat.txt
b.txt
m.txt
8ebac99 Revert "feature を取り込む"
3f1c102 feature を取り込む
db843ba main: m
13b51d7 feature: 機能を追加
21787f0 base
$ git merge feature; ls
Already up to date.
b.txt
m.txt
# feature に新しいコミットを足してからもう一度マージ
$ git switch -q feature; echo g > g.txt; git add g.txt; git commit -qm 'feature: g を追加'; git switch -q main; git merge -q feature -m '再マージ'; ls
b.txt
g.txt
m.txt
# 戻すには、まず «マージの取り消し» そのものを取り消す
$ git log --oneline --first-parent
89494a1 再マージ
8ebac99 Revert "feature を取り込む"
3f1c102 feature を取り込む
db843ba main: m
21787f0 base
$ git revert HEAD~1 --no-edit 2>&1 | head -2; ls
[main 6d72e0a] Reapply "feature を取り込む"
 Date: Sat Jan 3 06:00:00 2026 +0000
b.txt
feat.txt
g.txt
m.txt
```

読み取れること。

- `-m` なしだと `is a merge but no -m option was given` で失敗。**`-m 1`（第1親＝マージ先の `main`）側を基準**にして revert すると、`feature` の追加分（`feat.txt`）が消えた。
- **このあと同じブランチを `git merge feature` しても `Already up to date.`** で何も入らない。**マージ済みという記録（親リンク）は revert しても残る**ため、Git は «もう取り込んだ» と判断する。
- `feature` に新しいコミット（`g.txt`）を足して再マージしても、**入るのは新しい分だけ**（`g.txt` のみ。**元の `feat.txt` は戻ってこない**）。
- **元の内容を戻したいときは、«マージの revert» そのものを revert する**。上の最後は `Reapply "feature を取り込む"` というコミットができ、`feat.txt` が戻った。
- 〔版〕2.53 では、revert を revert したメッセージが `Reapply "…"` になった（古い版では `Revert "Revert …"`）〔補足：古い版の表示はこの環境では確かめていない〕。

---

## 4. git reflog：動いた記録から取り戻す

**HEAD やブランチが動いた履歴**（コミット・reset・切替・rebase …）を、**ローカルだけに**記録している。リポジトリごとの手元の記録で、`push` や `clone` では渡らない。

```
$ git init -q rl && cd rl
$ for i in 1 2 3 4; do echo $i > f.txt; git add f.txt; git commit -qm "c$i"; done; git log --oneline
c3e2a86 c4
7820722 c3
10d706e c2
e6caeb7 c1
$ git reset -q --hard HEAD~2; git log --oneline
10d706e c2
e6caeb7 c1
$ git reflog
10d706e HEAD@{0}: reset: moving to HEAD~2
c3e2a86 HEAD@{1}: commit: c4
7820722 HEAD@{2}: commit: c3
10d706e HEAD@{3}: commit: c2
e6caeb7 HEAD@{4}: commit (initial): c1
$ git reset -q --hard 'HEAD@{1}'; git log --oneline
c3e2a86 c4
7820722 c3
10d706e c2
e6caeb7 c1
$ git switch -q -c work; echo w > w.txt; git add w.txt; git commit -qm 'work: w'; git switch -q main; git branch -D work
Deleted branch work (was 2f661fe).
$ git reflog | head -4
c3e2a86 HEAD@{0}: checkout: moving from work to main
2f661fe HEAD@{1}: commit: work: w
c3e2a86 HEAD@{2}: checkout: moving from main to work
c3e2a86 HEAD@{3}: reset: moving to HEAD@{1}
$ git branch work-restored 'HEAD@{1}'; git log --oneline -1 work-restored
2f661fe work: w
$ git reflog show main | head -3; git log -g --format='%gd %gs' -2
c3e2a86 main@{0}: reset: moving to HEAD@{1}
10d706e main@{1}: reset: moving to HEAD~2
c3e2a86 main@{2}: commit: c4
HEAD@{0} checkout: moving from work to main
HEAD@{1} commit: work: w
$ git config gc.reflogExpire; echo "(終了コード $?)"
(終了コード 1)
```

- `HEAD@{n}` は «n 回前の HEAD の位置»、`ブランチ@{n}` はそのブランチの n 回前の位置。時間でも指せる（`HEAD@{yesterday}`）。
- `reset --hard HEAD~2` で `c3`・`c4` が消えたように見えたが、reflog に **`c4` が残っていた**。`git reset --hard 'HEAD@{1}'` で戻った。
- **ブランチを `-D` で消しても**、そのコミットは `HEAD@{1}: commit: work: w` として reflog に残り、`git branch 名前 'HEAD@{1}'` で名前を付け直せた（`@{n}` の番号は **操作を重ねるたびにずれる**ので、`reflog` を見て確かめてから）。
- 設定が無い（`gc.reflogExpire` を設定していない）ときの期限は、`man git-config` によれば **既定で 90 日（到達不能なエントリは 30 日）**。それを過ぎると `git gc` などで消える。

### 4-1. reflog も消えたあとは

```
$ git switch -q -c tmp; echo z > z.txt; git add z.txt; git commit -qm 'tmp: z'; git switch -q main; git branch -D tmp
Deleted branch tmp (was 88e6c29).
$ git reflog expire --expire=now --all
$ git fsck --lost-found | head -3
dangling commit 88e6c29bebabf14cda16d61555ecc694c6575a26
$ git gc --prune=now -q; git fsck --lost-found | head -3; echo '(出力なし = 到達不能なオブジェクトが消えた)'
(出力なし = 到達不能なオブジェクトが消えた)
```

- **ブランチも reflog もなくなっても、オブジェクトは `gc` が消すまで残る**。`git fsck --lost-found` は **どこからも指されていないオブジェクト**（`dangling commit`）を一覧する。それを `git branch 名前 ハッシュ` で救える。
- `git gc --prune=now` のあとは、その `dangling` が消えた（`fsck` の出力が空）。**通常の `gc` は «2週間より古い» 到達不能オブジェクトだけを消す**（`man git-gc` の `--prune` の既定）ので、すぐには消えない。
- 結論：**コミットされた内容は、ふつうは取り戻せる**。**戻せないのは、一度もコミット・stash に入っていない作業ツリーの変更**。

---

## 5. git stash：作業を脇へ置く

**未コミットの変更を保存して、作業ツリーを HEAD の状態に戻す**。ブランチを切り替える前などに使う。

```
$ git init -q st && cd st
$ printf 'a\nb\n' > f.txt; echo m > m.txt; git add .; git commit -qm 'c1'
$ echo edit >> f.txt; echo staged >> m.txt; git add m.txt; echo new > n.txt; git status --short
 M f.txt
M  m.txt
?? n.txt
$ git stash
Saved working directory and index state WIP on main: 0186cc8 c1
$ git status --short; git stash list
?? n.txt
stash@{0}: WIP on main: 0186cc8 c1
$ git stash show --stat; git stash show -p | head -8
 f.txt | 1 +
 m.txt | 1 +
 2 files changed, 2 insertions(+)
diff --git a/f.txt b/f.txt
index 422c2b7..d4950d6 100644
--- a/f.txt
+++ b/f.txt
@@ -1,2 +1,3 @@
 a
 b
+edit
$ git switch -q -c other; echo o > o.txt; git add o.txt; git commit -qm 'other'; git switch -q main
$ git stash pop -q; git status --short; git stash list
 M f.txt
 M m.txt
?? n.txt
$ git add m.txt; git stash -q; git stash pop --index -q; git status --short
 M f.txt
M  m.txt
?? n.txt
```

- 既定の `git stash` は **追跡中のファイルの、ステージ済みと未ステージの変更**を保存する。**`n.txt`（未追跡）は残った**（`?? n.txt` のまま）。
- `git stash list` で一覧（`stash@{0}` が最新）。`git stash show -p` で中身。
- **`git stash pop` は戻して一覧から消す**。`apply` は戻すが一覧に残す。
- **既定の `pop` は «ステージ済みだったか» を戻さない**（`m.txt` は `M ` ではなく ` M` で戻った。ただし **新規ファイルを `git add` してあった場合は、`--index` なしでも `A ` のまま戻る**。実行で確かめた）。**`--index` を付けるとステージ状態も戻る**（`M  m.txt`）。

### 5-1. 未追跡ファイルと衝突

```
$ git stash -u -m '作業中の途中'; git status --short; git stash list; ls
Saved working directory and index state On main: 作業中の途中
stash@{0}: On main: 作業中の途中
f.txt
m.txt
$ git stash pop -q; git status --short
 M f.txt
 M m.txt
?? n.txt
$ git stash -u -q; echo conflicting >> f.txt; git commit -qam 'f を別に変更'; git stash pop
Auto-merging f.txt
CONFLICT (content): Merge conflict in f.txt
On branch main
Changes to be committed:
  (use "git restore --staged <file>..." to unstage)
	modified:   m.txt

Unmerged paths:
  (use "git restore --staged <file>..." to unstage)
  (use "git add <file>..." to mark resolution)
	both modified:   f.txt

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	n.txt

The stash entry is kept in case you need it again.
$ git status --short; git stash list
UU f.txt
M  m.txt
?? n.txt
stash@{0}: WIP on main: 0186cc8 c1
$ git reset -q --hard; git stash list
stash@{0}: WIP on main: 0186cc8 c1
$ git stash drop
Dropped refs/stash@{0} (37db2e179672918b6b9beb3c77c3e6c138820501)
$ git stash list | wc -l
0
```

- **`git stash -u`**（`--include-untracked`）で **未追跡のファイル（`n.txt`）も** 一緒に保存される（`ls` に `n.txt` が無い）。`-a`（`--all`）は **無視されているファイル（`.gitignore` 対象）まで**含める。`-m` でメッセージを付けられる。
- **pop で衝突すると、stash は消えずに残る**（`The stash entry is kept in case you need it again.`）。解決してから `git stash drop` で消す。衝突を放置すると、stash を二重に適用してしまう事故が起きる。
- `git stash drop` で1つ消す、`git stash clear` で全部消す。drop したときに表示されるハッシュ（`Dropped refs/stash@{0} (…)`）が分かれば、あとから `git stash apply ハッシュ` で戻せる（実行で確かめた：drop が表示したハッシュを `git stash apply` に渡すと、変更が作業ツリーに戻った）。

```
$ echo a >> f.txt; git stash -q; git stash branch from-stash; git status --short; git branch --show-current; git stash list | wc -l
Switched to a new branch 'from-stash'
On branch from-stash
Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   f.txt

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	n.txt

no changes added to commit (use "git add" and/or "git commit -a")
Dropped refs/stash@{0} (b88cb90287e79f5618c3da888cd58feda01f9cd7)
 M f.txt
?? n.txt
from-stash
0
$ git add -A; git commit -qm 'stash から復元'; git switch -q main
```

- **`git stash branch 新ブランチ`** は、**stash した時点のコミットから新しいブランチを作って適用し、成功したら stash を消す**。«stash したあとで他のコミットが進んで衝突する» ときの逃げ道。

---

## 6. git clean：未追跡ファイルを消す

```
$ git init -q cl && cd cl
$ echo t > tracked.txt; printf '*.log\n' > .gitignore; git add .; git commit -qm c1
$ echo u > untracked.txt; mkdir newdir; echo x > newdir/x.txt; echo l > build.log
$ git clean
fatal: clean.requireForce is true and -f not given: refusing to clean
(終了コード 128)
$ git clean -n
Would remove untracked.txt
$ git clean -nd
Would remove newdir/
Would remove untracked.txt
$ git clean -nx
Would remove build.log
Would remove untracked.txt
$ git clean -fd; ls; git status --short --ignored
Removing newdir/
Removing untracked.txt
build.log
tracked.txt
!! build.log
$ echo l > build.log; git clean -fdx; ls -a | grep -c log
Removing build.log
0
```

- **安全装置**：`clean.requireForce` が既定で true。**`-f` を付けないと拒否する**。
- **必ず先に `-n`（`--dry-run`）で何が消えるか確認する**。
- 既定は **未追跡の「ファイルだけ」**。**ディレクトリは `-d`** を付けないと対象にならない（`-n` だけでは `newdir/` が出なかった）。
- **`.gitignore` で無視されているファイル（`build.log`）は `-x` を付けて初めて対象**（`-n` では出なかった）。`-fdx` で無視されたものも含めて **綺麗に全部消える**。**ビルド成果物を含め取り返せない**ので注意。
- `git clean` は **一度もコミットされていないものを消す**。`reflog` でも戻せない。

---

## 7. 判断の型

| 状況 | 使うもの |
| --- | --- |
| 直前のコミットのメッセージ・内容を直したい（未共有） | `git commit --amend`（3 章） |
| 直前のコミットを取り消して、変更は残したい | `git reset --soft HEAD~1`（または `--mixed`） |
| コミットも変更もすべて捨てたい | `git reset --hard コミット`（**未コミットの変更も消える**） |
| 公開済みのコミットの影響をなくしたい | `git revert コミット` |
| 公開済みのマージを取り消したい | `git revert -m 1 マージコミット`（のちに再マージするなら revert の revert） |
| reset してしまった | `git reflog` → `git reset --hard 'HEAD@{n}'` |
| ブランチを消してしまった | `git reflog` で探す → `git branch 名前 ハッシュ` |
| 作業を保留してブランチを移りたい | `git stash`（新規ファイルも持つなら `-u`）→ 戻ったら `pop` |
| stash を pop したら衝突した | 解決 → `git stash drop` |
| 未追跡ファイルを掃除したい | `git clean -n` で確認 → `-fd` |
| どこからも指されていないコミットを探す | `git fsck --lost-found` |

## 8. 落としやすい点

1. **`reset --hard` は未コミットの変更を永久に捨てる**。reflog は «コミットされた» 内容しか戻せない。
2. **reset のモードの既定は `--mixed`**。`--soft`：index と作業ツリーを残す、`--mixed`：index だけ戻す、`--hard`：全部戻す。
3. **`reset` は追跡中のファイルだけを扱う**。未追跡のファイルは `--hard` でも残る。
4. **共有済みのコミットに `reset` を使わない**。**`revert`** を使う。
5. **マージの `revert` は «マージ済み» の記録を消さない**。同じブランチを再マージしても元の内容は戻らない。**revert の revert** が要る。
6. **`git revert` は `-m` なしだとマージコミットで失敗する**。
7. **`stash` は未追跡ファイルを持たない**（`-u` で持つ）。`pop` は index の状態を戻さない（`--index`）。
8. **stash の `pop` が衝突すると stash は消えない**。解決したら自分で `drop`。
9. **`git clean` は `-n` で確認してから `-f`**。`-x` は `.gitignore` の対象まで消す。
10. **reflog はローカルだけ**で、期限（既定 90 日）がある。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| reset の `--soft`／`--mixed`／`--hard` が動かすもの | <https://git-scm.com/docs/git-reset>・実行：`resetmodes` ブロック |
| `reset --hard` は未コミットの変更を捨て、未追跡のファイルは残す | 実行：`resetmodes`・`resetfile` ブロック |
| `ORIG_HEAD` に動く前の位置が残る | 実行：`resetmodes` ブロック。<https://git-scm.com/docs/gitrevisions> |
| `git reset --hard HEAD@{1}` で戻る（コミット済みの分だけ） | 実行：`resetfile`・`reflog` ブロック |
| `revert` は逆のコミットを新しく作る。`-n` はコミットしない | <https://git-scm.com/docs/git-revert>・実行：`revert` ブロック |
| マージコミットの revert には `-m` が要る。revert 後の再マージでは元の変更が戻らず、revert の revert（`Reapply`）で戻る | <https://git-scm.com/docs/git-revert>・実行：`revertmerge` ブロック |
| reflog は HEAD とブランチの動きの記録、`@{n}`・`git log -g`・ブランチ復旧 | <https://git-scm.com/docs/git-reflog>・実行：`reflog` ブロック |
| `gc.reflogExpire` の既定は 90 日、`gc.reflogExpireUnreachable` は 30 日 | `man git-config`・<https://git-scm.com/docs/git-config> |
| `fsck --lost-found` は到達不能なオブジェクトを出し、`gc --prune=now` で消える。通常の prune は2週間より古いものだけ | <https://git-scm.com/docs/git-fsck>・<https://git-scm.com/docs/git-gc>・実行：`fsck` ブロック |
| `stash` は既定で未追跡を持たない。`-u`／`-a`、`pop --index`、`apply`、`branch` | <https://git-scm.com/docs/git-stash>・実行：`stash`／`stashu`／`stashbr` ブロック |
| pop が衝突すると stash は残る | 実行：`stashu` ブロック |
| `clean` は `-f` が要る、`-n` で確認、`-d`・`-x` の意味 | <https://git-scm.com/docs/git-clean>・`man git-config`（`clean.requireForce`）・実行：`clean` ブロック |
