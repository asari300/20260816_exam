---
title: 1.03 ファイル・ディレクトリの操作と管理（パーミッション・基本操作・リンク・FHS）
order: 3
field: 1.03 ファイルの操作と管理
desc: chmod と umask と SUID・SGID・スティッキービット・chown と chgrp・ファイルのメタデータ・cp mv rm とワイルドカード・find・tar と gzip bzip2 xz・ハードリンクとシンボリックリンク・FHS と locate whereis which type
---

# 1.03 ファイル・ディレクトリの操作と管理

101試験の主題1.03（重要度の小計 **13**）。項目は 1.03.1「ファイルの所有者とパーミッション」（重要度4）、1.03.2「基本的なファイル管理の実行」（**5**）、1.03.3「ハードリンクとシンボリックリンク」（2）、1.03.4「ファイルの配置と検索」（2）。
毎日使う基本操作なので、「知っている」では足りず **オプションごとの結果を予想できる**ことが目標。出力例はこの教材用に実行して取ったもの（ユーザー名などは置き換え済み。`alice` `bob` は検証用ユーザー）。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.03.1 | ファイル・スペシャルファイル・ディレクトリのアクセス権（`chmod` `ls`） | 1・2 |
| 1.03.1 | SUID・SGID・スティッキービット | 3 |
| 1.03.1 | ファイル作成マスク（`umask`） | 4 |
| 1.03.1 | 所有者・所有グループの変更（`chown` `chgrp`） | 5 |
| 1.03.2 | メタデータ（iノード番号・サイズ・タイムスタンプ・リンク数・所有者・アクセス権限） | 6 |
| 1.03.2 | `ls` `file` `touch` `cp` `mv` `rm` `mkdir` `rmdir` `cd` `pwd`、再帰コピー、再帰削除（`rm` `find`） | 7・8 |
| 1.03.2 | ワイルドカード（ファイル名のパターンマッチ） | 9 |
| 1.03.2 | `find` による検索と実行 | 10 |
| 1.03.2 | `tar` `gzip` `gunzip` `bzip2` `xz` | 11 |
| 1.03.3 | `ln` `ln -s`、`ls -lFi` での識別、コピーとリンクの違い、バージョン切り替えへの利用 | 12・13 |
| 1.03.4 | `find` `locate`（mlocate, plocate）`updatedb` `/etc/updatedb.conf` `type` `whereis` `which` | 14 |
| 1.03.4 | FHS の主要ディレクトリ | 15 |

---

## 1. パーミッションの読み方

`ls -l` の先頭の10文字が **種類（1文字）＋権限（3文字×3組）**。

```console
$ ls -l
-rw-r--r-- 1 root root  6 Dec 10 13:46 a.txt
drwxr-xr-x 2 root root 40 Dec 10 13:46 dir1
```

| 位置 | 意味 |
| --- | --- |
| 1文字目 | 種類。`-` 通常ファイル、`d` ディレクトリ、`l` シンボリックリンク、`c` キャラクタ型デバイス、`b` ブロック型デバイス、`s` ソケット、`p` 名前付きパイプ |
| 2〜4文字目 | **所有者（user, u）** の `r` `w` `x` |
| 5〜7文字目 | **所有グループ（group, g）** の `r` `w` `x` |
| 8〜10文字目 | **それ以外（other, o）** の `r` `w` `x` |

`file` コマンドは **中身を見て種類を判定する**（拡張子は見ない）。

```console
$ file a.txt dir1 /dev/null /usr/bin/passwd
a.txt:           ASCII text
dir1:            directory
/dev/null:       character special (1/3)
/usr/bin/passwd: setuid ELF 64-bit LSB pie executable, x86-64, ...
```

スペシャルファイル（デバイスファイル）は `/dev` にあり、`c` や `b` で始まる（`/dev/null` は `c`）。

### 通常ファイルとディレクトリで意味が違う

| 権限 | 通常ファイル | ディレクトリ |
| --- | --- | --- |
| `r` | 中身を読める | **名前の一覧を取れる**（`ls`） |
| `w` | 中身を書き換えられる | **中のファイルを作る・消す・名前を変える**（`x` も必要） |
| `x` | プログラムとして実行できる | **中に入れる・中のファイルにたどり着ける**（`cd`、パス名の通過） |

ディレクトリでの `r` と `x` の違いを、ほかのユーザー（`alice`）で確かめた。

```console
# chmod 711 dp        # other は x のみ
$ ls /tmp/l3e/dp
ls: cannot open directory '/tmp/l3e/dp': Permission denied
$ cat /tmp/l3e/dp/file          # 名前を知っていれば読める（ファイル自体の権限が許せば）
$ chmod 744 dp        # other は r のみ
$ ls /tmp/l3e/dp
file
$ ls -l /tmp/l3e/dp
ls: cannot access '/tmp/l3e/dp/file': Permission denied
total 0
-????????? ? ? ? ?            ? file
```

`r` だけでは名前の一覧しか見えず、**属性（`ls -l`）も中身も取れない**。逆に `x` だけなら一覧は取れないが、名前を知っていればたどり着ける。

> **引っかけ**：ファイルを **削除できるかは、ファイルの権限ではなく、そのファイルを含むディレクトリの `w` と `x`** で決まる。読み取り専用（`r--`）のファイルでも、親ディレクトリに書き込めれば `rm` できる。逆に、自分の所有ファイルでも、親ディレクトリに書けなければ消せない。
>
> **引っかけ**：root（管理者）は、権限が `000` のファイルでも読める（実機でも確認）。パーミッションは一般ユーザーを制限する仕組みで、root には効かない。

---

## 2. `chmod`：権限を変える

2通りの書き方がある。

### 数値（8進数）

`r=4`、`w=2`、`x=1` を足して、所有者・グループ・その他の3桁で書く。

| 数値 | 意味 | `ls -l` 表記 |
| --- | --- | --- |
| `644` | 所有者 `rw`、他は `r` | `-rw-r--r--` |
| `600` | 所有者のみ `rw` | `-rw-------` |
| `755` | 所有者 `rwx`、他は `r-x` | `-rwxr-xr-x` |
| `750` | 所有者 `rwx`、グループ `r-x`、他なし | `-rwxr-x---` |
| `777` | 全員 `rwx` | `-rwxrwxrwx` |

### 記号

`chmod [ugoa][+-=][rwxXst]`。対象は `u`（所有者）`g`（グループ）`o`（その他）`a`（全員）、操作は `+`（追加）`-`（削除）`=`（そのとおりに設定）。

```console
$ chmod 640 a.txt;            ls -l a.txt
-rw-r----- 1 root root 6 Dec 10 13:46 a.txt
$ chmod u+x,g-r,o+r a.txt;    ls -l a.txt
-rwx---r-- 1 root root 6 Dec 10 13:46 a.txt
$ chmod a=r a.txt;            ls -l a.txt
-r--r--r-- 1 root root 6 Dec 10 13:46 a.txt
```

| オプション | 意味 |
| --- | --- |
| `-R` | ディレクトリ以下を再帰的に変える |
| `X`（大文字） | **ディレクトリか、すでに誰かに実行権があるファイルにだけ** `x` を付ける |

`-R` と `X` の組み合わせは、**ファイルには `x` を付けず、ディレクトリだけに付ける**ときの定番。

```console
$ chmod -R 600 t              # ディレクトリも 600 になって入れなくなる
$ chmod -R u+rwX t
$ ls -lR t
t:
drwx------ 2 root root 60 Dec 10 14:06 d
-rw------- 1 root root  0 Dec 10 14:06 f
t/d:
-rw------- 1 root root 0 Dec 10 14:06 g
```

権限を変えられるのは **ファイルの所有者と root だけ**。

---

## 3. SUID・SGID・スティッキービット

通常の3桁の前に **4桁目**を付けて指定する特殊な権限。`ls -l` では `x` の位置に現れる。

| 名前 | 数値 | 記号 | `ls -l` の表示 | 効果 |
| --- | --- | --- | --- | --- |
| **SUID** | 4 | `u+s` | 所有者の `x` の位置が `s` | **実行ファイル**を、**実行した人ではなくファイルの所有者の権限**で動かす |
| **SGID** | 2 | `g+s` | グループの `x` の位置が `s` | 実行ファイル：**所有グループ**の権限で動かす。**ディレクトリ：中に作ったファイルが、そのディレクトリのグループを引き継ぐ** |
| **スティッキービット** | 1 | `+t` | その他の `x` の位置が `t` | **ディレクトリ**で、中のファイルを **ファイルの所有者（またはディレクトリの所有者・root）しか消せない・名前を変えられない** |

実機で確かめた表示。

```console
$ chmod 4755 s1; chmod 2755 s2; chmod 1777 s3; chmod 4644 old.txt
$ ls -l s1 s2 s3 old.txt
-rwsr-xr-x 1 root root 0 Dec 10 13:46 s1
-rwxr-sr-x 1 root root 0 Dec 10 13:46 s2
-rwxrwxrwt 1 root root 0 Dec 10 13:46 s3
-rwSr--r-- 1 root root 0 Jan  2  2025 old.txt
$ ls -ld /tmp /usr/bin/passwd
drwxrwxrwt 9 root root  240 Dec 10 13:46 /tmp
-rwsr-xr-x 1 root root 118168 Nov 17 10:10 /usr/bin/passwd
```

> **引っかけ**：大文字の `S` や `T` は、**元の `x` が無い状態でビットだけが立っている**（意味をなさない設定）。`old.txt` は `-rwSr--r--`（所有者に実行権が無いのに SUID）。小文字は `x` も立っている。
>
> **引っかけ**：`passwd` に SUID が付いているのは、一般ユーザーが自分のパスワードを変えるとき、**root 所有の `/etc/shadow` を書き換えられる**ようにするため。`/tmp` に `t` が付いているのは、全員が書き込める場所で **他人のファイルを消されないため**。

### SGID ディレクトリの効果

グループ `dev` のディレクトリ `shared` に SGID を付けると、`alice` が作ったファイルのグループが **`alice` ではなく `dev`** になる。

```console
# chgrp dev shared; chmod 2775 shared
$ ls -ld shared
drwxrwsr-x 2 root dev 40 Dec 10 14:06 shared
$ su alice -c 'touch shared/f1; mkdir shared/sub'
$ ls -l shared
-rw-rw-r-- 1 alice dev  0 Dec 10 14:06 f1
drwxrwsr-x 2 alice dev 40 Dec 10 14:06 sub
```

SGID なしの同じ構成（`plain`）では、`alice` が作ったファイルのグループは `alice`（`-rw-rw-r-- 1 alice alice`）になる。**共有フォルダを作る定番の設定**。サブディレクトリにも SGID が引き継がれる点も確認できる。

スティッキービットの効果（`tdir` は `1777`、`ownerfile` の所有者は `alice`）。

```console
# su bob -c "rm -f tdir/ownerfile"
rm: cannot remove 'tdir/ownerfile': Operation not permitted
```

`o+w` だけで `t` が無いディレクトリ（`wdir`）では、同じ操作を `bob` ができてしまった（`rm` は成功）。

> **引っかけ**：GNU の `chmod` は、**ディレクトリでは、数値で指定しても SUID/SGID を自動では消さない**。`chmod 1770` を `2770` のディレクトリに実行しても SGID は残り、`drwxrwsr-T` のようになる（実機で確認）。消すなら `chmod g-s`、または `chmod 00755` のように先頭に 0 を足す（`chmod(1)`）。

---

## 4. `umask`：新規ファイルの権限を決める

新しく作るファイルは **最大でも 666（`rw-rw-rw-`）**、ディレクトリは **777**。ここから **`umask` のビットを引いた**（マスクした）値になる。

| `umask` | ファイル | ディレクトリ |
| --- | --- | --- |
| `022` | `644`（`rw-r--r--`） | `755`（`rwxr-xr-x`） |
| `077` | `600`（`rw-------`） | `700`（`rwx------`） |
| `002` | `664`（`rw-rw-r--`） | `775`（`rwxrwxr-x`） |

```console
$ umask
0022
$ touch u1; mkdir ud; ls -ld u1 ud
-rw-r--r-- 1 root root  0 Dec 10 13:46 u1
drwxr-xr-x 2 root root 40 Dec 10 13:46 ud
$ (umask 077; touch u2; mkdir ud2; ls -ld u2 ud2)
-rw------- 1 root root  0 Dec 10 13:46 u2
drwx------ 2 root root 40 Dec 10 13:46 ud2
$ umask -S
u=rwx,g=rx,o=rx
```

`umask -S` は、**許可されるビット**を記号で表示する（引く値ではなく残る値）。`umask` 自体は **シェルのプロセスごとの設定**で、サブシェル `( ... )` の中で変えても外には影響しない。

> **引っかけ**：`umask` は **引き算に見えるが、正しくはビットのマスク**。`umask 022` で通常ファイルが `755` にならない理由は、ファイルは **実行権（x）が最初から付かない**（元が 666 だから）。
>
> **補足**：Debian では一般ユーザーの `umask` が `0002`（実機で確認。`USERGROUPS_ENAB yes` により、ユーザー名と同じ名前のグループを持つユーザーは `002`）、root は `0022`。ディストリビューションの設定による。

---

## 5. 所有者・所有グループを変える：`chown`、`chgrp`

| コマンド | 意味 |
| --- | --- |
| `chown ユーザー ファイル` | 所有者だけ変更 |
| `chown ユーザー:グループ ファイル` | 所有者と所有グループを同時に変更（`.` 区切りも可だが `:` が標準） |
| `chown :グループ ファイル` | グループだけ変更 |
| `chgrp グループ ファイル` | グループだけ変更 |
| `-R` | ディレクトリ以下を再帰的に変更 |

```console
# chown alice:dev a.txt;  ls -l a.txt
-r--r--r-- 1 alice dev 6 Dec 10 13:46 a.txt
# chgrp bob a.txt;        ls -l a.txt
-r--r--r-- 1 alice bob 6 Dec 10 13:46 a.txt
# chown :dev a.txt; chown bob a.txt;  ls -l a.txt
-r--r--r-- 1 bob dev 6 Dec 10 13:46 a.txt
```

| 変更できる人 |
| --- |
| **`chown`（所有者の変更）は root のみ** |
| `chgrp`（グループの変更）は、**所有者かつ、変更先のグループのメンバー**であれば一般ユーザーも可 |

---

## 6. ファイルのメタデータ

ファイルの名前と中身以外に、iノード（inode）という管理情報にまとめて持っている。`stat` で全部見える。

```console
$ stat a.txt
  File: a.txt
  Size: 6         	Blocks: 8          IO Block: 4096   regular file
Device: 0,99	Inode: 45          Links: 1
Access: (0644/-rw-r--r--)  Uid: (    0/    root)   Gid: (    0/    root)
Access: <時刻>
Modify: <時刻>
Change: <時刻>
 Birth: <時刻>
```

| メタデータ | 内容 | `ls` での見方 |
| --- | --- | --- |
| **iノード番号** | ファイルシステム内での識別番号 | `ls -i` |
| サイズ | バイト数 | `ls -l` の5列目、`ls -lh` で人が読む単位 |
| **タイムスタンプ** | 3種類（下表） | `ls -l`（既定は mtime）、`ls -lu`（atime）、`ls -lc`（ctime） |
| **リンク数** | このiノードを指す名前の数 | `ls -l` の2列目 |
| 所有者・所有グループ | ファイルの持ち主 | `ls -l` の3・4列目 |
| アクセス権限 | `rwx` と特殊ビット | `ls -l` の1列目 |

| 時刻 | 名前 | 更新されるとき |
| --- | --- | --- |
| atime | アクセス時刻 | 読んだとき |
| **mtime** | 変更時刻（`ls -l` の既定） | **中身を書き換えたとき** |
| **ctime** | iノード変更時刻 | **メタデータ（権限・所有者・リンク数）を変えたとき、中身を変えたとき** |

> **引っかけ**：**ファイル名はメタデータではない**。名前はディレクトリが持つ «名前→iノード番号» の対応表（ディレクトリエントリ）に入っている。だから `mv`（同じファイルシステム内）はiノードを変えず、リンクを張り替えるだけ。
>
> **引っかけ**：ctime は «作成時刻» ではない。`chmod` でも更新される。作成時刻は `Birth`（ファイルシステムによっては取れない）。

---

## 7. 基本操作：`ls` `touch` `cp` `mv` `rm` `mkdir` `rmdir` `cd` `pwd`

| コマンド | 主なオプション | 注意点 |
| --- | --- | --- |
| `ls` | `-l` 詳細、`-a` 隠しファイルも（`.` `..` も）、`-A` `.` `..` を除く、`-h` 人が読むサイズ、`-t` 更新が新しい順、`-r` 逆順、`-S` サイズ順、`-d` ディレクトリ自体を表示、`-R` 再帰、`-F` 種類を記号で表示（`/` `*` `@`）、`-i` iノード番号 | `ls -ltr` は «更新が古い順＝一番下が最新» |
| `touch` | `-t 202501020304` 時刻を指定、`-d '3 days ago'` | **存在しなければ空のファイルを作る**。存在すれば更新時刻だけ変える |
| `cp` | `-r`（`-R`）再帰、`-a` 属性も保つ再帰コピー、`-p` 所有者・時刻などを保つ、`-i` 上書き前に確認、`-v`、`-f` 強制、`-l` コピーの代わりにハードリンクを作る | **ディレクトリは `-r` が無いと省略される** |
| `mv` | `-i` 確認、`-n` 上書きしない | 同じファイルシステム内なら名前の付け替えだけで一瞬。**名前変更も移動も同じコマンド** |
| `rm` | `-r` 再帰、`-f` 確認しない・無くてもエラーにしない、`-i` 確認 | **ゴミ箱は無い**。ディレクトリは `-r` が要る |
| `mkdir` | `-p` 途中のディレクトリも作る | `-p` は既存でもエラーにしない |
| `rmdir` | `-p` 親も順に消す | **空のディレクトリしか消せない** |
| `cd` | `cd` ＝ホームへ、`cd -` ＝直前のディレクトリへ | シェルの組み込みコマンド |
| `pwd` | `-P` 実体のパス（リンクをたどる） | |

```console
$ cp src dstfail
cp: -r not specified; omitting directory 'src'
$ cp -r src dst
$ cp -a src dsta
$ rmdir dst
rmdir: failed to remove 'dst': Directory not empty
$ rm -r dst
$ rm dsta/d1
rm: cannot remove 'dsta/d1': Is a directory
$ mkdir -p a/b/c; rmdir -p a/b/c
```

`-a` は `-dR --preserve=all` と同じ意味（`cp(1)`）で、**シンボリックリンクをリンクのままコピー**し、所有者・時刻・権限も保つ。バックアップのコピーには `-a`。

> **引っかけ**：`rm -r ディレクトリ` はその下をすべて消す。**`rm -rf /` 系の操作は取り返しがつかない**。ワイルドカードと組み合わせる前に `ls` で同じパターンを確かめる。
>
> **引っかけ**：`cp` と `mv` で、コピー先が **既存のディレクトリ**なら «その中に入れる»、**存在しない名前**なら «その名前で作る»（`cp -r src dst` は `dst` が無ければ `dst` ができ、あれば `dst/src` になる）。

---

## 8. 再帰削除とパターンでの削除

再帰的な削除は `rm -r`。**条件に合うものだけ**消すときは `find` が安全（実行前に `-print` で確かめる）。

```console
$ find d1 -name "*.log" -delete
```

`-delete` は **条件より後ろ**に書く。`find(1)` に「`-delete` を最初に置くと、全部消そうとする」と警告がある。

---

## 9. ワイルドカード（グロブ）

ファイル名のパターンは **シェルが展開する**（コマンドに渡る前に）。正規表現（1.04.4）とは別物で、記号の意味も違う。

| パターン | 一致するもの |
| --- | --- |
| `*` | 任意の文字列（空も）。**先頭が `.` のファイルには一致しない** |
| `?` | 任意の1文字 |
| `[abc]` | `a` `b` `c` のどれか1文字 |
| `[a-c]` | 範囲 |
| `[!abc]`（`[^abc]`） | それ以外の1文字 |
| `{a,b}` | ブレース展開。**ワイルドカードではなくシェルの機能**で、ファイルが存在しなくても展開される |

```console
$ ls
A1.txt  a1.txt  a10.txt  a2.txt  ab.log  b1.txt  my file.txt
$ echo *.txt
A1.txt a1.txt a10.txt a2.txt b1.txt my file.txt
$ echo a?.txt
a1.txt a2.txt
$ echo a[!1].txt
a2.txt
$ echo [a-b]*.log
ab.log
$ echo {a,b}1.txt
a1.txt b1.txt
$ echo "*.txt"
*.txt
$ echo ???.txt
a10.txt
```

ダブルクォートかシングルクォートで囲むか `\` を付けると展開されない（`echo "*.txt"`）。`echo *` が **`.hidden` を出さない**のも確認できた。Bash 5.2 では `echo .*` が `.` と `..` を含めず `.hidden` だけを返す（`globskipdots` が既定で有効）。

> **引っかけ**：`*.txt` が一致しないとき、bash は **パターンの文字列をそのまま**コマンドに渡す（`ls *.xyz` → `ls: cannot access '*.xyz'`）。「ファイルが無い」ではなく «パターンが展開できなかった» という挙動。
>
> **引っかけ**：ファイル名を並べた順（ロケール）が環境で違う。`C` ロケールは大文字が先（`A1.txt` が `a1.txt` より前）で、`en_US` や `ja_JP` では大文字小文字を混ぜて並べる。

---

## 10. `find`：条件で探して処理する

書式は `find 探す場所 [条件...] [アクション]`。アクションを省略すると `-print`。

| 条件 | 意味 |
| --- | --- |
| `-name 'パターン'` | ファイル名（**パスではなく名前**）。大文字小文字を区別。ワイルドカードは **クォートして `find` に渡す** |
| `-iname` | 大文字小文字を区別しない |
| `-type f` / `d` / `l` | 通常ファイル / ディレクトリ / シンボリックリンク |
| `-size +100k` / `-1M` | サイズ（`+` より大きい、`-` より小さい）。単位 `c` `k` `M` `G` |
| `-mtime -1` / `+2` | 更新が **1日以内** / **2日より前**（日数は切り捨て） |
| `-newer ファイル` | そのファイルより新しい |
| `-perm 644` / `-perm -4000` | 権限が **ちょうど** 644 / **SUID が立っている**（`-` は «すべてのビットを含む»） |
| `-user ユーザー` `-group グループ` | 所有者・グループ |
| `-maxdepth N` | 探す深さの上限（`-name` などより前に書く） |
| `!` `-o` `\( \)` | 否定・OR・まとめ（括弧は `\` が要る） |

| アクション | 意味 |
| --- | --- |
| `-print` | 表示（既定） |
| `-ls` | `ls -l` 風に表示 |
| `-exec コマンド {} \;` | **見つけたものを1件ずつ**コマンドに渡す。`{}` が見つけたパス |
| `-exec コマンド {} +` | **まとめて**1回のコマンドに渡す（`xargs` に近く効率がよい） |
| `-ok コマンド {} \;` | 実行前に確認する |
| `-delete` | 削除する |
| `-print0` | 区切りを NUL にする。`xargs -0` と組み合わせ、**空白を含む名前でも壊れない** |

```console
$ find d1 -name "*.txt"
d1/f.txt
d1/d2/g.txt
$ find d1 -type d
d1
d1/d2
$ find d1 -name "*.txt" -exec wc -c {} \;
2 d1/f.txt
2 d1/d2/g.txt
$ find d1 -name "*.txt" -exec ls -l {} +
-rw-r--r-- 1 root root 2 Dec 10 13:47 d1/d2/g.txt
-rw-r--r-- 1 root root 2 Dec 10 13:47 d1/f.txt
$ find d1 -maxdepth 1
d1
d1/f.txt
d1/d2
$ find . -maxdepth 1 -name "*.txt" -print0 | xargs -0 ls -l
-rw-r--r-- 1 root root 0 Dec 10 13:47 ./sp ace.txt
$ find d1 -type f \( -name "*.txt" -o -name old \) | sort
d1/d2/g.txt
d1/f.txt
d1/old
$ find /usr/bin -perm -4000 -type f | head -3      # SUID が付いたファイル
/usr/bin/chfn
/usr/bin/su
/usr/bin/gpasswd
```

> **引っかけ**：`-name "*.TXT"` は大文字小文字を区別するので `.txt` に当たらない。`-iname` は区別しない。
>
> **引っかけ**：`find . -name *.txt`（クォート無し）は、**カレントに `.txt` があると、シェルが先に展開してしまって**意図と違う結果になる。`-name '*.txt'` とクォートする。
>
> **引っかけ**：`-mtime +2` は「2日より前」ではなく **「3日以上前」**（48時間の端数を切り捨てた日数が 2 より大きい）。`-mtime 2` は «ちょうど2日前（48〜72時間）»。

---

## 11. アーカイブと圧縮：`tar`、`gzip`、`gunzip`、`bzip2`、`xz`

**アーカイブ**（複数のファイルを1つにまとめる）と **圧縮**（サイズを小さくする）は別の操作。`tar` はまとめる側で、圧縮は `-z`（gzip）`-j`（bzip2）`-J`（xz）で一緒に行える。

| `tar` のオプション | 意味 |
| --- | --- |
| `-c` | 作る（create） |
| `-x` | 取り出す（extract） |
| `-t` | 中身を一覧する（list） |
| `-f ファイル` | **アーカイブのファイル名**（**後ろに続けて書く**）。`-` は標準入出力 |
| `-v` | 処理したファイルを表示 |
| `-z` / `-j` / `-J` | gzip / bzip2 / xz で圧縮・展開 |
| `-C ディレクトリ` | そのディレクトリに移ってから処理 |
| `--strip-components=N` | 取り出すとき先頭の N 階層を落とす |

```console
$ tar czf a.tar.gz src
$ tar tzf a.tar.gz
src/
src/link
src/f1.txt
src/d1/
src/d1/d2/
src/d1/d2/f3.txt
$ mkdir x; tar xzf a.tar.gz -C x; ls x
src
$ tar xf a.tar.xz -C x --strip-components=1; ls x
d1  f1.txt  link  src
$ tar czf rel.tgz -C src d1; tar tzf rel.tgz
d1/
d1/d2/
d1/d2/f3.txt
```

最近の GNU `tar` は、**展開時は圧縮形式を自動判別**するので `tar xf` だけで足りる。ただし **作るときは圧縮方式のオプションが要る**。絶対パスを指定して作ると、**作る時点で**先頭の `/` が取り除かれ（`tar: Removing leading '/' from member names`）、アーカイブの中の名前は相対パスになる（安全のため。実機で確認）。

単体の圧縮コマンド。同じ入力（1〜20000 の連番、106 KiB）で比べた。

| コマンド | 展開 | 拡張子 | サイズ（バイト） | 特徴 |
| --- | --- | --- | ---: | --- |
| `gzip` | `gunzip`（`gzip -d`）、`zcat` | `.gz` | 45,012 | 速い。標準的 |
| `bzip2` | `bunzip2`（`bzip2 -d`）、`bzcat` | `.bz2` | 25,147 | gzip より小さいが遅い |
| `xz` | `unxz`（`xz -d`）、`xzcat` | `.xz` | 4,956 | **最も小さい**が遅い |

```console
$ gzip -k big.txt; bzip2 -k big.txt; xz -k big.txt
$ ls -l big.txt* | awk '{print $5, $9}'
108894 big.txt
25147 big.txt.bz2
45012 big.txt.gz
4956 big.txt.xz
```

`-k`（keep）を付けないと、**元のファイルは圧縮後に消える**。`gunzip` も既定では `.gz` を消して元に戻す。

> **引っかけ**：`tar` の `-f` の直後はアーカイブ名。ハイフン付きで `tar -czf a.tar.gz src` は正しいが、`tar -cfz a.tar.gz src` と書くと `-f` に `z` が渡って、**`z` というファイルにアーカイブを書いてしまう**（`a.tar.gz` と `src` は入力のファイル名として扱われ、`a.tar.gz` が無ければエラー。実機で確認）。ハイフン無しの旧式 `tar cfz a.tar.gz src` は、`f` の引数を後ろの語から取るので正常に動く（実機で確認）。
>
> **引っかけ**：`tar` は **アーカイブ（まとめる）、`gzip` は圧縮**。`.tar.gz`（`.tgz`）は「tar でまとめて gzip で圧縮した」という二重の拡張子。`file` コマンドで中身の形式が判別できる（`gzip compressed data`、`bzip2 compressed data`、`XZ compressed data`）。

---

## 12. ハードリンクとシンボリックリンク

| | **ハードリンク** | **シンボリックリンク（ソフトリンク）** |
| --- | --- | --- |
| 作り方 | `ln 元 新` | `ln -s 元 新` |
| 実体 | **同じ iノードを指す別名**。どちらも «本物» | **パス名を書いた小さな別ファイル**（独自のiノードを持つ） |
| `ls -l` | 通常ファイルに見える。**リンク数が増える** | 先頭が `l`、`新 -> 元` と表示 |
| 元を消すと | **もう片方でそのまま使える**（リンク数が減るだけ） | **リンク切れ（dangling）**。参照先が無くなる |
| ディレクトリに作れるか | **不可**（`hard link not allowed for directory`） | 可 |
| ファイルシステムをまたげるか | **不可**（同じファイルシステム内のみ） | 可 |
| 相対パス | － | リンク自身の置き場所からの相対（絶対パスも可） |

実機の出力。

```console
$ echo data > orig.txt; ln orig.txt hard.txt; ln -s orig.txt soft.txt; mkdir d; ln -s d dlink
$ ls -li
127 drwxr-xr-x 2 root root 40 Dec 10 13:47 d
128 lrwxrwxrwx 1 root root  1 Dec 10 13:47 dlink -> d
125 -rw-r--r-- 2 root root  5 Dec 10 13:47 hard.txt
125 -rw-r--r-- 2 root root  5 Dec 10 13:47 orig.txt
126 lrwxrwxrwx 1 root root  8 Dec 10 13:47 soft.txt -> orig.txt
```

`hard.txt` と `orig.txt` は **iノード番号が同じ（125）で、リンク数が2**。`soft.txt` は別のiノード（126）で、サイズ 8 は **«orig.txt» という文字数**。`ls -F` を付けると種類を表す記号が名前の後ろに付く（ディレクトリは `/`、実行ファイルは `*`、シンボリックリンクは `@`）。`ls -lF` ではリンクの先が `->` で示され、リンク先がディレクトリなら `dlink -> d/` のように先の名前に `/` が付く（実機で確認）。

元を消した結果。

```console
$ rm orig.txt
$ cat hard.txt
data
more
$ cat soft.txt
cat: soft.txt: No such file or directory
$ ls -l soft.txt
lrwxrwxrwx 1 root root 8 Dec 10 13:47 soft.txt -> orig.txt
$ ln d d2
ln: d: hard link not allowed for directory
```

ハードリンクは «名前がもう1つ増えた» だけで、**どれが元かの区別が無い**。リンク先を調べるには `readlink`（`-f` で最終的な絶対パス）、同じ実体を探すには `find . -samefile ファイル` か `find . -inum 番号`。

### コピーとの違い

| | コピー（`cp`） | ハードリンク | シンボリックリンク |
| --- | --- | --- | --- |
| iノード | **新しい**（別の実体） | 同じ | 新しい（リンク自身） |
| 中身を書き換えたとき | 元には影響しない | **全員に見える** | 元に書き込む |
| ディスクの消費 | 中身の分だけ増える | ほぼ増えない | ほぼ増えない |

```console
$ cp hard.txt copy.txt; ls -li hard.txt copy.txt
136 -rw-r--r-- 1 root root 10 Dec 10 13:47 copy.txt
125 -rw-r--r-- 1 root root 10 Dec 10 13:47 hard.txt
```

---

## 13. リンクの使いどころ：バージョンや構成の切り替え

アプリを `app-1.0` と `app-2.0` のように別ディレクトリに入れておき、**`current` というシンボリックリンクを張り替える**と、利用側は常に `current` を見るだけで切り替えられる。戻すのもリンクを張り替えるだけ。

```console
$ ln -s app-1.0 current
$ ls -l current
lrwxrwxrwx 1 root root 7 Dec 10 13:47 current -> app-1.0
$ ln -sfn app-2.0 current
$ ls -l current
lrwxrwxrwx 1 root root 7 Dec 10 13:47 current -> app-2.0
```

| オプション | 意味 |
| --- | --- |
| `-s` | シンボリックリンクにする |
| `-f` | すでにあるリンク先を **上書き**する |
| `-n` | リンク先がディレクトリへのシンボリックリンクでも、**その中ではなくリンク自体**を置き換える |

`-n` を付けないと、`current` がディレクトリへのリンクであるとき、`ln -sf app-2.0 current` は `app-1.0/app-2.0` というリンクを **中に作ってしまう**。実際のディストリビューションでも、`/etc/alternatives/`（Debian の `update-alternatives`）がこの仕組みで `vi` や `editor` の実体を切り替えている。

> **引っかけ**：シンボリックリンクの相対パスは **リンクの置き場所を基準**に解決される（実行したときのカレントディレクトリではない）。`ln -s ../x rel.link` のリンクは、`rel.link` のあるディレクトリの1つ上の `x` を指す。

---

## 14. コマンドとファイルを探す：`type`、`which`、`whereis`、`locate`、`updatedb`、`find`

| コマンド | 何を探すか | 特徴 |
| --- | --- | --- |
| `type コマンド` | **シェルが解釈する種類**（エイリアス・組み込み・関数・ファイル） | シェルの組み込みコマンド。`-a` で全候補、`-t` で種類名 |
| `which コマンド` | `PATH` 上の **実行ファイルの場所** | エイリアスや組み込みは出ない（ディストリビューションにより挙動が違う） |
| `whereis コマンド` | 実行ファイル・man ページ・ソースの場所 | `-b` バイナリだけ |
| `locate パターン` | **事前に作ったデータベース**からファイル名で検索 | 速いが、**データベースが古いと結果もずれる** |
| `find` | **その場でディレクトリをたどって**探す | 最新だが遅い。条件が豊富 |

```console
$ type ls cd echo
ls is hashed (/usr/bin/ls)
cd is a shell builtin
echo is a shell builtin
$ type -a echo
echo is a shell builtin
echo is /usr/bin/echo
echo is /bin/echo
$ type -t ls cd         # ここでは alias ll も定義済み
file
builtin
$ which ls bash
/usr/bin/ls
/usr/bin/bash
$ whereis ls
ls: /usr/bin/ls /usr/share/man/man1/ls.1.gz
$ alias ll='ls -l'; type ll
ll is aliased to `ls -l'
```

`ls is hashed` は、**一度探した結果をシェルが覚えている**（ハッシュ表）という意味。

### `locate` と `updatedb`

`locate` のデータベースは **`updatedb`** が作る（通常は毎日 cron か systemd タイマーが実行）。Debian・RHEL 系とも、現在の実装は **plocate**（以前は mlocate）。

```console
$ touch /srv/lab/unique_name_for_lab.txt
$ locate unique_name_for_lab          # updatedb 前は見つからない
$ updatedb
$ locate unique_name_for_lab
/srv/lab/unique_name_for_lab.txt
$ rm /srv/lab/unique_name_for_lab.txt
$ locate unique_name_for_lab          # 消したのにまだ出る
/srv/lab/unique_name_for_lab.txt
$ locate -e unique_name_for_lab       # -e: いま存在するものだけ
$ locate -c passwd                    # -c: 件数
99
$ locate -i UNIQUE                    # -i: 大文字小文字を区別しない
```

**消したファイルも `updatedb` するまで `locate` に出る**。`-e` を付けると実在するものだけになる。

`updatedb` が **どこを索引にするか**は `/etc/updatedb.conf` で決める。

```console
$ cat /etc/updatedb.conf
PRUNE_BIND_MOUNTS="yes"
# PRUNENAMES=".git .bzr .hg .svn"
PRUNEPATHS="/tmp /var/spool /media /var/lib/os-prober /var/lib/ceph /home/.ecryptfs /var/lib/schroot"
PRUNEFS="NFS afs autofs binfmt_misc ... tmpfs ... udev udf usbfs"
```

| 設定項目 | 意味 |
| --- | --- |
| `PRUNEPATHS` | **索引に入れないディレクトリ**（`/tmp` や `/media` など） |
| `PRUNEFS` | 索引に入れないファイルシステムの種類（`nfs` `tmpfs` `proc` など） |
| `PRUNENAMES` | 索引に入れないディレクトリ名（`.git` など） |
| `PRUNE_BIND_MOUNTS` | バインドマウントを除くか |

> **引っかけ**：**`/tmp` は `PRUNEPATHS` に入っているので、`/tmp` に作ったファイルは `updatedb` しても `locate` で見つからない**（実際に最初の実験で見つからなかった）。見つからないときは `find` を使う。
>
> **引っかけ**：`locate` は **ファイル名のパターンで部分一致**する（`locate passwd` は `/etc/passwd` も `passwd.5.gz` も出す）。完全一致で絞るなら `-b '\passwd'` のようにベースネームを `\` 付きで指定する。

mlocate と plocate の関係。**`locate` コマンドは `update-alternatives` の仕組みでどちらかに向く**（Debian では `/usr/bin/locate -> /etc/alternatives/locate -> /usr/bin/plocate`）。`plocate` は `mlocate` と引数の互換性が高く、データベースの形式が別で、大幅に速い。

---

## 15. FHS（ファイルシステム階層標準）の主要ディレクトリ

FHS は、**どのファイルをどこに置くか**の取り決め。`/` の直下は次のとおり。

| ディレクトリ | 役割 |
| --- | --- |
| `/bin` `/sbin` `/lib` `/lib64` | 基本コマンドとライブラリ。**現在の主要ディストリビューションでは `/usr/bin` などへのシンボリックリンク**（`/bin -> usr/bin`） |
| `/boot` | カーネルと initramfs、ブートローダーの設定 |
| `/dev` | デバイスファイル |
| `/etc` | **システムの設定ファイル**（テキスト） |
| `/home` | 一般ユーザーのホームディレクトリ |
| `/root` | root のホーム |
| `/media` | **リムーバブルメディア（USB・光学）の自動マウント先** |
| `/mnt` | 管理者が一時的にマウントする場所 |
| `/opt` | 追加の大きなアプリケーションパッケージ |
| `/proc` | プロセスとカーネルの情報（仮想） |
| `/sys` | デバイスとドライバの情報（sysfs、仮想） |
| `/run` | 実行時の一時データ（PID ファイル、ソケット）。再起動で消える |
| `/srv` | **サイトが提供するデータ**（Web・FTP など） |
| `/tmp` | 一時ファイル（再起動やクリーンアップで消えることがある） |
| `/usr` | **共有の読み取り専用データ**（コマンド・ライブラリ・ドキュメント）。`/usr/bin` `/usr/sbin` `/usr/lib` `/usr/share` `/usr/local` |
| `/usr/local` | **管理者が手でインストールしたもの**（パッケージ管理の外） |
| `/var` | **変化するデータ**。`/var/log`（ログ）、`/var/spool`（待ち行列）、`/var/lib`（状態）、`/var/cache`、`/var/tmp`（再起動後も残る一時ファイル） |

実機の `/`。

```console
$ ls -l / | awk '{print $1, $9, $10, $11}'
lrwxrwxrwx bin -> usr/bin
drwxr-xr-x boot
...
lrwxrwxrwx lib -> usr/lib
lrwxrwxrwx lib64 -> usr/lib64
...
lrwxrwxrwx sbin -> usr/sbin
```

> **引っかけ**：`/tmp` と `/var/tmp` の違いは **再起動後に残るか**（`/var/tmp` は残す）。`/run` は再起動で消える。
>
> **引っかけ**：`/media` は **自動マウントされるリムーバブル**、`/mnt` は **管理者が手で一時的にマウントする場所**。1.06.3 の「リムーバブルメディアを一般ユーザーがマウントできるように設定」は `/media` 側の話。
>
> **引っかけ（実務）**：`/bin` が `/usr/bin` へのシンボリックリンクの環境では、**`dpkg -S /bin/ls` のような旧パスでの問い合わせが当たらない**（`dpkg-query: no path found matching pattern /bin/ls`）。`/usr/bin/ls` で問い合わせる。

### Debian 系と RPM 系の違い（この章の範囲）

| 項目 | Debian 系 | RPM 系 |
| --- | --- | --- |
| `locate` | plocate（`apt install plocate`。`mlocate` から移行済み） | plocate（`dnf install plocate`）。AlmaLinux 10 のコンテナイメージには入っていなかった |
| 新規ユーザーの `umask` | `USERGROUPS_ENAB yes` で、ユーザー私用グループを持つ一般ユーザーは `002`（実機で確認） | `/etc/login.defs` の `UMASK 022`（AlmaLinux 10 で確認）。設定により変わる |
| `/bin` `/sbin` `/lib` | `/usr` へのリンク（Debian 13） | 同様（AlmaLinux 10） |

---

## 16. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| ファイルを消せない（権限は足りているのに） | **親ディレクトリの `w` `x`**、スティッキービット |
| 共有ディレクトリで新規ファイルのグループを揃えたい | ディレクトリに **SGID**（`chmod g+s`） |
| 他人のファイルを消されたくない共有ディレクトリ | **スティッキービット**（`chmod +t`、`1777`） |
| `ls -l` に `S` や `T` | 実行権が無いのにビットだけ立っている |
| 新規ファイルを自分専用にしたい | `umask 077` |
| ディレクトリだけに `x` を付けたい | `chmod -R u+rwX` |
| 元のファイルを消しても残したい | **ハードリンク**かコピー |
| バージョンを切り替える | `ln -sfn 新 current`（シンボリックリンク） |
| ディレクトリやパーティションをまたいで参照 | **シンボリックリンク** |
| ファイルが `locate` で見つからない | `updatedb` が古い、`/tmp` など `PRUNEPATHS` に入っている → `find` |
| 空白を含む名前を一括処理 | `find ... -print0 \| xargs -0` |
| `cp` でディレクトリがコピーされない | `-r`（属性も保つなら `-a`） |

---

## 〔補足〕LPIC-1（101-500）のみで問われる点（カードにしない）

- **`cpio`**（アーカイブ作成・展開）。LinuC の 1.03.2 は `tar` だけを挙げる。
- **`bunzip2` `unxz`** の名前そのもの（LinuC は `gunzip` の名前だけを挙げる）。
- **`md5sum` `sha256sum`**（LPIC は 103.2 のテキスト処理に含める。LinuC では 1.09.4 のファイル転送後の整合性確認）。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| `ls -l` の先頭文字（`-` `d` `l` `c` `b` `s` `p`）と権限の読み方 | `ls(1)`（info coreutils の ls、`-l`）。実出力（Debian 13） |
| ディレクトリの `r` は一覧、`x` は通過。`r` のみでは属性も取れない | 実出力（`chmod 711` / `744` の `dp`、ユーザー `alice` での `ls` `ls -l` `cat`）。`chmod(1)` |
| root は権限 `000` のファイルを読める | 実出力（`cat mine` が root で成功） |
| 8進数のビット（r=4 w=2 x=1）、記号の `X` はディレクトリにだけ `x` を付ける | `chmod(1)`、実出力 |
| ディレクトリでは数値指定でも SUID/SGID は保たれる。消すには `00755` や `g-s` | `chmod(1)`（`For directories chmod preserves set-user-ID and set-group-ID bits unless you explicitly specify otherwise ... requires an additional leading zero`）。実出力（`2770` → `1770` で `drwxrwsr-T`） |
| SUID は実行時の権限が所有者、SGID ディレクトリで新規ファイルがグループを継承、スティッキーで削除制限 | `chmod(1)`、実出力（`shared`、`tdir`） |
| 大文字 `S` `T` は実行ビットが無い状態 | `ls(1)`、実出力（`-rwSr--r--`） |
| `umask` は新規ファイルの権限からビットを除く。Debian の一般ユーザーは `0002`（`USERGROUPS_ENAB yes`）、root は `0022` | `umask` は bash の組み込み（`bash(1)`）、`/etc/login.defs`（Debian 13）の実出力 |
| AlmaLinux 10 の `UMASK 022`（`/etc/login.defs`） | AlmaLinux 10 コンテナで読み取り |
| `chown` は root のみ、`chgrp` は所有者かつメンバー | `chown(1)`、`chgrp(1)` |
| `stat` の出力項目（Inode、Links、Access/Modify/Change/Birth） | `stat(1)`、実出力 |
| `cp -a` は `-dR --preserve=all`。`-l` はハードリンク、`-p` は属性だけ（再帰しない） | `cp(1)`、実出力（`cp -p src dstfail` も `-r not specified; omitting directory 'src'`） |
| `rm` `rmdir` `mkdir -p` の挙動 | 実出力（Debian 13、coreutils） |
| bash 5.2 で `echo .*` が `.` `..` を含まない | 実出力（`echo .*` が `.hidden` のみ）。`bash(1)` の `globskipdots` |
| `find` の `-delete` は条件の後ろ。`-exec {} \;` と `{} +` の違い、`-print0` と `xargs -0` | `find(1)`、実出力 |
| `tar -cfz` は `z` というファイルに書く（`-f` の引数が同じ語の `z`）。ハイフン無しの `tar cfz a.tar.gz src` は動く。絶対パスの先頭 `/` は作成時に外れる | 実出力（Debian 13、tar 1.35）。初稿は「展開時に外れる」「`tar cfz` は誤り」と書いていたのを直した |
| `tar` のオプション、圧縮サイズの比較（gzip 45,012・bzip2 25,147・xz 4,956） | `tar(1)`、`gzip(1)`、`bzip2(1)`、`xz(1)`、実出力 |
| **再確認 2026-12-11**：既定の圧縮レベルで、gzip < bzip2 < xz の順に圧縮率が高く、時間もかかる（約 28 MB の文書の連結：gzip 22,608,945 バイト・0.72 秒、bzip2 21,730,088 バイト・2.44 秒、xz 18,187,860 バイト・8.10 秒。AlmaLinux 10 の `seq 1 200000` では 428,478／255,637／47,560 バイト） | 実出力（Debian 13 と AlmaLinux 10、`date +%s.%N` で測定。1 回ずつの計測で、傾向を見るもの） |
| ハードリンクはディレクトリに作れない、iノードが同じでリンク数が増える、元を消しても残る | 実出力（`ln: d: hard link not allowed for directory`、`ls -li`）。`ln(1)` |
| `ln -sfn` でディレクトリへのシンボリックリンクを張り替える | `ln(1)`（`-n`, `--no-dereference`）、実出力 |
| `type` はシェルの組み込み、`which` は PATH 上、`whereis` は man も出す | `bash(1)`（`type`）、`which(1)`、`whereis(1)`、実出力 |
| `updatedb` で `locate` の索引が更新される。削除後も残る。`-e` で実在のみ。`/tmp` は PRUNEPATHS に入っていて索引されない | `plocate(1)`、`updatedb.conf(5)`（`if /tmp is in PRUNEPATHS, locate(1) will not show any files stored in /tmp`）、実出力（Debian 13、plocate） |
| `locate` は plocate に切り替わる（alternatives） | `ls -l /usr/bin/locate /etc/alternatives/locate` の実出力 |
| FHS の各ディレクトリの役割（`/srv` はサイトのデータ、`/opt` は追加パッケージ、`/media` など） | `hier(7)` |
| `/bin` `/sbin` `/lib` が `/usr` へのシンボリックリンク | `ls -l /` の実出力（Debian 13、AlmaLinux 10） |
| `dpkg -S /bin/ls` が当たらない | 実出力（`dpkg-query: no path found matching pattern /bin/ls`）。`dpkg-query(1)` |
| 〔再確認 2026-12-11〕`find -mtime` の 0・1・2・+1・+2、`tar cfz` と `tar -cfz`、絶対パスの先頭 `/`、`tar xf` の自動判別（xz・bzip2）、`cp -a` はリンクをリンクのまま、`chmod` の `1770` と `00755`、`umask 027`、`ln -sf` と `-sfn`、`find -size +100k` `-perm -4000`、`chown` の権限、`chgrp` は所有者かつ所属グループだけ、スティッキー、SGID ディレクトリ、読み取り専用ファイルの削除は親ディレクトリの権限、root は `000` を読める | Debian 13 の使い捨てコンテナでの実行（ユーザー alice・bob を作って実行）。誤りは「`tar` の先頭 `/` は展開時に外れる」（作成時）と「`tar cfz` は誤り」（ハイフン無しなら動く）の2件 |
