---
title: 1.08 シェルとスクリプト（起動ファイル・alias・PATH・Bash スクリプトの書き方）
order: 8
field: 1.08 シェルとスクリプト
desc: ログインシェルと非ログインシェルの起動ファイル・source と . ・コマンドリスト（; && ||）・alias・PATH・シェルスクリプト（shebang・実行権・引数 $# $* $@ $0 shift・終了ステータス・if case for while trap・関数）・bash -v -x
---

# 1.08 シェルとスクリプト

102試験の主題1.08（重要度の小計 **9**）。項目は 1.08.1「シェル環境のカスタマイズ」（重要度4）と 1.08.2「シェルスクリプト」（5）。
101試験の 1.04（コマンドラインの基本・変数・パイプ）が土台なので、`export`・クォート・終了コードの意味はそちらで押さえてから読む。
ここで問われるのは、**どの起動ファイルがいつ読まれるか**、**`$*` と `$@` の違い**、**スクリプトが動かないときの原因の切り分け**の3つに集中する。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.08.1 | ログイン時・新しいシェル生成時の環境変数設定（`/etc/profile` `/etc/bashrc` `/etc/bash.bashrc` `~/.bash_profile` `~/.bash_login` `~/.profile` `~/.bashrc` `~/.bash_logout`） | 1・2 |
| 1.08.1 | `.` `source`、リスト（`;` `&&` `\|\|`） | 3・4 |
| 1.08.1 | コマンドのエイリアス（`alias`） | 5 |
| 1.08.1 | コマンドサーチパス（`PATH`） | 6 |
| 1.08.2 | Bash の関数（`function`） | 12 |
| 1.08.2 | 先頭行（`#!`）とインタプリタ、指定するシェルによる構文の互換性 | 7・8 |
| 1.08.2 | スクリプトの位置・所有権・実行権（`chown` `chmod`） | 7・14 |
| 1.08.2 | 処理の分岐と繰り返し（`if` `case` `for` `while` `trap`） | 10・11・13 |
| 1.08.2 | 戻り値と終了（`$?` `exit`） | 9 |
| 1.08.2 | 引数の処理（`$#` `$*` `$@` `$0` `$1..$n` `shift`） | 8 |
| 1.08.2 | 利用者に依存しないスクリプト（`PATH`） | 6・14 |
| 1.08.2 | デバッグ（`bash -v` `bash -x`） | 15 |

---

## 1. 起動ファイルを読むのは «どの種類のシェルか» で決まる

シェルは起動の仕方で2つの性質を持つ。

| 性質 | 意味 | 例 |
| --- | --- | --- |
| **ログインシェル** | ログインの結果として最初に起動したシェル | コンソール・`ssh` で入ったとき、`su -`、`bash -l` |
| **対話型シェル** | 端末に向かって人が打つシェル | ログイン後に `bash` と打って入った子シェル、端末エミュレータで開いたシェル |

組み合わせで読まれるファイルが変わる。Bash（`bash(1)` の INVOCATION）の規則は次のとおり。

| 起動の種類 | 読まれるファイル |
| --- | --- |
| **ログインシェル** | `/etc/profile` → 次の **最初に見つかった1つだけ**：`~/.bash_profile`、`~/.bash_login`、`~/.profile` |
| **対話型の非ログインシェル** | `/etc/bash.bashrc`（Debian 系）または `/etc/bashrc`（RPM 系）、そして `~/.bashrc` |
| **非対話型（スクリプトの実行）** | **何も読まない**。ただし環境変数 `BASH_ENV` があれば、その指すファイルだけを読む |
| ログインシェルの終了時 | `~/.bash_logout` |

実機で確かめた（Debian 13 の Bash 5.2。各起動ファイルに「自分が読まれた」と表示する1行を入れた）。

```console
== bash -l（4つのファイルがすべてある）
  [/etc/profile]
  [~/.bash_profile]
== ~/.bash_profile を消して bash -l
  [/etc/profile]
  [~/.bash_login]
== ~/.bash_login も消して bash -l
  [/etc/profile]
  [~/.profile]
== bash -i（対話型の非ログイン）
  [/etc/bash.bashrc]
  [~/.bashrc]
== bash -c "..."（スクリプトと同じ非対話型）
（何も表示されない）
== BASH_ENV=/tmp/benv を付けて bash -c "..."
  [BASH_ENV file]
```

> **引っかけ**：ログインシェルは `~/.bash_profile` → `~/.bash_login` → `~/.profile` の **全部を読むのではない**。**最初に見つかった1つ**で止まる。`~/.bash_profile` を作ると `~/.profile` は **読まれなくなる**（Debian の `~/.profile` の冒頭にも「`~/.bash_profile` か `~/.bash_login` があれば bash はこのファイルを読まない」と書いてある）。

> **引っかけ**：ログインシェルは `~/.bashrc` を **自分では読まない**。読ませたいなら `~/.bash_profile`（または `~/.profile`）の中で `~/.bashrc` を `.` で読み込む。多くの配布物の既定のファイルはこの書き方になっている（次節）。

### Debian 系と RPM 系の既定の配線

| | Debian 系 | RPM 系（AlmaLinux 10 で確認） |
| --- | --- | --- |
| システム全体の対話型設定 | `/etc/bash.bashrc` | `/etc/bashrc` |
| `/etc/profile` から読まれるか | 対話型のときだけ `/etc/bash.bashrc` を読む | 同様に `/etc/bashrc` を読む。さらに `/etc/profile.d/*.sh` |
| 新規ユーザーの雛形（`/etc/skel`） | `.bash_logout` `.bashrc` `.profile` | `.bash_logout` `.bash_profile` `.bashrc` |
| 雛形の中身 | `.profile` が `~/.bashrc` を読み込み、`~/bin` と `~/.local/bin` があれば `PATH` に足す | `.bash_profile` が `~/.bashrc` を読み込み、`.bashrc` が `/etc/bashrc` を読み込む |
| `/bin/sh` の実体 | **dash** | **bash**（`/bin/sh -> bash`） |

> **引っかけ**：Debian 系には既定で `~/.profile` があり、RPM 系には既定で `~/.bash_profile` がある。**ファイル名が違うだけで、役割は同じ**（ログイン時に1回読むファイルから `~/.bashrc` を呼ぶ）。

`/etc/profile.d/*.sh` は、`/etc/profile` を直接書き換えずに全員向けの設定を足すための置き場所で、`/etc/profile` から読み込まれる（RPM 系のコメントにも「`/etc/profile.d/` に `custom.sh` を作れ」とある）。

### どこに何を書くか

| 設定したいもの | 書く場所 | 理由 |
| --- | --- | --- |
| 環境変数（`PATH` `LANG` `EDITOR`） | ログインシェルが読む `~/.profile` / `~/.bash_profile` | 一度だけ設定すれば、子プロセスすべてに `export` で引き継がれる |
| alias・関数・プロンプト（`PS1`） | `~/.bashrc` | 対話型シェルを開くたびに必要。環境変数ではなくシェルのものなので子プロセスに渡らない |
| 全員に効かせたい設定 | `/etc/profile`（または `/etc/profile.d/`）、`/etc/bash.bashrc` | 管理者が書く |
| ログアウト時の後始末（画面消去など） | `~/.bash_logout` | ログインシェルの終了時に読まれる |

ssh で **コマンドを指定して実行**した場合（`ssh host command`）は、シェルは非ログイン・非対話だが、`bash(1)` に「rshd や sshd から実行されたと判断した場合は `/etc/bash.bashrc` と `~/.bashrc` を読む」と書かれている。Debian の `~/.bashrc` の先頭に「対話型でなければ何もせず抜ける」（`case $- in *i*) ;; *) return;; esac`）という処理があるのは、このとき余計な出力が出て ssh やファイル転送が壊れるのを防ぐため。

---

## 2. 設定を直したら «読み直す»：`.` と `source`

起動ファイルを書き換えても、**今開いているシェルには反映されない**。次のどちらかで読み直す。

```bash
source ~/.bashrc
. ~/.bashrc          # 同じ意味
```

`.` と `source` は **同じ動作**で、**今のシェルの中でファイルを実行**する。`bash ファイル`（や `./ファイル`）は子プロセスで実行するので、**中で設定した変数は呼び出し元に残らない**。

```console
$ cat setv.sh
V=from_script
echo "in script: V=$V"
$ bash setv.sh; echo "after bash: V=[$V]"
in script: V=from_script
after bash: V=[]
$ . ./setv.sh; echo "after . : V=[$V]"
in script: V=from_script
after . : V=[from_script]
```

| 書き方 | 実行する場所 | 変数・`cd` の結果が残るか | 実行権 | POSIX sh（dash）で使えるか |
| --- | --- | --- | --- | --- |
| `. ファイル` | 今のシェル | **残る** | 不要（読めればよい） | 使える |
| `source ファイル` | 今のシェル | **残る** | 不要 | **使えない**（Bash の拡張） |
| `bash ファイル` / `./ファイル` | 子プロセス | 残らない | `./ファイル` は必要 | － |

---

## 3. コマンドリスト：`;`、`&&`、`||`

| 書き方 | 意味 |
| --- | --- |
| `A ; B` | A が成功しても失敗しても、続けて B を実行 |
| `A && B` | **A が成功（終了コード0）したときだけ** B を実行 |
| `A \|\| B` | **A が失敗（0以外）したときだけ** B を実行 |
| `A && B \|\| C` | A が成功なら B、**A が失敗したか B が失敗したら C**（if-then-else ではない） |

```console
$ true && echo "yes" || echo "no"
yes
$ false && echo "yes" || echo "no"
no
$ true && false || echo "ここで C が実行される"
ここで C が実行される
```

最後の行が引っかけの正体。`A && B || C` は **B が失敗したときも C が動く**。条件分岐は `if` を使う。

典型的な使い方は、`mkdir -p /tmp/work && cd /tmp/work`（作れたときだけ移動）と、`cd /nonexistent || exit 1`（移動できなかったら終了）。

---

## 4. `alias`

`alias` は **コマンド名の置き換え**。引数なしで一覧、`名前=値` で定義、`unalias` で削除する。

```console
$ alias ll='ls -l'
$ type ll
ll is aliased to `ls -l'
$ alias ll
alias ll='ls -l'
$ unalias ll
$ type ll
bash: type: ll: not found
```

| 点 | 内容 |
| --- | --- |
| 有効範囲 | **そのシェルだけ**。子プロセスには渡らない。永続化は `~/.bashrc` に書く |
| **スクリプトの中** | 非対話型のシェルでは **展開されない**（実機：スクリプト内の `alias hi='echo hello'` の次の `hi` は `hi: command not found`）。`shopt -s expand_aliases` で有効になる |
| 一時的に無効 | `\ls`（バックスラッシュ）、`command ls`、`'ls'`（クォート）は alias を通さない |
| 値の引用 | 空白を含む値は `'...'` で囲む |
| 引数を途中に入れたい | alias では書けない。**関数**にする（節12） |

> **引っかけ**：スクリプトで `ll` のような alias を使うと動かない。スクリプトでは alias ではなく本来のコマンド（`ls -l`）か関数を使う。

---

## 5. `PATH`：コマンドを探す順番

`PATH` は **コマンドを探すディレクトリを `:` で並べたもの**で、**左から順に探して最初に見つかったもの**を実行する（101試験 1.04 の復習）。ここでは「設定の仕方」と「スクリプトでの扱い」を押さえる。

```console
$ echo "$PATH"
/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
$ type -a ls
ls is /usr/bin/ls
ls is /bin/ls
```

自分用のコマンドを `~/bin` に置いて使う。**足す位置**で意味が変わる。

| 書き方 | 意味 |
| --- | --- |
| `PATH="$HOME/bin:$PATH"` | `~/bin` を **先頭**に足す。**同名の標準コマンドより優先される** |
| `PATH="$PATH:$HOME/bin"` | **末尾**に足す。標準コマンドがあればそちらが優先 |
| `export PATH` | 子プロセスに渡す。すでに環境変数なら再度の `export` は要らない |
| `PATH=$PATH:.` | カレントディレクトリを足す。**危険**（他人が置いた同名のコマンドを知らずに実行しうる）なので勧められない |

```console
$ mytool                         # ~/bin/mytool は PATH に無い
mytool: command not found
$ PATH="$HOME/bin:$PATH" mytool  # PATH に足すと見つかる
mytool
$ bash -c 'mytool'               # 足していない子シェルでは見つからない
bash: line 1: mytool: command not found
```

最後の行に注意。**`PATH` の変更は、`export` された環境変数としてのみ子に渡る**。ログインシェルの起動ファイル（`~/.profile` など）に書けば、以後のすべてのシェルが引き継ぐ。

`hash` は「一度見つけたコマンドの場所」を覚えている（`hash -r` で消去）。`PATH` を直したのに古い場所が使われるときは `hash -r`。

---

## 6. シェルスクリプトの基本

### 1行目の `#!`（シバン）

スクリプトの **1行目が `#!` で始まる**と、カーネルが **その後ろに書かれたプログラムでスクリプトを実行**する（`execve(2)` の Interpreter scripts）。

| 書き方 | 意味 |
| --- | --- |
| `#!/bin/bash` | Bash で実行 |
| `#!/bin/sh` | POSIX sh で実行（Debian 系は dash、RPM 系は bash） |
| `#!/usr/bin/env bash` | `PATH` から `bash` を探して実行（`bash` の場所が違う環境向け） |

シバンが無いスクリプトは、**呼び出したシェルが解釈**する（実機：シバン無しの実行権付きファイルを `./sb4.sh` で実行すると動いたが、**どのシェルで動くかが呼び出し側次第**になる）。

### 指定するシェルで構文が変わる

`sh` と `bash` は同じではない。Debian 系では `/bin/sh` は **dash** で、Bash 独自の機能（`[[ ]]`、`source`、配列、`function` キーワード、`(( ))`）が使えない。

```console
$ cat sb2.sh
#!/bin/sh
echo "[[ ok ]]"; if [[ a == a ]]; then echo bash-ism; fi
$ ./sb2.sh
[[ ok ]]
./sb2.sh: 2: [[: not found
$ dash -c '[[ a == a ]]'; echo "dash rc=$?"
dash: 1: [[: not found
dash rc=127
```

| 機能 | `bash` | `sh`（dash） |
| --- | --- | --- |
| `[ ]` / `test` | ○ | ○ |
| `[[ ]]` | ○ | **×**（`[[: not found`） |
| `source` | ○ | ×（`.` を使う） |
| `(( ))`、`$(( ))` | ○ | `$(( ))` は ○ |
| 配列、`function f { }` | ○ | × |
| `echo -e` の挙動 | 解釈する | 実装により異なる |

> **引っかけ**：「AlmaLinux では動くのに Debian では動かない」は起きうる。RPM 系の `/bin/sh` は bash なので `[[ ]]` を `#!/bin/sh` のスクリプトに書いても通ってしまい、Debian 系に持っていって初めて壊れる。**Bash の機能を使うなら `#!/bin/bash`**。

### 置き場所・所有者・実行権

スクリプトを他の利用者にも使わせるときは、**置き場所・所有者・権限**を決める。

| 目的 | 置き場所の例 | 権限の例 |
| --- | --- | --- |
| 自分だけ | `~/bin` | `chmod 700 ファイル` |
| 全員が使う | `/usr/local/bin`（管理者が置く自作コマンド） | `chown root:root`、`chmod 755` |
| 特定のグループだけ | 同上 | `chgrp グループ`、`chmod 750` |

```console
$ chmod +x sb.sh
$ ls -l sb.sh
-rwxrwxr-x 1 user user 39 Dec 10 17:05 sb.sh
$ chmod -x setv.sh; ./setv.sh; echo "rc=$?"
bash: ./setv.sh: Permission denied
rc=126
$ bash setv.sh                    # 実行権が無くても、読めれば bash に渡して実行できる
in script: V=from_script
```

> **引っかけ**：実行権が無いと `./スクリプト` は `Permission denied`（終了コード **126**）。同じファイルを `bash スクリプト` で実行すれば動く（読む権限は要る）。
> **引っかけ**：Linux は **スクリプトの SUID/SGID ビットを無視する**（`execve(2)`：「Linux はスクリプトの set-user-ID と set-group-ID ビットを無視する」）。スクリプトに `chmod u+s` しても root の権限では動かない。権限が要るなら `sudo`（1.12）を使う。

---

## 7. 引数：`$0`、`$1..$n`、`$#`、`$*`、`$@`、`shift`

| 変数 | 内容 |
| --- | --- |
| `$0` | スクリプト自身の名前（呼び出した形のまま） |
| `$1` `$2` … | 第1引数、第2引数 …（10番目以降は `${10}`） |
| `$#` | 引数の個数 |
| `$*` `$@` | 全引数（引用符の有無で違いが出る。次の表） |
| `$?` | 直前のコマンドの終了ステータス |

```console
$ bash pos.sh one "two words" three four
$0=pos.sh $#=4 $1=one $2=two words
```

`"two words"` は **1個の引数**なので `$#` は 4。

`$*` と `$@` は、**ダブルクォートで囲むかどうか**で変わる（`bash(1)`：`$*` は囲むと「各引数を `IFS` の先頭文字で区切った1語」になる。実機で `for` で1語ずつ表示した）。

| 書き方 | 引数 `one` `two words` `three` `four` を `for` で回したとき |
| --- | --- |
| `$*`（囲まない） | `<one><two><words><three><four>`（空白で **再分割**される） |
| `$@`（囲まない） | `<one><two><words><three><four>`（同上） |
| `"$*"` | `<one two words three four>`（**全部で1語**） |
| `"$@"` | `<one><two words><three><four>`（**引数ごとに1語。元の区切りを保つ**） |

```console
$ cat ifs.sh
IFS=,
echo "$*"
echo "$@"
$ bash ifs.sh a b c
a,b,c
a b c
```

`"$*"` は **`IFS` の先頭文字**（ここでは `,`）で連結され、`"$@"` は空白で並ぶ。

> **引っかけ**：スクリプトが受け取った引数をそのまま別のコマンドに渡すなら、**`"$@"`**。`$*` や `$@` を囲まないと、空白を含むファイル名が割れる。

`shift` は引数を **左へ詰める**。`shift` で `$1` が消え、`$2` が `$1` になり、`$#` が1減る。`shift n` は n 個。

```console
$ bash pos.sh one "two words" three four     # 続き
after shift: $#=3 $1=two words
after shift 2: $#=1 $1=[four]
```

`while [ $# -gt 0 ]; do ...; shift; done` は、引数を1つずつ処理する定番の型。`shift n` の n が `$#` より大きいと **メッセージは出ず、引数は変わらず、終了ステータスは 1**（`$#` が 0 の `shift` も同じ。`bash(1)`：「n が `$#` より大きいか負なら戻り値は 0 より大きい」。実機で確認）。`set -e` や `|| exit` で終了ステータスを見ているスクリプトでは、ここで止まりうる。

---

## 8. 終了ステータス：`$?` と `exit`

コマンドは終了時に **0〜255 の数**を返し、**0 が成功、0以外が失敗**。直前の終了ステータスは `$?` で見る。スクリプト自身の終了ステータスは **`exit 数` で指定**し、省略したときは **最後に実行したコマンドの値**になる。

```console
$ cat ex.sh
#!/bin/bash
grep -q "$1" /etc/passwd
rc=$?
echo "grep rc=$rc"
exit $rc
$ bash ex.sh root; echo "script rc=$?"
grep rc=0
script rc=0
$ bash ex.sh zzzz; echo "script rc=$?"
grep rc=1
script rc=1
$ bash -c 'exit 300'; echo "status: $?"
status: 44
```

| 値 | 意味（慣例） |
| --- | --- |
| 0 | 成功 |
| 1 | 一般的なエラー（`grep` では「一致なし」） |
| 2 | 使い方の誤り（`grep` ではエラー） |
| 126 | 実行できない（実行権なし） |
| 127 | コマンドが見つからない |
| 128+n | シグナル n で終了（`130` = Ctrl+C = SIGINT） |

終了ステータスは **0〜255 に切り詰められる**（実機：`exit 300` は 300 mod 256 = **44**）。

`$?` は **次のコマンドを実行すると上書きされる**。使うなら、すぐ `rc=$?` のように別の変数へ移す。

---

## 9. 条件を調べる：`test`、`[ ]`、`[[ ]]`

`if` が見るのは **コマンドの終了ステータス**で、`[ ... ]` もコマンド（`test` の別名）。

| 書き方 | 正体 | sh で使えるか |
| --- | --- | --- |
| `test 式` | コマンド | ○ |
| `[ 式 ]` | `test` と同じコマンド。**`[` の後と `]` の前に空白が必須** | ○ |
| `[[ 式 ]]` | **Bash のキーワード**。パターン `==`、正規表現 `=~`、`&&` `\|\|`、引用符なしの変数が安全 | **×** |

主な式：

| 分類 | 式 | 真になる条件 |
| --- | --- | --- |
| ファイル | `-e f` | 存在する |
| | `-f f` / `-d f` | 通常ファイル／ディレクトリ |
| | `-r f` `-w f` `-x f` | 読める／書ける／実行できる |
| | `-s f` | **サイズが 0 でない** |
| | `f1 -nt f2` / `-ot` | f1 が新しい／古い |
| 文字列 | `-z s` / `-n s` | 空／空でない |
| | `s1 = s2` / `!=` | 等しい／等しくない（`==` は Bash） |
| 数値 | `-eq` `-ne` `-lt` `-le` `-gt` `-ge` | 等しい・異なる・未満・以下・超・以上 |
| 論理 | `!` `-a` `-o`（`[ ]`）、`&&` `\|\|`（`[[ ]]`） | 否定・かつ・または |

```console
$ [ "10" \> "9" ] && echo "文字列で 10 > 9" || echo "文字列では 10 < 9"
文字列では 10 < 9
$ [ 10 -gt 9 ] && echo "数値で 10 > 9"
数値で 10 > 9
$ unset e; [ $e = a ]; echo "rc=$?"
bash: [: =: unary operator expected
rc=2
$ [ "$e" = a ]; echo "rc=$? (引用符あり)"
rc=1 (引用符あり)
$ [[ $e = a ]]; echo "rc=$? ([[ は引用符なしでも安全)"
rc=1 ([[ は引用符なしでも安全)
$ [[ abc == a* ]] && echo "[[ ではパターン一致"
[[ ではパターン一致
```

> **引っかけ**：**数値は `-eq` `-gt` など、文字列は `=` `!=`**。`[ 10 \> 9 ]` のような文字列比較は辞書順で、**`10` は `9` より小さい**。
> **引っかけ**：`[ $var = a ]` の `$var` が空だと式が崩れてエラー（終了コード **2**）。`[ "$var" = a ]` と **ダブルクォートで囲む**。`[[ ]]` なら囲まなくてよい。
> **引っかけ**：`[ ]` では `<` `>` は **リダイレクトと解釈される**ので `\<` `\>` と書く。`[[ ]]` なら不要。

`if` はコマンドの結果そのものを見るので、`[ ]` を使わなくてもよい。

```console
$ if grep -q root /etc/passwd; then echo "root found"; fi
root found
$ if ! grep -q zzzz /etc/passwd; then echo "zzzz absent"; fi
zzzz absent
```

---

## 10. 分岐：`if`、`case`

```bash
#!/bin/bash
if [ $# -eq 0 ]; then
  echo "usage: $0 FILE" >&2      # 使い方は標準エラー出力へ
  exit 2
fi
if [ -d "$1" ]; then echo "$1: directory"
elif [ -f "$1" ]; then echo "$1: file"
else echo "$1: not found"; exit 1
fi
```

```console
$ ./if.sh; echo "rc=$?"
usage: ./if.sh FILE
rc=2
$ ./if.sh /tmp
/tmp: directory
$ ./if.sh /nope; echo "rc=$?"
/nope: not found
rc=1
```

`if 条件; then ...; elif 条件; then ...; else ...; fi` と、**閉じは `fi`**（`if` を逆さにしたもの）。

`case` は **1つの値を複数のパターンと照合**する。パターンは **ファイル名展開と同じ記法**（`*` `?` `[0-9]` と `|` で「または」）。**各節は `;;` で終える**。

```bash
case "$1" in
  start|begin) echo "starting" ;;
  stop)        echo "stopping" ;;
  [0-9]*)      echo "number-ish" ;;
  *)           echo "usage: $0 {start|stop}" ;;
esac
```

```console
$ for a in start begin stop 42 x ""; do bash case.sh "$a"; done
starting
starting
stopping
number-ish
usage: case.sh {start|stop}
usage: case.sh {start|stop}
```

`*)` は **「どれにも合わなかった場合」**で、**最後に書く**（上から順に照合し、最初に合った節で終わる）。閉じは `esac`（`case` の逆さ）。空文字列は `*)` に入る。

---

## 11. 繰り返し：`for`、`while`、`until`

```console
$ for i in 1 2 3; do printf '%s ' $i; done; echo
1 2 3
$ for ((i=0;i!=3;i++)); do printf 'c%s ' $i; done; echo     # C 風は Bash のみ
c0 c1 c2
$ n=0; while [ $n -lt 3 ]; do n=$((n+1)); printf 'w%s ' $n; done; echo
w1 w2 w3
$ n=3; until [ $n -eq 0 ]; do printf 'u%s ' $n; n=$((n-1)); done; echo
u3 u2 u1
$ for i in 1 2 3 4 5; do [ $i -eq 2 ] && continue; [ $i -eq 4 ] && break; printf 'b%s ' $i; done; echo
b1 b3
```

| 構文 | 動き |
| --- | --- |
| `for 変数 in 語...; do ...; done` | 語を1つずつ変数に入れて繰り返す。語はファイル名展開（`*.sh`）やコマンド置換（`$(seq 1 3)`）の結果でもよい |
| `while 条件; do ...; done` | 条件が **真（0）の間**繰り返す |
| `until 条件; do ...; done` | 条件が **偽になるまで**繰り返す（`while` の逆） |
| `break` / `continue` | ループを抜ける／次の周回へ |
| `$(( 式 ))` | 整数の算術展開（`$((7/2))` は `3`、`$((7%3))` は `1`、`$((2**10))` は `1024`） |

ファイルを1行ずつ読む定番の形：

```console
$ while read -r line; do echo "got: $line"; done < in.txt
got: l1
got: l2 x
got: l3
```

> **引っかけ**：`cmd | while read ...` と **パイプにつなぐと、`while` はサブシェルで動く**ので、中で変数を変えても **ループの後には残らない**。実機：パイプ版は `c=0`、リダイレクト版（`done < <(...)` または `done < ファイル`）は `c=2`。

---

## 12. 関数：`function`

よく使う一連のコマンドに名前を付ける。**2通りの書き方**があり、どちらも Bash で使える。

```bash
greet() {                      # POSIX の書き方（sh でも使える）
  local who=${1:-world}        # local: 関数の中だけの変数
  echo "hello, $who (args: $#)"
  return 3                     # 関数の終了ステータス
}
function bye { echo "bye $1"; }   # function キーワード（Bash のみ）
```

```console
$ greet
hello, world (args: 0)
$ echo "rc=$?"
rc=3
$ greet Alice Bob
hello, Alice (args: 2)
$ type greet | head -1
greet is a function
```

| 点 | 内容 |
| --- | --- |
| 引数 | 関数の中の `$1` `$#` は **その関数に渡された引数**（スクリプトの引数ではない） |
| 戻り値 | `return 数` が関数の終了ステータス（`$?`）。`exit` は **スクリプトごと終了**する |
| 変数のスコープ | 何も付けないとスクリプト全体の変数。`local` で関数内に限る |
| 定義した場所 | その **シェルの中だけ**。永続化は `~/.bashrc` に書く。子プロセスには渡らない（`export -f` で Bash の子に渡せる） |
| alias との違い | 関数は引数を途中で受け取れる。alias は単純な置き換え |

関数は **呼び出す前に定義**しておく（定義より前に呼ぶと `command not found`）。

---

## 13. シグナルを捕まえる：`trap`

`trap '命令' シグナル...` で、**シグナルや終了時に実行する命令**を登録する。一時ファイルの後始末が典型。

```bash
#!/bin/bash
tmp=$(mktemp /tmp/work.XXXXXX)
cleanup() { rm -f "$tmp"; echo "cleanup done: $tmp removed"; }
trap cleanup EXIT                       # スクリプトが終わるとき
trap 'echo "caught INT"; exit 130' INT  # Ctrl+C
echo "working with $tmp"
kill -INT $$
echo "not reached"
```

```console
$ bash trap.sh; echo "rc=$?"
working with /tmp/work.OYuKPr
caught INT
cleanup done: /tmp/work.OYuKPr removed
rc=130
```

`INT` の処理が `exit 130` で終わると、続けて `EXIT` の `cleanup` も動く。

| 書き方 | 意味 |
| --- | --- |
| `trap '命令' EXIT` | スクリプトの終了時（正常終了でも `exit` でも） |
| `trap '命令' INT TERM` | Ctrl+C（SIGINT）・SIGTERM を受けたとき |
| `trap '' INT` | そのシグナルを **無視**する（実機：`trap "" INT; kill -INT $$` の後も実行が続いた） |
| `trap - INT` | 元の動作に戻す |
| `trap -p` / `trap -l` | 登録内容／シグナルの一覧 |

`SIGKILL`（9）と `SIGSTOP` は **捕まえられない**（1.02 のシグナルの表）。

---

## 14. 利用者・環境に依存しないスクリプトと «決まったコマンドだけ使わせる環境»

スクリプトは、**誰がどう呼んでも同じに動く**ように書く。

| 注意 | 対策 |
| --- | --- |
| 呼び出した利用者の `PATH` が違う（cron や `su` では最小限） | スクリプトの先頭で `PATH=/usr/local/bin:/usr/bin:/bin` を決めて `export`。または **絶対パス**で書く |
| カレントディレクトリが違う | `cd` して作業するか、絶対パスを使う |
| ロケールで出力が変わる（`LANG`） | 出力を解析するなら `LC_ALL=C` を指定（1.10.3） |
| 利用者の alias に邪魔される | スクリプト（非対話型）では alias は展開されない。ただし `source` で読むと別 |

```console
$ cat fp.sh
#!/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin
export PATH
echo "PATH=$PATH"
$ env -i ./fp.sh          # 環境変数を空にして実行しても同じに動く
PATH=/usr/local/bin:/usr/bin:/bin
```

### Linux を知らない利用者に決まったコマンドだけ使わせる

利用者に **シェルを与えず**、**メニューを出すスクリプトを «ログインシェル» にする**方法がある。`/etc/passwd` の最後のフィールド（シェル）を差し替える。

```console
# chsh -s /usr/local/bin/menu.sh guest
chsh: Warning: /usr/local/bin/menu.sh is an invalid shell      # /etc/shells に無いと警告
# echo /usr/local/bin/menu.sh >> /etc/shells                   # 登録しておく
# chsh -s /usr/local/bin/menu.sh guest
# getent passwd guest
guest:x:1004:1005::/home/guest:/usr/local/bin/menu.sh
# printf '1\nx\nq\n' | su - guest
1) date  2) disk  q) quit
2026
1) date  2) disk  q) quit
unknown: x
1) date  2) disk  q) quit
```

`menu.sh` は `while true` で `read` した入力を `case` で振り分けるだけのスクリプト（本文は上の動作から想像できる）。

| 点 | 内容 |
| --- | --- |
| 登録 | ログインシェルは **`/etc/shells` に載せる**のが決まり。載っていないと `chsh` が警告する（root は設定できるが、一般の利用者のログインに使われない場合がある） |
| 変更の方法 | `chsh -s` または `usermod -s`（1.10.1）。`useradd -s` で作成時に指定 |
| コマンド実行 | `su - guest -c 'echo hi'` のように **コマンドを渡してもメニューが出る**（実機：`-c` はスクリプトに渡されるだけで、スクリプトは無視した）。意図しないコマンド実行を防げる |
| スクリプトの安全 | `PATH` を固定する、利用者の入力をそのまま `eval` しない、ファイルの所有者を root・書き込み不可にする |
| 制限付きシェル | `rbash`（`bash -r`）は `cd`・`PATH` の変更・`/` を含むコマンド名の実行・リダイレクトを禁止する（`bash(1)` の RESTRICTED SHELL）。`/etc/shells` にも載っている |

---

## 15. スクリプトのデバッグ：`bash -v`、`bash -x`

| オプション | 動作 |
| --- | --- |
| `bash -v スクリプト` | **読み込んだ行をそのまま**（展開前に）表示しながら実行 |
| `bash -x スクリプト` | **展開した後の実行内容**を `+` を付けて表示しながら実行 |
| スクリプトの中で `set -x` / `set +x` | 一部だけ追跡の開始／終了 |
| `PS4` | `-x` の行頭の文字列（既定は `+ `。`PS4='+${LINENO}: '` で行番号を付けられる） |

```console
$ cat dbg.sh
#!/bin/bash
name=${1:-x}
if [ "$name" = x ]; then
  echo "name is x"
fi
$ bash -v dbg.sh
#!/bin/bash
name=${1:-x}
name is x
if [ "$name" = x ]; then
  echo "name is x"
fi
$ bash -x dbg.sh a
+ name=a
+ '[' a = x ']'
$ PS4='+${LINENO}: ' bash -x dbg.sh
+2: name=x
+3: '[' x = x ']'
+4: echo 'name is x'
name is x
```

- `-v` は **ソースの行**が見える。`if` の中身は実行前に（条件が偽でも）表示される。
- `-x` は **変数が展開された後の値**が見える（`[ a = x ]`）。**実行されなかった枝は出ない**。「実際にどの値で動いたか」を調べるのは `-x`。
- 構文だけを調べたいときは `bash -n スクリプト`（実行せずに構文を調べる）。

---

## 16. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| ログインシェルが読むファイル | `/etc/profile` のあと `~/.bash_profile` → `~/.bash_login` → `~/.profile` の **最初の1つ** |
| 対話型の非ログイン | `/etc/bash.bashrc`（Debian）または `/etc/bashrc`（RPM）、`~/.bashrc` |
| ログインしても alias が効かない | `~/.bash_profile` から `~/.bashrc` を読み込んでいるか |
| 起動ファイルを直したが反映されない | `source ~/.bashrc`（今のシェルで読み直す） |
| スクリプトで設定した変数が呼び出し元に無い | `bash` / `./` は子プロセス。`source` / `.` で読む |
| `A && B \|\| C` が意図どおりでない | B が失敗しても C が動く。`if` を使う |
| スクリプトで alias が効かない | 非対話型では展開されない。関数に |
| `./script` が `Permission denied`（126） | 実行権（`chmod +x`）。`bash script` なら動く |
| `command not found`（127） | `PATH`、スペル、`./` の付け忘れ |
| `[[: not found` | `#!/bin/sh`（dash）で Bash の構文を使った。`#!/bin/bash` にする |
| `unary operator expected` | `[ $var = ... ]` で変数が空。`"$var"` と囲む |
| 引数をそのまま別のコマンドへ | `"$@"` |
| 引数を1つずつ処理 | `while [ $# -gt 0 ]; do ...; shift; done` |
| 数値の比較 | `-eq` `-lt` など。`=` は文字列 |
| 一時ファイルを必ず消したい | `trap '...' EXIT` |
| 変数が実行時にどうなったか見たい | `bash -x` |
| スクリプトで `PATH` が不安 | 先頭で `PATH=...` を決めるか絶対パス |
| 決まったコマンドだけ使わせたい | メニュースクリプトを `/etc/shells` に載せてログインシェルに |

---

## 〔補足〕LPIC-1（102-500）のみで問われる点（カードにしない）

公式の LPIC-1 102-500 の目標（105.1・105.2）にはあるが、LinuC 11.0 の項目の一覧には名前が無いもの。LinuC 11.0 の学習ではカードにしない。

- **105.1**：`env` `export` `set` `unset`（LinuC では 1.04 の項目に含まれるため、この主題には無い）。
- **105.2**：`read` `seq` `exec`。条件付きでスーパーユーザーにメールを送る処理（MTA を使う。LinuC 11.0 の範囲には MTA が無い）。
- 本文で `read` と `seq` を例に使ったが、これは項目の名前に挙がっていないので **問題の主役にしない**。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| ログインシェルは `/etc/profile` のあと `~/.bash_profile` → `~/.bash_login` → `~/.profile` の最初の1つだけ読む | 実出力（Debian 13、Bash 5.2.37。ファイルを順に消して確認）。`bash(1)` INVOCATION |
| 対話型の非ログインは `/etc/bash.bashrc` と `~/.bashrc` | 実出力（`bash -i`）。`bash(1)` |
| 非対話型（`bash -c`）は何も読まず、`BASH_ENV` があればそのファイルだけ読む | 実出力。`bash(1)` の INVOCATION と `BASH_ENV` |
| ログインシェルの終了時に `~/.bash_logout` | 実出力（pty で `bash -l -i` を終了）。`bash(1)` の FILES |
| ssh などから非対話で実行されたときは `/etc/bash.bashrc` と `~/.bashrc` を読む | `bash(1)` INVOCATION（rshd・sshd に関する段落）。実出力（Debian 13、再確認 2026-12-11：自分のコンテナ内の sshd〔127.0.0.1〕に `ssh host 'echo $FOOBAR'` で接続すると、`~/.bashrc` の先頭に足した `export FOOBAR=fromrc` が効いた） |
| Debian の `/etc/profile` は対話型のときだけ `/etc/bash.bashrc` を読む | `/etc/profile` の中身、実出力（`bash -l -c` では `/etc/bash.bashrc` が出ない） |
| Debian の `/etc/skel` は `.bash_logout` `.bashrc` `.profile`、`~/.profile` が `~/.bashrc` を読み込む | `ls -la /etc/skel`、`cat /etc/skel/.profile`（Debian 13） |
| RPM 系の `/etc/skel` は `.bash_logout` `.bash_profile` `.bashrc`。`.bash_profile` が `~/.bashrc` を、`.bashrc` が `/etc/bashrc` を読み込む。`/etc/profile.d/*.sh` を読む | `ls`・`cat`（AlmaLinux 10.3、bash 5.2.26） |
| `/bin/sh` は Debian では dash、AlmaLinux 10 では bash | `ls -l /bin/sh`（両方の実出力） |
| `.` と `source` は今のシェルで実行し、変数が残る。`bash ファイル` では残らない | 実出力 |
| `source`・`[[ ]]` は dash で使えない | 実出力（`dash: 1: [[: not found`、rc 127）。`source` は `bash(1)`（`.` の同義語）。dash での `source` は実行していない |
| `&&` `\|\|` の動作と `A && B \|\| C` の落とし穴 | 実出力 |
| alias は非対話型のスクリプト内では展開されず、`shopt -s expand_aliases` で有効になる。`type` で alias と分かる | 実出力。`bash(1)` の ALIASES |
| `PATH` は左から探す。`PATH` に無いと `command not found`、子シェルは変更を引き継がない | 実出力 |
| 実行権が無いと `Permission denied`（126）、`bash ファイル` なら動く | 実出力 |
| `#!` は `execve` が解釈する。Linux はスクリプトの SUID/SGID を無視する | `execve(2)`（Interpreter scripts、316行目付近）。SUID スクリプトの実行は試していない |
| `$*` と `$@` の違い（囲まない場合・囲んだ場合、`IFS` の先頭文字で連結） | 実出力（`for` で1語ずつ表示、`IFS=,`）。`bash(1)` の Special Parameters |
| `shift` の動作 | 実出力、`bash(1)` の `shift` |
| **再確認 2026-12-11**：`shift` で n が `$#` を超えると引数は変わらず終了ステータス 1（旧版の「エラーにならない」は不正確だったので直した） | 実出力（Debian 13、`bash -c 'shift; echo rc=$?'` → `rc=1`、`set -- a; shift 2` → `$#` は 1 のまま `rc=1`） |
| **再確認**：dash は `source` を知らない（`source: not found`、rc 127） | 実出力（Debian 13、`dash -c 'source ./f'`） |
| **再確認**：`rbash` は `cd`（`restricted`）、`PATH` の変更（`readonly variable`）、`/` を含むコマンド名、`>` のリダイレクトを拒否する | 実出力（Debian 13、`rbash -c ...` の 4 通り、いずれも rc 1） |
| **再確認**：`${10}` は 10 番目、`$10` は `$1` と `0`。`bash -n` は構文エラーを rc 2 で報告し実行しない。`export -f` で関数が子の bash に渡る | 実出力（Debian 13） |
| **再確認**：`$*` を囲まないと空白で再分割、`"$*"` は 1 語、`"$@"` は引数ごと。`[ -s ]` は空ファイルで偽（rc 1） | 実出力（Debian 13） |
| **再確認**：AlmaLinux 10.3 の `/etc/skel` は `.bash_logout` `.bash_profile` `.bashrc`、`/bin/sh -> bash`、`/etc/profile` が非ログインでも `/etc/bashrc` を読む配線 | 実出力（AlmaLinux 10.3、`ls -la /etc/skel`、`/etc/profile` の 78〜83 行） |
| `exit 300` は 44 になる | 実出力（`bash -c 'exit 300'`） |
| `[ $e = a ]` で `e` が空だと `unary operator expected`（rc 2）、`[[ ]]` は安全、文字列比較で `10 < 9` | 実出力 |
| `-s` はサイズが 0 でない | 実出力（空ファイルで偽）。`test(1)` |
| `case` の `;;`・`\|`・`*)`、`for`・`while`・`until`・`break`・`continue` | 実出力 |
| パイプ内の `while read` で変えた変数はループの後に残らない | 実出力（`c=0`／`c=2`） |
| 関数（`local` `return` `function` キーワード） | 実出力 |
| `trap` の `EXIT` `INT`、`trap ''` で無視 | 実出力 |
| `bash -v` は読んだ行、`bash -x` は展開後、`PS4` で行番号 | 実出力 |
| ログインシェルを `/etc/shells` に載せないと `chsh` が警告、メニュースクリプトは `su - -c` のコマンドを無視 | 実出力（Debian 13、コンテナ内の root で実行） |
| `rbash` が制限するもの | `bash(1)` の RESTRICTED SHELL（本文は読んだが、実際に `rbash` を動かしてはいない） |
| `env -i` では `PATH` が固定値になる（本文の `fp.sh` は自分で設定した値が出る） | 実出力 |
| **再確認 2026-12-11**：`bash -l` は `~/.bash_profile` があればそれだけ、無ければ `~/.bash_login`、さらに無ければ `~/.profile`。`\ls`・`command ls`・`env ls` はどれもエイリアスを回避する。`bash -x` は `+ ` 付きでコマンドを展開後に表示、`bash -v` は読んだ行をそのまま表示。非対話の `bash script` はエイリアスを展開しない（`shopt -s expand_aliases` で有効）。`trap ... EXIT` は `exit 5` の後にも走り終了ステータス 5 のまま。`local` の変数は関数の外に出ない。`cmd | while read` の中の変数変更は親に残らない（`0`）が、`< <(cmd)` なら残る（`2`）。dash は `a=(1 2 3)` で `Syntax error: "(" unexpected`（rc 2）、`source` は `not found`（rc 127）。`case` の `[0-9]*` は `7up` に当たる。`IFS=,` なら `"$*"` は `a,b,c` | 実出力（Debian 13、bash 5.2・dash） |
| **カード検証 2026-12-11**：`set -- a b; shift 3; echo "rc=$? args=$*"` は `rc=1 args=a b`（メッセージは出ない） | 実出力（Debian 13 の bash） |
| LPIC-1 102-500 の 105.1・105.2 の用語 | https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`。項目名と用語だけを引用） |
