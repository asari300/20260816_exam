---
title: リベース・cherry-pick・履歴の整理（rebase・rebase -i・--onto・cherry-pick）
order: 6
field: リベースと履歴の整理
desc: rebase は何をするか（コミットの作り直し）、merge との使い分け、衝突時の ours／theirs が逆になる点、対話的リベース（squash・fixup・reword・drop）、--autosquash、--onto、cherry-pick、ORIG_HEAD での復旧
---

# リベース・cherry-pick・履歴の整理（rebase・rebase -i・--onto・cherry-pick）

この章が終わると、次のことができる。

- `rebase` が **コミットを «付け替える» のではなく «作り直す»** ことを説明し、いつ使ってよいか判断できる。
- rebase 中の衝突で、`ours`／`theirs` が **merge と逆** であることを前提に解決できる。
- 対話的リベースで、コミットの **まとめ・並べ替え・メッセージ修正・削除** ができる。
- 特定のコミットだけを `cherry-pick` で別のブランチへ持っていける。

教材全体での比重は **8%**（教材独自の配分）。実機は git 2.53.0。マージは 5 章、取り消し全般は 7 章、force push は 8 章。

---

## 1. rebase：コミットを別の土台に作り直す

`git rebase 土台` は、**今のブランチにあって土台に無いコミットを一時的に外し、土台の先端から順に «もう一度適用»** する。

```text
 前:   A ── B ── (main)             後:   A ── B ── X' ── Y' ── (feature)
        \                                       (main = B)
         X ── Y ── (feature)
```

```
$ git init -q rb && cd rb
$ printf 'a\nb\nc\n' > f.txt; git add f.txt; git commit -qm 'A: f を作る'
$ git switch -q -c feature; echo x > x.txt; git add x.txt; git commit -qm 'X: x を追加'; echo y > y.txt; git add y.txt; git commit -qm 'Y: y を追加'; git switch -q main
$ echo g > g.txt; git add g.txt; git commit -qm 'B: g を追加（main）'
$ git log --oneline --graph --all --decorate
* 0dd77bc (HEAD -> main) B: g を追加（main）
| * df688ac (feature) Y: y を追加
| * 8d9af10 X: x を追加
|/  
* 316cd65 A: f を作る
$ git switch -q feature; git rebase main
Rebasing (1/2)
Rebasing (2/2)
Successfully rebased and updated refs/heads/feature.
$ git log --oneline --graph --all --decorate
* c9c57e5 (HEAD -> feature) Y: y を追加
* 873cf24 X: x を追加
* 0dd77bc (main) B: g を追加（main）
* 316cd65 A: f を作る
$ git switch -q main; git merge feature; git log --oneline --graph --decorate
Updating 0dd77bc..c9c57e5
Fast-forward
 x.txt | 1 +
 y.txt | 1 +
 2 files changed, 2 insertions(+)
 create mode 100644 x.txt
 create mode 100644 y.txt
* c9c57e5 (HEAD -> main, feature) Y: y を追加
* 873cf24 X: x を追加
* 0dd77bc B: g を追加（main）
* 316cd65 A: f を作る
```

読み取れること。

- 履歴が **枝分かれから一直線**になった。`feature` の2コミットは土台の `main`（`B`）の上に並んだ。
- **コミットのハッシュが変わった**：`X` `Y`（`8d9af10` `df688ac`）は、`873cf24` `c9c57e5` になった。**親が違えば別のコミット**（1 章：commit は親の名前を含む）。内容（差分）とメッセージ・作者・作者日時は同じだが、**別物**。古いコミットは名札を失っただけで残っている（5 節の復旧）。
- そのあと `main` から `git merge feature` すると、**`main` は `feature` の祖先なので fast-forward**（5 章）。履歴が一直線のまま取り込める。«rebase してから ff» が «履歴を一直線にしたい» ときの定番。
- `Rebasing (1/2)…` と出るのが **1コミットずつ適用している**様子。

### 1-1. merge との使い分け

| | merge | rebase |
| --- | --- | --- |
| 履歴 | **枝分かれと合流が残る**（マージコミット） | **一直線**（枝分かれが消える） |
| 既存のコミット | **変えない** | **作り直す**（ハッシュが変わる） |
| 衝突の解決 | **1回**で済む | **コミットごと**に起きうる |
| 共有済みのブランチ | **安全** | **危険**（下の黄金律） |

- **rebase は既定ではマージコミットを再現せず、一直線に並べ直す**（実行で確かめた：`F` と `G` を `MG` でマージした `g` を `main` へ rebase すると、`MG` が消えて `F`・`G` が一列に並んだ）。**すでに土台に同じ変更がある（cherry-pick 済みなど）コミットは自動で飛ばされる**（`skipped previously applied commit` の hint。実行で確かめた）。

> **黄金律**：**他の人が取得した可能性のあるコミットを、rebase してはいけない**。ハッシュが変わるので、相手の履歴とつながらなくなる。**まだ自分しか持っていない（push していない、または自分専用のブランチ）コミットなら、自由に整えてよい**。push 済みのものを書き換えたときは force push が要る（8 章）。

---

## 2. rebase 中の衝突：ours と theirs が逆

衝突すると rebase は止まる。**今いるのは «適用中の1コミット» の途中**。

```
$ git init -q rc && cd rc
$ printf 'title: base\nbody: keep\n' > doc.txt; git add doc.txt; git commit -qm 'doc'
$ git switch -q -c feature; sed -i 's/title: base/title: FEATURE/' doc.txt; git commit -qam 'feature: title を FEATURE に'; git switch -q main
$ sed -i 's/title: base/title: MAIN/' doc.txt; git commit -qam 'main: title を MAIN に'
$ git switch -q feature
$ git rebase main
Rebasing (1/1)
Auto-merging doc.txt
CONFLICT (content): Merge conflict in doc.txt
error: could not apply 97558f4... feature: title を FEATURE に
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
hint: You can instead skip this commit: run "git rebase --skip".
hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
hint: Disable this message with "git config set advice.mergeConflict false"
Could not apply 97558f4... # feature: title を FEATURE に
(終了コード 1)
$ git status | head -8
interactive rebase in progress; onto ee22e1a
Last command done (1 command done):
   pick 97558f4 # feature: title を FEATURE に
No commands remaining.
You are currently rebasing branch 'feature' on 'ee22e1a'.
  (fix conflicts and then run "git rebase --continue")
  (use "git rebase --skip" to skip this patch)
  (use "git rebase --abort" to check out the original branch)
$ cat doc.txt
<<<<<<< HEAD
title: MAIN
=======
title: FEATURE
>>>>>>> 97558f4 (feature: title を FEATURE に)
body: keep
$ git checkout --ours doc.txt; cat doc.txt; git checkout --theirs doc.txt; cat doc.txt
Updated 1 path from the index
title: MAIN
body: keep
Updated 1 path from the index
title: FEATURE
body: keep
# 解決：両方を残す
$ printf 'title: MAIN+FEATURE\nbody: keep\n' > doc.txt; git add doc.txt; git rebase --continue
[detached HEAD 5530232] feature: title を FEATURE に
 1 file changed, 1 insertion(+), 1 deletion(-)
Successfully rebased and updated refs/heads/feature.
$ git log --oneline --graph --decorate
* 5530232 (HEAD -> feature) feature: title を FEATURE に
* ee22e1a (main) main: title を MAIN に
* 7ad3735 doc
$ git switch -q main
```

読み取れること。

- `git status` は **`interactive rebase in progress`**（通常の rebase でも2.53ではこう表示された。実行で確かめると、`.git/rebase-merge/` に `interactive` というファイルが作られていた。2.53 の rebase は内部で対話的リベースと同じ仕組みを使うため〔補足：実装の経緯は未確認〕）と、残りのコマンド数、次にすることを示す。
- マーカーの `<<<<<<< HEAD` 側（上）が **土台側（`main` の内容）**、`>>>>>>> 97558f4 (…)` の側（下）が **今適用しようとしているコミット（自分のブランチの変更）**。
- したがって **`git checkout --ours` は土台側（`MAIN`）、`--theirs` は自分のコミット側（`FEATURE`）**。**merge では今いるブランチが ours だった（5 章）ので、意味が逆**。理由は、rebase が «土台の上に自分のコミットを1つずつ適用していく» ため、**作業中の HEAD は土台側**だから。
- 解決の手順は merge と同じ：**マーカーを消す → `git add` → `git rebase --continue`**（コミットはここで作られる）。別のコマンド：

| コマンド | 意味 |
| --- | --- |
| `git rebase --continue` | 解決して次のコミットへ進む |
| `git rebase --skip` | **今のコミットを捨てて**次へ |
| `git rebase --abort` | **rebase を始める前の状態に戻す** |

```
$ git switch -q -c f2 main~1; sed -i 's/title: base/title: F2/' doc.txt; git commit -qam 'f2: title'
$ git rebase main
Rebasing (1/1)
Auto-merging doc.txt
CONFLICT (content): Merge conflict in doc.txt
error: could not apply 5d4f64f... f2: title
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
hint: You can instead skip this commit: run "git rebase --skip".
hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
hint: Disable this message with "git config set advice.mergeConflict false"
Could not apply 5d4f64f... # f2: title
(終了コード 1)
$ git rebase --abort; git status | head -2; git log --oneline -2
On branch f2
nothing to commit, working tree clean
5d4f64f f2: title
7ad3735 doc
```

- `--abort` 後は **元のブランチ（`f2`）の元のコミット（`5d4f64f`）に戻る**（ハッシュが同じ）。迷ったら止めて戻れる。

---

## 3. 対話的リベース：履歴を整える（git rebase -i）

`git rebase -i 範囲の手前` を実行すると、**やることの一覧（todo）がエディタで開く**。1行が1コミット（古い順）で、先頭の語を書き換えて保存すると、その通りに履歴が作り直される。

```
$ cat ../todo.txt
pick 56bef09 # WIP 1
pick 18e1d74 # typo
pick eb1f5c9 # feature part
pick d945e86 # fix typo
pick 10f67d1 # docs

# Rebase 81b1782..10f67d1 onto 81b1782 (5 commands)
#
# Commands:
# p, pick <commit> = use commit
# r, reword <commit> = use commit, but edit the commit message
# e, edit <commit> = use commit, but stop for amending
# s, squash <commit> = use commit, but meld into previous commit
# f, fixup [-C | -c] <commit> = like "squash" but keep only the previous
#                    commit's log message, unless -C is used, in which case
#                    keep only this commit's message; -c is same as -C but
#                    opens the editor
# x, exec <command> = run command (the rest of the line) using shell
# b, break = stop here (continue rebase later with 'git rebase --continue')
# d, drop <commit> = remove commit
# l, label <label> = label current HEAD with a name
# t, reset <label> = reset HEAD to a label
# m, merge [-C <commit> | -c <commit>] <label> [# <oneline>]
#         create a merge commit using the original merge commit's
#         message (or the oneline, if no original merge commit was
#         specified); use -c <commit> to reword the commit message
# u, update-ref <ref> = track a placeholder for the <ref> to be updated
#                       to this position in the new commits. The <ref> is
#                       updated at the end of the rebase
#
# These lines can be re-ordered; they are executed from top to bottom.
#
# If you remove a line here THAT COMMIT WILL BE LOST.
#
# However, if you remove everything, the rebase will be aborted.
#
```

| コマンド | 動作 |
| --- | --- |
| `pick` | そのまま使う |
| `reword` | 使うが、**メッセージを編集** |
| `edit` | そこで止まる（中身を直して `commit --amend` → `rebase --continue`） |
| `squash` | **1つ前のコミットに合体**。メッセージも結合して編集 |
| `fixup` | 1つ前に合体。**メッセージは前のものだけ使う** |
| `drop` | **そのコミットを捨てる**（行を消すのと同じ） |
| `exec` | シェルのコマンドを実行（各コミットでテストするなど） |

行の順番を入れ替えると **コミットの順番が変わる**。**行を全部消すと中止**される。

次の履歴を整理した。5つを、`WIP 1` は **reword**、`typo` と `fix typo` は **fixup**、`docs` は **drop**、`feature part` はそのまま。編集は環境変数 `GIT_SEQUENCE_EDITOR`（todo を編集するコマンド）と `GIT_EDITOR`（メッセージ用）に小さなスクリプトを指定して自動化した（実際には手で編集する）。

```
$ git init -q ia && cd ia
$ echo 1 > f.txt; git add f.txt; git commit -qm '初期'
$ echo WIP > w.txt; git add w.txt; git commit -qm 'WIP 1'
$ echo t >> w.txt; git commit -qam 'typo'
$ echo F >> w.txt; git commit -qam 'feature part'
$ echo t2 >> w.txt; git commit -qam 'fix typo'
$ echo doc > d.txt; git add d.txt; git commit -qm 'docs'
$ git log --oneline
10f67d1 docs
d945e86 fix typo
eb1f5c9 feature part
18e1d74 typo
56bef09 WIP 1
81b1782 初期
$ GIT_SEQUENCE_EDITOR=../tools/seq.sh GIT_EDITOR=../tools/msg.sh git rebase -i HEAD~5
Rebasing (1/5)
[detached HEAD f1909b2] 機能 f を追加する
 Date: Fri Jan 2 19:00:00 2026 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 w.txt
Rebasing (2/5)
Rebasing (3/5)
Rebasing (4/5)
Rebasing (5/5)
Successfully rebased and updated refs/heads/main.
$ git log --oneline
6b7f6f1 feature part
96b9cab 機能 f を追加する
81b1782 初期
```

- 結果は2コミット。`WIP 1` は新しいメッセージ `機能 f を追加する` になり、`typo` はそこに溶けた。**`fix typo` は «1つ前（`feature part`）» に溶けた**（下の落とし穴）。`docs` は消えた。
- **`fixup` と `squash` は «リストの1つ前のコミット» に合体する**。`pick` の順番を並べ替えたときは、合体先も変わる。
- 合体してもファイルの内容は残る：`typo`・`fix typo` の変更は **差分としては合体先に取り込まれている**（コミットが消えるのではなく、内容が前のコミットの一部になる）。

### 3-1. 直し忘れの印を付ける：--fixup と --autosquash

**あとで特定のコミットに合体したいと分かっているなら、先に印を付けて commit** できる。

```
$ git init -q as && cd as
$ echo 1 > f.txt; git add f.txt; git commit -qm 'f を作る'; echo 2 > g.txt; git add g.txt; git commit -qm 'g を作る'; echo 3 > h.txt; git add h.txt; git commit -qm 'h を作る'
$ echo 22 > g.txt; git add g.txt; git commit -q --fixup=HEAD~1
$ git log --oneline
a0ad339 fixup! g を作る
acfc17d h を作る
6840672 g を作る
046f05f f を作る
$ GIT_SEQUENCE_EDITOR=true git rebase -i --autosquash --root
Rebasing (1/4)
Rebasing (2/4)
Rebasing (3/4)
Rebasing (4/4)
Successfully rebased and updated refs/heads/main.
$ git log --oneline; git show --stat --format=%s HEAD~1 | tail -3
5427aba h を作る
bbf855f g を作る
046f05f f を作る

 g.txt | 1 +
 1 file changed, 1 insertion(+)
```

- `git commit --fixup=コミット` は、メッセージが **`fixup! 対象の件名`** のコミットを作る。
- `git rebase -i --autosquash` は、**todo の中でその行を対象の直後に自動で並べ、`fixup` にしてくれる**。上は `GIT_SEQUENCE_EDITOR=true` で todo をそのまま採用した（手で開いて確認するのが普通）。`--root` は最初のコミットを含めて全部を対象にする。
- 結果は4コミットが3コミットになり、`g を作る` に `g.txt` の修正が溶けた。
- 設定 `rebase.autoSquash`（既定で `--autosquash` になる）もある（実行で確かめた：`-c rebase.autoSquash=true` で `--autosquash` なしの `rebase -i --root` が `fixup!` のコミットを対象に合体させ、3コミットが2コミットになった）。

---

## 4. --onto：土台を指定して付け替える

3 引数の形 **`git rebase --onto 新しい土台 古い土台 対象`** は、**«古い土台の次から対象までのコミット» を新しい土台の上に載せ替える**。

```
$ git init -q on && cd on
$ echo m > m.txt; git add m.txt; git commit -qm 'M1'
$ git switch -q -c topicA; echo a > a.txt; git add a.txt; git commit -qm 'A1'
$ git switch -q -c topicB; echo b1 > b1.txt; git add b1.txt; git commit -qm 'B1'; echo b2 > b2.txt; git add b2.txt; git commit -qm 'B2'
$ git switch -q main; echo m2 > m2.txt; git add m2.txt; git commit -qm 'M2'
$ git log --oneline --graph --all --decorate
* 3f4bc20 (HEAD -> main) M2
| * b61b7f2 (topicB) B2
| * d94f3a2 B1
| * 1d1cf9c (topicA) A1
|/  
* 6470555 M1
$ git rebase --onto main topicA topicB
Rebasing (1/2)
Rebasing (2/2)
Successfully rebased and updated refs/heads/topicB.
$ git log --oneline --graph --all --decorate
* 9cce560 (HEAD -> topicB) B2
* 35b663b B1
* 3f4bc20 (main) M2
| * 1d1cf9c (topicA) A1
|/  
* 6470555 M1
```

- 左端のコミット `A1`（`topicA`）の上に `topicB` が作られていたが、`topicB` の2コミット（`B1`・`B2`）だけを **`main` の上に** 載せ替えた。`topicA` は元のまま。
- 「**作業ブランチを間違ったブランチから切ってしまった**」「**途中のブランチ（A）は取り込まず、その上の作業（B）だけ先に出したい**」ときの形。

---

## 5. 失敗したら戻る：ORIG_HEAD と reflog

rebase や reset のような **大きく動かす操作の前の位置は、`ORIG_HEAD` に記録される**。

```
$ git reflog -3
9cce560 HEAD@{0}: rebase (finish): returning to refs/heads/topicB
9cce560 HEAD@{1}: rebase (pick): B2
35b663b HEAD@{2}: rebase (pick): B1
$ git reset --hard ORIG_HEAD; git log --oneline --graph --all --decorate | head -4
HEAD is now at b61b7f2 B2
* 3f4bc20 (main) M2
| * b61b7f2 (HEAD -> topicB) B2
| * d94f3a2 B1
| * 1d1cf9c (topicA) A1
```

- `git reflog` には `rebase (pick): B2` のように **操作の記録**が残る。**rebase をやり直したいときは `git reset --hard ORIG_HEAD`** で、元の `B2`（`b61b7f2`）に戻れた（`topicB` が元の位置に）。
- ただし **`ORIG_HEAD` は次の大きな操作で上書きされる**。確実に戻すなら reflog（7 章）から `HEAD@{n}` で探す。
- **`reset --hard` は未コミットの変更も捨てる**ので、作業ツリーを綺麗にしてから使う（7 章）。

---

## 6. cherry-pick：特定のコミットだけを持ってくる

`git cherry-pick コミット` は、**そのコミットの差分を、今いるブランチへ «新しいコミット» として適用**する。

```
$ git init -q cp && cd cp
$ echo base > f.txt; git add f.txt; git commit -qm 'base'
$ git switch -q -c develop; echo 1 > a.txt; git add a.txt; git commit -qm 'develop: a'; echo bugfix > fix.txt; git add fix.txt; git commit -qm 'develop: バグ修正'; echo 2 > b.txt; git add b.txt; git commit -qm 'develop: b'
$ git switch -q main
$ git cherry-pick develop~1
[main 9672163] develop: バグ修正
 Date: Sun Jan 4 18:00:00 2026 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 fix.txt
$ git log --oneline --graph --all --decorate
* 9672163 (HEAD -> main) develop: バグ修正
| * ee21179 (develop) develop: b
| * 1bf833d develop: バグ修正
| * cb58ff9 develop: a
|/  
* ad88010 base
$ git cherry-pick -x develop~2; git log -1 --format=%B
[main fc46b02] develop: a
 Date: Sun Jan 4 16:00:00 2026 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 a.txt
develop: a

(cherry picked from commit cb58ff94f47b1739cb2687ef120cdd99121a6992)

$ git switch -q -c rel main~2
$ git cherry-pick -n develop~2; git status --short; git diff --staged --stat; git reset -q --hard
A  a.txt
 a.txt | 1 +
 1 file changed, 1 insertion(+)
$ git cherry-pick develop~2..develop; git log --oneline
[rel 20a0e3d] develop: バグ修正
 Date: Sun Jan 4 18:00:00 2026 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 fix.txt
[rel 99ceece] develop: b
 Date: Sun Jan 4 20:00:00 2026 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 b.txt
99ceece develop: b
20a0e3d develop: バグ修正
ad88010 base
$ git switch -q main; git merge -q --no-ff -m 'develop を取り込む' develop; git cherry-pick HEAD 2>&1 | head -3
error: commit 7bf1d47868d3b6a01c863efc4c0abb4f3cb870c8 is a merge but no -m option was given.
fatal: cherry-pick failed
$ git switch -q -c rel2 main~1; git cherry-pick -m 1 main; git log --oneline -2
[rel2 fe8c123] develop を取り込む
 Date: Mon Jan 5 10:00:00 2026 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 b.txt
fe8c123 develop を取り込む
fc46b02 develop: a
```

- 元の `develop` の「バグ修正」は残ったまま、`main` に **同じ変更の別のコミット**ができた（ハッシュが違う）。作者・作者日時は元のまま（`Date:` が元の日時）。
- **`-x`** は、メッセージの末尾に **`(cherry picked from commit …)`** を付ける。**どこから来たかの記録**で、公開済みのブランチ間で使うのが慣習。
- **`-n`**（`--no-commit`）は **コミットせず index に入れるだけ**（`A  a.txt`）。複数をまとめて1コミットにしたいときに使う。
- **`A..B` の範囲**を渡すと、`A` の次から `B` までを順に適用する（**`A` 自身は含まない**）。上は `develop~2..develop`（バグ修正と b の2つ）。
- **マージコミットには `-m 親の番号` が要る**：なければ `is a merge but no -m option was given`。`-m 1` は «第1親を基準にした差分を適用する» の意味。
- 衝突したら rebase と同様に **`--continue`／`--skip`／`--abort`**。**cherry-pick の衝突では `--ours` が今いるブランチ（HEAD）側、`--theirs` が持ってきたコミット側**（実行で確かめた：main の `M` に `o` の `O` を cherry-pick して衝突させると、`checkout --ours` で `M`、`--theirs` で `O` になった）。
- **同じ変更を cherry-pick とマージの両方で入れると、あとのマージで衝突や重複が起きうる**〔補足：一般的な性質。実行は未確認〕。

---

## 7. 判断の型

| 状況 | どうする |
| --- | --- |
| まだ push していない自分のブランチを main の先端に載せたい | `git rebase main`（その後 `merge --ff-only`） |
| 共有済みのブランチを最新に追従させたい | **rebase せず** `merge`（または相手が方針を決める） |
| rebase で衝突した | 解決して `add` → `rebase --continue`。無理なら `--abort` |
| rebase 中の `--ours` は？ | **土台側**。自分のコミットは `--theirs` |
| 作業中の細かいコミットをまとめたい | `git rebase -i`（`fixup`／`squash`） |
| 直前のコミットのメッセージだけ直す | `git commit --amend`（3 章） |
| 数個前のコミットのメッセージを直す | `git rebase -i` で `reword` |
| 不要なコミットを消したい | `git rebase -i` で `drop` |
| あるコミットだけ別のブランチに欲しい | `git cherry-pick -x コミット` |
| ブランチを間違った土台から切った | `git rebase --onto 正しい土台 間違った土台 ブランチ` |
| rebase を失敗した、元に戻したい | 進行中なら `--abort`。終わった後は `reset --hard ORIG_HEAD`（または reflog） |

## 8. 落としやすい点

1. **rebase でハッシュが変わる**。push 済みのコミットに使うと履歴が分岐する。
2. **rebase 中の `ours` は土台側、`theirs` は自分のコミット**（merge と逆）。
3. **`fixup`／`squash` は «リストの1つ前» に合体する**。並べ替えたら合体先も変わる。
4. **`rebase -i` で行を全部消すと中止、一部の行を消すとそのコミットが失われる**（`drop` と同じ）。
5. **`cherry-pick` は «移動» ではなく «複製»**。元のブランチのコミットは残る。
6. **`cherry-pick A..B` は A を含まない**。
7. **マージコミットの cherry-pick は `-m` が必須**。
8. **途中で止まったまま別の作業をしない**。`git status` に `rebase in progress` が出ていないか見る。
9. **`ORIG_HEAD` はすぐ上書きされる**。大事なときは reflog で確かめる。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| rebase はコミットを土台の上に作り直し、ハッシュが変わる。祖先になるので後の merge は fast-forward | <https://git-scm.com/docs/git-rebase>・実行：`rebase` ブロック |
| rebase 中の衝突では `HEAD` 側（`--ours`）が土台、自分のコミットが `--theirs` | <https://git-scm.com/docs/git-rebase>（衝突の節）・実行：`rbconflict` ブロック |
| `--continue`・`--skip`・`--abort` | <https://git-scm.com/docs/git-rebase>・実行：`rbconflict`／`abort` ブロック |
| 対話的リベースの todo のコマンド（pick・reword・edit・squash・fixup・drop・exec …） | 実行：`todo` ブロック（Git が出す一覧）。<https://git-scm.com/docs/git-rebase>（Interactive mode） |
| `fixup` は1つ前のコミットに合体しメッセージは前のものを使う、`drop` で捨てる、`reword` でメッセージ変更 | 実行：`interactive` ブロック |
| `commit --fixup` と `rebase -i --autosquash` で自動的に並べて fixup にする | <https://git-scm.com/docs/git-commit>・<https://git-scm.com/docs/git-rebase>・実行：`autosquash` ブロック |
| `rebase --onto 新 古 対象` は、古い土台の次から対象までを新しい土台へ載せ替える | <https://git-scm.com/docs/git-rebase>・実行：`onto` ブロック |
| `ORIG_HEAD` は大きく動かす操作の前の位置、reflog に操作が残る | <https://git-scm.com/docs/gitrevisions>・実行：`recover` ブロック |
| cherry-pick は新しいコミットを作る（作者日時は元のまま）、`-x`・`-n`・範囲・マージには `-m` | <https://git-scm.com/docs/git-cherry-pick>・実行：`cherry` ブロック |
| `GIT_SEQUENCE_EDITOR` は todo の編集コマンド | <https://git-scm.com/docs/git-var>（`GIT_SEQUENCE_EDITOR` の項。`man git-rebase` にも記述） |
