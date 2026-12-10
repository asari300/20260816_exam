---
title: 変更の記録（status・add・commit・diff・rm・mv・restore）
order: 3
field: 変更の記録
desc: 作業ツリー・index・HEAD の3者の差を読み、add・commit・diff・rm・mv・restore で変更を記録する。add の各形、部分的なステージ、commit --amend、リネームの扱い、restore の使い分け
---

# 変更の記録（status・add・commit・diff・rm・mv・restore）

この章が終わると、次のことができる。

- `git status` の出力から、**変更が作業ツリー・index・HEAD のどこまで進んでいるか**を読み取れる。
- `add -u`／`add .`／`add -A`、`add -p` を **何が index に入るか**で使い分けられる。
- 直前のコミットを `--amend` で直し、そのときハッシュが変わることを説明できる。
- ファイルの削除・リネームを記録し、`restore` で **index・作業ツリーのどちらを戻すか**を選べる。

教材全体での比重は **9%**（教材独自の配分）。実機は git 2.53.0（使い捨てのリポジトリ）。取り消しの全体像（reset・revert・reflog）は 7 章。

---

## 1. 状態を読む：git status

```
$ git init -q rec && cd rec
$ git status
On branch main

No commits yet

nothing to commit (create/copy files and use "git add" to track)
$ printf 'one\ntwo\nthree\n' > a.txt; echo b > b.txt; git add a.txt b.txt; git commit -qm 'a と b を追加'
$ echo c > c.txt; echo 'four' >> a.txt; rm b.txt; git status
On branch main
Changes not staged for commit:
  (use "git add/rm <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   a.txt
	deleted:    b.txt

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	c.txt

no changes added to commit (use "git add" and/or "git commit -a")
$ git status --short --branch
## main
 M a.txt
 D b.txt
?? c.txt
```

- 見出しごとに意味がある。**Changes to be committed** は index と HEAD の差（次のコミットに入る）、**Changes not staged for commit** は作業ツリーと index の差、**Untracked files** は追跡していない新規ファイル。
- 括弧内の `use "git restore <file>…"` のような案内は、**その状態で使えるコマンド**を示している。
- `--short --branch`（`-sb`）は1行ずつ2文字の記号で出す。**左の1文字が index と HEAD の差、右の1文字が作業ツリーと index の差**（1 章）。

| 表示 | 意味 |
| --- | --- |
| `??` | 未追跡 |
| ` M` | 作業ツリーだけ変更（未ステージ） |
| `M ` | index に変更あり（ステージ済み） |
| `MM` | ステージ後にさらに編集した |
| `A ` | 新規ファイルがステージ済み |
| ` D` / `D ` | 削除（未ステージ／ステージ済み） |
| `R ` | リネーム（`旧 -> 新`）がステージ済み |

---

## 2. index に入れる：git add

`git add` は **作業ツリーの今の内容を index に写す**。実行した瞬間の内容が入り、あとの編集は入らない（1 章の `MM`）。

状態を `a.txt` 変更・`b.txt` 削除・`c.txt` 新規にして、別々のコピーで試した。

```
# 状態：a.txt 変更・b.txt 削除・c.txt 新規。それぞれ別のコピーで試す
$ git add -u; git status --short
M  a.txt
D  b.txt
?? c.txt
$ git add .; git status --short
M  a.txt
D  b.txt
A  c.txt
$ git add c.txt; git status --short
 M a.txt
 D b.txt
A  c.txt
$ cd sub; git add .; git status --short
 M ../a.txt
 D ../b.txt
A  s.txt
?? ../c.txt
$ git add -A; git status --short
M  ../a.txt
D  ../b.txt
A  ../c.txt
A  s.txt
```

| 形 | 新規 | 変更 | 削除 | 範囲 |
| --- | --- | --- | --- | --- |
| `git add -u` | **入らない** | 入る | 入る | 追跡中のファイルだけ（**サブディレクトリで実行しても、リポジトリ全体**の追跡中のファイル） |
| `git add .` | 入る | 入る | 入る | **今いるディレクトリ以下**（2.x は削除も含む） |
| `git add -A` | 入る | 入る | 入る | **リポジトリ全体**（どこで実行しても） |
| `git add ファイル` | そのファイルだけ | 〃 | 〃 | 指定したパス |

- 例の `cd sub; git add .` は **サブディレクトリの中の `s.txt` だけ**が入り、親の変更は入らなかった。`git add -A` は上のディレクトリの変更（`../a.txt` など）も入った。**«add . したのに入っていない» はこれ**。
- 版：**2.53 では `git add .` も `git add -A` も削除を含む**（実行で確認）。古い版の `add .` は削除を含まなかったと説明する記事があるが、この環境の man ページに記述が無く確かめていない〔補足〕。

### 2-1. 変更の一部だけを入れる：add -p

1つのファイルの中の **どの塊（hunk）をコミットに入れるか**を選べる。対話は y（入れる）・n（入れない）・q（終了）・s（分割）・e（手で編集）など。例では、離れた2か所を変更して、最初だけ y、次を n と答えた（入力は標準入力から渡した）。

```
$ printf '%s\n' 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 > n.txt; git add n.txt; git commit -qm 'n.txt'
$ sed -i -e '2s/.*/TWO/' -e '19s/.*/NINETEEN/' n.txt; git diff --stat
 n.txt | 4 ++--
 1 file changed, 2 insertions(+), 2 deletions(-)
$ printf 'y\nn\n' | git add -p n.txt
diff --git a/n.txt b/n.txt
index 0ff3bbb..065df04 100644
--- a/n.txt
+++ b/n.txt
@@ -1,5 +1,5 @@
 1
-2
+TWO
 3
 4
 5
(1/2) Stage this hunk [y,n,q,a,d,k,K,j,J,g,/,e,p,P,?]? @@ -16,5 +16,5 @@
 16
 17
 18
-19
+NINETEEN
 20
(2/2) Stage this hunk [y,n,q,a,d,K,J,g,/,e,p,P,?]? 
$ git diff --staged
diff --git a/n.txt b/n.txt
index 0ff3bbb..1567f14 100644
--- a/n.txt
+++ b/n.txt
@@ -1,5 +1,5 @@
 1
-2
+TWO
 3
 4
 5
$ git status --short
MM n.txt
$ git commit -qm '2行目だけ'; git status --short; git diff --stat
 M n.txt
 n.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
$ git restore n.txt; git status --short
```

- **index には2行目の変更だけ**が入り、19行目は作業ツリーだけに残った（`MM`）。コミット後は、残った19行目の変更が `M`（未ステージ）として見える。
- 「コミットを小さく・1つの目的に」するための道具。**コミット前に `git diff --staged` で、入れるものを必ず確認する**。
- 最後に `git restore n.txt` で、残った変更を捨てた（5 節）。

---

## 3. 記録する：git commit

```
$ echo h > h.txt; git add h.txt; git commit -m '件名' -m '本文の段落'
[main d46013c] 件名
 1 file changed, 1 insertion(+)
 create mode 100644 h.txt
$ git log -1 --format=%B
件名

本文の段落

$ git commit -m 'no change'
On branch main
nothing to commit, working tree clean
(終了コード 1)
$ git commit --allow-empty -qm '空のコミット'; git show --stat --format=%s HEAD
空のコミット
$ echo g > g.txt; git add g.txt
$ git commit
Aborting commit due to empty commit message.
(終了コード 1)
```

- `-m` を2回書くと **1つ目が件名、2つ目が本文**（空行で区切られる）。件名は1行で短く、本文に «なぜ» を書くのが慣習。
- **変更が無いと `nothing to commit` で終了コード 1**（失敗扱い）。意図して空のコミットを作るなら `--allow-empty`。
- `-m` を付けないとエディタが起きる（`core.editor` などで決まる。この環境では `true` に差し替えてあるので、メッセージが空のまま閉じて **`Aborting commit due to empty commit message.`** になった）。**メッセージが空だと中止される**。
- **`git commit -a`** は追跡中のファイルの変更・削除を自動で add してコミットする（**新規ファイルは入らない**）。
- コミットされるのは **index の内容**。作業ツリーではない。

### 3-1. 直前のコミットを直す：--amend

```
$ echo d > d.txt; git add d.txt; git commit -qm 'd を足す（誤字：ふじこ）'; git rev-parse --short HEAD
7316bf2
$ git commit --amend -m 'd を足す'
[main 37c5567] d を足す
 Date: Fri Jan 2 15:00:00 2026 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 d.txt
$ git rev-parse --short HEAD; git log --oneline -3
37c5567
37c5567 d を足す
b9f7ad2 空のコミット
d46013c 件名
$ echo e > e.txt; git add e.txt; git commit --amend --no-edit -q; git show --stat --format=%s HEAD
d を足す

 d.txt | 1 +
 e.txt | 1 +
 2 files changed, 2 insertions(+)
```

- **`--amend` はコミットを書き換えるのではなく、新しいコミットを作って、ブランチをそちらへ向ける**。上の例でハッシュが `7316bf2` から `37c5567` に変わった（日時は元の作者日時を保つ）。**古いコミットは名札を失っただけで残っている**（reflog から辿れる。7 章）。
- `--no-edit` は **メッセージをそのままに**、index にあるものを前のコミットへ足す。«ファイルの入れ忘れ» を直す定番。
- **すでに push したコミットを amend すると、履歴が分岐する**（8 章）。共有していないコミットだけ直す。

---

## 4. 差分を読む：git diff

比べる2つを覚えると、引数のない形が何かが決まる。

| コマンド | 比べるもの |
| --- | --- |
| `git diff` | **作業ツリー ← index**（未ステージの変更） |
| `git diff --staged`（`--cached`） | **index ← HEAD**（次のコミットに入る変更） |
| `git diff HEAD` | **作業ツリー ← HEAD**（上の2つを足したもの） |
| `git diff A B` | コミット A と B の tree の差 |
| `git diff A` | コミット A と作業ツリーの差 |

```
$ printf 'alpha\nbeta  gamma\n' > w.txt; git add w.txt; git commit -qm w
$ printf 'alpha\nbeta gamma\nDELTA\n' > w.txt; git diff
diff --git a/w.txt b/w.txt
index 26f397c..bc08c23 100644
--- a/w.txt
+++ b/w.txt
@@ -1,2 +1,3 @@
 alpha
-beta  gamma
+beta gamma
+DELTA
$ git diff -w --stat
 w.txt | 1 +
 1 file changed, 1 insertion(+)
$ git diff --word-diff
diff --git a/w.txt b/w.txt
index 26f397c..bc08c23 100644
--- a/w.txt
+++ b/w.txt
@@ -1,2 +1,3 @@
alpha
beta gamma
{+DELTA+}
$ git add w.txt; git diff; echo '---staged'; git diff --staged --name-status; git diff HEAD --name-status
---staged
M	w.txt
M	w.txt
$ git commit -qm 'w 更新'; git diff HEAD~1 HEAD --stat; git diff HEAD~1 --stat
 w.txt | 3 ++-
 1 file changed, 2 insertions(+), 1 deletion(-)
 w.txt | 3 ++-
 1 file changed, 2 insertions(+), 1 deletion(-)
```

- 差分は `-` が古い側、`+` が新しい側。`@@ -1,2 +1,3 @@` は «古い側の1行目から2行／新しい側の1行目から3行» の塊。
- `-w`（空白の違いを無視）で、`beta  gamma` → `beta gamma` の差は消え、追加された `DELTA` の1行だけになった。`--word-diff` は **単語単位**で `{+ +}`／`[- -]` と示す。
- **add のあとの `git diff` は空**（差が index へ移ったから。`--staged` で見る）。«消えた» と慌てない。
- `--stat` は変更の量、`--name-status` はファイル名と種別（`M` `A` `D` `R`）だけ。
- `git diff HEAD~1 HEAD` と `git diff HEAD~1` は、作業ツリーが HEAD と同じなら一致する。
- 範囲の指定の違い（`A..B` と `A...B`）は 4 章。

---

## 5. 削除とリネーム：git rm・git mv

Git は **リネームを記録しない**（1 章：名前は tree にあるだけ）。変更前後を比べて、内容の近さで «リネームだった» と推測して見せる。

```
$ mv a.txt a2.txt; git status --short
 D a.txt
?? a2.txt
$ git add -A; git status --short
R  a.txt -> a2.txt
$ git diff --staged -M --summary
 rename a.txt => a2.txt (100%)
$ git reset -q; mv a2.txt a.txt; git mv a.txt renamed.txt; git status --short
R  a.txt -> renamed.txt
$ git commit -qm 'リネーム'; git log --follow --oneline -- renamed.txt | cat
7bcaeb1 リネーム
fe92a75 c を追加し b を削除
888e8b8 a と b を追加
$ echo local >> renamed.txt; git rm renamed.txt
error: the following file has local modifications:
    renamed.txt
(use --cached to keep the file, or -f to force removal)
(終了コード 1)
$ git rm --cached renamed.txt; git status --short; ls renamed.txt
rm 'renamed.txt'
D  renamed.txt
?? renamed.txt
renamed.txt
$ git add renamed.txt; git commit -qm 'renamed.txt を再び追跡'; git rm -q renamed.txt; git status --short; ls renamed.txt
D  renamed.txt
ls: cannot access 'renamed.txt': No such file or directory
```

- `mv` で手動でリネームすると、`status` は **` D a.txt` と `?? a2.txt`**（削除＋新規）。`git add -A` したあとは **`R  a.txt -> a2.txt`** と見える（内容が同じなので 100%）。`git mv` は «mv して add -A» と同じ結果になる。
- **推測なので、内容を大きく書き換えるとリネームとして認識されない**（既定は一定以上の類似度。`-M` の類似度の指定で調整できる）。履歴を追うときは `git log --follow -- ファイル` を使う。
- `git rm ファイル` は **作業ツリーとindex の両方から消す**。**未コミットの変更があると拒否される**（上の `error: the following file has local modifications`）。強制は `-f`。
- **`git rm --cached ファイル` は index からだけ消す**（ファイルは作業ツリーに残り、`??`（未追跡）になる）。`.gitignore` に追加したい追跡済みファイルを外すときの手順（2 章）。
- 大文字小文字だけのリネームは、大文字小文字を区別しないファイルシステム（多くの Windows・macOS）で注意が要る〔補足：ここでは実行していない〕。

---

## 6. 変更を戻す：git restore

**`git restore` は «ファイルを別の場所の内容に戻す»** コマンド（2.23 で追加。`checkout` の «ファイルを戻す» 用途を分けたもの）。

| コマンド | 何が変わるか |
| --- | --- |
| `git restore ファイル` | **作業ツリー ← index**。未ステージの変更を **捨てる**（元に戻せない） |
| `git restore --staged ファイル`（`-S`） | **index ← HEAD**。ステージを取り消す（作業ツリーは**そのまま**） |
| `git restore -S -W ファイル` | index も作業ツリーも HEAD に戻す |
| `git restore --source=コミット ファイル` | **作業ツリー ← 指定したコミット**の内容 |

```
$ echo v1 > f.txt; git add f.txt; git commit -qm f1; echo v2 > f.txt; git commit -qam f2
$ echo v3 >> f.txt; git add f.txt; echo v4 >> f.txt; git status --short
MM f.txt
$ git restore --staged f.txt; git status --short; cat f.txt
 M f.txt
v2
v3
v4
$ git restore f.txt; git status --short; cat f.txt
v2
$ echo v3 >> f.txt; git add f.txt; echo v4 >> f.txt; git restore -S -W f.txt; git status --short; cat f.txt
v2
$ git restore --source=HEAD~1 f.txt; cat f.txt; git status --short
v1
 M f.txt
$ git restore f.txt; rm f.txt; git status --short; git restore f.txt; cat f.txt
 D f.txt
v2
# 古い書き方（今も動く）
$ echo q >> f.txt; git checkout -- f.txt; git status --short; cat f.txt
v2
$ echo q >> f.txt; git add f.txt; git reset -q HEAD f.txt; git status --short; git checkout -- f.txt; git status --short
 M f.txt
```

- 最初の `MM` から、`--staged` だけだと **作業ツリーの内容（v2 v3 v4）は残り**、index だけが HEAD に戻った（` M`）。続けて `git restore f.txt` で作業ツリーも index（＝HEAD）に戻り `v2` に。
- `-S -W` は一度に両方。
- `--source=HEAD~1` で **過去のコミット時点の内容**を作業ツリーに取り出せる（index は変わらないので ` M` と見える）。
- 削除してしまったファイルも `git restore ファイル` で index から戻る。
- 古い書き方：**`git checkout -- ファイル` は `git restore ファイル`、`git reset HEAD ファイル` は `git restore --staged ファイル`** と同じ。記事や既存のスクリプトで今もよく見る。**`git restore` は作業ツリーを無言で上書きするので、`git diff` で捨てる内容を確かめてから**。

---

## 7. 判断の型

| 状況 | コマンド |
| --- | --- |
| 今の状態を知りたい | `git status`（`-sb` で短く） |
| 何を add したか確認 | `git diff --staged` |
| 変更の一部だけコミット | `git add -p` |
| 追跡中のファイルの変更・削除をまとめて入れる | `git add -u` |
| 新規も含めて全部入れる | `git add -A` |
| 入れ忘れ・誤字を直前のコミットに足す | `git add …` → `git commit --amend --no-edit` |
| ステージを取り消す（編集は残す） | `git restore --staged ファイル` |
| 未ステージの編集を捨てる | `git restore ファイル` |
| 過去の版のファイルを取り出す | `git restore --source=コミット ファイル` |
| ファイルを消して記録 | `git rm ファイル`（追跡だけやめるなら `--cached`） |
| ファイルを移動して記録 | `git mv`（`mv` ＋ `git add -A` でも移動は同じに記録されるが、`-A` は **ほかの変更もすべて** index に入れる） |
| 変更が無いのに空のコミット | `git commit --allow-empty` |

## 8. 落としやすい点

1. **`git add .` はカレントディレクトリ以下だけ**。サブディレクトリで実行すると親の変更は入らない。`-A` はリポジトリ全体。
2. **`add -u` は新規ファイルを入れない**。`commit -a` も同じ。
3. **add したあとの編集はコミットに入らない**（`MM`）。コミット前に `git status` を見る。
4. **`git diff` が空 = 変更が無い、ではない**。ステージ済みなら `--staged` に出ている。
5. **`restore ファイル` は破壊的**。未コミットの編集は戻せない。
6. **`--amend` はコミットを作り直す**。共有済みのコミットには使わない。
7. **リネームは推測**。大きく書き換えると «削除＋新規» に見える。
8. **`rm --cached` は作業ツリーを残す**。`rm` は消す。
9. **空のコミットメッセージは中止になる**（エディタで何も書かずに閉じたとき）。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| `git status` の見出しと `--short` の2文字（左が HEAD と index、右が index と作業ツリー） | <https://git-scm.com/docs/git-status>・実行：`status` ブロック |
| `add -u` は新規を入れない、`add .` はカレント以下（削除含む）、`add -A` は全体 | <https://git-scm.com/docs/git-add>・実行：`addvariants` ブロック |
| `add -p` で hunk 単位に index へ入れる | <https://git-scm.com/docs/git-add>（interactive mode）・実行：`addp` ブロック |
| `-m` の2回指定は件名と本文 | <https://git-scm.com/docs/git-commit>・実行：`commit` ブロック |
| 変更なしの commit は失敗（終了コード 1）、空メッセージは中止 | 実行：`commit` ブロック |
| `commit -a` は新規を含まない | <https://git-scm.com/docs/git-commit>（`-a`） |
| `--amend` で新しいコミットが作られハッシュが変わる、`--no-edit` でメッセージを保つ | 実行：`amend` ブロック。<https://git-scm.com/docs/git-commit> |
| `git diff`／`--staged`／`HEAD` が比べる対象 | <https://git-scm.com/docs/git-diff>・実行：`diffs` ブロック |
| `-w`・`--word-diff`・`--stat`・`--name-status` | <https://git-scm.com/docs/git-diff>・実行：`diffs` ブロック |
| 手でリネームすると削除＋新規、add 後に `R` と推測される。`git mv` も同じ結果 | 実行：`rmmv` ブロック。<https://git-scm.com/docs/git-mv> |
| `git rm` は未コミットの変更があると拒否、`--cached` は index だけ | 実行：`rmmv` ブロック。<https://git-scm.com/docs/git-rm> |
| `git log --follow` でリネームをまたいで追う | 実行：`rmmv` ブロック。<https://git-scm.com/docs/git-log> |
| `restore` の既定・`--staged`・`-S -W`・`--source` の動作 | <https://git-scm.com/docs/git-restore>・実行：`restore` ブロック |
| `checkout -- ファイル`・`reset HEAD ファイル` は `restore` と同じ結果 | 実行：`restore` ブロック |
| `restore` と `switch` は 2.23 で導入 | `/usr/share/doc/git/RelNotes/2.23.0.adoc`（Two new commands switch と restore の記述） |
