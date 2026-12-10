---
title: 1.04 GNUとUnixのコマンド（コマンドライン・フィルタ・リダイレクト・正規表現・vi）
order: 4
field: 1.04 GNUとUnixのコマンド
desc: 変数と環境変数・クォートとコマンド置換・履歴・man・cat head tail less sed sort uniq wc hexdump・リダイレクトとパイプ・xargs と tee・grep と正規表現・vi の基本操作と EDITOR
---

# 1.04 GNUとUnixのコマンド

101試験の主題1.04（重要度の小計 **15**。101試験で最大）。項目は 1.04.1「コマンドラインの操作」（重要度4）、1.04.2「フィルタを使ったテキストストリームの処理」（3）、1.04.3「ストリーム、パイプ、リダイレクトの使用」（4）、1.04.4「正規表現を使用したテキストファイルの検索」（2）、1.04.5「エディタを使った基本的なファイル編集の実行」（2）。
**シェルは bash を前提**とする。この章は暗記より **«打って結果を予想する» 練習**が効く。出力例は、すべてこの教材用に Debian 13（bash 5.2）で実行して取った。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.04.1 | シェル変数と環境変数（`set` `unset` `export` `env` `echo`）、引用符、コマンド置換 | 2・3 |
| 1.04.1 | コマンド履歴（`history` `.bash_history`） | 5 |
| 1.04.1 | コマンドの呼び出し（`bash` `pwd` `.` 相対パス・絶対パス） | 4 |
| 1.04.1 | マニュアル（`man`） | 6 |
| 1.04.2 | `cat` `head` `less` `sed` `sort` `tail` `uniq` `wc` `hexdump` | 7 |
| 1.04.3 | リダイレクト（`<` `>` `>>` `2>&1`）、パイプ（`\|`）、`xargs`、`tee` | 8 |
| 1.04.4 | 正規表現、`sed` による置換、`grep` `grep -E` `grep -F` | 9・10 |
| 1.04.5 | vi（`i` `a` `ESC` `h j k l` `x dd yy p u` `:w :wq :q!` `/ ?`）、`EDITOR` `nano` `emacs` | 11・12 |

---

## 1. コマンドラインの基本

書式は **`コマンド [オプション] [引数]`**。区切りは空白で、複数並べるときは次の記号を使う。

| 記号 | 意味 | 例 |
| --- | --- | --- |
| `;` | 前のコマンドの成否にかかわらず、続けて実行 | `cd /tmp; ls` |
| `&&` | **前が成功（終了コード 0）したときだけ**次を実行 | `mkdir d && cd d` |
| `\|\|` | **前が失敗したときだけ**次を実行 | `grep -q x f \|\| echo none` |
| `&` | 前のコマンドをバックグラウンドで起動（1.02.2） | `sleep 100 &` |
| `\` | 行の最後に置くと **次の行に続ける** | |

直前のコマンドの終了コードは **`$?`**。成功は 0、失敗は 0 以外。

```console
$ true && echo and-ok
and-ok
$ false || echo or-ok
or-ok
$ true; echo $?
0
$ false; echo $?
1
```

---

## 2. 変数と環境変数：`set`、`unset`、`export`、`env`、`echo`

| 種類 | 範囲 | 作り方 |
| --- | --- | --- |
| **シェル変数** | 今のシェルの中だけ | `X=abc`（**`=` の前後に空白を入れない**） |
| **環境変数** | シェルと、そこから起動する **子プロセスに引き継がれる** | `export X`（または `export X=abc`） |

```console
$ X=abc; echo "[$X]"
[abc]
$ bash -c 'echo "child:[$X]"'      # export していないので子には渡らない
child:[]
$ export X; bash -c 'echo "child:[$X]"'
child:[abc]
$ unset X; echo "[$X]"
[]
$ X=1 bash -c 'echo $X'            # そのコマンド1回だけ環境変数を渡す書き方
1
```

| コマンド | 動作 |
| --- | --- |
| `set` | **シェル変数・環境変数・関数をすべて**表示（引数なし）。`set -o` `set -u` などのオプション設定にも使う |
| `env`（`printenv`） | **環境変数だけ**を表示。`env X=1 コマンド` で一時的な環境でコマンドを実行 |
| `export 名前[=値]` | 環境変数にする。`export -p` で一覧 |
| `unset 名前` | 変数を消す |
| `echo $名前` | 値を表示。**`$` を付ける**のは参照のとき |

```console
$ export V=1
$ env | grep "^V="
V=1
$ set | grep "^V="
V=1
```

`set -u` を付けると、**未定義の変数を参照したときエラー**にできる（`bash: NOPE: unbound variable`）。

> **引っかけ**：`X = abc`（空白あり）は「`X` というコマンドに `=` と `abc` を渡す」と解釈されてエラーになる。代入は `X=abc`。
>
> **引っかけ**：`export` は **子プロセスに渡すためのもの**。親のシェルの変数を子が書き換えても、親には戻らない。

---

## 3. 引用符とコマンド置換

| 書き方 | 意味 | 例（`Y=5`） |
| --- | --- | --- |
| `'...'` シングルクォート | **中身を一切展開しない** | `'$Y $(date)'` → `$Y $(date)` |
| `"..."` ダブルクォート | **変数（`$Y`）とコマンド置換は展開する**が、空白で分割せず、ワイルドカードも展開しない | `"$Y ${Y}th"` → `5 5th` |
| `\` バックスラッシュ | 次の1文字だけをそのまま扱う | `\$Y` → `$Y` |
| `$(コマンド)` | **コマンドの標準出力に置き換える**（コマンド置換） | `echo "files: $(ls \| wc -l)"` |
| `` `コマンド` `` | 同じ意味の旧式。ネストしにくい | |

```console
$ Y=5; echo "$Y ${Y}th '$Y' \$Y \"$Y\""
5 5th '5' $Y "5"
$ echo '$Y $(date)'
$Y $(date)
$ echo "$(echo hi) `echo there`"
hi there
$ echo a    b
a b
$ echo "a    b"
a    b
$ touch 'x y'; ls x*; ls "x y"
x y
x y
$ echo "*" '*' \*
* * *
```

`echo a    b` は空白が詰まるのに、引用符で囲めば空白が保たれる（引数が1つに保たれる）。空白を含むファイル名は、**常にダブルクォートで囲む**習慣をつける。

> **引っかけ**：ダブルクォートの中の `'` は、ただの文字。`"it's"` は問題ない。シングルクォートの中では **変数が展開されない**ので、`'$HOME'` は文字列 `$HOME` のまま。

---

## 4. コマンドの探し方と実行：`PATH`、相対パス、絶対パス、`.`

コマンド名だけ（スラッシュなし）を入力すると、シェルは **環境変数 `PATH` のディレクトリを順に探す**。

```console
$ echo "$PATH"
/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
```

| 入力 | 探し方 |
| --- | --- |
| `hello.sh` | **`PATH` 上のディレクトリ**を探す。カレントは含まれない（`PATH` に `.` を入れていなければ） |
| `./hello.sh` | **カレントディレクトリ**のファイル（相対パス） |
| `/tmp/l4/hello.sh` | **絶対パス**（`/` から始まる） |
| `../l4/hello.sh` | 1つ上から（相対パス） |
| `bash hello.sh` | `bash` に読ませる。**実行権が無くても動く** |
| `. ./hello.sh`（`source`） | **今のシェルの中で**読み込んで実行（サブシェルを作らない） |

```console
$ hello.sh
bash: hello.sh: command not found
$ ./hello.sh
hello from script
$ (PATH=$PATH:.; hello.sh)
hello from script
```

`.` と `source` の違いは「サブシェルか、今のシェルか」にある。**変数や `cd` の効果が残る**のは後者。

```console
$ echo 'V=fromscript; cd /' > setv.sh
$ bash setv.sh; echo "[$V] $(pwd)"       # 子のシェルで実行 → 親には影響しない
[] /tmp/l4
$ . ./setv.sh; echo "[$V] $(pwd)"        # 今のシェルで実行 → 残る
[fromscript] /
```

### 見つからないとき・動かないときの終了コード

| 状況 | メッセージ | `$?` |
| --- | --- | --- |
| `PATH` に無い、存在しない | `command not found` / `No such file or directory` | **127** |
| ファイルはあるが実行権が無い | `Permission denied` | **126** |

```console
$ nosuchcmd;  echo rc=$?
bash: nosuchcmd: command not found
rc=127
$ touch plain; ./plain;  echo rc=$?
bash: ./plain: Permission denied
rc=126
```

> **引っかけ**：カレントにある実行ファイルを `hello.sh` とだけ打っても動かない（`PATH` にカレントが無い）。**`./` を付ける**。セキュリティ上、一般ユーザーの `PATH` にカレントを入れるのは避ける。

`pwd` は現在のディレクトリ。`pwd -P` はシンボリックリンクを解決した実体のパス。

---

## 5. コマンド履歴：`history`、`.bash_history`

bash は入力したコマンドを **メモリ上の履歴**に溜め、**シェルを終了するとき `~/.bash_history` に書き出す**（実機で、`exit` のあとにファイルができることを確認）。

| 操作 | 意味 |
| --- | --- |
| `history` | 履歴を番号付きで表示。`history 4` で直近4件 |
| `!!` | 直前のコマンドをもう一度 |
| `!番号` | その番号のコマンド |
| `!文字列` | その文字列で始まる **最新のコマンド** |
| `Ctrl+R` | 履歴を **逆方向に検索**（入力しながら絞り込む） |
| `↑` `↓` | 履歴をたどる |
| `history -d 番号` | その1件を消す |
| `history -c` | メモリ上の履歴を全消去 |

```console
$ echo one
one
$ echo two
two
$ history
    1  echo one
    2  echo two
    3  history
$ !1
echo one
one
$ !echo
echo one
one
$ history -d 1
```

| 変数 | 意味 |
| --- | --- |
| `HISTSIZE` | **メモリ上**に保持する件数（Debian の既定の `~/.bashrc` は 1000） |
| `HISTFILESIZE` | **履歴ファイル**に保存する行数 |
| `HISTFILE` | 履歴ファイルの場所（既定 `~/.bash_history`） |

> **引っかけ**：履歴は **終了時にまとめて書かれる**。複数の端末で同時に使うと、`shopt histappend` が **無効（bash の既定）なら、最後に閉じたシェルの内容で上書き**されて、先に閉じた端末の履歴が失われる。Debian の既定の `~/.bashrc` は `shopt -s histappend` を入れているので追記になる（`/etc/skel/.bashrc`、Debian 13 で確認）。シェルが異常終了すると書かれない。
>
> **引っかけ**：パスワードをコマンドの引数に書くと、履歴に残る。

---

## 6. マニュアル：`man`

`man コマンド名` で **オンラインマニュアル**を引く。セクション（章）番号がある。

| セクション | 内容 |
| --- | --- |
| 1 | 一般ユーザーが使うコマンド |
| 2 | システムコール |
| 3 | ライブラリ関数 |
| 4 | 特殊ファイル（`/dev` など） |
| 5 | **ファイルの形式と規約**（`/etc/passwd` など） |
| 6 | ゲーム |
| 7 | その他（規約・概要） |
| 8 | **システム管理コマンド**（root が使う） |

同じ名前が複数のセクションにあるとき、番号で選ぶ。

```console
$ man -f passwd
passwd (1)           - change user password
passwd (1ssl)        - OpenSSL application commands
passwd (5)           - the password file
$ man 5 passwd           # /etc/passwd のファイル形式
$ man -w 5 passwd
/usr/share/man/man5/passwd.5.gz
$ man -k '^passwd'       # 名前・説明からキーワード検索（apropos と同じ）
```

| コマンド | 意味 |
| --- | --- |
| `man -f 名前`（`whatis`） | **1行の説明**を出す |
| `man -k キーワード`（`apropos`） | **キーワードを含む**マニュアルを探す |
| `man 5 passwd` | **セクションを指定** |
| `man -w` | man ページのファイルの場所 |

`man` の画面操作は `less` と同じ（次の節）。**`-k` や `whatis` はインデックスデータベースを使う**ので、新しく入れたパッケージのマニュアルは、データベースの更新（`mandb`）が済むまで出ないことがある。

---

## 7. テキストを加工するフィルタ

**フィルタ**は、標準入力から読んで標準出力へ書くコマンド。ファイルを引数にしてもよいが、**パイプで繋ぐ**のが基本形。以下の例は、次のファイル `fruit.txt`（名前・数・色）を使う。

```console
$ cat fruit.txt
apple 30 red
banana 12 yellow
cherry 7 red
apple 30 red
date 120 brown
elder 7 purple
```

### `cat`、`head`、`tail`

| コマンド | 意味 |
| --- | --- |
| `cat ファイル...` | 連結して表示。`-n` 行番号、`-A` 制御文字を可視化（タブが `^I`、行末が `$`） |
| `head -n 2` | **先頭2行**（`-n -4` は **末尾4行を除く**）。`-c 8` は先頭8バイト |
| `tail -n 2` | **末尾2行**。`tail -n +5` は **5行目から最後まで** |
| `tail -f ファイル` | **追記を待ち続けて表示**（ログの監視。`Ctrl+C` で終了） |

```console
$ head -n 2 fruit.txt
apple 30 red
banana 12 yellow
$ head -n -4 fruit.txt
apple 30 red
banana 12 yellow
$ tail -n +5 fruit.txt
date 120 brown
elder 7 purple
$ printf 'a\tb\n' | cat -A
a^Ib$
$ (echo l1 > f.log; sleep 0.3; echo l2 >> f.log) & timeout 1 tail -f f.log
l1
l2
```

### `less`

**ページャ**（1画面ずつ表示するコマンド）。`man` の表示にも使われる。

| キー | 動作 |
| --- | --- |
| `Space` / `f` | 1画面進む |
| `b` | 1画面戻る |
| `g` / `G` | 先頭 / 末尾へ |
| `/文字列` | 前方検索（`n` で次、`N` で逆方向） |
| `?文字列` | 後方検索 |
| `q` | 終了 |

`cat` は全部を流すが、`less` は **必要な所だけ見られる**。長い出力は `コマンド | less` で見る。

### `wc`

| オプション | 意味 |
| --- | --- |
| （なし） | 行数・単語数・バイト数 |
| `-l` | **行数** |
| `-w` | 単語数 |
| `-c` | **バイト数** |
| `-m` | **文字数**（ロケール依存） |

```console
$ wc fruit.txt
 6 18 86 fruit.txt
$ wc -l fruit.txt
6 fruit.txt
$ wc -l < fruit.txt        # ファイル名を出したくないときは標準入力から
6
$ printf 'あい\n' | LC_ALL=C.UTF-8 wc -m
3
$ printf 'あい\n' | LC_ALL=C wc -m -c
      7       7
```

UTF-8 ロケールでは `あい\n` が **3文字（7バイト）**、C ロケールでは文字数もバイトで数える（7）。

### `sort`

| オプション | 意味 |
| --- | --- |
| （なし） | **文字列として**辞書順 |
| `-n` | **数値**として比較 |
| `-r` | 逆順 |
| `-k 2` / `-k 2,2` | **2番目のフィールド**で比較（`-k 2` は2番目以降の全体、`-k 2,2` は2番目だけ） |
| `-t ':'` | フィールドの区切り文字を指定（既定は空白の連続） |
| `-u` | **重複を除く** |
| `-h` | `1K` `2M` のような人が読むサイズを比較 |

```console
$ printf '10\n9\n100\n' | sort
10
100
9
$ printf '10\n9\n100\n' | sort -n
9
10
100
$ printf '10\n9\n100\n' | sort -nr
100
10
9
$ sort -k2,2nr fruit.txt | head -2
date 120 brown
apple 30 red
$ sort -t' ' -k3,3 -k2,2n fruit.txt | head -3
date 120 brown
elder 7 purple
cherry 7 red
$ printf '1K\n2M\n500\n' | sort -h
500
1K
2M
```

> **引っかけ**：数字を `sort` だけで並べると `10 100 9` になる。**`-n` が必要**。

### `uniq`

**隣り合った**重複行を扱う。**事前に `sort` する**のが決まり。

| オプション | 意味 |
| --- | --- |
| （なし） | 連続する同じ行を1行にまとめる |
| `-c` | 各行の **出現回数**を前に付ける |
| `-d` | **重複した行だけ**表示 |
| `-u` | **重複していない行だけ**表示 |

```console
$ uniq fruit.txt | wc -l           # 離れた重複は消えない
6
$ sort fruit.txt | uniq | wc -l
5
$ sort fruit.txt | uniq -c | head -3
      2 apple 30 red
      1 banana 12 yellow
      1 cherry 7 red
$ sort fruit.txt | uniq -d
apple 30 red
$ awk '{print $3}' fruit.txt | sort | uniq -c | sort -rn
      3 red
      1 yellow
      1 purple
      1 brown
```

最後は **«並べ替え → 数え上げ → 多い順»** の定番の組み合わせ。

### `sed`（行ごとに編集するストリームエディタ）

| 書き方 | 意味 |
| --- | --- |
| `sed 's/旧/新/'` | **各行で最初に一致した1つ**を置換 |
| `sed 's/旧/新/g'` | **すべて**置換（global） |
| `sed 's/旧/新/2'` | **2番目**だけ置換 |
| `sed -n '2,3p'` | **2〜3行目だけ**表示（`-n` は自動出力の抑止、`p` が表示） |
| `sed '/apple/d'` | `apple` を含む行を **削除** |
| `sed '1d'` | 1行目を削除 |
| `sed -e 's/a/A/' -e 's/b/B/'` | **複数の編集**を順に適用 |
| `sed -i 's/旧/新/' ファイル` | **ファイルを直接書き換える**（`-i.bak` でバックアップを残す） |
| `sed -E 's/(...)/\1/'` | 拡張正規表現。**後方参照 `\1`** |
| `sed 's#/usr/bin#/opt/bin#'` | **区切り文字を `/` 以外に**（パスを置換するときに便利） |

```console
$ echo "hello world hello" | sed 's/hello/HI/'
HI world hello
$ echo "hello world hello" | sed 's/hello/HI/g'
HI world HI
$ echo "hello world hello" | sed 's/hello/HI/2'
hello world HI
$ sed -n '2,3p' fruit.txt
banana 12 yellow
cherry 7 red
$ sed '/apple/d' fruit.txt | wc -l
4
$ sed -E 's/([a-z]+) ([0-9]+)/\2:\1/' fruit.txt | head -2
30:apple red
12:banana yellow
$ sed 's#/usr/bin#/opt/bin#' <<< "/usr/bin/x"
/opt/bin/x
$ cp fruit.txt f2.txt; sed -i.bak 's/red/RED/' f2.txt; ls f2.txt*
f2.txt  f2.txt.bak
```

> **引っかけ**：`sed 's/a/b/'` は **各行の最初の1つ**だけ。全部なら `g`。
>
> **引っかけ**：`sed -i` は元のファイルを **上書き**する。**戻せない**ので、まず `-i` なしで結果を確認するか、`-i.bak` で残す。

### `hexdump`

中身を **16進数**で見る。`-C` は「16進＋ASCII」の標準的な形式。

```console
$ printf 'Linux\n' | hexdump -C
00000000  4c 69 6e 75 78 0a                                 |Linux.|
00000006
```

`0a` は改行（LF）。改行コードやバイナリの確認に使う。

---

## 8. ストリーム・リダイレクト・パイプ

プロセスは3本の流れを持つ。

| 名前 | 番号 | 既定の接続先 |
| --- | --- | --- |
| **標準入力（stdin）** | 0 | キーボード |
| **標準出力（stdout）** | 1 | 画面 |
| **標準エラー出力（stderr）** | 2 | 画面 |

| 記法 | 意味 |
| --- | --- |
| `> ファイル` | 標準出力を **ファイルに上書き** |
| `>> ファイル` | **追記** |
| `< ファイル` | 標準入力を **ファイルから** |
| `2> ファイル` | **標準エラー**だけをファイルへ（`1> ファイル` は `> ファイル` と同じ） |
| `> ファイル 2>&1` | **標準出力もエラーも**同じファイルへ（`2>&1` は «2 を 1 の今の行き先へ»） |
| `&> ファイル` | bash の短縮（上と同じ） |
| `2> /dev/null` | エラーを **捨てる** |
| `\|`（パイプ） | 左の標準出力を **右の標準入力**へつなぐ |

```console
$ ls /nonexist /tmp/l4c > both.txt 2> err.txt
$ cat err.txt
ls: cannot access '/nonexist': No such file or directory
$ ls /nonexist /tmp/l4c > all.txt 2>&1
$ cat all.txt
ls: cannot access '/nonexist': No such file or directory
/tmp/l4c:
all.txt
both.txt
...
ls /nonexist 2>/dev/null; echo "rc=$?"
rc=2
```

**順序が意味を持つ**。リダイレクトは左から順に処理される。

```console
$ ls /nonexist /tmp/l4c 2>&1 >/dev/null     # 2 が先に 1（画面）にくっつく → エラーは画面に出る
ls: cannot access '/nonexist': No such file or directory
$ ls /nonexist /tmp/l4c >/dev/null 2>&1     # 先に 1 を捨て先へ → 2 もそこへ → 何も出ない
$
```

> **引っかけ**：`2>&1 > ファイル` と `> ファイル 2>&1` は **別物**。後者が «両方をファイルへ» の正しい書き方。
>
> **引っかけ**：`> ファイル` は **実行前にファイルを空にする**。`sort file > file` のように **同じファイルを入力と出力にすると、中身が消える**。`set -C`（noclobber）で上書きを禁止でき、そのときは `>|` で強制上書き。

### `xargs`：標準入力を引数に変える

**パイプで受け取った文字列を、コマンドの引数として渡す**。引数を取るコマンド（`rm` `ls` `mv`）に、リストを渡すときの定番。

```console
$ printf 'a b\nc\n' | xargs echo
a b c
$ printf '1\n2\n3\n4\n5\n' | xargs -n 2 echo
1 2
3 4
5
$ printf 'a\nb\n' | xargs -I{} echo "file-{}.txt"
file-a.txt
file-b.txt
$ find . -name 'sp*' | xargs ls                 # 空白を含む名前が割れる
ls: cannot access './sp': No such file or directory
ls: cannot access 'ace': No such file or directory
$ find . -name 'sp*' -print0 | xargs -0 ls     # NUL 区切りなら壊れない
./sp ace
```

| オプション | 意味 |
| --- | --- |
| `-n N` | **1回の実行で渡す引数を N 個**までにする |
| `-I{}` | **置換文字列**。入力の1行ずつを `{}` の位置へ入れて実行 |
| `-0` | 区切りを **NUL** と見なす（`find -print0` と組む） |
| `-r` | 入力が空なら **コマンドを実行しない**（GNU） |

> **引っかけ**：GNU の `xargs` は **入力が空でもコマンドを1回実行**する（`printf '' | xargs echo EMPTY` は `EMPTY` と出る）。`-r` を付ける。

**パイプとの違い**：パイプはコマンドの **標準入力**に渡す。`xargs` は **引数**に渡す。`ls` や `rm` は標準入力を読まないので、`find ... | rm` は動かない（`| xargs rm`）。

### `tee`：画面とファイルの両方へ

```console
$ echo hi | tee t1.txt
hi
$ echo hi2 | tee -a t1.txt > /dev/null
$ cat t1.txt
hi
hi2
```

`-a` は **追記**（既定は上書き）。**パイプの途中の結果を保存しながら、画面にも流したい**ときや、**`sudo` でファイルに書く**ときに使う（`echo x | sudo tee /etc/file`。`sudo echo x > /etc/file` はリダイレクトが一般ユーザーの権限で行われて失敗する）。

### ヒアドキュメントなど

| 書き方 | 意味 |
| --- | --- |
| `<< EOT ... EOT` | **ヒアドキュメント**。行を標準入力として渡す |
| `<<< "文字列"` | **ヒアストリング**。文字列を標準入力として渡す |
| `-`（`cat -`） | 標準入力を表すファイル名 |

---

## 9. 正規表現

**パターンで文字列を表す**書き方。ワイルドカード（1.03.2）とは別の体系で、`*` の意味も違う（ワイルドカードの `*` は «任意の文字列»、正規表現の `*` は «直前の文字の0回以上の繰り返し»）。

| 記号 | 意味 | 基本（BRE） | 拡張（ERE） |
| --- | --- | --- | --- |
| `.` | 任意の1文字 | ○ | ○ |
| `*` | 直前の 0回以上 | ○ | ○ |
| `^` `$` | 行頭・行末 | ○ | ○ |
| `[abc]` `[^abc]` `[a-z]` | 文字クラス・否定・範囲 | ○ | ○ |
| `[[:digit:]]` `[[:alpha:]]` `[[:upper:]]` `[[:space:]]` | **POSIX 文字クラス** | ○ | ○ |
| `+` 1回以上、`?` 0回か1回 | | **`\+` `\?`**（GNU 拡張） | **`+` `?`** |
| `{n,m}` 回数指定 | | **`\{n,m\}`** | **`{n,m}`** |
| `\|` 選択 | | `\|`（GNU 拡張） | **`\|`**（記号そのもの） |
| `( )` グループ | | **`\( \)`** | **`( )`** |
| `\1` 後方参照 | ○ | ○ | ○ |
| `\b` 単語の境界、`\<` `\>` 語頭・語末 | GNU 拡張 | GNU 拡張 | GNU 拡張 |

要点は **BRE では `+ ? { } ( ) |` を使うとき `\` を付け、ERE（`grep -E`、`sed -E`）では付けない**こと。

> **引っかけ**：`.`（任意の1文字）と `\.`（ピリオドそのもの）。IP アドレスの検索で `192.168` と書くと `192x168` にも当たる。リテラルで探すなら `grep -F`。

---

## 10. `grep`

**行ごとにパターンに一致するか調べて、一致した行を表示する**。

| オプション | 意味 |
| --- | --- |
| `-i` | 大文字小文字を区別しない |
| `-v` | **一致しない行**を表示 |
| `-n` | 行番号を付ける |
| `-c` | 一致した **行数**だけ |
| `-l` | 一致した **ファイル名**だけ |
| `-r` | ディレクトリを再帰的に検索 |
| `-w` | **単語として**一致 |
| `-o` | **一致した部分だけ**表示 |
| `-A N` `-B N` `-C N` | 一致行の **後ろ・前・前後 N 行**も表示 |
| `-e パターン` | パターンを指定（複数可）。`-` で始まるパターンにも使う |
| `-q` | 何も出力せず、**終了コードだけ**返す |
| **`-E`** | **拡張正規表現**（ERE） |
| **`-F`** | **固定文字列**（正規表現として解釈しない） |

終了コードは、**一致あり 0、一致なし 1、エラー 2**。

```console
$ cat g.txt
Error: disk full
warning: low memory
error: timeout
INFO ok 200
INFO ok 404
a.b
a+b
user@example.com
tel 03-1234-5678
$ grep -i error g.txt
Error: disk full
error: timeout
$ grep -v INFO g.txt | head -2
Error: disk full
warning: low memory
$ grep -n INFO g.txt
4:INFO ok 200
5:INFO ok 404
$ grep -c INFO g.txt
2
$ grep -o '[0-9]\+' g.txt | head -3
200
404
03
$ grep -A1 'Error' g.txt
Error: disk full
warning: low memory
$ grep -rl "disk" .
./g.txt
```

基本・拡張・固定の違いを、同じ入力で比べる。

```console
$ grep 'a.b' g.txt          # . は任意の1文字
a.b
a+b
$ grep -F 'a.b' g.txt       # 固定文字列 → ピリオドそのもの
a.b
$ grep 'a+b' g.txt          # BRE の + は文字そのもの
a+b
$ grep -E 'a+b' g.txt       # ERE の + は «1回以上»（ab, aab...）→ 該当なし
$ grep 'a\+b' g.txt         # GNU の BRE で \+ も «1回以上» → 該当なし
$ grep -E '^(Error|error)' g.txt
Error: disk full
error: timeout
$ grep -E '[0-9]{3}$' g.txt
INFO ok 200
INFO ok 404
tel 03-1234-5678
$ grep '[0-9]\{3\}$' g.txt     # BRE では \{ \}
INFO ok 200
INFO ok 404
tel 03-1234-5678
$ grep -E '[[:digit:]]{2,4}-[[:digit:]]{4}' g.txt
tel 03-1234-5678
$ grep -E '^.{3}$' g.txt       # ちょうど3文字の行
a.b
a+b
$ grep -E '[a-z]+@[a-z]+\.[a-z]+' g.txt
user@example.com
$ echo 'abcabc' | grep -E '(abc)\1'     # 後方参照
abcabc
$ grep -q error g.txt; echo "q rc=$?"
q rc=0
$ grep zzz g.txt; echo "nomatch rc=$?"
nomatch rc=1
$ grep error nofile; echo "err rc=$?"
grep: nofile: No such file or directory
err rc=2
```

> **引っかけ**：`grep -F` と `grep -E` は **別のモード**。`-F` は «固定文字列の高速な検索»、`-E` は «拡張正規表現»。`fgrep` `egrep` は旧式の別名（Version 11.0 の項目は `grep -E` `grep -F`）。
>
> **引っかけ**：`grep` の `-c` は **行数**であって、一致した回数ではない（1行に2回あっても1）。回数を数えるなら `grep -o ... | wc -l`。

---

## 11. vi の基本操作

**vi** は、**ほぼすべてのシステムに入っている**エディタで、サーバーでの緊急の編集に欠かせない。**モード**がある点が最大の特徴。

| モード | 状態 | 入り方 / 戻り方 |
| --- | --- | --- |
| **ノーマル（コマンド）モード** | 起動直後。キーが «命令» になる | **`ESC`** で戻る |
| **挿入モード** | 文字を入力する | `i` `a` `o` などで入る |
| **コマンドラインモード（ex）** | `:` で始まる保存・終了・置換 | `:` を押す |

### 挿入モードに入る

| キー | 動作 |
| --- | --- |
| `i` | **カーソルの手前**から挿入 |
| `a` | **カーソルの後ろ**から挿入（append） |
| `A` | 行末から挿入 |
| `o` / `O` | **下／上に新しい行**を作って挿入 |

### カーソル移動（ノーマルモード）

| キー | 動作 |
| --- | --- |
| `h` `j` `k` `l` | **左・下・上・右**（端末に依存せず使える） |
| `gg` / `G` | 先頭行 / 最終行 |
| `0` / `$` | 行頭 / 行末 |
| `w` / `b` | 次の単語 / 前の単語 |

### 編集（ノーマルモード）

| キー | 動作 |
| --- | --- |
| `x` | **カーソルの1文字を削除** |
| `dd` | **1行を削除（切り取り）** |
| `yy` | **1行をコピー** |
| `p` / `P` | **カーソルの下／上に貼り付け** |
| `u` | **取り消し**（undo） |
| `2dd` | 2行削除（数字で回数指定） |

### 保存と終了（コマンドラインモード）

| コマンド | 動作 |
| --- | --- |
| `:w` | 保存 |
| `:wq`（`ZZ`） | **保存して終了** |
| `:q` | 終了（**変更があると拒否される**） |
| **`:q!`** | **変更を破棄して強制終了** |
| `:%s/旧/新/g` | **全行で置換** |

### 検索

| キー | 動作 |
| --- | --- |
| `/文字列` | **前方**検索（`n` で次、`N` で前） |
| `?文字列` | **後方**検索 |

実際に、キー列をスクリプトとして vi に与えた結果（`t.txt` は `line1` `line2` `line3`）。

```console
キー列「gg dd G p :q!」            → :q! なので保存されず、元のまま
line1
line2
line3
キー列「gg yy G p :w :q」          → 1行目をコピーして最終行の下に貼り付け
line1
line2
line3
line1
キー列「/line3 x :wq」             → line3 を検索して x で1文字削除
line1
line2
ine3
キー列「A end ESC o below ESC O above ESC :wq」   → A=行末へ、o=下に行、O=上に行
line1end
above
below
line2
line3
キー列「:%s/line/L/g :wq」         → 全行置換
L1
L2
L3
キー列「2dd ZZ」                   → 2行削除して保存終了
line3
```

> **引っかけ**：起動直後に文字を打っても **入力にならない**（ノーマルモードだから、`dd` などの命令として解釈される）。**まず `i`**。
>
> **引っかけ**：`:q` は変更があると拒否される。**破棄するなら `:q!`**、保存して終わるなら `:wq` か `ZZ`。
>
> **引っかけ（Debian 系）**：Debian の最小構成の `vi` は **`vim.tiny`**（`/usr/bin/vi -> /etc/alternatives/vi -> /usr/bin/vim.tiny`）で、機能が絞られている。RPM 系の最小構成では `vi` は `vim-minimal`。基本の操作はどちらも同じ。

---

## 12. 標準エディタを切り替える：`EDITOR`、`nano`、`emacs`

`crontab -e`、`visudo`、`git commit`（メッセージ省略時）など、**別のプログラムがエディタを呼び出す**とき、どれを使うかは **環境変数 `EDITOR`**（と、優先される `VISUAL`）で決まる。`crontab -e` は、AlmaLinux 10 では `crontab(1)` に「`VISUAL` または `EDITOR` で指定したエディタ」とあり、Debian 13 では `sensible-editor` が `$VISUAL`、`$EDITOR`、… の順に探す。

```console
$ export EDITOR=nano
$ echo $EDITOR
nano
```

恒久的にするには `~/.bashrc` などに `export EDITOR=nano` を書く（1.08.1）。

| エディタ | 特徴 |
| --- | --- |
| **vi / vim** | モード型。どこにでもある |
| **nano** | **画面下にキー操作が出る**初心者向け。モードなし。`Ctrl+O` 保存、`Ctrl+X` 終了 |
| **emacs** | 多機能。`Ctrl+x Ctrl+s` 保存、`Ctrl+x Ctrl+c` 終了 |

Debian 系は **`update-alternatives`** で、システム全体の既定エディタ（`editor` コマンド）を切り替える仕組みも持つ。

```console
$ update-alternatives --display editor | head -3
editor - auto mode
  link best version is /bin/nano
  link currently points to /bin/nano
$ ls -l /usr/bin/select-editor
-rwxr-xr-x 1 root root 2678 Apr 21  2025 /usr/bin/select-editor
```

`select-editor` は、自分のアカウントの既定エディタを対話的に選ぶ Debian 系のコマンド。

---

## 13. Version 10.0 までの教材との違い（この章の範囲）

Version 10.0 の出題範囲にはあって、Version 11.0 の項目の一覧には **名前が無くなった**コマンドがある。市販の旧版の教材には書かれているが、**11.0 の学習では優先度を下げてよい**。

| 旧版の範囲にあった | 内容 | 11.0 の扱い |
| --- | --- | --- |
| `cut` `paste` `join` `nl` `od` `split` `tr` `fmt` `pr` `expand` `unexpand` | テキストの切り出し・結合・変換 | **項目名から外れた**（11.0 の 1.04.2 は `cat head less sed sort tail uniq wc hexdump`）。実務では使うが、カードにはしない |
| `egrep` `fgrep` | `grep -E` `grep -F` の旧式の別名 | `grep -E` `grep -F` に一本化 |

実務では `cut -d: -f1` や `tr a-z A-Z` はよく使うので、存在だけは知っておく。

---

## 14. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 変数を子プロセスにも渡したい | `export` |
| 変数を展開したくない | シングルクォート |
| 空白を含む名前を1つの引数に | ダブルクォート |
| カレントのスクリプトが動かない | `./` を付ける、実行権（`chmod +x`） |
| `command not found` / `Permission denied` の終了コード | 127 / 126 |
| スクリプトの変数を呼び出し元に残したい | `source` / `.` |
| 直前のコマンドを繰り返す | `!!`、`Ctrl+R` |
| 数値で並べ替える | `sort -n` |
| 重複を数える | `sort \| uniq -c` |
| エラーも一緒にファイルへ | `> ファイル 2>&1` |
| パイプで渡した行を引数にしたい | `xargs` |
| 画面とファイルの両方へ出力 | `tee` |
| `+` や `\|` を `\` なしで使いたい | `grep -E` |
| 記号を文字のまま探したい | `grep -F` |
| vi で変更を捨てて終了 | `:q!` |
| 保存して終了 | `:wq` / `ZZ` |

---

## 〔補足〕LPIC-1（101-500）のみで問われる点（カードにしない）

LinuC 11.0 の項目の一覧には無く、LPIC-1 の目標にだけ挙がる。

- **テキスト処理**：`cut` `nl` `od` `paste` `split` `tr`、`sha512sum`、`bzcat` `xzcat` `zcat`。
- **正規表現ツール**：`egrep` `fgrep`、`regex(7)`。
- **vi**：`o`（行を開いて挿入）、`ZZ`、`:w!`（LinuC は挿入に `i` `a`、保存に `:w` `:wq` `:q!`）。この章の vi の表には載せたが、問題には使わない。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| `export` した変数だけが子プロセスに渡る | 実出力（bash 5.2）。`bash(1)` の `export` |
| `set` は変数・関数を含めて出し、`env` は環境変数だけ | 実出力（`set \| grep` と `env \| grep` の両方で `V=1`、`set` には非 export の変数も出る）。`bash(1)` |
| シングルクォートは展開せず、ダブルクォートは `$` とコマンド置換を展開 | `bash(1)` の QUOTING |
| `PATH` にカレントが無い場合は `./` が要る。`.` / `source` は今のシェルで実行 | 実出力、`bash(1)` |
| 127 は `command not found`、126 は実行権なし | 実出力の `echo $?`、`bash(1)` の COMMAND EXECUTION |
| 履歴は終了時に `~/.bash_history` に書かれる | 実出力（`exit` 後に `cat ~/.bash_history`）。`bash(1)` の HISTFILE |
| `HISTSIZE` と `HISTFILESIZE` の違い。履歴ファイルは `histappend` が無効なら最後に閉じたシェルが書き直す | `bash(1)`、Debian の `/etc/skel/.bashrc`（`HISTSIZE=1000` `HISTFILESIZE=2000` `shopt -s histappend`。実機で読み取り） |
| man のセクション番号の意味 | `man(1)` |
| `less` のキー（`f` `b` `g` `G` `/` `n` `N` `q`） | `less(1)` |
| `sort -n` `-k` `-t` `-u` `-h`、`uniq` が隣接のみ | `sort(1)`、`uniq(1)`、実出力 |
| `wc -m` はロケール依存（C では7、UTF-8 では3） | 実出力、`wc(1)` |
| `sed` の `s///` `g` `2` `-n p` `d` `-i` `-E` と区切り文字 | `sed(1)`、実出力（GNU sed 4.9） |
| リダイレクトの順序（`2>&1 >/dev/null` と `>/dev/null 2>&1`） | `bash(1)` の REDIRECTION、実出力 |
| `xargs` は入力が空でも1回実行する（GNU）。`-r` で抑止 | `xargs(1)`、実出力 |
| `1>` は `>` と同じ。`set -C` のもとでは `>` `1>` `&>` が拒否され、`>>` と `>|` は通る | 実出力（bash 5.2） |
| `grep` の終了コード（0・1・2）、`-E` `-F` `-c` `-o` `-A` | `grep(1)`（GNU grep 3.11）、実出力 |
| BRE の `\+` `\{ \}`、ERE の `+ {}` | `grep(1)` の Basic vs Extended Regular Expressions、実出力 |
| vi のキー操作の結果 | 実出力（vim 9.1 を `-s` でキー列から実行。Debian の `vi` は `vim.tiny`） |
| `/usr/bin/vi -> /etc/alternatives/vi -> /usr/bin/vim.tiny`、`editor` は nano | `ls -l`、`update-alternatives --display editor` の実出力（Debian 13） |
| `EDITOR` を環境変数で指定する | `bash(1)` の環境変数。各コマンド（`crontab(1)` `visudo(8)`）の説明 |
| Version 10.0 の範囲にあった `cut` `tr` などの項目名が 11.0 に無い | LinuC の旧版・現行版の出題範囲ページの突き合わせ（コマンド名だけを比較。取得日 2026-12-10） |
| 〔再確認 2026-12-11〕`sort -k2` と `-k2,2n`、`uniq -u -d`、`head -n -4` `tail -n +5` `head -c`、`sed 's/X/-/2'`、`grep -c -o -w -x -l -L`、終了コード 126・127・2、`set -C` と `>|`、`xargs` が空入力でも1回実行、`man -f -w -k`、Debian の `/etc/skel/.bashrc`（HISTSIZE=1000・HISTFILESIZE=2000・histappend）、AlmaLinux 10 は `/etc/profile` で HISTSIZE=1000 | Debian 13 と AlmaLinux 10.3 の実行結果。誤りは履歴ファイルの上書きの説明（`histappend` が無効のときだけ）の1件 |
| **カード検証 2026-12-11**：`crontab -e` が使うエディタは `VISUAL` が先、無ければ `EDITOR`。`sudo echo x > /etc/file` は、`>>` に変えても、`echo x \| sudo cat > …`、`sudo -i echo x > …` にしても、リダイレクトを一般ユーザーのシェルが行うので `Permission denied`。成功したのは `echo x \| sudo tee /etc/file` だけ | `man crontab`（AlmaLinux 10.3）、`man sensible-editor`（Debian 13）、実出力（Debian 13、一般ユーザーに sudo を許したコンテナ） |
