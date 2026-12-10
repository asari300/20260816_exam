---
title: 履歴を読む（log・show・blame・範囲指定・bisect）
order: 4
field: 履歴を読む
desc: log の表示と絞り込み、show と blame、リビジョンの書き方、二点（A..B）と三点（A...B）の違い（log と diff で意味が逆になる点）、バグの混入コミットを二分探索する bisect
---

# 履歴を読む（log・show・blame・範囲指定・bisect）

この章が終わると、次のことができる。

- `git log` を **目的に合わせて絞り込む**（作者・期間・メッセージ・内容・ファイル）。
- **`A..B` と `A...B`** が `log` と `diff` で意味が違うことを説明できる。
- 1行ごとの来歴を `blame` で、バグを入れたコミットを `bisect` で見つけられる。

教材全体での比重は **8%**（教材独自の配分）。実機は git 2.53.0。履歴はすべて使い捨てのリポジトリで作ったもので、日付は固定している。

例で使う履歴（9コミット）：

```text
* bb に追記                              ← main（HEAD）
* b を bb にリネーム
* a の2行目を大文字に
*   feature を取り込む   (タグ v1)       ← マージコミット
|\
| * feature: x を拡張（fix 含む）        ← 作者だけ other
| * feature: x.txt を追加
* | main: b を修正
|/
* a に追記
* 初期コミット
```

---

## 1. git log：履歴を一覧する

`git log` は **HEAD から親を辿って** コミットを新しい順に出す。

```
$ git log -2
commit 1e929f8a217fbd6d3ce6cc23cf0d00dc36d8f04b
Author: user <user@example.com>
Date:   Mon Mar 9 12:00:00 2026 +0000

    bb に追記

commit 4cba21c454d943361db7c41253ef83bba1855d59
Author: user <user@example.com>
Date:   Sun Mar 8 12:00:00 2026 +0000

    b を bb にリネーム
$ git log --oneline
1e929f8 bb に追記
4cba21c b を bb にリネーム
192d792 a の2行目を大文字に
7144cc0 feature を取り込む
3eea204 main: b を修正
4d99495 feature: x を拡張（fix 含む）
cc9a220 feature: x.txt を追加
384df7d a に追記
01e68a2 初期コミット
$ git log --oneline --graph --decorate --all
* 1e929f8 (HEAD -> main) bb に追記
* 4cba21c b を bb にリネーム
* 192d792 a の2行目を大文字に
*   7144cc0 (tag: v1) feature を取り込む
|\  
| * 4d99495 (feature) feature: x を拡張（fix 含む）
| * cc9a220 feature: x.txt を追加
* | 3eea204 main: b を修正
|/  
* 384df7d a に追記
* 01e68a2 初期コミット
$ git log --first-parent --oneline; git log --merges --oneline; git log --no-merges --oneline
1e929f8 bb に追記
4cba21c b を bb にリネーム
192d792 a の2行目を大文字に
7144cc0 feature を取り込む
3eea204 main: b を修正
384df7d a に追記
01e68a2 初期コミット
7144cc0 feature を取り込む
1e929f8 bb に追記
4cba21c b を bb にリネーム
192d792 a の2行目を大文字に
3eea204 main: b を修正
4d99495 feature: x を拡張（fix 含む）
cc9a220 feature: x.txt を追加
384df7d a に追記
01e68a2 初期コミット
```

- 既定の表示は ハッシュ・作者・日付・メッセージ。`--oneline` は **短いハッシュ1つ＋件名** の1行。
- `--graph` は **履歴の枝分かれ・合流を文字の線で描く**。`--decorate` は **ブランチ・タグ・HEAD の名札** を付ける。既定（`log.decorate` が `auto`）では **出力が端末のときだけ** 付くので、上の `--oneline` だけの出力（ファイルに取った）には名札が無い。`--all` は **すべての参照から** 辿る（HEAD から辿れないブランチも出る）。
- `--first-parent` は **マージコミットの第1親だけを辿る**（`main` に取り込まれた時点の流れ。feature の中のコミットは出ない）。`--merges` は親が2つ以上のコミットだけ、`--no-merges` はそれを除く。
- ログが長いときはページャ（`less`）に渡される。`-n`（`-3` のように数字）で件数を絞る。

### 1-1. 絞り込み

```
$ git log --oneline --author=other
4d99495 feature: x を拡張（fix 含む）
$ git log --oneline --grep=fix
4d99495 feature: x を拡張（fix 含む）
$ git log --oneline --since=2026-03-05 --until=2026-03-07
7144cc0 feature を取り込む
3eea204 main: b を修正
$ git log --format='%h %ad %s' --date=short -3
1e929f8 2026-03-09 bb に追記
4cba21c 2026-03-08 b を bb にリネーム
192d792 2026-03-07 a の2行目を大文字に
$ git log --oneline -S'line4'
384df7d a に追記
$ git log --oneline -G'LINE[0-9]'
192d792 a の2行目を大文字に
$ git log --oneline -- b.txt
4cba21c b を bb にリネーム
3eea204 main: b を修正
01e68a2 初期コミット
$ git log --oneline --follow -- bb.txt
1e929f8 bb に追記
4cba21c b を bb にリネーム
3eea204 main: b を修正
01e68a2 初期コミット
$ git log -L2,3:a.txt --oneline -s; git log -L2,3:a.txt --oneline | head -20
192d792 a の2行目を大文字に
01e68a2 初期コミット
192d792 a の2行目を大文字に

diff --git a/a.txt b/a.txt
--- a/a.txt
+++ b/a.txt
@@ -2,2 +2,2 @@
-line2
+LINE2
 line3
01e68a2 初期コミット

diff --git a/a.txt b/a.txt
--- /dev/null
+++ b/a.txt
@@ -0,0 +2,2 @@
+line2
+line3
$ git grep -n line4 v1 -- a.txt
v1:a.txt:4:line4
$ git shortlog -sn --no-merges HEAD
     7	user
     1	other
$ git describe
fatal: No annotated tags can describe '1e929f8a217fbd6d3ce6cc23cf0d00dc36d8f04b'.
However, there were unannotated tags: try --tags.
(終了コード 128)
$ git rev-list --count HEAD; git describe --tags; git describe --tags --always v1~1
9
v1-3-g1e929f8
3eea204
```

| オプション | 意味 | 落としやすい点 |
| --- | --- | --- |
| `--author=パターン` | 作者が一致（正規表現） | コミッターではなく **作者**（`--committer` は別） |
| `--grep=パターン` | **メッセージ** に一致 | 差分の中身は見ない |
| `--since`／`--until`（`--after`／`--before`） | 日付の範囲 | `--since-as-filter` という別の絞り込みもある（範囲内のコミットをすべて見る。`man git-log`） |
| `-S文字列`（ピッケル） | **その文字列の出現回数が変わった** コミット | 文字列が増減したコミット。単語を「消した／足した」コミットを探す |
| `-G正規表現` | **差分の行に** 正規表現が一致するコミット | 数が変わらない書き換えも拾う（上の `LINE2` は `-S` だと拾わない） |
| `-- パス` | そのパスに触れたコミットだけ | パスの前の `--` を省くと、ブランチ名との区別が付かず曖昧エラーになることがある |
| `--follow -- ファイル` | **リネームをまたいで** 追う | **1つのファイルにだけ** 効く（ディレクトリを渡してもエラーにはならないが、リネームは追わない） |
| `-L 開始,終了:ファイル` | **その行範囲の履歴**（差分つき） | 行がいつ作られ、どう変わったか |

- `-S'line4'` は、`line4` を追加した `a に追記` だけに一致した。`-G'LINE[0-9]'` は、`line2` を `LINE2` に書き換えたコミットに一致した（文字列の数は変わらないが差分の行には現れる）。
- **`git log -- b.txt` はリネーム前のコミットまでは追うが、リネームをまたいで `bb.txt` の履歴を出すには `--follow`** が必要（`bb.txt` に対する通常の `log` はリネームの時点で止まる）。リネームは «内容の近さからの推測» である（3 章）。
- `-L2,3:a.txt` は、2〜3行目が **作られた最初のコミットと、`LINE2` に変わったコミット** を差分つきで出した。
- `git grep -n line4 v1 -- a.txt` は **過去のコミット（v1）の内容を検索** する（`ブランチ:ファイル:行:内容`）。
- `git shortlog -sn --no-merges HEAD` は作者ごとの件数。**リビジョンを書かずに、標準入力が端末でない状態（スクリプトやパイプの中）で実行すると、標準入力のログを読もうとする**ので、`HEAD` を付ける（実行で確かめた：`git shortlog -sn < /dev/null` は出力が空、`script` で端末につないだ実行では `HEAD` の履歴の件数が出た。`man git-shortlog` の記述どおり）。
- `git rev-list --count HEAD` は HEAD から辿れるコミット数、`git describe --tags` は **最も近いタグからの距離**（`v1-3-g1e929f8`：v1 から3コミット先・ハッシュ `1e929f8`）。**軽量タグは `--tags` を付けないと `describe` に使われない**（下の `--tags` なしの実行はエラー。8 章）。

---

## 2. git show：1つのオブジェクトを見る

```
$ git show --stat --format='%h %an %s' HEAD
1e929f8 user bb に追記

 bb.txt | 1 +
 1 file changed, 1 insertion(+)
$ git show v1 --no-patch --format='%h %p | %s'
7144cc0 3eea204 4d99495 | feature を取り込む
$ git show HEAD~3:a.txt
line1
line2
line3
line4
$ git show :/リネーム --no-patch --oneline
4cba21c b を bb にリネーム
$ git rev-parse v1^1 v1^2 v1~1
3eea2042ff2760c5ab43b873a1c09ea202a6cfdf
4d99495e711a70cc63888ee1c5bf85a7cbefe48a
3eea2042ff2760c5ab43b873a1c09ea202a6cfdf
```

- `git show コミット` は **メッセージと、親との差分**。`--stat`／`--no-patch`（`-s`）で表示を絞る。`--format='…'` で書式を決める（`%h` 短いハッシュ、`%an` 作者名、`%s` 件名、`%p` 親）。
- **マージコミット `v1` の `%p` は親2つ** （`3eea204`＝main 側、`4d99495`＝feature 側）。
- **`コミット:パス` はそのコミット時点のファイルの内容**（`HEAD~3:a.txt`）。`git show` は blob、tree、tag にも使える。
- **`:/文字列` は «メッセージにその文字列を含む、最も新しいコミット»**。ハッシュを調べずに指せる。

### 2-1. リビジョンの書き方

| 書き方 | 意味 |
| --- | --- |
| `HEAD`、`@` | 今のコミット（`@` は `HEAD` の別名） |
| `ブランチ名`、`タグ名`、ハッシュ（先頭の数文字でも可） | そのコミット |
| `X~n` | **第1親を n 回辿った** コミット（`HEAD~2` は祖父母） |
| `X^`、`X^n` | **n 番目の親**（`X^` は `X^1`）。**マージコミット** で `^1`＝マージを実行した側（main。第1親）、`^2`＝持ってきた側（feature。第2親） |
| `X^{tree}`、`X^{commit}` | そのオブジェクトを tree／commit に解いたもの（1 章） |
| `:/文字列` | メッセージ検索 |

`v1^1` が `main` 側、`v1^2` が `feature` 側の先端。`v1~1` は第1親なので `v1^1` と同じ。

---

## 3. 範囲の指定：A..B と A...B

**`git log` と `git diff` では、`..` と `...` の意味が違う**（初学者がいちばん混乱する点）。例のために `v1` から `topic` ブランチを切って1コミット足し、`main` は先へ進んでいるものとする（`topic` は `main` と分岐した）。

```
$ git switch -q -c topic v1; echo t > t.txt; git add t.txt; git commit -qm 'topic: t.txt を追加'; git switch -q main
$ git log --oneline --graph --all
* 79072ac topic: t.txt を追加
| * 1e929f8 bb に追記
| * 4cba21c b を bb にリネーム
| * 192d792 a の2行目を大文字に
|/  
*   7144cc0 feature を取り込む
|\  
| * 4d99495 feature: x を拡張（fix 含む）
| * cc9a220 feature: x.txt を追加
* | 3eea204 main: b を修正
|/  
* 384df7d a に追記
* 01e68a2 初期コミット
$ git log --oneline main..topic
79072ac topic: t.txt を追加
$ git log --oneline topic..main
1e929f8 bb に追記
4cba21c b を bb にリネーム
192d792 a の2行目を大文字に
$ git log --oneline --left-right main...topic
> 79072ac topic: t.txt を追加
< 1e929f8 bb に追記
< 4cba21c b を bb にリネーム
< 192d792 a の2行目を大文字に
$ git log --oneline ^topic main
1e929f8 bb に追記
4cba21c b を bb にリネーム
192d792 a の2行目を大文字に
$ git merge-base main topic | cut -c1-7; git rev-parse --short v1
7144cc0
7144cc0
```

### 3-1. log の場合

| 書き方 | 意味 | 例の結果 |
| --- | --- | --- |
| `A..B` | **B から辿れて A から辿れない**（「A に無く B にある」） | `main..topic` は `topic: t.txt` の1件 |
| `B..A` | 逆 | `topic..main` は main 側の3件 |
| `A...B` | **どちらか片方からだけ辿れる**（対称差） | `main...topic` は両方。`--left-right` で `<`（A側）と `>`（B側）が分かる |
| `^A B` | A から辿れるものを **除外**して B | `^topic main` は `topic..main` と同じ |

- `git merge-base main topic` は **2つのブランチの共通祖先**（ここでは `v1` と同じ）。
- 「**このブランチを main に入れたら何が入るか**」は `git log main..topic`（プッシュ前の確認では `origin/main..HEAD`。8 章）。

### 3-2. diff の場合

```
$ git diff --stat main..topic
 a.txt           | 2 +-
 bb.txt => b.txt | 1 -
 t.txt           | 1 +
 3 files changed, 2 insertions(+), 2 deletions(-)
$ git diff --stat main...topic
 t.txt | 1 +
 1 file changed, 1 insertion(+)
$ git diff --stat main topic
 a.txt           | 2 +-
 bb.txt => b.txt | 1 -
 t.txt           | 1 +
 3 files changed, 2 insertions(+), 2 deletions(-)
```

| 書き方 | `git diff` での意味 |
| --- | --- |
| `git diff A..B`／`git diff A B` | **A と B の tree の差**（A→B。**2つは同じ**） |
| `git diff A...B` | **A と B の共通祖先 → B** の差（B 側で足された変更だけ） |

- 例では `main..topic`（＝`main topic`）に **`a.txt`・`bb.txt` の変更が入っている**。main にあって topic にない変更が «逆方向の差» として混じるため。`main...topic` は **topic が足した `t.txt` だけ**。
- **`log` では `...` が «対称差» だが、`diff` では «共通祖先からの片側» なので、意味が違う**。«PR で見える差分» に近いのは `...`（10 章）。
- `diff` で `A..B` と書いたのは «A と B を並べて比べる» の言い換えにすぎず、log の A..B の «B にだけある» とは別物。

---

## 4. git blame：行ごとの来歴

```
$ git blame -L 1,4 a.txt
^01e68a2 (user 2026-03-01 12:00:00 +0000 1) line1
192d7924 (user 2026-03-07 12:00:00 +0000 2) LINE2
^01e68a2 (user 2026-03-01 12:00:00 +0000 3) line3
384df7db (user 2026-03-02 12:00:00 +0000 4) line4
$ git blame -L 1,4 --date=short -e a.txt | cut -c1-70
^01e68a2 (<user@example.com> 2026-03-01 1) line1
192d7924 (<user@example.com> 2026-03-07 2) LINE2
^01e68a2 (<user@example.com> 2026-03-01 3) line3
384df7db (<user@example.com> 2026-03-02 4) line4
$ git blame -L 2,2 --porcelain a.txt | head -3
192d79243bd7871245b190e753a609f19f7c2577 2 2 1
author user
author-mail <user@example.com>
```

- 各行の先頭が **その行を最後に変えたコミット**（ハッシュ・作者・日時・行番号）。`^01e68a2` の `^` は **そのコミットが «ここより前は辿らない» 境界（ここでは最初のコミット）** という印。
- `-L 開始,終了` で行範囲を限定、`-e` で作者のメールアドレス表示、`--date=short` で日付の書式、`--porcelain` で機械向けの出力。
- **`blame` は «最後に触った人» であって «悪い人» ではない**。空白の整形や一括置換のコミットが来歴を隠す。`-w`（空白を無視）や、`--ignore-rev`／設定 `blame.ignoreRevsFile` で特定のコミットを飛ばせる（実行で確かめた：インデントだけを変えたコミットがあると、既定の `git blame` はそのコミットを示すが、`git blame -w`、`git blame --ignore-rev そのハッシュ`、`blame.ignoreRevsFile` にそのハッシュを書いた場合は、元のコミットを示した）。
- ファイルの移動・コピーをまたいで追う `-M`／`-C` もある〔補足：未実行〕。

---

## 5. git bisect：バグを入れたコミットを二分探索する

**«ここは正常だった» と «ここは壊れている» の2点が分かれば、間のコミットを半分ずつ試して**、壊れた最初のコミットを見つける。コミット数 n なら試行は約 log2(n) 回。

8コミットのうち、**5番目で `value.txt` が `ok` から `bad` に変わる**履歴で試した。まず手で答える方法。

```
$ git log --oneline
13526b7 変更 8
52f8458 変更 7
0b73b6a 変更 6
150d6e7 変更 5
5a64be6 変更 4
881ca15 変更 3
5d5d5b5 変更 2
e87d37c 変更 1
$ git bisect start
status: waiting for both good and bad commits
$ git bisect bad HEAD
status: waiting for good commit(s), bad commit known
$ git bisect good HEAD~7
Bisecting: 3 revisions left to test after this (roughly 2 steps)
[5a64be608ae49b2d4a6bdfe22fbf9d5bca7ecffd] 変更 4
$ cat value.txt
ok 4
$ git bisect good
Bisecting: 1 revision left to test after this (roughly 1 step)
[0b73b6a51e47a7867d03ed8703338f543f156f19] 変更 6
$ cat value.txt
bad 6
$ git bisect bad
Bisecting: 0 revisions left to test after this (roughly 0 steps)
[150d6e75375ecd3c9b998183eb5ddd7520e0f8be] 変更 5
$ git bisect bad
150d6e75375ecd3c9b998183eb5ddd7520e0f8be is the first bad commit
commit 150d6e75375ecd3c9b998183eb5ddd7520e0f8be
Author: user <user@example.com>
Date:   Thu Jan 1 11:00:00 2026 +0000

    変更 5

 f5.txt    | 1 +
 value.txt | 2 +-
 2 files changed, 2 insertions(+), 1 deletion(-)
 create mode 100644 f5.txt
$ git bisect log
git bisect start
# status: waiting for both good and bad commits
# bad: [13526b7add9bc3eb1f5ba5c00473e36ecdc51678] 変更 8
git bisect bad 13526b7add9bc3eb1f5ba5c00473e36ecdc51678
# status: waiting for good commit(s), bad commit known
# good: [e87d37ce3483909b606a1e06ec08b632830c4dd5] 変更 1
git bisect good e87d37ce3483909b606a1e06ec08b632830c4dd5
# good: [5a64be608ae49b2d4a6bdfe22fbf9d5bca7ecffd] 変更 4
git bisect good 5a64be608ae49b2d4a6bdfe22fbf9d5bca7ecffd
# bad: [0b73b6a51e47a7867d03ed8703338f543f156f19] 変更 6
git bisect bad 0b73b6a51e47a7867d03ed8703338f543f156f19
# bad: [150d6e75375ecd3c9b998183eb5ddd7520e0f8be] 変更 5
git bisect bad 150d6e75375ecd3c9b998183eb5ddd7520e0f8be
# first bad commit: [150d6e75375ecd3c9b998183eb5ddd7520e0f8be] 変更 5
$ git bisect reset
Previous HEAD position was 150d6e7 変更 5
Switched to branch 'main'
$ git status | head -1
On branch main
```

- `git bisect start` → `bad`（壊れている側）→ `good`（正常な側）で始める。以後 Git が **真ん中のコミットをチェックアウト（detached HEAD）** するので、テストして `git bisect good`／`git bisect bad` と答える。
- 3回の判定で `150d6e7`（変更 5）が **`is the first bad commit`**。8個のうち比べたのは 3個。
- `git bisect log` は判定の記録。`git bisect reset` で **元のブランチへ戻る**（これを忘れると detached HEAD のまま）。

判定をスクリプトに任せる方法（`bisect run`）。**終了コード 0 なら good、1〜127（125 を除く）なら bad、125 は «判定できない（スキップ）»、それ以外（128 以上）は探索の中止** と扱われる（`man git-bisect`。実行で確かめた：0 と 1 に加えて、125 を返したコミットは `There are only 'skip'ped commits left to test.` で判定不能として扱われ、130 は `bisect run failed: exit code 130 … is < 0 or >= 128` で中止、2 は bad として扱われた）。

```
$ git bisect start HEAD HEAD~7
Bisecting: 3 revisions left to test after this (roughly 2 steps)
[5a64be608ae49b2d4a6bdfe22fbf9d5bca7ecffd] 変更 4
$ git bisect run sh ../test.sh
running 'sh' '../test.sh'
Bisecting: 1 revision left to test after this (roughly 1 step)
[0b73b6a51e47a7867d03ed8703338f543f156f19] 変更 6
running 'sh' '../test.sh'
Bisecting: 0 revisions left to test after this (roughly 0 steps)
[150d6e75375ecd3c9b998183eb5ddd7520e0f8be] 変更 5
running 'sh' '../test.sh'
150d6e75375ecd3c9b998183eb5ddd7520e0f8be is the first bad commit
commit 150d6e75375ecd3c9b998183eb5ddd7520e0f8be
Author: user <user@example.com>
Date:   Thu Jan 1 11:00:00 2026 +0000

    変更 5

 f5.txt    | 1 +
 value.txt | 2 +-
 2 files changed, 2 insertions(+), 1 deletion(-)
 create mode 100644 f5.txt
bisect found first bad commit
$ git show --stat --format='%h %s' refs/bisect/bad | head -3
150d6e7 変更 5

 f5.txt    | 1 +
$ git bisect reset
Previous HEAD position was 150d6e7 変更 5
Switched to branch 'main'
```

- `git bisect start HEAD HEAD~7` のように **bad と good を一度に渡せる**（順は bad、good）。
- 結果は `refs/bisect/bad` にも残る。**最後に必ず `git bisect reset`**。

---

## 6. 判断の型

| 状況 | コマンド |
| --- | --- |
| 全体像をつかむ | `git log --oneline --graph --decorate --all` |
| 特定の人・期間・メッセージ | `--author`／`--since --until`／`--grep` |
| ある文字列がいつ入った／消えた | `git log -S文字列`（出現数の増減）、`-G`（差分の行に一致） |
| あるファイルの履歴（リネーム込み） | `git log --follow -- ファイル` |
| ある関数・行範囲の履歴 | `git log -L開始,終了:ファイル` |
| 過去の版のファイルを見る | `git show コミット:パス`、`git grep … コミット` |
| 行の最後の変更者 | `git blame -L 行範囲 ファイル` |
| 「main に無く topic にある」コミット | `git log main..topic` |
| 分岐してから topic が足した変更 | `git diff main...topic` |
| 共通祖先 | `git merge-base A B` |
| 壊れたコミットを探す | `git bisect start 壊れている 正常な` → `good`／`bad`、または `bisect run` |

## 7. 落としやすい点

1. **`A..B` は log と diff で意味が違う**（`log` は «B にだけある»、`diff` は «A と B を並べる»）。**`A...B` も log は対称差、diff は共通祖先からの片側**。
2. **ページャ**で出力が止まる。スクリプトでは `git --no-pager log` や `-n` を使う。
3. **`--follow` は1ファイルだけ**。ディレクトリを渡してもリネームは追わない。
4. **`-S` と `-G` は別物**。出現数が変わらない書き換えは `-S` に引っかからない。
5. **`blame` が示すのは整形・リネームのコミット**かもしれない。
6. **`--all` を付けないと、HEAD から辿れないブランチは出ない**。
7. **`bisect` は最後に `reset` する**。途中で detached HEAD のまま別の作業をしない。
8. **`HEAD~n` と `HEAD^n` は別物**（`~` は親を n 回遡る、`^n` は n 番目の親）。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| `git log` は HEAD から親を辿る。`--oneline` `--graph` `--decorate` `--all` | <https://git-scm.com/docs/git-log>・実行：`basic` ブロック |
| `--first-parent`・`--merges`・`--no-merges` | <https://git-scm.com/docs/git-log>・実行：`basic` ブロック |
| `--author`・`--grep`・`--since`／`--until`・`-S`・`-G`・`--follow`・`-L` | <https://git-scm.com/docs/git-log>・実行：`filter` ブロック |
| `git grep` に過去のリビジョンを渡せる | <https://git-scm.com/docs/git-grep>・実行：`filter` ブロック |
| `git describe --tags` は最近いタグからの距離（`v1-3-g…`）。軽量タグは `--tags` が要る（なしは `No annotated tags` のエラー） | <https://git-scm.com/docs/git-describe>・実行：`filter` ブロック |
| `git show コミット:パス`・`:/文字列`・`%p`・`--format` | <https://git-scm.com/docs/git-show>・<https://git-scm.com/docs/gitrevisions>・実行：`show` ブロック |
| `X~n`・`X^n` の意味、マージコミットで `^1` と `^2` が分かれる | <https://git-scm.com/docs/gitrevisions>・実行：`show` ブロック |
| log の `A..B` `B..A` `A...B`（`--left-right`）と `^A B` | <https://git-scm.com/docs/gitrevisions>（Specifying Ranges）・実行：`range` ブロック |
| diff の `A..B` は `A B` と同じ、`A...B` は共通祖先から B | <https://git-scm.com/docs/git-diff>・実行：`range2` ブロック |
| `git merge-base` は共通祖先 | <https://git-scm.com/docs/git-merge-base>・実行：`range` ブロック |
| blame の出力の見方・`-L`・`-e`・`--porcelain` | <https://git-scm.com/docs/git-blame>・実行：`blame` ブロック |
| bisect の手順（start・good・bad・log・reset）と `bisect run`、`first bad commit` の表示 | <https://git-scm.com/docs/git-bisect>・実行：`bisect`／`bisectrun` ブロック |
