---
title: リモートとタグ（remote・fetch・pull・push・追跡ブランチ・tag）
order: 8
field: リモートとタグ
desc: リモートと追跡ブランチ、fetch と pull の違い、divergent と pull.rebase、push の拒否と force（--force-with-lease）、upstream と push.default、ブランチ・タグの削除、軽量タグと注釈付きタグ
---

# リモートとタグ（remote・fetch・pull・push・追跡ブランチ・tag）

この章が終わると、次のことができる。

- **リモート追跡ブランチ**（`origin/main`）が «最後に確認したときのリモートの写し» であることを前提に、`fetch`・`pull`・`push` を使い分けられる。
- push が拒否される理由（`non-fast-forward`・`fetch first`）を読み、安全に解消できる。
- `--force` と `--force-with-lease` の違いを、実行結果で説明できる。
- タグを作り、**push しないとリモートに行かない**ことを踏まえて共有できる。

教材全体での比重は **10%**（教材独自の配分）。実機は git 2.53.0。リモートは **ローカルのベアリポジトリ**（`origin.git`）で、`alice` と `bob` の2人が clone して使う想定。通信は実行していないので、https／ssh の認証や `credential.helper` の設定は〔補足〕扱い（一般知識であり、実行では確かめていない）。

---

## 1. リモートと追跡ブランチ

**リモート**は «他のリポジトリの名前と URL の組» で、`.git/config` の `[remote "origin"]` に書かれる。`git clone` すると `origin` ができる。

```
$ git init -q --bare -b main origin.git
$ git init -q -b main alice && cd alice
$ echo 1 > a.txt; git add a.txt; git commit -qm 'a1'
$ git remote add origin ../origin.git; git remote -v
origin	../origin.git (fetch)
origin	../origin.git (push)
$ git push
fatal: The current branch main has no upstream branch.
To push the current branch and set the remote as upstream, use

    git push --set-upstream origin main

To have this happen automatically for branches without a tracking
upstream, see 'push.autoSetupRemote' in 'git help config'.

(終了コード 128)
$ git push -u origin main
To ../origin.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
$ git branch -vv
* main f14c5e9 [origin/main] a1
$ tail -8 .git/config
	bare = false
	logallrefupdates = true
[remote "origin"]
	url = ../origin.git
	fetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
	remote = origin
	merge = refs/heads/main
$ git remote show origin
* remote origin
  Fetch URL: ../origin.git
  Push  URL: ../origin.git
  HEAD branch: main
  Remote branch:
    main tracked
  Local branch configured for 'git pull':
    main merges with remote main
  Local ref configured for 'git push':
    main pushes to main (up to date)
$ git rev-parse main origin/main | cut -c1-7; cat .git/refs/remotes/origin/main | cut -c1-7
f14c5e9
f14c5e9
f14c5e9
```

読み取れること。

- `git remote add 名前 URL` で追加し、`git remote -v` で一覧。1つのリポジトリが複数のリモートを持てる。
- **`git push` は upstream が未設定だと失敗する**（`The current branch main has no upstream branch.`）。**`git push -u origin main`**（`--set-upstream`）で、初回に **ブランチとリモートのブランチを結び付ける**。
- `.git/config` の `[branch "main"]` の `remote = origin`・`merge = refs/heads/main` が結び付けの正体。`[remote "origin"]` の `fetch = +refs/heads/*:refs/remotes/origin/*` は **«リモートの `refs/heads/*` を、手元の `refs/remotes/origin/*` に写す»** という対応（refspec）。
- **`origin/main` は `refs/remotes/origin/main` というファイル（1 章の参照）**で、**`fetch`／`push` したときだけ更新される**。ネットワークに自動でつながるわけではない。`git rev-parse` で `main` と同じ値を示している。
- `git branch -vv` の `[origin/main]` が upstream。`git remote show origin` は **リモートに問い合わせて**、HEAD ブランチ・追跡状況・push の行き先を出す。

### 1-1. リモートの管理

```
$ git config --get-all remote.origin.fetch
+refs/heads/*:refs/remotes/origin/*
$ git remote rename origin up; git branch -vv | head -2; git remote rename up origin
* main e7dcc06 [up/main] a5
$ git remote set-url origin ../origin.git; git remote get-url origin
../origin.git
$ git remote remove origin; git remote -v; git branch -vv | head -2
* main e7dcc06 a5
```

- `git remote rename origin up` で、**追跡ブランチの名前も `up/…` に変わる**（`[up/feat]`）。
- `set-url` で URL を変える（https から ssh へ、など）、`remove` で削除。**remove すると、そのリモートの追跡ブランチと upstream の設定も消える**（最後の `git branch -vv` で `[…]` が消えた）。

---

## 2. fetch：取り込まずに、様子を見る

`git fetch` は **リモートの新しいコミットをダウンロードして、追跡ブランチ（`origin/main`）だけを更新する**。**自分のブランチと作業ツリーは変えない**。

```
# --- bob ---
$ echo b > b.txt; git add b.txt; git commit -qm 'b1（bob）'; git push -q
# --- alice ---
$ git status -sb
## main...origin/main
$ git fetch
From ../origin
   f14c5e9..f264f72  main       -> origin/main
$ git status -sb
## main...origin/main [behind 1]
$ git branch -vv; git log --oneline main..origin/main; git log --oneline origin/main..main | wc -l
* main f14c5e9 [origin/main: behind 1] a1
f264f72 b1（bob）
0
$ git rev-list --left-right --count main...origin/main
0	1
$ git diff --stat main origin/main
 b.txt | 1 +
 1 file changed, 1 insertion(+)
$ git merge --ff-only origin/main; git log --oneline
Updating f14c5e9..f264f72
Fast-forward
 b.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 b.txt
f264f72 b1（bob）
f14c5e9 a1
```

- bob が push した直後でも、alice の `git status` は «同期している» と表示する（**まだ fetch していないので、手元の `origin/main` は古いまま**）。`status -sb` が示す ahead／behind は、**最後に fetch した時点の追跡ブランチとの比較**。
- `git fetch` のあと **`[behind 1]`** になった。`From ../origin` と `f14c5e9..f264f72 main -> origin/main` は «追跡ブランチがここからここへ進んだ» の意味。
- 取り込む前に見られる：`git log main..origin/main`（相手にだけあるコミット。4 章の `..`）、`git diff main origin/main`、`git rev-list --left-right --count main...origin/main`（左＝自分だけ・右＝相手だけ）。
- 取り込みは `git merge origin/main`（fast-forward なら `--ff-only` で安全に）、または `git rebase origin/main`。

---

## 3. pull：fetch ＋ 取り込み

**`git pull` ＝ `git fetch` ＋（`git merge` または `git rebase`）**。どちらで取り込むかは設定で決まる。**自分と相手の両方が進んでいる（分岐＝divergent）とき**の挙動が、版と設定で変わる点。

```
$ echo a2 >> a.txt; git commit -qam 'a2（alice）'
# --- bob ---
$ git pull -q; echo b2 >> b.txt; git commit -qam 'b2（bob）'; git push -q
# --- alice ---
$ git fetch -q; git status -sb
## main...origin/main [ahead 1, behind 1]
$ git pull
hint: You have divergent branches and need to specify how to reconcile them.
hint: You can do so by running one of the following commands sometime before
hint: your next pull:
hint:
hint:   git config pull.rebase false  # merge
hint:   git config pull.rebase true   # rebase
hint:   git config pull.ff only       # fast-forward only
hint:
hint: You can replace "git config" with "git config --global" to set a default
hint: preference for all repositories. You can also pass --rebase, --no-rebase,
hint: or --ff-only on the command line to override the configured default per
hint: invocation.
fatal: Need to specify how to reconcile divergent branches.
(終了コード 128)
$ git pull --ff-only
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
$ git push
To ../origin.git
 ! [rejected]        main -> main (non-fast-forward)
error: failed to push some refs to '../origin.git'
hint: Updates were rejected because the tip of your current branch is behind
hint: its remote counterpart. If you want to integrate the remote changes,
hint: use 'git pull' before pushing again.
hint: See the 'Note about fast-forwards' in 'git push --help' for details.
(終了コード 1)
$ git pull --rebase; git log --oneline --graph --decorate
Rebasing (1/1)
Successfully rebased and updated refs/heads/main.
* 90df0ec (HEAD -> main) a2（alice）
* 8ee5b51 (origin/main, origin/HEAD) b2（bob）
* f264f72 b1（bob）
* f14c5e9 a1
$ git push; git status -sb
To ../origin.git
   8ee5b51..90df0ec  main -> main
## main...origin/main
```

読み取れること。

- `[ahead 1, behind 1]`：自分に1つ、相手に1つの新しいコミットがある（**分岐**）。
- **`git pull` は「分岐を解消する方法を指定してください」で失敗**した（`fatal: Need to specify how to reconcile divergent branches.`）。この環境では `pull.rebase`／`pull.ff` が未設定。**〔版〕2.27 で警告が出るようになり**（リリースノート 2.27.0）、**2.53 では警告ではなくエラー**で止まる。
- **`git pull --ff-only`** は、fast-forward できなければ失敗する。**マージコミットを勝手に作らせない**ための形。
- 分岐のまま `git push` すると **`rejected (non-fast-forward)`**。**push は「相手の履歴の先に自分の履歴が続いている」ときだけ受け付けられる**（fast-forward のとき）。
- **`git pull --rebase`** は、自分のコミットを相手の先端の上に載せ替える（6 章）。履歴が一直線になり、そのあと `push` が通る。

### 3-1. 設定で既定を決める

| 設定 | 動作 |
| --- | --- |
| `pull.rebase=false` | 分岐していたらマージコミット（`--no-rebase`） |
| `pull.rebase=true` | 分岐していたら rebase |
| `pull.ff=only` | fast-forward できなければ失敗 |

```
$ git config --get pull.rebase; git config --get pull.ff; echo "(終了コード $?)"
(終了コード 1)
# --- alice ---
$ echo a3 >> a.txt; git commit -qam 'a3（alice）'
# --- bob ---
$ echo b3 > b.txt; git add b.txt; git commit -qm 'b3（bob）'; git push -q
# --- alice ---
$ git -c pull.rebase=false pull --no-edit; git log --oneline --graph --decorate
From /tmp/demo/c08/pc/origin
   a3a62d6..ed3b103  main       -> origin/main
Merge made by the 'ort' strategy.
 b.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 b.txt
*   3bf2456 (HEAD -> main) Merge branch 'main' of /tmp/demo/c08/pc/origin
|\  
| * ed3b103 (origin/main, origin/HEAD) b3（bob）
* | 720947a a3（alice）
|/  
* a3a62d6 c2
* 509c7ec a1
$ git push -q; git status -sb
## main...origin/main
```

- **`pull.rebase=false`**（その1回だけ `-c` で与えた）で、`Merge branch 'main' of …` というマージコミットができた。マージコミットのメッセージの «of リモートのパス» は、**pull のときに URL が入る**。
- どれを選ぶかは **チームの方針**。**他人の履歴に影響しない（自分のコミットだけを動かす）** 点で、push 前の rebase は安全。**push 済みのコミットは rebase しない**（6 章）。

---

## 4. push：拒否と force

### 4-1. 拒否の読み方

| メッセージ | 意味 | 対処 |
| --- | --- | --- |
| `rejected … (non-fast-forward)` | 自分の履歴が相手の履歴の **先に続いていない**（分岐した） | `pull`（`--rebase`）で取り込んでから再度 push |
| `rejected … (fetch first)` | **リモートに、手元にまだ無いコミット**がある | `fetch` してから |
| `rejected … (stale info)` | `--force-with-lease` の安全確認に失敗（下） | `fetch` して中身を確認 |
| `rejected … (already exists)` | 同名のタグが別の内容でリモートにある（7 節） | 本当に付け替えるなら `--force` |

### 4-2. 履歴を書き換えたあとの push

push 済みのコミットを `--amend`（3 章）で作り直すと、**手元のコミットとリモートのコミットが別物**になり、普通の push は拒否される。**書き換えた履歴で上書きしたいときだけ force が要る**。

```
# --- alice：未 push のコミットを1つ作っておく ---
$ echo a3 >> a.txt; git commit -qam 'a3（alice・未 push）'
# --- bob：push 済みの c2 を amend ---
$ git commit --amend -qm 'c2 を書き換えた（bob）'; git status -sb
## main...origin/main [ahead 1, behind 1]
$ git push
To /tmp/demo/c08/fo/origin.git
 ! [rejected]        main -> main (non-fast-forward)
error: failed to push some refs to '/tmp/demo/c08/fo/origin.git'
hint: Updates were rejected because the tip of your current branch is behind
hint: its remote counterpart. If you want to integrate the remote changes,
hint: use 'git pull' before pushing again.
hint: See the 'Note about fast-forwards' in 'git push --help' for details.
(終了コード 1)
$ git push --force-with-lease
To /tmp/demo/c08/fo/origin.git
 + 004e8e4...079fe2c main -> main (forced update)
(終了コード 0)
$ git log --oneline origin/main
079fe2c c2 を書き換えた（bob）
7726946 a1
# --- alice（何も知らない） ---
$ git fetch -q; git status -sb
## main...origin/main [ahead 2, behind 1]
$ git pull --rebase -q; git log --oneline --graph --decorate
* 946c0da (HEAD -> main) a3（alice・未 push）
* 079fe2c (origin/main, origin/HEAD) c2 を書き換えた（bob）
* 7726946 a1
```

- `git push` は `non-fast-forward` で拒否された。**`--force-with-lease`** は、**「最後に fetch して見たときのリモートの位置と、今のリモートの位置が同じ場合だけ上書きする」** 安全な force。成功して `+ 004e8e4...079fe2c main -> main (forced update)`（`+` が forced）。
- alice 側は、`fetch` すると **「ahead 2, behind 1」**（書き換えられた履歴と、元の履歴の両方を持つ）。`git pull --rebase` は **「元の c2」を自分の側のコミットとは数えず**（`reflog` からの判断）、**未 push の `a3` だけを新しい `c2` の上に載せ直した**。force push された側が最後に取るべき手順は多くの場合これで、**別のコミットを二重に取り込まずに済む**〔補足：この判断は `pull --rebase` が追跡ブランチの reflog を使うことによる（`man git-pull` と `man git-rebase` の fork-point の記述）。実行では結果だけ確かめた〕。
- ただし **force push は他の人の履歴を狂わせる**ので、**共有しているブランチ（特に `main`）には使わない**。使うのは自分専用の作業ブランチだけ、が原則。

```
# --- alice が新しいコミットを push ---
$ echo a3 >> a.txt; git commit -qam 'a3（alice）'; git push -q
# --- bob（fetch していない）が amend して force-with-lease ---
$ git commit --amend -qm 'c2 を書き換えた（bob）'
$ git push --force-with-lease
To /tmp/demo/c08/fw/origin.git
 ! [rejected]        main -> main (stale info)
error: failed to push some refs to '/tmp/demo/c08/fw/origin.git'
(終了コード 1)
$ git log --oneline origin/main
175ed2c c2
53f9f68 a1
# 比較：--force なら黙って alice の a3 を消す
$ git push --force
To /tmp/demo/c08/fw/origin.git
 + ed7c461...19e4ae9 main -> main (forced update)
(終了コード 0)
$ git -C ../origin.git log --oneline main
19e4ae9 c2 を書き換えた（bob）
53f9f68 a1
```

- **「stale info」**：alice が `a3` を push した（bob は知らない）あと、bob が書き換えて `--force-with-lease` したら **拒否された**。bob の手元の `origin/main` は、alice の push 前の位置を指しているため。**他の人の push を上書きで消さない**のが `--force-with-lease` の価値。
- 対して **`--force` は確認なしで上書きし、alice の `a3` が消えた**（`origin.git` の `log` に `a3` が無い）。**force は `--force-with-lease` を使う**。
- ただし lease は **自分が最後に fetch した位置** を基準にするので、**直前に `git fetch` してしまうと（中身を見ずに）上書きしてしまう**ことになる。**fetch したら中身を確認してから**。

### 4-3. push の対象を決める：push.default と upstream

```
$ git switch -q -c feat; echo f > f.txt; git add f.txt; git commit -qm feat
$ git push
fatal: The current branch feat has no upstream branch.
To push the current branch and set the remote as upstream, use

    git push --set-upstream origin feat

To have this happen automatically for branches without a tracking
upstream, see 'push.autoSetupRemote' in 'git help config'.

(終了コード 128)
$ git push -u origin feat; git branch -vv | head -3
To /tmp/demo/c08/up/origin.git
 * [new branch]      feat -> feat
branch 'feat' set up to track 'origin/feat'.
* feat 8abe04a [origin/feat] feat
  main d0d7c43 [origin/main] c2
$ git switch -q -c other2; git branch -u origin/feat; git branch -vv | grep other2; git rev-parse --abbrev-ref @{u}
branch 'other2' set up to track 'origin/feat'.
* other2 8abe04a [origin/feat] feat
origin/feat
$ git branch -u origin/feat other2 -q; git push
fatal: The upstream branch of your current branch does not match
the name of your current branch.  To push to the upstream branch
on the remote, use

    git push origin HEAD:feat

To push to the branch of the same name on the remote, use

    git push origin HEAD

To choose either option permanently, see push.default in 'git help config'.

To avoid automatically configuring an upstream branch when its name
won't match the local branch, see option 'simple' of branch.autoSetupMerge
in 'git help config'.

$ git push origin HEAD:refs/heads/other-name; git ls-remote --heads origin
To /tmp/demo/c08/up/origin.git
 * [new branch]      HEAD -> other-name
8abe04a1aeab2c15d28c26d283cff6e12e790d4a	refs/heads/feat
d0d7c430962daa06f18ba7c45bc1d93ad688d1b9	refs/heads/main
8abe04a1aeab2c15d28c26d283cff6e12e790d4a	refs/heads/other-name
```

- 初回は `git push -u origin feat`。**名前を省いた `git push` は «upstream に紐付いたブランチだけを push»** する。
- **`push.default` の既定は `simple`**（`man git-config`：«the default since Git 2.0»）。**「upstream の名前が自分のブランチ名と違う」と拒否される**（上の `other2` が `origin/feat` を追跡して `git push` すると `The upstream branch … does not match the name of your current branch`）。意図して別名へ送るなら `git push origin HEAD:別名`。
- `git branch -u origin/feat` で upstream を後から設定できる。`@{u}`（`@{upstream}`）で upstream のコミットを指せる。
- 自動で設定させたいなら `push.autoSetupRemote`（`git push` が初回に `-u` 相当をする。エラーの案内にも出る）。実行で確かめた：`git -c push.autoSetupRemote=true push` で、upstream 未設定の新しいブランチが `branch 'nb' set up to track 'origin/nb'` となって push された。

---

## 5. ブランチの削除と prune

```
# --- bob ---
$ git switch -q -c topic; echo t > t.txt; git add t.txt; git commit -qm 'topic'; git push -q -u origin topic
# --- alice ---
$ git fetch -q; git branch -r
  origin/HEAD -> origin/main
  origin/main
  origin/topic
# --- bob：リモートのブランチを削除 ---
$ git switch -q main; git push origin --delete topic
To /tmp/demo/c08/de/origin.git
 - [deleted]         topic
# --- alice ---
$ git fetch; git branch -r
  origin/HEAD -> origin/main
  origin/main
  origin/topic
$ git fetch --prune; git branch -r
From /tmp/demo/c08/de/origin
 - [deleted]         (none)     -> origin/topic
  origin/HEAD -> origin/main
  origin/main
```

- `git push origin --delete topic` で **リモートのブランチを消す**。
- **alice の `origin/topic` は、`fetch` しただけでは残る**（追跡ブランチは «最後に見た写し»）。**`git fetch --prune`** で `- [deleted] (none) -> origin/topic` と消える。設定 `fetch.prune=true` で自動化できる。
- bob の手元には、upstream がリモートで消えたブランチが `[origin/topic: gone]` と残る（`git branch -vv` で分かる）。**手元のブランチ自体は自分で `git branch -d`**。

---

## 6. タグ

**タグは «特定のコミットに付ける変わらない名前»**（リリースの印など）。`refs/tags/` に置かれる（1 章）。

| 種類 | コマンド | 実体 |
| --- | --- | --- |
| **軽量タグ** | `git tag 名前` | コミットを直接指す参照だけ（オブジェクトは増えない） |
| **注釈付きタグ** | `git tag -a 名前 -m 'メッセージ'` | **タグオブジェクト**（作成者・日時・メッセージを持つ） |

```
$ git tag light; git tag -a v1.0 -m 'リリース 1.0'; git tag; git cat-file -t light; git cat-file -t v1.0
light
v1.0
commit
tag
$ git push; git ls-remote --tags origin
Everything up-to-date
$ git push origin v1.0; git ls-remote --tags origin
To /tmp/demo/c08/tg/origin.git
 * [new tag]         v1.0 -> v1.0
17ccf440b9942de361838a8a4cdd8c05581f83d1	refs/tags/v1.0
94057cb993a859c5a9dee403e78b75767c047edc	refs/tags/v1.0^{}
$ git push --tags -q; git ls-remote --tags origin
94057cb993a859c5a9dee403e78b75767c047edc	refs/tags/light
17ccf440b9942de361838a8a4cdd8c05581f83d1	refs/tags/v1.0
94057cb993a859c5a9dee403e78b75767c047edc	refs/tags/v1.0^{}
# --- bob ---
$ git fetch -q; git tag
light
v1.0
# --- alice ---
$ echo a5 >> a.txt; git commit -qam 'a5'; git tag -a v1.1 -m 'リリース 1.1'; git tag -a v2.0 -m 'リリース 2.0'; git tag -a v1.10 -m 'v1.10'
$ git tag --sort=-v:refname; echo ---; git tag
v2.0
v1.10
v1.1
v1.0
light
---
light
v1.0
v1.1
v1.10
v2.0
$ git push --follow-tags -q; git ls-remote --tags origin | sed 's/^[0-9a-f]*\t//'
refs/tags/light
refs/tags/v1.0
refs/tags/v1.0^{}
refs/tags/v1.1
refs/tags/v1.1^{}
refs/tags/v1.10
refs/tags/v1.10^{}
refs/tags/v2.0
refs/tags/v2.0^{}
$ git tag -d light; git push origin --delete light; git ls-remote --tags origin | sed 's/^[0-9a-f]*\t//'
Deleted tag 'light' (was 94057cb)
To /tmp/demo/c08/tg/origin.git
 - [deleted]         light
refs/tags/v1.0
refs/tags/v1.0^{}
refs/tags/v1.1
refs/tags/v1.1^{}
refs/tags/v1.10
refs/tags/v1.10^{}
refs/tags/v2.0
refs/tags/v2.0^{}
$ git tag -f v1.1 HEAD~1 2>&1; git rev-parse v1.1 | cut -c1-7
Updated tag 'v1.1' (was 97dbd22)
94057cb
$ git push origin v1.1
To /tmp/demo/c08/tg/origin.git
 ! [rejected]        v1.1 -> v1.1 (already exists)
error: failed to push some refs to '/tmp/demo/c08/tg/origin.git'
hint: Updates were rejected because the tag already exists in the remote.
(終了コード 1)
$ git push --force origin v1.1 -q; git fetch -q
```

読み取れること。

- `git cat-file -t` で、軽量タグは `commit`、注釈付きは `tag`。リリースの印には **注釈付き**を使うのが普通（`git describe` の既定も注釈付きだけを使う。4 章）。
- **`git push`（引数なし）はタグを送らない**（`Everything up-to-date`）。**`git push origin タグ名`** で1つ、**`git push --tags`** で全部、**`git push --follow-tags`** は «送るコミットから辿れる **注釈付きタグ**だけ» を送る。
- `git ls-remote --tags origin` に出る **`v1.0^{}`** は «そのタグが指す先のコミット»（注釈付きタグだけ2行になる）。
- **bob の `git fetch` で、取り込んだコミットを指すタグは自動で一緒に取れた**（`light`・`v1.0`）。
- `git tag --sort=-v:refname` は **バージョンの数値順**（`v1.10` は `v1.1` より後）。既定の並びは **文字の辞書順**（`v1.1` の次が `v1.10`）。
- **リモートのタグを消す**：`git tag -d`（手元）＋ `git push origin --delete タグ名`。
- **付け替え**：`git tag -f` で手元のタグは動かせるが、**push は `already exists` で拒否される**。`--force` で上書きすると、**すでに取得した人の手元のタグは変わらず、食い違う**。**公開したタグは動かさない**（新しいタグを作る）。

---

## 7. 判断の型

| 状況 | どうする |
| --- | --- |
| 他の人の変更を見に行きたい（取り込まない） | `git fetch`、そのあと `git log main..origin/main` |
| 取り込みたい | `git pull`（設定済みなら）／`git merge --ff-only origin/main`／`git rebase origin/main` |
| pull が `divergent` で失敗する | `--rebase`／`--no-rebase`／`--ff-only` を選ぶ（または `pull.rebase` を設定） |
| push が `non-fast-forward`／`fetch first` で拒否される | `fetch` → 中身を確認 → rebase か merge → push |
| 自分のブランチを書き換えて push し直す | `git push --force-with-lease`（`--force` は使わない） |
| 共有ブランチで履歴の誤りに気付いた | 書き換えず `revert`（7 章） |
| リモートで消えたブランチの追跡を掃除する | `git fetch --prune` |
| リリースの印を付けて共有する | `git tag -a v1.0 -m …`、`git push origin v1.0` |
| 自動で push 先を決めたい | `git push -u origin 名前`（初回） |

## 8. 落としやすい点

1. **`fetch` は取り込まない**。`origin/main` が動くだけで、手元の `main` は変わらない。
2. **`git status` の ahead／behind は最後の fetch の時点**。リモートの今の状態ではない。
3. **`git pull` ＝ fetch ＋ merge（または rebase）**。分岐していると、設定が無ければ失敗する。
4. **`--force` は他人の push を黙って消す**。`--force-with-lease` を使い、しかも **直前の `fetch` で確認を飛ばさない**。
5. **push 済みのコミットを amend／rebase したら force が要る**。共有ブランチではしない。
6. **`git push` はタグを送らない**。
7. **`origin/main` はリモートの «コピー»**。ブランチを消されても `fetch --prune` するまで残る。
8. **`push.default simple` は、upstream と名前が違うと拒否する**。
9. **公開済みのタグを動かさない**。
10. **`git remote remove` は upstream の設定も消す**。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| `git remote add`／`-v`／`show`／`rename`／`set-url`／`remove` | <https://git-scm.com/docs/git-remote>・実行：`setup`・`refspec` ブロック |
| `push -u` で upstream を設定、未設定の `git push` はエラー | <https://git-scm.com/docs/git-push>・実行：`setup` ブロック |
| `.git/config` の `fetch = +refs/heads/*:refs/remotes/origin/*` と `[branch]` の `remote`／`merge` | 実行：`setup`・`refspec` ブロック。<https://git-scm.com/docs/git-config> |
| `fetch` は追跡ブランチだけを更新し、`status -sb` の ahead／behind は最後の fetch との比較 | <https://git-scm.com/docs/git-fetch>・実行：`fetch` ブロック |
| 分岐した状態の `pull` は設定が無いと失敗する（2.27 で警告、2.53 ではエラー） | `/usr/share/doc/git/RelNotes/2.27.0.adoc`・実行：`divergent` ブロック |
| `pull.rebase`・`pull.ff`、`pull --rebase`／`--ff-only` | <https://git-scm.com/docs/git-pull>・実行：`divergent`・`pullcfg` ブロック |
| push の `non-fast-forward`／`fetch first` による拒否 | <https://git-scm.com/docs/git-push>（Note about fast-forwards）・実行：`divergent`・`pullcfg` ブロック |
| `--force-with-lease` は最後に fetch した位置と一致するときだけ上書き、`stale info` で拒否 | <https://git-scm.com/docs/git-push>・実行：`force`・`forcewhy` ブロック |
| `--force` は確認なしで上書きし、他人のコミットが消える | 実行：`forcewhy` ブロック |
| force push を受けた側の `pull --rebase` は未 push のコミットだけを載せ直す | 実行：`force` ブロック。<https://git-scm.com/docs/git-pull> |
| `push.default` の既定は `simple`（Git 2.0 以降）で、upstream と名前が違うと拒否 | `man git-config`・<https://git-scm.com/docs/git-config>・実行：`upstream` ブロック |
| `push origin --delete`、`fetch --prune`、`gone` | <https://git-scm.com/docs/git-push>・<https://git-scm.com/docs/git-fetch>・実行：`delete` ブロック |
| 軽量タグと注釈付きタグの違い、`push` はタグを送らない、`--tags`／`--follow-tags`、`^{}` | <https://git-scm.com/docs/git-tag>・<https://git-scm.com/docs/git-push>・実行：`tags` ブロック |
| `git tag --sort=-v:refname` はバージョン順 | <https://git-scm.com/docs/git-tag>・実行：`tags` ブロック |
| 公開済みのタグの付け替えは push で `already exists` と拒否される | 実行：`tags` ブロック |
