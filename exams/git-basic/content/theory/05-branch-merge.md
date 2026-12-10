---
title: ブランチとマージ・衝突の解決（branch・switch・merge・conflict）
order: 5
field: ブランチとマージ
desc: ブランチの作成・切替・削除、fast-forward とマージコミット、--no-ff・--ff-only・--squash、衝突の読み方と解決、ours／theirs、merge.conflictStyle、detached HEAD の救出
---

# ブランチとマージ・衝突の解決（branch・switch・merge・conflict）

この章が終わると、次のことができる。

- ブランチを作って切り替え、**ブランチとは «コミットを指す名前» にすぎない**ことを前提に操作できる。
- マージが **fast-forward になる条件** と、マージコミットが作られる条件を説明できる。
- 衝突のマーカーを読み、解決して、**マージを完了または中止**できる。
- `--squash`・`-X theirs`・`-s ours` の違いを混同しない。

教材全体での比重は **10%**（教材独自の配分）。実機は git 2.53.0。ブランチの実体は 1 章（`refs/heads` の1行のファイル）、履歴の読み方は 4 章を前提にする。

---

## 1. ブランチを作る・切り替える

ブランチは **コミットを指す名前**で、作るコストは1行のファイル。コミットすると **今いるブランチの指す先が進む**。

```
$ git init -q br && cd br
$ printf 'l1\nl2\nl3\n' > f.txt; git add f.txt; git commit -qm 'f を作る'
$ git branch feat; git branch
  feat
* main
$ git switch feat; git branch --show-current
Switched to branch 'feat'
feat
$ echo f1 > g.txt; git add g.txt; git commit -qm 'feat: g を追加'
$ git branch -vv
* feat 44adbe7 feat: g を追加
  main 88674fd f を作る
$ git switch -c quick; git switch -; git switch main
Switched to a new branch 'quick'
Switched to branch 'feat'
Switched to branch 'main'
$ git log --oneline --graph --all --decorate
* 44adbe7 (quick, feat) feat: g を追加
* 88674fd (HEAD -> main) f を作る
```

| やりたいこと | コマンド（新しい書き方） | 古い書き方（今も使われる） |
| --- | --- | --- |
| ブランチを作るだけ | `git branch 名前 [開始点]` | 同じ |
| 切り替える | `git switch 名前` | `git checkout 名前` |
| 作って切り替える | `git switch -c 名前 [開始点]` | `git checkout -b 名前` |
| 1つ前のブランチへ戻る | `git switch -` | `git checkout -` |
| コミットを直接見る（detached） | `git switch --detach 開始点` | `git checkout コミット` |
| 一覧／最新のコミットつき一覧 | `git branch`／`git branch -vv` | 同じ |
| 今のブランチ名 | `git branch --show-current` | |
| 削除 | `git branch -d 名前`（`-D` で強制） | 同じ |
| 名前を変える | `git branch -m 古 新` | 同じ |

- **`git switch` と `git restore` は 2.23 で、`checkout` の «ブランチを切り替える» と «ファイルを戻す» という2つの役割を分けるために入った**（3 章）。`checkout` は今も動き、記事や古い手順書で多く見る。ここでは `switch` を主に使う。
- `git branch feat` は **ブランチを作るだけで切り替えない**（上の `* main` のまま）。`git switch -c` は作って切り替える。
- `git branch -vv` の2列目は先端のコミット。リモート追跡ブランチと紐付いていれば `[origin/main]` と出る（8 章）。
- **開始点を省くと、今の HEAD から作る**。別のコミットやタグから作るときは明示する（`git switch -c hotfix v1`）。

### 1-1. 作業ツリーに変更があるときの切替

```
$ git switch -q edit-a; echo dirty >> doc.txt; git switch main
error: Your local changes to the following files would be overwritten by checkout:
	doc.txt
Please commit your changes or stash them before you switch branches.
Aborting
$ git restore doc.txt; git status --short
$ echo more >> new.txt; git switch main; git status --short
Switched to branch 'main'
?? new.txt
$ git add new.txt; git commit -qm n; git switch -q edit-a; git status --short
```

- 切り替え先で **同じファイルが違っていて、かつ手元に未コミットの変更がある** と、`git switch` は **`Your local changes to the following files would be overwritten by checkout` で拒否する**（変更を守るため）。コミットするか、`git stash`（7 章）で退避する。
- **切り替え先と無関係なファイル（未追跡の `new.txt` など）は、そのまま持ち越される**。ブランチごとに作業ツリーが分かれているわけではなく、**1つの作業ツリーを書き換えている**。
- `git switch -m` で «3 方向マージで持ち越す» こともできるが、衝突しうる（実行で確かめた：`-m` なしだと拒否されるのに、`git switch -m b` は切り替わり、作業ツリーのファイルに `<<<<<<< b` から `>>>>>>> local` のマーカーが入った）。

---

## 2. マージ：fast-forward とマージコミット

`git merge 相手` は **今いるブランチに、相手のブランチの変更を取り込む**。結果は2通り。

| 条件 | 結果 |
| --- | --- |
| 今いるブランチが **相手の祖先**（分岐していない） | **fast-forward**：ブランチの名札を前へ動かすだけ。**新しいコミットは作られない** |
| 両方に新しいコミットがある（**分岐している**） | **マージコミット**を作る（**親が2つ**。1 章の `parent` が2行） |

```
$ git merge feat
Updating 88674fd..44adbe7
Fast-forward
 g.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 g.txt
$ git log --oneline --graph --all --decorate
* 44adbe7 (HEAD -> main, quick, feat) feat: g を追加
* 88674fd f を作る
$ git branch -d feat quick; git branch
Deleted branch feat (was 44adbe7).
Deleted branch quick (was 44adbe7).
* main
```

- `Fast-forward` と出て、`main` が `feat` と同じ先端に進んだ。**履歴は一直線のまま**で、マージの痕跡は残らない。取り込んだ `feat` は名札だけなので消してよい（`git branch -d`）。

```
$ git switch -c topic; echo t > t.txt; git add t.txt; git commit -qm 'topic: t を追加'; git switch main
Switched to a new branch 'topic'
Switched to branch 'main'
$ echo m > m.txt; git add m.txt; git commit -qm 'main: m を追加'
$ git merge --ff-only topic
hint: Diverging branches can't be fast-forwarded, you need to either:
hint:
hint: 	git merge --no-ff
hint:
hint: or:
hint:
hint: 	git rebase
hint:
hint: Disable this message with "git config set advice.diverging false"
fatal: Not possible to fast-forward, aborting.
(終了コード 128)
$ git merge topic
Merge made by the 'ort' strategy.
 t.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 t.txt
$ git log --oneline --graph --decorate
*   328e6aa (HEAD -> main) Merge branch 'topic'
|\  
| * 7c83a31 (topic) topic: t を追加
* | 980a721 main: m を追加
|/  
* 44adbe7 feat: g を追加
* 88674fd f を作る
$ git cat-file -p HEAD | head -4
tree c3a2ed07d8fad7ce9cc6510e1b168cd9c2b50e71
parent 980a72126edeaede6414f75eb1458b84b4dd1281
parent 7c83a3161afd31356fdddccecef39d393d3199bc
author user <user@example.com> 1767319200 +0000
$ git switch -c topic2 -q; echo u > u.txt; git add u.txt; git commit -qm 'topic2: u を追加'; git switch -q main
$ git merge --no-ff topic2 -m 'topic2 を取り込む'
Merge made by the 'ort' strategy.
 u.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 u.txt
$ git log --oneline --graph --decorate | head -4
*   0299f9e (HEAD -> main) topic2 を取り込む
|\  
| * 996b125 (topic2) topic2: u を追加
|/  
$ git branch --merged
* main
  topic
  topic2
```

- `--ff-only` は **fast-forward できないときは何もせず失敗**（`fatal: Not possible to fast-forward, aborting.`）。「勝手にマージコミットを作りたくない」ときの安全弁。
- 分岐しているときは `Merge made by the 'ort' strategy.` とマージコミットが作られ、**親が2つ**になった。コミットメッセージは既定で `Merge branch 'topic'`。
- **〔版〕`ort` が既定のマージ戦略になったのは 2.34**（リリースノート 2.34.0）。それ以前の既定は `recursive`。
- **`--no-ff`** は fast-forward できる場合でも **マージコミットを作る**（上の `topic2`）。«この作業はこのブランチで行った» という痕跡を残したいときに使う。
- 設定 `merge.ff`（`false`＝常に `--no-ff`、`only`＝`--ff-only`）で既定を変えられる〔補足：`man git-config` の記述による。実行は未確認〕。
- `git branch --merged` は **今のブランチに取り込み済み**のブランチ、`--no-merged` は未取り込みのブランチ。

### 2-1. マージの仕組み：3 方向（three-way）

Git は **3つのコミット** を比べる：自分側の先端（`ours`）、相手側の先端（`theirs`）、**共通の祖先（merge base）**。祖先から見て **片方だけが変えた箇所はその変更を採用し、両方が同じ箇所（または隣り合う行）を違う内容に変えたときに衝突**にする（実行で確かめた：5行のファイルで一方が2行目、他方が3行目を変えると `CONFLICT`、一方が1行目、他方が3行目なら自動でマージされた）。片方が消して片方が変えたときも衝突（`modify/delete`）。`git merge-base A B` で共通祖先が分かる（4 章）。

### 2-2. --squash：1つにまとめて取り込む

```
$ git switch -q -c topic3; echo 3a > s1.txt; git add s1.txt; git commit -qm 's1'; echo 3b > s2.txt; git add s2.txt; git commit -qm 's2'; git switch -q main
$ git merge --squash topic3
Updating 0299f9e..4b8d0cc
Fast-forward
Squash commit -- not updating HEAD
 s1.txt | 1 +
 s2.txt | 1 +
 2 files changed, 2 insertions(+)
 create mode 100644 s1.txt
 create mode 100644 s2.txt
$ git status --short
A  s1.txt
A  s2.txt
$ git commit -qm 'topic3 を1つにまとめて取り込む'; git log --oneline -2; git cat-file -p HEAD | grep -c parent
bdfef68 topic3 を1つにまとめて取り込む
0299f9e topic2 を取り込む
1
$ git branch --no-merged
  topic3
$ git branch -d topic3
error: the branch 'topic3' is not fully merged
hint: If you are sure you want to delete it, run 'git branch -D topic3'
hint: Disable this message with "git config set advice.forceDeleteBranch false"
(終了コード 1)
$ git branch -D topic3
Deleted branch topic3 (was 4b8d0cc).
```

- `--squash` は **相手の変更をまとめて index に入れるだけで、コミットしない**（`Squash commit -- not updating HEAD`）。自分でコミットして初めて履歴に載り、**そのコミットの親は1つだけ**（`grep -c parent` が 1）。
- したがって **`topic3` は «マージ済み» と記録されない**。`git branch --no-merged` に残り、`git branch -d` は `not fully merged` で拒否する。**中身は取り込んだのに名札の削除が拒否される**ので、確かめたうえで `-D`。
- 履歴のつながり（どのコミットが入ったか）が残らないので、**同じブランチを後で再びマージすると、同じ変更がまた衝突のもとになる**〔補足：一般的な性質。実行は未確認〕。

---

## 3. 衝突の解決

同じ行を両方が変えると、Git は **自動ではマージできない**。`merge` は途中で止まり、**作業ツリーにマーカーを書く**。

```
$ git init -q cf && cd cf
$ printf 'title: base\nbody: keep\nfooter: base\n' > doc.txt; git add doc.txt; git commit -qm 'doc'
$ git switch -c edit-a; sed -i 's/title: base/title: A/' doc.txt; git commit -qam 'a: title を A に'; git switch -q main
Switched to a new branch 'edit-a'
$ sed -i 's/title: base/title: B/; s/footer: base/footer: B/' doc.txt; git commit -qam 'main: title と footer を B に'
$ git merge edit-a
Auto-merging doc.txt
CONFLICT (content): Merge conflict in doc.txt
Automatic merge failed; fix conflicts and then commit the result.
(終了コード 1)
$ git status
On branch main
You have unmerged paths.
  (fix conflicts and run "git commit")
  (use "git merge --abort" to abort the merge)

Unmerged paths:
  (use "git add <file>..." to mark resolution)
	both modified:   doc.txt

no changes added to commit (use "git add" and/or "git commit -a")
$ cat doc.txt
<<<<<<< HEAD
title: B
=======
title: A
>>>>>>> edit-a
body: keep
footer: B
$ git ls-files -u
100644 02da2fccecfc70988b7b43e1d715d18fa6d1c18a 1	doc.txt
100644 56000c16be395c4bf49be12a4b9bd498e2d790ae 2	doc.txt
100644 b351deea1e1cd8dabbffdf480ea6ce86bfdd5019 3	doc.txt
$ git diff
diff --cc doc.txt
index 56000c1,b351dee..0000000
--- a/doc.txt
+++ b/doc.txt
@@@ -1,3 -1,3 +1,7 @@@
++<<<<<<< HEAD
 +title: B
++=======
+ title: A
++>>>>>>> edit-a
  body: keep
 -footer: base
 +footer: B
# 解決：title を AB にして、マーカーを消す
$ printf 'title: AB\nbody: keep\nfooter: B\n' > doc.txt; git add doc.txt; git status --short
M  doc.txt
$ git commit -q; git log --oneline --graph
*   a843f8e Merge branch 'edit-a'
|\  
| * 2923c82 a: title を A に
* | e98b43f main: title と footer を B に
|/  
* 4499bb9 doc
```

読み取れること。

- マージの結果は `CONFLICT (content)` ＋ **終了コード 1**。止まっているだけで、**`merge --abort` で元へ戻れる**。
- `git status` は `You have unmerged paths` と `both modified`。**衝突していない変更（`footer`）は自動で index に入っている**。
- ファイルの中は：

| マーカー | 意味 |
| --- | --- |
| `<<<<<<< HEAD` 〜 `=======` | **今いるブランチ側**（ours） |
| `=======` 〜 `>>>>>>> edit-a` | **取り込む側**（theirs。ラベルはブランチ名） |

- `git ls-files -u` の **ステージ番号 1・2・3** は «共通祖先・ours・theirs» の3つの版（1 章の「ステージ番号 0 は通常」の裏返し）。
- `git diff` は衝突中は **`diff --cc`（結合差分）** という形式で、両側との差を一度に出す。
- 解決の手順：**マーカー行を消して正しい内容にする → `git add` → `git commit`**（メッセージはエディタに既定が入る）。**`git add` が «解決した» という合図**。マーカーを消さずに add すると、そのままコミットされてしまう。
- `git merge --abort`、または `git merge --continue`（add 後。`git commit` でも可）。

### 3-1. マーカーの書式（merge.conflictStyle）

| 設定値 | 内容 |
| --- | --- |
| `merge`（**既定**） | ours と theirs の2つだけ |
| `diff3` | **共通祖先の版も出す**（`|||||||` で始まる区画） |
| `zdiff3` | `diff3` に加えて、**両側で同じ先頭・末尾の行を衝突の外へ出す** |

```
$ git init -q zd && cd zd
$ printf 'a\nb\nc\n' > f.txt; git add f.txt; git commit -qm base
$ git switch -q -c theirs; printf 'A\nT\nC\n' > f.txt; git commit -qam theirs; git switch -q main
$ printf 'A\nO\nC\n' > f.txt; git commit -qam ours
$ git merge theirs
Auto-merging f.txt
CONFLICT (content): Merge conflict in f.txt
Automatic merge failed; fix conflicts and then commit the result.
(終了コード 1)
$ cat f.txt
A
<<<<<<< HEAD
O
=======
T
>>>>>>> theirs
C
$ git merge --abort; git -c merge.conflictStyle=diff3 merge theirs >/dev/null; cat f.txt
<<<<<<< HEAD
A
O
C
||||||| b063e2b
a
b
c
=======
A
T
C
>>>>>>> theirs
$ git merge --abort; git -c merge.conflictStyle=zdiff3 merge theirs >/dev/null; cat f.txt
A
<<<<<<< HEAD
O
||||||| b063e2b
a
b
c
=======
T
>>>>>>> theirs
C
$ git merge --abort; git status --short
```

- 同じ衝突を3つの書式で出した。`diff3` は **衝突の区画に、変更されていない `A`・`C` の行まで含まれる**。`zdiff3` は **両方が同じに変えた `A` と `C` を区画の外へ出し**、本当に食い違う `O` と `T` だけが残る。**共通祖先が見えると、どちらの変更が «意図» かを判断しやすい**ので、`diff3`／`zdiff3` を勧める資料が多い。
- 既定は `merge`（`man git-config`）。設定で切り替える（`git config merge.conflictStyle zdiff3`）。**〔設定〕書式が違っても、解決の手順（マーカーを消して add）は同じ**。

### 3-2. ours／theirs で一方を選ぶ

```
# 先ほどのマージコミットを取り消して（7 章）、同じ衝突をもう一度起こす
$ git reset -q --hard HEAD~1
$ git merge edit-a
Auto-merging doc.txt
CONFLICT (content): Merge conflict in doc.txt
Automatic merge failed; fix conflicts and then commit the result.
(終了コード 1)
$ git checkout --ours doc.txt; cat doc.txt
Updated 1 path from the index
title: B
body: keep
footer: B
$ git checkout --theirs doc.txt; cat doc.txt
Updated 1 path from the index
title: A
body: keep
footer: base
$ git restore --merge doc.txt; head -3 doc.txt
<<<<<<< ours
title: B
=======
$ git merge --abort; git status --short
$ git merge -X theirs edit-a
Auto-merging doc.txt
Merge made by the 'ort' strategy.
 doc.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
(終了コード 0)
$ cat doc.txt; git log --oneline --graph | head -3
title: A
body: keep
footer: B
*   d309e13 Merge branch 'edit-a'
|\  
| * 2923c82 a: title を A に
$ git reset -q --hard HEAD~1
$ git merge -s ours edit-a -m 'ours 戦略'; cat doc.txt; git diff HEAD~1 --stat
Merge made by the 'ours' strategy.
title: B
body: keep
footer: B
$ git reset -q --hard HEAD~1
```

| やり方 | 何が起きるか |
| --- | --- |
| `git checkout --ours ファイル` | **ファイル全体を ours の版にする**（`git restore --ours` でも同じ） |
| `git checkout --theirs ファイル` | **ファイル全体を theirs の版にする**。上では `footer` も取り込み前の `base` に戻った（**衝突していない箇所も theirs の版になる**） |
| `git restore --merge ファイル` | マーカー付きの衝突状態を作り直す（ラベルは `ours`／`theirs`） |
| **`git merge -X theirs`** | **戦略オプション**：マージはそのまま行い、**衝突した箇所だけ** theirs を採用する。衝突しなかった変更（`footer: B`）は残る |
| **`git merge -s ours`** | **戦略**：マージコミットは作るが、**相手の内容は一切取り込まない**（ours の tree をそのまま使う）。«マージした» という記録だけ残る |

- **`-X theirs`（衝突箇所だけ theirs）と `-s ours`（相手の内容を捨てる）を混同しない**。上の実行で、`-X theirs` は `title: A`・`footer: B` の混合、`-s ours` は `diff --stat` が空（ours と同一の内容）。
- **`ours`／`theirs` の向きは `merge` と `rebase` で逆になる**（6 章）。merge では ours＝今いるブランチ、theirs＝取り込む側。
- 衝突解決を覚えさせる `git rerere`、視覚的な `git mergetool` もある〔補足：未実行。`man git-rerere`／`man git-mergetool` の存在のみ確認〕。

---

## 4. ブランチの削除・改名と detached HEAD の救出

- `git branch -d` は **取り込み済みのブランチだけ**消せる（`not fully merged` で拒否）。**«取り込み済み» の基準は、upstream が設定されていればその upstream、無ければ HEAD**（upstream には取り込み済みだが HEAD には未取り込みのブランチは、警告つきで消える。実行で確かめた）。`-D` は強制。**消えるのは名札だけで、コミットは reflog などから辿れる**（7 章）。
- `git branch -m 古 新` で改名。

```
$ git branch -m main trunk; git branch --show-current; git branch -m trunk main
trunk
```

### 4-1. detached HEAD で作業してしまったとき

```
$ git switch --detach main
HEAD is now at 2406dc7 n
$ echo d > d.txt; git add d.txt; git commit -qm 'detached で作業'
$ git switch main
Warning: you are leaving 1 commit behind, not connected to
any of your branches:

  f8f03d1 detached で作業

If you want to keep it by creating a new branch, this may be a good time
to do so with:

 git branch <new-branch-name> f8f03d1

Switched to branch 'main'
$ git reflog -4
2406dc7 HEAD@{0}: checkout: moving from f8f03d13a414551598d50ea719b3cd83e1acef7e to main
f8f03d1 HEAD@{1}: commit: detached で作業
2406dc7 HEAD@{2}: checkout: moving from edit-a to main
2923c82 HEAD@{3}: checkout: moving from main to edit-a
$ git branch rescue 'HEAD@{1}'; git log --oneline -1 rescue
f8f03d1 detached で作業
```

- detached HEAD でコミットしてから別のブランチへ切り替えると、**`Warning: you are leaving 1 commit behind, not connected to any of your branches`** と出る。**このコミットを指す名前が無くなる**ので、**そのときに `git branch 名前 ハッシュ` を打てば確実に残る**。
- 見逃しても、`git reflog` に `HEAD@{1}: commit: detached で作業` が残る（7 章）。`git branch rescue 'HEAD@{1}'` で名前を付けられた。**reflog は一定期間で消える**ので、早めに。

---

## 5. 判断の型

| 状況 | どうする |
| --- | --- |
| 新しい作業を始める | `git switch -c 名前` |
| 取り込みたいが履歴は一直線にしたい | 先に相手の先端へ `rebase`（6 章）してから `merge --ff-only` |
| 必ずマージコミットを作りたい | `git merge --no-ff` |
| 分岐していたら失敗させたい | `git merge --ff-only` |
| 小さな作業ブランチを1コミットで取り込みたい | `git merge --squash`（あとで `branch -D`） |
| 衝突した、やめたい | `git merge --abort` |
| 衝突した、片方に寄せたい | ファイル単位は `git checkout --ours/--theirs`、箇所単位は `-X ours/theirs` |
| 相手の変更を「取り込んだことにだけ」したい | `git merge -s ours` |
| どちらの変更が正しいか判断できない | `merge.conflictStyle diff3`／`zdiff3` で共通祖先を見る |
| detached HEAD でコミットしてしまった | `git branch 名前` を今すぐ（または `reflog`） |

## 6. 落としやすい点

1. **ブランチは作業ツリーを分けない**。切替で書き換わる。未コミットの変更が邪魔をしたら、コミットか stash。
2. **fast-forward のときはマージコミットが作られない**。履歴を残したければ `--no-ff`。
3. **衝突は `add` で解決済みになる**。マーカーが残っていないか `grep` で確かめてから。
4. **`--ours`／`--theirs` は «ファイル全体» を選ぶ**（衝突していない変更も捨てる）。箇所だけなら `-X`。
5. **`-X theirs` と `-s ours` は別物**。
6. **`--squash` したブランチは `branch -d` できない**。
7. **detached HEAD のコミットは、離れると名前が無い**。
8. **`merge` の ours は今いる側**。**`rebase` では逆**（6 章）。
9. **`git merge --abort` は «マージ開始前の状態» を再現しようとするが、衝突前に未コミットの変更があると完全には戻らないことがある**（`man git-merge`）。マージ前に作業ツリーを綺麗にする。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| ブランチは作るだけでは切り替わらず、コミットで先端が進む | <https://git-scm.com/docs/git-branch>・実行：`branch` ブロック |
| `switch -c`・`switch -`・`--detach`・`branch --show-current`・`branch -vv` | <https://git-scm.com/docs/git-switch>・実行：`branch` ブロック |
| `switch`／`restore` は 2.23 で導入 | `/usr/share/doc/git/RelNotes/2.23.0.adoc` |
| 未コミットの変更が上書きされるとき `switch` は拒否、無関係な未追跡ファイルは持ち越し | 実行：`switchdirty` ブロック |
| fast-forward ではコミットが作られず、分岐していればマージコミット（親2つ） | <https://git-scm.com/docs/git-merge>・実行：`ff`／`merge` ブロック |
| `--ff-only` は失敗する、`--no-ff` は常にマージコミット | <https://git-scm.com/docs/git-merge>・実行：`merge` ブロック |
| `ort` が既定の戦略になったのは 2.34 | `/usr/share/doc/git/RelNotes/2.34.0.adoc` |
| `--squash` は index に入れるだけでコミットせず、ブランチは未マージ扱い | <https://git-scm.com/docs/git-merge>・実行：`squash` ブロック |
| `branch -d` は未マージで拒否、`-D` で強制 | <https://git-scm.com/docs/git-branch>・実行：`squash` ブロック |
| 衝突時のマーカー、`ls-files -u` のステージ 1・2・3、`diff --cc` | <https://git-scm.com/docs/git-merge>（How conflicts are presented）・実行：`conflict` ブロック |
| `merge.conflictStyle` は既定 `merge`、`diff3` は共通祖先も出す、`zdiff3` は両側共通の行を外へ出す | `man git-config`・<https://git-scm.com/docs/git-config>・実行：`style` ブロック |
| `checkout --ours/--theirs` はファイル全体、`-X theirs` は衝突箇所だけ、`-s ours` は相手の内容を取り込まない | <https://git-scm.com/docs/git-merge>・実行：`ours` ブロック |
| detached HEAD から離れるときの警告と reflog による救出 | 実行：`detached` ブロック。<https://git-scm.com/docs/git-reflog> |
| `git branch -m` で改名 | 実行：`rename` ブロック |
| `git merge --abort` の注意（未コミットの変更） | `man git-merge`（--abort の項）・<https://git-scm.com/docs/git-merge> |
