---
title: オブジェクトと参照（blob・tree・commit・tag・ref・HEAD・index）
order: 1
field: オブジェクトと参照
desc: Git の内部モデル。4種類のオブジェクトと内容アドレス、ブランチ・タグ・HEAD という参照、作業ツリー・index・リポジトリの3つの場所、ハッシュ方式と ref の保存形式
---

# オブジェクトと参照（blob・tree・commit・tag・ref・HEAD・index）

この章が終わると、次のことができる。

- `.git` の中身を見て、コミットが «ファイルの内容 → ディレクトリ → コミット» の順にどう組み上がっているか説明できる。
- ブランチ・タグ・HEAD が **«オブジェクトを指す名札»** にすぎないことを、ファイルとして確かめられる。
- 後の章のコマンド（`add` `commit` `reset` `rebase` …）を、「作業ツリー・index・HEAD・ブランチのどれが動くか」で説明できる。

教材全体での比重は **9%**（教材独自の配分。`sources/SOURCES.md` を参照）。この章の内容は、他の章すべての «理由» にあたる。

実機は **git 2.53.0**。例はすべて使い捨てのリポジトリで実行した（パスの先頭は `/tmp/demo` に置き換えて載せた）。
作者と日時は固定してあるので、コミットのハッシュは実行のたびに同じ値になる。

---

## 1. Git は «内容で名前が決まる» ファイルの倉庫

`.git/objects` には **オブジェクト** が入る。種類は4つだけ。

| 種類 | 中身 | 何を表すか |
| --- | --- | --- |
| **blob** | ファイルの内容のバイト列だけ | 1つのファイルの1つの版。**ファイル名もパーミッションも持たない** |
| **tree** | 「モード・種類・オブジェクト名・名前」の一覧 | 1つのディレクトリ。名前は **tree の側** に書かれる |
| **commit** | tree 1つ、親コミット（0個以上）、作者、コミッター、メッセージ | ある瞬間のプロジェクト全体の写真と、その直前との関係 |
| **tag**（注釈付きタグ） | 指す先のオブジェクト、タグ名、タグを付けた人、メッセージ | オブジェクトに名前とメッセージを付けた «札» |

オブジェクトの名前は、**種類と大きさと内容から計算したハッシュ値**。同じ内容なら必ず同じ名前になる（内容アドレス）。

```
$ git init demo
Initialized empty Git repository in /tmp/demo/c01/demo/.git/
$ git rev-parse --show-toplevel | sed 's|.*/||'
demo
$ git rev-parse --show-object-format; git rev-parse --show-ref-format
sha1
files
$ ls .git; cat .git/HEAD
HEAD
config
description
hooks
info
objects
refs
ref: refs/heads/main
```

`git init` した直後は `HEAD` と `refs` と `objects` があるだけ。既定の方式は `sha1`（ハッシュ）と `files`（参照の保存）。
`HEAD` の中身 `ref: refs/heads/main` は、この章の 4 節で扱う。

### 1-1. blob を手で作る

`git hash-object` は内容からオブジェクト名を計算する。`-w` を付けると `.git/objects` に書き込む。

```
$ echo 'hello' > greeting.txt
$ git hash-object greeting.txt
ce013625030ba8dba906f756967f9e9ca394464a
$ git hash-object -w greeting.txt
ce013625030ba8dba906f756967f9e9ca394464a
$ find .git/objects -type f
.git/objects/ce/013625030ba8dba906f756967f9e9ca394464a
$ git cat-file -t ce013625030ba8dba906f756967f9e9ca394464a
blob
$ git cat-file -s ce013625030ba8dba906f756967f9e9ca394464a
6
$ git cat-file -p ce013625030ba8dba906f756967f9e9ca394464a
hello
$ cp greeting.txt copy.txt; git hash-object copy.txt
ce013625030ba8dba906f756967f9e9ca394464a
$ printf 'hello' | git hash-object --stdin
b6fc4c620b67d95f953a5c1c1230aaab5db5a1b0
$ printf 'blob 6\0hello\n' | sha1sum
ce013625030ba8dba906f756967f9e9ca394464a  -
```

読み取れること。

- `echo 'hello'` が作るのは `hello` と改行の **6バイト**。`git cat-file -s` も 6。
- オブジェクト名は **先頭2文字が ディレクトリ名、残りがファイル名**（`.git/objects/ce/0136…`）として保存される（緩いオブジェクト＝loose object。たくさん溜まると `gc` で pack にまとめられる。9 章）。
- **`greeting.txt` と `copy.txt` は同じ名前になる**。ファイル名は blob に入っていないので、内容が同じなら1つのオブジェクトを共有する。
- ハッシュは `blob 6` + NUL + 内容 を SHA-1 にかけたもの。`printf 'blob 6\0hello\n' | sha1sum` が一致している。改行の有無（`hello` と `hello\n`）で別のオブジェクトになる。

> **落としやすい点**：Git が持っているのは «変更の差分» ではなく **«各時点のファイルの全内容»**。コミットが差分に見えるのは、`git diff` や `git show` が2つの版を比べて表示しているから。内部では pack 化のときに似たオブジェクトを差分で圧縮するが、それは保存の都合で、モデルとは別の話。

### 1-2. index（ステージングエリア）から tree を作る

`git add` は、作業ツリーのファイルを blob として書き込み、**index** にその名前を登録する。

```
$ git status --short
?? copy.txt
?? greeting.txt
$ git add greeting.txt copy.txt
$ git ls-files --stage
100644 ce013625030ba8dba906f756967f9e9ca394464a 0	copy.txt
100644 ce013625030ba8dba906f756967f9e9ca394464a 0	greeting.txt
$ git write-tree
373e0c2461f1f5d16804c58ccd740ac757de3027
$ git cat-file -p $(git write-tree)
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	copy.txt
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	greeting.txt
```

- `git status --short` の `??` は «追跡していない（index にも HEAD にも無い）»。
- `git ls-files --stage` が index の中身。各行は `モード  blobの名前  ステージ番号  パス`。ステージ番号 0 は通常の状態（衝突中は 1・2・3 になる。5 章）。
- `git write-tree` は **index の内容から tree オブジェクトを作る**。2つのファイルは同じ blob を指している。

### 1-3. commit を作る

```
$ git commit -m '最初のコミット'
[main (root-commit) a06ae52] 最初のコミット
 2 files changed, 2 insertions(+)
 create mode 100644 copy.txt
 create mode 100644 greeting.txt
$ git cat-file -t HEAD
commit
$ git cat-file -p HEAD
tree 373e0c2461f1f5d16804c58ccd740ac757de3027
author user <user@example.com> 1767279600 +0000
committer user <user@example.com> 1767279600 +0000

最初のコミット
$ git cat-file -p 'HEAD^{tree}'
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	copy.txt
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	greeting.txt
$ mkdir sub; echo 'x' > sub/a.txt; git add sub; git commit -qm '2つ目'
$ git cat-file -p HEAD
tree d0be56031ddb5679fddbdc4087b6ad042bccf3a1
parent a06ae52c77f84d1020e3e9e3937b9801def4087a
author user <user@example.com> 1767297600 +0000
committer user <user@example.com> 1767297600 +0000

2つ目
$ git cat-file -p 'HEAD^{tree}'
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	copy.txt
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	greeting.txt
040000 tree 6ca2b082c4982a05d9978c0e48bfbae57de44389	sub
$ git ls-tree -r HEAD
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	copy.txt
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	greeting.txt
100644 blob 587be6b4c3f93f93c489c0111bba5596147a26cb	sub/a.txt
```

読み取れること。

- コミットは **tree の名前（`tree …`）を1つだけ持つ**。そのコミット時点のプロジェクト全体はここから辿れる。
- 最初のコミットには `parent` が無い（`root-commit`）。2つ目には `parent` が1行付く。**履歴とは、この `parent` の鎖のこと**。
- 2つ目のコミットの tree は、**変わっていない `copy.txt` と `greeting.txt` に1つ目と同じ blob を指す**。新しく作られたのは `sub` の tree とその中の blob、ルートの tree、commit だけ。
- **空のディレクトリは tree に入らない**（下の実行で、空の `emptydir` は `status` にも index にも現れない）。空のディレクトリを残したいときは `.gitkeep` のような名前のファイルを置く慣習がある（名前に決まりはない）。

tree のモードの確認（実行ファイルとシンボリックリンクを足して index と tree を見た）。

```
$ mkdir emptydir; echo '#!/bin/sh' > run.sh; chmod +x run.sh; ln -s greeting.txt link; git add -A; git status --short
A  link
A  run.sh
$ git ls-files --stage
100644 ce013625030ba8dba906f756967f9e9ca394464a 0	copy.txt
100644 ce013625030ba8dba906f756967f9e9ca394464a 0	greeting.txt
120000 8e19af5536b93bcdcdf9d7c5b2df89d15c5876e8 0	link
100755 1a2485251c33a70432394c93fb89330ef214bfc9 0	run.sh
100644 587be6b4c3f93f93c489c0111bba5596147a26cb 0	sub/a.txt
$ git ls-tree $(git write-tree)
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	copy.txt
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	greeting.txt
120000 blob 8e19af5536b93bcdcdf9d7c5b2df89d15c5876e8	link
100755 blob 1a2485251c33a70432394c93fb89330ef214bfc9	run.sh
040000 tree 6ca2b082c4982a05d9978c0e48bfbae57de44389	sub
$ git reset -q; rm -r emptydir run.sh link
```

- `100644` は普通のファイル、`100755` は実行可能ファイル、`120000` はシンボリックリンク（blob の中身はリンク先のパス文字列）、`040000` はサブディレクトリ。サブモジュール（9 章）は `160000`〔補足：`160000` は `git ls-tree` の man ページの記述による。この章では実行していない〕。

```text
commit A ──tree──> tree(root) ──> blob(copy.txt) , blob(greeting.txt)
   ^
   │ parent
commit B ──tree──> tree(root) ──> blob(copy.txt) , blob(greeting.txt) (同じ)
                          └─────> tree(sub) ──> blob(a.txt)
```

---

## 2. 参照（ref）：名前からオブジェクトへ

オブジェクトの名前は40桁（SHA-1 のとき）で覚えられない。**参照** は «人が付けた名前 → オブジェクト名» の対応で、`.git/refs` の下に置かれる。

| 名前の場所 | 例 | 意味 |
| --- | --- | --- |
| `refs/heads/` | `refs/heads/main` | **ローカルブランチ** |
| `refs/tags/` | `refs/tags/v1` | **タグ** |
| `refs/remotes/` | `refs/remotes/origin/main` | **リモート追跡ブランチ**（8 章） |
| `HEAD` | | **今いる場所**。普通はブランチへの «シンボリックな参照» |

```
$ cat .git/HEAD
ref: refs/heads/main
$ git symbolic-ref HEAD
refs/heads/main
$ cat .git/refs/heads/main
c97b449c11d1eeb86358df9fb95501f854ffecbb
$ git rev-parse HEAD main HEAD~1 HEAD^
c97b449c11d1eeb86358df9fb95501f854ffecbb
c97b449c11d1eeb86358df9fb95501f854ffecbb
a06ae52c77f84d1020e3e9e3937b9801def4087a
a06ae52c77f84d1020e3e9e3937b9801def4087a
$ git branch topic
$ find .git/refs -type f
.git/refs/heads/topic
.git/refs/heads/main
$ git pack-refs --all; find .git/refs -type f; cat .git/packed-refs
# pack-refs with: peeled fully-peeled sorted 
c97b449c11d1eeb86358df9fb95501f854ffecbb refs/heads/main
c97b449c11d1eeb86358df9fb95501f854ffecbb refs/heads/topic
$ git tag -a v1 -m 'リリース v1'
$ git cat-file -t v1; git cat-file -p v1
tag
object c97b449c11d1eeb86358df9fb95501f854ffecbb
type commit
tag v1
tagger user <user@example.com> 1767344400 +0000

リリース v1
$ git rev-parse v1 'v1^{commit}'
2e27c013273fde104cc8fe011796a8de3c5f459a
c97b449c11d1eeb86358df9fb95501f854ffecbb
```

読み取れること。

- **ブランチの実体は «40桁のコミット名が書かれた、1行のファイル»**。`git branch topic` は新しいファイルを1つ作っただけで、コピーは何も起きない。軽いと言われる理由。
- `HEAD` は `ref: refs/heads/main` と書かれている。つまり **HEAD → main → コミット** と2段で指す。`git commit` すると **main が指す先が進み、HEAD は main を指したまま**。
- `HEAD~1` と `HEAD^` は **1つ前の親**（このケースでは同じ）。`~n` は «第1親を n 回辿る»、`^n` は «n番目の親»（マージコミットで意味が分かれる。5 章）。
- `git pack-refs --all` で、`refs/heads/` の個別ファイルが `packed-refs` 1つにまとまる。参照が多いときのための最適化で、見え方は変わらない。
- **注釈付きタグはそれ自体がオブジェクト**（`git cat-file -t v1` は `tag`）。名前 `v1` が指すのはタグオブジェクトで、`v1^{commit}` と書くと **その先のコミット** になる（`rev-parse` の結果が2行で違うのはこのため）。軽量タグは `refs/tags/` にコミット名を直接置くだけで、オブジェクトを作らない。

### 2-1. ref の保存形式とハッシュ方式（設定・版で変わる点）

```
$ git init --object-format=sha256 demo256
Initialized empty Git repository in /tmp/demo/c01/demo256/.git/
$ git rev-parse --show-object-format; echo hello | git hash-object --stdin
sha256
2cf8d83d9ee29543b34a87727421fdecb7e3f3a183d337639025de576db9ebb4
```

```
$ git init --ref-format=reftable demo-rt
Initialized empty Git repository in /tmp/demo/c01/demo-rt/.git/
$ git rev-parse --show-ref-format; ls .git; cat .git/HEAD; ls .git/reftable
reftable
HEAD
config
description
hooks
info
objects
refs
reftable
ref: refs/heads/.invalid
0x000000000001-0x000000000001-d97fb9ee.ref
tables.list
```

- **ハッシュ方式は `sha1` が既定**。`git init --object-format=sha256` で SHA-256（64桁）のリポジトリを作れる（`git init` の man ページは «`sha1` is the default» と書く）。**同じ内容でも名前が違う**（上で `hello` の blob が別の名前になっている）。SHA-1 と SHA-256 のリポジトリの間で、そのままコミットを渡すことはできない〔補足：互換の仕組みは `hash-function-transition` の文書にあり、ここでは実行していない〕。
- **ref の保存形式は `files` が既定**（個別ファイル＋ `packed-refs`）。`--ref-format=reftable` で別形式になる。reftable では `.git/refs/heads/` に個別のファイルを置かず、`.git/reftable` の中の表に入る。**`.git/HEAD` は `ref: refs/heads/.invalid` という固定の文字列になり、見ても現在のブランチは分からない**（`git symbolic-ref HEAD` で調べる）。`.git/refs/heads/main` を `cat` する手順はこの形式では使えない。
- 新規リポジトリの初期ブランチ名は **`init.defaultBranch`** で決まる。**未設定だと 2.53 でも `master`** で、下のように «将来 3.0 で main に変わる» という hint が出る。

```
$ git init demo-nodef
hint: Using 'master' as the name for the initial branch. This default branch name
hint: will change to "main" in Git 3.0. To configure the initial branch name
hint: to use in all of your new repositories, which will suppress this warning,
hint: call:
hint:
hint: 	git config --global init.defaultBranch <name>
hint:
hint: Names commonly chosen instead of 'master' are 'main', 'trunk' and
hint: 'development'. The just-created branch can be renamed via this command:
hint:
hint: 	git branch -m <name>
hint:
hint: Disable this message with "git config set advice.defaultBranchName false"
Initialized empty Git repository in /tmp/demo/c01/demo-nodef/.git/
$ git -C demo-nodef symbolic-ref HEAD
refs/heads/master
```

- この教材の例は、使い捨ての設定で `init.defaultBranch=main` にしてある。**実際のリポジトリでは `git branch --show-current` で名前を確かめる**癖を付ける。GitHub 上の新規リポジトリの既定ブランチ名は、ここで述べる Git の設定とは別の話（10 章）。

---

## 3. 3つの場所：作業ツリー・index・リポジトリ

| 場所 | 実体 | `git status` での見え方 |
| --- | --- | --- |
| **作業ツリー** | 普通のファイルとして見えているもの | 左右どちらでも «変更あり» の元 |
| **index**（ステージングエリア、キャッシュとも） | `.git/index`。次のコミットになる予定の **全ファイルの一覧** | `git add` で更新される |
| **リポジトリ（HEAD のコミット）** | 現在のブランチの先端のコミットの tree | `git commit` で進む |

`git status --short` の2文字は、**左が «HEAD と index の差»、右が «index と作業ツリーの差»**。

```
$ echo 'hello world' > greeting.txt
$ git status --short
 M greeting.txt
$ git diff --stat
 greeting.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
$ git diff --staged --stat
$ git add greeting.txt
$ git status --short
M  greeting.txt
$ git diff --stat
$ git diff --staged --stat
 greeting.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
$ git ls-files --stage greeting.txt
100644 3b18e512dba79e4c8300dd08aeb37f8e728b8dad 0	greeting.txt
$ echo 'third' >> greeting.txt; git status --short
MM greeting.txt
$ git diff
diff --git a/greeting.txt b/greeting.txt
index 3b18e51..6b79d10 100644
--- a/greeting.txt
+++ b/greeting.txt
@@ -1 +1,2 @@
 hello world
+third
$ git diff --staged
diff --git a/greeting.txt b/greeting.txt
index ce01362..3b18e51 100644
--- a/greeting.txt
+++ b/greeting.txt
@@ -1 +1 @@
-hello
+hello world
$ git commit -qam '3つ目'; git status --short
```

- 編集しただけ（` M`）：index は HEAD のまま。`git diff`（引数なし）が **作業ツリー対 index**、`git diff --staged`（`--cached` の別名）が **index 対 HEAD**。
- `git add` のあと（`M `）：差が左の列に移り、`git diff` は空になる。**初心者が «変更が消えた» と思う場所**だが、ステージ側に移っただけ。
- add のあとにまた編集（`MM`）：**同じファイルが2つの版を持つ**。index には «hello world»、作業ツリーには «hello world / third»。`git commit` が記録するのは **index の方だけ**（`git commit -a` は追跡中のファイルを先に index へ入れてからコミットする。上の最後の行は `-a` を使った）。
- 同じ内容でも、`git diff` の `index 3b18e51..6b79d10` は «index 側の blob → 作業ツリー側の blob» を表している。

```text
作業ツリー ──git add──> index ──git commit──> HEAD(ブランチ) → commit
    ^                                           │
    └──────────── git restore / switch ─────────┘   (取り出し)
```

### 3-1. HEAD が «ブランチではなくコミットを直接指す» とき

```
$ git switch --detach HEAD~1
HEAD is now at c97b449 2つ目
$ git status | head -1
HEAD detached at c97b449
$ cat .git/HEAD
c97b449c11d1eeb86358df9fb95501f854ffecbb
$ git branch --show-current | wc -c; git symbolic-ref HEAD
0
fatal: ref HEAD is not a symbolic ref
$ git switch main
Previous HEAD position was c97b449 2つ目
Switched to branch 'main'
$ git branch --show-current
main
$ cat .git/HEAD
ref: refs/heads/main
```

- `git switch --detach HEAD~1` のあと、`.git/HEAD` は **`ref: …` ではなくコミット名そのもの**になった。これが **detached HEAD**。
- この状態で `git commit` すると、**どのブランチも指さないコミット** ができる。`git switch main` で離れると、そのコミットを指す名前が無く、あとで探すには reflog（7 章）が要る。**«作業するならブランチ名を付けてから» が原則**（`git switch -c 名前`）。
- 特定のタグやコミットを見て回るだけなら、detached HEAD は正常な使い方。

---

## 4. 判断の型

| 状況 | 見るもの・コマンド |
| --- | --- |
| オブジェクトの種類を知りたい | `git cat-file -t 名前`。中身は `-p`、大きさは `-s` |
| コミットがどの tree を指しているか | `git cat-file -p コミット`、`git ls-tree -r コミット` |
| ブランチ名からコミットを知りたい | `git rev-parse ブランチ名` |
| 今ブランチ上にいるか detached か | `git symbolic-ref HEAD`（ブランチ上なら名前、detached では `not a symbolic ref` のエラー）／`git branch --show-current`（detached では空文字列） |
| 変更が «どこまで進んだ» か | `git status --short`。左列＝ステージ済み、右列＝未ステージ |
| 未ステージの差／ステージ済みの差 | `git diff`／`git diff --staged` |
| 同じファイルが2回入ってもリポジトリが太らないか | 同じ内容は同じ blob なので増えない |
| ブランチを1つ増やすコスト | 1行のファイルを1つ作るだけ |

## 5. 落としやすい点

1. **«コミット = 差分» ではない**。コミットは tree（全体の写真）への参照。差分は表示のたびに計算される。
2. **ファイル名は blob ではなく tree が持つ**。名前を変えても内容が同じなら blob は同じ。このため Git は «リネームの記録» を持たず、比較時に内容の近さで推測する（`git log --follow`、`git diff -M`。4 章）。
3. **HEAD の指す先は2通り**。ブランチ（`ref: refs/heads/…`）か、コミット直指し（detached）。
4. **ブランチを消しても、コミットはすぐには消えない**。名前が無くなるだけで、到達できなくなったオブジェクトが `gc` で消えるのは後（7・9 章）。
5. **軽量タグと注釈付きタグ**は別物。`git cat-file -t タグ名` が `commit` なら軽量、`tag` なら注釈付き。
6. **`MM` のとき、コミットされるのは index の版**。«直したのにコミットに入っていない» の典型。
7. **`.git/refs/heads/…` を直接読む手順は、ref の形式が files のときだけ使える**。reftable では `git rev-parse`／`git symbolic-ref` を使う。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| オブジェクトは blob・tree・commit・tag の4種類 | <https://git-scm.com/docs/gitglossary>（object の項）。実行：1-1〜1-3 節 |
| blob は内容のみでファイル名を持たず、同じ内容は同じ名前（`hello` を2つのファイル名で add して同じ blob） | 実行：`blob`・`addtree` ブロック |
| オブジェクト名は «種類 大きさ NUL 内容» の SHA-1 | 実行：`printf 'blob 6\0hello\n' \| sha1sum` が `hash-object` と一致。<https://git-scm.com/docs/git-hash-object> |
| `git cat-file -t/-s/-p` の意味 | <https://git-scm.com/docs/git-cat-file> ・実行 |
| index の中身は `git ls-files --stage`、`write-tree` で tree になる | <https://git-scm.com/docs/git-ls-files> ・ <https://git-scm.com/docs/git-write-tree> ・実行 |
| commit は tree と parent・author・committer・メッセージを持つ | 実行：`commit` ブロック |
| 変更のない部分は前のコミットと同じ blob を共有する | 実行：2つ目のコミットの `ls-tree -r` |
| ブランチは `refs/heads/` の1行のファイル。HEAD は `ref: refs/heads/main` | 実行：`refs` ブロック。<https://git-scm.com/docs/gitrepository-layout> |
| `HEAD~1` `HEAD^` は親、`v1^{commit}` は注釈付きタグの先のコミット | <https://git-scm.com/docs/gitrevisions> ・実行 |
| `git pack-refs` で個別のファイルが `packed-refs` にまとまる | 実行：`refs` ブロック。<https://git-scm.com/docs/git-pack-refs> |
| 既定のハッシュは sha1、既定の ref 形式は files | `man git-init`（2.53.0 の記述）。<https://git-scm.com/docs/git-init> |
| `--object-format=sha256` で SHA-256 のリポジトリ（同じ内容でも名前が違う） | 実行：`sha256` ブロック |
| `--ref-format=reftable` では `HEAD` が `ref: refs/heads/.invalid`、`.git/reftable` に表 | 実行：`reftable` ブロック |
| `init.defaultBranch` 未設定だと 2.53 でも master。hint は «3.0 で main に変わる» と書く | 実行：`nodefault` ブロック。<https://git-scm.com/docs/git-init> |
| `git status --short` の2文字の左は HEAD と index、右は index と作業ツリー | <https://git-scm.com/docs/git-status>（Short Format）・実行：`index` ブロック |
| `git diff` は作業ツリー対 index、`--staged` は index 対 HEAD | <https://git-scm.com/docs/git-diff> ・実行 |
| detached HEAD では `.git/HEAD` がコミット名になり、`symbolic-ref` はエラー、`--show-current` は空 | 実行：`detached` ブロック |
| tree のモード 100644／100755／120000／040000、空のディレクトリは入らない | 実行：`modes` ブロック。<https://git-scm.com/docs/git-ls-tree> |
| 実行環境は git 2.53.0（使い捨てリポジトリ・固定の作者と日時） | `git --version` ・ `sources/SOURCES.md` |
